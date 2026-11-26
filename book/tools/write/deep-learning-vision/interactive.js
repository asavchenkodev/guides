/* Interactive figures added to ch/deep-learning-vision.html: Figure 5.6 greedy NMS vs Soft-NMS on a crowded scene. */
var DlvModels = (function () {
  // scene: ground truth and detector candidates, boxes as [x, y, w, h] in scene units
  const GT = [
    { id: 'A', box: [120, 40, 60, 150] },
    { id: 'B', box: [136, 50, 58, 140] },
    { id: 'C', box: [300, 70, 40, 110] }
  ];
  const CAND = [
    { id: 'a1', box: [121, 41, 60, 148], s: 0.93 },
    { id: 'a2', box: [114, 35, 66, 156], s: 0.86 },
    { id: 'a3', box: [130, 54, 56, 134], s: 0.71 },
    { id: 'b1', box: [137, 51, 57, 139], s: 0.81 },
    { id: 'b2', box: [132, 58, 56, 130], s: 0.62 },
    { id: 'c1', box: [301, 72, 39, 108], s: 0.58 },
    { id: 'f1', box: [226, 146, 36, 46], s: 0.36 }
  ];
  function iou(a, b) {
    const x1 = Math.max(a[0], b[0]), y1 = Math.max(a[1], b[1]);
    const x2 = Math.min(a[0] + a[2], b[0] + b[2]), y2 = Math.min(a[1] + a[3], b[1] + b[3]);
    const i = Math.max(0, x2 - x1) * Math.max(0, y2 - y1);
    return i / (a[2] * a[3] + b[2] * b[3] - i);
  }
  // method: 'greedy' | 'linear' | 'gauss'. Returns candidates with final score and order of selection.
  function nms(cands, method, nt, sigma) {
    const rest = cands.map(c => Object.assign({}, c, { f: c.s, kept: false, by: null }));
    const out = [];
    while (rest.length) {
      rest.sort((p, q) => q.f - p.f);
      const m = rest.shift();
      if (m.f <= 1e-3) { m.f = 0; out.push(m); continue; }
      m.kept = true; out.push(m);
      for (const c of rest) {
        const o = iou(m.box, c.box);
        let w = 1;
        if (method === 'greedy') w = o > nt ? 0 : 1;
        else if (method === 'linear') w = o > nt ? 1 - o : 1;
        else w = Math.exp(-o * o / sigma);
        if (w < 1 && c.by == null) c.by = m.id;
        c.f *= w;
      }
    }
    for (const c of out) if (c.f <= 1e-3) { c.kept = false; c.f = 0; }
    return out;
  }
  // count TP / FP / missed at an output score threshold (match IoU >= 0.5, highest score first)
  function evaluate(res, thr) {
    const det = res.filter(c => c.kept && c.f >= thr).sort((p, q) => q.f - p.f);
    const used = new Set(); let tp = 0, fp = 0;
    for (const d of det) {
      let best = null, bo = 0.5;
      for (const g of GT) { if (used.has(g.id)) continue; const o = iou(d.box, g.box); if (o >= bo) { bo = o; best = g; } }
      if (best) { used.add(best.id); tp++; d.match = best.id; } else { fp++; d.match = null; }
    }
    return { tp, fp, missed: GT.length - tp, det };
  }
  return { GT, CAND, iou, nms, evaluate };
})();
if (typeof module !== 'undefined') module.exports = DlvModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3f8f4f', grey: '#eef1f5' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 5.6
    const g = $('sn-dyn'); if (!g) return;
    const M = DlvModels, THR = 0.4;
    const SX = 20, SY = 18;                         // scene offset inside the SVG
    function person(x, y, w, h) {                   // simple silhouette inside a ground-truth box
      const cx = x + w / 2;
      g.appendChild(mk('circle', { cx: SX + cx, cy: SY + y + h * 0.12, r: w * 0.17, fill: '#d9dee6' }));
      g.appendChild(mk('rect', { x: SX + cx - w * 0.24, y: SY + y + h * 0.24, width: w * 0.48, height: h * 0.74, rx: 5, fill: '#d9dee6' }));
    }
    function draw() {
      const method = $('sn-m').value, nt = +$('sn-nt').value, sigma = +$('sn-sig').value;
      out('sn-nt', nt.toFixed(2)); out('sn-sig', sigma.toFixed(2));
      $('sn-nt').disabled = method === 'gauss'; $('sn-sig').disabled = method !== 'gauss';
      const res = M.nms(M.CAND, method, nt, sigma), ev = M.evaluate(res, THR);
      clear(g);
      g.appendChild(mk('rect', { x: SX, y: SY, width: 360, height: 200, fill: '#f7f8fa', stroke: COL.line, 'stroke-width': 0.8, rx: 3 }));
      g.appendChild(mk('rect', { x: SX + 225, y: SY + 160, width: 34, height: 32, rx: 12, fill: '#dfe7d8' }));   // bush (false positive)
      for (const t of M.GT) person(...t.box);
      txt(g, SX + 180, SY - 6, 'scene: solid boxes are output, dashed ones were removed or fell below 0.40', { fill: COL.muted, 'font-size': 6 });
      const byId = {}; res.forEach(c => { byId[c.id] = c; });
      for (const c of M.CAND) {
        const r = byId[c.id], shown = r.kept && r.f >= THR, d = ev.det.find(x => x.id === c.id);
        const col = shown ? (d && d.match ? COL.teal : COL.red) : COL.line;
        const [x, y, w, h] = c.box;
        g.appendChild(mk('rect', { x: SX + x, y: SY + y, width: w, height: h, fill: 'none', stroke: col, 'stroke-width': shown ? 1.4 : 0.8, 'stroke-dasharray': shown ? null : '3 2' }));
      }
      // score table on the right
      const X0 = 394, Y0 = 26;
      txt(g, X0, Y0, 'box', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6 });
      txt(g, X0 + 40, Y0, 'raw', { fill: COL.muted, 'font-size': 6 });
      txt(g, X0 + 74, Y0, 'after', { fill: COL.muted, 'font-size': 6 });
      txt(g, X0 + 104, Y0, 'result', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6 });
      const labels = { a1: 'A best', a2: 'A dup.', a3: 'A dup.', b1: 'B best', b2: 'B dup.', c1: 'C', f1: 'bush' };
      M.CAND.forEach((c, k) => {
        const r = byId[c.id], y = Y0 + 16 + k * 22, shown = r.kept && r.f >= THR, d = ev.det.find(x => x.id === c.id);
        const col = shown ? (d && d.match ? COL.teal : COL.red) : COL.muted;
        txt(g, X0, y, labels[c.id], { 'text-anchor': 'start', 'font-size': 6.2 });
        txt(g, X0 + 40, y, c.s.toFixed(2), { 'font-size': 6.2 });
        txt(g, X0 + 74, y, r.f.toFixed(2), { 'font-size': 6.2, fill: col, 'font-weight': 600 });
        const bw = 40 * r.f, BX = X0 + 54;
        g.appendChild(mk('rect', { x: BX, y: y + 3, width: 40, height: 3, fill: COL.grey }));
        g.appendChild(mk('rect', { x: BX, y: y + 3, width: bw, height: 3, fill: col }));
        const res2 = shown ? (d && d.match ? 'kept, correct' : 'kept, false positive') : (r.f === 0 ? 'deleted' : 'below 0.40');
        txt(g, X0 + 104, y, res2, { 'text-anchor': 'start', 'font-size': 6, fill: col });
      });
      g.appendChild(mk('line', { x1: X0 + 54 + 40 * THR, x2: X0 + 54 + 40 * THR, y1: Y0 + 6, y2: Y0 + 6 + 7 * 22, stroke: COL.amber, 'stroke-width': 0.8, 'stroke-dasharray': '2 2' }));
      txt(g, X0 + 54 + 40 * THR, Y0 + 14 + 7 * 22, 'output threshold 0.40', { 'font-size': 5.8, fill: COL.amber_d || COL.amber });
      const name = { greedy: 'Greedy NMS', linear: 'Soft-NMS (linear)', gauss: 'Soft-NMS (Gaussian)' }[method];
      $('sn-read').textContent = `${name}: ${ev.tp} of 3 people found, ${ev.fp} false positive${ev.fp === 1 ? '' : 's'}, ${ev.missed} missed. ` +
        `The two people A and B overlap with IoU ${M.iou(M.GT[0].box, M.GT[1].box).toFixed(2)}; B's best box overlaps A's best box with IoU ${M.iou(M.CAND[0].box, M.CAND[3].box).toFixed(2)}.`;
    }
    on(['sn-m', 'sn-nt', 'sn-sig'], draw); draw();
  })();
});
