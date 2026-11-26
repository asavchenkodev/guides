/* Interactive figures of ch/in-cabin-sensing.html: Figure 3.4 PERCLOS and blinks from a simulated drive;
   Figure 5.2 how ADDW, Euro NCAP and R171 timers react to the same glance pattern. */
var CabinModels = (function () {
  function rng(seed) {                       // mulberry32: same trace in node and in the browser
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const T = 600, BASE = 500;                 // 10 min drive, ground-truth trace at 500 Hz
  const drowsy = t => t < 180 ? 0 : t > 540 ? 1 : (t - 180) / 360;
  let cache = null;
  function trace() {                         // eye openness 0 (shut) .. 1 (wide open); blink list with true durations
    if (cache) return cache;
    const r = rng(41), n = T * BASE, o = new Float32Array(n), blinks = [];
    for (let i = 0; i < n; i++) { const t = i / BASE, d = drowsy(t);
      o[i] = 1 - 0.28 * d + 0.03 * Math.sin(t * 0.7) + 0.02 * (r() - 0.5); }
    let t = 2, sq = false;
    for (const [a0, dd] of [[100, 0.9], [103, 1.1], [106.5, 0.8]]) {   // squinting into low sun at minute 1.7 (alert)
      const a = Math.round(a0 * BASE), m = Math.round(dd * BASE);
      for (let k = 0; k < m; k++) { const u = k / m, s = u < 0.2 ? u / 0.2 : u < 0.8 ? 1 : (1 - u) / 0.2; o[a + k] = Math.min(o[a + k], 1 - 0.9 * s); } }
    while (t < T - 3) {
      const d = drowsy(t), rate = 14 + 6 * d;                       // blinks per minute
      let dur = 0.12 + 0.22 * d + 0.06 * r();                        // seconds, eyelid below half-open
      const longc = r() < 0.5 * d * d;                              // slow closure / microsleep-like event
      if (longc) dur = 0.8 + 1.6 * r();
      const a = Math.round(t * BASE), m = Math.round(dur * BASE * 1.5);   // full event incl. lid travel
      for (let k = 0; k < m && a + k < n; k++) { const u = k / m;
        const s = u < 0.3 ? u / 0.3 : u < 0.7 ? 1 : (1 - u) / 0.3;     // 0 -> 1 (closed) -> 0
        o[a + k] = Math.min(o[a + k], o[a + k] * (1 - s) + 0.02 * s); }
      blinks.push({ t, dur, longc });
      if (t > 100 && t < 112 && !sq) { sq = true; t = 112; continue; }
      t += dur * 1.5 + (-Math.log(1 - r()) * 60 / rate) * 0.9 + 0.3;
    }
    return (cache = { o, blinks });
  }
  // sample at the camera frame rate; PERCLOS (P80: closed = openness < 0.2) over a sliding window each second
  function perclos(p) {
    const { o, blinks } = trace(), step = BASE / p.fps, frames = [];
    for (let x = 0; x < o.length; x += step) frames.push(o[Math.floor(x)]);
    const closed = frames.map(v => v < 0.2 ? 1 : 0), cum = [0];
    for (const c of closed) cum.push(cum[cum.length - 1] + c);
    const curve = [];
    for (let s = 1; s <= T; s++) {
      const b = Math.min(frames.length, Math.round(s * p.fps)), a = Math.max(0, b - Math.round(p.win * p.fps));
      curve.push(s < p.win ? null : (cum[b] - cum[a]) / (b - a));
    }
    let first = null, falseAlert = 0, armed = true;
    curve.forEach((v, i) => { if (v == null) return; const t = i + 1;
      if (v >= p.thr && armed) { if (t < 240) falseAlert++; else if (first == null) first = t; armed = false; }
      if (v < p.thr * 0.8) armed = true; });                        // hysteresis before re-arming
    // blink measurement: duration = frames with openness < 0.5, times frame period
    let det = 0, missed = 0, errSum = 0, nShort = 0;
    for (const b of blinks) { if (b.longc) continue; nShort++;
      const a = Math.floor(b.t * p.fps), e = Math.ceil((b.t + b.dur * 1.6) * p.fps); let k = 0;
      for (let f = a; f <= e && f < frames.length; f++) if (frames[f] < 0.5) k++;
      if (k === 0) missed++; else { det++; errSum += Math.abs(k / p.fps - b.dur) / b.dur; } }
    return { curve, first, falseAlert, missed, nShort, meanErr: det ? errSum / det : 0, frames };
  }

  // glance rules: driver looks at the road for 6 s, then N glances of G s into the lap, R s back on the road
  function glances(p) {
    const segs = []; let t = 6;
    for (let i = 0; i < p.n; i++) { segs.push([t, t + p.g]); t += p.g + p.r; }
    const off = x => segs.some(s => x >= s[0] && x < s[1]);
    const dt = 0.01, end = 30, tol = 0.3, addwLim = p.speed >= 50 ? 3.5 : 6.0;
    let addw = 0, onFor = 0, single = 0, res = { addw: null, ncapLong: null, vats: null, r171: null };
    const hist = [], tl = { addw: [], vats: [] };
    for (let i = 0; i * dt < end; i++) { const x = i * dt, isOff = off(x);
      hist.push(isOff ? 1 : 0);
      if (isOff) { onFor = 0; addw += dt; single += dt; } else { onFor += dt; single = 0; if (onFor > tol) addw = 0; else if (addw > 0) addw += dt; }
      const w = Math.round(30 / dt), from = Math.max(0, hist.length - w);
      let cum = 0; for (let k = from; k < hist.length; k++) cum += hist[k]; cum *= dt;
      if (i % 10 === 0) { tl.addw.push([x, addw]); tl.vats.push([x, cum]); }
      if (res.addw == null && p.speed >= 20 && addw > addwLim) res.addw = x;
      if (res.ncapLong == null && p.speed >= 20 && single >= 3.0) res.ncapLong = x;
      if (res.vats == null && p.speed >= 20 && cum >= 10) res.vats = x;
      if (res.r171 == null && single >= 5.0) res.r171 = x;
    }
    return { segs, res, tl, addwLim, end };
  }
  return { trace, perclos, glances, drowsy, T };
})();
if (typeof module !== 'undefined') module.exports = CabinModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', violet: '#6b4fa0', grid: '#e3e8ee' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const ln = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 3.4 PERCLOS
    const g = $('pc-dyn'); if (!g) return;
    const X = t => 50 + t / 600 * 530;
    function draw() {
      const win = +$('pc-win').value, thr = +$('pc-thr').value / 100, fps = +$('pc-fps').value;
      out('pc-win', win + ' s'); out('pc-thr', Math.round(thr * 100) + ' %');
      const m = CabinModels.perclos({ win, thr, fps });
      clear(g);
      // lane 1: eye openness as min/max per pixel column
      const y0 = 22, h1 = 62;
      txt(g, 44, y0 + 4, 'eye', { 'text-anchor': 'end', fill: COL.muted }); txt(g, 44, y0 + 12, 'openness', { 'text-anchor': 'end', fill: COL.muted });
      g.appendChild(mk('rect', { x: X(180), y: y0 - 6, width: X(600) - X(180), height: 196, fill: '#fbf3e6' }));
      txt(g, X(90), y0 - 9, 'alert', { fill: COL.muted }); txt(g, X(390), y0 - 9, 'drowsiness grows from minute 3, fully drowsy from minute 9', { fill: COL.amber });
      const per = m.frames.length / 530, pts = [];
      for (let c = 0; c < 530; c++) { let lo = 1, hi = 0; for (let k = Math.floor(c * per); k < Math.floor((c + 1) * per); k++) { const v = m.frames[k]; if (v < lo) lo = v; if (v > hi) hi = v; }
        pts.push([50 + c, y0 + (1 - hi) * h1, y0 + (1 - lo) * h1]); }
      g.appendChild(mk('path', { d: pts.map(p => `M${p[0]},${p[1].toFixed(1)}V${p[2].toFixed(1)}`).join(''), stroke: COL.teal, 'stroke-width': 0.9, fill: 'none' }));
      ln(g, 50, y0 + 0.8 * h1, 580, y0 + 0.8 * h1, { stroke: COL.red, 'stroke-dasharray': '2 2' });
      txt(g, 583, y0 + 0.8 * h1 + 2, '80 % closed', { 'text-anchor': 'start', fill: COL.red, 'font-size': 5.8 });
      // lane 2: PERCLOS
      const y2 = 110, h2 = 80, Y = v => y2 + h2 - Math.min(v, 0.4) / 0.4 * h2;
      txt(g, 44, y2 + 30, 'PERCLOS', { 'text-anchor': 'end', fill: COL.muted });
      ln(g, 50, y2 + h2, 580, y2 + h2); ln(g, 50, y2, 50, y2 + h2);
      [0, 0.1, 0.2, 0.3, 0.4].forEach(v => { txt(g, 47, Y(v) + 2, Math.round(v * 100) + '%', { 'text-anchor': 'end', 'font-size': 5.6, fill: COL.muted }); ln(g, 50, Y(v), 580, Y(v), { stroke: COL.grid }); });
      const d = []; m.curve.forEach((v, i) => { if (v != null) d.push((d.length ? 'L' : 'M') + X(i + 1).toFixed(1) + ',' + Y(v).toFixed(1)); });
      g.appendChild(mk('path', { d: d.join(''), stroke: COL.ink, 'stroke-width': 1.2, fill: 'none' }));
      ln(g, 50, Y(thr), 580, Y(thr), { stroke: COL.red, 'stroke-dasharray': '3 2' });
      txt(g, 583, Y(thr) + 2, 'warn', { 'text-anchor': 'start', fill: COL.red, 'font-size': 5.8 });
      if (m.first != null) { g.appendChild(mk('circle', { cx: X(m.first), cy: Y(thr), r: 2.6, fill: COL.red }));
        txt(g, X(m.first), Y(thr) - 5, 'first warning ' + (m.first / 60).toFixed(1) + ' min', { fill: COL.red, 'font-size': 6 }); }
      for (let s = 0; s <= 600; s += 60) { ln(g, X(s), y2 + h2, X(s), y2 + h2 + 3); txt(g, X(s), y2 + h2 + 11, (s / 60) + (s === 600 ? ' min' : ''), { 'font-size': 5.8, fill: COL.muted }); }
      $('pc-read').innerHTML = `Window <b>${win} s</b>, threshold <b>${Math.round(thr * 100)} %</b>, camera <b>${fps} fps</b>: ` +
        (m.first != null ? `first warning in the drowsy phase at <b>${(m.first / 60).toFixed(1)} min</b>` : '<b>no warning</b> in the drowsy phase') +
        `; <b>${m.falseAlert}</b> warning(s) in the alert first 4 minutes. Ordinary blinks: <b>${m.missed}</b> of ${m.nShort} missed entirely, measured duration off by <b>${Math.round(m.meanErr * 100)} %</b> on average.`;
    }
    on(['pc-win', 'pc-thr', 'pc-fps'], draw); draw();
  })();

  (() => {                                          // Figure 5.2 glance rules
    const g = $('gl-dyn'); if (!g) return;
    function draw() {
      const n = +$('gl-n').value, gd = +$('gl-g').value, r = +$('gl-r').value, speed = +$('gl-v').value;
      out('gl-n', n + (n === 1 ? ' glance' : ' glances')); out('gl-g', gd.toFixed(2) + ' s'); out('gl-r', r.toFixed(2) + ' s');
      const m = CabinModels.glances({ n, g: gd, r, speed });
      clear(g);
      const X = t => 90 + t / m.end * 490;
      const lanes = [['gaze', 18], ['ADDW timer', 52], ['NCAP VATS (30 s)', 96], ['rule fires', 140]];
      lanes.forEach(([s, y]) => txt(g, 84, y + 4, s, { 'text-anchor': 'end', fill: COL.muted }));
      g.appendChild(mk('rect', { x: X(0), y: 12, width: X(m.end) - X(0), height: 12, fill: '#e7f3f3', stroke: COL.line, 'stroke-width': 0.6 }));
      txt(g, X(3), 20.5, 'road', { 'font-size': 5.8, fill: COL.teal });
      m.segs.forEach(s => { if (s[0] >= m.end) return; g.appendChild(mk('rect', { x: X(s[0]), y: 12, width: X(Math.min(s[1], m.end)) - X(s[0]), height: 12, fill: '#f6d9d4', stroke: COL.red, 'stroke-width': 0.6 })); });
      const plot = (data, y, h, max, lim, col, lab) => {
        ln(g, X(0), y + h, X(m.end), y + h);
        const sy = v => y + h - Math.min(v, max) / max * h;
        g.appendChild(mk('path', { d: data.map((p, i) => (i ? 'L' : 'M') + X(p[0]).toFixed(1) + ',' + sy(p[1]).toFixed(1)).join(''), stroke: col, 'stroke-width': 1.1, fill: 'none' }));
        ln(g, X(0), sy(lim), X(m.end), sy(lim), { stroke: COL.red, 'stroke-dasharray': '3 2' });
        txt(g, X(m.end) + 2, sy(lim) + 2, lab, { 'text-anchor': 'start', 'font-size': 5.6, fill: COL.red });
      };
      plot(m.tl.addw, 36, 26, 7, m.addwLim, COL.ink, m.addwLim + ' s');
      plot(m.tl.vats, 76, 30, 14, 10, COL.violet, '10 s');
      const marks = [['ADDW', m.res.addw, COL.ink], ['NCAP long', m.res.ncapLong, COL.amber], ['NCAP VATS', m.res.vats, COL.violet], ['R171 5 s', m.res.r171, COL.teal]];
      let k = 0; marks.forEach(([s, t, c]) => { if (t == null) return; const yy = 128 + (k++ % 4) * 8;
        ln(g, X(t), 12, X(t), yy - 3, { stroke: c, 'stroke-dasharray': '1.5 1.5' });
        g.appendChild(mk('circle', { cx: X(t), cy: yy - 2, r: 2, fill: c })); txt(g, X(t) + 4, yy, s + ' ' + t.toFixed(1) + ' s', { 'text-anchor': 'start', 'font-size': 5.8, fill: c }); });
      for (let s = 0; s <= m.end; s += 5) { ln(g, X(s), 160, X(s), 163); txt(g, X(s), 171, s + (s === m.end ? ' s' : ''), { 'font-size': 5.8, fill: COL.muted }); }
      ln(g, X(0), 160, X(m.end), 160);
      const f = (t, s) => t == null ? `${s}: <b>no</b>` : `${s}: <b>${t.toFixed(1)} s</b>`;
      $('gl-read').innerHTML = `${n} × ${gd.toFixed(2)} s in the lap, ${r.toFixed(2)} s back on the road, at ${speed} km/h. ` +
        [f(m.res.addw, 'ADDW (' + m.addwLim + ' s in area 3)'), f(m.res.ncapLong, 'Euro NCAP long distraction'), f(m.res.vats, 'Euro NCAP short distraction (VATS)'), f(m.res.r171, 'R171 visual disengagement')].join(' · ') + '.';
    }
    on(['gl-n', 'gl-g', 'gl-r', 'gl-v'], draw); draw();
  })();
});
