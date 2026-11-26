/* Interactive figures of ch/mcu-firmware.html: Figure 5.3 two interrupts on a Cortex-M (preemption, tail-chaining,
   late arrival, pop pre-emption). Cycle counts are the Arm figures for Cortex-M3/M4/M7 with zero-wait-state memory:
   12 cycles entry, about 10 cycles exit, 6 cycles tail-chain. */
var IrqModels = (function () {
  const ENTRY = 12, EXIT = 10, CHAIN = 6;
  // p: { tA, dA, tB, dB, rel } rel: 'higher' | 'equal' | 'lower' (priority of B relative to A)
  function model(p) {
    const segs = [];              // {lane, a, b, kind, label}
    const tA = p.tA, dA = p.dA, tB = p.tB, dB = p.dB, higher = p.rel === 'higher';
    const aEntryEnd = tA + ENTRY;
    let what, bStart, end;
    segs.push({ lane: 'thread', a: 0, b: tA, kind: 'run', label: 'main' });
    if (tB < aEntryEnd && higher) {
      // late arrival: B uses the stacking already in progress, needs its own vector fetch
      bStart = Math.max(aEntryEnd, tB + CHAIN);
      segs.push({ lane: 'hw', a: tA, b: bStart, kind: 'wait', label: 'stacking' });
      segs.push({ lane: 'B', a: bStart, b: bStart + dB, kind: 'work', label: 'ISR B' });
      const aStart = bStart + dB + CHAIN;
      segs.push({ lane: 'hw', a: bStart + dB, b: aStart, kind: 'idle', label: 'chain' });
      segs.push({ lane: 'A', a: aStart, b: aStart + dA, kind: 'work', label: 'ISR A' });
      end = aStart + dA + EXIT;
      segs.push({ lane: 'hw', a: aStart + dA, b: end, kind: 'wait', label: 'unstack' });
      what = 'late arrival: B arrived during A’s stacking and runs first, without a second stacking; A follows by tail-chaining';
    } else if (tB < aEntryEnd + dA && higher && tB >= aEntryEnd) {
      // preemption: nested stacking
      segs.push({ lane: 'hw', a: tA, b: aEntryEnd, kind: 'wait', label: 'stacking' });
      segs.push({ lane: 'A', a: aEntryEnd, b: tB, kind: 'work', label: 'ISR A' });
      bStart = tB + ENTRY;
      segs.push({ lane: 'hw', a: tB, b: bStart, kind: 'wait', label: 'stack' });
      segs.push({ lane: 'B', a: bStart, b: bStart + dB, kind: 'work', label: 'ISR B' });
      const back = bStart + dB + EXIT;
      segs.push({ lane: 'hw', a: bStart + dB, b: back, kind: 'wait', label: 'unstack' });
      const rest = dA - (tB - aEntryEnd);
      segs.push({ lane: 'A', a: back, b: back + rest, kind: 'work', label: 'A cont.' });
      end = back + rest + EXIT;
      segs.push({ lane: 'hw', a: back + rest, b: end, kind: 'wait', label: 'unstack' });
      what = 'preemption: B has higher priority, so it interrupts A; a second frame is stacked on top of A’s';
    } else if (tB < aEntryEnd + dA) {
      // B pends until A ends, then tail-chains
      segs.push({ lane: 'hw', a: tA, b: aEntryEnd, kind: 'wait', label: 'stacking' });
      segs.push({ lane: 'A', a: aEntryEnd, b: aEntryEnd + dA, kind: 'work', label: 'ISR A' });
      segs.push({ lane: 'B', a: tB, b: aEntryEnd + dA, kind: 'idle', label: 'pending' });
      bStart = aEntryEnd + dA + CHAIN;
      segs.push({ lane: 'hw', a: aEntryEnd + dA, b: bStart, kind: 'idle', label: 'chain' });
      segs.push({ lane: 'B', a: bStart, b: bStart + dB, kind: 'work', label: 'ISR B' });
      end = bStart + dB + EXIT;
      segs.push({ lane: 'hw', a: bStart + dB, b: end, kind: 'wait', label: 'unstack' });
      what = (higher ? '' : 'B does not have higher priority, so it stays pending; ') +
        'tail-chaining: B starts 6 cycles after A ends, with no unstack and restack in between';
    } else if (tB < aEntryEnd + dA + EXIT) {
      // pop pre-emption: unstacking abandoned
      const aEnd = aEntryEnd + dA;
      segs.push({ lane: 'hw', a: tA, b: aEntryEnd, kind: 'wait', label: 'stacking' });
      segs.push({ lane: 'A', a: aEntryEnd, b: aEnd, kind: 'work', label: 'ISR A' });
      segs.push({ lane: 'hw', a: aEnd, b: tB, kind: 'wait', label: 'unstk' });
      bStart = tB + CHAIN;
      segs.push({ lane: 'hw', a: tB, b: bStart, kind: 'idle', label: '' });
      segs.push({ lane: 'B', a: bStart, b: bStart + dB, kind: 'work', label: 'ISR B' });
      end = bStart + dB + EXIT;
      segs.push({ lane: 'hw', a: bStart + dB, b: end, kind: 'wait', label: 'unstack' });
      what = 'pop pre-emption: B arrived while A’s frame was being unstacked; the core abandons the unstacking and goes straight to B';
    } else {
      const aEnd = aEntryEnd + dA + EXIT;
      segs.push({ lane: 'hw', a: tA, b: aEntryEnd, kind: 'wait', label: 'stacking' });
      segs.push({ lane: 'A', a: aEntryEnd, b: aEntryEnd + dA, kind: 'work', label: 'ISR A' });
      segs.push({ lane: 'hw', a: aEntryEnd + dA, b: aEnd, kind: 'wait', label: 'unstack' });
      segs.push({ lane: 'thread', a: aEnd, b: tB, kind: 'run', label: '' });
      bStart = tB + ENTRY;
      segs.push({ lane: 'hw', a: tB, b: bStart, kind: 'wait', label: 'stacking' });
      segs.push({ lane: 'B', a: bStart, b: bStart + dB, kind: 'work', label: 'ISR B' });
      end = bStart + dB + EXIT;
      segs.push({ lane: 'hw', a: bStart + dB, b: end, kind: 'wait', label: 'unstack' });
      what = 'independent: A had fully returned, so B pays a normal 12-cycle entry';
    }
    segs.push({ lane: 'thread', a: end, b: end + 12, kind: 'run', label: '' });
    return { segs, latencyB: bStart - tB, what, end };
  }
  return { model, ENTRY, EXIT, CHAIN };
})();
if (typeof module !== 'undefined') module.exports = IrqModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif';
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e' };
  const FILL = { run: ['#e3f1f1', '#0f8b8d'], work: ['#fbeedd', '#d48a1e'], wait: ['#e8edf4', '#1f3a5f'], idle: ['#f3f4f6', '#9aa4b2'] };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {
    const g = $('irq-dyn'); if (!g) return;
    const LANES = [['thread', 'Thread (main)'], ['A', 'ISR A (CAN, prio 0xA0)'], ['B', 'ISR B (data-ready)'], ['hw', 'Core hardware']];
    const X0 = 118, X1 = 588, T1 = 220, Y0 = 18, LH = 26;
    const X = t => X0 + (Math.min(t, T1) / T1) * (X1 - X0);
    function draw() {
      const tB = +$('irq-tb').value, dA = +$('irq-da').value, rel = $('irq-rel').value;
      out('irq-tb', 'cycle ' + tB); out('irq-da', dA + ' cycles');
      const m = IrqModels.model({ tA: 20, dA, tB, dB: 30, rel });
      clear(g);
      LANES.forEach(([k, lab], i) => {
        const y = Y0 + i * LH;
        txt(g, X0 - 6, y + 12, lab, { 'text-anchor': 'end', fill: COL.muted });
        g.appendChild(mk('line', { x1: X0, y1: y + 18, x2: X1, y2: y + 18, stroke: COL.line, 'stroke-width': 0.5 }));
      });
      m.segs.forEach(s => {
        const i = LANES.findIndex(l => l[0] === s.lane), y = Y0 + i * LH + 2;
        const a = X(s.a), b = X(s.b); if (b - a < 0.5) return;
        const f = FILL[s.kind];
        g.appendChild(mk('rect', { x: a, y, width: b - a, height: 16, rx: 2, fill: f[0], stroke: f[1], 'stroke-width': 0.8 }));
        if (s.label && b - a > s.label.length * 3.2) txt(g, (a + b) / 2, y + 11, s.label, { 'font-size': 6 });
      });
      const ya = Y0 + 4 * LH + 8;
      [[20, 'A arrives', COL.ink], [tB, 'B arrives', COL.red]].forEach(([t, l, c], k) => {
        g.appendChild(mk('line', { x1: X(t), y1: Y0, x2: X(t), y2: ya - 4 + k * 0, stroke: c, 'stroke-width': 0.9, 'stroke-dasharray': '2 2' }));
        txt(g, X(t), ya + 4 + k * 9, l, { fill: c, 'font-size': 6 });
      });
      for (let t = 0; t <= T1; t += 20) {
        txt(g, X(t), ya + 24, String(t), { fill: COL.muted, 'font-size': 5.8 });
      }
      txt(g, X1, ya + 33, 'cycles', { fill: COL.muted, 'font-size': 5.8, 'text-anchor': 'end' });
      $('irq-read').textContent = `B waits ${m.latencyB} cycles from its request to its first instruction ` +
        `(${(m.latencyB / 0.3).toFixed(0)} ns at 300 MHz). ${m.what.charAt(0).toUpperCase() + m.what.slice(1)}.`;
    }
    on(['irq-tb', 'irq-da', 'irq-rel'], draw); draw();
  })();
});
