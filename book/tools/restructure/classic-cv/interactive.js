/* Interactive figures of ch/classic-cv.html: Figure 18.2 smoothing scale on a double lane marking,
   Figure 13.2 triangulation uncertainty (pixel noise and calibration bias). */
var CcvModels = (function () {
  function rng(seed) {                                  // mulberry32 + Box-Muller, deterministic
    let a = seed >>> 0;
    const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    return () => { const r = Math.sqrt(-2 * Math.log(u() + 1e-12)), th = 2 * Math.PI * u(); return r * Math.cos(th); };
  }
  function kernel(sigma, deriv) {
    const R = Math.max(1, Math.ceil(3 * sigma)), k = [];
    let s = 0;
    for (let i = -R; i <= R; i++) { const g = Math.exp(-i * i / (2 * sigma * sigma)); k.push(g); s += g; }
    const out = k.map(v => v / s);
    if (!deriv) return out;
    return out.map((v, j) => v * -(j - R) / (sigma * sigma));     // derivative of the normalised Gaussian
  }
  function conv(x, k) {
    const R = (k.length - 1) / 2, y = new Array(x.length);
    for (let i = 0; i < x.length; i++) {
      let s = 0;
      for (let j = -R; j <= R; j++) s += k[j + R] * x[Math.min(x.length - 1, Math.max(0, i - j))];
      y[i] = s;
    }
    return y;
  }
  /* 1-D profile across a double marking: two stripes of width w separated by a gap, on asphalt. */
  function scale(p) {
    const N = 140, A = 100, base = 60, w = p.w, gap = p.gap, c = N / 2;
    const l1 = c - gap / 2 - w, r1 = c - gap / 2, l2 = c + gap / 2, r2 = c + gap / 2 + w;
    const clean = [], noisy = [], n = rng(11);
    for (let i = 0; i < N; i++) {
      const v = base + ((i >= l1 && i < r1) || (i >= l2 && i < r2) ? A : 0);
      clean.push(v); noisy.push(v + p.noise * n());
    }
    const sig = p.sigma, ks = sig > 0 ? kernel(sig, false) : [1];
    const sm0 = conv(clean, ks), sm = conv(noisy, ks);
    // resolved: two maxima in the noiseless smoothed profile with a dip below 0.85 x the smaller peak (above base)
    const mid = Math.round(c), pk1 = Math.max(...sm0.slice(0, mid - 1)), pk2 = Math.max(...sm0.slice(mid + 1));
    const dip = (sm0[mid - 1] + sm0[mid]) / 2;          // value in the middle of the gap
    const resolved = (dip - base) < 0.85 * (Math.min(pk1, pk2) - base);
    // edge detector at this scale: derivative-of-Gaussian response at the outer left edge vs its noise
    const kd = kernel(Math.max(sig, 0.5), true);
    const d0 = conv(clean, kd), dn = conv(noisy, kd);
    const peak = Math.max(...d0.map(Math.abs));
    let e2 = 0; for (const v of kd) e2 += v * v;
    const noiseStd = p.noise * Math.sqrt(e2);
    // edge position: strongest positive derivative left of the centre, sub-pixel by parabola
    let im = 1; for (let i = 1; i < mid; i++) if (dn[i] > dn[im]) im = i;
    const a = dn[im - 1], b = dn[im], cc = dn[im + 1], off = (a - cc) / (2 * (a - 2 * b + cc) || 1);
    return { clean, noisy, sm, sm0, deriv: dn, resolved, peak, noiseStd, snr: peak / (noiseStd || 1e-9),
      peakContrast: Math.min(pk1, pk2) - base, edgeTrue: l1 - 0.5, edgeFound: im + off, N, base, A };
  }
  /* Stereo / motion-stereo triangulation of a point straight ahead. Cameras at x = -b/2 and +b/2, focal f px.
     Pixel noise sigma (px) in both images; yaw error delta (deg) of the right camera that the model does not know. */
  function tri(p) {
    const f = p.f, b = p.b, Z = p.Z, X = 0, s = p.sigma, del = p.yaw * Math.PI / 180;
    const ul = f * (X + b / 2) / Z, ur = f * (X - b / 2) / Z;
    const recon = (u1, u2) => { const d = u1 - u2, z = f * b / d; return [z * u1 / f - b / 2, z]; };
    const dZ = Z * Z / (f * b);                           // |dZ/du|
    const J = [[Z / f - (ul / f) * dZ, (ul / f) * dZ], [-dZ, dZ]];
    const cov = [[s * s * (J[0][0] ** 2 + J[0][1] ** 2), s * s * (J[0][0] * J[1][0] + J[0][1] * J[1][1])],
                 [0, s * s * (J[1][0] ** 2 + J[1][1] ** 2)]];
    cov[1][0] = cov[0][1];
    const urBias = f * Math.tan(Math.atan((X - b / 2) / Z) + del);
    const biased = recon(ul, urBias);
    const n = rng(5), pts = [];
    let mz = 0, mx = 0, vz = 0, vx = 0, bad = 0;
    const M = p.samples || 2000;
    for (let i = 0; i < M; i++) {
      const u1 = ul + s * n(), u2 = urBias + s * n();
      if (u1 - u2 <= 0) { bad++; continue; }
      const q = recon(u1, u2); pts.push(q); mz += q[1]; mx += q[0];
    }
    const k = pts.length; mz /= k; mx /= k;
    for (const q of pts) { vz += (q[1] - mz) ** 2; vx += (q[0] - mx) ** 2; }
    const tr = cov[0][0] + cov[1][1], det = cov[0][0] * cov[1][1] - cov[0][1] ** 2;
    const l1 = tr / 2 + Math.sqrt(tr * tr / 4 - det), l2 = tr / 2 - Math.sqrt(Math.max(0, tr * tr / 4 - det));
    const sortedZ = pts.map(q => q[1]).sort((a, c) => a - c);
    return { d: ul - ur, sigZ: Math.sqrt(cov[1][1]), sigX: Math.sqrt(cov[0][0]), cov, axisRatio: Math.sqrt(l1 / Math.max(l2, 1e-18)),
      calibBiasZ: biased[1] - Z, calibBiasX: biased[0] - X, mcMeanZ: mz, mcSdZ: Math.sqrt(vz / k), mcSdX: Math.sqrt(vx / k),
      mcMedianZ: sortedZ[Math.floor(k / 2)], invalid: bad, pts };
  }
  return { scale, tri, kernel };
})();
if (typeof module !== 'undefined') module.exports = CcvModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grey: '#8a94a3' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const poly = (g, xs, ys, X, Y, col, sw, dash) => g.appendChild(mk('polyline', { points: xs.map((v, i) => X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join(' '), fill: 'none', stroke: col, 'stroke-width': sw, 'stroke-dasharray': dash || 'none' }));

  (() => {                                          // Figure 18.2
    const g = $('sc-dyn'); if (!g) return;
    function draw() {
      const sigma = +$('sc-sigma').value, noise = +$('sc-noise').value, gap = +$('sc-gap').value;
      out('sc-sigma', sigma === 0 ? 'off' : sigma.toFixed(1) + ' px'); out('sc-noise', noise + ' DN'); out('sc-gap', gap + ' px');
      const m = CcvModels.scale({ sigma, noise, gap, w: 5 });
      clear(g);
      const X = i => 40 + i * (540 / (m.N - 1));
      const Y = v => 118 - (v - 20) * 0.62;               // top panel: intensity 20..200
      txt(g, 34, 14, 'intensity', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      g.appendChild(mk('line', { x1: 40, y1: 118, x2: 580, y2: 118, stroke: COL.line, 'stroke-width': 0.8 }));
      poly(g, m.noisy, m.noisy, X, Y, COL.line, 0.8);
      poly(g, m.clean, m.clean, X, Y, COL.grey, 0.8, '3 2');
      poly(g, m.sm, m.sm, X, Y, COL.teal, 1.5);
      const dmax = Math.max(1, ...m.deriv.map(Math.abs));
      const Yd = v => 168 - v / dmax * 34;                // bottom panel: derivative, auto-scaled
      g.appendChild(mk('line', { x1: 40, y1: 168, x2: 580, y2: 168, stroke: COL.line, 'stroke-width': 0.8 }));
      poly(g, m.deriv, m.deriv, X, Yd, COL.amber, 1.2);
      txt(g, 34, 140, 'derivative', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      txt(g, 310, 213, 'position across the marking (pixels, 140 px window)', { fill: COL.muted, 'font-size': 6 });
      g.appendChild(mk('line', { x1: X(m.edgeTrue), y1: 130, x2: X(m.edgeTrue), y2: 204, stroke: COL.grey, 'stroke-width': 0.7, 'stroke-dasharray': '2 2' }));
      g.appendChild(mk('circle', { cx: X(m.edgeFound), cy: 204, r: 2.4, fill: COL.red }));
      txt(g, 580, 14, m.resolved ? 'two stripes resolved' : 'stripes merged into one blob', { 'text-anchor': 'end', fill: m.resolved ? COL.teal : COL.red, 'font-size': 6.6, 'font-weight': 600 });
      const err = Math.abs(m.edgeFound - m.edgeTrue);
      $('sc-read').textContent = `Smoothing ${sigma === 0 ? 'off' : 'σ = ' + sigma.toFixed(1) + ' px'}: the two 5 px stripes are ${m.resolved ? 'still separate' : 'merged'}, ` +
        (m.resolved ? `the weaker stripe keeps ${(100 * m.peakContrast / m.A).toFixed(0)} % of its contrast. ` : `one blob of ${(100 * m.peakContrast / m.A).toFixed(0)} % of the stripe contrast remains. `) + `Edge detector at this scale: signal-to-noise ${m.snr.toFixed(1)}, ` +
        `outer edge found ${err.toFixed(1)} px from the true position (red dot vs dashed line).`;
    }
    on(['sc-sigma', 'sc-noise', 'sc-gap'], draw); draw();
  })();

  (() => {                                          // Figure 13.2
    const g = $('tu-dyn'); if (!g) return;
    function draw() {
      const Z = +$('tu-z').value, b = +$('tu-b').value, sigma = +$('tu-s').value, yaw = +$('tu-yaw').value, f = 1200;
      out('tu-z', Z + ' m'); out('tu-b', b.toFixed(2) + ' m'); out('tu-s', sigma.toFixed(2) + ' px'); out('tu-yaw', yaw.toFixed(3) + '°');
      const m = CcvModels.tri({ Z, b, sigma, yaw, f, samples: 1500 });
      clear(g);
      // left panel: top-down cloud around the true point, auto-scaled; scale bar
      const span = Math.max(4 * m.mcSdZ, 3 * Math.abs(m.calibBiasZ) + 2 * m.mcSdZ, 0.2);
      const cx = 140, cy = 105, S = 85 / span;
      g.appendChild(mk('rect', { x: 40, y: 15, width: 200, height: 180, fill: '#fbfcfd', stroke: COL.line, 'stroke-width': 0.8 }));
      const px = x => cx + x * S, pz = z => cy - (z - Z) * S;
      m.pts.forEach((q, i) => { if (i % 3 === 0) { const x = px(q[0]), y = pz(q[1]); if (x > 41 && x < 239 && y > 16 && y < 194) g.appendChild(mk('circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: 0.9, fill: COL.teal, 'fill-opacity': 0.5 })); } });
      // 2-sigma ellipse of the first-order covariance
      const c = m.cov, tr = c[0][0] + c[1][1], det = c[0][0] * c[1][1] - c[0][1] ** 2;
      const l1 = tr / 2 + Math.sqrt(Math.max(0, tr * tr / 4 - det)), l2 = Math.max(0, tr / 2 - Math.sqrt(Math.max(0, tr * tr / 4 - det)));
      const ang = 0.5 * Math.atan2(2 * c[0][1], c[0][0] - c[1][1]);
      g.appendChild(mk('ellipse', { cx, cy, rx: 2 * Math.sqrt(l1) * S, ry: Math.max(0.6, 2 * Math.sqrt(l2) * S), transform: `rotate(${(-ang * 180 / Math.PI).toFixed(2)} ${cx} ${cy})`, fill: 'none', stroke: COL.ink, 'stroke-width': 1 }));
      g.appendChild(mk('circle', { cx, cy, r: 2.2, fill: COL.ink }));
      const by = pz(Z + m.calibBiasZ);
      if (Math.abs(m.calibBiasZ) > 1e-6 && by > 16 && by < 194) g.appendChild(mk('circle', { cx: px(m.calibBiasX), cy: by, r: 2.4, fill: COL.red }));
      // scale bar
      const bar = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20].find(v => v * S > 30) || 20;
      g.appendChild(mk('line', { x1: 50, y1: 186, x2: 50 + bar * S, y2: 186, stroke: COL.ink, 'stroke-width': 1.2 }));
      txt(g, 50 + bar * S + 4, 188, (bar < 1 ? (bar * 100).toFixed(0) + ' cm' : bar + ' m'), { 'text-anchor': 'start', 'font-size': 6 });
      txt(g, 140, 10, 'top view around the point (depth up)', { fill: COL.muted, 'font-size': 6.2 });
      // right panel: sigma_Z and |bias| vs depth, log-log
      const x0 = 300, x1 = 580, y0 = 180, y1 = 20, Zs = [], lz = z => x0 + (Math.log10(z) - Math.log10(2)) / (Math.log10(100) - Math.log10(2)) * (x1 - x0);
      const lv = v => y0 - (Math.log10(Math.max(v, 1e-3)) + 3) / 5 * (y0 - y1);  // 1 mm .. 100 m
      g.appendChild(mk('rect', { x: x0, y: y1, width: x1 - x0, height: y0 - y1, fill: '#fbfcfd', stroke: COL.line, 'stroke-width': 0.8 }));
      [0.001, 0.01, 0.1, 1, 10, 100].forEach(v => { txt(g, x0 - 4, lv(v) + 2, v >= 1 ? v + ' m' : (v * 100) + ' cm', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }); g.appendChild(mk('line', { x1: x0, y1: lv(v), x2: x1, y2: lv(v), stroke: COL.line, 'stroke-width': 0.4 })); });
      [2, 5, 10, 20, 50, 100].forEach(z => txt(g, lz(z), y0 + 9, z + ' m', { 'font-size': 5.8, fill: COL.muted }));
      txt(g, 440, 10, 'depth error vs depth (log-log)', { fill: COL.muted, 'font-size': 6.2 });
      const sZ = [], bZ = [];
      for (let i = 0; i <= 60; i++) { const z = 2 * Math.pow(50, i / 60); const r = CcvModels.tri({ Z: z, b, sigma, yaw, f, samples: 1 }); sZ.push([z, r.sigZ]); bZ.push([z, Math.abs(r.calibBiasZ)]); }
      const pl = (arr, col, dash) => g.appendChild(mk('polyline', { points: arr.filter(a => lv(a[1]) > y1).map(a => lz(a[0]).toFixed(1) + ',' + lv(a[1]).toFixed(1)).join(' '), fill: 'none', stroke: col, 'stroke-width': 1.3, 'stroke-dasharray': dash || 'none' }));
      pl(sZ, COL.teal);
      if (yaw > 0) pl(bZ, COL.red, '4 2');
      g.appendChild(mk('circle', { cx: lz(Z), cy: lv(m.sigZ), r: 2.4, fill: COL.teal }));
      txt(g, x1 - 4, y1 + 10, '1σ from pixel noise', { 'text-anchor': 'end', fill: COL.teal, 'font-size': 6 });
      if (yaw > 0) txt(g, x1 - 4, y1 + 19, 'bias from yaw error', { 'text-anchor': 'end', fill: COL.red, 'font-size': 6 });
      $('tu-read').textContent = `Disparity ${m.d.toFixed(1)} px. Depth 1σ: ${m.sigZ < 1 ? (100 * m.sigZ).toFixed(1) + ' cm' : m.sigZ.toFixed(2) + ' m'} first-order, ` +
        `${m.mcSdZ < 1 ? (100 * m.mcSdZ).toFixed(1) + ' cm' : m.mcSdZ.toFixed(2) + ' m'} Monte Carlo; lateral 1σ ${(100 * m.sigX).toFixed(1)} cm; ellipse ${m.axisRatio.toFixed(0)}:1 along the ray. ` +
        (yaw > 0 ? `The yaw error shifts the point by ${m.calibBiasZ.toFixed(2)} m in depth (red dot), every frame, in the same direction.` : 'No calibration error: the cloud is centred on the true point (up to the small 1/d skew).');
    }
    on(['tu-z', 'tu-b', 'tu-s', 'tu-yaw'], draw); draw();
  })();
});
