document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealD: '#0b6466', tealBg: '#e9f5f5', red: '#c4473a',
                redBg: '#fbeceb', amber: '#d48a1e', amberD: '#9a5c08', amberBg: '#fdf4e6', green: '#3f8f4a', violet: '#6a55c2', grid: '#e6eaef' };
  const txt = (g, x, y, s, o = {}) => g.appendChild(mk('text', { x, y, 'text-anchor': o.anchor || 'middle', 'font-family': F,
    'font-size': o.size || 6.4, fill: o.fill || COL.ink, 'font-weight': o.weight || 400 }, s));
  const line = (g, x1, y1, x2, y2, stroke, sw = 1, dash) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke, 'stroke-width': sw },
    dash ? { 'stroke-dasharray': dash } : {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const deg = Math.PI / 180;

  /* Figure 3.2: IPM explorer. Camera 1.5 m high, pitched 5 deg down, f = 1200 px, as in experiments/ipm.py. */
  (() => {
    const g = $('ipm-g'); if (!g) return;
    const inD = $('ipm-d'), inP = $('ipm-pitch'), inS = $('ipm-slope'), inH = $('ipm-h'), stats = $('ipm-stats');
    const out = id => document.querySelector(`output[for="${id}"]`);
    const H = 1.5, PITCH = 5 * deg, FPX = 1200, CY = 540;
    const X0 = 40, X1 = 540, XMAX = 64, YG = 212, KZ = 26;
    const sx = x => X0 + x / XMAX * (X1 - X0), sy = z => YG - z * KZ;
    function draw() {
      const d = +inD.value, e = +inP.value * deg, slope = +inS.value / 100, hObj = +inH.value;
      out('ipm-d').textContent = d.toFixed(1) + ' m';
      out('ipm-pitch').textContent = (+inP.value).toFixed(1) + '°';
      out('ipm-slope').textContent = (+inS.value).toFixed(1) + ' %';
      out('ipm-h').textContent = hObj.toFixed(2) + ' m';
      clear(g);
      // true road and assumed road
      line(g, sx(0), sy(0), sx(XMAX), sy(0), COL.line, 0.9, '4 3');
      txt(g, sx(XMAX) - 2, sy(0) + 10, 'road assumed by IPM (flat)', { anchor: 'end', size: 6, fill: COL.muted });
      line(g, sx(0), sy(0), sx(XMAX), sy(slope * XMAX), COL.ink, 1.2);
      if (slope !== 0) txt(g, sx(XMAX) - 2, sy(slope * XMAX) - 4, 'true road', { anchor: 'end', size: 6 });
      for (let m = 0; m <= 60; m += 10) { line(g, sx(m), YG + 14, sx(m), YG + 17, COL.muted, 0.7); txt(g, sx(m), YG + 25, m + ' m', { size: 5.8, fill: COL.muted }); }
      // camera
      const cx = sx(0), cz = sy(H);
      g.appendChild(mk('rect', { x: cx - 7, y: cz - 5, width: 14, height: 10, rx: 2, fill: COL.tealBg, stroke: COL.teal, 'stroke-width': 0.9 }));
      line(g, cx, cz + 5, cx, sy(0), COL.muted, 0.6, '2 2');
      txt(g, cx + 10, cz - 6, 'camera, h = 1.5 m, calibrated pitch 5°', { anchor: 'start', size: 6 });
      // the observed point
      const zBase = slope * d, zP = zBase + hObj;
      const betaTrue = Math.atan2(H - zP, d);            // angle below horizontal at which the camera really sees the point
      const row = CY + FPX * Math.tan(betaTrue - (PITCH + e));  // the camera is really pitched PITCH + e
      const betaIpm = betaTrue - e;                       // IPM believes the pitch is PITCH
      // object
      if (hObj > 0) {
        line(g, sx(d), sy(zBase), sx(d), sy(zP), COL.ink, 3);
        txt(g, sx(d) + 5, sy(zP) + 2, 'top of object', { anchor: 'start', size: 5.8 });
      }
      g.appendChild(mk('circle', { cx: sx(d), cy: sy(zP), r: 2.6, fill: COL.teal, stroke: COL.teal }));
      // true ray
      line(g, cx, cz, sx(d), sy(zP), COL.teal, 1.1);
      // IPM ray
      let dIpm = Infinity;
      if (betaIpm > 1e-4) dIpm = H / Math.tan(betaIpm);
      if (isFinite(dIpm) && dIpm <= XMAX) {
        line(g, cx, cz, sx(dIpm), sy(0), COL.amber, 1.1, '5 2');
        g.appendChild(mk('circle', { cx: sx(dIpm), cy: sy(0), r: 2.8, fill: COL.amber, stroke: COL.amber }));
        txt(g, sx(dIpm), sy(0) - 7, 'IPM: ' + dIpm.toFixed(1) + ' m', { size: 6.2, fill: COL.amberD, weight: 700 });
      } else {
        const L = XMAX;
        const zEnd = H - Math.tan(Math.max(betaIpm, -0.2)) * L;
        line(g, cx, cz, sx(L), sy(zEnd), COL.amber, 1.1, '5 2');
        txt(g, sx(L) - 2, sy(zEnd) - 5, isFinite(dIpm) ? 'IPM: ' + dIpm.toFixed(0) + ' m (off the chart)' : 'IPM: ray never meets the road', { anchor: 'end', size: 6.2, fill: COL.amberD, weight: 700 });
      }
      txt(g, sx(d), sy(zBase) + 10, 'true ' + d.toFixed(1) + ' m', { size: 6, fill: COL.tealD, weight: 700 });
      txt(g, 300, 14, 'side view, vertical scale exaggerated', { size: 6, fill: COL.muted });
      // stats
      let s;
      if (row < CY - FPX * Math.tan(PITCH + e) || betaTrue <= 0) s = 'The point is above the horizon: no road point lies on its ray, IPM cannot place it at all.';
      else if (!isFinite(dIpm)) s = `Image row ${row.toFixed(0)}. IPM's ray points at or above its horizon: the point is placed at infinity.`;
      else {
        const err = dIpm - d;
        s = `Image row ${row.toFixed(0)}. IPM places the point at ${dIpm.toFixed(2)} m, true ${d.toFixed(2)} m: error ${err >= 0 ? '+' : ''}${err.toFixed(2)} m (${(100 * err / d).toFixed(0)}%).`;
      }
      stats.textContent = s;
    }
    [inD, inP, inS, inH].forEach(el => el.addEventListener('input', draw));
    draw();
  })();

  /* Figure 4.3: depth distribution of one pixel and where its lifted feature lands in the BEV. */
  (() => {
    const g = $('depth-g'); if (!g) return;
    const inT = $('depth-true'), inC = $('depth-conf'), inB = $('depth-bias'), stats = $('depth-stats');
    const out = id => document.querySelector(`output[for="${id}"]`);
    const D = 59, X0 = 40, X1 = 540, DMAX = 60, CAMX = 0, CELL = 0.8, ANG = 3 * deg;
    const sx = d => X0 + d / DMAX * (X1 - X0);
    const bins = Array.from({ length: D }, (_, k) => k + 1);
    function draw() {
      const dt = +inT.value, conf = +inC.value / 100, bias = +inB.value;
      out('depth-true').textContent = dt + ' m';
      out('depth-conf').textContent = (100 * conf).toFixed(0) + ' %';
      out('depth-bias').textContent = (bias >= 0 ? '+' : '') + bias + ' m';
      clear(g);
      const sigma = 0.45 + (1 - conf) * 9;
      const mu = dt + bias;
      let a = bins.map(d => Math.exp(-0.5 * ((d - mu) / sigma) ** 2));
      const sum = a.reduce((p, q) => p + q, 0); a = a.map(v => v / sum);
      const amax = Math.max(...a);
      // top: distribution
      txt(g, X0, 14, 'depth distribution α over 59 bins (1 m each)', { anchor: 'start', size: 6.6, weight: 700 });
      const YB = 92, HB = 66;
      line(g, X0, YB, X1, YB, COL.ink, 0.7);
      bins.forEach((d, k) => {
        const h = a[k] / amax * HB;
        g.appendChild(mk('rect', { x: sx(d) - 3.4, y: YB - h, width: 6.8, height: h, fill: COL.teal }));
      });
      line(g, sx(dt), YB - HB - 6, sx(dt), YB + 2, COL.red, 1.1, '3 2');
      txt(g, sx(dt), YB - HB - 9, 'true depth', { size: 6, fill: COL.red });
      for (let m = 0; m <= 60; m += 10) txt(g, sx(m), YB + 10, m + ' m', { size: 5.8, fill: COL.muted });
      txt(g, X1, YB - HB + 2, `max α = ${amax.toFixed(2)}`, { anchor: 'end', size: 6, fill: COL.tealD });
      // bottom: BEV strip along the ray
      txt(g, X0, 122, 'BEV cells along the ray (0.8 m cells, top view, forward to the right)', { anchor: 'start', size: 6.6, weight: 700 });
      const nx = Math.ceil(DMAX / CELL), ny = 6, YT = 132, CPX = (X1 - X0) / nx;
      const W = Array.from({ length: nx }, () => new Array(ny).fill(0));
      const lat0 = -1.6;
      bins.forEach((d, k) => {
        const x = CAMX + d * Math.cos(ANG), y = d * Math.sin(ANG);
        const i = Math.floor(x / CELL), j = Math.floor((y - lat0) / CELL);
        if (i >= 0 && i < nx && j >= 0 && j < ny) W[i][j] += a[k];
      });
      const wmax = Math.max(...W.flat());
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        const x = X0 + i * CPX, y = YT + (ny - 1 - j) * CPX;
        const v = W[i][j] / wmax;
        g.appendChild(mk('rect', { x, y, width: CPX, height: CPX, fill: v > 0 ? COL.teal : '#fff', 'fill-opacity': v > 0 ? (0.08 + 0.85 * v).toFixed(2) : 1,
          stroke: COL.grid, 'stroke-width': 0.4 }));
      }
      // true cell
      const it = Math.floor(dt * Math.cos(ANG) / CELL), jt = Math.floor((dt * Math.sin(ANG) - lat0) / CELL);
      g.appendChild(mk('rect', { x: X0 + it * CPX, y: YT + (ny - 1 - jt) * CPX, width: CPX, height: CPX, fill: 'none', stroke: COL.red, 'stroke-width': 1.4 }));
      // ray
      line(g, X0, YT + (ny - 1 - Math.floor(-lat0 / CELL)) * CPX + CPX / 2, X1, YT + (ny - 1 - (DMAX * Math.sin(ANG) - lat0) / CELL) * CPX + CPX / 2, COL.ink, 0.5, '2 2');
      txt(g, X0 - 4, YT + ny * CPX / 2 + 2, 'cam', { anchor: 'end', size: 6, fill: COL.tealD });
      // stats
      let near = 0, cells = 0;
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
        if (Math.abs(i - it) <= 1 && Math.abs(j - jt) <= 1) near += W[i][j];
        if (W[i][j] >= 0.05 * wmax) cells++;
      }
      let lo = Infinity, hi = -Infinity;
      for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) if (W[i][j] >= 0.05 * wmax) { lo = Math.min(lo, i); hi = Math.max(hi, i); }
      const len = (hi - lo + 1) * CELL;
      stats.textContent = `σ = ${sigma.toFixed(1)} m. Share of the feature within one cell of the true cell: ${(100 * near).toFixed(0)}%. ` +
        `Streak receiving ≥ 5% of the peak: ${len.toFixed(1)} m along the ray (${cells} cells).`;
    }
    [inT, inC, inB].forEach(el => el.addEventListener('input', draw));
    draw();
  })();
});
