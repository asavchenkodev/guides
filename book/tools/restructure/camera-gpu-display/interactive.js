/* Interactive figure of ch/camera-gpu-display.html: Figure 13.2 misregistration explorer (AR overlay error sources). */
var ArModels = (function () {
  const D2R = Math.PI / 180;
  // ground distance at which a point drawn dv degrees too low (positive) appears, for a viewer h metres above the road
  function groundShift(h, d, dv) {
    const a = Math.atan(h / d) + dv * D2R;
    return a <= 0 ? Infinity : h / Math.tan(a);
  }
  // p: {mode:'video'|'hud', D, pitch, heading, delay, yaw, pred, eye, vid}
  function model(p) {
    const hud = p.mode === 'hud';
    const h = hud ? 1.2 : 1.3;
    const resid = p.pred ? 0.2 : 1.0;                       // prediction removes ~80 % of the delay error
    const par = hud ? (p.eye / 1000) * (1 / p.vid - 1 / p.D) / D2R : 0;   // eye-position parallax, degrees
    const lagDeg = p.yaw * p.delay / 1000 * resid;
    const dh = p.heading + lagDeg + par;
    const dv = p.pitch + par;
    const lat = p.D * Math.tan(dh * D2R);
    const Dp = groundShift(h, p.D, dv);
    return { h, par, lagDeg, dh, dv, lat, Dp, lon: Dp - p.D, wrongLane: Math.abs(lat) > 1.75 };
  }
  return { model, groundShift };
})();
if (typeof module !== 'undefined') module.exports = ArModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const g = $('ar-dyn'); if (!g) return;
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', road: '#e3e7ec' };
  const txt = (x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const ids = ['ar-mode', 'ar-d', 'ar-pitch', 'ar-head', 'ar-delay', 'ar-yaw', 'ar-pred', 'ar-eye', 'ar-vid'];
  const X = d => 60 + d * 5.2, Y = y => 105 - y * 13;          // 0..100 m ahead, lateral +-7 m (left positive)
  function draw() {
    const p = { mode: $('ar-mode').value, D: +$('ar-d').value, pitch: +$('ar-pitch').value, heading: +$('ar-head').value,
      delay: +$('ar-delay').value, yaw: +$('ar-yaw').value, pred: $('ar-pred').checked, eye: +$('ar-eye').value, vid: +$('ar-vid').value };
    out('ar-d', p.D + ' m'); out('ar-pitch', (p.pitch > 0 ? '+' : '') + p.pitch.toFixed(2) + '°'); out('ar-head', p.heading.toFixed(2) + '°');
    out('ar-delay', p.delay + ' ms'); out('ar-yaw', p.yaw + '°/s'); out('ar-eye', p.eye + ' mm'); out('ar-vid', p.vid + ' m');
    $('ar-eye').disabled = $('ar-vid').disabled = p.mode !== 'hud';
    const m = ArModels.model(p);
    while (g.firstChild) g.removeChild(g.firstChild);
    g.appendChild(mk('rect', { x: X(0), y: Y(5.25), width: X(100) - X(0), height: Y(-5.25) - Y(5.25), fill: COL.road }));
    for (const yl of [5.25, 1.75, -1.75, -5.25]) {
      const solid = Math.abs(yl) > 5;
      g.appendChild(mk('line', { x1: X(0), y1: Y(yl), x2: X(100), y2: Y(yl), stroke: solid ? COL.muted : '#ffffff', 'stroke-width': solid ? 1 : 1.4, 'stroke-dasharray': solid ? '' : '6 5' }));
    }
    g.appendChild(mk('rect', { x: X(0) - 26, y: Y(0) - 7, width: 24, height: 14, rx: 3, fill: COL.ink }));
    txt(X(0) - 14, Y(0) - 10, 'ego', { 'font-size': 5.8, fill: COL.muted });
    for (let d = 0; d <= 100; d += 20) txt(X(d), 196, d + ' m', { 'font-size': 5.8, fill: COL.muted });
    txt(X(50), 12, p.mode === 'hud' ? 'AR head-up display (eye 1.2 m above road)' : 'Camera image on the centre display (camera 1.3 m above road)', { 'font-weight': 600 });
    const yt = -3.5;
    // true tip (target lane centre)
    g.appendChild(mk('circle', { cx: X(p.D), cy: Y(yt), r: 4.2, fill: COL.teal }));
    txt(X(p.D), Y(yt) + 14, 'true', { fill: COL.teal, 'font-size': 6 });
    // drawn tip
    const dpClamp = Math.min(m.Dp, 100), off = !isFinite(m.Dp) || m.Dp > 100;
    const yd = yt + m.lat;
    g.appendChild(mk('line', { x1: X(p.D), y1: Y(yt), x2: X(dpClamp), y2: Y(Math.max(-6.8, Math.min(6.8, yd))), stroke: COL.red, 'stroke-width': 1.1, 'stroke-dasharray': '3 2' }));
    g.appendChild(mk('path', { d: `M${X(dpClamp) - 4},${Y(yd) - 4} l8,8 m0,-8 l-8,8`, stroke: COL.red, 'stroke-width': 1.8, transform: `translate(0,${Y(Math.max(-6.8, Math.min(6.8, yd))) - Y(yd)})` }));
    txt(X(dpClamp), Y(Math.max(-6.8, Math.min(6.8, yd))) - 8, off ? 'drawn: beyond 100 m / above horizon' : 'drawn', { fill: COL.red, 'font-size': 6 });
    const lonTxt = isFinite(m.Dp) ? `appears at ${m.Dp.toFixed(1)} m (${m.lon >= 0 ? '+' : ''}${m.lon.toFixed(1)} m)` : 'appears above the horizon';
    $('ar-read').textContent = `Vertical error ${m.dv.toFixed(2)}°, horizontal error ${m.dh.toFixed(2)}°` +
      (p.mode === 'hud' ? ` (eye parallax ${m.par.toFixed(3)}°)` : '') + `. A point ${p.D} m ahead ${lonTxt}, ` +
      `${Math.abs(m.lat).toFixed(2)} m to the side` + (m.wrongLane ? ', which is in the wrong lane.' : '.');
  }
  ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', draw); e.addEventListener('change', draw); } });
  draw();
});
