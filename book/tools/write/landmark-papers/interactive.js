/* Interactive figures of ch/landmark-papers.html: Figure 7.1 why attention scores are divided by sqrt(d_k). */
var LpModels = (function () {
  function rng(seed) {                       // mulberry32 + Box-Muller: reproducible standard normals
    let a = seed >>> 0;
    const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    return () => { let x = 0, y = 0; while (x === 0) x = u(); y = u(); return Math.sqrt(-2 * Math.log(x)) * Math.cos(2 * Math.PI * y); };
  }
  function softmax(z) { const m = Math.max(...z); const e = z.map(v => Math.exp(v - m)); const s = e.reduce((a, b) => a + b, 0); return e.map(v => v / s); }
  // One query against n keys with i.i.d. N(0,1) entries in d dimensions.
  function draw(d, n, scaled, seed) {
    const g = rng(seed), q = [], z = [];
    for (let j = 0; j < d; j++) q.push(g());
    for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < d; j++) s += q[j] * g(); z.push(scaled ? s / Math.sqrt(d) : s); }
    const w = softmax(z);
    const H = -w.reduce((a, v) => a + (v > 0 ? v * Math.log2(v) : 0), 0);
    const iMax = w.indexOf(Math.max(...w));
    // d w_i / d z_i = w_i (1 - w_i): the gradient that flows back through the winning score
    return { z, w, H, maxw: w[iMax], grad: w[iMax] * (1 - w[iMax]), iMax };
  }
  function average(d, n, scaled, trials) {
    let mw = 0, H = 0, gr = 0;
    for (let t = 0; t < trials; t++) { const r = draw(d, n, scaled, 1000 + t); mw += r.maxw; H += r.H; gr += r.grad; }
    return { maxw: mw / trials, H: H / trials, grad: gr / trials };
  }
  return { draw, average };
})();
if (typeof module !== 'undefined') module.exports = LpModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 7.1
    const g = $('at-dyn'); if (!g) return;
    const N = 8;
    function draw() {
      const d = Math.pow(2, +$('at-d').value), scaled = $('at-mode').value === 'scaled';
      out('at-d', 'd = ' + d);
      const r = LpModels.draw(d, N, scaled, 7), a = LpModels.average(d, N, scaled, 300);
      clear(g);
      const x0 = 70, bw = 52, base = 160, hmax = 120;
      g.appendChild(mk('line', { x1: x0 - 10, y1: base, x2: x0 + N * bw, y2: base, stroke: COL.line, 'stroke-width': 0.8 }));
      g.appendChild(mk('line', { x1: x0 - 10, y1: base - hmax, x2: x0 + N * bw, y2: base - hmax, stroke: COL.line, 'stroke-width': 0.5, 'stroke-dasharray': '3 3' }));
      g.appendChild(mk('line', { x1: x0 - 10, y1: base - hmax / N, x2: x0 + N * bw, y2: base - hmax / N, stroke: COL.amber, 'stroke-width': 0.7, 'stroke-dasharray': '4 3' }));
      txt(g, x0 - 14, base - hmax + 2, '1.0', { 'text-anchor': 'end', fill: COL.muted });
      txt(g, x0 - 14, base + 2, '0', { 'text-anchor': 'end', fill: COL.muted });
      txt(g, x0 + N * bw + 4, base - hmax / N + 2, 'uniform 1/8', { 'text-anchor': 'start', fill: COL.amber, 'font-size': 6 });
      txt(g, 22, base - hmax / 2, 'weight', { transform: `rotate(-90 22 ${base - hmax / 2})`, fill: COL.muted });
      r.w.forEach((w, i) => {
        const h = Math.max(0.5, w * hmax), x = x0 + i * bw + 8;
        g.appendChild(mk('rect', { x, y: base - h, width: bw - 16, height: h, fill: i === r.iMax ? COL.red : COL.teal, opacity: 0.85 }));
        txt(g, x + (bw - 16) / 2, base - h - 4, w.toFixed(2), { 'font-size': 6 });
        txt(g, x + (bw - 16) / 2, base + 10, 'k' + (i + 1), { fill: COL.muted });
        txt(g, x + (bw - 16) / 2, base + 19, 'score ' + r.z[i].toFixed(1), { fill: COL.muted, 'font-size': 5.8 });
      });
      txt(g, 300, 14, (scaled ? 'softmax(q·k / √d)' : 'softmax(q·k)') + ' over 8 random keys, d = ' + d, { 'font-weight': 600 });
      $('at-read').textContent = `${scaled ? 'Scaled' : 'Unscaled'}, d = ${d}: the scores of this draw spread over about ±${(scaled ? 1 : Math.sqrt(d)).toFixed(0)}. ` +
        `Averaged over 300 draws the largest weight is ${a.maxw.toFixed(2)} (uniform would be 0.125), the entropy ${a.H.toFixed(2)} of 3 bits, ` +
        `and the gradient through the winning score, w(1−w), is ${a.grad.toFixed(3)} (at most 0.25).`;
    }
    on(['at-d', 'at-mode'], draw); draw();
  })();
});
