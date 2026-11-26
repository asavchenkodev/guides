/* Interactive figures of ch/mathematics.html: Figure 15.2 softmax, temperature and cross-entropy;
   Figure 16.1 sample size and operating characteristic of a validation campaign. */
var MathSupModels = (function () {
  function softmax(z, T) {
    const m = Math.max.apply(null, z), e = z.map(v => Math.exp((v - m) / T)), s = e.reduce((a, b) => a + b, 0);
    return e.map(v => v / s);
  }
  function ce(z, T, cls) {           // cross-entropy (nats and bits), entropy (bits), gradient wrt logits
    const p = softmax(z, T), L = -Math.log(p[cls]);
    const H = -p.reduce((a, v) => a + (v > 0 ? v * Math.log2(v) : 0), 0);
    const grad = p.map((v, i) => (v - (i === cls ? 1 : 0)) / T);
    return { p, nats: L, bits: L / Math.LN2, H, grad };
  }
  function logBinomCdf(k, n, p) {     // log P(X <= k), X ~ Binomial(n, p); k small
    let s = 0, lt = n * Math.log1p(-p);   // log P(X = 0)
    for (let i = 0; i <= k; i++) {
      s += Math.exp(lt);
      lt += Math.log((n - i) / (i + 1)) + Math.log(p) - Math.log1p(-p);
    }
    return Math.log(s);
  }
  function passProb(n, k, p) { return Math.exp(logBinomCdf(k, n, p)); }
  function nRequired(p0, conf, k) {   // smallest n with P(X <= k | p0) <= 1 - conf
    let lo = 1, hi = 1e10;
    while (lo < hi) {
      const m = Math.floor((lo + hi) / 2);
      if (passProb(m, k, p0) <= 1 - conf) hi = m; else lo = m + 1;
    }
    return lo;
  }
  return { softmax, ce, passProb, nRequired };
})();
if (typeof module !== 'undefined') module.exports = MathSupModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealbg: '#dff1f0', red: '#c4473a', amber: '#d48a1e' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const ln = (g, x1, y1, x2, y2, c, w, d) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: c, 'stroke-width': w || 0.8 }, d ? { 'stroke-dasharray': d } : {})));
  const rect = (g, x, y, w, h, f, st) => g.appendChild(mk('rect', { x, y, width: Math.max(w, 0), height: Math.max(h, 0), fill: f, stroke: st || 'none', 'stroke-width': 0.7 }));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 15.2
    const g = $('sm-dyn'); if (!g) return;
    const names = ['car', 'pedestrian', 'cyclist'];
    function draw() {
      const z = [+$('sm-z0').value, +$('sm-z1').value, +$('sm-z2').value], T = +$('sm-t').value, cls = +$('sm-y').value;
      ['sm-z0', 'sm-z1', 'sm-z2'].forEach((id, i) => out(id, z[i].toFixed(1)));
      out('sm-t', T.toFixed(1));
      const m = MathSupModels.ce(z, T, cls);
      clear(g);
      const panels = [['Logits z', z, -4, 4], ['Softmax p = softmax(z / T)', m.p, 0, 1], ['Gradient ∂L/∂z = (p − y) / T', m.grad, -1, 1]];
      panels.forEach(([title, vals, lo, hi], k) => {
        const x0 = 30 + k * 195, w = 165, top = 30, h = 120;
        const Y = v => top + h - (v - lo) / (hi - lo) * h;
        txt(g, x0 + w / 2, 18, title, { 'font-weight': 600, 'font-size': 6.8 });
        ln(g, x0, Y(Math.max(lo, 0)), x0 + w, Y(Math.max(lo, 0)), COL.muted, 0.8);
        vals.forEach((v, i) => {
          const cx = x0 + 15 + i * 52, vv = Math.max(lo, Math.min(hi, v));
          const y1 = Y(Math.max(lo, 0)), y2 = Y(vv);
          const col = i === cls ? COL.teal : (k === 2 && v > 0 ? COL.red : COL.line);
          rect(g, cx, Math.min(y1, y2), 34, Math.abs(y2 - y1), col);
          txt(g, cx + 17, (vv >= 0 ? y2 - 3 : y2 + 8), (k === 1 ? v.toFixed(3) : v.toFixed(2)), { 'font-size': 6.0 });
          txt(g, cx + 17, top + h + 12, names[i], { fill: i === cls ? COL.teal : COL.muted, 'font-size': 6.0 });
        });
      });
      txt(g, 300, 182, `loss −ln p(true) = ${m.nats.toFixed(3)} nats = ${m.bits.toFixed(3)} bits   ·   entropy of p = ${m.H.toFixed(3)} bits (max 1.585)`, { fill: COL.muted });
      const top = m.p.indexOf(Math.max.apply(null, m.p));
      $('sm-read').textContent = `The true class is ${names[cls]} with probability ${m.p[cls].toFixed(3)}, so the loss is ${m.nats.toFixed(3)} nats. ` +
        (top === cls ? 'The prediction is right; ' : `The model would answer ${names[top]}; `) +
        `the gradient pushes the true logit up by ${(-m.grad[cls]).toFixed(3)} and the others down by their own probabilities. ` +
        (T > 1 ? 'A temperature above 1 flattens p: entropy rises and the gradients shrink.' : T < 1 ? 'A temperature below 1 sharpens p towards the largest logit.' : '');
    }
    on(['sm-z0', 'sm-z1', 'sm-z2', 'sm-t', 'sm-y'], draw); draw();
  })();

  (() => {                                          // Figure 16.1
    const g = $('oc-dyn'); if (!g) return;
    function draw() {
      const e = +$('oc-p').value, p0 = Math.pow(10, e), conf = +$('oc-c').value, k = +$('oc-k').value;
      out('oc-p', '1e' + e.toFixed(1).replace('.0', '')); out('oc-c', Math.round(conf * 100) + ' %'); out('oc-k', k === 0 ? 'none' : String(k));
      const n = MathSupModels.nRequired(p0, conf, k);
      clear(g);
      const x0 = 70, w = 470, top = 24, h = 140, X = r => x0 + (Math.log10(r) + 1) / 1.5 * w, Y = v => top + h - v * h;
      ln(g, x0, top + h, x0 + w, top + h, COL.muted); ln(g, x0, top, x0, top + h, COL.muted);
      [0.1, 0.2, 0.33, 0.5, 1, 2, 3].forEach(r => { ln(g, X(r), top + h, X(r), top + h + 3, COL.muted); txt(g, X(r), top + h + 11, (r === 0.33 ? '1/3' : String(r)) + '×', { fill: COL.muted, 'font-size': 5.8 }); });
      [0, 0.25, 0.5, 0.75, 1].forEach(v => { ln(g, x0 - 3, Y(v), x0, Y(v), COL.muted); txt(g, x0 - 5, Y(v) + 2, Math.round(v * 100) + '%', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 }); });
      txt(g, x0 + w / 2, top + h + 24, 'true failure rate as a multiple of the target rate', { 'font-size': 6.2 });
      ln(g, X(1), top, X(1), top + h, COL.amber, 0.9, '3,2');
      txt(g, X(1) + 4, top + 8, 'target', { 'text-anchor': 'start', fill: COL.amber, 'font-size': 6 });
      const pts = [];
      for (let i = 0; i <= 120; i++) { const r = Math.pow(10, -1 + 1.5 * i / 120); pts.push(X(r) + ',' + Y(MathSupModels.passProb(n, k, Math.min(r * p0, 0.999)))); }
      g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.6 }));
      const p3 = MathSupModels.passProb(n, k, p0 / 3), p10 = MathSupModels.passProb(n, k, p0 / 10), p1 = MathSupModels.passProb(n, k, p0);
      [[1 / 3, p3], [0.1, p10], [1, p1]].forEach(([r, v]) => { g.appendChild(mk('circle', { cx: X(r), cy: Y(v), r: 2.4, fill: COL.teal })); txt(g, X(r) + 5, Y(v) - 4, (v * 100).toFixed(0) + '%', { 'text-anchor': 'start', 'font-size': 6, fill: COL.teal }); });
      txt(g, x0 + w, top + 4, `n = ${n.toLocaleString('en-US')} trials, pass if ≤ ${k} failure${k === 1 ? '' : 's'}`, { 'text-anchor': 'end', 'font-weight': 600, 'font-size': 6.6 });
      txt(g, x0 - 34, top + h / 2, 'P(pass)', { transform: `rotate(-90 ${x0 - 34} ${top + h / 2})`, 'font-size': 6.2 });
      $('oc-read').textContent = `To claim a failure rate below ${p0.toExponential(0)} with ${Math.round(conf * 100)} % confidence while allowing ${k} failure${k === 1 ? '' : 's'}, ` +
        `you need ${n.toLocaleString('en-US')} independent trials (about ${(n * p0).toFixed(2)} divided by the target rate). A system exactly at the target passes ${(p1 * 100).toFixed(0)} % of the time; ` +
        `one three times better passes ${(p3 * 100).toFixed(0)} %, one ten times better ${(p10 * 100).toFixed(0)} %.`;
    }
    on(['oc-p', 'oc-c', 'oc-k'], draw); draw();
  })();
});
