/* Interactive figures of ch/programming-languages.html: Figure 3.6 GC heap sawtooth (GOGC, live heap, allocation rate). */
var PlModels = (function () {
  // First-order model of a Go-style pacer: the next GC starts when the heap reaches live * (1 + GOGC/100).
  // markMBps: live heap the collector scans per second per core. 7600 is calibrated on experiments/gc
  // (GOGC=100, 60 MB live, 3.56 GB/s allocation -> 11.7 % of 4 cores); pointer-rich heaps scan slower.
  function gc(p) {
    const markMBps = p.markMBps || 7600;
    const headroom = p.live * p.gogc / 100;          // garbage allowed between two cycles (MB)
    const peak = p.live + headroom;                   // heap just before a cycle (MB)
    const cyclesPerSec = p.rate / headroom;
    const cores = cyclesPerSec * p.live / markMBps;   // = rate * 100 / (gogc * markMBps): live heap cancels
    return { headroom, peak, cyclesPerSec, cores, period: 1000 / cyclesPerSec };
  }
  return { gc };
})();
if (typeof module !== 'undefined') module.exports = PlModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealbg: '#e9f5f5', red: '#c4473a', amber: '#d48a1e' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const GOGC = [25, 50, 100, 200, 400, 800];
  const LIVE = [16, 32, 64, 128, 256, 512, 1024];
  const RATE = [50, 100, 250, 500, 1000, 2000, 4000];
  const mb = v => v >= 1000 ? (v / 1024).toFixed(1) + ' GB' : Math.round(v) + ' MB';

  (() => {                                          // Figure 3.6
    const g = $('gc-dyn'); if (!g) return;
    function draw() {
      const gogc = GOGC[+$('gc-gogc').value], live = LIVE[+$('gc-live').value], rate = RATE[+$('gc-rate').value];
      out('gc-gogc', String(gogc)); out('gc-live', mb(live)); out('gc-rate', mb(rate) + '/s');
      const m = PlModels.gc({ gogc, live, rate });
      clear(g);
      const x0 = 60, x1 = 520, y0 = 18, y1 = 170;
      const top = m.peak * 1.18;
      const X = t => x0 + (t / 1000) * (x1 - x0), Y = v => y1 - (v / top) * (y1 - y0);
      g.appendChild(mk('line', { x1: x0, y1: y1, x2: x1, y2: y1, stroke: COL.line, 'stroke-width': 0.8 }));
      g.appendChild(mk('line', { x1: x0, y1: y0, x2: x0, y2: y1, stroke: COL.line, 'stroke-width': 0.8 }));
      for (let t = 0; t <= 1000; t += 250) txt(g, X(t), y1 + 10, t + ' ms', { fill: COL.muted, 'font-size': 5.9 });
      txt(g, x0 - 4, Y(0) + 2, '0', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.9 });
      txt(g, 18, (y0 + y1) / 2, 'heap', { fill: COL.muted, 'font-size': 6, transform: `rotate(-90 18 ${(y0 + y1) / 2})` });
      if (m.cyclesPerSec <= 160) {
        const pts = []; let t = 0;
        pts.push(X(0) + ',' + Y(live));
        while (t < 1000) {
          const tn = Math.min(1000, t + m.period);
          const v = live + (m.peak - live) * (tn - t) / m.period;
          pts.push(X(tn) + ',' + Y(v));
          if (tn < 1000) pts.push(X(tn) + ',' + Y(live));
          t = tn;
        }
        g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.1 }));
      } else {
        g.appendChild(mk('rect', { x: x0, y: Y(m.peak), width: x1 - x0, height: Y(live) - Y(m.peak), fill: COL.tealbg, stroke: COL.teal, 'stroke-width': 0.8 }));
        txt(g, (x0 + x1) / 2, (Y(m.peak) + Y(live)) / 2 + 2, Math.round(m.cyclesPerSec) + ' cycles per second: too many teeth to draw', { fill: COL.teal });
      }
      g.appendChild(mk('line', { x1: x0, y1: Y(m.peak), x2: x1, y2: Y(m.peak), stroke: COL.red, 'stroke-width': 0.9, 'stroke-dasharray': '4 3' }));
      g.appendChild(mk('line', { x1: x0, y1: Y(live), x2: x1, y2: Y(live), stroke: COL.amber, 'stroke-width': 0.9, 'stroke-dasharray': '4 3' }));
      txt(g, x1 + 2, Y(m.peak) + 2, 'GC target ' + mb(m.peak), { 'text-anchor': 'start', fill: COL.red, 'font-size': 5.8 });
      txt(g, x1 + 2, Y(live) - 4, 'live data', { 'text-anchor': 'start', fill: COL.amber, 'font-size': 5.8 });
      txt(g, x1 + 2, Y(live) + 4, mb(live), { 'text-anchor': 'start', fill: COL.amber, 'font-size': 5.8 });
      txt(g, (x0 + x1) / 2, 196, 'one second of a running service; each drop is one GC cycle freeing the garbage', { fill: COL.muted, 'font-size': 6 });
      const pct4 = Math.min(100, m.cores / 4 * 100);
      $('gc-read').innerHTML = `The heap peaks at <b>${mb(m.peak)}</b> (${mb(live)} live + ${mb(m.headroom)} headroom). ` +
        `The collector runs <b>${m.cyclesPerSec < 10 ? m.cyclesPerSec.toFixed(1) : Math.round(m.cyclesPerSec)} times per second</b> and needs about ` +
        `<b>${m.cores.toFixed(2)} CPU cores</b> (${pct4.toFixed(1)} % of a 4-core machine). Doubling GOGC halves the GC CPU and adds ${mb(live * gogc / 100)} of memory; ` +
        `changing the live heap alone moves memory, not CPU.`;
    }
    on(['gc-gogc', 'gc-live', 'gc-rate'], draw); draw();
  })();
});
