document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealBg: '#e9f5f5', red: '#c4473a', redBg: '#fbeceb',
                amber: '#d48a1e', amberBg: '#fdf4e6', green: '#3f8f4a', violet: '#6a55c2', grid: '#e6eaef' };
  const txt = (g, x, y, s, o = {}) => g.appendChild(mk('text', { x, y, 'text-anchor': o.anchor || 'middle', 'font-family': F,
    'font-size': o.size || 6.4, fill: o.fill || COL.ink, 'font-weight': o.weight || 400 }, s));
  const vlab = (g, x, y, s) => g.appendChild(mk('text', { x, y, transform: `rotate(-90 ${x} ${y})`, 'text-anchor': 'middle',
    'font-family': F, 'font-size': 6, fill: COL.muted }, s));
  const fmt = (v, d = 3) => (Math.abs(v) >= 1e4 || (v !== 0 && Math.abs(v) < 1e-3)) ? v.toExponential(1) : v.toFixed(d);

  /* Figure 3.1: optimizers on a narrow valley L = 0.5 (w1^2 + 25 w2^2) */
  (() => {
    const g = $('optim-g'); if (!g) return;
    const kindSel = $('optim-kind'), lrIn = $('optim-lr'), out = document.querySelector('output[for="optim-lr"]'), stats = $('optim-stats');
    const A = 1, B = 25, START = [-9, 1.6], STEPS = 60;
    const X0 = 30, X1 = 500, Y0 = 14, Y1 = 214, wx = [-10, 2], wy = [-2.6, 2.6];
    const sx = w => X0 + (w - wx[0]) / (wx[1] - wx[0]) * (X1 - X0), sy = w => Y1 - (w - wy[0]) / (wy[1] - wy[0]) * (Y1 - Y0);
    const lrOf = v => Math.pow(10, -3 + 3 * v / 100);
    function run(kind, lr) {
      let w = START.slice(), v = [0, 0], m = [0, 0], s = [0, 0], path = [w.slice()], div = false;
      for (let t = 1; t <= STEPS; t++) {
        const gr = [A * w[0], B * w[1]];
        if (kind === 'sgd') { w = [w[0] - lr * gr[0], w[1] - lr * gr[1]]; }
        else if (kind === 'mom') { v = [0.9 * v[0] + gr[0], 0.9 * v[1] + gr[1]]; w = [w[0] - lr * v[0], w[1] - lr * v[1]]; }
        else {
          m = [0.9 * m[0] + 0.1 * gr[0], 0.9 * m[1] + 0.1 * gr[1]]; s = [0.999 * s[0] + 0.001 * gr[0] ** 2, 0.999 * s[1] + 0.001 * gr[1] ** 2];
          const mh = m.map(x => x / (1 - 0.9 ** t)), vh = s.map(x => x / (1 - 0.999 ** t));
          w = [w[0] - lr * mh[0] / (Math.sqrt(vh[0]) + 1e-8), w[1] - lr * mh[1] / (Math.sqrt(vh[1]) + 1e-8)];
        }
        if (!isFinite(w[0]) || !isFinite(w[1]) || Math.abs(w[0]) > 1e6 || Math.abs(w[1]) > 1e6) { div = true; break; }
        path.push(w.slice());
      }
      return { path, div, loss: 0.5 * (A * w[0] ** 2 + B * w[1] ** 2) };
    }
    // static background: contours
    const bg = mk('g', {}); g.appendChild(bg);
    bg.appendChild(mk('rect', { x: X0, y: Y0, width: X1 - X0, height: Y1 - Y0, fill: '#fff', stroke: COL.line, 'stroke-width': 0.7 }));
    const clip = mk('clipPath', { id: 'optim-clip' }); clip.appendChild(mk('rect', { x: X0, y: Y0, width: X1 - X0, height: Y1 - Y0 })); bg.appendChild(clip);
    const cg = mk('g', { 'clip-path': 'url(#optim-clip)' }); bg.appendChild(cg);
    for (const L of [0.5, 2, 5, 10, 20, 40, 70]) {
      const rx = Math.sqrt(2 * L / A), ry = Math.sqrt(2 * L / B);
      cg.appendChild(mk('ellipse', { cx: sx(0), cy: sy(0), rx: rx / (wx[1] - wx[0]) * (X1 - X0), ry: ry / (wy[1] - wy[0]) * (Y1 - Y0),
        fill: 'none', stroke: COL.grid, 'stroke-width': 0.9 }));
    }
    cg.appendChild(mk('circle', { cx: sx(0), cy: sy(0), r: 2.5, fill: COL.green }));
    txt(bg, sx(0) + 5, sy(0) - 5, 'minimum', { anchor: 'start', size: 6, fill: COL.green });
    txt(bg, X1 - 4, Y1 - 5, 'w₁ (flat direction, curvature 1)', { anchor: 'end', size: 6, fill: COL.muted });
    txt(bg, X0 + 4, Y0 + 9, 'w₂ (steep direction, curvature 25)', { anchor: 'start', size: 6, fill: COL.muted });
    const fg = mk('g', { 'clip-path': 'url(#optim-clip)' }); g.appendChild(fg);
    function draw() {
      const kind = kindSel.value, lr = lrOf(+lrIn.value);
      out.textContent = lr < 0.01 ? lr.toFixed(4) : lr.toFixed(3);
      while (fg.firstChild) fg.removeChild(fg.firstChild);
      const r = run(kind, lr), col = kind === 'sgd' ? COL.red : kind === 'mom' ? COL.teal : COL.violet;
      fg.appendChild(mk('polyline', { points: r.path.map(p => `${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' '),
        fill: 'none', stroke: col, 'stroke-width': 1.1, 'stroke-linejoin': 'round' }));
      r.path.forEach((p, i) => fg.appendChild(mk('circle', { cx: sx(p[0]), cy: sy(p[1]), r: i === 0 ? 2.6 : 1.5, fill: i === 0 ? COL.ink : col })));
      const stable = kind === 'sgd' ? (lr < 2 / B ? 'stable (η < 2/25 = 0.08)' : 'unstable: η ≥ 2/25 = 0.08 in the steep direction') :
        kind === 'mom' ? (lr < 2 * 1.9 / B ? 'stable for momentum 0.9 (η < 2·1.9/25 ≈ 0.15)' : 'unstable for momentum 0.9 (η ≥ 0.15)') :
        'Adam: each coordinate moves about η per step at first';
      stats.textContent = r.div ? `Diverged after ${r.path.length - 1} steps. ${stable}.` :
        `Loss after ${STEPS} steps: ${fmt(r.loss)} (start 72.0) · distance from minimum ${fmt(Math.hypot(...r.path[r.path.length - 1]))} · ${stable}`;
    }
    kindSel.addEventListener('change', draw); lrIn.addEventListener('input', draw); draw();
  })();

  /* Figure 7.1: threshold, counts and the PR curve */
  (() => {
    const g = $('thr-g'); if (!g) return;
    const tIn = $('thr-t'), sep = $('thr-sep'), out = document.querySelector('output[for="thr-t"]'), stats = $('thr-stats');
    let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
    const gauss = () => { let u = 0; while (u === 0) u = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rnd()); };
    const sig = x => 1 / (1 + Math.exp(-x));
    const sets = {};
    for (const [k, mp, mn, s] of [['good', 2.6, -3.2, 1.1], ['poor', 0.9, -2.3, 1.3]]) {
      seed = 11; const pos = [], neg = [];
      for (let i = 0; i < 200; i++) pos.push(sig(mp + s * gauss()));
      for (let i = 0; i < 2000; i++) neg.push(sig(mn + s * gauss()));
      const all = pos.map(v => [v, 1]).concat(neg.map(v => [v, 0])).sort((a, b) => b[0] - a[0]);
      let tp = 0, fp = 0; const pr = [];
      for (const [, l] of all) { tp += l; fp += 1 - l; pr.push([tp / 200, tp / (tp + fp)]); }
      sets[k] = { pos, neg, pr };
    }
    const H = { x0: 34, x1: 300, y0: 16, y1: 176 }, P = { x0: 360, x1: 540, y0: 16, y1: 176 };
    const bins = 40;
    function draw() {
      while (g.firstChild) g.removeChild(g.firstChild);
      const t = +tIn.value / 100; out.textContent = t.toFixed(2);
      const d = sets[sep.value];
      const hp = new Array(bins).fill(0), hn = new Array(bins).fill(0);
      d.pos.forEach(v => hp[Math.min(bins - 1, Math.floor(v * bins))]++); d.neg.forEach(v => hn[Math.min(bins - 1, Math.floor(v * bins))]++);
      const ymax = Math.log10(2001), Y = c => H.y1 - (c > 0 ? Math.log10(c + 1) / ymax : 0) * (H.y1 - H.y0);
      const bw = (H.x1 - H.x0) / bins;
      g.appendChild(mk('rect', { x: H.x0, y: H.y0, width: H.x1 - H.x0, height: H.y1 - H.y0, fill: '#fff', stroke: COL.line, 'stroke-width': 0.7 }));
      for (let i = 0; i < bins; i++) {
        const x = H.x0 + i * bw, above = (i + 0.5) / bins >= t;
        if (hn[i]) g.appendChild(mk('rect', { x: x + 0.3, y: Y(hn[i]), width: bw - 0.6, height: H.y1 - Y(hn[i]), fill: COL.redBg, stroke: above ? COL.red : COL.line, 'stroke-width': 0.6 }));
        if (hp[i]) g.appendChild(mk('rect', { x: x + bw * 0.25, y: Y(hp[i]), width: bw * 0.5, height: H.y1 - Y(hp[i]), fill: above ? COL.teal : COL.tealBg, stroke: COL.teal, 'stroke-width': 0.6 }));
      }
      const tx = H.x0 + t * (H.x1 - H.x0);
      g.appendChild(mk('line', { x1: tx, y1: H.y0 - 4, x2: tx, y2: H.y1 + 2, stroke: COL.ink, 'stroke-width': 1.3 }));
      txt(g, tx, H.y0 - 6, 'threshold', { size: 6, fill: COL.ink });
      for (const v of [0, 0.25, 0.5, 0.75, 1]) txt(g, H.x0 + v * (H.x1 - H.x0), H.y1 + 9, String(v), { size: 5.6, fill: COL.muted });
      txt(g, (H.x0 + H.x1) / 2, H.y1 + 18, 'detector score (count on log scale)', { size: 6, fill: COL.muted });
      txt(g, H.x0 + 4, H.y0 + 9, 'background (2 000)', { anchor: 'start', size: 6, fill: COL.red });
      txt(g, H.x1 - 4, H.y0 + 9, 'pedestrians (200)', { anchor: 'end', size: 6, fill: COL.teal });
      // PR panel
      g.appendChild(mk('rect', { x: P.x0, y: P.y0, width: P.x1 - P.x0, height: P.y1 - P.y0, fill: '#fff', stroke: COL.line, 'stroke-width': 0.7 }));
      const PX = r => P.x0 + r * (P.x1 - P.x0), PY = p => P.y1 - p * (P.y1 - P.y0);
      g.appendChild(mk('polyline', { points: d.pr.map(([r, p]) => `${PX(r).toFixed(1)},${PY(p).toFixed(1)}`).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.3 }));
      for (const v of [0, 0.5, 1]) { txt(g, PX(v), P.y1 + 9, String(v), { size: 5.6, fill: COL.muted }); txt(g, P.x0 - 4, PY(v) + 2, String(v), { anchor: 'end', size: 5.6, fill: COL.muted }); }
      txt(g, (P.x0 + P.x1) / 2, P.y1 + 18, 'recall', { size: 6, fill: COL.muted });
      vlab(g, P.x0 - 16, (P.y0 + P.y1) / 2, 'precision');
      const TP = d.pos.filter(v => v >= t).length, FP = d.neg.filter(v => v >= t).length, FN = 200 - TP;
      const prec = TP + FP ? TP / (TP + FP) : 1, rec = TP / 200, f1 = prec + rec ? 2 * prec * rec / (prec + rec) : 0;
      g.appendChild(mk('circle', { cx: PX(rec), cy: PY(prec), r: 3.5, fill: COL.amber, stroke: COL.ink, 'stroke-width': 0.8 }));
      txt(g, PX(rec) + (rec > 0.6 ? -6 : 6), PY(prec) + (prec > 0.5 ? 12 : -6), 'operating point', { anchor: rec > 0.6 ? 'end' : 'start', size: 6, fill: COL.amber });
      let ap = 0, prevR = 0; const env = d.pr.map(x => x[1]);
      for (let i = env.length - 2; i >= 0; i--) env[i] = Math.max(env[i], env[i + 1]);
      d.pr.forEach(([r], i) => { ap += (r - prevR) * env[i]; prevR = r; });
      stats.textContent = `TP ${TP} · FP ${FP} · FN ${FN} · precision ${prec.toFixed(3)} · recall ${rec.toFixed(3)} · F1 ${f1.toFixed(3)} · false positive rate ${(FP / 2000 * 100).toFixed(1)} % · AP of this curve ${ap.toFixed(3)} (does not depend on the threshold)`;
    }
    tIn.addEventListener('input', draw); sep.addEventListener('change', draw); draw();
  })();

  /* Figure 8.1: reliability diagram with temperature scaling (real logits of the overfitted companion model) */
  (() => {
    const g = $('calib-g'); if (!g) return;
    const D = __CALIB__;
    const tIn = $('calib-t'), out = document.querySelector('output[for="calib-t"]'), stats = $('calib-stats'), fit = $('calib-fit');
    const n = D.y.length, B = { x0: 40, x1: 290, y0: 14, y1: 174 }, Hh = { x0: 340, x1: 540, y0: 14, y1: 174 };
    const Tof = v => Math.pow(2, (v - 25) / 25);
    fit.addEventListener('click', () => { tIn.value = Math.round(25 + 25 * Math.log2(D.T)); draw(); });
    function draw() {
      while (g.firstChild) g.removeChild(g.firstChild);
      const T = Tof(+tIn.value); out.textContent = T.toFixed(2);
      const bins = Array.from({ length: 10 }, () => ({ n: 0, c: 0, a: 0 }));
      let nll = 0, correct = 0, confSum = 0;
      for (let i = 0; i < n; i++) {
        const z0 = D.l0[i] / T, z1 = D.l1[i] / T, m = Math.max(z0, z1), lse = m + Math.log(Math.exp(z0 - m) + Math.exp(z1 - m));
        const p1 = Math.exp(z1 - lse), conf = Math.max(p1, 1 - p1), pred = p1 >= 0.5 ? 1 : 0, ok = pred === D.y[i] ? 1 : 0;
        nll -= (D.y[i] ? z1 : z0) - lse; correct += ok; confSum += conf;
        const b = Math.min(9, Math.max(0, Math.ceil(conf * 10) - 1)); bins[b].n++; bins[b].c += conf; bins[b].a += ok;
      }
      let ece = 0; bins.forEach(b => { if (b.n) ece += b.n / n * Math.abs(b.c / b.n - b.a / b.n); });
      const X = c => B.x0 + (c - 0.5) / 0.5 * (B.x1 - B.x0), Y = a => B.y1 - a * (B.y1 - B.y0);
      g.appendChild(mk('rect', { x: B.x0, y: B.y0, width: B.x1 - B.x0, height: B.y1 - B.y0, fill: '#fff', stroke: COL.line, 'stroke-width': 0.7 }));
      for (const v of [0, 0.25, 0.5, 0.75, 1]) { txt(g, B.x0 - 4, Y(v) + 2, String(v), { anchor: 'end', size: 5.6, fill: COL.muted }); g.appendChild(mk('line', { x1: B.x0, y1: Y(v), x2: B.x1, y2: Y(v), stroke: COL.grid, 'stroke-width': 0.5 })); }
      for (const v of [0.5, 0.6, 0.7, 0.8, 0.9, 1]) txt(g, X(v), B.y1 + 9, v.toFixed(1), { size: 5.6, fill: COL.muted });
      txt(g, (B.x0 + B.x1) / 2, B.y1 + 18, 'confidence (bin)', { size: 6, fill: COL.muted });
      vlab(g, B.x0 - 22, (B.y0 + B.y1) / 2, 'accuracy');
      bins.forEach((b, i) => {
        if (!b.n || i < 5) return;
        const acc = b.a / b.n, conf = b.c / b.n, x = X(i / 10) + 2, w = X((i + 1) / 10) - X(i / 10) - 4;
        g.appendChild(mk('rect', { x, y: Y(acc), width: w, height: B.y1 - Y(acc), fill: COL.tealBg, stroke: COL.teal, 'stroke-width': 0.8 }));
        const ya = Y(acc), yc = Y(conf);
        g.appendChild(mk('rect', { x, y: Math.min(ya, yc), width: w, height: Math.abs(ya - yc), fill: COL.red, opacity: 0.35 }));
        txt(g, x + w / 2, Math.min(ya, yc) - 3, String(b.n), { size: 5.4, fill: COL.muted });
      });
      g.appendChild(mk('line', { x1: X(0.5), y1: Y(0.5), x2: X(1), y2: Y(1), stroke: COL.ink, 'stroke-width': 0.9, 'stroke-dasharray': '3 2' }));
      txt(g, B.x0 + 4, B.y0 + 9, 'number above a bar: predictions in the bin', { anchor: 'start', size: 5.6, fill: COL.muted });
      // confidence histogram
      g.appendChild(mk('rect', { x: Hh.x0, y: Hh.y0, width: Hh.x1 - Hh.x0, height: Hh.y1 - Hh.y0, fill: '#fff', stroke: COL.line, 'stroke-width': 0.7 }));
      const maxN = Math.max(...bins.map(b => b.n));
      bins.forEach((b, i) => {
        if (i < 5) return;
        const x = Hh.x0 + (i - 5) / 5 * (Hh.x1 - Hh.x0) + 2, w = (Hh.x1 - Hh.x0) / 5 - 4, h = b.n / maxN * (Hh.y1 - Hh.y0 - 14);
        g.appendChild(mk('rect', { x, y: Hh.y1 - h, width: w, height: h, fill: COL.amberBg, stroke: COL.amber, 'stroke-width': 0.7 }));
        txt(g, x + w / 2, Hh.y1 + 9, ((i) / 10).toFixed(1) + '–' + ((i + 1) / 10).toFixed(1), { size: 5.4, fill: COL.muted });
      });
      txt(g, (Hh.x0 + Hh.x1) / 2, Hh.y0 + 9, 'how many predictions per confidence bin', { size: 6, fill: COL.muted });
      stats.textContent = `T = ${T.toFixed(2)} · ECE ${ece.toFixed(3)} · NLL ${(nll / n).toFixed(3)} · mean confidence ${(confSum / n).toFixed(3)} · accuracy ${(correct / n * 100).toFixed(1)} % (unchanged by T) · fitted on the other half of validation: T = ${D.T.toFixed(2)}`;
    }
    tIn.addEventListener('input', draw); draw();
  })();
});
