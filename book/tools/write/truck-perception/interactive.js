/* Interactive figures of ch/truck-perception.html:
   Figure 4.2 articulation angle vs what the nearside class II camera view shows (trailer-following panning);
   Figure 5.2 BSIS timing: truck and cyclist speeds vs where the cyclist is at the first/last point of information;
   Figure 6.4 swept path of a tractor-semitrailer in a 90 degree right turn and a cyclist waiting on the inside. */
var TruckModels = (function () {
  const D = Math.PI / 180;
  // Tractor-semitrailer geometry (metres), tractor frame: x forward from the cab front, y to the left.
  const G = { L1: 3.6, a: 0.5, kingX: -4.55, trFront: 1.6, trRear: 12.0, trHalfW: 1.275, cabHalfW: 1.25,
    cam: { x: -0.4, y: -1.55 }, cabRear: { x: -2.3, y: -1.25 } };
  const rot = (p, ang) => ({ x: p.x * Math.cos(ang) - p.y * Math.sin(ang), y: p.x * Math.sin(ang) + p.y * Math.cos(ang) });

  // Trailer corners in the tractor frame for articulation theta (deg, positive = tractor turned left vs trailer).
  function trailerCorners(thetaDeg) {
    const h = -thetaDeg * D, k = { x: G.kingX, y: 0 };
    return [[G.trFront, G.trHalfW], [G.trFront, -G.trHalfW], [-G.trRear, -G.trHalfW], [-G.trRear, G.trHalfW]]
      .map(([x, y]) => { const r = rot({ x, y }, h); return { x: r.x + k.x, y: r.y + k.y }; });
  }
  // "Outward angle" seen from the nearside (right) camera: 0 = straight back, positive = away from the vehicle.
  function outAngle(p) { const dx = p.x - G.cam.x, dy = p.y - G.cam.y; return Math.atan2(-dy, -dx) / D; }

  function cmsView(p) {                     // p: {theta, pan}
    const c = trailerCorners(p.theta);
    const fr = c[1], rr = c[2];             // front-right and rear-right trailer corners
    const cabLimit = outAngle(G.cabRear);   // inward of this the camera sees its own cab
    let lo = Math.min(outAngle(fr), outAngle(rr)), hi = Math.max(outAngle(fr), outAngle(rr));
    if (outAngle(fr) > 90) lo = -90;        // front corner beside/ahead of camera (not reached in the slider range)
    const corner = outAngle(rr);
    const base = [-2, 14];                  // fixed class II crop of the wide sensor image
    let shift = 0;
    if (p.pan) {
      if (corner > base[0] + 1) shift = Math.min(corner - (base[0] + 1), 50 - base[1]);   // inside of the turn only
    }
    const win = [base[0] + shift, base[1] + shift];
    const span = [Math.max(lo, cabLimit), hi];
    const cover = Math.max(0, Math.min(win[1], span[1]) - Math.max(win[0], span[0])) / (win[1] - win[0]);
    const cornerVisible = corner >= win[0] && corner <= win[1] && corner >= cabLimit;
    return { corners: c, corner, span, win, shift, cover, cornerVisible, cabLimit };
  }

  // R151-style timing, straight-line approximation, impact at the front corner.
  function lpiDistance(vt) {                // dc: 15 m up to 25 km/h, Table 2 grows to 18.61 m at 30 km/h
    return vt <= 25 ? 15 : 15 + (vt - 25) / 5 * 3.61;
  }
  function bsis(p) {                        // p: {vt, vb} in km/h
    const vt = p.vt / 3.6, vb = p.vb / 3.6, dc = lpiDistance(p.vt), dd = dc + 4 * vt;
    const tL = dc / vt, tF = dd / vt;      // time from LPI / FPI to the collision point
    // cyclist position relative to the truck front (positive = ahead of the front, negative = behind)
    const relL = dc - vb * tL, relF = dd - vb * tF;
    return { dc, dd, tL, tF, relL, relF, bikeAtL: -vb * tL, bikeAtF: -vb * tF };
  }

  // Kinematic 90 degree right turn. Rf: front-axle centre radius, L2: kingpin to trailer axle group, gap: cyclist
  // distance inside the tractor's front inner wheel track. World: turn centre at (0,0), approach going north.
  function sweep(p) {
    const L1 = G.L1, a = G.a, L2 = p.L2, R1 = Math.sqrt(p.Rf * p.Rf - L1 * L1), hw = 1.25, tw = 1.275;
    const ds = 0.05;
    let x = -R1, y = -30, psi = Math.PI / 2, th = 0;           // rear axle, heading north
    const kappa = -1 / R1, out = { front: [], inner: [], trailer: [], axle: [], rear: [] };
    let minTrailer = 1e9, minFrontIn = 1e9, maxFrontOut = 0, maxTh = 0;
    for (let s = 0; s < 30 + Math.PI / 2 * R1 + 30; s += ds) {
      const turning = s >= 30 && s < 30 + Math.PI / 2 * R1;
      const w = turning ? kappa : 0;                             // yaw rate per metre travelled
      psi += w * ds;
      x += Math.cos(psi) * ds; y += Math.sin(psi) * ds;
      th += ds * (w - (Math.sin(th) + a * w * Math.cos(th)) / L2);
      const e = { x: Math.cos(psi), y: Math.sin(psi) }, n = { x: -e.y, y: e.x };
      const P = (fx, fy) => ({ x: x + e.x * fx + n.x * fy, y: y + e.y * fx + n.y * fy });
      const h = P(a, 0), psi2 = psi - th, e2 = { x: Math.cos(psi2), y: Math.sin(psi2) }, n2 = { x: -e2.y, y: e2.x };
      const T = (fx, fy) => ({ x: h.x + e2.x * fx + n2.x * fy, y: h.y + e2.y * fx + n2.y * fy });
      const fOut = P(L1 + 1.45, hw), fIn = P(L1, -hw + 0.2), tIn = T(-L2, -tw + 0.15), tRear = T(-G.trRear, -tw);
      const r = q => Math.hypot(q.x, q.y);
      const inQ = q => q.x <= 0.5 && q.y >= -0.5;               // only the corner quadrant counts
      if (inQ(tIn)) minTrailer = Math.min(minTrailer, r(tIn));
      if (inQ(fIn)) minFrontIn = Math.min(minFrontIn, r(fIn));
      if (inQ(fOut)) maxFrontOut = Math.max(maxFrontOut, r(fOut));
      maxTh = Math.max(maxTh, Math.abs(th));
      if (Math.round(s / ds) % 10 === 0) {
        out.front.push(fOut); out.inner.push(fIn); out.trailer.push(tIn); out.axle.push(P(0, 0)); out.rear.push(tRear);
      }
    }
    const offTrack = minFrontIn - minTrailer;
    const bikeR = minFrontIn - p.gap;                            // cyclist waiting at the corner (on the 45 deg line)
    const clearance = minTrailer - bikeR;                       // closest trailer-wheel radius vs cyclist radius; < 0.5 m = reached
    return { R1, offTrack, minTrailer, minFrontIn, maxFrontOut, swept: maxFrontOut - minTrailer, bikeR,
      clearance, maxTh: maxTh / D, paths: out };
  }
  return { G, trailerCorners, outAngle, cmsView, bsis, lpiDistance, sweep };
})();
if (typeof module !== 'undefined') module.exports = TruckModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const M = TruckModels;
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d',
    red: '#c4473a', amber: '#d48a1e', grey: '#e9edf2', tealbg: '#e3f3f3', redbg: '#f8e4e1', amberbg: '#fbf0dc', green: '#3c8d4f' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const poly = (g, pts, a) => g.appendChild(mk('polygon', Object.assign({ points: pts.map(p => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ') }, a)));
  const pline = (g, pts, a) => g.appendChild(mk('polyline', Object.assign({ points: pts.map(p => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' '), fill: 'none' }, a)));
  const line = (g, x1, y1, x2, y2, a) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2 }, a)));

  (() => {                                          // Figure 4.2: CMS view vs articulation
    const g = $('cms-dyn'); if (!g) return;
    const S = 15, X = x => 300 + S * x, Y = y => 75 - S * y;
    const P = p => ({ x: X(p.x), y: Y(p.y) });
    function ray(angDeg, len) {                     // from camera, outward angle -> world point
      const c = M.G.cam, r = angDeg * Math.PI / 180;
      return P({ x: c.x - len * Math.cos(r), y: c.y - len * Math.sin(r) });
    }
    function draw() {
      const th = +$('cms-th').value, pan = $('cms-pan').checked;
      out('cms-th', (th > 0 ? '+' : '') + th + '°');
      const v = M.cmsView({ theta: th, pan });
      clear(g);
      // ground grid: lane edge lines
      for (const yy of [-3.5, -7]) line(g, 30, Y(yy), 330, Y(yy), { stroke: COL.line, 'stroke-width': 0.6, 'stroke-dasharray': '4 4' });
      // view wedges
      const c = P(M.G.cam);
      const wedge = (w, fill, op) => poly(g, [c, ray(w[0], 20), ray(w[1], 20)], { fill, 'fill-opacity': op, stroke: 'none' });
      wedge([v.cabLimit, 50], COL.grey, 0.7);
      wedge(v.win, pan ? COL.amber : COL.teal, 0.28);
      // tractor
      poly(g, [{ x: 0, y: 1.25 }, { x: 0, y: -1.25 }, { x: -2.3, y: -1.25 }, { x: -2.3, y: 1.25 }].map(P), { fill: '#d7dee8', stroke: COL.ink, 'stroke-width': 0.8 });
      poly(g, [{ x: -2.3, y: 1.1 }, { x: -2.3, y: -1.1 }, { x: -6.0, y: -1.1 }, { x: -6.0, y: 1.1 }].map(P), { fill: '#eef1f5', stroke: COL.ink, 'stroke-width': 0.6 });
      // trailer
      poly(g, v.corners.map(P), { fill: '#f4f6f9', 'fill-opacity': 0.92, stroke: COL.ink, 'stroke-width': 0.9 });
      const rr = P(v.corners[2]);
      g.appendChild(mk('circle', { cx: rr.x, cy: rr.y, r: 3, fill: v.cornerVisible ? COL.green : COL.red }));
      txt(g, rr.x, rr.y + (rr.y > 150 ? -6 : 10), 'trailer rear corner', { 'font-size': 6, fill: COL.muted });
      g.appendChild(mk('circle', { cx: c.x, cy: c.y, r: 2.4, fill: COL.ink }));
      txt(g, c.x + 4, c.y + 12, 'nearside camera', { 'font-size': 6, 'text-anchor': 'start', fill: COL.muted });
      const kp = P({ x: M.G.kingX, y: 0 }); g.appendChild(mk('circle', { cx: kp.x, cy: kp.y, r: 1.8, fill: COL.red }));
      // display strip: outward angle -12..50 deg
      const ax0 = 370, ax1 = 590, A = a => ax0 + (a + 12) / 62 * (ax1 - ax0), sy = 60;
      txt(g, 480, 30, 'what the camera covers, by outward angle', { 'font-size': 6.6, weight: 600 });
      g.appendChild(mk('rect', { x: ax0, y: sy, width: ax1 - ax0, height: 18, fill: '#fff', stroke: COL.line }));
      g.appendChild(mk('rect', { x: ax0, y: sy, width: A(v.cabLimit) - ax0, height: 18, fill: COL.grey }));
      const s0 = Math.max(v.span[0], -12), s1 = Math.min(v.span[1], 50);
      if (s1 > s0) g.appendChild(mk('rect', { x: A(s0), y: sy + 2, width: A(s1) - A(s0), height: 14, fill: '#cfd6df' }));
      if (v.corner >= -12 && v.corner <= 50) line(g, A(v.corner), sy - 3, A(v.corner), sy + 21, { stroke: v.cornerVisible ? COL.green : COL.red, 'stroke-width': 1.6 });
      g.appendChild(mk('rect', { x: A(v.win[0]), y: sy - 5, width: A(v.win[1]) - A(v.win[0]), height: 28, fill: 'none', stroke: pan ? COL.amber : COL.teal, 'stroke-width': 1.6 }));
      for (const t of [-10, 0, 10, 20, 30, 40, 50]) { line(g, A(t), sy + 18, A(t), sy + 22, { stroke: COL.muted, 'stroke-width': 0.6 }); txt(g, A(t), sy + 30, t + '°', { 'font-size': 5.8, fill: COL.muted }); }
      txt(g, 480, sy + 44, 'grey band: own cab · dark band: trailer · frame: displayed class II view', { 'font-size': 5.8, fill: COL.muted });
      txt(g, 480, sy + 54, 'vertical line: trailer rear corner (green when on screen)', { 'font-size': 5.8, fill: COL.muted });
      txt(g, 480, sy + 76, 'trailer fills ' + Math.round(v.cover * 100) + ' % of the displayed view', { 'font-size': 7, fill: v.cover > 0.8 ? COL.red : COL.ink });
      txt(g, 480, sy + 88, pan ? ('view panned ' + (v.shift >= 0 ? '+' : '') + v.shift.toFixed(1) + '° to follow the trailer') : 'fixed view (no panning)', { 'font-size': 6.6, fill: pan ? COL.amber : COL.muted });
      const turn = th < 0 ? 'turning right (camera on the inside of the turn)' : th > 0 ? 'turning left (camera on the outside)' : 'driving straight';
      $('cms-read').textContent = `Articulation ${th}°, ${turn}. The trailer's rear corner is ${v.corner.toFixed(1)}° outward of straight back; ` +
        `the displayed window spans ${v.win[0].toFixed(1)}° to ${v.win[1].toFixed(1)}°, so the corner is ${v.cornerVisible ? 'on screen' : 'off screen'} ` +
        `and the trailer side fills ${Math.round(v.cover * 100)} % of the view.`;
    }
    on(['cms-th', 'cms-pan'], draw); draw();
  })();

  (() => {                                          // Figure 5.2: BSIS timing
    const g = $('bsis-dyn'); if (!g) return;
    const S = 6.2, X = d => 470 + S * d, YR = 92;    // d = metres along the road relative to the collision point
    function draw() {
      const vt = +$('bsis-vt').value, vb = +$('bsis-vb').value;
      out('bsis-vt', vt + ' km/h'); out('bsis-vb', vb + ' km/h');
      const m = M.bsis({ vt, vb });
      clear(g);
      line(g, 20, YR + 28, 590, YR + 28, { stroke: COL.line, 'stroke-width': 0.8 });
      line(g, 20, YR - 16, 590, YR - 16, { stroke: COL.line, 'stroke-width': 0.8 });
      // collision point and the side road
      g.appendChild(mk('rect', { x: X(0) - 2, y: YR + 28, width: 34, height: 40, fill: COL.grey }));
      g.appendChild(mk('circle', { cx: X(0), cy: YR + 40, r: 3.2, fill: COL.red }));
      txt(g, X(0) + 4, YR + 80, 'collision point (truck turns right)', { 'font-size': 6, fill: COL.red, 'text-anchor': 'start' });
      // truck at LPI: front at -dc; 16.5 m long
      const f = -m.dc;
      g.appendChild(mk('rect', { x: X(f - 2.3), y: YR - 10, width: 2.3 * S, height: 16, fill: '#d7dee8', stroke: COL.ink, 'stroke-width': 0.8 }));
      g.appendChild(mk('rect', { x: X(f - 16.5), y: YR - 11, width: (16.5 - 2.9) * S, height: 18, fill: '#f4f6f9', stroke: COL.ink, 'stroke-width': 0.8 }));
      txt(g, X(f - 9), YR + 1.5, 'truck at LPI', { 'font-size': 6, fill: COL.muted });
      // FPI ghost of truck front
      const ff = -m.dd;
      line(g, X(ff), YR - 14, X(ff), YR + 10, { stroke: COL.teal, 'stroke-width': 1.2, 'stroke-dasharray': '3 2' });
      txt(g, X(ff), YR - 20, 'front at FPI', { 'font-size': 6, fill: COL.teal });
      line(g, X(f), YR - 14, X(f), YR + 10, { stroke: COL.amber, 'stroke-width': 1.4 });
      txt(g, X(f), YR - 20, 'front at LPI', { 'font-size': 6, fill: COL.amber });
      // cyclist positions
      const bike = (d, col, lab, dy) => {
        if (X(d) < 22) { txt(g, 24, YR + 22 + dy, '← ' + lab + ' ' + (-d).toFixed(0) + ' m back', { 'font-size': 6, fill: col, 'text-anchor': 'start' }); return; }
        g.appendChild(mk('circle', { cx: X(d), cy: YR + 20, r: 3.4, fill: col }));
        txt(g, X(d), YR + 36 + dy, lab, { 'font-size': 6, fill: col });
      };
      bike(m.bikeAtF, COL.teal, 'cyclist at FPI', 0); bike(m.bikeAtL, COL.amber, 'cyclist at LPI', 9);
      // distance scale
      for (let d = -70; d <= 10; d += 10) if (X(d) >= 20) { line(g, X(d), YR + 50, X(d), YR + 54, { stroke: COL.muted, 'stroke-width': 0.6 }); txt(g, X(d), YR + 62, d + ' m', { 'font-size': 5.6, fill: COL.muted }); }
      // time bar
      const T = t => 70 + t * 40, tb = 22;
      txt(g, 66, tb + 7, 'time', { 'font-size': 6.2, 'text-anchor': 'end', fill: COL.muted });
      g.appendChild(mk('rect', { x: T(0), y: tb, width: T(4) - T(0), height: 10, fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.8 }));
      txt(g, (T(0) + T(4)) / 2, tb + 7.5, 'information allowed (4 s)', { 'font-size': 6 });
      const tc = Math.min(m.tL, 9.5);
      g.appendChild(mk('rect', { x: T(4), y: tb, width: T(4 + tc) - T(4), height: 10, fill: COL.amberbg, stroke: COL.amber, 'stroke-width': 0.8 }));
      txt(g, (T(4) + T(4 + tc)) / 2, tb + 7.5, 'LPI → collision ' + m.tL.toFixed(1) + ' s', { 'font-size': 6 });
      const rel = r => r >= 0 ? r.toFixed(1) + ' m ahead of the cab front' : (-r).toFixed(1) + ' m behind the cab front';
      const where = r => r >= 0 ? 'ahead of the cab' : -r <= 2.3 ? 'beside the cab' : -r <= 16.5 ? 'alongside the trailer' : 'behind the trailer end';
      $('bsis-read').textContent = `Truck ${vt} km/h, cyclist ${vb} km/h. LPI is ${m.dc.toFixed(1)} m before the collision point, FPI ${m.dd.toFixed(1)} m. ` +
        `At the FPI the cyclist is ${rel(m.relF)} (${where(m.relF)}); at the LPI ${rel(m.relL)} (${where(m.relL)}). ` +
        `The driver then has ${m.tL.toFixed(1)} s before the bicycle and the turning truck would meet.`;
    }
    on(['bsis-vt', 'bsis-vb'], draw); draw();
  })();

  (() => {                                          // Figure 6.4: swept path
    const g = $('sweep-dyn'); if (!g) return;
    function draw() {
      const Rf = +$('sw-r').value, L2 = +$('sw-l').value, gap = +$('sw-gap').value;
      out('sw-r', Rf + ' m'); out('sw-l', L2.toFixed(1) + ' m'); out('sw-gap', gap.toFixed(1) + ' m');
      const m = M.sweep({ Rf, L2, gap });
      clear(g);
      const x0 = -m.R1 - 6, x1 = 22, y0 = -16, y1 = m.R1 + 6;
      const s = Math.min(330 / (x1 - x0), 225 / (y1 - y0));
      const X = x => 15 + (x - x0) * s, Y = y => 232 - (y - y0) * s, P = p => ({ x: X(p.x), y: Y(p.y) });
      // swept band: polygon outer front path + reversed trailer inner path
      const band = m.paths.front.concat(m.paths.trailer.slice().reverse()).map(P);
      poly(g, band, { fill: COL.amberbg, stroke: 'none' });
      pline(g, m.paths.front.map(P), { stroke: COL.ink, 'stroke-width': 1.1 });
      pline(g, m.paths.inner.map(P), { stroke: COL.teal, 'stroke-width': 1.2 });
      pline(g, m.paths.trailer.map(P), { stroke: COL.red, 'stroke-width': 1.3 });
      // cyclist on the 45 degree line through the corner
      const b = { x: -m.bikeR * Math.SQRT1_2, y: m.bikeR * Math.SQRT1_2 };
      const bp = P(b), hit = m.clearance < 0.5;
      g.appendChild(mk('circle', { cx: bp.x, cy: bp.y, r: 3.6, fill: hit ? COL.red : COL.green }));
      txt(g, bp.x + 6, bp.y + 3, 'cyclist', { 'font-size': 6.2, 'text-anchor': 'start', fill: hit ? COL.red : COL.green });
      g.appendChild(mk('circle', { cx: X(0), cy: Y(0), r: 1.6, fill: COL.muted }));
      txt(g, X(0) + 4, Y(0) + 9, 'turn centre', { 'font-size': 5.8, 'text-anchor': 'start', fill: COL.muted });
      // legend
      const lg = (y, col, s, w) => { line(g, 380, y, 400, y, { stroke: col, 'stroke-width': w || 1.3 }); txt(g, 406, y + 2.2, s, { 'font-size': 6.4, 'text-anchor': 'start' }); };
      lg(40, COL.ink, 'outer front corner of the cab');
      lg(56, COL.teal, 'inner front wheel of the tractor');
      lg(72, COL.red, 'inner wheel of the trailer axle group');
      g.appendChild(mk('rect', { x: 380, y: 83, width: 20, height: 8, fill: COL.amberbg })); txt(g, 406, 89.5, 'area swept by the combination', { 'font-size': 6.4, 'text-anchor': 'start' });
      txt(g, 380, 118, 'off-tracking: ' + m.offTrack.toFixed(2) + ' m', { 'font-size': 7.2, 'text-anchor': 'start', fill: COL.ink });
      txt(g, 380, 132, 'swept width: ' + m.swept.toFixed(1) + ' m', { 'font-size': 7.2, 'text-anchor': 'start', fill: COL.ink });
      txt(g, 380, 146, 'peak articulation: ' + m.maxTh.toFixed(0) + '°', { 'font-size': 7.2, 'text-anchor': 'start', fill: COL.ink });
      txt(g, 380, 168, hit ? 'trailer wheels reach the cyclist' : 'trailer wheels pass ' + m.clearance.toFixed(1) + ' m away', { 'font-size': 7.2, 'text-anchor': 'start', fill: hit ? COL.red : COL.green });
      $('sweep-read').textContent = `Front-axle radius ${Rf} m, trailer wheelbase ${L2.toFixed(1)} m: the trailer's inner wheels run ${m.offTrack.toFixed(2)} m inside the tractor's inner front wheel, ` +
        `the combination sweeps a ${m.swept.toFixed(1)} m wide band and the articulation peaks at ${m.maxTh.toFixed(0)}°. A cyclist waiting ${gap.toFixed(1)} m inside the cab's wheel track ` +
        (hit ? 'is inside the trailer’s path.' : `is passed with ${m.clearance.toFixed(1)} m to spare.`);
    }
    on(['sw-r', 'sw-l', 'sw-gap'], draw); draw();
  })();
});
