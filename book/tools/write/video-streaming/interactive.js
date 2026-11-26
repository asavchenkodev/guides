/* Interactive figures of ch/video-streaming.html: Figure 2.2 JPEG quantisation of one 8x8 block; Figure 5.1 encoder
   buffer (VBV) and latency with IDR frames versus intra refresh. */
var VsModels = (function () {
  // 8x8 luma block across a lane marking, frame 0 of the drive sequence (experiments/jpeg_block.json)
  const BLOCK = [[87, 88, 90, 86, 87, 90, 90, 87], [87, 87, 90, 88, 88, 88, 88, 225], [87, 90, 86, 88, 87, 87, 221, 222], [87, 90, 88, 88, 88, 225, 225, 222],
    [88, 88, 87, 224, 224, 226, 221, 224], [87, 87, 226, 222, 226, 224, 225, 222], [87, 222, 225, 226, 224, 224, 225, 229], [224, 225, 224, 224, 224, 226, 225, 225]];
  const QL = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
    18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99];
  const C = [];
  for (let k = 0; k < 8; k++) { C.push([]); for (let n = 0; n < 8; n++) C[k].push((k ? Math.sqrt(2 / 8) : Math.sqrt(1 / 8)) * Math.cos((2 * n + 1) * k * Math.PI / 16)); }
  function qtable(q) { const s = q < 50 ? 5000 / q : 200 - 2 * q; return QL.map(v => Math.min(255, Math.max(1, Math.floor((v * s + 50) / 100)))); }
  // zigzag order of an 8x8 block (index = row*8+col)
  const ZZ = (() => { const o = []; for (let s = 0; s < 15; s++) { const r = []; for (let i = 0; i < 8; i++) { const j = s - i; if (j >= 0 && j < 8) r.push(i * 8 + j); } if (s % 2 === 0) r.reverse(); o.push(...r); } return o; })();
  function jpeg(q) {
    const T = qtable(q), D = [], Qc = [], R = [];
    for (let u = 0; u < 8; u++) for (let v = 0; v < 8; v++) {
      let s = 0; for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) s += C[u][y] * C[v][x] * (BLOCK[y][x] - 128);
      D.push(s); Qc.push(Math.round(s / T[u * 8 + v]));
    }
    let se = 0, mx = 0;
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
      let s = 0; for (let u = 0; u < 8; u++) for (let v = 0; v < 8; v++) s += C[u][y] * C[v][x] * Qc[u * 8 + v] * T[u * 8 + v];
      const r = Math.min(255, Math.max(0, Math.round(s + 128))); R.push(r);
      const e = r - BLOCK[y][x]; se += e * e; mx = Math.max(mx, Math.abs(e));
    }
    const nz = Qc.filter(c => c !== 0).length;
    let last = 0; ZZ.forEach((idx, i) => { if (Qc[idx] !== 0) last = i; });
    return { T, D, Qc, R, nz, last, psnr: 10 * Math.log10(255 * 255 / Math.max(se / 64, 1e-6)), maxerr: mx };
  }
  // Encoder output buffer: frames of size s_i (bits) enter, the channel drains R bits/s. delay_i = occupancy/R.
  function vbv(p) {
    const fps = 30, N = p.gop, k = p.ratio, R = p.mbps * 1e6, budget = R / fps;
    const P = budget * N / (k + N - 1), I = k * P;
    const sizes = [], occ = [], delay = [];
    let o = 0;
    for (let i = 0; i < 90; i++) {
      const s = p.mode === 'ir' ? budget : (i % N === 0 ? I : P);
      o = Math.max(0, o - budget) + s; sizes.push(s); occ.push(o); delay.push(o / R * 1000);
    }
    const tx = I / R * 1000;
    return { sizes, occ, delay, I, P, budget, maxDelay: Math.max(...delay), tx, frameMs: 1000 / fps };
  }
  return { BLOCK, jpeg, qtable, vbv, ZZ };
})();
if (typeof module !== 'undefined') module.exports = VsModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', grid: '#e4e8ee' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const grey = v => { const c = Math.round(v); return `rgb(${c},${c},${c})`; };

  (() => {                                          // Figure 2.2
    const g = $('jq-dyn'); if (!g) return;
    function grid(x0, y0, vals, colour, label, sub, showVal) {
      txt(g, x0 + 64, y0 - 14, label, { 'font-weight': 600, 'font-size': 7 });
      txt(g, x0 + 64, y0 - 5, sub, { fill: COL.muted, 'font-size': 6 });
      vals.forEach((v, i) => {
        const x = x0 + (i % 8) * 16, y = y0 + Math.floor(i / 8) * 16;
        g.appendChild(mk('rect', { x, y, width: 16, height: 16, fill: colour(v), stroke: '#ffffff', 'stroke-width': 0.6 }));
        if (showVal) { const s = showVal(v); if (s !== '') txt(g, x + 8, y + 10.5, s, { 'font-size': 5.8, fill: Math.abs(v) > 6 ? '#ffffff' : COL.ink }); }
      });
      g.appendChild(mk('rect', { x: x0, y: y0, width: 128, height: 128, fill: 'none', stroke: COL.line, 'stroke-width': 0.8 }));
    }
    function draw() {
      const q = +$('jq-q').value; out('jq-q', String(q));
      const m = VsModels.jpeg(q); clear(g);
      grid(26, 34, VsModels.BLOCK.flat(), grey, 'Original 8×8 block', 'luma values 86…229', null);
      grid(236, 34, m.Qc, v => v === 0 ? '#f4f6f9' : (v > 0 ? `rgba(15,139,141,${Math.min(1, 0.25 + Math.abs(v) / 12)})` : `rgba(196,71,58,${Math.min(1, 0.25 + Math.abs(v) / 12)})`),
        'Quantised DCT coefficients', 'top left = DC and low frequencies', v => v === 0 ? '' : String(v));
      grid(446, 34, m.R, grey, 'Decoded block', `max error ${m.maxerr} levels`, null);
      g.appendChild(mk('path', { d: 'M160 98 L228 98', stroke: COL.muted, 'stroke-width': 1, 'marker-end': 'url(#f22-aht)' }));
      g.appendChild(mk('path', { d: 'M370 98 L438 98', stroke: COL.muted, 'stroke-width': 1, 'marker-end': 'url(#f22-aht)' }));
      txt(g, 194, 92, 'DCT ÷ Q, round', { 'font-size': 6, fill: COL.muted });
      txt(g, 404, 92, '× Q, inverse DCT', { 'font-size': 6, fill: COL.muted });
      txt(g, 300, 182, `${m.nz} of 64 coefficients non-zero · last non-zero at zigzag position ${m.last} · block PSNR ${m.psnr.toFixed(1)} dB`, { 'font-size': 6.6 });
      $('jq-read').textContent = `Quality ${q}: the quantiser step for the DC coefficient is ${m.T[0]} and for the highest frequency ${m.T[63]}. ` +
        `${m.nz} coefficients survive (the run-length coder only has to send these plus an end-of-block code), and the decoded block is off by at most ${m.maxerr} grey levels. ` +
        (m.nz <= 10 ? 'The edge now has visible ringing: the high-frequency terms that made it sharp were rounded to zero.' : 'The diagonal edge is still sharp because enough high-frequency terms survive.');
    }
    on(['jq-q'], draw); draw();
  })();

  (() => {                                          // Figure 5.1
    const g = $('vb-dyn'); if (!g) return;
    function draw() {
      const p = { mbps: +$('vb-r').value, ratio: +$('vb-k').value, gop: +$('vb-n').value, mode: $('vb-m').value };
      out('vb-r', p.mbps + ' Mbit/s'); out('vb-k', p.ratio + '×'); out('vb-n', p.gop + ' frames');
      const m = VsModels.vbv(p), other = VsModels.vbv(Object.assign({}, p, { mode: p.mode === 'ir' ? 'idr' : 'ir' }));
      clear(g);
      const X = i => 52 + i * 5.9, maxS = Math.max(...m.sizes, ...other.sizes), H1 = 70, Y1 = s => 92 - s / maxS * H1;
      const maxD = Math.max(80, Math.ceil(Math.max(m.maxDelay, other.maxDelay) / 20) * 20), Y2 = d => 200 - d / maxD * 82;
      txt(g, 14, 20, 'frame size', { 'text-anchor': 'start', 'font-weight': 600 });
      txt(g, 14, 112, 'delay in the encoder buffer (ms)', { 'text-anchor': 'start', 'font-weight': 600 });
      m.sizes.forEach((s, i) => g.appendChild(mk('rect', { x: X(i), y: Y1(s), width: 4.6, height: 92 - Y1(s), fill: (p.mode === 'idr' && i % p.gop === 0) ? COL.red : COL.teal })));
      g.appendChild(mk('line', { x1: 50, y1: Y1(m.budget), x2: 586, y2: Y1(m.budget), stroke: COL.amber, 'stroke-dasharray': '3 2', 'stroke-width': 0.9 }));
      txt(g, 586, Y1(m.budget) - 3, 'channel rate per frame', { 'text-anchor': 'end', fill: COL.amber, 'font-size': 6 });
      g.appendChild(mk('line', { x1: 50, y1: 92, x2: 586, y2: 92, stroke: COL.line }));
      for (let d = 0; d <= maxD; d += maxD / 4) {
        g.appendChild(mk('line', { x1: 50, y1: Y2(d), x2: 586, y2: Y2(d), stroke: COL.grid, 'stroke-width': 0.6 }));
        txt(g, 46, Y2(d) + 2, String(Math.round(d)), { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      }
      const line = (mm, c, w, dash) => g.appendChild(mk('polyline', { points: mm.delay.map((d, i) => (X(i) + 2.3) + ',' + Y2(d)).join(' '), fill: 'none', stroke: c, 'stroke-width': w, 'stroke-dasharray': dash || '' }));
      line(other, COL.line, 1, '3 2'); line(m, p.mode === 'ir' ? COL.teal : COL.red, 1.5);
      txt(g, 300, 214, 'frame number (30 fps, 3 seconds)', { fill: COL.muted, 'font-size': 6 });
      txt(g, 586, 124, (p.mode === 'ir' ? 'solid: intra refresh · dashed: IDR' : 'solid: IDR frames · dashed: intra refresh'), { 'text-anchor': 'end', fill: COL.muted, 'font-size': 6 });
      const kb = b => (b / 8000).toFixed(1) + ' kB';
      $('vb-read').textContent = p.mode === 'idr'
        ? `At ${p.mbps} Mbit/s each frame may average ${kb(m.budget)}. An IDR frame ${p.ratio}× the size of a P frame is ${kb(m.I)}; ` +
          `the channel needs ${m.tx.toFixed(0)} ms to carry it, so every frame behind it waits too: worst-case buffer delay ${m.maxDelay.toFixed(0)} ms ` +
          `(intra refresh: ${other.maxDelay.toFixed(0)} ms). A decoder must buffer the same amount to play smoothly.`
        : `With intra refresh every frame carries 1/${p.gop} of a key frame, so each is ${kb(m.budget)} and the buffer never holds more than one frame: ` +
          `worst-case delay ${m.maxDelay.toFixed(0)} ms instead of ${other.maxDelay.toFixed(0)} ms with IDR frames. The price: a decoder that joins mid-stream needs ${p.gop} frames to get a clean picture.`;
    }
    on(['vb-r', 'vb-k', 'vb-n', 'vb-m'], draw); draw();
  })();
});
