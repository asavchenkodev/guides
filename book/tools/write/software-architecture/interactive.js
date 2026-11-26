/* Interactive figures of ch/software-architecture.html:
   Figure 8.2 event-triggered, time-triggered and LET chains; Figure 9.2 retry amplification;
   Figure 11.1 glass-to-glass latency budget of the rear view.
   The models are plain functions so that experiments/check_interactive.js can run them in node and check the numbers
   quoted in the text. */
var ArchModels = (function () {
  function rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }

  /* ---------------------------------------------------------------- Figure 8.2: triggering a two-stage chain */
  // Stage A: perception on the SoC, started by each camera frame (30 fps), execution time uniform in [aMin, aMax].
  // Transport A -> B over SPI/Ethernet: 1 ms. Stage B: fusion/arbitration task on the MCU, execution 1..2 ms.
  // mode 'event': B starts when A's result arrives. 'time': B runs every pB ms and reads the newest result.
  // 'let': logical execution time; A publishes exactly one frame period after the frame, B reads at the start of
  // its period and publishes at its end, so timing no longer depends on execution times.
  function trigger(p) {
    const r = rng(p.seed || 11);
    const T = 1000 / 30, n = p.frames || 3000, tr = 1.0;
    const pB = p.pB, lat = [];
    let bFree = 0;
    for (let k = 0; k < n; k++) {
      const t0 = k * T;
      const a = p.aMin + (p.aMax - p.aMin) * r();
      const b = 1 + r();
      let out;
      if (p.mode === 'event') {
        const arr = t0 + a + tr;
        const st = Math.max(arr, bFree);
        out = st + b;
        bFree = out;
      } else if (p.mode === 'time') {
        const arr = t0 + a + tr;
        const st = Math.ceil(arr / pB - 1e-9) * pB;      // first B period start at or after arrival
        out = st + b;
      } else {
        const pub = t0 + T;                                 // A's LET: output visible at the end of its period
        const st = Math.ceil(pub / pB - 1e-6) * pB;         // B reads at a period start (writes before reads)
        out = st + pB;                                      // B's LET: output visible at the end of its period
      }
      lat.push(out - t0);
    }
    const s = lat.slice().sort((x, y) => x - y);
    const q = f => s[Math.min(s.length - 1, Math.floor(f * s.length))];
    const mean = lat.reduce((x, y) => x + y, 0) / lat.length;
    return { lat, min: s[0], max: s[s.length - 1], mean, p50: q(0.5), p99: q(0.99), jitter: s[s.length - 1] - s[0] };
  }

  /* ---------------------------------------------------------------- Figure 9.2: retry amplification */
  // A call chain of `layers` services; the lowest one fails each attempt with probability pf (independent, which is
  // the optimistic case: under overload failures are correlated and pf approaches 1). Each layer makes up to
  // `attempts` attempts per call. Options: retry only at the lowest layer; a retry budget of 10 % (at most 0.1 extra
  // attempts per call on average, the per-client retry budget described in Google's SRE book).
  function retry(p) {
    const L = p.layers, out = [];
    let q = p.pf, e = 1;
    for (let i = 0; i < L; i++) {             // i = 0 is the layer that calls the bottom service
      const A = (p.onlyLowest && i > 0) ? 1 : p.attempts;
      let eL, qN;
      if (p.budget && A > 1) {
        const share = Math.min(q, 0.1);       // retries allowed per call
        eL = 1 + share;
        qN = q - share * (1 - q);
      } else if (q >= 1) {
        eL = A; qN = 1;
      } else {
        eL = (1 - Math.pow(q, A)) / (1 - q); qN = Math.pow(q, A);
      }
      e *= eL;
      q = qN;
      out.push({ attempts: A, perCall: eL, cumulative: e, failAfter: q });
    }
    // worst case time until the top gives up, every attempt waiting a timeout of tMs, no shared deadline
    let tw = p.tMs;
    for (let i = 0; i < L; i++) tw *= out[i].attempts;
    const tCap = p.deadline ? Math.min(tw, p.deadlineMs) : tw;
    return { layers: out, load: e, fail: q, worstMs: tCap, worstNoDeadlineMs: tw };
  }

  /* ---------------------------------------------------------------- Figure 11.1: glass-to-glass latency budget */
  // Each stage has [best, typical, worst] in ms. The defaults are the first design discussed in Section 11.2.
  function latency(p) {
    const FR = 1000 / 30, VS = 1000 / 60, E = p.exposure;
    const S = [];
    S.push({ id: 'exp', name: 'Exposure, counted from mid-exposure', v: [E / 2, E / 2, E / 2], k: 'sensor' });
    S.push({ id: 'ro', name: 'Sensor readout to the last line', v: [22, 22, 22], k: 'sensor' });
    S.push({ id: 'cap', name: 'Serializer link, CSI-2 capture, frame-done IRQ', v: [1, 1.5, 2], k: 'sensor' });
    S.push(p.isp === 'inline'
      ? { id: 'isp', name: 'ISP inline (streaming, line delay)', v: [0.5, 0.8, 1], k: 'proc' }
      : { id: 'isp', name: 'ISP memory to memory', v: [5, 6, 8], k: 'proc' });
    S.push(p.render === 'arrival'
      ? { id: 'rw', name: 'Wait: render starts when the synchronised frames arrive', v: [0, 1, 2], k: 'wait' }
      : { id: 'rw', name: 'Wait: free-running 30 Hz render timer', v: [0, FR / 2, FR], k: 'wait' });
    S.push({ id: 'gpu', name: 'GPU: stitch, 3D car, overlays', v: [6, 8, 12], k: 'proc' });
    S.push({ id: 'vs', name: 'Wait for vsync (60 Hz)', v: [0, VS / 2, VS], k: 'wait' });
    if (p.path === 'headunit')
      S.push({ id: 'hu', name: 'Video link to the head unit, its compositor frame', v: [VS, VS * 1.5, 2 * VS], k: 'wait' });
    S.push({ id: 'scan', name: 'Scan-out to mid-screen', v: [VS / 2, VS / 2, VS / 2], k: 'disp' });
    S.push({ id: 'panel', name: 'Panel response (LCD)', v: [5, 8, 10], k: 'disp' });
    const tot = [0, 1, 2].map(i => S.reduce((a, s) => a + s.v[i], 0));
    const waits = S.filter(s => s.k === 'wait').reduce((a, s) => a + s.v[2], 0);
    return { stages: S, best: tot[0], typ: tot[1], worst: tot[2], waits, budget: p.budget || 100 };
  }

  return { trigger, retry, latency };
})();
if (typeof module !== 'undefined') module.exports = ArchModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (t != null) n.textContent = t; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', teal: '#0f8b8d', tealD: '#0b6466', tealBg: '#e9f5f5',
                red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', greenBg: '#f1f6ee', amber: '#d48a1e', amberD: '#9a5c08',
                amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 1.5 }, o || {})));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const val = id => { const e = $(id); return e ? (e.type === 'checkbox' ? e.checked : e.value) : null; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const ms = v => v.toFixed(1) + ' ms';

  /* ---------------------------------------------------------------- Figure 8.2 */
  (() => {
    const g = $('trig-dyn');
    if (!g) return;
    const PB = [5, 1000 / 120, 10, 1000 / 60];
    const PBL = ['5 ms', '8.33 ms (frame / 4)', '10 ms', '16.7 ms (frame / 2)'];
    const MODES = [['event', 'Event-triggered', COL.teal, COL.tealBg], ['time', 'Time-triggered, sampling', COL.amber, COL.amberBg],
                   ['let', 'Logical execution time', COL.violet, COL.violetBg]];
    function draw() {
      const aMax = +val('trig-amax'), pB = PB[+val('trig-pb')];
      out('trig-amax', aMax + ' ms');
      out('trig-pb', PBL[+val('trig-pb')]);
      clear(g);
      const x0 = 120, x1 = 590, LMAX = 80, X = t => x0 + Math.min(t, LMAX) / LMAX * (x1 - x0);
      const rows = MODES.map(([m]) => ArchModels.trigger({ mode: m, aMin: 12, aMax, pB }));
      txt(g, x0, 10, 'End-to-end latency from frame to MCU output, 3000 frames (bars: histogram, whisker: min to max)',
        { 'font-size': 6.2, fill: COL.muted });
      rows.forEach((r, i) => {
        const [, name, col, bg] = MODES[i], y = 20 + i * 40;
        txt(g, x0 - 8, y + 14, name, { 'text-anchor': 'end', 'font-weight': 700, 'font-size': 6.6, fill: col });
        txt(g, x0 - 8, y + 23, 'jitter ' + ms(r.jitter), { 'text-anchor': 'end', 'font-size': 6, fill: COL.muted });
        const bins = new Array(160).fill(0), bw = LMAX / 160;
        r.lat.forEach(v => { bins[Math.min(159, Math.floor(v / bw))]++; });
        const mx = Math.max(...bins);
        bins.forEach((c, b) => { if (c) rect(g, X(b * bw), y + 28 - 24 * c / mx, (x1 - x0) / 160, 24 * c / mx, { fill: bg, stroke: col, 'stroke-width': 0.4, rx: 0 }); });
        line(g, X(r.min), y + 32, X(r.max), y + 32, { stroke: col, 'stroke-width': 1.2 });
        line(g, X(r.min), y + 29.5, X(r.min), y + 34.5, { stroke: col, 'stroke-width': 1.2 });
        line(g, X(r.max), y + 29.5, X(r.max), y + 34.5, { stroke: col, 'stroke-width': 1.2 });
        txt(g, X(r.max) + 4, y + 34, ms(r.min) + ' … ' + ms(r.max) + ', mean ' + ms(r.mean), { 'font-size': 5.8, fill: col });
      });
      const yb = 20 + 3 * 40 + 2;
      line(g, x0, yb, x1, yb);
      for (let t = 0; t <= LMAX; t += 10) {
        line(g, X(t), yb - 2, X(t), yb + 2);
        txt(g, X(t), yb + 9, t + ' ms', { 'text-anchor': 'middle', 'font-size': 5.6, fill: COL.muted });
      }
      const [e, t, l] = rows;
      $('trig-read').innerHTML = '<b>Event-triggered</b> is fastest (mean ' + ms(e.mean) + ') but passes on all of A\'s variation: jitter ' +
        ms(e.jitter) + '. <b>Sampling</b> adds up to one MCU period of waiting: mean ' + ms(t.mean) + ', jitter ' + ms(t.jitter) +
        '. <b>LET</b> is slowest (mean ' + ms(l.mean) + ') but its jitter of ' + ms(l.jitter) +
        ' depends only on how the two periods line up, not on execution times.';
    }
    on(['trig-amax', 'trig-pb'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 9.2 */
  (() => {
    const g = $('retry-dyn');
    if (!g) return;
    function draw() {
      const p = { layers: +val('rt-layers'), attempts: +val('rt-att'), pf: +val('rt-pf') / 100, onlyLowest: val('rt-low'),
                  budget: val('rt-budget'), tMs: 200, deadline: false };
      out('rt-layers', p.layers);
      out('rt-att', p.attempts + (p.attempts === 1 ? ' (no retry)' : ''));
      out('rt-pf', Math.round(p.pf * 100) + ' %');
      const r = ArchModels.retry(p);
      clear(g);
      const x0 = 150, x1 = 560, LOGMAX = Math.log10(256), X = v => x0 + Math.log10(Math.max(1, v)) / LOGMAX * (x1 - x0);
      txt(g, x0, 10, 'Calls arriving at each level per request from the top (log scale)', { 'font-size': 6.2, fill: COL.muted });
      const names = ['HMI app (top)'];
      for (let i = p.layers - 1; i >= 1; i--) names.push('service ' + i);
      names.push('bottom service');
      // lv[k]: calls arriving at level k from one top request; top = 1
      const lv = [1];
      let c = 1;
      for (let i = p.layers - 1; i >= 0; i--) { c *= r.layers[i].perCall; lv.push(c); }
      names.forEach((n, k) => {
        const y = 18 + k * 18, v = lv[k], bad = v > 3;
        txt(g, x0 - 8, y + 9, n, { 'text-anchor': 'end', 'font-size': 6.4, 'font-weight': k === names.length - 1 ? 700 : 400 });
        rect(g, x0, y, Math.max(2, X(v) - x0), 12, { fill: bad ? COL.redBg : COL.tealBg, stroke: bad ? COL.red : COL.teal, 'stroke-width': 0.8 });
        txt(g, Math.max(x0 + 2, X(v)) + 4, y + 8.6, '× ' + (v < 10 ? v.toFixed(2) : v.toFixed(0)), { 'font-size': 6.2, fill: bad ? COL.red : COL.tealD, 'font-weight': 700 });
      });
      const yb = 18 + names.length * 18 + 2;
      line(g, x0, yb, x1, yb);
      [1, 2, 4, 8, 16, 32, 64, 128, 256].forEach(v => {
        line(g, X(v), yb - 2, X(v), yb + 2);
        txt(g, X(v), yb + 9, '×' + v, { 'text-anchor': 'middle', 'font-size': 5.6, fill: COL.muted });
      });
      const okFail = (r.fail * 100);
      $('retry-read').innerHTML = '<b>Load on the bottom service: × ' + r.load.toFixed(r.load < 10 ? 2 : 0) + '</b> per top request. ' +
        'Probability that the top request still fails: <b>' + (okFail < 0.01 ? '&lt; 0.01' : okFail.toFixed(okFail < 1 ? 2 : 0)) + ' %</b> ' +
        '(assuming independent failures). Worst-case time before the top gives up, with a 200 ms timeout per attempt and no shared deadline: <b>' +
        (r.worstMs >= 1000 ? (r.worstMs / 1000).toFixed(1) + ' s' : r.worstMs + ' ms') + '</b>.';
    }
    on(['rt-layers', 'rt-att', 'rt-pf', 'rt-low', 'rt-budget'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 11.1 */
  (() => {
    const g = $('lat-dyn');
    if (!g) return;
    const KC = { sensor: [COL.navyBg, COL.ink], proc: [COL.tealBg, COL.teal], wait: [COL.amberBg, COL.amber], disp: [COL.violetBg, COL.violet] };
    function draw() {
      const p = { exposure: +val('lat-exp'), isp: val('lat-isp'), render: val('lat-render'), path: val('lat-path'), budget: 100 };
      out('lat-exp', p.exposure + ' ms');
      const r = ArchModels.latency(p);
      clear(g);
      const x0 = 70, x1 = 588, TMAX = 180, X = t => x0 + t / TMAX * (x1 - x0);
      [['typical', 1, 16], ['worst case', 2, 46]].forEach(([lab, i, y]) => {
        txt(g, x0 - 6, y + 12, lab, { 'text-anchor': 'end', 'font-weight': 700, 'font-size': 6.6 });
        let x = 0;
        r.stages.forEach(s => {
          const v = s.v[i], [f, st] = KC[s.k];
          rect(g, X(x), y, X(x + v) - X(x), 18, { fill: f, stroke: st, 'stroke-width': 0.6, rx: 0 });
          if (X(x + v) - X(x) > 18) txt(g, (X(x) + X(x + v)) / 2, y + 11.5, v.toFixed(v < 10 ? 1 : 0), { 'text-anchor': 'middle', 'font-size': 5.6, fill: st });
          x += v;
        });
        const tot = i === 1 ? r.typ : r.worst, bad = tot > r.budget;
        txt(g, X(tot) + 4, y + 12, ms(tot), { 'font-size': 6.6, 'font-weight': 700, fill: bad ? COL.red : COL.greenD });
      });
      line(g, X(r.budget), 8, X(r.budget), 70, { stroke: COL.red, 'stroke-dasharray': '3 2', 'stroke-width': 1 });
      txt(g, X(r.budget) + 3, 10, 'target 100 ms', { 'font-size': 5.8, fill: COL.red, 'font-weight': 700 });
      const yb = 72;
      line(g, x0, yb, x1, yb);
      for (let t = 0; t <= TMAX; t += 20) {
        line(g, X(t), yb - 2, X(t), yb + 2);
        txt(g, X(t), yb + 9, t + ' ms', { 'text-anchor': 'middle', 'font-size': 5.6, fill: COL.muted });
      }
      let lx = x0;
      [['sensor', 'sensor and link'], ['proc', 'processing'], ['wait', 'waiting for a clock edge'], ['disp', 'display']].forEach(([k, n]) => {
        const [f, st] = KC[k];
        rect(g, lx, 88, 9, 7, { fill: f, stroke: st, 'stroke-width': 0.6, rx: 0 });
        txt(g, lx + 12, 94, n, { 'font-size': 6, fill: COL.muted });
        lx += 18 + n.length * 3.3;
      });
      const rows = r.stages.map(s => '<tr><th scope="row">' + s.name + '</th><td>' + s.v[1].toFixed(1) + '</td><td>' + s.v[2].toFixed(1) + '</td></tr>').join('');
      $('lat-table').innerHTML = '<thead><tr><th>Stage</th><th>Typical (ms)</th><th>Worst (ms)</th></tr></thead><tbody>' + rows +
        '<tr><th scope="row"><b>Total</b></th><td><b>' + r.typ.toFixed(1) + '</b></td><td><b>' + r.worst.toFixed(1) + '</b></td></tr></tbody>';
      const bad = r.worst > r.budget;
      $('lat-read').innerHTML = '<b>Worst case ' + ms(r.worst) + '</b> ' + (bad ? '<b style="color:#c4473a">misses the 100 ms target by ' + ms(r.worst - r.budget) + '</b>' :
        '<b style="color:#2f6e37">meets the 100 ms target with ' + ms(r.budget - r.worst) + ' margin</b>') +
        '. Waiting for clock edges (render tick, vsync' + (p.path === 'headunit' ? ', head unit' : '') + ') accounts for ' + ms(r.waits) +
        ' of it; the GPU work itself is 12 ms.';
    }
    on(['lat-exp', 'lat-isp', 'lat-render', 'lat-path'], draw);
    draw();
  })();
});
