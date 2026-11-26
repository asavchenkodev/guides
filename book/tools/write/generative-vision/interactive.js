/* Interactive figures of ch/generative-vision.html: Figure 4.4 diffusion sampler with guidance on a 2D toy
   distribution (exact denoiser, so only the sampler and the guidance change); Figure 7.3 visual tokens versus
   text legibility for a document VLM. */
var GenModels = (function () {
  // ---------- Figure 4.4: 2D Gaussian-mixture "dataset" with two classes ----------
  const COMPS = [
    { mu: [-1.35, 0.75], s: 0.22, c: 'A' }, { mu: [-0.45, -0.85], s: 0.25, c: 'A' },
    { mu: [1.05, 0.95], s: 0.3, c: 'B' }, { mu: [0.5, -0.95], s: 0.25, c: 'B' }];
  const T = 1000, AB = [];
  (function () { let a = 1; for (let i = 0; i < T; i++) { a *= 1 - (1e-4 + (0.02 - 1e-4) * i / (T - 1)); AB.push(a); } })();
  function rng(seed) {                          // mulberry32 + Box-Muller, reproducible in node and browser
    let s = seed >>> 0;
    const u = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    return () => { const a = Math.max(u(), 1e-12), b = u(); return Math.sqrt(-2 * Math.log(a)) * Math.cos(2 * Math.PI * b); };
  }
  // E[x0 | x] for x = a*x0 + b*eps (VP: a=sqrt(abar), b=sqrt(1-abar); flow: a=1-t, b=t), restricted to a class
  function x0hat(x, a, b, cls) {
    let lw = [], mx = -1e300;
    const parts = COMPS.map(k => {
      if (cls && k.c !== cls) return null;
      const v = a * a * k.s * k.s + b * b;
      const dx = x[0] - a * k.mu[0], dy = x[1] - a * k.mu[1];
      const l = -(dx * dx + dy * dy) / (2 * v) - Math.log(v);
      mx = Math.max(mx, l);
      const g = a * k.s * k.s / v;
      return { l, m: [k.mu[0] + g * dx, k.mu[1] + g * dy] };
    }).filter(Boolean);
    let z = 0, m = [0, 0];
    parts.forEach(p => { const w = Math.exp(p.l - mx); z += w; m[0] += w * p.m[0]; m[1] += w * p.m[1]; });
    return [m[0] / z, m[1] / z];
  }
  // guided prediction: eps_u + w (eps_c - eps_u), expressed back as an x0 prediction
  function guided(x, a, b, cls, w) {
    if (!cls) return x0hat(x, a, b, null);
    const xc = x0hat(x, a, b, cls);
    if (w === 1) return xc;
    const xu = x0hat(x, a, b, null);
    return [xu[0] + w * (xc[0] - xu[0]), xu[1] + w * (xc[1] - xu[1])];   // linear in eps <=> linear in x0
  }
  function sample(p) {   // p: {steps, w, cls ('', 'A', 'B'), sampler ('ddim'|'ddpm'|'flow'), n, seed, keep}
    const g = rng(p.seed || 1), n = p.n || 400, out = [], traj = [];
    for (let i = 0; i < n; i++) {
      let x = [g(), g()]; const path = [x.slice()];
      if (p.sampler === 'flow') {
        for (let k = 0; k < p.steps; k++) {
          const t = 1 - k / p.steps, h = 1 / p.steps;
          const x0 = guided(x, 1 - t, t, p.cls, p.w);
          const v = [(x[0] - x0[0]) / t, (x[1] - x0[1]) / t];
          x = [x[0] - h * v[0], x[1] - h * v[1]]; path.push(x.slice());
        }
      } else {
        const ts = []; for (let k = 0; k < p.steps; k++) ts.push(Math.round((T - 1) * (1 - k / p.steps)));
        for (let k = 0; k < ts.length; k++) {
          const ab = AB[ts[k]], a = Math.sqrt(ab), b = Math.sqrt(1 - ab);
          const x0 = guided(x, a, b, p.cls, p.w);
          if (k === ts.length - 1) { x = x0; path.push(x.slice()); break; }
          const abn = AB[ts[k + 1]], eps = [(x[0] - a * x0[0]) / b, (x[1] - a * x0[1]) / b];
          if (p.sampler === 'ddpm') {
            const al = ab / abn, c0 = Math.sqrt(abn) * (1 - al) / (1 - ab), ct = Math.sqrt(al) * (1 - abn) / (1 - ab);
            const sd = Math.sqrt((1 - abn) / (1 - ab) * (1 - al));
            x = [c0 * x0[0] + ct * x[0] + sd * g(), c0 * x0[1] + ct * x[1] + sd * g()];
          } else {
            x = [Math.sqrt(abn) * x0[0] + Math.sqrt(1 - abn) * eps[0], Math.sqrt(abn) * x0[1] + Math.sqrt(1 - abn) * eps[1]];
          }
          path.push(x.slice());
        }
      }
      out.push(x); if (i < (p.keep || 0)) traj.push(path);
    }
    return { pts: out, traj, stats: stats(out, p.cls) };
  }
  function stats(pts, cls) {
    let inCls = 0, off = 0; const want = COMPS.filter(k => !cls || k.c === cls);
    pts.forEach(x => {
      let best = 1e9, bk = null;
      COMPS.forEach(k => { const d = Math.hypot(x[0] - k.mu[0], x[1] - k.mu[1]) / k.s; if (d < best) { best = d; bk = k; } });
      if (!cls || bk.c === cls) inCls++;
      if (best > 3) off++;
    });
    // spread: mean distance of samples to their nearest wanted component, relative to that component's sigma
    let sp = 0; pts.forEach(x => { let best = 1e9; want.forEach(k => { best = Math.min(best, Math.hypot(x[0] - k.mu[0], x[1] - k.mu[1]) / k.s); }); sp += best; });
    sp /= pts.length;
    return { inClass: inCls / pts.length, offData: off / pts.length, spread: sp / Math.sqrt(Math.PI / 2) };  // 1.0 = as spread as the data
  }

  // ---------- Figure 7.3: visual tokens and text size ----------
  const DOCS = {
    a4: { name: 'A4 page scanned at 300 dpi', W: 2480, H: 3508, font: 41.7, fontName: '10 pt body text' },
    phone: { name: 'phone screenshot', W: 1179, H: 2556, font: 51, fontName: '17 pt UI text (3x display)' },
    desk: { name: 'desktop screenshot', W: 2560, H: 1440, font: 13, fontName: '13 px UI text' }};
  function vlmInput(docKey, mode, budget) {
    const d = DOCS[docKey]; let w, h, tokens, tiles = [1, 1], tileSize = 0, label;
    if (mode === 'fix336' || mode === 'fix448') {
      const S = mode === 'fix336' ? 336 : 448, sc = S / Math.max(d.W, d.H);
      w = d.W * sc; h = d.H * sc; tokens = mode === 'fix336' ? 576 : 256; tileSize = S;
      label = mode === 'fix336' ? 'one 336 px image, 24 x 24 patches of 14 px' : 'one 448 px image, 32 x 32 patches, 2 x 2 merged';
    } else if (mode === 'anyres') {      // LLaVA-NeXT style: grids of 336 px tiles up to 4 tiles, plus a thumbnail
      const grids = [[1, 1], [1, 2], [2, 1], [2, 2], [1, 3], [3, 1], [1, 4], [4, 1]];
      let best = null;
      grids.forEach(gd => {
        const sc = Math.min(gd[0] * 336 / d.W, gd[1] * 336 / d.H), eff = Math.min(d.W * sc * d.H * sc, d.W * d.H);
        const waste = gd[0] * gd[1] * 336 * 336 - eff;
        if (!best || eff > best.eff + 1 || (Math.abs(eff - best.eff) <= 1 && waste < best.waste)) best = { gd, sc, eff, waste };
      });
      tiles = best.gd; w = d.W * best.sc; h = d.H * best.sc; tileSize = 336;
      tokens = (tiles[0] * tiles[1] + 1) * 576; label = tiles[0] + ' x ' + tiles[1] + ' tiles of 336 px + thumbnail, 576 tokens each';
    } else if (mode === 'tiles448') {  // InternVL style: up to 12 tiles of 448 px matched to aspect ratio, 256 tokens each
      const ar = d.W / d.H; let best = null;
      for (let i = 1; i <= 12; i++) for (let j = 1; i * j <= 12; j++) {
        const diff = Math.abs(Math.log(ar / (i / j)));
        if (!best || diff < best.diff - 1e-9 || (Math.abs(diff - best.diff) < 1e-9 && i * j > best.n && d.W * d.H > 0.5 * i * j * 448 * 448)) best = { i, j, diff, n: i * j };
      }
      tiles = [best.i, best.j]; w = best.i * 448; h = best.j * 448; tileSize = 448;
      tokens = (best.n + (best.n > 1 ? 1 : 0)) * 256; label = best.i + ' x ' + best.j + ' tiles of 448 px' + (best.n > 1 ? ' + thumbnail' : '') + ', 256 tokens each';
    } else {                           // native resolution, one token per 28 x 28 px (14 px patches, 2 x 2 merged)
      const maxPix = budget * 28 * 28; let sc = Math.min(1, Math.sqrt(maxPix / (d.W * d.H)));
      w = Math.max(28, Math.round(d.W * sc / 28) * 28); h = Math.max(28, Math.round(d.H * sc / 28) * 28);
      if (w * h > maxPix) { w = Math.floor(d.W * sc / 28) * 28; h = Math.floor(d.H * sc / 28) * 28; }
      tokens = (w / 28) * (h / 28); label = (w / 28) + ' x ' + (h / 28) + ' tokens, one per 28 x 28 px';
    }
    const font = d.font * h / d.H;
    return { doc: d, w, h, tokens, tiles, tileSize, font, label };
  }
  return { COMPS, AB, sample, x0hat, DOCS, vlmInput };
})();
if (typeof module !== 'undefined') module.exports = GenModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grey: '#eef1f5' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 4.4
    const g = $('dg-dyn'); if (!g) return;
    const STEPS = [1, 2, 3, 5, 10, 20, 50, 100];
    const X = v => 210 + v * 85, Y = v => 125 - v * 52;
    function draw() {
      const steps = STEPS[+$('dg-steps').value], w = +$('dg-w').value, cls = $('dg-cls').value, sampler = $('dg-samp').value;
      out('dg-steps', steps + (steps === 1 ? ' step' : ' steps')); out('dg-w', cls ? w.toFixed(1) : 'n/a');
      const r = GenModels.sample({ steps, w, cls, sampler, n: 400, seed: 11, keep: 6 });
      clear(g);
      g.appendChild(mk('rect', { x: 10, y: 8, width: 400, height: 234, fill: '#fbfcfd', stroke: COL.line, 'stroke-width': 0.8, rx: 4 }));
      GenModels.COMPS.forEach(k => [2, 1].forEach(m => g.appendChild(mk('ellipse', { cx: X(k.mu[0]), cy: Y(k.mu[1]), rx: k.s * 85 * m, ry: k.s * 52 * m,
        fill: m === 1 ? (k.c === 'A' ? '#dff1f1' : '#fbefd9') : 'none', stroke: k.c === 'A' ? COL.teal : COL.amber, 'stroke-width': 0.6, 'stroke-dasharray': m === 2 ? '2 2' : null }))));
      txt(g, X(-1.35), Y(0.75) - 22, 'class A', { fill: COL.teal, 'font-size': 6.2 }); txt(g, X(1.05), Y(0.95) - 25, 'class B', { fill: '#a8650f', 'font-size': 6.2 });
      r.pts.forEach(p => { const x = X(p[0]), y = Y(p[1]); if (x > 12 && x < 408 && y > 10 && y < 240) g.appendChild(mk('circle', { cx: x, cy: y, r: 1.15, fill: COL.ink, 'fill-opacity': 0.55 })); });
      r.traj.forEach(path => g.appendChild(mk('polyline', { points: path.map(p => X(p[0]) + ',' + Y(p[1])).join(' '), fill: 'none', stroke: COL.red, 'stroke-width': 0.7, 'stroke-opacity': 0.8 })));
      txt(g, 210, 238, 'dots: 400 samples · red: 6 sampling paths from noise · shaded: data (1σ, dashed 2σ)', { fill: COL.muted, 'font-size': 5.8 });
      const s = r.stats, bars = [['in the requested class', s.inClass, 1], ['off the data (> 3σ)', s.offData, 1], ['spread vs data (1 = same)', s.spread, 2]];
      txt(g, 505, 30, 'what came out', { 'font-size': 7, 'font-weight': 600 });
      bars.forEach((b, i) => {
        const y = 52 + i * 58, frac = Math.min(1, b[1] / b[2]);
        txt(g, 430, y, b[0], { 'text-anchor': 'start', 'font-size': 6.3 });
        g.appendChild(mk('rect', { x: 430, y: y + 6, width: 150, height: 12, fill: COL.grey, stroke: COL.line, 'stroke-width': 0.5 }));
        g.appendChild(mk('rect', { x: 430, y: y + 6, width: 150 * frac, height: 12, fill: i === 1 ? COL.red : COL.teal, 'fill-opacity': 0.8 }));
        if (i === 2) g.appendChild(mk('line', { x1: 505, x2: 505, y1: y + 3, y2: y + 21, stroke: COL.ink, 'stroke-width': 0.8 }));
        txt(g, 430, y + 32, i === 2 ? b[1].toFixed(2) + ' ×' : Math.round(100 * b[1]) + ' %', { 'text-anchor': 'start', 'font-size': 6.6, 'font-weight': 600 });
      });
      const what = cls ? 'class ' + cls + ' with guidance scale ' + w.toFixed(1) : 'no condition';
      let note;
      if (steps <= 2) note = 'With so few steps the sampler jumps straight to the denoiser’s average prediction, which lies between the modes: the 2D version of a blurry image.';
      else if (cls && w > 3) note = 'Strong guidance pushes samples past the class towards the far side, away from the other class: fewer samples, less variety, some outside the data altogether, like oversaturated images.';
      else if (sampler === 'ddpm' && steps < 20) note = 'The stochastic sampler adds fresh noise every step and needs many steps; the deterministic ones get there sooner.';
      else note = 'Enough steps and moderate guidance: samples cover the requested modes with roughly the data’s spread.';
      $('dg-read').textContent = `${steps} ${sampler.toUpperCase()} step${steps > 1 ? 's' : ''}, ${what}: ${Math.round(100 * s.inClass)} % in the requested class, ${Math.round(100 * s.offData)} % off the data, spread ${s.spread.toFixed(2)} × the data. ${note}`;
    }
    on(['dg-steps', 'dg-w', 'dg-cls', 'dg-samp'], draw); draw();
  })();

  (() => {                                          // Figure 7.3
    const g = $('vt-dyn'); if (!g) return;
    function draw() {
      const doc = $('vt-doc').value, mode = $('vt-mode').value, budget = +$('vt-budget').value;
      out('vt-budget', budget + ' tokens'); $('vt-budget').disabled = mode !== 'native';
      const r = GenModels.vlmInput(doc, mode, budget);
      clear(g);
      // left: the image as the model sees it, with tile / token grid
      const maxW = 250, maxH = 210, sc = Math.min(maxW / r.w, maxH / r.h), W = r.w * sc, H = r.h * sc, x0 = 20 + (maxW - W) / 2, y0 = 14;
      txt(g, 145, 10, 'model input: ' + Math.round(r.w) + ' x ' + Math.round(r.h) + ' px', { 'font-size': 6.4, 'font-weight': 600 });
      g.appendChild(mk('rect', { x: x0, y: y0, width: W, height: H, fill: '#ffffff', stroke: COL.ink, 'stroke-width': 0.8 }));
      const lines = Math.min(40, Math.floor(H / 6));
      for (let i = 0; i < lines; i++) g.appendChild(mk('rect', { x: x0 + W * 0.08, y: y0 + 6 + i * (H - 10) / lines, width: W * (0.84 - (i % 5 === 4 ? 0.4 : 0)), height: Math.max(0.6, (H - 10) / lines * 0.35), fill: '#c9d1dc' }));
      const cell = (mode === 'native' || mode === 'fix448' || mode === 'tiles448') ? 28 : 14;   // pixels per visual token
      const nx = r.w / cell, ny = r.h / cell;
      if (nx * ny < 2600) {
        for (let i = 1; i < nx; i++) g.appendChild(mk('line', { x1: x0 + i * cell * sc, x2: x0 + i * cell * sc, y1: y0, y2: y0 + H, stroke: COL.teal, 'stroke-width': 0.25, 'stroke-opacity': 0.6 }));
        for (let j = 1; j < ny; j++) g.appendChild(mk('line', { x1: x0, x2: x0 + W, y1: y0 + j * cell * sc, y2: y0 + j * cell * sc, stroke: COL.teal, 'stroke-width': 0.25, 'stroke-opacity': 0.6 }));
      }
      if (r.tiles[0] * r.tiles[1] > 1) {
        const tw = W / r.tiles[0], th = H / r.tiles[1];
        for (let i = 1; i < r.tiles[0]; i++) g.appendChild(mk('line', { x1: x0 + i * tw, x2: x0 + i * tw, y1: y0, y2: y0 + H, stroke: COL.red, 'stroke-width': 1.2 }));
        for (let j = 1; j < r.tiles[1]; j++) g.appendChild(mk('line', { x1: x0, x2: x0 + W, y1: y0 + j * th, y2: y0 + j * th, stroke: COL.red, 'stroke-width': 1.2 }));
      }
      txt(g, 145, y0 + maxH + 12, r.label, { fill: COL.muted, 'font-size': 5.9 });
      // right: one line of text against the token cell, at true relative size
      const px = 70 / cell;                           // drawing scale: two token cells are 140 svg units wide
      const bx = 340, by = 40;
      txt(g, 455, 22, 'one line of ' + r.doc.fontName + ', drawn to scale', { 'font-size': 6.4, 'font-weight': 600 });
      g.appendChild(mk('rect', { x: bx, y: by, width: cell * px * 2, height: cell * px, fill: 'none', stroke: COL.teal, 'stroke-width': 0.9 }));
      g.appendChild(mk('line', { x1: bx + cell * px, x2: bx + cell * px, y1: by, y2: by + cell * px, stroke: COL.teal, 'stroke-width': 0.6 }));
      txt(g, bx + cell * px, by + cell * px + 10, 'two visual tokens (' + cell + ' x ' + cell + ' px each)', { fill: COL.teal, 'font-size': 5.9 });
      const fh = Math.min(r.font * px, 150), ty = by + 8;
      g.appendChild(mk('rect', { x: bx + cell * px * 2 + 14, y: ty, width: 12, height: fh, fill: COL.amber, 'fill-opacity': 0.75 }));
      g.appendChild(mk('text', { x: bx + cell * px * 2 + 32, y: ty + Math.max(fh * 0.8, 7), 'font-family': F, 'font-size': Math.max(Math.min(fh, 40), 3), fill: COL.ink }, 'Ag'));
      txt(g, bx + cell * px * 2 + 20, ty + fh + 10, r.font.toFixed(1) + ' px font', { fill: '#a8650f', 'font-size': 6, 'font-weight': 600 });
      const verdict = r.font < 6 ? 'too small to read, for a person or a model' : r.font < 12 ? 'marginal: small print, digits and punctuation get confused' : 'comfortably readable';
      txt(g, 455, 214, r.tokens.toLocaleString('en-US') + ' visual tokens · text ' + verdict, { 'font-size': 6.3, fill: r.font < 6 ? COL.red : r.font < 12 ? '#a8650f' : COL.teal, 'font-weight': 600 });
      $('vt-read').textContent = `${r.doc.name}, ${r.doc.fontName}: the model sees ${Math.round(r.w)} x ${Math.round(r.h)} px, the text is about ${r.font.toFixed(1)} px tall (${(r.font / 14).toFixed(2)} of a 14 px patch), and the image costs ${r.tokens.toLocaleString('en-US')} tokens of the LLM's context.`;
    }
    on(['vt-doc', 'vt-mode', 'vt-budget'], draw); draw();
  })();
});
