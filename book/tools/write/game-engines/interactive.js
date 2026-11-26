/* Interactive figures of ch/game-engines.html: Figure 2.1 fixed-timestep accumulator, Figure 5.4 uniform-grid broad phase. */
var GeModels = (function () {
  // Deterministic jitter so the page, the text and node show the same frames.
  function noise(k) { const s = Math.sin(k * 12.9898 + 78.233) * 43758.5453; return s - Math.floor(s); }

  // Classic loop: acc += last frame time; while (acc >= dt && n < max) { update(); acc -= dt; }
  // A frame lasts max(display frame time, n * updateCost + renderCost). If n hits the cap, the leftover
  // time is dropped (acc clamped to dt) so the game slows down instead of spiralling.
  function timestep(p) {
    const dt = 1000 / p.hz, frames = [];
    let acc = 0, t = 0, last = p.frameMs, simMs = 0, dropped = 0;
    for (let k = 0; k < p.nFrames; k++) {
      acc += last;
      const owed = acc;
      let n = 0;
      while (acc >= dt && (p.maxSteps === 0 || n < p.maxSteps)) { acc -= dt; n++; }
      if (p.maxSteps !== 0 && n === p.maxSteps && acc >= dt) { dropped += acc - (acc % dt); acc = acc % dt; }
      const work = n * p.updMs + p.renderMs;
      const target = p.frameMs * (1 + p.jitter * (noise(k) - 0.5) * 2);
      const dur = Math.max(target, work);
      frames.push({ t0: t, dur, n, work, alpha: acc / dt, acc, owed });
      simMs += n * dt; t += dur; last = dur;
    }
    const wall = t, avgN = frames.reduce((a, f) => a + f.n, 0) / frames.length;
    const lastAcc = frames[frames.length - 1].acc;
    const spiral = p.maxSteps === 0 && p.updMs >= dt;
    const firstLong = frames.findIndex(f => f.dur > 100);
    return { dt, frames, wall, simMs, avgN, speed: simMs / wall, dropped, lastAcc, spiral, firstLong };
  }

  // Uniform grid broad phase. Circles of radius r in a W x W world; a circle is inserted into every
  // cell its bounding box touches; candidate pairs = distinct pairs that share at least one cell.
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  function circles(n, W, r) { const R = rng(11), c = []; for (let i = 0; i < n; i++) c.push({ x: r + R() * (W - 2 * r), y: r + R() * (W - 2 * r) }); return c; }
  function grid(p) {
    const c = circles(p.n, p.W, p.r), cs = p.cell, G = Math.ceil(p.W / cs), cells = new Map();
    let inserts = 0;
    c.forEach((o, i) => {
      const x0 = Math.floor((o.x - p.r) / cs), x1 = Math.floor((o.x + p.r) / cs), y0 = Math.floor((o.y - p.r) / cs), y1 = Math.floor((o.y + p.r) / cs);
      for (let gy = Math.max(0, y0); gy <= Math.min(G - 1, y1); gy++) for (let gx = Math.max(0, x0); gx <= Math.min(G - 1, x1); gx++) {
        const k = gy * G + gx; if (!cells.has(k)) cells.set(k, []); cells.get(k).push(i); inserts++;
      }
    });
    const pairs = new Set(); let tests = 0;
    for (const list of cells.values()) for (let a = 0; a < list.length; a++) for (let b = a + 1; b < list.length; b++) {
      tests++; const i = Math.min(list[a], list[b]), j = Math.max(list[a], list[b]); pairs.add(i * 100000 + j);
    }
    let overlaps = 0;
    for (let i = 0; i < c.length; i++) for (let j = i + 1; j < c.length; j++) { const dx = c[i].x - c[j].x, dy = c[i].y - c[j].y; if (dx * dx + dy * dy < 4 * p.r * p.r) overlaps++; }
    return { c, G, inserts, tests, candidates: pairs.size, brute: p.n * (p.n - 1) / 2, overlaps, occupied: cells.size };
  }
  return { timestep, grid, noise };
})();
if (typeof module !== 'undefined') module.exports = GeModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealbg: '#d9efef', red: '#c4473a', redbg: '#f6dcd8', amber: '#d48a1e', amberbg: '#f8e6c8', grey: '#eef1f5' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h }, o)));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o)));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 2.1
    const g = $('ts-dyn'); if (!g) return;
    function draw() {
      const p = { frameMs: +$('ts-frame').value, jitter: +$('ts-jit').value / 100, hz: +$('ts-hz').value, updMs: +$('ts-upd').value,
        renderMs: 2, maxSteps: +$('ts-max').value, nFrames: 60 };
      out('ts-frame', p.frameMs + ' ms (' + (1000 / p.frameMs).toFixed(0) + ' fps)');
      out('ts-jit', '±' + Math.round(p.jitter * 100) + ' %');
      out('ts-upd', p.updMs.toFixed(1) + ' ms');
      out('ts-max', p.maxSteps === 0 ? 'no cap' : p.maxSteps);
      const m = GeModels.timestep(p);
      clear(g);
      const T = 200, X0 = 78, X1 = 590, X = t => X0 + (t / T) * (X1 - X0);
      txt(g, 8, 32, 'Frames', { 'text-anchor': 'start', fill: COL.muted });
      txt(g, 8, 44, '(wall clock)', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 5.8 });
      txt(g, 8, 82, 'Ticks per', { 'text-anchor': 'start', fill: COL.muted });
      txt(g, 8, 92, 'frame', { 'text-anchor': 'start', fill: COL.muted });
      txt(g, 8, 128, 'Time owed', { 'text-anchor': 'start', fill: COL.muted });
      txt(g, 8, 138, '(accumulator)', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 5.8 });
      for (let t = 0; t <= T; t += 20) { line(g, X(t), 18, X(t), 162, { 'stroke-dasharray': '1.5 2', stroke: '#dde2e8' }); txt(g, X(t), 172, t + ' ms', { fill: COL.muted, 'font-size': 5.8 }); }
      const accMax = Math.max(m.dt * 1.2, ...m.frames.filter(f => f.t0 < T).map(f => f.owed));
      const AY = v => 158 - (v / accMax) * 46;
      line(g, X0, AY(m.dt), X1, AY(m.dt), { stroke: COL.amber, 'stroke-dasharray': '3 2' });
      txt(g, X1, AY(m.dt) - 2, 'one step (' + m.dt.toFixed(1) + ' ms)', { 'text-anchor': 'end', fill: COL.amber_d || COL.amber, 'font-size': 5.8 });
      const pts = [];
      m.frames.forEach(f => {
        if (f.t0 >= T) return;
        const x0 = X(f.t0), x1 = X(Math.min(T, f.t0 + f.dur)), w = x1 - x0;
        rect(g, x0 + 0.4, 22, w - 0.8, 26, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.6, rx: 1.5 });
        let cx = x0 + 0.8;
        const unit = (X(p.updMs) - X(0));
        for (let i = 0; i < f.n; i++) { const ww = Math.min(unit, x1 - 0.8 - cx); if (ww <= 0) break; rect(g, cx, 25, ww - 0.3, 9, { fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.5 }); cx += unit; }
        const rw = Math.min(X(p.renderMs) - X(0), x1 - 0.8 - cx); if (rw > 0) rect(g, cx, 37, rw, 8, { fill: COL.amberbg, stroke: COL.amber, 'stroke-width': 0.5 });
        const bar = f.n === 0 ? 1.5 : Math.min(36, f.n * 9);
        rect(g, x0 + w * 0.2, 104 - bar, w * 0.6, bar, { fill: f.n === 0 ? COL.redbg : (f.n > 1 ? COL.amberbg : COL.tealbg), stroke: f.n === 0 ? COL.red : (f.n > 1 ? COL.amber : COL.teal), 'stroke-width': 0.5 });
        if (w > 9) txt(g, x0 + w / 2, 104 - bar - 2.5, String(f.n), { 'font-size': 5.8 });
        pts.push(X(f.t0) + ',' + AY(Math.min(f.owed, accMax)));
      });
      line(g, X0, 104, X1, 104, { stroke: COL.line });
      line(g, X0, 158, X1, 158, { stroke: COL.line });
      if (pts.length) g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: COL.red, 'stroke-width': 1.2 }));
      rect(g, 360, 4, 7, 6, { fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.5 }); txt(g, 370, 9.5, 'fixed update', { 'text-anchor': 'start', 'font-size': 5.8, fill: COL.muted });
      rect(g, 420, 4, 7, 6, { fill: COL.amberbg, stroke: COL.amber, 'stroke-width': 0.5 }); txt(g, 430, 9.5, 'render', { 'text-anchor': 'start', 'font-size': 5.8, fill: COL.muted });
      rect(g, 462, 4, 7, 6, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.5 }); txt(g, 472, 9.5, 'waiting for the display', { 'text-anchor': 'start', 'font-size': 5.8, fill: COL.muted });
      let verdict;
      if (m.spiral) verdict = `Spiral of death: one update costs ${p.updMs.toFixed(1)} ms of CPU but advances the game by only ${m.dt.toFixed(1)} ms, so each frame owes more steps than the one before and takes longer; frame ${m.frames.length} lasts ${m.frames[m.frames.length - 1].dur.toFixed(0)} ms and needs ${m.frames[m.frames.length - 1].n} steps.`;
      else if (m.speed < 0.98) verdict = `The cap of ${p.maxSteps} steps per frame is hit, the extra time is dropped, and the game runs at ${(m.speed * 100).toFixed(0)} % of real speed (slow motion instead of a freeze).`;
      else verdict = `The simulation keeps up with the wall clock (${(m.speed * 100).toFixed(0)} % of real speed); render interpolation hides that frames carry 0, 1 or 2 steps.`;
      $('ts-read').innerHTML = `Average <b>${m.avgN.toFixed(2)}</b> fixed steps per frame at ${p.hz} Hz. ${verdict}`;
    }
    on(['ts-frame', 'ts-jit', 'ts-hz', 'ts-upd', 'ts-max'], draw); draw();
  })();

  (() => {                                          // Figure 5.4
    const g = $('bp-dyn'); if (!g) return;
    function draw() {
      const n = +$('bp-n').value, cellR = +$('bp-cell').value;
      out('bp-n', n + ' objects'); out('bp-cell', cellR + ' × r (' + (cellR / 2) + ' × diameter)');
      const W = 100, r = 1.6, m = GeModels.grid({ n, W, r, cell: cellR * r });
      clear(g);
      const S = 170 / W, OX = 20, OY = 10, P = v => v * S;
      rect(g, OX, OY, 170, 170, { fill: '#fff', stroke: COL.line });
      const cs = cellR * r;
      if (m.G <= 120) for (let k = 1; k < m.G; k++) { const v = k * cs; if (v >= W) break; line(g, OX + P(v), OY, OX + P(v), OY + 170, { stroke: '#d5dbe3', 'stroke-width': 0.4 }); line(g, OX, OY + P(v), OX + 170, OY + P(v), { stroke: '#d5dbe3', 'stroke-width': 0.4 }); }
      m.c.forEach(o => g.appendChild(mk('circle', { cx: OX + P(o.x), cy: OY + P(o.y), r: Math.max(0.8, P(r)), fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.4 })));
      const bars = [['all pairs (brute force)', m.brute, COL.red], ['cell insertions', m.inserts, COL.amber], ['pair tests in cells', m.tests, COL.amber], ['distinct candidate pairs', m.candidates, COL.teal], ['real overlaps', m.overlaps, COL.ink]];
      const mx = Math.log10(Math.max(10, m.brute));
      txt(g, 395, 20, 'Work per step (log scale)', { 'font-weight': 600 });
      bars.forEach((b, i) => {
        const y = 34 + i * 28, w = b[1] > 0 ? Math.max(1, (Math.log10(b[1] + 1) / mx) * 230) : 0;
        txt(g, 225, y, b[0], { 'text-anchor': 'start', fill: COL.muted });
        rect(g, 225, y + 4, w, 9, { fill: b[2], opacity: 0.25, stroke: b[2], 'stroke-width': 0.6 });
        txt(g, 225 + w + 4, y + 11, b[1].toLocaleString('en-US'), { 'text-anchor': 'start', 'font-size': 6 });
      });
      const work = m.inserts + m.tests;
      $('bp-read').innerHTML = `${n} objects: brute force tests <b>${m.brute.toLocaleString('en-US')}</b> pairs. The grid (${m.G}×${m.G} cells, ${m.occupied} occupied) does ${m.inserts.toLocaleString('en-US')} insertions and ${m.tests.toLocaleString('en-US')} in-cell tests, ${(m.brute / Math.max(1, work)).toFixed(0)}× less work, and still finds every one of the ${m.overlaps} real overlaps among its ${m.candidates} candidates.`;
    }
    on(['bp-n', 'bp-cell'], draw); draw();
  })();
});
