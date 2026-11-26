/* Interactive figures of ch/python.html: Figure 7.2 GIL handoff simulator; Figure 10.2 NumPy strides explorer. */
var PyModels = (function () {
  // ---- Figure 7.2: threads under the GIL or free-threaded, on a fixed number of cores --------------------------
  const CYCLES = {
    cpu: [['py', Infinity]],             // pure-Python computation, never waits
    io: [['py', 1.0], ['io', 6.0]],      // 1 ms of Python, then 6 ms waiting for the network
    cext: [['py', 0.5], ['c', 4.5]]      // 0.5 ms of Python, then 4.5 ms inside C code that releases the GIL
  };
  function gilSim(p) {
    const n = p.n, rt = p.rt, cyc = CYCLES[p.work], cores = p.cores || 4, T = p.T || 200, dt = p.dt || 0.05;
    const sw = p.sw || 5, keep = p.keep || 40;
    const th = [];
    for (let i = 0; i < n; i++) th.push({ k: 0, rem: cyc[0][1], work: 0 });
    let holder = -1, held = 0, switches = 0; const queue = [];
    const lanes = th.map(() => []);          // run-length segments [state, t0, t1] for the first `keep` ms
    const ticks = Math.round(T / dt);
    for (let s = 0; s < ticks; s++) {
      const t = s * dt;
      const phase = i => cyc[th[i].k][0];
      const state = new Array(n).fill('io');
      if (rt === 'gil') {
        if (holder >= 0 && phase(holder) !== 'py') holder = -1;
        for (let i = 0; i < n; i++) if (phase(i) === 'py' && i !== holder && queue.indexOf(i) < 0) queue.push(i);
        for (let q = queue.length - 1; q >= 0; q--) if (phase(queue[q]) !== 'py') queue.splice(q, 1);
        if (holder < 0 && queue.length) { holder = queue.shift(); held = 0; switches++; }
        else if (holder >= 0 && queue.length && held >= sw - 1e-9) { queue.push(holder); holder = queue.shift(); held = 0; switches++; }
      }
      const runnable = [];
      if (rt === 'gil' && holder >= 0) runnable.push(holder);
      const rot = Math.floor(t) % n;
      for (let j = 0; j < n; j++) {
        const i = (j + rot) % n, ph = phase(i);
        if (ph === 'c' || (ph === 'py' && rt === 'ft')) runnable.push(i);
        else if (ph === 'py') state[i] = 'wait';
      }
      runnable.forEach((i, r) => { state[i] = r < cores ? phase(i) : 'ready'; });
      for (let i = 0; i < n; i++) {
        const st = state[i];
        if (st === 'py' || st === 'c') { th[i].work += dt; th[i].rem -= dt; }
        else if (st === 'io') th[i].rem -= dt;
        if (th[i].rem <= 1e-9) { th[i].k = (th[i].k + 1) % cyc.length; th[i].rem = cyc[th[i].k][1]; }
        if (t < keep) {
          const L = lanes[i], last = L[L.length - 1];
          if (last && last[0] === st) last[2] = t + dt; else L.push([st, t, t + dt]);
        }
      }
      if (holder >= 0) held += dt;
    }
    const work = th.reduce((a, x) => a + x.work, 0);
    return { lanes, work, switches, perMs: work / T };
  }
  function gilSpeedup(p) {
    const one = gilSim(Object.assign({}, p, { n: 1 }));
    const all = gilSim(p);
    return { speedup: all.work / one.work, sim: all };
  }

  // ---- Figure 10.3: a 3x4 int32 array and what slicing does to shape, strides and offset ---------------------
  const OPS = {
    a: { expr: 'a', shape: [3, 4], strides: [16, 4], off: 0 },
    T: { expr: 'a.T', shape: [4, 3], strides: [4, 16], off: 0 },
    step: { expr: 'a[:, ::2]', shape: [3, 2], strides: [16, 8], off: 0 },
    row: { expr: 'a[1]', shape: [4], strides: [4], off: 16 },
    col: { expr: 'a[:, 1]', shape: [3], strides: [16], off: 4 },
    rev: { expr: 'a[::-1]', shape: [3, 4], strides: [-16, 4], off: 32 },
    sub: { expr: 'a[1:, 1:3]', shape: [2, 2], strides: [16, 4], off: 20 },
    resh: { expr: 'a.reshape(2, 6)', shape: [2, 6], strides: [24, 4], off: 0 },
    bc: { expr: 'np.broadcast_to(a[0], (3, 4))', shape: [3, 4], strides: [0, 4], off: 0 },
    fancy: { expr: 'a[[0, 2]]', shape: [2, 4], copyOf: [0, 1, 2, 3, 8, 9, 10, 11] },
    mask: { expr: 'a[a > 5]', shape: [6], copyOf: [6, 7, 8, 9, 10, 11] },
    tflat: { expr: 'a.T.reshape(12)', shape: [12], copyOf: [0, 4, 8, 1, 5, 9, 2, 6, 10, 3, 7, 11] }
  };
  function cStrides(shape, item) { const s = []; let acc = item; for (let k = shape.length - 1; k >= 0; k--) { s[k] = acc; acc *= shape[k]; } return s; }
  function fStrides(shape, item) { const s = []; let acc = item; for (let k = 0; k < shape.length; k++) { s[k] = acc; acc *= shape[k]; } return s; }
  function same(st, ref, shape) { return st.every((v, k) => shape[k] === 1 || v === ref[k]); }
  function strided(key) {
    const op = OPS[key], item = 4, shape = op.shape;
    const isCopy = !!op.copyOf;
    const strides = isCopy ? cStrides(shape, item) : op.strides, off = isCopy ? 0 : op.off;
    const cells = [];                      // logical elements in C order: {idx, src (index into a's buffer)}
    const n = shape.reduce((a, b) => a * b, 1);
    for (let f = 0; f < n; f++) {
      const idx = []; let r = f;
      for (let k = shape.length - 1; k >= 0; k--) { idx[k] = r % shape[k]; r = Math.floor(r / shape[k]); }
      const src = isCopy ? op.copyOf[f] : (off + idx.reduce((a, v, k) => a + v * strides[k], 0)) / item;
      cells.push({ idx, src });
    }
    return {
      expr: op.expr, shape, strides, off, view: !isCopy, cells,
      C: same(strides, cStrides(shape, item), shape), F: same(strides, fStrides(shape, item), shape),
      touched: Array.from(new Set(cells.map(c => c.src))).sort((x, y) => x - y)
    };
  }
  return { gilSim, gilSpeedup, strided, OPS };
})();
if (typeof module !== 'undefined') module.exports = PyModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', navy: '#2d4a7a', grey: '#dfe4ea' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 7.2
    const g = $('gil-dyn'); if (!g) return;
    const FILL = { py: COL.teal, c: COL.navy, io: '#e6e9ee', wait: '#f3c98b', ready: '#f2b8b0' };
    const NAME = { py: 'running Python', c: 'running C, GIL released', io: 'waiting for I/O', wait: 'waiting for the GIL', ready: 'runnable, no free core' };
    function draw() {
      const n = +$('gil-n').value, work = $('gil-work').value, rt = $('gil-rt').value;
      out('gil-n', n === 1 ? '1 thread' : n + ' threads');
      const r = PyModels.gilSpeedup({ n, work, rt, cores: 4 });
      clear(g);
      const X = t => 70 + t * 12.75, laneH = 15, gap = 5, y0 = 26;
      txt(g, 300, 14, (rt === 'gil' ? 'Default build (with GIL)' : 'Free-threaded build (3.14t)') + ', 4 cores, first 40 ms', { 'font-size': 7, 'font-weight': 600 });
      r.sim.lanes.forEach((L, i) => {
        const y = y0 + i * (laneH + gap);
        txt(g, 62, y + laneH / 2 + 2.3, 'thread ' + (i + 1), { 'text-anchor': 'end', fill: COL.muted });
        L.forEach(([st, a, b]) => g.appendChild(mk('rect', { x: X(a), y, width: Math.max(0.4, X(b) - X(a)), height: laneH, fill: FILL[st], stroke: 'none' })));
      });
      const yb = y0 + n * (laneH + gap);
      g.appendChild(mk('line', { x1: X(0), y1: yb, x2: X(40), y2: yb, stroke: COL.line, 'stroke-width': 0.8 }));
      for (let t = 0; t <= 40; t += 5) { txt(g, X(t), yb + 9, t + ' ms', { fill: COL.muted, 'font-size': 6 }); }
      let lx = 70; const ly = yb + 22;
      ['py', 'c', 'wait', 'io', 'ready'].forEach(k => {
        g.appendChild(mk('rect', { x: lx, y: ly - 6, width: 9, height: 7, fill: FILL[k] }));
        txt(g, lx + 12, ly, NAME[k], { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6 });
        lx += 18 + NAME[k].length * 3.05;
      });
      g.parentNode.setAttribute('viewBox', '0 0 600 ' + (ly + 8));
      const sp = r.speedup;
      const what = { cpu: 'pure-Python computation', io: 'requests that spend 1 ms in Python and 6 ms waiting for I/O', cext: 'calls into C code that releases the GIL (0.5 ms Python, 4.5 ms C)' }[work];
      $('gil-read').textContent = `${n} ${n === 1 ? 'thread' : 'threads'} doing ${what}: total throughput ${sp.toFixed(2)}× one thread` +
        (rt === 'gil' ? `, ${r.sim.switches} GIL handoffs in 200 ms.` : '.') +
        (rt === 'gil' && work === 'cpu' && n > 1 ? ' Only the GIL holder makes progress; the others wait, so extra threads add nothing.' : '') +
        (work === 'io' ? ' Waiting does not need the GIL, so threads overlap their waits.' : '') +
        (n > 4 && (rt === 'ft' || work === 'cext') ? ' Beyond 4 threads the cores, not the GIL, are the limit.' : '');
    }
    on(['gil-n', 'gil-work', 'gil-rt'], draw); draw();
  })();

  (() => {                                          // Figure 10.3
    const g = $('np-dyn'); if (!g) return;
    function draw() {
      const m = PyModels.strided($('np-op').value);
      clear(g);
      const cw = 38, bx = 72, by = 30;
      txt(g, bx - 6, by + 14, 'buffer', { 'text-anchor': 'end', fill: COL.muted });
      txt(g, bx - 6, by + 33, 'byte', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      txt(g, 300, 14, 'a = np.arange(12, dtype=np.int32).reshape(3, 4): one 48-byte buffer', { 'font-size': 7, 'font-weight': 600 });
      for (let i = 0; i < 12; i++) {
        const used = m.touched.indexOf(i) >= 0;
        g.appendChild(mk('rect', { x: bx + i * cw, y: by, width: cw - 3, height: 22, rx: 2, fill: used ? (m.view ? '#cfeeee' : '#fbe6c4') : '#f4f6f8', stroke: used ? (m.view ? COL.teal : COL.amber) : COL.line, 'stroke-width': used ? 1.2 : 0.8 }));
        txt(g, bx + i * cw + (cw - 3) / 2, by + 14, String(i), { 'font-size': 7.5, 'font-family': 'JetBrains Mono, monospace' });
        txt(g, bx + i * cw + (cw - 3) / 2, by + 33, String(i * 4), { fill: COL.muted, 'font-size': 5.8 });
      }
      const sh = m.shape, rows = sh.length === 2 ? sh[0] : 1, cols = sh.length === 2 ? sh[1] : sh[0];
      const gx = bx, gy = 92, gw = cols > 6 ? 32 : 38;
      txt(g, gx - 6, gy - 8, m.expr + (m.view ? '  →  a view: new shape and strides, same buffer' : '  →  a copy: new buffer, filled by gathering'), { 'text-anchor': 'start', fill: m.view ? COL.teal : COL.amber, 'font-size': 6.8, 'font-weight': 600 });
      m.cells.forEach((c, k) => {
        const r = sh.length === 2 ? c.idx[0] : 0, q = sh.length === 2 ? c.idx[1] : c.idx[0];
        const x = gx + q * gw, y = gy + r * 26;
        g.appendChild(mk('rect', { x, y, width: gw - 3, height: 22, rx: 2, fill: m.view ? '#e8f6f6' : '#fdf3e2', stroke: m.view ? COL.teal : COL.amber, 'stroke-width': 0.9 }));
        txt(g, x + (gw - 3) / 2, y + 12, String(c.src), { 'font-size': 7.5, 'font-family': 'JetBrains Mono, monospace' });
        txt(g, x + (gw - 3) / 2, y + 19.5, m.view ? '@' + (c.src * 4) : 'from ' + c.src, { fill: COL.muted, 'font-size': 5 });
      });
      const fmt = a => '(' + a.join(', ') + (a.length === 1 ? ',' : '') + ')';
      const kx = 330, ky = 100;
      [['shape', fmt(m.shape)], ['strides (bytes)', fmt(m.strides)], ['offset (bytes)', String(m.off)],
       ['C-contiguous', m.C ? 'yes' : 'no'], ['F-contiguous', m.F ? 'yes' : 'no'], ['shares a’s memory', m.view ? 'yes' : 'no']]
        .forEach(([k, v], i) => {
          txt(g, kx + 120, ky + i * 14, k, { 'text-anchor': 'end', fill: COL.muted });
          txt(g, kx + 128, ky + i * 14, v, { 'text-anchor': 'start', 'font-family': 'JetBrains Mono, monospace', 'font-size': 6.8 });
        });
      const terms = m.strides.map((s, k) => `${s}·${'ij'[k]}`).join(' + ');
      $('np-read').textContent = m.view
        ? `${m.expr} reads element [${m.shape.length === 2 ? 'i, j' : 'i'}] at byte ${m.off} + ${terms} of the same buffer. No data moved; NumPy only wrote a new header.` +
          (m.strides.indexOf(0) >= 0 ? ' A stride of 0 means every row re-reads the same 16 bytes: broadcasting without copying.' : '') +
          (m.strides.some(s => s < 0) ? ' A negative stride walks the buffer backwards from the offset.' : '')
        : `${m.expr} cannot be described by one offset and one stride per axis over a's buffer, so NumPy allocates a new C-contiguous buffer and copies the selected elements into it. Changing the result does not change a.`;
    }
    on(['np-op'], draw); draw();
  })();
});
