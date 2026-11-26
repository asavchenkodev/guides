/* Interactive figure of ch/optics.html: Figure 1.16 focus and depth-of-field explorer. */
var OpticsModels = (function () {
  // lengths in mm; p in µm; returns blur in pixels and the sharp zone for cmax = 2 px
  function dof(p) {
    const f = p.f, N = p.N, s = p.s, pix = p.p / 1000, c = 2 * pix;
    const H = f * f / (N * c) + f;
    const near = s * (H - f) / (H + s - 2 * f);
    const far = s < H ? s * (H - f) / (H - s) : Infinity;
    const blur = u => f * f / (N * (s - f)) * Math.abs(u - s) / u / pix;   // pixels
    const airy = 2.44 * 0.00055 * N / pix;                                 // pixels
    const w = 1920 * pix, hfov = 2 * Math.atan(w / (2 * f)) * 180 / Math.PI;
    const nDiff = c / (2.44 * 0.00055);                                    // f-number where Airy = cmax
    return { H, near, far, blur, airy, hfov, nDiff };
  }
  return { dof };
})();
if (typeof module !== 'undefined') module.exports = OpticsModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const g = $('op-dyn'); if (!g) return;
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', tealbg: '#dff1f1' };
  const txt = (x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.6, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const m2 = v => v >= 10000 ? (v / 1000).toFixed(0) + ' m' : v >= 1000 ? (v / 1000).toFixed(2) + ' m' : (v / 10).toFixed(0) + ' cm';
  const X0 = 60, X1 = 560, Y0 = 175, Y1 = 22, U0 = 100, U1 = 100000, BMAX = 10;   // 0.1 m … 100 m, 0 … 10 px
  const X = u => X0 + (Math.log10(u) - Math.log10(U0)) / (Math.log10(U1) - Math.log10(U0)) * (X1 - X0);
  const Y = b => Y0 - Math.min(b, BMAX) / BMAX * (Y0 - Y1);
  function draw() {
    const f = +$('op-f').value, N = +$('op-n').value, p = +$('op-p').value;
    const s = 200 * Math.pow(250, +$('op-s').value / 100);        // 0.2 m … 50 m
    out('op-s', m2(s));
    const m = OpticsModels.dof({ f, N, s, p });
    while (g.firstChild) g.removeChild(g.firstChild);
    const a = Math.max(m.near, U0), b = Math.min(m.far, U1);
    if (b > a) g.appendChild(mk('rect', { x: X(a), y: Y1, width: X(b) - X(a), height: Y0 - Y1, fill: COL.tealbg }));
    g.appendChild(mk('line', { x1: X0, y1: Y0, x2: X1, y2: Y0, stroke: COL.line }));
    g.appendChild(mk('line', { x1: X0, y1: Y0, x2: X0, y2: Y1, stroke: COL.line }));
    [100, 300, 1000, 3000, 10000, 30000, 100000].forEach(u => { g.appendChild(mk('line', { x1: X(u), y1: Y0, x2: X(u), y2: Y0 + 3, stroke: COL.muted })); txt(X(u), Y0 + 11, m2(u), { fill: COL.muted }); });
    [0, 2, 4, 6, 8, 10].forEach(v => txt(X0 - 6, Y(v) + 2.2, v + (v === 10 ? '+' : ''), { fill: COL.muted, 'text-anchor': 'end' }));
    txt(310, 204, 'object distance (log scale)', { fill: COL.muted });
    txt(18, 98, 'blur (px)', { fill: COL.muted, transform: 'rotate(-90 18 98)' });
    g.appendChild(mk('line', { x1: X0, y1: Y(2), x2: X1, y2: Y(2), stroke: COL.teal, 'stroke-dasharray': '4 3' }));
    txt(X1, Y(2) + 9, 'limit 2 px', { fill: COL.teal, 'text-anchor': 'end' });
    if (m.airy <= BMAX) { g.appendChild(mk('line', { x1: X0, y1: Y(m.airy), x2: X1, y2: Y(m.airy), stroke: COL.amber, 'stroke-dasharray': '2 2' })); txt(X0 + 4, Y(m.airy) - 3, 'diffraction ' + m.airy.toFixed(1) + ' px', { fill: COL.amber, 'text-anchor': 'start' }); }
    const pts = []; for (let i = 0; i <= 240; i++) { const u = U0 * Math.pow(U1 / U0, i / 240); if (u > f * 1.05) pts.push(X(u).toFixed(1) + ',' + Y(m.blur(u)).toFixed(1)); }
    g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: COL.ink, 'stroke-width': 1.4 }));
    g.appendChild(mk('line', { x1: X(s), y1: Y0, x2: X(s), y2: Y1, stroke: COL.red, 'stroke-width': 1 }));
    txt(X(s), Y1 - 4, 'focus ' + m2(s), { fill: COL.red });
    if (m.H < U1) { g.appendChild(mk('line', { x1: X(m.H), y1: Y0, x2: X(m.H), y2: Y0 - 8, stroke: COL.muted })); txt(X(m.H), Y0 - 11, 'H', { fill: COL.muted }); }
    const zone = m.far === Infinity ? `from ${m2(m.near)} to infinity` : `from ${m2(m.near)} to ${m2(m.far)} (${m2(m.far - m.near)} deep)`;
    const diff = m.airy > 2 ? ` At f/${N} the Airy disc (${m.airy.toFixed(1)} px) is already larger than the limit: the lens is diffraction-limited, so stopping down further only blurs.`
      : ` Diffraction reaches the 2 px limit at about f/${m.nDiff.toFixed(1)}.`;
    $('op-read').textContent = `${f} mm at f/${N} on ${p} µm pixels: horizontal FOV ${m.hfov.toFixed(1)}°, hyperfocal distance ${m2(m.H)}. Focused at ${m2(s)}, everything ${zone} is within 2 px of blur.` + diff;
  }
  ['op-f', 'op-n', 'op-s', 'op-p'].forEach(id => { $(id).addEventListener('input', draw); $(id).addEventListener('change', draw); });
  draw();
});
