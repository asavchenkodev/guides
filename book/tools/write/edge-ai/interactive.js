/* Interactive figures of ch/edge-ai.html added with Chapter 12: Figure 12.4 multi-camera batching versus one inference per camera. */
var CppBatch = (function () {
  // p: n cameras, skew (ms between first and last frame arrival), a (fixed cost per launch, ms), c (per image, ms)
  function model(p) {
    const n = p.n, T = p.period || 1000 / 30;
    const arr = []; for (let i = 0; i < n; i++) arr.push(n > 1 ? p.skew * i / (n - 1) : 0);
    const per = []; let free = 0;
    for (let i = 0; i < n; i++) {
      const s = Math.max(arr[i], free), e = s + p.a + p.c;
      per.push({ s, e, lat: e - arr[i] }); free = e;
    }
    const bs = arr[n - 1], be = bs + p.a + n * p.c;
    const bat = arr.map(t => be - t);
    const worst = a => Math.max.apply(null, a), mean = a => a.reduce((x, y) => x + y, 0) / a.length;
    return {
      arr, per, bs, be,
      perWorst: worst(per.map(q => q.lat)), perMean: mean(per.map(q => q.lat)), perBusy: n * (p.a + p.c),
      batWorst: worst(bat), batMean: mean(bat), batBusy: p.a + n * p.c, T
    };
  }
  return { model };
})();
if (typeof module !== 'undefined') module.exports = CppBatch;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealbg: '#dff1f1', red: '#c4473a', amber: '#d48a1e', amberbg: '#fbeedb' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 12.4
    const g = $('cb-dyn'); if (!g) return;
    function draw() {
      const p = { n: +$('cb-n').value, skew: +$('cb-skew').value, a: +$('cb-a').value, c: +$('cb-c').value };
      out('cb-n', p.n + (p.n === 1 ? ' camera' : ' cameras')); out('cb-skew', p.skew + ' ms');
      out('cb-a', p.a.toFixed(1) + ' ms'); out('cb-c', p.c.toFixed(1) + ' ms');
      const m = CppBatch.model(p);
      clear(g);
      const tmax = Math.max(40, Math.ceil(Math.max(m.per[p.n - 1].e, m.be, m.T) / 10) * 10);
      const X0 = 92, X1 = 586, X = t => X0 + t / tmax * (X1 - X0);
      const lanes = [['Frames arrive', 22], ['One per camera', 62], ['One batch', 102]];
      lanes.forEach(([l, y]) => {
        txt(g, X0 - 8, y + 12, l, { 'text-anchor': 'end', 'font-weight': 700, 'font-size': 6.8 });
        g.appendChild(mk('line', { x1: X0, y1: y + 26, x2: X1, y2: y + 26, stroke: '#e3e7ee', 'stroke-width': 0.6 }));
      });
      m.arr.forEach((t, i) => {
        g.appendChild(mk('line', { x1: X(t), y1: 26, x2: X(t), y2: 44, stroke: COL.ink, 'stroke-width': 1.2 }));
        txt(g, X(t), 21 - (i % 2) * 0, String.fromCharCode(65 + i), { 'font-size': 6.0, fill: COL.muted, dy: (i % 2) ? '-7' : '0' });
      });
      m.per.forEach((q, i) => {
        g.appendChild(mk('rect', { x: X(q.s), y: 64, width: Math.max(0.8, X(q.e) - X(q.s) - 0.6), height: 20, rx: 2, fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.8 }));
        if (X(q.e) - X(q.s) > 9) txt(g, (X(q.s) + X(q.e)) / 2, 77, String.fromCharCode(65 + i), { fill: COL.teal });
      });
      g.appendChild(mk('rect', { x: X(m.arr[0]), y: 110, width: Math.max(0, X(m.bs) - X(m.arr[0])), height: 12, fill: '#f1f3f6', stroke: COL.line, 'stroke-width': 0.6, 'stroke-dasharray': '2 2' }));
      if (X(m.bs) - X(m.arr[0]) > 50) txt(g, (X(m.arr[0]) + X(m.bs)) / 2, 119, 'waiting for the last frame', { 'font-size': 5.9, fill: COL.muted });
      g.appendChild(mk('rect', { x: X(m.bs), y: 104, width: X(m.be) - X(m.bs), height: 20, rx: 2, fill: COL.amberbg, stroke: COL.amber, 'stroke-width': 0.8 }));
      if (X(m.be) - X(m.bs) > 40) txt(g, (X(m.bs) + X(m.be)) / 2, 117, 'batch of ' + p.n, { fill: '#8a5a10' });
      // frame period marker
      g.appendChild(mk('line', { x1: X(m.T), y1: 16, x2: X(m.T), y2: 132, stroke: COL.red, 'stroke-width': 0.8, 'stroke-dasharray': '3 2' }));
      txt(g, X(m.T) + 3, 140, 'next frames (30 fps)', { 'text-anchor': 'start', fill: COL.red, 'font-size': 6.0 });
      for (let t = 0; t <= tmax; t += 10) {
        g.appendChild(mk('line', { x1: X(t), y1: 150, x2: X(t), y2: 153, stroke: COL.muted, 'stroke-width': 0.7 }));
        txt(g, X(t), 162, t + ' ms', { fill: COL.muted, 'font-size': 6.0 });
      }
      g.appendChild(mk('line', { x1: X0, y1: 150, x2: X1, y2: 150, stroke: COL.muted, 'stroke-width': 0.7 }));
      txt(g, 300, 180, 'worst latency: per camera ' + m.perWorst.toFixed(1) + ' ms, batch ' + m.batWorst.toFixed(1) +
        ' ms · GPU busy per frame period: ' + m.perBusy.toFixed(1) + ' vs ' + m.batBusy.toFixed(1) + ' ms', { 'font-size': 6.5 });
      const over = x => x > m.T ? ' (more than the 33.3 ms period: the GPU cannot keep up)' : '';
      $('cb-read').textContent =
        `One inference per camera: worst latency ${m.perWorst.toFixed(1)} ms, mean ${m.perMean.toFixed(1)} ms, GPU busy ${m.perBusy.toFixed(1)} ms per period${over(m.perBusy)}. ` +
        `One batch: worst ${m.batWorst.toFixed(1)} ms, mean ${m.batMean.toFixed(1)} ms, GPU busy ${m.batBusy.toFixed(1)} ms${over(m.batBusy)}. ` +
        (m.batWorst < m.perWorst ? 'Batching wins on latency here because the frames arrive close together.' :
          'Inferring each camera on arrival wins on latency here; the batch waits for the last frame.');
    }
    on(['cb-n', 'cb-skew', 'cb-a', 'cb-c'], draw); draw();
  })();
});
