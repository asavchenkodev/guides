/* Interactive figures of ch/automotive-sensors.html: FMCW explorer (3.2), angle resolution with a virtual array (3.5)
   and dead reckoning during a GNSS outage (6.6). Formulas match experiments/sensor_numbers.py. */
document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', paper: '#ffffff', teal: '#0f8b8d', tealD: '#0b6466',
                tealBg: '#e9f5f5', red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', amber: '#d48a1e',
                amberD: '#9a5c08', amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.6, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: Math.max(0, h), rx: 1.5 }, o || {})));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.6 }, o || {})));
  const path = (g, pts, o) => g.appendChild(mk('path', Object.assign({ d: 'M' + pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' L'), fill: 'none' }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const val = id => { const n = $(id); return n ? (n.type === 'checkbox' ? n.checked : parseFloat(n.value)) : 0; };
  const wire = (ids, fn) => ids.forEach(id => { const n = $(id); if (n) n.addEventListener('input', fn); });
  const out = (id, s) => { const n = document.querySelector('output[for="' + id + '"]'); if (n) n.textContent = s; };
  const c = 299792458, DEG = Math.PI / 180;
  const fmt = (v, d) => (Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(d == null ? 2 : d));

  /* ---------------------------------------------------------------- Figure 3.1: FMCW explorer */
  (() => {
    const g = $('fmcw-dyn');
    if (!g) return;
    const f0 = 77e9, lam = c / f0, idle = 5e-6, fif = 20e6;
    function draw() {
      clear(g);
      const R = val('fm-R'), v = val('fm-v'), B = val('fm-B') * 1e9, Tc = val('fm-T') * 1e-6, N = val('fm-N'), dR2 = val('fm-d');
      const hann = $('fm-win') && $('fm-win').value === 'hann';
      out('fm-R', R + ' m'); out('fm-v', v + ' m/s'); out('fm-B', (B / 1e9).toFixed(2) + ' GHz'); out('fm-T', (Tc * 1e6).toFixed(0) + ' µs');
      out('fm-N', String(N)); out('fm-d', dR2.toFixed(2) + ' m');
      const S = B / Tc, Tr = Tc + idle, tau = 2 * R / c, fb = S * tau, fd = 2 * v / lam;
      const dR = c / (2 * B), Rmax = fif * c / (2 * S), vmax = lam / (4 * Tr), dv = lam / (2 * N * Tr);
      const va = ((v + vmax) % (2 * vmax) + 2 * vmax) % (2 * vmax) - vmax;

      // panel A: chirps to scale
      const ax0 = 40, ax1 = 372, ay0 = 22, ay1 = 112;
      txt(g, 10, 12, 'Transmitted (teal) and received (red) chirps, drawn to scale', { 'font-weight': 700, 'font-size': 7 });
      line(g, ax0, ay1, ax1 + 6, ay1, { stroke: COL.muted, 'stroke-width': 0.8 });
      line(g, ax0, ay1, ax0, ay0 - 4, { stroke: COL.muted, 'stroke-width': 0.8 });
      txt(g, ax0 - 4, ay0 + 3, (f0 / 1e9 + B / 1e9).toFixed(2) + ' GHz', { 'font-size': 5.6, 'text-anchor': 'end', fill: COL.muted });
      txt(g, ax0 - 4, ay1, '77 GHz', { 'font-size': 5.6, 'text-anchor': 'end', fill: COL.muted });
      const T3 = 3 * Tr;
      const X = t => ax0 + t / T3 * (ax1 - ax0), Yf = f => ay1 - f / B * (ay1 - ay0);
      for (let i = 0; i < 3; i++) {
        const t0 = i * Tr;
        path(g, [[X(t0), Yf(0)], [X(t0 + Tc), Yf(B)], [X(t0 + Tc), Yf(0)], [X(t0 + Tr), Yf(0)]], { stroke: COL.teal, 'stroke-width': 1.2 });
        path(g, [[X(t0 + tau), Yf(0)], [X(t0 + tau + Tc), Yf(B)], [X(t0 + tau + Tc), Yf(0)]], { stroke: COL.red, 'stroke-width': 1, 'stroke-dasharray': '3 2' });
      }
      txt(g, (ax0 + ax1) / 2, ay1 + 10, `time: 3 chirps of ${(Tc * 1e6).toFixed(0)} µs ramp + ${(idle * 1e6).toFixed(0)} µs reset = ${(T3 * 1e6).toFixed(0)} µs`, { 'font-size': 5.8, 'text-anchor': 'middle', fill: COL.muted });
      // zoom inset
      const zx0 = 392, zx1 = 548, zy0 = 22, zy1 = 112;
      rect(g, zx0, zy0, zx1 - zx0, zy1 - zy0, { fill: COL.paper, stroke: COL.muted, 'stroke-width': 0.7 });
      txt(g, (zx0 + zx1) / 2, 12, 'Zoom into one ramp', { 'font-weight': 700, 'font-size': 7, 'text-anchor': 'middle' });
      const win = Math.max(4 * tau, 0.05e-6), tm = Tc / 2;
      const Zx = t => zx0 + 8 + (t - (tm - win / 2)) / win * (zx1 - zx0 - 16);
      const fwin = S * win, fm = S * tm;
      const Zy = f => zy1 - 8 - (f - (fm - fwin / 2)) / fwin * (zy1 - zy0 - 16);
      const ta = tm - win / 2, tb = tm + win / 2;
      path(g, [[Zx(ta), Zy(S * ta)], [Zx(tb), Zy(S * tb)]], { stroke: COL.teal, 'stroke-width': 1.3 });
      path(g, [[Zx(ta), Zy(S * (ta - tau))], [Zx(tb), Zy(S * (tb - tau))]], { stroke: COL.red, 'stroke-width': 1.1, 'stroke-dasharray': '3 2' });
      const tq = tm;
      line(g, Zx(tq), Zy(S * tq), Zx(tq), Zy(S * (tq - tau)), { stroke: COL.ink, 'stroke-width': 0.9 });
      line(g, Zx(tq - tau), Zy(S * (tq - tau)) + 6, Zx(tq), Zy(S * (tq - tau)) + 6, { stroke: COL.amber, 'stroke-width': 0.9 });
      txt(g, Zx(tq) + 3, (Zy(S * tq) + Zy(S * (tq - tau))) / 2 + 2, 'f_b = ' + fmt(fb / 1e6, 2) + ' MHz', { 'font-size': 6, fill: COL.ink, 'font-weight': 700 });
      txt(g, Zx(tq - tau / 2), Zy(S * (tq - tau)) + 14, 'τ = ' + fmt(tau * 1e9, 1) + ' ns', { 'font-size': 6, fill: COL.amberD, 'text-anchor': 'middle' });

      // panel B: range spectrum around the targets
      const bx0 = 40, bx1 = 300, by0 = 150, by1 = 232;
      txt(g, 10, by0 - 12, 'Range FFT around the target, with a second target ' + dR2.toFixed(2) + ' m behind it', { 'font-weight': 700, 'font-size': 7 });
      const lo = R - 4 * dR, hi = R + dR2 + 4 * dR;
      const M = 96;
      const fb1 = 2 * S * R / c, fb2 = 2 * S * (R + dR2) / c;
      const pts = [];
      let pk = 0;
      const spec = [];
      for (let i = 0; i <= 260; i++) {
        const Rq = lo + (hi - lo) * i / 260, fq = 2 * S * Rq / c;
        // the two echoes have unrelated phases: add their powers (the average over random phases)
        let r1 = 0, i1 = 0, r2 = 0, i2 = 0, ws = 0;
        for (let n = 0; n < M; n++) {
          const t = (n + 0.5) / M * Tc;
          const w = hann ? 0.5 - 0.5 * Math.cos(2 * Math.PI * (n + 0.5) / M) : 1;
          const p1 = 2 * Math.PI * (fb1 - fq) * t, p2 = 2 * Math.PI * (fb2 - fq) * t;
          r1 += w * Math.cos(p1); i1 += w * Math.sin(p1); r2 += w * Math.cos(p2); i2 += w * Math.sin(p2); ws += w;
        }
        const a = Math.sqrt(r1 * r1 + i1 * i1 + r2 * r2 + i2 * i2) / ws;
        spec.push([Rq, a]); pk = Math.max(pk, a);
      }
      const BX = r => bx0 + (r - lo) / (hi - lo) * (bx1 - bx0);
      const BY = a => by1 - Math.max(0, 20 * Math.log10(Math.max(a / pk, 1e-3)) + 30) / 30 * (by1 - by0);
      line(g, bx0, by1, bx1, by1, { stroke: COL.muted, 'stroke-width': 0.8 });
      line(g, bx0, by0, bx0, by1, { stroke: COL.muted, 'stroke-width': 0.8 });
      [0, -10, -20].forEach(db => { const y = by1 - (db + 30) / 30 * (by1 - by0); line(g, bx0, y, bx1, y, { stroke: COL.line, 'stroke-width': 0.4, 'stroke-dasharray': '1 2' }); txt(g, bx0 - 3, y + 2, db + ' dB', { 'font-size': 5.4, 'text-anchor': 'end', fill: COL.muted }); });
      path(g, spec.map(([r, a]) => [BX(r), BY(a)]), { stroke: COL.teal, 'stroke-width': 1.2 });
      [R, R + dR2].forEach(r => line(g, BX(r), by0, BX(r), by1, { stroke: COL.red, 'stroke-width': 0.7, 'stroke-dasharray': '2 2' }));
      txt(g, bx0, by1 + 9, lo.toFixed(2) + ' m', { 'font-size': 5.6, fill: COL.muted });
      txt(g, bx1, by1 + 9, hi.toFixed(2) + ' m', { 'font-size': 5.6, fill: COL.muted, 'text-anchor': 'end' });
      // resolved? find dip between the two true positions
      let mn = Infinity, a1 = 0, a2 = 0;
      spec.forEach(([r, a]) => { if (r > R && r < R + dR2) mn = Math.min(mn, a); if (Math.abs(r - R) < (hi - lo) / 260) a1 = a; if (Math.abs(r - R - dR2) < (hi - lo) / 260) a2 = a; });
      const resolved = dR2 > 0 && mn * mn < 0.85 * Math.min(a1 || pk, a2 || pk) ** 2;
      txt(g, (bx0 + bx1) / 2, by1 + 20, resolved ? 'two peaks: resolved' : 'one peak: the two targets merge', { 'font-size': 6.6, 'text-anchor': 'middle', fill: resolved ? COL.greenD : COL.red, 'font-weight': 700 });

      // panel C: where the target lands on the range and velocity axes
      const cx0 = 330, cx1 = 548;
      txt(g, cx0, by0 - 12, 'Range axis (0 to maximum range)', { 'font-weight': 700, 'font-size': 7 });
      const RX = r => cx0 + Math.min(r, Rmax * 1.25) / (Rmax * 1.25) * (cx1 - cx0);
      rect(g, cx0, by0 - 2, RX(Rmax) - cx0, 10, { fill: COL.tealBg, stroke: COL.teal, 'stroke-width': 0.6 });
      rect(g, RX(Rmax), by0 - 2, cx1 - RX(Rmax), 10, { fill: COL.redBg, stroke: COL.red, 'stroke-width': 0.6 });
      txt(g, RX(Rmax) - 2, by0 + 17, 'R_max ' + fmt(Rmax, 1) + ' m', { 'font-size': 5.8, 'text-anchor': 'end', fill: COL.tealD });
      txt(g, cx1, by0 + 17, 'beyond IF', { 'font-size': 5.8, 'text-anchor': 'end', fill: COL.red });
      const rx = RX(R);
      g.appendChild(mk('path', { d: `M${rx},${by0 - 4} l-3.5,-6 l7,0 z`, fill: R > Rmax ? COL.red : COL.ink }));
      txt(g, cx0, by0 + 40, 'Velocity axis (±v_max), target ' + (Math.abs(v) > vmax ? 'folds' : 'in range'), { 'font-weight': 700, 'font-size': 7 });
      const vy = by0 + 50;
      const VX = u => cx0 + (u + vmax) / (2 * vmax) * (cx1 - cx0);
      rect(g, cx0, vy, cx1 - cx0, 10, { fill: COL.navyBg, stroke: COL.ink, 'stroke-width': 0.6 });
      line(g, VX(0), vy - 2, VX(0), vy + 12, { stroke: COL.ink, 'stroke-width': 0.6 });
      txt(g, cx0, vy + 19, '−' + fmt(vmax, 1), { 'font-size': 5.8, fill: COL.muted });
      txt(g, cx1, vy + 19, '+' + fmt(vmax, 1) + ' m/s', { 'font-size': 5.8, fill: COL.muted, 'text-anchor': 'end' });
      g.appendChild(mk('path', { d: `M${VX(va)},${vy - 2} l-3.5,-6 l7,0 z`, fill: Math.abs(v) > vmax ? COL.red : COL.ink }));
      if (Math.abs(v) > vmax) txt(g, VX(va), vy - 10, 'reads ' + va.toFixed(1), { 'font-size': 5.8, fill: COL.red, 'text-anchor': 'middle' });

      const p = $('fm-read');
      if (p) p.innerHTML = `Slope ${fmt(S / 1e12, 1)} MHz/µs · beat ${fmt(fb / 1e6, 2)} MHz (${fmt(fb * Tc, 0)} cycles per ramp) · ` +
        `range resolution c/2B = <b>${fmt(dR * 100, 1)} cm</b> · maximum range at a 20 MHz IF = <b>${fmt(Rmax, 0)} m</b>${R > Rmax ? ' (target filtered out)' : ''} · ` +
        `Doppler ${fmt(fd / 1e3, 1)} kHz, phase step ${fmt(4 * Math.PI * v * Tr / lam / DEG, 0)}° per chirp · v_max = λ/4T = <b>±${fmt(vmax, 1)} m/s</b> · ` +
        `velocity resolution λ/2NT = <b>${fmt(dv, 2)} m/s</b> · frame ${fmt(N * Tr * 1e3, 2)} ms.`;
    }
    wire(['fm-R', 'fm-v', 'fm-B', 'fm-T', 'fm-N', 'fm-d', 'fm-win'], draw);
    if ($('fm-win')) $('fm-win').addEventListener('change', draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 3.4: angle resolution */
  (() => {
    const g = $('angle-dyn');
    if (!g) return;
    function draw() {
      clear(g);
      const N = val('an-N'), th = val('an-th'), sep = val('an-sep');
      out('an-N', String(N)); out('an-th', th + '°'); out('an-sep', sep + '°');
      const t1 = th - sep / 2, t2 = th + sep / 2;
      // array strip
      txt(g, 10, 12, N + ' virtual channels, λ/2 = 1.95 mm apart: aperture ' + ((N - 1) * 1.947).toFixed(0) + ' mm', { 'font-weight': 700, 'font-size': 7 });
      const shown = Math.min(N, 96), dx = Math.min(10, 520 / shown);
      for (let k = 0; k < shown; k++) g.appendChild(mk('circle', { cx: 20 + k * dx, cy: 24, r: Math.min(2.2, dx * 0.35), fill: COL.navyBg, stroke: COL.ink, 'stroke-width': 0.5 }));
      if (N > shown) txt(g, 20 + shown * dx + 4, 26, '… ' + N, { 'font-size': 6, fill: COL.muted });
      // spectrum
      const x0 = 46, x1 = 548, y0 = 46, y1 = 214, amin = -90, amax = 90;
      const X = a => x0 + (a - amin) / (amax - amin) * (x1 - x0);
      const Y = db => y1 - (Math.max(db, -35) + 35) / 35 * (y1 - y0);
      line(g, x0, y1, x1, y1, { stroke: COL.muted, 'stroke-width': 0.8 });
      line(g, x0, y0, x0, y1, { stroke: COL.muted, 'stroke-width': 0.8 });
      for (let a = -90; a <= 90; a += 30) { line(g, X(a), y1, X(a), y1 + 3, { stroke: COL.muted }); txt(g, X(a), y1 + 11, a + '°', { 'font-size': 6, 'text-anchor': 'middle', fill: COL.muted }); }
      [0, -10, -20, -30].forEach(db => { line(g, x0, Y(db), x1, Y(db), { stroke: COL.line, 'stroke-width': 0.4, 'stroke-dasharray': '1 2' }); txt(g, x0 - 3, Y(db) + 2, db + ' dB', { 'font-size': 5.6, 'text-anchor': 'end', fill: COL.muted }); });
      txt(g, (x0 + x1) / 2, y1 + 22, 'azimuth', { 'font-size': 6.4, 'text-anchor': 'middle' });
      const s1 = Math.sin(t1 * DEG), s2 = Math.sin(t2 * DEG);
      const spec = [];
      let pk = 0;
      for (let i = 0; i <= 720; i++) {
        const a = amin + (amax - amin) * i / 720, s = Math.sin(a * DEG);
        let r1 = 0, i1 = 0, r2 = 0, i2 = 0;
        for (let k = 0; k < N; k++) {
          const p1 = Math.PI * k * (s1 - s), p2 = Math.PI * k * (s2 - s);
          r1 += Math.cos(p1); i1 += Math.sin(p1); r2 += Math.cos(p2); i2 += Math.sin(p2);
        }
        const v = Math.sqrt(r1 * r1 + i1 * i1 + r2 * r2 + i2 * i2);
        spec.push([a, v]); pk = Math.max(pk, v);
      }
      [t1, t2].forEach(a => line(g, X(a), y0, X(a), y1, { stroke: COL.red, 'stroke-width': 0.8, 'stroke-dasharray': '2 2' }));
      path(g, spec.map(([a, v]) => [X(a), Y(20 * Math.log10(Math.max(v / pk, 1e-4)))]), { stroke: COL.teal, 'stroke-width': 1.2 });
      let mn = Infinity, v1 = 0, v2 = 0;
      spec.forEach(([a, v]) => { if (a > t1 && a < t2) mn = Math.min(mn, v); if (Math.abs(a - t1) <= 0.125) v1 = Math.max(v1, v); if (Math.abs(a - t2) <= 0.125) v2 = Math.max(v2, v); });
      const resolved = mn * mn < 0.85 * Math.min(v1, v2) ** 2;
      const res = 2 / (N * Math.cos(th * DEG)) / DEG, bw = 0.886 * 2 / (N * Math.cos(th * DEG)) / DEG;
      const acc = bw / (1.6 * Math.sqrt(2 * 100));
      txt(g, X(th), y0 - 4, resolved ? 'two peaks: resolved' : 'one peak: merged into one detection', { 'font-size': 7, 'text-anchor': 'middle', 'font-weight': 700, fill: resolved ? COL.greenD : COL.red });
      const p = $('an-read');
      if (p) p.innerHTML = `Resolution ≈ 2/(N·cos θ) rad = <b>${res.toFixed(1)}°</b> at ${th}°; separation ${sep}°: <b>${resolved ? 'resolved' : 'not resolved'}</b>. ` +
        `A single target at 20 dB SNR is still located to about <b>${acc.toFixed(2)}°</b> (beamwidth / (1.6·√(2·SNR))): accuracy is much finer than resolution.`;
    }
    wire(['an-N', 'an-th', 'an-sep'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 6.2: dead reckoning */
  (() => {
    const g = $('dr-dyn');
    if (!g) return;
    function draw() {
      clear(g);
      const T = val('dr-T'), v = val('dr-v'), gd = val('dr-g'), am = val('dr-a'), sc = val('dr-s');
      out('dr-T', T + ' s'); out('dr-v', v + ' m/s (' + Math.round(v * 3.6) + ' km/h)'); out('dr-g', gd + ' °/h'); out('dr-a', am + ' mg'); out('dr-s', sc + ' %');
      const bg = gd * DEG / 3600, ba = am * 9.81e-3, gr = 9.81;
      const wScale = t => sc / 100 * v * t, wHead = t => 0.5 * v * bg * t * t;
      const wheel = t => Math.hypot(wScale(t), wHead(t));
      const iAlong = t => 0.5 * ba * t * t + gr * bg * t * t * t / 6;
      const imu = t => Math.hypot(iAlong(t), wHead(t));
      const x0 = 50, x1 = 470, y0 = 18, y1 = 212, l0 = -2, l1 = 3;
      const X = t => x0 + t / T * (x1 - x0);
      const Y = e => y1 - (Math.log10(Math.max(e, 1e-2)) - l0) / (l1 - l0) * (y1 - y0);
      line(g, x0, y1, x1, y1, { stroke: COL.muted, 'stroke-width': 0.8 });
      line(g, x0, y0, x0, y1, { stroke: COL.muted, 'stroke-width': 0.8 });
      [[0.01, '1 cm'], [0.1, '10 cm'], [1, '1 m'], [10, '10 m'], [100, '100 m'], [1000, '1 km']].forEach(([e, s]) => {
        line(g, x0, Y(e), x1, Y(e), { stroke: COL.line, 'stroke-width': 0.4, 'stroke-dasharray': '1 2' });
        txt(g, x0 - 4, Y(e) + 2, s, { 'font-size': 6, 'text-anchor': 'end', fill: COL.muted });
      });
      const step = T <= 30 ? 5 : T <= 90 ? 15 : 30;
      for (let t = 0; t <= T + 1e-9; t += step) { line(g, X(t), y1, X(t), y1 + 3, { stroke: COL.muted }); txt(g, X(t), y1 + 11, String(t), { 'font-size': 6, 'text-anchor': 'middle', fill: COL.muted }); }
      txt(g, (x0 + x1) / 2, y1 + 22, 'seconds since GNSS was lost (biases were estimated just before)', { 'font-size': 6.4, 'text-anchor': 'middle' });
      [[0.5, 'lane-level need ≈ 0.5 m'], [1.75, 'half a lane']].forEach(([e, s]) => {
        line(g, x0, Y(e), x1, Y(e), { stroke: COL.amber, 'stroke-width': 0.7, 'stroke-dasharray': '4 2' });
        txt(g, x0 + 4, Y(e) - 2, s, { 'font-size': 5.8, fill: COL.amberD });
      });
      const ts = Array.from({ length: 121 }, (_, i) => T * Math.max(i, 0.5) / 120);
      const curve = (fn, col, dash, sw) => path(g, ts.map(t => [X(t), Y(fn(t))]), { stroke: col, 'stroke-width': sw || 1.3, 'stroke-dasharray': dash || 'none' });
      curve(wScale, COL.teal, '2 2', 0.8);
      curve(wHead, COL.violet, '2 2', 0.8);
      curve(wheel, COL.teal, null, 1.6);
      curve(t => 0.5 * ba * t * t, COL.red, '2 2', 0.8);
      curve(imu, COL.red, null, 1.6);
      const lx = x1 + 8;
      const lab = (y, col, s, s2, dash) => { line(g, lx, y - 2, lx + 12, y - 2, { stroke: col, 'stroke-width': dash ? 0.8 : 1.6, 'stroke-dasharray': dash ? '2 2' : 'none' }); txt(g, lx + 15, y, s, { 'font-size': 6, fill: col, 'font-weight': dash ? 400 : 700 }); if (s2) txt(g, lx + 15, y + 8, s2, { 'font-size': 5.6, fill: COL.muted }); };
      lab(28, COL.teal, 'wheels + gyro', 'total');
      lab(48, COL.teal, 'wheel scale: ∝ t', null, true);
      lab(62, COL.violet, 'gyro → heading: ∝ t²', null, true);
      lab(84, COL.red, 'IMU only', 'total');
      lab(104, COL.red, 'accel bias: ∝ t²', null, true);
      txt(g, lx, 122, 'gyro → tilt → gravity', { 'font-size': 5.6, fill: COL.muted });
      txt(g, lx, 130, 'leak: ∝ t³', { 'font-size': 5.6, fill: COL.muted });
      const p = $('dr-read');
      if (p) p.innerHTML = `After ${T} s at ${v} m/s (${(v * T / 1000).toFixed(2)} km): wheels + gyro <b>${fmt(wheel(T), 1)} m</b> ` +
        `(${fmt(wScale(T), 1)} m along the road from the scale error, ${fmt(wHead(T), 1)} m sideways from a heading error of ${(gd / 3600 * T).toFixed(2)}°); ` +
        `IMU alone <b>${fmt(imu(T), 1)} m</b>.`;
    }
    wire(['dr-T', 'dr-v', 'dr-g', 'dr-a', 'dr-s'], draw);
    draw();
  })();
});
