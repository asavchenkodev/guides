/* Interactive figures of ch/networking-security.html:
   Figure 3.4 congestion-control model (Reno, CUBIC, BBR) on a 20 Mbit/s bottleneck;
   Figure 4.2 head-of-line blocking: one TCP byte stream versus independent QUIC streams. */
var NetModels = (function () {
  function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  const MSS = 1448, RATE = 20e6 / 8 / MSS;                  // bottleneck in segments per second

  /* Fluid, per-round model. p: random loss probability per segment; rtt in ms; buf in BDP multiples. */
  function cc(p) {
    const base = p.rtt / 1000, bdp = RATE * base, buf = Math.max(1, p.buf * bdp), r = rng(7);
    const T = 30, trace = [];
    let t = 0, w = 10, ss = true, wmax = 0, epoch = 0, west = 0, losses = 0, sent = 0, good = 0, rttSum = 0, rounds = 0;
    let bw = 0, bwHist = [], phase = 0, mode = 'startup', plateau = 0, lastProbe = 0;
    while (t < T) {
      let inflight, rtt, lossEvent = false, delivered;
      if (p.algo === 'bbr') {
        const gains = [1.25, 0.75, 1, 1, 1, 1, 1, 1];
        let gain = mode === 'startup' ? 2.885 : mode === 'drain' ? 0.35 : gains[phase % 8];
        const est = bw > 0 ? bw : 10 / base;
        let pacing = gain * est;
        let cwnd = mode === 'probertt' ? 4 : Math.max(4, 2 * est * base * (mode === 'startup' ? 1.45 : 1));
        inflight = Math.min(cwnd, pacing * base + 1);
        const queue = Math.max(0, inflight - bdp);
        const dropped = Math.max(0, queue - buf);
        inflight -= dropped;
        rtt = base + Math.max(0, inflight - bdp) / RATE;
        delivered = Math.min(inflight / rtt, RATE);
        bwHist.push(delivered); if (bwHist.length > 10) bwHist.shift();
        const nb = Math.max(...bwHist);
        if (mode === 'startup') { if (nb < bw * 1.25) { if (++plateau >= 3) mode = 'drain'; } else plateau = 0; }
        else if (mode === 'drain') { if (inflight <= bdp * 1.05) mode = 'probebw'; }
        else if (mode === 'probertt') { if (t - lastProbe > 0.2) { mode = 'probebw'; lastProbe = t; } }
        else { phase++; if (t - lastProbe > 10) { mode = 'probertt'; lastProbe = t; } }
        bw = nb;
        const lost = delivered * rtt * p.loss + dropped;
        losses += lost > 0.5 ? 1 : 0;
        good += delivered * rtt * (1 - p.loss);
        trace.push([t, inflight]);
      } else {
        inflight = w;
        rtt = base + Math.max(0, w - bdp) / RATE;
        if (w > bdp + buf) lossEvent = true;                         // tail drop at the bottleneck
        if (r() < 1 - Math.pow(1 - p.loss, w)) lossEvent = true;     // at least one random loss this round
        delivered = Math.min(w / rtt, RATE);
        good += Math.min(w, (bdp + buf)) * (1 - p.loss) * Math.min(1, RATE * rtt / Math.max(w, 1));
        trace.push([t, w]);
        if (lossEvent) {
          losses++; ss = false;
          if (p.algo === 'reno') w = Math.max(2, w / 2);
          else { wmax = w; w = Math.max(2, w * 0.7); epoch = t + rtt; west = w; }
        } else if (ss) w *= 2;
        else if (p.algo === 'reno') w += 1;
        else {
          const K = Math.cbrt(wmax * 0.3 / 0.4), dt = t + rtt - epoch;
          const wc = 0.4 * Math.pow(dt - K, 3) + wmax;
          west += 0.53;                                                // Reno-friendly region
          w = Math.max(wc, west, 2);
        }
      }
      sent += inflight; rttSum += rtt; rounds++; t += rtt;
    }
    return { trace, bdp, buf, mbps: good * MSS * 8 / T / 1e6, avgRtt: 1000 * rttSum / rounds, losses,
             mathis: p.loss > 0 ? MSS * 8 / base * 1.22 / Math.sqrt(p.loss) / 1e6 : Infinity };
  }

  /* Head-of-line blocking. n streams of 20 packets sent round-robin, one packet per ms; a lost packet is
     retransmitted and arrives one RTT late. TCP hands bytes to the application in global order, QUIC per stream. */
  function holRun(n, loss, rtt, r) {
    const m = 20, one = rtt / 2, pk = [];
    for (let i = 0; i < n * m; i++) {
      const lost = r() < loss;
      pk.push({ s: i % n, sent: i, arr: i + one + (lost ? rtt : 0), lost });
    }
    let lastAll = 0; const lastS = new Array(n).fill(0);
    for (const q of pk) {
      lastAll = Math.max(lastAll, q.arr); lastS[q.s] = Math.max(lastS[q.s], q.arr);
      q.tcp = lastAll; q.quic = lastS[q.s];
    }
    return pk;
  }
  function hol(p) {
    const r = rng(11), runs = 400;
    let nOk = 0, wT = 0, wQ = 0, dT = 0, dQ = 0, lost = 0;
    for (let k = 0; k < runs; k++) for (const q of holRun(p.streams, p.loss, p.rtt, r)) {
      if (q.lost) { lost++; continue; }
      nOk++;
      if (q.tcp > q.arr) { dT++; wT += q.tcp - q.arr; }
      if (q.quic > q.arr) { dQ++; wQ += q.quic - q.arr; }
    }
    return { example: holRun(p.streams, p.loss, p.rtt, rng(5)), fracT: dT / nOk, fracQ: dQ / nOk,
             waitT: wT / nOk, waitQ: wQ / nOk, lostPerRun: lost / runs };
  }
  return { cc, hol };
})();
if (typeof module !== 'undefined') module.exports = NetModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3f8f4f', violet: '#6b5ca5' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const line = (g, x1, y1, x2, y2, c, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: c, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 3.4
    const g = $('cc-dyn'); if (!g) return;
    const LOSS = [0, 0.0001, 0.001, 0.005, 0.01, 0.02, 0.05];
    function draw() {
      const algo = $('cc-algo').value, loss = LOSS[+$('cc-loss').value], rtt = +$('cc-rtt').value, buf = +$('cc-buf').value;
      out('cc-loss', (loss * 100).toFixed(loss < 0.001 && loss > 0 ? 2 : 1) + ' %'); out('cc-rtt', rtt + ' ms'); out('cc-buf', buf + ' × BDP');
      const m = NetModels.cc({ algo, loss, rtt, buf });
      clear(g);
      const x0 = 50, x1 = 585, y0 = 160, y1 = 16;
      const top = Math.max(m.bdp + m.buf, ...m.trace.map(p => p[1])) * 1.08;
      const X = t => x0 + (x1 - x0) * t / 30, Y = v => y0 - (y0 - y1) * Math.min(v, top) / top;
      line(g, x0, y0, x1, y0, COL.muted); line(g, x0, y0, x0, y1, COL.muted);
      for (let t = 0; t <= 30; t += 5) { line(g, X(t), y0, X(t), y0 + 3, COL.muted); txt(g, X(t), y0 + 11, String(t)); }
      txt(g, x1, y0 + 22, 'time (s)', { 'text-anchor': 'end', fill: COL.muted });
      txt(g, 8, 12, 'segments in flight', { 'text-anchor': 'start', fill: COL.muted });
      for (const [v, c, lab] of [[m.bdp, COL.green, 'BDP ' + Math.round(m.bdp)], [m.bdp + m.buf, COL.red, 'BDP + buffer ' + Math.round(m.bdp + m.buf)]]) {
        line(g, x0, Y(v), x1, Y(v), c, { 'stroke-dasharray': '4 3' }); txt(g, x0 - 3, Y(v) + 2, lab, { 'text-anchor': 'end', fill: c, 'font-size': 5.6 });
      }
      g.appendChild(mk('polyline', { points: m.trace.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' '), fill: 'none', stroke: COL.teal, 'stroke-width': 1.1 }));
      const name = { reno: 'Reno', cubic: 'CUBIC', bbr: 'BBR v1' }[algo];
      $('cc-read').innerHTML = `<b>${name}</b>: goodput <b>${m.mbps.toFixed(1)} Mbit/s</b> of 20, average RTT <b>${m.avgRtt.toFixed(0)} ms</b> (base ${rtt}), ${m.losses} loss rounds in 30 s.` +
        (loss > 0 && algo !== 'bbr' ? ` Mathis estimate for Reno: ${Math.min(20, m.mathis).toFixed(1)} Mbit/s.` : '') +
        (algo === 'bbr' && loss > 0 ? ' BBR v1 does not treat random loss as congestion, so it keeps the rate (and retransmits more).' : '');
    }
    on(['cc-algo', 'cc-loss', 'cc-rtt', 'cc-buf'], draw); draw();
  })();

  (() => {                                          // Figure 4.2
    const g = $('hol-dyn'); if (!g) return;
    function draw() {
      const streams = +$('hol-n').value, loss = +$('hol-loss').value / 100, rtt = +$('hol-rtt').value;
      out('hol-n', String(streams)); out('hol-loss', (loss * 100).toFixed(1) + ' %'); out('hol-rtt', rtt + ' ms');
      const m = NetModels.hol({ streams, loss, rtt });
      clear(g);
      const x0 = 74, x1 = 585, tmax = streams * 20 + rtt * 1.6 + 5, X = t => x0 + (x1 - x0) * t / tmax;
      const rowH = Math.min(10, 74 / streams);
      [['HTTP/2 over TCP: delivered in one global order', 'tcp', 14], ['HTTP/3 over QUIC: delivered in order per stream', 'quic', 104]].forEach(([title, key, top]) => {
        txt(g, x0, top, title, { 'text-anchor': 'start', 'font-weight': 600 });
        for (let s = 0; s < streams; s++) txt(g, x0 - 5, top + 6 + (s + 0.75) * rowH, 'stream ' + (s + 1), { 'text-anchor': 'end', 'font-size': 5.6 });
        for (const q of m.example) {
          const y = top + 6 + (q.s + 0.5) * rowH;
          if (q[key] > q.arr + 0.01) line(g, X(q.arr), y, X(q[key]), y, COL.amber, { 'stroke-width': Math.max(1, rowH * 0.45) });
          if (q.lost) { line(g, X(q.sent + rtt / 2), y, X(q.arr), y, COL.red, { 'stroke-dasharray': '1.5 1.5' }); g.appendChild(mk('circle', { cx: X(q.arr), cy: y, r: 1.8, fill: COL.red })); }
          else g.appendChild(mk('circle', { cx: X(q.arr), cy: y, r: 1.1, fill: COL.teal }));
        }
      });
      line(g, x0, 186, x1, 186, COL.muted);
      for (let t = 0; t <= tmax; t += 20) { line(g, X(t), 186, X(t), 189, COL.muted); txt(g, X(t), 196, String(t), { 'font-size': 5.8 }); }
      txt(g, x1, 205, 'ms after the first packet was sent', { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.8 });
      txt(g, x0, 205, '• arrived   — waiting for an earlier packet   • lost, retransmitted', { 'text-anchor': 'start', fill: COL.muted, 'font-size': 5.8 });
      $('hol-read').innerHTML = `Over 400 random transfers (${m.lostPerRun.toFixed(1)} lost packets each on average): packets that arrived fine but had to wait for someone else's retransmission — ` +
        `<b>TCP ${(m.fracT * 100).toFixed(0)} %</b> (mean extra delay ${m.waitT.toFixed(1)} ms per packet), <b>QUIC ${(m.fracQ * 100).toFixed(0)} %</b> (${m.waitQ.toFixed(1)} ms).` +
        (loss === 0 ? ' Without loss the two are identical: QUIC streams only help when packets are lost.' : '');
    }
    on(['hol-n', 'hol-loss', 'hol-rtt'], draw); draw();
  })();
});
