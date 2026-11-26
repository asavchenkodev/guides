/* Interactive figures of ch/simulation-validation.html:
   Figure 10.1 closed-loop run of the running scenario (child crossing behind a parked van, AEB under test);
   Figure 10.2 pass/fail map over ego speed x perception latency (the logical scenario swept live). */
var SimModels = (function () {
  // Scene (metres): x along the road, y lateral; ego lane centre y=0, parking lane centre y=-3.5.
  const VAN = { x0: 77.4, x1: 82.6, y0: -4.5, y1: -2.5 };       // parked van, 5.2 m x 2.0 m, 2.2 m tall
  const CHILD = { x: 83.2, y0: -2.9, r: 0.2, yEnd: 5.0 };       // starts 0.6 m past the van front
  const EGO = { len: 4.6, half: 0.95, cam: 1.8 };               // camera 1.8 m behind the front bumper

  function rng(seed) {                                          // mulberry32: same seed, same run
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0; let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function gauss(r) { return Math.sqrt(-2 * Math.log(r() + 1e-12)) * Math.cos(2 * Math.PI * r()); }

  // Does the segment (ax,ay)-(bx,by) cross the van rectangle? (Liang-Barsky clip)
  function blocked(ax, ay, bx, by) {
    let t0 = 0, t1 = 1; const dx = bx - ax, dy = by - ay;
    const p = [-dx, dx, -dy, dy], q = [ax - VAN.x0, VAN.x1 - ax, ay - VAN.y0, VAN.y1 - ay];
    for (let i = 0; i < 4; i++) {
      if (p[i] === 0) { if (q[i] < 0) return false; continue; }
      const t = q[i] / p[i];
      if (p[i] < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
    }
    return t1 > t0;
  }
  function visibleFraction(camX, cy) {                           // 7 rays across the child's width
    let vis = 0;
    for (let k = 0; k < 7; k++) { const px = CHILD.x - CHILD.r + k * (2 * CHILD.r / 6); if (!blocked(camX, 0, px, cy)) vis++; }
    return vis / 7;
  }

  // One closed-loop run. Units: km/h for speeds in p, ms for latency/jitter.
  function run(p) {
    const q = Object.assign({ vEgo: 40, vPed: 5, latency: 100, confirm: 3, mu: 0.9, pDet: 0.95, rangeMax: 60, sigY: 0.05,
      ttc: 1.4, frameHz: 30, seed: 1, jitter: 0, drop: 0, phase: 0, dt: 0.005, keep: false }, p || {});
    const r = rng(q.seed), rt = rng(q.timingSeed === undefined ? q.seed + 99991 : q.timingSeed);   // detection noise / timing noise
    const v0 = q.vEgo / 3.6, vp = q.vPed / 3.6;
    const trigDist = v0 * (-CHILD.y0) / vp;                     // OpenSCENARIO: ${$EgoSpeed * $LateralGap / $PedSpeed}
    let xf = CHILD.x - CHILD.r - trigDist - 15, v = v0, cy = CHILD.y0, walking = false;
    const aMax = q.mu * 9.81, jerk = 30, dead = 0.15;
    let t = 0, tWalk = null, tVis = null, tDet = null, tConf = null, tOut = null, tReq = null, tStop = null;
    let hits = 0, nextFrame = q.phase / 1000, a = 0, collided = false, vImpact = 0, minGap = 1e9;
    const meas = [], queue = []; let track = null, xVisEgo = null, cyVis = null;
    const trace = [];
    while (t < 20) {
      // scenario engine: start trigger of the child
      if (!walking && CHILD.x - CHILD.r - xf <= trigDist) { walking = true; tWalk = t; }
      if (walking && cy < CHILD.yEnd) cy = Math.min(CHILD.yEnd, cy + vp * q.dt);
      // sensor model + perception at frame times
      if (t >= nextFrame - 1e-9) {
        nextFrame += 1 / q.frameHz;
        const camX = xf - EGO.cam, frac = visibleFraction(camX, cy), rangeM = Math.hypot(CHILD.x - camX, cy);
        if (frac > 0 && tVis === null) { tVis = t; xVisEgo = xf; cyVis = cy; }
        const dropped = q.drop > 0 && rt() < q.drop;
        const det = !dropped && frac >= 0.4 && rangeM <= q.rangeMax && r() < q.pDet;
        if (det) {
          if (tDet === null) tDet = t;
          hits++;
          meas.push({ t, x: CHILD.x + 0.08 * gauss(r), y: cy + q.sigY * gauss(r) });
          if (meas.length > 5) meas.shift();
          if (hits >= q.confirm) {
            if (tConf === null) tConf = t;
            const n = meas.length, mt = meas.reduce((s, m) => s + m.t, 0) / n, my = meas.reduce((s, m) => s + m.y, 0) / n;
            let num = 0, den = 0; meas.forEach(m => { num += (m.t - mt) * (m.y - my); den += (m.t - mt) * (m.t - mt); });
            const vy = den > 0 ? num / den : 0, last = meas[n - 1];
            const lat = (q.latency + (q.jitter > 0 ? (rt() - 0.5) * q.jitter : 0)) / 1000;
            queue.push({ due: t + lat, tr: { t: last.t, x: last.x, y: my + vy * (last.t - mt), vy } });
          }
        } else if (tConf === null) { hits = 0; }                  // confirmation needs consecutive hits
      }
      while (queue.length && queue[0].due <= t + 1e-9) { const e = queue.shift(); track = e.tr; if (tOut === null) tOut = t; }
      // AEB decision on the latest track, extrapolated to now
      if (tReq === null && track && v > 0.1) {
        const y = track.y + track.vy * (t - track.t), w = EGO.half + CHILD.r + 0.3;
        const gap = track.x - CHILD.r - xf, te = gap / v;
        let tin = 0, tout = Infinity;
        if (Math.abs(y) > w) { if (track.vy > 0.05 && y < -w) tin = (-w - y) / track.vy; else tin = Infinity; }
        if (track.vy > 0.05) tout = (w - y) / track.vy;
        const conflict = gap > 0 && tin <= te + 0.3 && tout >= te - 0.3;
        if (conflict && te < q.ttc) tReq = t;
      }
      // brake actuator and longitudinal vehicle model
      if (tReq !== null && t >= tReq + dead) a = Math.min(aMax, a + jerk * q.dt);
      v = Math.max(0, v - a * q.dt); xf += v * q.dt;
      if (v === 0 && tStop === null) tStop = t;
      // evaluation: collision and clearance
      const inLat = Math.abs(cy) <= EGO.half + CHILD.r;
      if (inLat && xf >= CHILD.x - CHILD.r && xf - EGO.len <= CHILD.x + CHILD.r) { collided = true; vImpact = v * 3.6; break; }
      if (inLat) minGap = Math.min(minGap, CHILD.x - CHILD.r - xf);
      if (q.keep && Math.round(t / q.dt) % 4 === 0) trace.push([+t.toFixed(3), +xf.toFixed(3), +(v * 3.6).toFixed(2), +cy.toFixed(3)]);
      if (tStop !== null || (cy >= CHILD.yEnd) || xf - EGO.len > CHILD.x + 1) break;
      t += q.dt;
    }
    if (q.keep) trace.push([+t.toFixed(3), +xf.toFixed(3), +(v * 3.6).toFixed(2), +cy.toFixed(3)]);
    return { collided, vImpact, minGap: minGap > 1e8 ? null : minGap, tWalk, tVis, tDet, tConf, tOut, tReq, tStop, tEnd: t,
      xStart: CHILD.x - CHILD.r - trigDist - 15, xVisEgo, cyVis, xEnd: xf, trigDist, trace, pass: !collided };
  }

  function sweep(p, speeds, lats) {                              // logical scenario -> grid of concrete runs
    return lats.map(L => speeds.map(s => run(Object.assign({}, p, { vEgo: s, latency: L }))));
  }
  return { run, sweep, visibleFraction, blocked, VAN, CHILD, EGO, rng };
})();
if (typeof module !== 'undefined') module.exports = SimModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3a8a4f', grey: '#e9edf2' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const f2 = (x, d) => (x === null || x === undefined) ? '–' : x.toFixed(d === undefined ? 2 : d);

  (() => {                                                       // Figure 10.2
    const g = $('cl-dyn'); if (!g) return;
    const M = SimModels;
    function draw() {
      const p = { vEgo: +$('cl-v').value, vPed: +$('cl-p').value, latency: +$('cl-l').value, confirm: +$('cl-m').value, mu: +$('cl-mu').value };
      out('cl-v', p.vEgo + ' km/h'); out('cl-p', p.vPed + ' km/h'); out('cl-l', p.latency + ' ms'); out('cl-m', String(p.confirm));
      const m = M.run(Object.assign({ keep: true }, p));
      clear(g);
      // top: bird's-eye view, x from child-42 m to child+6 m
      const X0 = M.CHILD.x - 42, sx = 540 / 48, X = x => 40 + (x - X0) * sx, Y = y => 70 - y * 7.2;
      g.appendChild(mk('rect', { x: 40, y: Y(5.25), width: 540, height: Y(-5.25) - Y(5.25), fill: COL.grey, stroke: 'none' }));
      [1.75, -1.75, -5.25, 5.25].forEach((y, i) => g.appendChild(mk('line', { x1: 40, x2: 580, y1: Y(y), y2: Y(y), stroke: COL.line, 'stroke-width': i === 0 ? 0.8 : 1, 'stroke-dasharray': i === 0 ? '6 5' : null })));
      g.appendChild(mk('rect', { x: X(M.VAN.x0), y: Y(M.VAN.y1), width: (M.VAN.x1 - M.VAN.x0) * sx, height: (M.VAN.y1 - M.VAN.y0) * 7.2, fill: '#c9d1dc', stroke: COL.muted, 'stroke-width': 0.8, rx: 2 }));
      txt(g, X(80), Y(-3.5) + 2.2, 'parked van', { 'font-size': 6 });
      g.appendChild(mk('line', { x1: X(M.CHILD.x), x2: X(M.CHILD.x), y1: Y(M.CHILD.y0), y2: Y(M.CHILD.yEnd), stroke: COL.amber, 'stroke-width': 0.8, 'stroke-dasharray': '2 2' }));
      g.appendChild(mk('circle', { cx: X(M.CHILD.x), cy: Y(M.CHILD.y0), r: 2.6, fill: COL.amber }));
      if (m.xVisEgo !== null) {                                  // sight line at first visibility
        const cx = m.xVisEgo - M.EGO.cam;
        g.appendChild(mk('line', { x1: X(cx), y1: Y(0), x2: X(M.CHILD.x), y2: Y(m.cyVis), stroke: COL.teal, 'stroke-width': 0.9, 'stroke-dasharray': '4 2' }));
        g.appendChild(mk('circle', { cx: X(M.CHILD.x), cy: Y(m.cyVis), r: 2.6, fill: 'none', stroke: COL.teal, 'stroke-width': 1 }));
      }
      const egoBox = (xf, col, lab, dash) => {
        if (X(xf) < 40) return;
        const x0 = Math.max(40, X(xf - M.EGO.len));
        g.appendChild(mk('rect', { x: x0, y: Y(M.EGO.half), width: X(xf) - x0, height: 2 * M.EGO.half * 7.2, fill: 'none', stroke: col, 'stroke-width': 1.1, 'stroke-dasharray': dash || null, rx: 1.5 }));
        if (lab) txt(g, (x0 + X(xf)) / 2, Y(M.EGO.half) - 2.5, lab, { 'font-size': 5.8, fill: col });
      };
      if (m.xVisEgo !== null) egoBox(m.xVisEgo, COL.teal, 'child first visible', '3 2');
      egoBox(m.xEnd, m.collided ? COL.red : COL.green, m.collided ? 'impact' : 'stopped');
      txt(g, 44, 14, 'Bird’s-eye view (camera sight line at the first frame the child is visible)', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6 });
      // bottom: speed over time with events
      const T1 = Math.max(1, m.tEnd - (m.tWalk || 0) + 0.4), t0 = m.tWalk || 0, tx = t => 70 + (t - t0) / T1 * 500, vy = s => 225 - s / 60 * 75;
      g.appendChild(mk('line', { x1: 70, x2: 570, y1: 225, y2: 225, stroke: COL.line }));
      g.appendChild(mk('line', { x1: 70, x2: 70, y1: 150, y2: 225, stroke: COL.line }));
      [0, 20, 40, 60].forEach(s => txt(g, 64, vy(s) + 2, String(s), { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }));
      txt(g, 40, 160, 'km/h', { 'font-size': 5.8, fill: COL.muted });
      for (let k = 0; k <= Math.floor(T1 * 2); k++) txt(g, tx(t0 + k / 2), 234, (k / 2).toFixed(1), { 'font-size': 5.8, fill: COL.muted });
      txt(g, 575, 244, 's after the child starts walking', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted });
      const pts = m.trace.filter(r => r[0] >= t0).map(r => tx(r[0]) + ',' + vy(r[2])).join(' ');
      g.appendChild(mk('polyline', { points: pts, fill: 'none', stroke: COL.ink, 'stroke-width': 1.4 }));
      const ev = [['visible', m.tVis, COL.teal], ['confirmed', m.tConf, COL.teal], ['track out', m.tOut, COL.muted], ['brake req.', m.tReq, COL.amber], [m.collided ? 'impact' : 'stop', m.collided ? m.tEnd : m.tStop, m.collided ? COL.red : COL.green]];
      let lastX = -99, row = 0;
      ev.forEach(e => {
        if (e[1] === null || e[1] === undefined) return;
        const x = tx(e[1]); row = (x - lastX < 46) ? (row + 1) % 3 : 0; lastX = x;
        g.appendChild(mk('line', { x1: x, x2: x, y1: 150, y2: 225, stroke: e[2], 'stroke-width': 0.8, 'stroke-dasharray': '2 2' }));
        txt(g, x + 2, 156 + row * 7.5, e[0], { 'text-anchor': 'start', 'font-size': 5.8, fill: e[2] });
      });
      const verdict = m.collided ? `FAIL: impact at ${f2(m.vImpact, 1)} km/h` : `PASS: stopped ${f2(m.minGap, 2)} m before the child`;
      const dt = (a, b) => (a === null || b === null) ? '–' : ((b - a) * 1000).toFixed(0) + ' ms';
      $('cl-read').innerHTML = `<b>${verdict}.</b> The child starts walking when the car is ${f2(m.trigDist, 1)} m away. ` +
        `It becomes visible ${dt(m.tWalk, m.tVis)} later, the tracker confirms it ${dt(m.tVis, m.tConf)} after that, ` +
        `the track reaches the AEB function ${dt(m.tConf, m.tOut)} later and the brake request follows ${dt(m.tOut, m.tReq)} after that ` +
        `(the AEB requests full braking once the predicted time to reach the child drops below 1.4 s).`;
    }
    on(['cl-v', 'cl-p', 'cl-l', 'cl-m', 'cl-mu'], draw); draw();
  })();

  (() => {                                                       // Figure 10.3
    const g = $('sw-dyn'); if (!g) return;
    const M = SimModels, speeds = [10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60], lats = [0, 50, 100, 150, 200, 250, 300, 350, 400];
    function draw() {
      const p = { vPed: +$('sw-p').value, confirm: +$('sw-m').value, mu: +$('sw-mu').value };
      out('sw-p', p.vPed + ' km/h'); out('sw-m', String(p.confirm));
      const grid = M.sweep(p, speeds, lats);
      clear(g);
      const cw = 44, ch = 19, x0 = 90, y0 = 20;
      let fails = 0;
      grid.forEach((row, i) => row.forEach((m, j) => {
        const x = x0 + j * cw, y = y0 + (lats.length - 1 - i) * ch;
        const fill = m.collided ? (m.vImpact > 20 ? '#e7a59d' : '#f3cfc9') : '#cfe6d5';
        if (m.collided) fails++;
        g.appendChild(mk('rect', { x, y, width: cw - 2, height: ch - 2, fill, stroke: 'none', rx: 2 }));
        txt(g, x + cw / 2 - 1, y + ch / 2 + 2, m.collided ? Math.round(m.vImpact) + '' : (m.minGap === null ? 'clear' : f2(m.minGap, 1)), { 'font-size': 6, fill: m.collided ? COL.red : COL.green });
      }));
      speeds.forEach((s, j) => txt(g, x0 + j * cw + cw / 2 - 1, y0 + lats.length * ch + 9, String(s), { 'font-size': 6, fill: COL.muted }));
      lats.forEach((L, i) => txt(g, x0 - 6, y0 + (lats.length - 1 - i) * ch + ch / 2 + 2, String(L), { 'text-anchor': 'end', 'font-size': 6, fill: COL.muted }));
      txt(g, x0 + speeds.length * cw / 2, y0 + lats.length * ch + 20, 'ego speed, km/h', { 'font-size': 6.2, fill: COL.muted });
      g.appendChild(mk('text', { x: 30, y: y0 + lats.length * ch / 2, 'font-family': F, 'font-size': 6.2, fill: COL.muted, 'text-anchor': 'middle', transform: `rotate(-90 30 ${y0 + lats.length * ch / 2})` }, 'perception latency, ms'));
      $('sw-read').innerHTML = `<b>${fails} of ${speeds.length * lats.length}</b> concrete scenarios fail. Green cells show the remaining gap in metres, red cells the impact speed in km/h (darker above 20 km/h).`;
    }
    on(['sw-p', 'sw-m', 'sw-mu'], draw); draw();
  })();
});
