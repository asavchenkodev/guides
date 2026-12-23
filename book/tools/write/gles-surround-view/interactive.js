/* Interactive figures of ch/gles-surround-view.html: 5.1 buffer ownership, 6.1 mesh density, 7.2 pole at the seam. */
var SvModels = (function () {
  /* ---- 5.1: who owns each buffer. Time in ticks of 1/3 ms: camera period 100, vblank 50. ---- */
  function own(p) {
    const T = p.ticks || 3000, WR = 84, G = Math.round(p.gpu * 3), VB = 20;
    const slot = Array.from({ length: p.slots }, (_, i) => ({ s: 'free', f: -1, at: i - 99 }));
    const tgt = Array.from({ length: p.targets }, (_, i) => ({ s: 'free', f: -1, at: i - 99 }));
    const segs = [], ev = [], st = { captured: 0, dropped: 0, torn: 0, shown: 0, skipped: 0, lat: [] };
    const nm = i => 'slot ' + 'ABCDEF'[i], tn = i => 'target ' + (i + 1);
    const open = {};
    const set = (kind, i, o, s, k, f) => {
      const key = kind + i, c = open[key];
      if (c) { c.b = k; if (c.b > c.a) segs.push(c); }
      o.s = s; o.at = k; if (f !== undefined) o.f = f;
      open[key] = { kind, i, s, f: o.f, a: k, b: T };
    };
    slot.forEach((o, i) => set('c', i, o, 'free', 0)); tgt.forEach((o, i) => set('t', i, o, 'free', 0));
    slot.forEach((o, i) => { o.at = i - 99; }); tgt.forEach((o, i) => { o.at = i - 99; });
    let cap = null, gpu = null, frame = 0;
    const oldest = a => a.map((o, i) => [o, i]).filter(x => x[0].s === 'free').sort((x, y) => x[0].at - y[0].at)[0];
    for (let k = 0; k <= T; k++) {
      if (cap && k === cap.end) {
        if (cap.torn) st.torn++;
        set('c', cap.i, slot[cap.i], 'ready', k); slot[cap.i].t0 = k; st.captured++;
        ev.push([k, `Camera finished frame ${cap.f} in ${nm(cap.i)}. The slot now belongs to the renderer.`]); cap = null;
      }
      if (gpu && k === gpu.end) {
        const g = gpu; gpu = null;
        set('t', g.t, tgt[g.t], 'queued', k);
        if (p.fence) set('c', g.i, slot[g.i], 'free', k);
        ev.push([k, `GPU finished frame ${g.f}. ` + (p.fence ? `Its fence signals, so ${nm(g.i)} goes back to the camera, and ` : '') + `${tn(g.t)} waits for the next vblank.`]);
      }
      if (k % 50 === VB) {
        const q = tgt.map((o, i) => [o, i]).filter(x => x[0].s === 'queued').sort((x, y) => y[0].f - x[0].f);
        if (q.length) {
          tgt.forEach((o, i) => { if (o.s === 'screen') set('t', i, o, 'free', k); });
          q.slice(1).forEach(x => set('t', x[1], x[0], 'free', k));
          set('t', q[0][1], q[0][0], 'screen', k); st.shown++; st.lat.push((k - q[0][0].t0) / 3);
          ev.push([k, `Vblank: the display starts to read ${tn(q[0][1])} (frame ${q[0][0].f}). The old picture's target is free again.`]);
        }
      }
      if (k % 100 === 0 && k < T) {
        const fr = oldest(slot), f = frame++;
        if (!fr) { st.dropped++; ev.push([k, `The camera needs an empty slot for frame ${f}, but there is none. Frame ${f} is dropped.`, 'bad']); }
        else {
          const torn = !!(gpu && gpu.i === fr[1]); cap = { i: fr[1], f, end: k + WR, torn };
          set('c', fr[1], fr[0], torn ? 'torn' : 'write', k, f);
          ev.push([k, torn ? `The camera writes frame ${f} into ${nm(fr[1])} while the GPU still reads frame ${gpu.f} from it. The picture mixes two frames.` : `The camera starts to write frame ${f} into ${nm(fr[1])}.`, torn ? 'bad' : '']);
        }
      }
      if (!gpu) {
        const rd = slot.map((o, i) => [o, i]).filter(x => x[0].s === 'ready').sort((x, y) => y[0].f - x[0].f), ft = oldest(tgt);
        if (rd.length && ft) {
          rd.slice(1).forEach(x => { st.skipped++; set('c', x[1], x[0], 'free', k); });
          const [o, i] = rd[0]; gpu = { i, f: o.f, t: ft[1], end: k + G };
          set('t', ft[1], ft[0], 'gpu', k, o.f); ft[0].t0 = o.t0;
          if (p.fence) set('c', i, o, 'read', k); else { set('c', i, o, 'early', k); o.s = 'free'; }
          ev.push([k, `GPU starts frame ${o.f}: it reads ${nm(i)} and writes ${tn(ft[1])}.` + (p.fence ? '' : ` Without a fence, ${nm(i)} is given back to the camera at once.`)]);
        }
      }
    }
    Object.values(open).forEach(c => segs.push(c));
    const lat = st.lat.length ? st.lat.reduce((a, b) => a + b, 0) / st.lat.length : 0;
    return { segs, ev, st, lat, bytes: p.slots * 4 * 4718592 };
  }

  /* ---- cameras of the test scene (same numbers as scene.py) ---- */
  const D2R = Math.PI / 180, F = 579, CX = 960, CY = 768;
  const CAM = { front: { p: [2.35, 0, 0.70], yaw: 0, pitch: 25 }, left: { p: [0.70, 1.05, 1.00], yaw: 90, pitch: 45 } };
  function project(cam, P) {
    const c = CAM[cam], a = c.yaw * D2R, b = c.pitch * D2R, d = [P[0] - c.p[0], P[1] - c.p[1], P[2] - c.p[2]];
    const f = [Math.cos(a) * Math.cos(b), Math.sin(a) * Math.cos(b), -Math.sin(b)], r = [Math.sin(a), -Math.cos(a), 0];
    const dn = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]];
    const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2], x = dot(d, r), y = dot(d, dn), z = dot(d, f);
    const q = Math.hypot(x, y), th = Math.atan2(q, z), k = q > 1e-9 ? F * th / q : 0;
    return [CX + k * x, CY + k * y];
  }
  /* ---- 6.1: error of linear interpolation inside mesh cells, on a 4 m x 8 m patch in front of the car ---- */
  const PATCH = { x0: 2.75, x1: 6.75, y0: -4, y1: 4 };
  function mesh(cell) {
    let max = 0, sum = 0, n = 0, g = 0; const N = 8;
    for (let x = PATCH.x0; x < PATCH.x1 - 1e-6; x += cell) for (let y = PATCH.y0; y < PATCH.y1 - 1e-6; y += cell) {
      const A = project('front', [x, y, 0]), B = project('front', [x + cell, y, 0]), C = project('front', [x, y + cell, 0]), D = project('front', [x + cell, y + cell, 0]);
      for (let i = 1; i < N; i++) for (let j = 1; j < N; j++) {
        const s = i / N, t = j / N, m = [0, 1].map(k => s >= t ? A[k] + s * (B[k] - A[k]) + t * (D[k] - B[k]) : A[k] + t * (C[k] - A[k]) + s * (D[k] - C[k]));
        const e = project('front', [x + s * cell, y + t * cell, 0]), er = Math.hypot(m[0] - e[0], m[1] - e[1]);
        max = Math.max(max, er); sum += er; n++;
      }
    }
    const nx = Math.round((PATCH.x1 - PATCH.x0) / cell), ny = Math.round((PATCH.y1 - PATCH.y0) / cell);
    return { max, mean: sum / n, verts: (nx + 1) * (ny + 1), nx, ny };
  }
  /* ---- 7.2: where a camera paints a point of a pole ---- */
  const bowlZ = (x, y) => { const r = Math.hypot(x / 5, y / 3.8); return 2.6 * Math.pow(Math.max(r - 1, 0), 2); };
  function hit(cam, P, surf) {
    const c = CAM[cam].p, d = [P[0] - c[0], P[1] - c[1], P[2] - c[2]];
    if (surf === 'flat') return d[2] < -1e-6 && -c[2] / d[2] < 60 ? [c[0] - c[2] / d[2] * d[0], c[1] - c[2] / d[2] * d[1]] : null;
    for (let s = 1; s < 60; s += 0.004) { const x = c[0] + s * d[0], y = c[1] + s * d[1], z = c[2] + s * d[2]; if (z <= bowlZ(x, y)) return [x, y]; if (Math.hypot(x / 5, y / 3.8) > 2.6) return null; }
    return null;
  }
  function wFront(x, y, half) {
    const phi = Math.atan2(Math.abs(y) - 0.95, x - 2.35) / D2R;
    if (half <= 0) return phi < 45 ? 1 : 0;
    const t = Math.min(1, Math.max(0, (45 + half - phi) / (2 * half))); return t * t * (3 - 2 * t);
  }
  return { own, project, mesh, PATCH, hit, wFront, bowlZ, CAM };
})();
if (typeof module !== 'undefined') module.exports = SvModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id), M = SvModels;
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const FF = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3f8f4a', violet: '#6a55c2' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': FF, 'font-size': 6.6, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.8 }, o || {})));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(w, 0), height: h }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                                     // Figure 5.1
    const g = $('ow-dyn'); if (!g) return;
    const K = { free: ['#f3f6f9', COL.line, ''], write: ['#eaf0f8', COL.ink, 'camera writes'], torn: ['#fbeceb', COL.red, 'conflict'], ready: ['#fdf4e6', COL.amber, 'ready'], read: ['#e9f5f5', COL.teal, 'GPU reads'],
      early: ['#fbeceb', COL.red, ''], gpu: ['#e9f5f5', COL.teal, 'GPU writes'], queued: ['#fdf4e6', COL.amber, 'waits'], screen: ['#efecfa', COL.violet, 'on screen'] };
    let sig = '';
    function draw() {
      const p = { slots: +$('ow-slots').value, targets: +$('ow-tgt').value, gpu: +$('ow-gpu').value, fence: $('ow-fence').checked };
      const r = M.own(p), WIN = 750, X = k => 62 + k * 525 / WIN, ev = r.ev.filter(e => e[0] < WIN), sl = $('ow-step');
      sl.max = ev.length - 1; const s2 = JSON.stringify(p); if (sig && s2 !== sig) { const b = ev.findIndex(e => e[2] === 'bad'); sl.value = b >= 0 ? b : 0; } sig = s2;
      const cur = ev[Math.min(+sl.value, ev.length - 1)];
      out('ow-slots', p.slots); out('ow-tgt', p.targets); out('ow-gpu', p.gpu + ' ms'); out('ow-step', (+sl.value + 1) + ' of ' + ev.length);
      clear(g);
      const rows = p.slots + p.targets, y = (kind, i) => 20 + (kind === 'c' ? i : p.slots + i) * 21 + (kind === 't' ? 9 : 0);
      for (let k = 20; k < WIN; k += 50) line(g, X(k), 14, X(k), 20 + rows * 21 + 6, { stroke: COL.violet, 'stroke-dasharray': '1.5 2.5', 'stroke-width': 0.6 });
      txt(g, 6, 11, 'Camera slots', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6 }); txt(g, X(20), 11, 'vblank', { fill: COL.violet, 'font-size': 5.8 });
      for (let i = 0; i < p.slots; i++) txt(g, 56, y('c', i) + 11, 'slot ' + 'ABCDEF'[i], { 'text-anchor': 'end' });
      for (let i = 0; i < p.targets; i++) txt(g, 56, y('t', i) + 11, 'target ' + (i + 1), { 'text-anchor': 'end' });
      r.segs.filter(s => s.a < WIN).forEach(s => {
        const k = K[s.s], b = Math.min(s.b, WIN), w = X(b) - X(s.a), a = cur[0] >= s.a && cur[0] < s.b;
        rect(g, X(s.a) + 0.4, y(s.kind, s.i), w - 0.8, 17, { fill: k[0], stroke: a && s.s !== 'free' ? k[1] : k[1], 'stroke-width': a && s.s !== 'free' ? 1.7 : 0.5, rx: 1.5 });
        const lab = k[2] && (w > 52 ? k[2] + ' ' + s.f : w > 9 ? String(s.f) : ''); if (lab) txt(g, X(s.a) + w / 2, y(s.kind, s.i) + 11, lab, { 'font-size': 5.8, fill: k[1] });
      });
      if (!p.fence) r.segs.filter(s => s.kind === 't' && s.s === 'gpu' && s.a < WIN).forEach(s => {   // the read the camera cannot see
        const q = r.segs.find(c => c.kind === 'c' && c.s === 'early' && c.a === s.a); if (!q) return;
        rect(g, X(s.a) + 0.4, y('c', q.i) + 13, X(Math.min(s.b, WIN)) - X(s.a) - 0.8, 4, { fill: COL.teal });
      });
      const H = 20 + rows * 21 + 12; line(g, X(cur[0]), 8, X(cur[0]), H, { stroke: COL.red, 'stroke-width': 1.3 });
      for (let ms = 0; ms <= 250; ms += 50) txt(g, X(ms * 3), H + 10, ms + (ms === 250 ? ' ms' : ''), { fill: COL.muted, 'font-size': 6 });
      g.ownerSVGElement.setAttribute('viewBox', `0 0 600 ${H + 16}`);
      const e = $('ow-event'); e.textContent = `${(cur[0] / 3).toFixed(1)} ms: ${cur[1]}`; e.style.color = cur[2] ? COL.red : '';
      const s = r.st; $('ow-read').textContent = `In one second: ${s.shown} new pictures shown, ${s.dropped} camera frames dropped because no slot was free, ${s.torn} frames mixed by overwriting. ` +
        `On average a finished camera frame reaches the display ${r.lat.toFixed(0)} ms later. The camera slots use ${(r.bytes / 1048576).toFixed(0)} MiB.`;
    }
    on(['ow-slots', 'ow-tgt', 'ow-gpu', 'ow-fence', 'ow-step'], draw);
    [['ow-prev', -1], ['ow-next', 1]].forEach(([id, d]) => $(id).addEventListener('click', () => { const s = $('ow-step'); s.value = +s.value + d; draw(); }));
    draw();
  })();

  (() => {                                                     // Figure 6.1
    const g = $('me-dyn'); if (!g) return;
    const cells = [4, 2, 1, 0.5, 0.25], P = M.PATCH;
    function draw() {
      const c = cells[+$('me-cell').value], m = M.mesh(c); out('me-cell', c + ' m'); clear(g);
      const GX = y => 105 - y * 22, GY = x => 200 - (x - 2.35) * 40, I = p => [262 + p[0] * 325 / 1920, 8 + p[1] * 325 / 1920];
      const poly = (pts, o) => g.appendChild(mk('polyline', Object.assign({ points: pts.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' '), fill: 'none' }, o)));
      const N = 40, sw = c < 0.5 ? 0.45 : 0.9;
      const edge = (a, b) => { line(g, GX(a[1]), GY(a[0]), GX(b[1]), GY(b[0]), { stroke: COL.teal, 'stroke-width': sw });
        if (c >= 0.5) poly(Array.from({ length: N + 1 }, (_, i) => I(M.project('front', [a[0] + (b[0] - a[0]) * i / N, a[1] + (b[1] - a[1]) * i / N, 0]))), { stroke: '#ffd447', 'stroke-width': 0.9 });
        poly([I(M.project('front', [a[0], a[1], 0])), I(M.project('front', [b[0], b[1], 0]))], { stroke: '#19d3d6', 'stroke-width': sw }); };
      for (let i = 0; i <= m.nx; i++) for (let j = 0; j < m.ny; j++) edge([P.x0 + i * c, P.y0 + j * c], [P.x0 + i * c, P.y0 + (j + 1) * c]);
      for (let j = 0; j <= m.ny; j++) for (let i = 0; i < m.nx; i++) edge([P.x0 + i * c, P.y0 + j * c], [P.x0 + (i + 1) * c, P.y0 + j * c]);
      if (c >= 1) for (let i = 0; i <= m.nx; i++) for (let j = 0; j <= m.ny; j++) { const x = P.x0 + i * c, y = P.y0 + j * c, q = I(M.project('front', [x, y, 0]));
        [[GX(y), GY(x)], q].forEach(z => g.appendChild(mk('circle', { cx: z[0], cy: z[1], r: 1.9, fill: COL.red }))); }
      $('me-read').textContent = `${m.verts} vertices for this 4 m × 8 m patch. Between the vertices the GPU reads the camera image up to ${m.max.toFixed(m.max < 10 ? 1 : 0)} pixels away from the correct place (${m.mean.toFixed(m.mean < 10 ? 1 : 0)} on average).`;
    }
    on(['me-cell'], draw); draw();
  })();

  (() => {                                                     // Figure 7.2
    const g = $('po-dyn'); if (!g) return;
    function draw() {
      const ang = +$('po-ang').value, dist = +$('po-dist').value, h = +$('po-h').value, half = +$('po-half').value, surf = $('po-surf').value;
      out('po-ang', ang + '°'); out('po-dist', dist.toFixed(1) + ' m'); out('po-h', h.toFixed(1) + ' m'); out('po-half', half ? (2 * half) + '°' : 'hard cut'); clear(g);
      const S = 25, X = x => 165 + x * S, Y = y => 196 - y * S, R = Math.PI / 180;
      const B = [2.35 + dist * Math.cos(ang * R), 0.95 + dist * Math.sin(ang * R)];
      rect(g, 0, 0, 600, 262, { fill: '#f3f6f9' });
      const fan = (a, b, o) => { const q = [a, b].map(t => [X(2.35 + 14 * Math.cos(t * R)), Y(0.95 + 14 * Math.sin(t * R))]); g.appendChild(mk('polygon', Object.assign({ points: `${X(2.35)},${Y(0.95)} ${q[0]} ${q[1]}` }, o))); };
      if (half) fan(45 - half, 45 + half, { fill: '#fdf4e6' }); else fan(44.8, 45.2, { fill: COL.amber });
      txt(g, X(9), Y(0.1), 'front camera area', { fill: COL.ink }); txt(g, X(-3.2), Y(5.2), 'left camera area', { fill: COL.teal });
      if (surf === 'bowl') { g.appendChild(mk('ellipse', { cx: X(0), cy: Y(0), rx: 5 * S, ry: 3.8 * S, fill: 'none', stroke: COL.muted, 'stroke-dasharray': '3 2', 'stroke-width': 0.8 })); txt(g, X(-5.05), Y(2.5), 'floor ends, wall starts', { fill: COL.muted, 'font-size': 6, 'text-anchor': 'middle' }); }
      rect(g, X(-2.35), Y(0.95), 4.7 * S, 1.9 * S, { fill: COL.ink, rx: 12 }); txt(g, X(0), Y(-0.1), 'car', { fill: '#fff', 'font-size': 8 });
      const info = {};
      [['front', COL.ink], ['left', COL.teal]].forEach(([cam, col]) => {
        const c = M.CAM[cam].p; g.appendChild(mk('circle', { cx: X(c[0]), cy: Y(c[1]), r: 3, fill: col, stroke: '#fff', 'stroke-width': 0.8 }));
        let prev = null, end = null;
        for (let i = 0; i <= 60; i++) { const q = M.hit(cam, [B[0], B[1], h * i / 60], surf); if (!q || q[0] > 17.3 || q[1] > 7.7 || q[0] < -6.5) { end = null; break; }
          const w0 = M.wFront(q[0], q[1], half), w = cam === 'front' ? w0 : 1 - w0;
          if (prev) line(g, X(prev[0]), Y(prev[1]), X(q[0]), Y(q[1]), { stroke: col, 'stroke-width': 6, 'stroke-opacity': (0.10 + 0.85 * w).toFixed(2) });
          prev = q; end = q; }
        info[cam] = end; if (prev) line(g, X(c[0]), Y(c[1]), X(prev[0]), Y(prev[1]), { stroke: col, 'stroke-dasharray': '1.5 2.5', 'stroke-width': 0.6 });
      });
      g.appendChild(mk('circle', { cx: X(B[0]), cy: Y(B[1]), r: 4.2, fill: COL.red, stroke: '#fff', 'stroke-width': 0.9 }));
      line(g, X(12), 250, X(16), 250, { stroke: COL.ink, 'stroke-width': 1.2 }); txt(g, X(14), 246, '4 m', { 'font-size': 6 });
      const w = M.wFront(B[0], B[1], half), L = c => info[c] ? Math.hypot(info[c][0] - B[0], info[c][1] - B[1]).toFixed(1) + ' m from its foot' : 'outside this view';
      $('po-read').textContent = `The top of the pole is painted ${L('front')} by the front camera and ${L('left')} by the left camera. At the foot of the pole the front camera has weight ${w.toFixed(2)} and the left camera ${(1 - w).toFixed(2)}.` +
        (w > 0.02 && w < 0.98 ? ' Both smears are visible: this is the double image.' : ' One camera clearly wins at the foot.');
    }
    on(['po-ang', 'po-dist', 'po-h', 'po-half', 'po-surf'], draw); draw();
  })();
});
