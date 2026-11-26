/* Interactive figures of ch/functional-safety.html, chapter 12: Figure 12.2 (per-frame recall to late track
   confirmation with correlated misses), Figure 12.7 (how much exposure a release gate needs to see a regression). */
var MlModels = (function () {
  // Probability that an M-of-N confirmation rule has NOT fired after K frames, when per-frame detections follow a
  // two-state Markov chain (Gilbert-Elliott) with stationary recall r and mean miss-burst length L frames.
  // L = null means independent frames (burst length 1/r on average).
  function lateConfirm(p) {
    const r = p.r, q = 1 - r, M = p.M, N = p.N, K = p.K;
    let a, b;                                    // a = P(miss | miss), b = P(miss | hit)
    if (!p.L) { a = q; b = q; } else { a = 1 - 1 / p.L; b = q * (1 - a) / r; if (b > 1) b = 1; }
    const mask = (1 << N) - 1, pop = x => { let c = 0; while (x) { c += x & 1; x >>= 1; } return c; };
    // state: window bits (bit0 = most recent frame, 1 = hit); prob array over 2^N windows, frame 0 handled apart
    let P = new Float64Array(1 << N), first = true;
    for (let k = 0; k < K; k++) {
      const Q = new Float64Array(1 << N);
      if (first) { Q[1] = r; Q[0] = q; first = false; }
      else for (let w = 0; w <= mask; w++) {
        const pw = P[w]; if (!pw) continue;
        const pm = (w & 1) ? b : a;              // last frame hit -> miss prob b; last frame miss -> a
        Q[((w << 1) | 1) & mask] += pw * (1 - pm);
        Q[(w << 1) & mask] += pw * pm;
      }
      for (let w = 0; w <= mask; w++) if (pop(w) >= M) Q[w] = 0;   // confirmed: absorbed, leaves the sum
      P = Q;
    }
    let s = 0; for (let w = 0; w <= mask; w++) s += P[w];
    return s;
  }
  // Release gate: two arms with equal exposure D (km each), baseline rate l0 per km, candidate l0*(1+reg).
  // One-sided test at alpha = 5 %, normal approximation of the difference of Poisson counts.
  const Phi = z => { const t = 1 / (1 + 0.2316419 * Math.abs(z)), d = 0.3989422804 * Math.exp(-z * z / 2);
    const p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
    return z > 0 ? 1 - p : p; };
  function power(p) {
    const l0 = p.l0, l1 = l0 * (1 + p.reg), D = p.D, za = 1.6449, zb = 0.8416;
    const pw = Phi((D * (l1 - l0) - za * Math.sqrt(D * 2 * l0)) / Math.sqrt(D * (l0 + l1)));
    const need = Math.pow(za * Math.sqrt(2 * l0) + zb * Math.sqrt(l0 + l1), 2) / Math.pow(l1 - l0, 2);
    return { power: pw, need, events0: D * l0, events1: D * l1 };
  }
  return { lateConfirm, power };
})();
if (typeof module !== 'undefined') module.exports = MlModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e3e7ec' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const ln = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const sci = v => { if (v >= 0.01) return (v * 100).toFixed(v >= 0.1 ? 0 : 1) + ' %'; if (v < 1e-12) return '< 10⁻¹²';
    const e = Math.floor(Math.log10(v)), m = v / Math.pow(10, e); return m.toFixed(1) + '·10' + String(e).replace('-', '⁻').replace(/\d/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'[d]); };
  const n2 = x => x >= 100 ? Math.round(x).toLocaleString('en-US') : x >= 10 ? String(Math.round(x)) : x.toFixed(1).replace(/\.0$/, '');
  const km = v => v >= 1e9 ? n2(v / 1e9) + ' billion km' : v >= 1e6 ? n2(v / 1e6) + ' million km' : v >= 1e3 ? n2(v / 1e3) + ' thousand km' : Math.round(v) + ' km';
  const kmTick = v => v >= 1e9 ? (v / 1e9) + ' bn km' : v >= 1e6 ? (v / 1e6) + 'M km' : v >= 1e3 ? (v / 1e3) + 'k km' : v + ' km';
  const pow10 = r => { const e = Math.round(Math.log10(r)); return '10' + String(e).replace(/\d/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'[d]); };

  (() => {                                          // Figure 12.2
    const g = $('mlc-dyn'); if (!g) return;
    const X0 = 60, X1 = 560, Y0 = 20, Y1 = 170, rMin = 0.70, rMax = 0.99, eMin = -12;
    const X = r => X0 + (r - rMin) / (rMax - rMin) * (X1 - X0);
    const Y = v => { const e = Math.max(eMin, Math.log10(Math.max(v, 1e-12))); return Y0 + (0 - e) / (0 - eMin) * (Y1 - Y0); };
    function draw() {
      const r = +$('mlc-r').value, L = +$('mlc-L').value, K = +$('mlc-K').value, [M, N] = $('mlc-rule').value.split('/').map(Number);
      out('mlc-r', (r * 100).toFixed(0) + ' %');
      out('mlc-L', L === 1 ? 'independent' : L + ' frames (' + Math.round(L * 1000 / 30) + ' ms)');
      out('mlc-K', K + ' frames (' + (K / 30).toFixed(2) + ' s)');
      const LL = L === 1 ? null : L;
      clear(g);
      for (let e = 0; e >= eMin; e -= 3) { ln(g, X0, Y(Math.pow(10, e)), X1, Y(Math.pow(10, e)), { stroke: COL.grid }); txt(g, X0 - 6, Y(Math.pow(10, e)) + 2, e === 0 ? '1' : '10' + String(e).replace('-', '⁻').replace(/\d/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'[d]), { 'text-anchor': 'end', fill: COL.muted }); }
      for (let rr = 0.70; rr <= 0.991; rr += 0.05) { ln(g, X(rr), Y1, X(rr), Y1 + 3); txt(g, X(rr), Y1 + 11, Math.round(rr * 100) + ' %', { fill: COL.muted }); }
      ln(g, X0, Y0, X0, Y1, { stroke: COL.muted }); ln(g, X0, Y1, X1, Y1, { stroke: COL.muted });
      txt(g, (X0 + X1) / 2, Y1 + 22, 'per-frame recall in the slice', { fill: COL.muted });
      txt(g, 14, (Y0 + Y1) / 2, 'P(no confirmed track in time)', { fill: COL.muted, transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` });
      ln(g, X0, Y(0.01), X1, Y(0.01), { stroke: COL.amber, 'stroke-dasharray': '4 3', 'stroke-width': 1 });
      txt(g, X0 + 4, Y(0.01) + 9, 'example allocation 1 %', { 'text-anchor': 'start', fill: COL.amber });
      const curve = (Lc, col, w, dash) => { const pts = []; for (let i = 0; i <= 58; i++) { const rr = rMin + i * 0.005; pts.push(X(rr) + ',' + Y(MlModels.lateConfirm({ r: rr, L: Lc, M, N, K }))); }
        g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: col, 'stroke-width': w, 'stroke-dasharray': dash || '' })); };
      curve(null, COL.muted, 1.1, '3 2');
      if (LL) curve(LL, COL.teal, 1.6);
      const pi = MlModels.lateConfirm({ r, L: null, M, N, K }), pb = LL ? MlModels.lateConfirm({ r, L: LL, M, N, K }) : pi;
      g.appendChild(mk('circle', { cx: X(r), cy: Y(pb), r: 3, fill: LL ? COL.teal : COL.muted }));
      txt(g, X1 - 4, Y0 + 8, 'grey dashed: independent misses', { 'text-anchor': 'end', fill: COL.muted });
      if (LL) txt(g, X1 - 4, Y0 + 17, 'teal: misses in bursts of ' + L + ' frames', { 'text-anchor': 'end', fill: COL.teal });
      $('mlc-read').textContent = `With ${(r * 100).toFixed(0)} % per-frame recall and a ${M}-of-${N} rule over ${K} frames, ` +
        (LL ? `independent misses would leave the pedestrian unconfirmed with probability ${sci(pi)}; with misses in bursts of ${L} frames it is ${sci(pb)}` +
          (pi > 0 ? (pb / pi >= 1000 ? `, about ${pow10(pb / pi)} times higher.` : `, ${(pb / pi).toFixed(pb / pi >= 10 ? 0 : 1)} times higher.`) : '.')
          : `independent misses leave the pedestrian unconfirmed with probability ${sci(pi)}.`) +
        (pb > 0.01 ? ' That is above the example allocation.' : ' That is within the example allocation.');
    }
    on(['mlc-r', 'mlc-L', 'mlc-K', 'mlc-rule'], draw); draw();
  })();

  (() => {                                          // Figure 12.7
    const g = $('rg-dyn'); if (!g) return;
    const X0 = 60, X1 = 560, Y0 = 20, Y1 = 160, dMin = 3, dMax = 10;
    const X = d => X0 + (Math.log10(d) - dMin) / (dMax - dMin) * (X1 - X0), Y = p => Y1 - p * (Y1 - Y0);
    const RATES = { gr: 2e-3, tk: 1e-4, nc: 1e-5, cr: 1e-6 };
    const NAMES = { gr: 'guardrail interventions', tk: 'safety-relevant takeovers', nc: 'near-collisions', cr: 'collisions' };
    function draw() {
      const ev = $('rg-ev').value, l0 = RATES[ev], reg = +$('rg-reg').value / 100, D = Math.pow(10, +$('rg-D').value);
      out('rg-reg', '+' + Math.round(reg * 100) + ' %'); out('rg-D', km(D));
      const m = MlModels.power({ l0, reg, D });
      clear(g);
      for (let p = 0; p <= 1.001; p += 0.25) { ln(g, X0, Y(p), X1, Y(p), { stroke: COL.grid }); txt(g, X0 - 6, Y(p) + 2, Math.round(p * 100) + ' %', { 'text-anchor': 'end', fill: COL.muted }); }
      for (let e = dMin; e <= dMax; e++) { ln(g, X(Math.pow(10, e)), Y1, X(Math.pow(10, e)), Y1 + 3); txt(g, X(Math.pow(10, e)), Y1 + 11, kmTick(Math.pow(10, e)), { fill: COL.muted }); }
      ln(g, X0, Y0, X0, Y1, { stroke: COL.muted }); ln(g, X0, Y1, X1, Y1, { stroke: COL.muted });
      txt(g, (X0 + X1) / 2, Y1 + 22, 'exposure per version (km, log scale)', { fill: COL.muted });
      txt(g, 14, (Y0 + Y1) / 2, 'chance to detect', { fill: COL.muted, transform: `rotate(-90 14 ${(Y0 + Y1) / 2})` });
      const pts = []; for (let i = 0; i <= 140; i++) { const d = Math.pow(10, dMin + i * (dMax - dMin) / 140); pts.push(X(d) + ',' + Y(MlModels.power({ l0, reg, D: d }).power)); }
      g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.6 }));
      if (m.need <= Math.pow(10, dMax)) { const xn = X(Math.max(m.need, Math.pow(10, dMin))); ln(g, xn, Y0, xn, Y1, { stroke: COL.amber, 'stroke-dasharray': '4 3', 'stroke-width': 1 });
        txt(g, xn + (xn > 440 ? -3 : 3), Y1 - 6, '80 % at ' + km(m.need), { 'text-anchor': xn > 440 ? 'end' : 'start', fill: COL.amber }); }
      g.appendChild(mk('circle', { cx: X(D), cy: Y(m.power), r: 3, fill: COL.ink }));
      $('rg-read').textContent = `Baseline ${n2(l0 * 1000).replace(/^0\.0$/, String(l0 * 1000))} ${NAMES[ev]} per 1000 km. With ${km(D)} per version the old model shows about ` +
        `${m.events0 < 10 ? m.events0.toFixed(1) : Math.round(m.events0)} events and a ${Math.round(reg * 100)} % worse candidate about ${m.events1 < 10 ? m.events1.toFixed(1) : Math.round(m.events1)}; ` +
        `the gate would notice the regression with probability ${Math.round(m.power * 100)} %. Reaching 80 % needs about ${km(m.need)} per version.`;
    }
    on(['rg-ev', 'rg-reg', 'rg-D'], draw); draw();
  })();
});
