/* Interactive figures of ch/planning-control.html: Figure 7.2 lane-change duration vs gaps,
   Figure 10.2 pure pursuit look-ahead and latency, Figure 11.2 RSS safe distance. */
var PcModels = (function () {
  const L = 2.8, LANE = 3.5, CAR_L = 4.7, CAR_W = 1.9;
  function quintic(D, T, t) {                       // lateral offset, velocity, accel, jerk of a rest-to-rest quintic
    const u = Math.min(Math.max(t / T, 0), 1);
    const inside = t > 0 && t < T ? 1 : 0;
    return {
      d: D * (10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5),
      v: inside * D * (30 * u ** 2 - 60 * u ** 3 + 30 * u ** 4) / T,
      a: inside * D * (60 * u - 180 * u ** 2 + 120 * u ** 3) / (T * T),
      j: inside * D * (60 - 360 * u + 360 * u ** 2) / (T ** 3)
    };
  }
  /* Lane change: ego 27.8 m/s in the right lane, a slower car ahead (22 m/s, leadGap m bumper to bumper),
     a faster car in the target lane (32 m/s) rearGap m behind. Duration T. */
  function laneChange(p) {
    const ve = 27.8, vl = 22.0, vr = 32.0, T = p.T, dt = 0.02;
    const enter = LANE - (LANE / 2 + CAR_W / 2);     // ego starts to occupy the target lane (0.8 m)
    const leave = LANE / 2 + CAR_W / 2;              // ego has left its own lane (2.7 m)
    let aMax = 0, jMax = 0, minLead = 1e9, tEnter = null, tLeave = null;
    for (let t = 0; t <= T + 1e-9; t += dt) {
      const q = quintic(LANE, T, t);
      aMax = Math.max(aMax, Math.abs(q.a)); jMax = Math.max(jMax, Math.abs(q.j));
      if (q.d < leave) minLead = Math.min(minLead, p.leadGap + (vl - ve) * t);
      else if (tLeave === null) tLeave = t;
      if (q.d > enter && tEnter === null) tEnter = t;
    }
    const gapEnter = p.rearGap + (ve - vr) * tEnter;  // bumper gap to the rear car when ego enters its lane
    const room = gapEnter - 1.0 * ve;                 // rear car may not be pushed under a 1 s time gap
    const aRear = room > 0 ? (vr - ve) ** 2 / (2 * room) : Infinity;
    const okComfort = aMax <= 2.0, okLead = minLead >= 10, okRear = aRear <= 3.0;
    return { aMax, jMax, minLead, tEnter, tLeave, gapEnter, aRear, okComfort, okLead, okRear, ve, vl, vr,
             dist: ve * T, ok: okComfort && okLead && okRear };
  }
  /* Pure pursuit on a kinematic bicycle following a 3.5 m lane change spread over 80 m of road (about 2.9 s at 100 km/h). */
  function pathY(x) { return quintic(LANE, 80, x - 60).d; }
  function purePursuit(p) {
    const v = p.v, ld = p.ld, delay = p.delay, dt = 0.01, lag = 0.1;   // steering actuator: first-order lag 0.1 s
    const nDelay = Math.round(delay / dt), buf = [];
    let endErr = 0, x = 0, y = 0.5, psi = 0, delta = 0, maxOver = 0, se = 0, n = 0, aMax = 0, maxErr = 0;
    const tr = [];
    for (let k = 0; x < 380; k++) {
      // look-ahead point: on the path at distance ld ahead of the rear axle (search along x)
      let gx = x + ld;
      for (let i = 0; i < 30; i++) { const dx = gx - x, dy = pathY(gx) - y; gx += (ld - Math.hypot(dx, dy)) * 0.9; }
      const ax = gx - x, ay = pathY(gx) - y;
      const alpha = Math.atan2(ay, ax) - psi;
      let cmd = Math.atan2(2 * L * Math.sin(alpha), ld);
      cmd = Math.max(-0.5, Math.min(0.5, cmd));
      buf.push(cmd);
      const applied = buf.length > nDelay ? buf.shift() : 0;
      delta += (applied - delta) * dt / lag;
      x += v * Math.cos(psi) * dt; y += v * Math.sin(psi) * dt; psi += v / L * Math.tan(delta) * dt;
      const e = y - pathY(x);
      se += e * e; n++; if (x > 40) maxErr = Math.max(maxErr, Math.abs(e));
      if (x > 180) maxOver = Math.max(maxOver, y - LANE);
      aMax = Math.max(aMax, Math.abs(v * v / L * Math.tan(delta)));
      if (k % 10 === 0) tr.push([x, y, delta]);
      if (x > 330) endErr = Math.max(endErr, Math.abs(e));
      if (k > 200000 || Math.abs(y) > 30) break;
    }
    return { tr, rms: Math.sqrt(se / n), maxErr, maxOver, aMax, endErr, unstable: endErr > 0.2 || Math.abs(y - LANE) > 3 };
  }
  /* RSS longitudinal minimum safe distance (Shalev-Shwartz et al. 2017). */
  function rss(vr, vf, rho, aAcc, bMin, bMax) {
    const v2 = vr + rho * aAcc;
    return Math.max(0, vr * rho + 0.5 * aAcc * rho * rho + v2 * v2 / (2 * bMin) - vf * vf / (2 * bMax));
  }
  return { quintic, laneChange, pathY, purePursuit, rss, LANE, CAR_L };
})();
if (typeof module !== 'undefined') module.exports = PcModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3f8f4f', grey: '#eef1f5' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const ln = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const poly = (g, pts, o) => g.appendChild(mk('polyline', Object.assign({ points: pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.4 }, o || {})));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: w, height: h, rx: 1 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const M = PcModels;

  (() => {                                          // Figure 7.2 lane change
    const g = $('lc-dyn'); if (!g) return;
    function draw() {
      const T = +$('lc-T').value, rearGap = +$('lc-rear').value, leadGap = +$('lc-lead').value;
      out('lc-T', T.toFixed(1) + ' s'); out('lc-rear', rearGap + ' m'); out('lc-lead', leadGap + ' m');
      const r = M.laneChange({ T, rearGap, leadGap });
      clear(g);
      // top view: s from -60 to 260 m -> x 40..590 ; lanes: right lane centre d=0 at y=110, left lane d=3.5 at y=62
      const X = s => 40 + (s + 60) * 550 / 320, Y = d => 110 - d * 48 / 3.5;
      rect(g, 40, 38, 550, 96, { fill: COL.grey, stroke: 'none' });
      ln(g, 40, 38, 590, 38, { stroke: COL.muted }); ln(g, 40, 134, 590, 134, { stroke: COL.muted });
      ln(g, 40, 86, 590, 86, { stroke: COL.muted, 'stroke-dasharray': '6 5' });
      txt(g, 36, 64, 'target lane', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      txt(g, 36, 112, 'ego lane', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      for (let s = -50; s <= 250; s += 50) { ln(g, X(s), 134, X(s), 138, { stroke: COL.muted }); txt(g, X(s), 145, s + ' m', { fill: COL.muted, 'font-size': 5.8 }); }
      const pts = []; for (let t = 0; t <= T + 2; t += 0.05) pts.push([X(r.ve * t), Y(M.quintic(M.LANE, T, t).d)]);
      poly(g, pts, { stroke: COL.teal, 'stroke-width': 1.6 });
      const car = (s, d, c, lab, t) => {
        const x = X(s), y = Y(d);
        if (x < 40 || x > 590 - 8) return;
        rect(g, x - 8, y - 4, 8, 8, { fill: c, stroke: 'none', opacity: t === 0 ? 1 : 0.55 });
        if (lab) txt(g, x - 4, y - 7, lab, { 'font-size': 5.6, fill: c });
      };
      const tmax = Math.ceil(T);
      for (let t = 0; t <= tmax; t++) {
        car(r.ve * t, M.quintic(M.LANE, T, t).d, COL.teal, t + ' s', t);
        car(leadGap + M.CAR_L + r.vl * t, 0, COL.amber, t === 0 ? 'slow car' : t + '', t);
        car(-rearGap + r.vr * t, M.LANE, COL.red, t === 0 ? 'fast car' : t + '', t);
      }
      // lateral acceleration over time
      const x0 = 70, x1 = 590, y0 = 240, yh = 70, tm = 8;
      const XT = t => x0 + t * (x1 - x0) / tm, YA = a => y0 - yh / 2 - a * (yh / 2) / 3;
      ln(g, x0, YA(0), x1, YA(0), { stroke: COL.muted });
      for (const a of [2, -2]) { ln(g, x0, YA(a), x1, YA(a), { stroke: COL.red, 'stroke-dasharray': '3 3' }); }
      txt(g, x0 - 4, YA(2) + 2, '+2 m/s²', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.red });
      txt(g, x0 - 4, YA(-2) + 2, '−2 m/s²', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.red });
      for (let t = 0; t <= tm; t += 1) txt(g, XT(t), y0 + 9, t + ' s', { fill: COL.muted, 'font-size': 5.8 });
      txt(g, x0 - 4, YA(0) + 2, '0', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted });
      txt(g, (x0 + x1) / 2, 166, 'lateral acceleration of the ego car (dashed: comfort limit used here)', { fill: COL.muted, 'font-size': 6 });
      const ap = []; for (let t = 0; t <= tm; t += 0.04) ap.push([XT(t), YA(M.quintic(M.LANE, T, t).a)]);
      poly(g, ap, { stroke: r.okComfort ? COL.teal : COL.red });
      const f = (v, n) => isFinite(v) ? v.toFixed(n) : '∞';
      $('lc-read').innerHTML = `Peak lateral acceleration <b>${r.aMax.toFixed(2)} m/s²</b>, peak jerk ${r.jMax.toFixed(2)} m/s³, ${r.dist.toFixed(0)} m of road. ` +
        `Closest gap to the slow car while still in its lane: <b>${r.minLead.toFixed(1)} m</b> ${r.okLead ? '(fine)' : '(too close, under 10 m)'}. ` +
        `The fast car is ${r.gapEnter.toFixed(1)} m behind when the ego car enters its lane at ${r.tEnter.toFixed(1)} s and would have to brake at ` +
        `<b>${f(r.aRear, 1)} m/s²</b> to keep a 1 s gap ${r.okRear ? '(acceptable)' : '(more than 3 m/s²: do not go)'}. ` +
        (r.ok ? 'Verdict: this lane change is acceptable.' : 'Verdict: reject this candidate.');
    }
    on(['lc-T', 'lc-rear', 'lc-lead'], draw); draw();
  })();

  (() => {                                          // Figure 10.2 pure pursuit
    const g = $('pp-dyn'); if (!g) return;
    function draw() {
      const ld = +$('pp-ld').value, delay = +$('pp-delay').value / 1000, v = +$('pp-v').value;
      out('pp-ld', ld + ' m'); out('pp-delay', Math.round(delay * 1000) + ' ms'); out('pp-v', Math.round(v * 3.6) + ' km/h');
      const r = M.purePursuit({ ld, delay, v });
      clear(g);
      const X = x => 40 + x * 550 / 380, Y = y => 130 - y * 20;
      for (const yy of [-1.75, 1.75, 5.25]) ln(g, 40, Y(yy), 590, Y(yy), { stroke: COL.muted, 'stroke-dasharray': yy === 1.75 ? '6 5' : null });
      for (let x = 0; x <= 350; x += 50) txt(g, X(x), 172, x + ' m', { fill: COL.muted, 'font-size': 5.8 });
      txt(g, 36, Y(0) + 2, 'y = 0', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted });
      txt(g, 36, Y(3.5) + 2, 'y = 3.5 m', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted });
      const ref = []; for (let x = 0; x <= 380; x += 2) ref.push([X(x), Y(M.pathY(x))]);
      poly(g, ref, { stroke: COL.line, 'stroke-width': 3 });
      poly(g, r.tr.filter(p => p[0] <= 380).map(p => [X(p[0]), Math.max(20, Math.min(190, Y(p[1])))]), { stroke: r.unstable ? COL.red : COL.teal, 'stroke-width': 1.4 });
      txt(g, 315, 14, 'grey: reference path · line: car (lateral scale ×37)', { fill: COL.muted, 'font-size': 6 });
      $('pp-read').innerHTML = r.unstable ? `<b>Unstable:</b> with ${ld} m look-ahead and ${Math.round(delay * 1000)} ms delay at ${Math.round(v * 3.6)} km/h the steering loop does not settle: the car keeps weaving or leaves the lane.` :
        `RMS lateral error <b>${r.rms.toFixed(2)} m</b>, worst ${r.maxErr.toFixed(2)} m, overshoot past the new lane centre <b>${Math.max(0, r.maxOver).toFixed(2)} m</b>, peak lateral acceleration ${r.aMax.toFixed(2)} m/s².`;
    }
    on(['pp-ld', 'pp-delay', 'pp-v'], draw); draw();
  })();

  (() => {                                          // Figure 11.2 RSS
    const g = $('rss-dyn'); if (!g) return;
    function draw() {
      const rho = +$('rss-rho').value, bMin = +$('rss-b').value, kmh = +$('rss-v').value;
      out('rss-rho', rho.toFixed(1) + ' s'); out('rss-b', bMin.toFixed(1) + ' m/s²'); out('rss-v', kmh + ' km/h');
      clear(g);
      const x0 = 60, x1 = 580, y0 = 170, y1 = 20, vmax = 150, dmax = 200;
      const X = k => x0 + k * (x1 - x0) / vmax, Y = d => y0 - Math.min(d, dmax) * (y0 - y1) / dmax;
      ln(g, x0, y0, x1, y0, { stroke: COL.muted }); ln(g, x0, y0, x0, y1, { stroke: COL.muted });
      for (let k = 0; k <= vmax; k += 25) txt(g, X(k), y0 + 9, k + ' km/h', { fill: COL.muted, 'font-size': 5.8 });
      for (let d = 0; d <= dmax; d += 50) { txt(g, x0 - 4, Y(d) + 2, d + ' m', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 }); if (d) ln(g, x0, Y(d), x1, Y(d), { stroke: COL.grey }); }
      const pr = [], p2 = [];
      for (let k = 0; k <= vmax; k += 2) { const v = k / 3.6; pr.push([X(k), Y(M.rss(v, v, rho, 2, bMin, 8))]); p2.push([X(k), Y(2 * v)]); }
      poly(g, p2, { stroke: COL.muted, 'stroke-dasharray': '4 3' });
      poly(g, pr, { stroke: COL.teal, 'stroke-width': 1.6 });
      txt(g, X(140), Y(2 * 140 / 3.6) + 10, '2-second rule', { fill: COL.muted, 'font-size': 6, 'text-anchor': 'end' });
      const v = kmh / 3.6, d = M.rss(v, v, rho, 2, bMin, 8);
      g.appendChild(mk('circle', { cx: X(kmh), cy: Y(d), r: 3, fill: COL.red }));
      txt(g, X(kmh), Y(d) - 6, d.toFixed(0) + ' m', { fill: COL.red, 'font-size': 6.4 });
      $('rss-read').innerHTML = `At ${kmh} km/h behind a car at the same speed, RSS requires <b>${d.toFixed(0)} m</b>, a time gap of <b>${(d / Math.max(v, 0.1)).toFixed(2)} s</b> ` +
        `(the 2-second rule gives ${(2 * v).toFixed(0)} m). The lead car is assumed to brake at up to 8 m/s², the ego car accelerates at up to 2 m/s² during the response time and then brakes at least at ${bMin.toFixed(1)} m/s².`;
    }
    on(['rss-rho', 'rss-b', 'rss-v'], draw); draw();
  })();
});
