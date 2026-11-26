/* Interactive figures of ch/engineering-management.html:
   Figure 2.3 interview panel model (validity, number of interviews, correlated judgements, bar);
   Figure 6.2 hiring plan versus team capacity (hiring rate, notice period, ramp-up, interview load). */
var EmModels = (function () {
  const SQ2 = Math.SQRT2;
  function erf(x) {                       // Abramowitz-Stegun 7.1.26, |error| < 1.5e-7
    const s = x < 0 ? -1 : 1; x = Math.abs(x);
    const t = 1 / (1 + 0.3275911 * x);
    const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
    return s * y;
  }
  const Phi = z => 0.5 * (1 + erf(z / SQ2));
  const phi = z => Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI);
  function zq(p) {                        // inverse normal CDF by bisection (p in (0,1))
    let lo = -8, hi = 8;
    for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; if (Phi(m) < p) lo = m; else hi = m; }
    return (lo + hi) / 2;
  }

  /* Panel model. True job performance a ~ N(0,1). One interview: s = a + e with corr(s, a) = r,
     so var(e) = 1/r^2 - 1. k interviews are averaged; their errors correlate with rho (shared impressions,
     discussing before writing, the same question asked twice). Hire the top `hire` share of the panel score.
     "Strong" = top `strong` share of true performance. */
  function panel(p) {
    const r = p.r, k = p.k, rho = p.rho, hire = p.hire, strong = p.strong == null ? 0.25 : p.strong;
    const ve = 1 / (r * r) - 1;
    const vbar = ve * (rho + (1 - rho) / k);       // variance of the averaged error
    const sdE = Math.sqrt(vbar);
    const R = 1 / Math.sqrt(1 + vbar);              // validity of the whole panel
    const t = zq(1 - hire) * Math.sqrt(1 + vbar);   // threshold on the panel mean
    const aS = zq(1 - strong);                      // threshold on true performance
    const curve = [];
    let pHire = 0, pHireStrong = 0, dz = 0.01;
    for (let a = -6; a <= 6; a += dz) {
      const ph = 1 - Phi((t - a) / sdE);
      const w = phi(a) * dz;
      pHire += w * ph; if (a >= aS) pHireStrong += w * ph;
    }
    for (let i = 0; i <= 60; i++) { const a = -3 + i * 0.1; curve.push([a, 1 - Phi((t - a) / sdE)]); }
    const precision = pHireStrong / pHire;          // share of hires who are strong
    const missed = 1 - pHireStrong / strong;        // share of strong candidates rejected
    return { R, t, aS, curve, precision, missed, pHire, kEff: 1 / (rho + (1 - rho) / k) };
  }

  /* Capacity model, month by month, in engineer-equivalents. A team of `base` engineers makes `perMonth`
     offers per month for `months` months. Each hire costs `ih` engineer-hours of interviewing (spread over the
     offer month), starts `notice` months after the offer, ramps linearly to full productivity over `ramp`
     months, and needs mentoring that starts at `mentor` of an engineer and falls as the hire ramps. */
  function capacity(p) {
    const base = p.base == null ? 6 : p.base, H = p.months, h = p.perMonth, ih = p.ih, N = p.horizon || 24;
    const hpm = p.hoursPerMonth || 140, mentor = p.mentor == null ? 0.3 : p.mentor;
    const cap = [], heads = [];
    let cum = 0, breakEven = null;
    for (let t = 0; t < N; t++) {
      let c = base, n = base;
      if (t < H) c -= h * ih / hpm;                                  // interviewing
      for (let m = 0; m < H; m++) {                                   // cohort offered in month m
        const j = t - (m + p.notice);                                 // months since start
        if (j < 0) continue;
        const prod = Math.min(1, (j + 0.5) / p.ramp);
        c += h * (prod - mentor * (1 - prod)); n += h;
      }
      cap.push(c); heads.push(n);
      cum += c - base;
      if (breakEven === null && t > 0 && cum >= 0 && c > base) breakEven = t;
    }
    const minCap = Math.min.apply(null, cap);
    return { cap, heads, minCap, minAt: cap.indexOf(minCap), breakEven, end: cap[N - 1], hires: h * H };
  }
  return { Phi, zq, panel, capacity };
})();
if (typeof module !== 'undefined') module.exports = EmModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3f8f4a', grid: '#e3e8ee' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const ln = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const pct = v => Math.round(v * 100) + ' %';

  (() => {                                          // Figure 2.3 interview panel
    const g = $('pn-dyn'); if (!g) return;
    function draw() {
      const r = +$('pn-r').value, k = +$('pn-k').value, rho = +$('pn-rho').value, hire = +$('pn-bar').value;
      out('pn-r', r.toFixed(2)); out('pn-k', String(k)); out('pn-rho', rho.toFixed(1)); out('pn-bar', Math.round(hire * 100) + '%');
      const m = EmModels.panel({ r, k, rho, hire });
      clear(g);
      const X0 = 60, X1 = 400, Y0 = 170, Y1 = 30, X = a => X0 + (a + 3) / 6 * (X1 - X0), Y = v => Y0 - v * (Y0 - Y1);
      // population density (grey) and the strong region
      g.appendChild(mk('rect', { x: X(m.aS), y: Y1, width: X1 - X(m.aS), height: Y0 - Y1, fill: '#f1f6ee' }));
      txt(g, (X(m.aS) + X1) / 2, Y1 - 4, 'strong candidates (top 25 %)', { fill: COL.green, 'font-size': 6.2 });
      const dens = []; for (let i = 0; i <= 60; i++) { const a = -3 + i * 0.1; dens.push(X(a) + ',' + Y(Math.exp(-a * a / 2) * 0.55)); }
      g.appendChild(mk('polyline', { points: dens.join(' '), fill: 'none', stroke: COL.line, 'stroke-width': 1, 'stroke-dasharray': '3 2' }));
      for (const v of [0, 0.5, 1]) { ln(g, X0, Y(v), X1, Y(v), { stroke: COL.grid }); txt(g, X0 - 5, Y(v) + 2, (v * 100) + ' %', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 }); }
      ln(g, X0, Y0, X1, Y0, { stroke: COL.muted });
      for (const a of [-2, -1, 0, 1, 2]) txt(g, X(a), Y0 + 10, (a > 0 ? '+' : '') + a + ' SD', { fill: COL.muted, 'font-size': 6 });
      txt(g, (X0 + X1) / 2, Y0 + 21, 'true job performance of the candidate', { fill: COL.muted, 'font-size': 6.2 });
      txt(g, 18, (Y0 + Y1) / 2, 'P(offer)', { fill: COL.muted, 'font-size': 6.2, transform: `rotate(-90 18 ${(Y0 + Y1) / 2})` });
      g.appendChild(mk('polyline', { points: m.curve.map(([a, v]) => X(a) + ',' + Y(v)).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.8 }));
      txt(g, X(-2.6), Y(0.92), 'grey dashes: how common', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 5.8 });
      txt(g, X(-2.6), Y(0.84), 'teal: chance of an offer', { 'text-anchor': 'start', fill: COL.teal, 'font-size': 5.8 });
      // bars on the right
      const bx = 445, bw = 120;
      const bar = (y, lab, v, col) => {
        txt(g, bx, y - 4, lab, { 'text-anchor': 'start', 'font-size': 6.2 });
        g.appendChild(mk('rect', { x: bx, y, width: bw, height: 10, fill: '#f3f6f9', stroke: COL.line, 'stroke-width': 0.6 }));
        g.appendChild(mk('rect', { x: bx, y, width: bw * Math.max(0, Math.min(1, v)), height: 10, fill: col }));
        txt(g, bx + bw + 4, y + 7.5, pct(v), { 'text-anchor': 'start', 'font-size': 6.4, 'font-weight': 600 });
      };
      bar(46, 'Validity of the whole panel', m.R, COL.ink);
      bar(82, 'Hires who are strong', m.precision, COL.green);
      bar(118, 'Strong candidates rejected', m.missed, COL.red);
      txt(g, bx, 152, 'Independent views worth: ' + m.kEff.toFixed(1), { 'text-anchor': 'start', 'font-size': 6.2, fill: COL.muted });
      txt(g, bx, 162, '(a random pick: 25 % strong)', { 'text-anchor': 'start', 'font-size': 6, fill: COL.muted });
      $('pn-read').textContent = `${k} interview${k > 1 ? 's' : ''} of validity ${r.toFixed(2)} with error correlation ${rho.toFixed(1)} act like ${m.kEff.toFixed(1)} independent ones; the panel's validity is ${m.R.toFixed(2)}. Making offers to the top ${pct(hire)}, ${pct(m.precision)} of the people you hire are strong, and ${pct(m.missed)} of the strong candidates are turned away.`;
    }
    on(['pn-r', 'pn-k', 'pn-rho', 'pn-bar'], draw); draw();
  })();

  (() => {                                          // Figure 6.2 hiring versus capacity
    const g = $('hc-dyn'); if (!g) return;
    function draw() {
      const h = +$('hc-rate').value, notice = +$('hc-notice').value, ramp = +$('hc-ramp').value, ih = +$('hc-ih').value;
      out('hc-rate', h + ' / month'); out('hc-notice', notice + ' mo'); out('hc-ramp', ramp + ' mo'); out('hc-ih', ih + ' h');
      const m = EmModels.capacity({ base: 6, months: 6, perMonth: h, notice, ramp, ih, horizon: 24 });
      clear(g);
      const X0 = 60, X1 = 560, Y0 = 160, Y1 = 25, N = 24, vmax = 16;
      const X = t => X0 + t * (X1 - X0) / (N - 1), Y = v => Y0 - v / vmax * (Y0 - Y1);
      for (const v of [0, 4, 8, 12, 16]) { ln(g, X0, Y(v), X1, Y(v), { stroke: COL.grid }); txt(g, X0 - 5, Y(v) + 2, String(v), { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 }); }
      g.appendChild(mk('rect', { x: X(0), y: Y1, width: X(5) - X(0), height: Y0 - Y1, fill: '#fdf4e6', opacity: 0.7 }));
      txt(g, (X(0) + X(5)) / 2, Y1 + 8, 'hiring push: offers in months 0 to 5', { fill: '#9a5c08', 'font-size': 6 });
      for (let t = 0; t < N; t += 3) txt(g, X(t), Y0 + 10, String(t), { fill: COL.muted, 'font-size': 6 });
      txt(g, (X0 + X1) / 2, Y0 + 21, 'month', { fill: COL.muted, 'font-size': 6.2 });
      txt(g, 18, (Y0 + Y1) / 2, 'engineer-equivalents', { fill: COL.muted, 'font-size': 6.2, transform: `rotate(-90 18 ${(Y0 + Y1) / 2})` });
      ln(g, X0, Y(6), X1, Y(6), { stroke: COL.muted, 'stroke-dasharray': '4 3' });
      g.appendChild(mk('polyline', { points: m.heads.map((v, t) => X(t) + ',' + Y(v)).join(' '), fill: 'none', stroke: COL.line, 'stroke-width': 1.2 }));
      g.appendChild(mk('polyline', { points: m.cap.map((v, t) => X(t) + ',' + Y(v)).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.8 }));
      g.appendChild(mk('circle', { cx: X(m.minAt), cy: Y(m.minCap), r: 2.6, fill: COL.red }));
      txt(g, X1, Y(m.heads[N - 1]) - 4, 'people on the team', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      txt(g, X1, Y(m.cap[N - 1]) + 9, 'effective capacity', { 'text-anchor': 'end', fill: COL.teal, 'font-size': 6 });
      txt(g, X(23), Y(6) - 3, 'no hiring: 6', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      const be = m.breakEven === null ? 'not within 24 months' : 'month ' + m.breakEven;
      $('hc-read').textContent = `${m.hires} hires. Capacity bottoms at ${m.minCap.toFixed(1)} in month ${m.minAt}, ${(6 - m.minCap > 0 ? (6 - m.minCap).toFixed(1) + ' below' : 'never below')} the team of six; the extra work done catches up with the work lost by ${be}. At month 23 the team delivers about ${m.end.toFixed(1)} engineer-equivalents.`;
    }
    on(['hc-rate', 'hc-notice', 'hc-ramp', 'hc-ih'], draw); draw();
  })();
});
