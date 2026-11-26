/* Interactive figures of ch/perception-tasks.html:
   Figure 1.2  How big a leaderboard gap is noise (sampling + seed spread of an observed metric difference).
   Figure 3.1  Tracking through an occlusion: SORT-style (high-score detections only) vs ByteTrack (second
               association with low-score detections). */
var PtModels = (function () {
  // ---------- leaderboard noise ----------
  function erf(x) { // Abramowitz-Stegun 7.1.26
    const s = x < 0 ? -1 : 1; x = Math.abs(x);
    const t = 1 / (1 + 0.3275911 * x);
    const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
    return s * y;
  }
  const Phi = z => 0.5 * (1 + erf(z / Math.SQRT2));
  // p: metric level (0..1), n: independent test units, rho: correlation of the two models' per-unit outcomes,
  // gap: true difference in points, seed: std of one model's score over training seeds, in points.
  function gapNoise(q) {
    const p = q.p == null ? 0.5 : q.p, rho = q.rho == null ? 0.6 : q.rho;
    const sSample = 100 * Math.sqrt(2 * p * (1 - p) * (1 - rho) / q.n);   // points
    const sSeed = Math.SQRT2 * q.seed;                                    // two independent runs
    const s = Math.sqrt(sSample * sSample + sSeed * sSeed);
    return { sSample, sSeed, s, lo: q.gap - 1.96 * s, hi: q.gap + 1.96 * s, pWrong: Phi(-q.gap / s) };
  }

  // ---------- tracking through an occlusion ----------
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function gauss(r) { const u = Math.max(r(), 1e-9), v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  const T = 60, TC = 30;
  // Ground truth: A walks right (near, row 0.65), B walks left (far, row 0.45) and is hidden behind A around
  // frame 30, C (cyclist) moves slowly and is never occluded.
  function gt(t) {
    return [
      { id: 'A', x: 0.10 + 0.8 * t / T, y: 0.65 },
      { id: 'B', x: 0.90 - 0.8 * t / T, y: 0.45 },
      { id: 'C', x: 0.30 + 0.25 * t / T, y: 0.20 }
    ];
  }
  // Detections for every frame. occ = frames during which B is partly hidden; the middle third of that window it
  // is fully hidden (no detection). Random numbers are drawn in a fixed order so the scene does not depend on
  // the tracker settings.
  function scene(occ) {
    const r = rng(7), frames = [];
    for (let t = 0; t < T; t++) {
      const g = gt(t), dets = [];
      const inOcc = Math.abs(t - TC) < occ / 2, hidden = Math.abs(t - TC) < occ / 6;
      for (const o of g) {
        const n1 = gauss(r), n2 = gauss(r), n3 = gauss(r);
        let s = Math.min(0.97, 0.84 + 0.05 * n3);
        if (o.id === 'B' && inOcc) { if (hidden) continue; s = Math.max(0.12, 0.30 + 0.07 * n3); }
        dets.push({ x: o.x + 0.006 * n1, y: o.y + 0.006 * n2, s, gt: o.id });
      }
      const u = r(), cx = r(), cy = r(), cs = r();
      if (u < 0.35) dets.push({ x: 0.05 + 0.9 * cx, y: 0.05 + 0.9 * cy, s: 0.12 + 0.3 * cs, gt: null });
      frames.push(dets);
    }
    return frames;
  }
  function greedy(tracks, dets, gate) {      // nearest pairs first; fine for a handful of objects
    const pairs = [];
    tracks.forEach((tr, i) => dets.forEach((d, j) => {
      const dx = tr.px - d.x, dy = tr.py - d.y, dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < gate) pairs.push([dist, i, j]);
    }));
    pairs.sort((a, b) => a[0] - b[0]);
    const ut = new Set(), ud = new Set(), m = [];
    for (const [, i, j] of pairs) if (!ut.has(i) && !ud.has(j)) { ut.add(i); ud.add(j); m.push([i, j]); }
    return { m, freeT: tracks.map((_, i) => i).filter(i => !ut.has(i)), freeD: dets.map((_, j) => j).filter(j => !ud.has(j)) };
  }
  // mode 'sort': only detections with s >= tau exist. mode 'byte': second pass matches the remaining tracks with
  // detections 0.1 <= s < tau; only high-score detections start tracks.
  function track(frames, q) {
    const tau = q.tau, maxAge = q.maxAge, minHits = 2, gate = 0.07, gateLow = 0.05;
    let tracks = [], next = 1; const out = [];
    for (let t = 0; t < frames.length; t++) {
      for (const tr of tracks) { tr.px = tr.x + tr.vx; tr.py = tr.y + tr.vy; }
      const hi = frames[t].filter(d => d.s >= tau), lo = frames[t].filter(d => d.s < tau && d.s >= 0.1);
      const upd = (tr, d) => { const rx = d.x - tr.px, ry = d.y - tr.py; tr.x = tr.px + 0.6 * rx; tr.y = tr.py + 0.6 * ry; tr.vx += 0.25 * rx; tr.vy += 0.25 * ry; tr.age = 0; tr.hits++; tr.det = d; };
      const a1 = greedy(tracks, hi, gate);
      a1.m.forEach(([i, j]) => upd(tracks[i], hi[j]));
      let rest = a1.freeT;
      if (q.mode === 'byte') {
        const sub = rest.map(i => tracks[i]); const a2 = greedy(sub, lo, gateLow);
        a2.m.forEach(([i, j]) => upd(sub[i], lo[j]));
        rest = a2.freeT.map(i => tracks.indexOf(sub[i]));
      }
      for (const i of rest) { const tr = tracks[i]; tr.x = tr.px; tr.y = tr.py; tr.age++; tr.det = null; }
      for (const j of a1.freeD) tracks.push({ id: next++, x: hi[j].x, y: hi[j].y, vx: 0, vy: 0, px: 0, py: 0, age: 0, hits: 1, det: hi[j] });
      tracks = tracks.filter(tr => tr.age <= maxAge);
      out.push(tracks.filter(tr => tr.hits >= minHits && tr.det).map(tr => ({ id: tr.id, x: tr.x, y: tr.y, gt: tr.det.gt })));
    }
    return out;
  }
  // Per ground-truth object: distinct track ids and id switches; false tracks = confirmed ids that only ever
  // followed clutter.
  function score(out) {
    const ids = { A: [], B: [], C: [] }, follows = {};
    for (const fr of out) for (const o of fr) {
      (follows[o.id] = follows[o.id] || new Set()).add(o.gt);
      if (o.gt) { const l = ids[o.gt]; if (l[l.length - 1] !== o.id) l.push(o.id); }
    }
    const res = {};
    for (const k of ['A', 'B', 'C']) res[k] = { ids: new Set(ids[k]).size, switches: Math.max(0, ids[k].length - 1) };
    res.falseTracks = Object.values(follows).filter(s => s.size === 1 && s.has(null)).length;
    res.idsw = res.A.switches + res.B.switches + res.C.switches;
    return res;
  }
  function run(q) {
    const frames = scene(q.occ);
    const sort = track(frames, { tau: q.tau, maxAge: q.maxAge, mode: 'sort' });
    const byte = track(frames, { tau: q.tau, maxAge: q.maxAge, mode: 'byte' });
    return { frames, sort, byte, sSort: score(sort), sByte: score(byte), gt, T };
  }
  return { gapNoise, run, scene, T };
})();
if (typeof module !== 'undefined') module.exports = PtModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3f8f4f', violet: '#6b5ca5', grid: '#e3e8ee' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 1.3 leaderboard noise
    const g = $('lb-dyn'); if (!g) return;
    const NS = [500, 1000, 2000, 5000, 10000, 20000, 50000, 100000];
    function draw() {
      const n = NS[+$('lb-n').value], gap = +$('lb-gap').value, seed = +$('lb-seed').value;
      out('lb-n', n.toLocaleString('en')); out('lb-gap', gap.toFixed(1) + ' pt'); out('lb-seed', seed.toFixed(2) + ' pt');
      const m = PtModels.gapNoise({ n, gap, seed });
      clear(g);
      const x0 = 60, x1 = 560, lo = -3, hi = 4, X = v => x0 + (v - lo) / (hi - lo) * (x1 - x0), Y0 = 150, H = 110;
      for (let v = lo; v <= hi; v++) {
        g.appendChild(mk('line', { x1: X(v), y1: Y0, x2: X(v), y2: Y0 + 4, stroke: COL.muted, 'stroke-width': 0.8 }));
        txt(g, X(v), Y0 + 13, (v > 0 ? '+' : '') + v, { fill: COL.muted });
      }
      txt(g, (x0 + x1) / 2, Y0 + 25, 'observed gap between the two models on the test set (metric points)', { fill: COL.muted });
      g.appendChild(mk('line', { x1: x0, y1: Y0, x2: x1, y2: Y0, stroke: COL.muted, 'stroke-width': 0.8 }));
      const pdf = v => Math.exp(-0.5 * Math.pow((v - gap) / m.s, 2));
      const ptsL = [], ptsA = [];
      for (let i = 0; i <= 280; i++) { const v = lo + (hi - lo) * i / 280; const y = Y0 - H * pdf(v); ptsA.push([X(v), y]); if (v <= 0) ptsL.push([X(v), y]); }
      if (ptsL.length > 1) g.appendChild(mk('polygon', { points: [[ptsL[0][0], Y0]].concat(ptsL, [[ptsL[ptsL.length - 1][0], Y0]]).map(p => p.join(',')).join(' '), fill: '#f4d9d5', stroke: 'none' }));
      g.appendChild(mk('polyline', { points: ptsA.map(p => p.join(',')).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.5 }));
      g.appendChild(mk('line', { x1: X(0), y1: Y0 - H - 8, x2: X(0), y2: Y0, stroke: COL.red, 'stroke-width': 0.9, 'stroke-dasharray': '3 2' }));
      txt(g, X(0) - 4, Y0 - H - 10, 'B looks better', { fill: COL.red, 'text-anchor': 'end' });
      txt(g, X(0) + 4, Y0 - H - 10, 'A looks better', { fill: COL.teal, 'text-anchor': 'start' });
      const a = Math.max(lo, m.lo), b = Math.min(hi, m.hi);
      g.appendChild(mk('line', { x1: X(a), y1: Y0 - 6, x2: X(b), y2: Y0 - 6, stroke: COL.ink, 'stroke-width': 1.2 }));
      txt(g, X(gap), Y0 - H - 22, 'true gap ' + gap.toFixed(1), { fill: COL.ink, 'font-weight': 600 });
      g.appendChild(mk('line', { x1: X(gap), y1: Y0 - H - 18, x2: X(gap), y2: Y0, stroke: COL.ink, 'stroke-width': 0.6 }));
      $('lb-read').innerHTML = `Spread of the observed gap: <b>&plusmn;${(1.96 * m.s).toFixed(2)} points</b> (95%), of which test-set sampling gives &plusmn;${(1.96 * m.sSample).toFixed(2)} and training seeds &plusmn;${(1.96 * m.sSeed).toFixed(2)}. ` +
        (gap > 0 ? `Probability that the leaderboard shows the worse model on top: <b>${(100 * m.pWrong).toFixed(1)}%</b>.` : `With no true gap, each order is equally likely; a reported gap inside &plusmn;${(1.96 * m.s).toFixed(2)} says nothing.`);
    }
    on(['lb-n', 'lb-gap', 'lb-seed'], draw); draw();
  })();

  (() => {                                          // Figure 3.2 tracking through an occlusion
    const g = $('tk-dyn'); if (!g) return;
    const PAL = ['#0f8b8d', '#c4473a', '#d48a1e', '#6b5ca5', '#3f8f4f', '#1f3a5f', '#b0567a', '#7a8b2f', '#5b6678'];
    function panel(res, y0, title, sc, frames) {
      const x0 = 70, x1 = 580, X = t => x0 + t / (PtModels.T - 1) * (x1 - x0), Yp = x => y0 + 8 + x * 100;
      txt(g, 8, y0 + 4, title, { 'text-anchor': 'start', 'font-weight': 600, 'font-size': 7 });
      g.appendChild(mk('rect', { x: x0, y: y0 + 8, width: x1 - x0, height: 100, fill: '#fafbfc', stroke: COL.grid }));
      // ground truth
      for (const id of ['A', 'B', 'C']) {
        const pts = []; for (let t = 0; t < PtModels.T; t++) { const o = res.gt(t).find(o => o.id === id); pts.push(X(t) + ',' + Yp(o.x)); }
        g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: COL.line, 'stroke-width': 3.2, 'stroke-linecap': 'round', opacity: 0.55 }));
      }
      txt(g, x0 - 4, Yp(0.10) + 2, 'A', { 'text-anchor': 'end', fill: COL.muted });
      txt(g, x0 - 4, Yp(0.90) + 2, 'B', { 'text-anchor': 'end', fill: COL.muted });
      txt(g, x0 - 4, Yp(0.30) + 2, 'C', { 'text-anchor': 'end', fill: COL.muted });
      // low-score detections (grey) for context
      frames.forEach((ds, t) => ds.forEach(d => { if (d.s < 0.5) g.appendChild(mk('circle', { cx: X(t), cy: Yp(d.x), r: 1.1, fill: '#9aa3ae' })); }));
      const colorOf = {}; let k = 0;
      sc.forEach((fr, t) => fr.forEach(o => {
        if (!(o.id in colorOf)) colorOf[o.id] = PAL[k++ % PAL.length];
        g.appendChild(mk('circle', { cx: X(t), cy: Yp(o.x), r: 1.9, fill: colorOf[o.id] }));
      }));
      // id labels at first appearance
      const seen = {};
      sc.forEach((fr, t) => fr.forEach(o => { if (!seen[o.id]) { seen[o.id] = 1; txt(g, X(t), Yp(o.x) - 4, '#' + o.id, { fill: colorOf[o.id], 'font-size': 6, 'font-weight': 600 }); } }));
    }
    function draw() {
      const tau = +$('tk-tau').value, occ = +$('tk-occ').value, maxAge = +$('tk-age').value;
      out('tk-tau', tau.toFixed(2)); out('tk-occ', occ + ' frames'); out('tk-age', maxAge + (maxAge === 1 ? ' frame' : ' frames'));
      const r = PtModels.run({ tau, occ, maxAge });
      clear(g);
      const occA = 70 + (30 - occ / 2) / 59 * 510, occB = 70 + (30 + occ / 2) / 59 * 510;
      for (const y0 of [10, 140]) g.appendChild(mk('rect', { x: Math.max(70, occA), y: y0 + 8, width: Math.min(580, occB) - Math.max(70, occA), height: 100, fill: '#fbefd9', stroke: 'none' }));
      panel(r, 10, 'SORT-style: only detections with score ≥ ' + tau.toFixed(2), r.sort, r.frames);
      panel(r, 140, 'ByteTrack: high-score first, then low-score detections for unmatched tracks', r.byte, r.frames);
      for (const y0 of [10, 140]) txt(g, 325, y0 + 16, 'B hidden behind A', { fill: COL.amber, 'font-size': 6 });
      txt(g, 325, 262, 'frame →', { fill: COL.muted });
      const s1 = r.sSort, s2 = r.sByte;
      const desc = (s) => `B gets ${s.B.ids} track id${s.B.ids === 1 ? '' : 's'}, ${s.idsw} id switch${s.idsw === 1 ? '' : 'es'} in total, ${s.falseTracks} false track${s.falseTracks === 1 ? '' : 's'} from clutter`;
      $('tk-read').innerHTML = `<b>SORT-style:</b> ${desc(s1)}. <b>ByteTrack:</b> ${desc(s2)}.`;
    }
    on(['tk-tau', 'tk-occ', 'tk-age'], draw); draw();
  })();
});
