/* Interactive figure of ch/project-management.html: Figure 8.3, merge bias at an integration milestone.
   n inputs must all arrive before integration can start. Each input was planned at its most likely duration (10 weeks)
   and its real duration is triangular: optimistic plan-2, most likely plan, pessimistic plan+tail.
   The milestone starts at the maximum of the inputs, so its CDF is F(x)^n (inputs independent).
   The model is a set of plain functions so that experiments/check_interactive.js can check the quoted numbers in node. */
var PmModels = (function () {
  const PLAN = 10;
  function tri(tail) { return { a: PLAN - 2, c: PLAN, b: PLAN + tail }; }
  function cdf(t, x) {
    if (x <= t.a) return 0;
    if (x >= t.b) return 1;
    if (x <= t.c) return (x - t.a) * (x - t.a) / ((t.b - t.a) * (t.c - t.a));
    return 1 - (t.b - x) * (t.b - x) / ((t.b - t.a) * (t.b - t.c));
  }
  function pdf(t, x) {
    if (x <= t.a || x >= t.b) return 0;
    if (x <= t.c) return 2 * (x - t.a) / ((t.b - t.a) * (t.c - t.a));
    return 2 * (t.b - x) / ((t.b - t.a) * (t.b - t.c));
  }
  function inv(t, p) {                       // inverse CDF of the triangular distribution
    const fc = (t.c - t.a) / (t.b - t.a);
    if (p <= fc) return t.a + Math.sqrt(p * (t.b - t.a) * (t.c - t.a));
    return t.b - Math.sqrt((1 - p) * (t.b - t.a) * (t.b - t.c));
  }
  function mean(t) { return (t.a + t.b + t.c) / 3; }
  // milestone = max of n inputs: CDF F^n, density n F^(n-1) f, quantile inv(q^(1/n))
  function milestone(p) {
    const t = tri(p.tail), n = p.n, buf = p.buffer || 0;
    const q = x => inv(t, Math.pow(x, 1 / n));
    return {
      tri: t,
      pOne: cdf(t, PLAN + buf),
      pAll: Math.pow(cdf(t, PLAN + buf), n),
      p50: q(0.5), p80: q(0.8),
      oneMean: mean(t), oneP80: inv(t, 0.8),
      buffer80: q(0.8) - PLAN,
      cdf: x => Math.pow(cdf(t, x), n),
      pdf: x => n * Math.pow(cdf(t, x), n - 1) * pdf(t, x),
      pdf1: x => pdf(t, x)
    };
  }
  // PERT three-point estimate used in Section 8.2
  function pert(o, m, pe) { return { mean: (o + 4 * m + pe) / 6, sd: (pe - o) / 6 }; }
  return { PLAN, milestone, pert, tri, cdf, inv };
})();

if (typeof module !== 'undefined') module.exports = PmModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (t != null) n.textContent = t; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealBg: '#e9f5f5',
                red: '#c4473a', amber: '#d48a1e', amberBg: '#fdf4e6', green: '#3f8f4a' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink }, o || {}), s));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const pc = v => (100 * v).toFixed(v < 0.01 ? 1 : 0) + ' %';
  const wk = v => v.toFixed(1) + ' weeks';

  (() => {
    const g = $('mb-dyn');
    if (!g) return;
    function draw() {
      const n = +$('mb-n').value, tail = +$('mb-tail').value, buffer = +$('mb-buf').value;
      out('mb-n', n === 1 ? '1 input' : n + ' inputs');
      out('mb-tail', '+' + tail + ' weeks');
      out('mb-buf', buffer + ' weeks');
      const m = PmModels.milestone({ n, tail, buffer });
      clear(g);
      const x0 = 50, x1 = 580, y0 = 22, y1 = 160, T0 = 7, T1 = 27;
      const X = t => x0 + (t - T0) / (T1 - T0) * (x1 - x0);
      // scale both curves to the same peak height so their shapes compare
      const xs = []; for (let t = T0; t <= T1 + 1e-9; t += 0.05) xs.push(t);
      const p1 = xs.map(m.pdf1), pn = xs.map(m.pdf);
      const top = Math.max(Math.max(...p1), Math.max(...pn));
      const Y = v => y1 - v / top * (y1 - y0 - 8);
      const poly = (vals, o) => {
        const d = 'M' + X(xs[0]).toFixed(1) + ',' + y1 + ' ' + vals.map((v, i) => 'L' + X(xs[i]).toFixed(1) + ',' + Y(v).toFixed(1)).join(' ') + ' L' + X(xs[xs.length - 1]).toFixed(1) + ',' + y1 + ' Z';
        g.appendChild(mk('path', Object.assign({ d }, o)));
      };
      // on-time area of the milestone curve
      const lim = 10 + buffer;
      poly(pn.map((v, i) => xs[i] <= lim ? v : 0), { fill: COL.tealBg, stroke: 'none' });
      poly(p1, { fill: 'none', stroke: COL.amber, 'stroke-width': 1, 'stroke-dasharray': '3 2' });
      poly(pn, { fill: 'none', stroke: COL.teal, 'stroke-width': 1.4 });
      // axis
      line(g, x0, y1, x1, y1);
      for (let t = 8; t <= T1; t += 2) {
        line(g, X(t), y1, X(t), y1 + 3);
        txt(g, X(t), y1 + 11, String(t), { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted });
      }
      txt(g, x1, y1 + 21, 'weeks after the inputs started', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted });
      // plan, plan+buffer, P80
      line(g, X(10), y0 - 4, X(10), y1, { stroke: COL.ink, 'stroke-width': 1 });
      txt(g, X(10) - 3, y0 - 7, 'plan (week 10)', { 'text-anchor': 'end', 'font-size': 6, fill: COL.ink, 'font-weight': 700 });
      if (buffer > 0) {
        line(g, X(lim), y0 + 4, X(lim), y1, { stroke: COL.green, 'stroke-width': 1, 'stroke-dasharray': '2 2' });
        txt(g, X(lim) + 3, y0 + 8, 'plan + buffer', { 'font-size': 6, fill: COL.green });
      }
      line(g, X(m.p80), y0 + 16, X(m.p80), y1, { stroke: COL.red, 'stroke-width': 1, 'stroke-dasharray': '1.5 2' });
      txt(g, X(m.p80) + 3, y0 + 20, '80 % sure: week ' + m.p80.toFixed(1), { 'font-size': 6, fill: COL.red });
      // legend
      line(g, 360, y1 - 46, 376, y1 - 46, { stroke: COL.amber, 'stroke-width': 1, 'stroke-dasharray': '3 2' });
      txt(g, 380, y1 - 44, 'one input alone', { 'font-size': 6, fill: COL.muted });
      line(g, 360, y1 - 34, 376, y1 - 34, { stroke: COL.teal, 'stroke-width': 1.4 });
      txt(g, 380, y1 - 32, 'integration start = latest of ' + n + (n === 1 ? ' input' : ' inputs'), { 'font-size': 6, fill: COL.muted });
      $('mb-read').innerHTML = 'One input alone arrives by week ' + lim + ' with probability <b>' + pc(m.pOne) +
        '</b>; all ' + n + ' together with probability <b>' + pc(m.pAll) + '</b>. The integration start is 50 % likely by week <b>' +
        m.p50.toFixed(1) + '</b> and 80 % likely by week <b>' + m.p80.toFixed(1) + '</b>, so an 80 % commitment needs a buffer of <b>' +
        wk(m.buffer80) + '</b> after the planned week 10.';
    }
    on(['mb-n', 'mb-tail', 'mb-buf'], draw);
    draw();
  })();
});
