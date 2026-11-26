/* Interactive figure of ch/standards-regulations.html, chapter 12 (Level 4 law): Figure 12.4 technical-supervision staffing (M/M/c queue). */
var L4Models = (function () {
  function erlangC(c, A) {                 // probability that a request has to wait (M/M/c)
    if (A >= c) return 1;
    let B = 1;
    for (let k = 1; k <= c; k++) B = A * B / (k + A * B);   // Erlang B recursion
    return c * B / (c - A * (1 - B));
  }
  // p: n vehicles, r requests per vehicle-hour, h handling minutes, c supervisors, t wait threshold (min), hours per day
  function model(p) {
    const lam = p.n * p.r / 60, mu = 1 / p.h, A = lam * p.h, rho = A / p.c;
    if (rho >= 1) return { lam, A, rho, stable: false, pw: 1, wq: Infinity, pLate: 1, strandMin: Infinity };
    const pw = erlangC(p.c, A), gap = p.c * mu - lam;
    const wq = pw / gap, pLate = pw * Math.exp(-gap * p.t);
    const strandMin = lam * 60 * (p.hours || 16) * (wq + p.h);     // vehicle-minutes per day spent waiting or being handled
    return { lam, A, rho, stable: true, pw, wq, pLate, strandMin };
  }
  function minStaff(p, target) {           // smallest c with P(wait > t) <= target
    for (let c = 1; c <= 60; c++) { const m = model(Object.assign({}, p, { c })); if (m.stable && m.pLate <= target) return c; }
    return null;
  }
  function maxFleet(p, target) {           // largest fleet the given c can serve at that target
    let best = 0;
    for (let n = 1; n <= 2000; n++) { const m = model(Object.assign({}, p, { n })); if (m.stable && m.pLate <= target) best = n; else if (n > best + 50) break; }
    return best;
  }
  return { erlangC, model, minStaff, maxFleet };
})();
if (typeof module !== 'undefined') module.exports = L4Models;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e3e7ec' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 12.4
    const g = $('l4-dyn'); if (!g) return;
    const X0 = 60, X1 = 560, Y0 = 170, Y1 = 22, NMAX = 120, WMAX = 10;
    const X = n => X0 + (n / NMAX) * (X1 - X0), Y = w => Y0 - Math.min(w, WMAX) / WMAX * (Y0 - Y1);
    function curve(c, p, color, dash) {
      const pts = [];
      for (let n = 1; n <= NMAX; n++) {
        const m = L4Models.model(Object.assign({}, p, { n, c }));
        if (!m.stable || m.wq > WMAX) { pts.push(X(n) + ',' + Y(WMAX)); break; }
        pts.push(X(n) + ',' + Y(m.wq));
      }
      g.appendChild(mk('polyline', Object.assign({ points: pts.join(' '), fill: 'none', stroke: color, 'stroke-width': 1.5 }, dash ? { 'stroke-dasharray': '4 3' } : {})));
      const last = pts[pts.length - 1].split(',');
      txt(g, Math.min(+last[0] + 4, X1 - 4), Math.max(+last[1] - 4, Y1 + 8), c + (c === 1 ? ' supervisor' : ' supervisors'), { fill: color, 'text-anchor': +last[0] + 4 > X1 - 40 ? 'end' : 'start', 'font-size': 6.2 });
    }
    function draw() {
      const p = { n: +$('l4-n').value, r: +$('l4-r').value, h: +$('l4-h').value, c: +$('l4-c').value, t: 2, hours: 16 };
      out('l4-n', p.n + ' vehicles'); out('l4-r', p.r.toFixed(1) + ' per hour'); out('l4-h', p.h + ' min'); out('l4-c', String(p.c));
      clear(g);
      for (let w = 0; w <= WMAX; w += 2) {
        g.appendChild(mk('line', { x1: X0, y1: Y(w), x2: X1, y2: Y(w), stroke: COL.grid, 'stroke-width': 0.6 }));
        txt(g, X0 - 6, Y(w) + 2.2, String(w), { 'text-anchor': 'end', fill: COL.muted });
      }
      for (let n = 0; n <= NMAX; n += 20) txt(g, X(n), Y0 + 10, String(n), { fill: COL.muted });
      g.appendChild(mk('line', { x1: X0, y1: Y0, x2: X1, y2: Y0, stroke: COL.line, 'stroke-width': 0.8 }));
      txt(g, (X0 + X1) / 2, Y0 + 21, 'vehicles in the operating area served by one control room', { fill: COL.muted });
      txt(g, 14, (Y0 + Y1) / 2, 'mean wait for a supervisor (min)', { fill: COL.muted, transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` });
      if (p.c > 1) curve(p.c - 1, p, COL.line, true);
      curve(p.c + 1, p, COL.amber, true);
      curve(p.c, p, COL.teal, false);
      const m = L4Models.model(p);
      const yy = m.stable ? Y(m.wq) : Y(WMAX);
      g.appendChild(mk('line', { x1: X(p.n), y1: Y0, x2: X(p.n), y2: Y1, stroke: COL.red, 'stroke-width': 0.6, 'stroke-dasharray': '2 2' }));
      g.appendChild(mk('circle', { cx: X(p.n), cy: yy, r: 3, fill: COL.red }));
      const need = L4Models.minStaff(p, 0.05), cap = L4Models.maxFleet(p, 0.05);
      const pct = v => (100 * v).toFixed(v < 0.1 ? 1 : 0) + ' %';
      let s;
      if (!m.stable) s = `Overloaded: ${p.n} vehicles create ${m.A.toFixed(2)} supervisor-equivalents of work, more than the ${p.c} on shift. The queue grows without limit; vehicles stay in the minimal-risk condition. Needed for P(wait > 2 min) ≤ 5 %: ${need} supervisors.`;
      else s = `Load ${m.A.toFixed(2)} supervisor-equivalents, utilisation ${pct(m.rho)}. A request waits with probability ${pct(m.pw)}; mean wait ${m.wq < 0.1 ? (m.wq * 60).toFixed(0) + ' s' : m.wq.toFixed(1) + ' min'}; P(wait > 2 min) = ${pct(m.pLate)}. Vehicles spend about ${Math.round(m.strandMin)} vehicle-minutes per 16-hour day stopped for supervision. For P(wait > 2 min) ≤ 5 % this fleet needs ${need} supervisors; ${p.c} can carry up to ${cap} vehicles.`;
      $('l4-read').textContent = s;
    }
    on(['l4-n', 'l4-r', 'l4-h', 'l4-c'], draw); draw();
  })();
});
