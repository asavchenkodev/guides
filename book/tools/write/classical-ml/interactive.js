/* Interactive figures of ch/classical-ml.html: Figure 2.2 polynomial fit with degree and ridge penalty (bias and
   variance live); Figure 8.3 threshold slider over the ROC and PR curves of the churn model, with a prevalence switch. */
var CmlModels = (function () {
  // ---------- Figure 2.2: polynomial regression with an L2 penalty ----------
  function rng(seed) { let s = seed >>> 0; return function () { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  function gauss(r) { let u = 0, v = 0; while (u === 0) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  const truth = x => Math.sin(2.6 * x) + 0.3 * x;          // the unknown function, x in [-1, 1]
  const SIGMA = 0.3, N = 20;
  function sample(seed, n) {
    const r = rng(seed * 7919 + 13), xs = [], ys = [];
    for (let i = 0, n_ = n || N; i < n_; i++) { const x = -1 + 2 * (i + r()) / n_; xs.push(x); ys.push(truth(x) + SIGMA * gauss(r)); }
    return { xs, ys };
  }
  function legendre(x, d) {                                  // P0..Pd at x: a well-conditioned polynomial basis
    const p = [1, x];
    for (let k = 1; k < d; k++) p.push(((2 * k + 1) * x * p[k] - k * p[k - 1]) / (k + 1));
    return p.slice(0, d + 1);
  }
  function solve(A, b) {                                     // Gaussian elimination with partial pivoting
    const n = b.length, M = A.map((r, i) => r.concat([b[i]]));
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]];
      const d = M[c][c] || 1e-300;
      for (let r = c + 1; r < n; r++) { const f = M[r][c] / d; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; }
    }
    const w = new Array(n).fill(0);
    for (let r = n - 1; r >= 0; r--) { let s = M[r][n]; for (let k = r + 1; k < n; k++) s -= M[r][k] * w[k]; w[r] = s / (M[r][r] || 1e-300); }
    return w;
  }
  function fit(data, deg, lam) {                             // ridge: (Phi'Phi + lam*I) w = Phi'y, intercept not penalised
    const P = data.xs.map(x => legendre(x, deg)), m = deg + 1;
    const A = Array.from({ length: m }, () => new Array(m).fill(0)), b = new Array(m).fill(0);
    P.forEach((row, i) => { for (let a = 0; a < m; a++) { b[a] += row[a] * data.ys[i]; for (let c = 0; c < m; c++) A[a][c] += row[a] * row[c]; } });
    for (let a = 1; a < m; a++) A[a][a] += lam * data.xs.length;
    const w = solve(A, b);
    return x => legendre(x, deg).reduce((s, v, k) => s + v * w[k], 0);
  }
  const GRID = Array.from({ length: 101 }, (_, i) => -1 + i / 50);
  function rmse(f, d) { let s = 0; d.xs.forEach((x, i) => { s += (f(x) - d.ys[i]) ** 2; }); return Math.sqrt(s / d.xs.length); }
  // Expected test error = bias^2 + variance + noise, estimated over R independent training sets.
  function biasVariance(deg, lam, R) {
    R = R || 200; const preds = GRID.map(() => []);
    for (let r = 0; r < R; r++) { const f = fit(sample(1000 + r), deg, lam); GRID.forEach((x, j) => preds[j].push(f(x))); }
    let b2 = 0, v = 0;
    GRID.forEach((x, j) => { const m = preds[j].reduce((a, c) => a + c, 0) / R; b2 += (m - truth(x)) ** 2; v += preds[j].reduce((a, c) => a + (c - m) ** 2, 0) / R; });
    b2 /= GRID.length; v /= GRID.length;
    return { bias2: b2, variance: v, noise: SIGMA * SIGMA, total: b2 + v + SIGMA * SIGMA };
  }
  function polyModel(p) {                                    // p = {deg, loglam, seed}
    const lam = p.loglam <= -8 ? 0 : Math.pow(10, p.loglam);
    const tr = sample(p.seed), te = sample(500 + p.seed, 400), f = fit(tr, p.deg, lam);
    return { tr, f, lam, trainRmse: rmse(f, tr), testRmse: rmse(f, te), curve: GRID.map(x => [x, f(x)]), truth: GRID.map(x => [x, truth(x)]) };
  }

  // ---------- Figure 8.3: threshold over ROC and PR, from score histograms ----------
  // hist = {pos:[100], neg:[100]} counts of test scores in bins [k/100, (k+1)/100). prevalence reweights the negatives.
  function curves(hist, prev) {
    const P = hist.pos.reduce((a, c) => a + c, 0), Nn = hist.neg.reduce((a, c) => a + c, 0);
    const wN = prev ? (1 - prev) / prev * P / Nn : 1;        // weight per negative so that positives make up `prev`
    const pts = [];                                          // threshold t = k/100: predict churn if score >= t
    for (let k = 0; k <= 100; k++) {
      let tp = 0, fp = 0;
      for (let b = k; b < 100; b++) { tp += hist.pos[b]; fp += hist.neg[b] * wN; }
      const fn = P - tp, tn = Nn * wN - fp;
      pts.push({ t: k / 100, tp, fp, fn, tn, tpr: tp / P, fpr: fp / (Nn * wN), prec: tp + fp > 0 ? tp / (tp + fp) : 1 });
    }
    let auc = 0, ap = 0;
    for (let k = 0; k < 100; k++) {                          // points run from (1,1) at t=0 to (0,0) at t=1
      auc += (pts[k].fpr - pts[k + 1].fpr) * (pts[k].tpr + pts[k + 1].tpr) / 2;
      ap += (pts[k].tpr - pts[k + 1].tpr) * pts[k].prec;      // step-wise average precision
    }
    return { pts, auc, ap, base: P / (P + Nn * wN) };
  }
  function at(hist, prev, t) { const c = curves(hist, prev); return Object.assign({ auc: c.auc, ap: c.ap, base: c.base }, c.pts[Math.round(t * 100)]); }

  return { truth, sample, fit, polyModel, biasVariance, curves, at, SIGMA };
})();
if (typeof module !== 'undefined') module.exports = CmlModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grid: '#e3e7ed', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', violet: '#6b4fa0' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const ln = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const poly = (g, pts, o) => g.appendChild(mk('polyline', Object.assign({ points: pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' '), fill: 'none' }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                                   // Figure 2.2
    const g = $('bv-dyn'); if (!g) return;
    let timer = null;
    function draw() {
      const deg = +$('bv-deg').value, loglam = +$('bv-lam').value, seed = +$('bv-seed').value;
      out('bv-deg', String(deg)); out('bv-lam', loglam <= -8 ? 'off' : '10^' + loglam); out('bv-seed', '#' + seed);
      const m = CmlModels.polyModel({ deg, loglam, seed });
      clear(g);
      const X0 = 40, X1 = 380, Y0 = 20, Y1 = 200, X = x => X0 + (x + 1) / 2 * (X1 - X0), Y = v => Y1 - (Math.max(-2.2, Math.min(2.2, v)) + 2.2) / 4.4 * (Y1 - Y0);
      g.appendChild(mk('rect', { x: X0, y: Y0, width: X1 - X0, height: Y1 - Y0, fill: '#fff', stroke: COL.line, 'stroke-width': 0.8 }));
      [-2, -1, 0, 1, 2].forEach(v => { ln(g, X0, Y(v), X1, Y(v), { stroke: COL.grid }); txt(g, X0 - 5, Y(v) + 2, String(v), { 'text-anchor': 'end', fill: COL.muted }); });
      txt(g, (X0 + X1) / 2, Y1 + 13, 'input x', { fill: COL.muted });
      poly(g, m.truth.map(([x, v]) => [X(x), Y(v)]), { stroke: COL.muted, 'stroke-width': 1, 'stroke-dasharray': '4 3' });
      const clip = 'bv-clip';
      if (!$(clip)) { const d = mk('clipPath', { id: clip }); d.appendChild(mk('rect', { x: X0, y: Y0, width: X1 - X0, height: Y1 - Y0 })); g.ownerSVGElement.appendChild(d); }
      const cg = mk('g', { 'clip-path': 'url(#' + clip + ')' }); g.appendChild(cg);
      poly(cg, m.curve.map(([x, v]) => [X(x), Y(v)]), { stroke: COL.teal, 'stroke-width': 1.6 });
      m.tr.xs.forEach((x, i) => g.appendChild(mk('circle', { cx: X(x), cy: Y(m.tr.ys[i]), r: 2.4, fill: COL.amber, stroke: '#fff', 'stroke-width': 0.6 })));
      txt(g, X1 - 4, Y0 + 10, 'dashed: true function   teal: fitted model   dots: 20 training points', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      // error bars on the right: train vs test RMSE
      const BX = 420, BW = 150, Ymax = 1.2, BY = v => Y1 - Math.min(v, Ymax) / Ymax * (Y1 - Y0);
      txt(g, BX + BW / 2, Y0 - 6, 'Error (RMSE) on this sample', { 'font-weight': 600 });
      ln(g, BX, Y1, BX + BW, Y1, { stroke: COL.ink });
      [0, 0.3, 0.6, 0.9, 1.2].forEach(v => { ln(g, BX, BY(v), BX + BW, BY(v), { stroke: COL.grid }); txt(g, BX - 4, BY(v) + 2, v.toFixed(1), { 'text-anchor': 'end', fill: COL.muted }); });
      ln(g, BX, BY(CmlModels.SIGMA), BX + BW, BY(CmlModels.SIGMA), { stroke: COL.red, 'stroke-dasharray': '3 2' });
      txt(g, BX + 2, BY(CmlModels.SIGMA) - 3, 'noise floor 0.30', { 'text-anchor': 'start', fill: COL.red, 'font-size': 5.8 });
      [['train', m.trainRmse, COL.amber, BX + 25], ['test', m.testRmse, COL.teal, BX + 90]].forEach(([l, v, c, x]) => {
        g.appendChild(mk('rect', { x, y: BY(v), width: 36, height: Y1 - BY(v), fill: c, opacity: 0.85 }));
        txt(g, x + 18, Math.max(BY(v) - 3, Y0 + 7), v > Ymax ? '>' + Ymax.toFixed(1) : v.toFixed(2), { 'font-weight': 600 });
        txt(g, x + 18, Y1 + 10, l, { fill: COL.muted });
      });
      const base = `Degree ${deg}${m.lam ? ', ridge penalty ' + m.lam.toExponential(0) : ', no penalty'}: training RMSE ${m.trainRmse.toFixed(2)}, test RMSE ${m.testRmse.toFixed(2)} (noise alone gives 0.30).`;
      $('bv-read').textContent = base + ' Estimating bias and variance over 200 training sets…';
      clearTimeout(timer);
      timer = setTimeout(() => {
        const bv = CmlModels.biasVariance(deg, m.lam, 200);
        $('bv-read').textContent = base + ` Over 200 fresh training sets: bias² ${bv.bias2.toFixed(3)}, variance ${bv.variance.toFixed(3)}, noise 0.090, expected test MSE ${bv.total.toFixed(3)}.`;
      }, 60);
    }
    on(['bv-deg', 'bv-lam', 'bv-seed'], draw); draw();
  })();

  (() => {                                                   // Figure 8.3
    const g = $('th-dyn'); if (!g || typeof CML_SCORES === 'undefined') return;
    function draw() {
      const t = +$('th-t').value, prev = +$('th-prev').value;
      out('th-t', t.toFixed(2));
      const c = CmlModels.curves(CML_SCORES, prev || null), p = c.pts[Math.round(t * 100)];
      clear(g);
      const panel = (x0, title, xl, yl) => {
        const S = 150, y0 = 24;
        g.appendChild(mk('rect', { x: x0, y: y0, width: S, height: S, fill: '#fff', stroke: COL.line, 'stroke-width': 0.8 }));
        [0.25, 0.5, 0.75].forEach(v => { ln(g, x0 + v * S, y0, x0 + v * S, y0 + S, { stroke: COL.grid }); ln(g, x0, y0 + S - v * S, x0 + S, y0 + S - v * S, { stroke: COL.grid }); });
        [0, 0.5, 1].forEach(v => { txt(g, x0 + v * S, y0 + S + 9, String(v), { fill: COL.muted }); txt(g, x0 - 4, y0 + S - v * S + 2, String(v), { 'text-anchor': 'end', fill: COL.muted }); });
        txt(g, x0 + S / 2, y0 - 8, title, { 'font-weight': 600 });
        txt(g, x0 + S / 2, y0 + S + 19, xl, { fill: COL.muted });
        const yl_ = mk('text', { x: x0 - 22, y: y0 + S / 2, 'font-family': F, 'font-size': 6.4, fill: COL.muted, 'text-anchor': 'middle', transform: `rotate(-90 ${x0 - 22} ${y0 + S / 2})` }, yl); g.appendChild(yl_);
        return { X: v => x0 + v * S, Y: v => y0 + S - v * S };
      };
      const A = panel(40, 'ROC curve', 'false positive rate', 'recall (true positive rate)');
      ln(g, A.X(0), A.Y(0), A.X(1), A.Y(1), { stroke: COL.muted, 'stroke-dasharray': '3 2' });
      poly(g, c.pts.map(q => [A.X(q.fpr), A.Y(q.tpr)]), { stroke: COL.teal, 'stroke-width': 1.6 });
      g.appendChild(mk('circle', { cx: A.X(p.fpr), cy: A.Y(p.tpr), r: 3.6, fill: COL.red, stroke: '#fff', 'stroke-width': 0.8 }));
      txt(g, A.X(0.62), A.Y(0.1), 'ROC-AUC ' + c.auc.toFixed(3), { 'font-weight': 600 });
      const B = panel(250, 'Precision-recall curve', 'recall', 'precision');
      ln(g, B.X(0), B.Y(c.base), B.X(1), B.Y(c.base), { stroke: COL.muted, 'stroke-dasharray': '3 2' });
      txt(g, B.X(0.98), B.Y(c.base) - 3, 'random: ' + (100 * c.base).toFixed(1) + '%', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      poly(g, c.pts.filter(q => q.tp + q.fp >= 10).map(q => [B.X(q.tpr), B.Y(q.prec)]), { stroke: COL.violet, 'stroke-width': 1.6 });
      g.appendChild(mk('circle', { cx: B.X(p.tpr), cy: B.Y(p.prec), r: 3.6, fill: COL.red, stroke: '#fff', 'stroke-width': 0.8 }));
      txt(g, B.X(0.62), B.Y(0.9), 'PR-AUC (AP) ' + c.ap.toFixed(3), { 'font-weight': 600 });
      // confusion matrix per 10,000 customers
      const tot = p.tp + p.fp + p.fn + p.tn, k = 10000 / tot, x0 = 452, y0 = 52, W = 62, H = 40;
      txt(g, x0 + W, 16, 'Per 10,000 customers', { 'font-weight': 600 });
      txt(g, x0 + W / 2, y0 - 16, 'flag', { fill: COL.muted }); txt(g, x0 + 1.5 * W, y0 - 16, 'do not flag', { fill: COL.muted });
      txt(g, x0 - 6, y0 + H / 2 + 2, 'churns', { 'text-anchor': 'end', fill: COL.muted }); txt(g, x0 - 6, y0 + 1.5 * H + 2, 'stays', { 'text-anchor': 'end', fill: COL.muted });
      [['TP', p.tp, 0, 0, '#d9efe9'], ['FN', p.fn, 1, 0, '#f6dcd8'], ['FP', p.fp, 0, 1, '#fbecd2'], ['TN', p.tn, 1, 1, '#eef1f5']].forEach(([l, v, cx, cy, fill]) => {
        g.appendChild(mk('rect', { x: x0 + cx * W, y: y0 - 10 + cy * H, width: W - 2, height: H - 2, fill, stroke: COL.line, 'stroke-width': 0.6 }));
        txt(g, x0 + cx * W + W / 2 - 1, y0 + 4 + cy * H, Math.round(v * k).toLocaleString('en-US'), { 'font-size': 8, 'font-weight': 600 });
        txt(g, x0 + cx * W + W / 2 - 1, y0 + 14 + cy * H, l, { fill: COL.muted, 'font-size': 5.8 });
      });
      txt(g, x0 + W, y0 + 2 * H + 6, 'precision ' + (100 * p.prec).toFixed(1) + '%  ·  recall ' + (100 * p.tpr).toFixed(1) + '%', { 'font-size': 6 });
      txt(g, x0 + W, y0 + 2 * H + 16, 'false positive rate ' + (100 * p.fpr).toFixed(1) + '%', { 'font-size': 6 });
      const pv = (100 * c.base).toFixed(1);
      $('th-read').textContent = `Threshold ${t.toFixed(2)} with ${pv}% positives: the model flags ${Math.round((p.tp + p.fp) * k).toLocaleString('en-US')} of 10,000 customers, catches ${(100 * p.tpr).toFixed(0)}% of those who leave (recall), and ${(100 * p.prec).toFixed(0)}% of the flagged really leave (precision). The ROC curve does not move when positives get rarer (AUC ${c.auc.toFixed(3)}); the PR curve drops (AP ${c.ap.toFixed(3)}).`;
    }
    on(['th-t', 'th-prev'], draw); draw();
  })();
});
