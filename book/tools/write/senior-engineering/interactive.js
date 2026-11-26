/* Interactive figures of ch/senior-engineering.html:
   Figure 6.2 value of information (decide now or run a spike first);
   Figure 14.2 review queue (one senior reviewer as the bottleneck, M/M/c). */
var SeniorModels = (function () {
  // Decide now vs spike. p: confidence that the favoured option is right; s: spike delay in team-weeks;
  // R: team-weeks to reverse a wrong choice. The spike removes three quarters of the remaining doubt.
  function voi(p) {
    const wrong = 1 - p.p;
    const now = wrong * p.R;
    const spike = p.s + wrong * p.R / 4;
    const breakeven = wrong > 0 ? (4 * p.s) / (3 * wrong) : Infinity;
    return { now, spike, breakeven, choice: now <= spike ? 'now' : 'spike' };
  }
  function fact(n) { let f = 1; for (let i = 2; i <= n; i++) f *= i; return f; }
  // Erlang C probability of waiting for c servers with offered load a (in erlangs)
  function erlangC(c, a) {
    if (a >= c) return 1;
    let sum = 0;
    for (let k = 0; k < c; k++) sum += Math.pow(a, k) / fact(k);
    const top = Math.pow(a, c) / fact(c) * c / (c - a);
    return top / (sum + top);
  }
  // Review queue: perDay requests per 8-hour day, minutes per review, share of each reviewer's time on reviews,
  // c reviewers. Returns utilisation and mean wait (working hours) before a review starts.
  function queue(p) {
    const lam = p.perDay / 8;                  // arrivals per working hour
    const mu = p.share * 60 / p.minutes;       // reviews per working hour per reviewer
    const a = lam / mu, rho = a / p.c;
    if (rho >= 1) return { rho, wq: Infinity, service: 1 / mu, pwait: 1 };
    const pw = erlangC(p.c, a);
    return { rho, wq: pw / (p.c * mu - lam), service: 1 / mu, pwait: pw };
  }
  return { voi, queue, erlangC };
})();
if (typeof module !== 'undefined') module.exports = SeniorModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e3e7ec' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const poly = (g, pts, col, w, dash) => g.appendChild(mk('polyline', Object.assign({ points: pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' '), fill: 'none', stroke: col, 'stroke-width': w }, dash ? { 'stroke-dasharray': dash } : {})));
  const dot = (g, x, y, col) => g.appendChild(mk('circle', { cx: x, cy: y, r: 3.2, fill: '#fff', stroke: col, 'stroke-width': 1.4 }));
  const f1 = v => (Math.round(v * 10) / 10).toString();

  (() => {                                          // Figure 6.2
    const g = $('voi-dyn'); if (!g) return;
    const X0 = 60, X1 = 580, Y0 = 190, Y1 = 20, RMAX = 52;
    function draw() {
      const p = +$('voi-p').value / 100, s = +$('voi-s').value, R = +$('voi-r').value;
      out('voi-p', Math.round(p * 100) + ' %'); out('voi-s', s + ' team-weeks'); out('voi-r', R + ' team-weeks');
      clear(g);
      const top = Math.max(SeniorModels.voi({ p, s, R: RMAX }).now, SeniorModels.voi({ p, s, R: RMAX }).spike);
      const ymax = Math.max(4, Math.ceil(top / 4) * 4);
      const X = r => X0 + (X1 - X0) * r / RMAX, Y = v => Y0 - (Y0 - Y1) * Math.min(v, ymax) / ymax;
      for (let r = 0; r <= RMAX; r += 4) { line(g, X(r), Y0, X(r), Y1, { stroke: COL.grid }); txt(g, X(r), Y0 + 10, String(r), { fill: COL.muted, 'font-size': 6 }); }
      for (let i = 0; i <= 4; i++) { const v = ymax * i / 4; line(g, X0, Y(v), X1, Y(v), { stroke: COL.grid }); txt(g, X0 - 5, Y(v) + 2, f1(v), { fill: COL.muted, 'font-size': 6, 'text-anchor': 'end' }); }
      line(g, X0, Y0, X1, Y0, { stroke: COL.muted }); line(g, X0, Y0, X0, Y1, { stroke: COL.muted });
      txt(g, (X0 + X1) / 2, Y0 + 24, 'cost of reversing a wrong choice (team-weeks)', { fill: COL.muted, 'font-size': 6.4 });
      txt(g, 14, (Y0 + Y1) / 2, 'expected cost (team-weeks)', { fill: COL.muted, 'font-size': 6.4, transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` });
      const A = [], B = [];
      for (let r = 0; r <= RMAX; r += 0.5) { const m = SeniorModels.voi({ p, s, R: r }); A.push([X(r), Y(m.now)]); B.push([X(r), Y(m.spike)]); }
      poly(g, A, COL.amber, 1.6); poly(g, B, COL.teal, 1.6);
      const m = SeniorModels.voi({ p, s, R });
      if (m.breakeven <= RMAX) {
        line(g, X(m.breakeven), Y0, X(m.breakeven), Y1, { stroke: COL.red, 'stroke-dasharray': '3 2' });
        txt(g, X(m.breakeven) + 4, Y0 - 5, 'break-even ' + f1(m.breakeven), { fill: COL.red, 'font-size': 6.2, 'text-anchor': 'start' });
      }
      line(g, X(R), Y0, X(R), Y1, { stroke: COL.ink, 'stroke-width': 0.6 });
      dot(g, X(R), Y(m.now), COL.amber); dot(g, X(R), Y(m.spike), COL.teal);
      g.appendChild(mk('rect', { x: X0 + 8, y: Y1 + 2, width: 150, height: 26, fill: '#fff', stroke: COL.line, 'stroke-width': 0.6, rx: 3 }));
      line(g, X0 + 14, Y1 + 10, X0 + 30, Y1 + 10, { stroke: COL.amber, 'stroke-width': 1.6 });
      txt(g, X0 + 34, Y1 + 12, 'decide now: wrong × reversal', { 'text-anchor': 'start', 'font-size': 6 });
      line(g, X0 + 14, Y1 + 21, X0 + 30, Y1 + 21, { stroke: COL.teal, 'stroke-width': 1.6 });
      txt(g, X0 + 34, Y1 + 23, 'spike first: delay + leftover risk', { 'text-anchor': 'start', 'font-size': 6 });
      const be = isFinite(m.breakeven) ? f1(m.breakeven) + ' team-weeks' : 'never';
      $('voi-read').textContent = `Deciding now costs ${f1(m.now)} team-weeks on average (a ${Math.round((1 - p) * 100)} % chance of paying ${R} to reverse). ` +
        `The spike costs ${f1(s)} up front plus ${f1(m.spike - s)} of leftover risk = ${f1(m.spike)}. ` +
        (m.choice === 'now' ? 'Decide now.' : 'Run the spike first.') + ` The spike starts to pay once reversal costs more than ${be}.`;
    }
    on(['voi-p', 'voi-s', 'voi-r'], draw); draw();
  })();

  (() => {                                          // Figure 14.2
    const g = $('q-dyn'); if (!g) return;
    const X0 = 60, X1 = 580, Y0 = 190, Y1 = 20, NMAX = 24, WMAX = 16;
    function draw() {
      const perDay = +$('q-n').value, minutes = +$('q-m').value, share = +$('q-f').value / 100, c = +$('q-c').value;
      out('q-n', perDay + ' a day'); out('q-m', minutes + ' min'); out('q-f', Math.round(share * 100) + ' %');
      out('q-c', String(c));
      clear(g);
      const X = n => X0 + (X1 - X0) * n / NMAX, Y = v => Y0 - (Y0 - Y1) * Math.min(v, WMAX) / WMAX;
      for (let n = 0; n <= NMAX; n += 2) { line(g, X(n), Y0, X(n), Y1, { stroke: COL.grid }); txt(g, X(n), Y0 + 10, String(n), { fill: COL.muted, 'font-size': 6 }); }
      for (let v = 0; v <= WMAX; v += 4) { line(g, X0, Y(v), X1, Y(v), { stroke: COL.grid }); txt(g, X0 - 5, Y(v) + 2, v + ' h', { fill: COL.muted, 'font-size': 6, 'text-anchor': 'end' }); }
      line(g, X0, Y0, X1, Y0, { stroke: COL.muted }); line(g, X0, Y0, X0, Y1, { stroke: COL.muted });
      txt(g, (X0 + X1) / 2, Y0 + 24, 'review requests per day', { fill: COL.muted, 'font-size': 6.4 });
      txt(g, 14, (Y0 + Y1) / 2, 'average wait before review starts (working hours)', { fill: COL.muted, 'font-size': 6.2, transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` });
      const curve = cc => { const pts = []; for (let n = 0.1; n <= NMAX; n += 0.1) { const q = SeniorModels.queue({ perDay: n, minutes, share, c: cc }); if (!isFinite(q.wq) || q.wq > WMAX) { pts.push([X(n), Y(WMAX)]); break; } pts.push([X(n), Y(q.wq)]); } return pts; };
      poly(g, curve(1), COL.amber, 1.6);
      if (c > 1) poly(g, curve(c), COL.teal, 1.6);
      const cap1 = 8 * share * 60 / minutes;
      if (cap1 <= NMAX) { line(g, X(cap1), Y0, X(cap1), Y1, { stroke: COL.red, 'stroke-dasharray': '3 2' }); txt(g, cap1 > 18 ? X(cap1) - 3 : X(cap1) + 3, Y1 + 8, 'capacity of one reviewer', { fill: COL.red, 'font-size': 6, 'text-anchor': cap1 > 18 ? 'end' : 'start' }); }
      const q = SeniorModels.queue({ perDay, minutes, share, c }), q1 = SeniorModels.queue({ perDay, minutes, share, c: 1 });
      line(g, X(perDay), Y0, X(perDay), Y1, { stroke: COL.ink, 'stroke-width': 0.6 });
      if (isFinite(q1.wq)) dot(g, X(perDay), Y(q1.wq), COL.amber);
      if (c > 1 && isFinite(q.wq)) dot(g, X(perDay), Y(q.wq), COL.teal);
      g.appendChild(mk('rect', { x: X0 + 8, y: Y1 + 2, width: 118, height: c > 1 ? 26 : 15, fill: '#fff', stroke: COL.line, 'stroke-width': 0.6, rx: 3 }));
      line(g, X0 + 14, Y1 + 10, X0 + 30, Y1 + 10, { stroke: COL.amber, 'stroke-width': 1.6 });
      txt(g, X0 + 34, Y1 + 12, 'one reviewer (you)', { 'text-anchor': 'start', 'font-size': 6 });
      if (c > 1) { line(g, X0 + 14, Y1 + 21, X0 + 30, Y1 + 21, { stroke: COL.teal, 'stroke-width': 1.6 }); txt(g, X0 + 34, Y1 + 23, c + ' reviewers sharing', { 'text-anchor': 'start', 'font-size': 6 }); }
      const fmt = w => !isFinite(w) ? 'unbounded: the queue grows every day' : (w < 1 ? Math.round(w * 60) + ' min' : f1(w) + ' working hours');
      let t = `Utilisation ${Math.round(q.rho * 100)} %. Average wait before a review starts: ${fmt(q.wq)}` +
        ` (the review itself occupies ${f1(q.service)} h of capacity).`;
      if (c > 1) t += ` With one reviewer it would be ${fmt(q1.wq)}.`;
      $('q-read').textContent = t;
    }
    on(['q-n', 'q-m', 'q-f', 'q-c'], draw); draw();
  })();
});
