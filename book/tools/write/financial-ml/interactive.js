/* Interactive figures of ch/financial-ml.html: Figure 3.1 walking the book, Figure 6.2 Avellaneda-Stoikov quotes,
   Figure 8.1 the best of N zero-skill backtests. */
var FinModels = (function () {
  const ASKS = [[100.01, 800], [100.02, 1200], [100.03, 1500], [100.04, 2000], [100.05, 2500], [100.06, 3000], [100.07, 3500], [100.08, 4000]];
  const BIDS = [[99.99, 900], [99.98, 1300], [99.97, 1600], [99.96, 2100]];
  function book(thin) { const f = thin ? 0.25 : 1; return { asks: ASKS.map(([p, q]) => [p, Math.round(q * f)]), bids: BIDS.map(([p, q]) => [p, Math.round(q * f)]) }; }
  function walk(size, thin) {          // market buy of `size` shares against the ask side
    const b = book(thin), mid = (b.asks[0][0] + b.bids[0][0]) / 2; let left = size, cost = 0; const fills = [];
    for (const [p, q] of b.asks) { const t = Math.min(left, q); fills.push(t); cost += t * p; left -= t; }
    const filled = size - left, vwap = filled ? cost / filled : mid;
    let newAsk = null; for (let i = 0; i < b.asks.length; i++) if (fills[i] < b.asks[i][1]) { newAsk = b.asks[i][0]; break; }
    const levels = fills.filter(x => x > 0).length;
    return { book: b, mid, fills, filled, unfilled: left, vwap, levels, slipMidBp: (vwap - mid) / mid * 1e4,
             halfSpreadBp: (b.asks[0][0] - mid) / mid * 1e4, newAsk, newMid: newAsk ? (newAsk + b.bids[0][0]) / 2 : null };
  }
  function as(p) {                     // Avellaneda-Stoikov 2008, s = mid, q = inventory
    const k = 1.5, A = 140, s = 100;
    const r = s - p.q * p.gamma * p.sigma * p.sigma * p.tau;
    const spread = p.gamma * p.sigma * p.sigma * p.tau + 2 / p.gamma * Math.log(1 + p.gamma / k);
    const bid = r - spread / 2, ask = r + spread / 2;
    return { s, r, spread, bid, ask, lb: A * Math.exp(-k * (s - bid)), la: A * Math.exp(-k * (ask - s)) };
  }
  function erf(x) { const t = 1 / (1 + 0.3275911 * Math.abs(x)); const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x); return x >= 0 ? y : -y; }
  const Phi = x => 0.5 * (1 + erf(x / Math.SQRT2)), phi = x => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
  function ppf(p) { let lo = -10, hi = 10; for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; if (Phi(m) < p) lo = m; else hi = m; } return (lo + hi) / 2; }
  function emax(n) { if (n <= 1) return 0; const g = 0.5772156649; return (1 - g) * ppf(1 - 1 / n) + g * ppf(1 - 1 / (n * Math.E)); }
  function bestOf(p) {                 // N zero-skill strategies, Sharpe estimate sd = 1/sqrt(years)
    const sd = 1 / Math.sqrt(p.years), eBest = emax(p.n) * sd;
    const pNoise = 1 - Math.pow(Phi(p.sr / sd), p.n);          // P(best of N noise >= observed)
    const single = 1 - Phi(p.sr / sd);                          // one-trial p-value
    const need95 = ppf(Math.pow(0.95, 1 / p.n)) * sd;           // Sharpe the best must beat for 5% family-wise
    return { sd, eBest, pNoise, single, need95,
             pdf1: x => phi(x / sd) / sd, pdfMax: x => p.n * phi(x / sd) * Math.pow(Phi(x / sd), p.n - 1) / sd };
  }
  return { walk, as, bestOf, emax, Phi };
})();
if (typeof module !== 'undefined') module.exports = FinModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealbg: '#e9f5f5', red: '#c4473a', redbg: '#fbeceb', amber: '#d48a1e', amberbg: '#fdf4e6', grid: '#e6eaef' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 1 }, o)));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const fmt = n => n.toLocaleString('en-US');

  (() => {                                          // Figure 3.1 walking the book
    const g = $('wb-dyn'); if (!g) return;
    function draw() {
      const size = +$('wb-size').value, thin = $('wb-mode').value === 'thin';
      out('wb-size', fmt(size) + ' shares');
      const m = FinModels.walk(size, thin); clear(g);
      const cx = 120, sc = 0.034, row = 15; let y = 14;
      txt(g, cx, 9, 'price', { 'font-weight': 600 }); txt(g, cx + 70, 9, 'asks: shaded = taken by the order', { fill: COL.red, 'text-anchor': 'start' });
      for (let i = m.book.asks.length - 1; i >= 0; i--) {
        const [p, q] = m.book.asks[i], f = m.fills[i];
        txt(g, cx, y + 10, p.toFixed(2), { 'font-family': 'ui-monospace, monospace' });
        rect(g, cx + 24, y + 2, q * sc, 11, { fill: COL.redbg, stroke: COL.red, 'stroke-width': 0.6 });
        if (f > 0) rect(g, cx + 24, y + 2, f * sc, 11, { fill: COL.amber, opacity: 0.55 });
        txt(g, cx + 28 + q * sc, y + 10, fmt(q), { 'text-anchor': 'start', 'font-size': 5.8, fill: COL.muted });
        y += row;
      }
      line(g, 20, y + 2, 300, y + 2, { 'stroke-dasharray': '2 2' }); txt(g, 22, y - 1, 'mid ' + m.mid.toFixed(3), { 'text-anchor': 'start', 'font-size': 5.8, fill: COL.muted }); y += 5;
      for (const [p, q] of m.book.bids) {
        txt(g, cx, y + 10, p.toFixed(2), { 'font-family': 'ui-monospace, monospace' });
        rect(g, cx - 24 - q * sc, y + 2, q * sc, 11, { fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.6 }); y += row;
      }
      // cost curve
      const x0 = 360, x1 = 585, y0 = 20, y1 = 170, maxS = 20000, maxB = 10;
      const X = s => x0 + (x1 - x0) * s / maxS, Y = b => y1 - (y1 - y0) * Math.min(b, maxB) / maxB;
      line(g, x0, y1, x1, y1); line(g, x0, y0, x0, y1);
      for (const b of [0, 2, 4, 6, 8, 10]) { line(g, x0, Y(b), x1, Y(b), { stroke: COL.grid }); txt(g, x0 - 4, Y(b) + 2, b + ' bp', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }); }
      for (const s of [0, 5000, 10000, 15000, 20000]) txt(g, X(s), y1 + 9, s ? (s / 1000) + 'k' : '0', { 'font-size': 5.8, fill: COL.muted });
      txt(g, (x0 + x1) / 2, y1 + 19, 'order size (shares)', { fill: COL.muted, 'font-size': 6 });
      txt(g, (x0 + x1) / 2, 12, 'average price above mid', { 'font-weight': 600 });
      for (const th of [false, true]) {
        const pts = []; for (let s = 100; s <= maxS; s += 100) { const w = FinModels.walk(s, th); if (w.unfilled > 0) break; pts.push(X(s).toFixed(1) + ',' + Y(w.slipMidBp).toFixed(1)); }
        g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: th ? COL.red : COL.teal, 'stroke-width': th === thin ? 1.6 : 0.8, 'stroke-dasharray': th === thin ? '' : '3 2' }));
      }
      txt(g, X(15500), Y(1.6), 'normal book', { fill: COL.teal, 'font-size': 6 }); txt(g, X(4200), Y(8.6), 'thin book', { fill: COL.red, 'font-size': 6, 'text-anchor': 'start' });
      if (!m.unfilled) g.appendChild(mk('circle', { cx: X(size), cy: Y(m.slipMidBp), r: 3, fill: thin ? COL.red : COL.teal }));
      $('wb-read').textContent = m.unfilled
        ? `The visible book holds only ${fmt(m.filled)} shares: ${fmt(m.unfilled)} shares find no seller on the screen. Average price so far ${m.vwap.toFixed(4)}, ${m.slipMidBp.toFixed(1)} bp above the mid.`
        : `Buying ${fmt(size)} shares takes ${m.levels} price level${m.levels > 1 ? 's' : ''}. Average price ${m.vwap.toFixed(4)}: ${m.slipMidBp.toFixed(2)} bp above the mid, of which ${m.halfSpreadBp.toFixed(1)} bp is the half-spread and ${(m.slipMidBp - m.halfSpreadBp).toFixed(2)} bp is walking the book. Afterwards the best ask is ${m.newAsk.toFixed(2)} and the mid ${m.newMid.toFixed(3)}, until new sellers arrive.`;
    }
    on(['wb-size', 'wb-mode'], draw); draw();
  })();

  (() => {                                          // Figure 6.2 Avellaneda-Stoikov
    const g = $('as-dyn'); if (!g) return;
    function draw() {
      const q = +$('as-q').value, gamma = +$('as-g').value, sigma = +$('as-s').value, tau = +$('as-t').value;
      out('as-q', (q > 0 ? '+' : '') + q); out('as-g', gamma.toFixed(2)); out('as-s', sigma.toFixed(1)); out('as-t', tau.toFixed(2));
      const m = FinModels.as({ q, gamma, sigma, tau }); clear(g);
      const x0 = 40, x1 = 560, lo = 94, hi = 106, X = p => x0 + (x1 - x0) * (Math.max(lo, Math.min(hi, p)) - lo) / (hi - lo), ya = 130;
      line(g, x0, ya, x1, ya, { stroke: COL.ink });
      for (let p = lo; p <= hi; p += 1) { line(g, X(p), ya, X(p), ya + 3); txt(g, X(p), ya + 11, String(p), { 'font-size': 5.8, fill: COL.muted }); }
      txt(g, (x0 + x1) / 2, ya + 22, 'price', { 'font-size': 6, fill: COL.muted });
      const mark = (p, lab, col, y, dy) => { line(g, X(p), y, X(p), ya, { stroke: col, 'stroke-width': 1.3, 'stroke-dasharray': lab === 'mid s' ? '' : '' }); txt(g, X(p), y - 3 + (dy || 0), lab, { fill: col, 'font-weight': 600 }); };
      rect(g, X(m.bid), ya - 6, X(m.ask) - X(m.bid), 6, { fill: COL.amberbg, stroke: COL.amber, 'stroke-width': 0.6 });
      mark(m.s, 'mid s', COL.ink, 84); mark(m.r, 'reservation r', COL.amber, 100, -2);
      mark(m.bid, 'bid', COL.teal, 112); mark(m.ask, 'ask', COL.red, 112);
      const bh = v => Math.min(46, v * 0.5);
      rect(g, X(m.bid) - 14, 68 - bh(m.lb), 10, bh(m.lb), { fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.7 });
      rect(g, X(m.ask) + 4, 68 - bh(m.la), 10, bh(m.la), { fill: COL.redbg, stroke: COL.red, 'stroke-width': 0.7 });
      txt(g, X(m.bid) - 9, 64 - bh(m.lb), m.lb.toFixed(0), { 'font-size': 5.8, fill: COL.teal });
      txt(g, X(m.ask) + 9, 64 - bh(m.la), m.la.toFixed(0), { 'font-size': 5.8, fill: COL.red });
      txt(g, x0, 14, 'bars: expected fills per unit time on each side, A·e^(-k·distance)', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6 });
      if (m.r < lo || m.r > hi) txt(g, m.r < lo ? x0 + 4 : x1 - 4, 60, 'r off scale', { fill: COL.amber, 'text-anchor': m.r < lo ? 'start' : 'end' });
      const lean = q === 0 ? 'Flat inventory: the quotes sit symmetrically around the mid.' : q > 0
        ? `Long ${q}: both quotes move down by ${(m.s - m.r).toFixed(2)}, so the ask is hit ${(m.la / m.lb).toFixed(1)} times as often as the bid and the inventory drifts back towards zero.`
        : `Short ${-q}: both quotes move up by ${(m.r - m.s).toFixed(2)}, so the bid is hit ${(m.lb / m.la).toFixed(1)} times as often as the ask and the inventory drifts back towards zero.`;
      $('as-read').textContent = `Reservation price ${m.r.toFixed(2)}, quoted spread ${m.spread.toFixed(2)} (bid ${m.bid.toFixed(2)}, ask ${m.ask.toFixed(2)}). ${lean}`;
    }
    on(['as-q', 'as-g', 'as-s', 'as-t'], draw); draw();
  })();

  (() => {                                          // Figure 8.1 best of N
    const g = $('bo-dyn'); if (!g) return;
    function draw() {
      const n = Math.round(Math.pow(10, +$('bo-n').value)), years = +$('bo-y').value, sr = +$('bo-sr').value;
      out('bo-n', fmt(n)); out('bo-y', years + (years === 1 ? ' year' : ' years')); out('bo-sr', sr.toFixed(2));
      const m = FinModels.bestOf({ n, years, sr }); clear(g);
      const x0 = 50, x1 = 580, y0 = 20, y1 = 160, lo = -2, hi = 4, X = v => x0 + (x1 - x0) * (v - lo) / (hi - lo);
      let ymax = 0; for (let v = lo; v <= hi; v += 0.02) ymax = Math.max(ymax, m.pdf1(v), m.pdfMax(v));
      const Y = d => y1 - (y1 - y0) * d / ymax;
      line(g, x0, y1, x1, y1);
      for (let v = lo; v <= hi; v += 1) { line(g, X(v), y1, X(v), y1 + 3); txt(g, X(v), y1 + 11, String(v), { 'font-size': 5.8, fill: COL.muted }); }
      txt(g, (x0 + x1) / 2, y1 + 22, 'annualised Sharpe ratio measured in the backtest', { 'font-size': 6, fill: COL.muted });
      const curve = (f, col, w) => { const pts = []; for (let v = lo; v <= hi; v += 0.02) pts.push(X(v).toFixed(1) + ',' + Y(f(v)).toFixed(1)); g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: col, 'stroke-width': w })); };
      curve(m.pdf1, COL.muted, 1); if (n > 1) curve(m.pdfMax, COL.amber, 1.5);
      line(g, X(m.eBest), y0, X(m.eBest), y1, { stroke: COL.amber, 'stroke-dasharray': '3 2' }); txt(g, X(m.eBest), y0 - 4, (n > 1 ? 'expected best of ' + fmt(n) + ': ' : 'expected best ') + m.eBest.toFixed(2), { fill: COL.amber, 'font-weight': 600 });
      line(g, X(sr), y0 + 12, X(sr), y1, { stroke: COL.teal, 'stroke-width': 1.6 }); txt(g, X(sr) + 4, y0 + 20, 'your backtest', { fill: COL.teal, 'font-weight': 600, 'text-anchor': 'start' });
      txt(g, X(-1.2), Y(m.pdf1(0)) + 18, 'one zero-skill strategy', { fill: COL.muted, 'font-size': 6 });
      const pct = v => v < 0.001 ? '<0.1%' : (v * 100).toFixed(v < 0.1 ? 1 : 0) + '%';
      $('bo-read').textContent = `With ${fmt(n)} tr${n === 1 ? 'y' : 'ies'} over ${years} year${years === 1 ? '' : 's'}, a Sharpe estimate of a strategy with no skill has a spread of ±${m.sd.toFixed(2)}, and the best of them is expected at ${m.eBest.toFixed(2)}. ` +
        `Chance that pure noise produces a best backtest of ${sr.toFixed(2)} or more: ${pct(m.pNoise)} (a single honest trial: ${pct(m.single)}). To be significant at 5% after ${fmt(n)} tr${n === 1 ? 'y' : 'ies'}, the best Sharpe must exceed ${m.need95.toFixed(2)}.`;
    }
    on(['bo-n', 'bo-y', 'bo-sr'], draw); draw();
  })();
});
