/* Interactive figures of ch/automotive-networks.html: CAN arbitration (4.2), CAN / CAN FD frame time (5.2),
   worst-case Ethernet latency with TSN mechanisms (7.4) and an eye diagram with loss and equalisation (11.2).
   Frame arithmetic matches experiments/netnumbers.py. */
document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif', MONO = 'ui-monospace, Menlo, Consolas, monospace';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', teal: '#0f8b8d', tealD: '#0b6466', tealBg: '#e9f5f5',
                red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', greenBg: '#f1f6ee', amber: '#d48a1e', amberD: '#9a5c08',
                amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.6, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 2 }, o || {})));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.8 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const val = id => { const e = $(id); return e ? (e.type === 'checkbox' ? e.checked : e.value) : null; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };

  /* ---------------------------------------------------------------- Figure 4.2: CAN arbitration */
  (() => {
    const g = $('canarb-dyn');
    if (!g) return;
    const NAMES = ['A', 'B', 'C'], COLS = [COL.teal, COL.amber, COL.violet];
    let ids, k;  // k = number of bits shown (SOF + 11 ID + RTR = 13)
    const LAB = ['SOF'].concat(Array.from({ length: 11 }, (_, i) => 'ID' + (10 - i)), ['RTR']);
    const bitsOf = id => [0].concat(Array.from({ length: 11 }, (_, i) => (id >> (10 - i)) & 1), [0]);
    function read() { ids = ['arb-a', 'arb-b', 'arb-c'].map(i => parseInt(val(i), 16)); }
    function draw() {
      clear(g);
      const x0 = 112, cw = 34, B = ids.map(bitsOf);
      const alive = [true, true, true], lostAt = [null, null, null], bus = [];
      for (let j = 0; j < 13; j++) {
        const b = Math.min(...B.filter((_, i) => alive[i]).map(bb => bb[j]));  // wired-AND: dominant 0 wins
        bus.push(b);
        if (j < k) B.forEach((bb, i) => { if (alive[i] && bb[j] !== b) { alive[i] = false; lostAt[i] = j; } });
      }
      // recompute visibility up to k: alive state after k bits
      txt(g, 10, 16, 'Bit', { 'font-weight': 700 });
      LAB.forEach((l, j) => txt(g, x0 + j * cw + cw / 2, 16, l, { 'text-anchor': 'middle', 'font-size': 6, fill: j < k ? COL.ink : COL.line }));
      B.forEach((bb, i) => {
        const y = 28 + i * 30;
        txt(g, 10, y + 13, 'Node ' + NAMES[i], { 'font-weight': 700, fill: COLS[i] });
        txt(g, 10, y + 22, '0x' + ids[i].toString(16).toUpperCase().padStart(3, '0'), { 'font-family': MONO, 'font-size': 6, fill: COL.muted });
        for (let j = 0; j < 13; j++) {
          const shown = j < k, lost = lostAt[i] !== null && j > lostAt[i], here = lostAt[i] === j;
          const fill = !shown ? '#fff' : here ? COL.redBg : lost ? COL.grey : bb[j] === 0 ? COL.navyBg : '#fff';
          rect(g, x0 + j * cw + 1, y, cw - 2, 20, { fill, stroke: here ? COL.red : COL.line, 'stroke-width': here ? 1.4 : 0.6 });
          if (shown) txt(g, x0 + j * cw + cw / 2, y + 13.5, lost ? '·' : bb[j] ? '1' : '0',
            { 'text-anchor': 'middle', 'font-family': MONO, 'font-size': 7.5, 'font-weight': bb[j] ? 400 : 700, fill: lost ? COL.line : here ? COL.red : COL.ink });
        }
      });
      // bus line
      const yb = 126;
      txt(g, 10, yb + 12, 'Bus level', { 'font-weight': 700 });
      txt(g, 10, yb + 21, '(wired-AND)', { 'font-size': 6, fill: COL.muted });
      let d = '';
      for (let j = 0; j < k; j++) {
        const y = bus[j] ? yb + 2 : yb + 20, xa = x0 + j * cw, xb = xa + cw;
        d += (j === 0 ? 'M' + xa + ',' + (yb + 2) + ' L' + xa + ',' + y : ' L' + xa + ',' + y) + ' L' + xb + ',' + y;
        txt(g, xa + cw / 2, yb + 33, bus[j] ? 'rec.' : 'dom.', { 'text-anchor': 'middle', 'font-size': 5.6, fill: bus[j] ? COL.muted : COL.ink });
      }
      if (d) g.appendChild(mk('path', { d, fill: 'none', stroke: COL.ink, 'stroke-width': 1.4 }));
      // status
      const ys = 178, still = [0, 1, 2].filter(i => lostAt[i] === null);
      let msg;
      if (k === 0) msg = 'All three nodes see an idle bus and start a frame at the same time. Press "Next bit".';
      else if (k < 13) msg = still.length > 1 ? 'Still competing: ' + still.map(i => NAMES[i]).join(', ') + '. Each node reads back every bit it sends.' :
        'Node ' + NAMES[still[0]] + ' has won. The others became receivers and will retry after this frame.';
      else {
        const eq = new Set(ids).size < 3;
        msg = eq ? 'Two nodes sent the same identifier: arbitration cannot separate them, and their data bits collide later as a bit error. Identifiers must be unique.' :
          'Node ' + NAMES[still[0]] + ' (lowest identifier, 0x' + ids[still[0]].toString(16).toUpperCase().padStart(3, '0') + ') wins without losing a single bit: arbitration is non-destructive.';
      }
      txt(g, 10, ys, msg, { 'font-size': 6.6, 'font-weight': 700, fill: COL.ink });
      [0, 1, 2].forEach(i => {
        if (lostAt[i] !== null)
          txt(g, 10, ys + 13 + i * 10, 'Node ' + NAMES[i] + ' sent recessive 1 at ' + LAB[lostAt[i]] + ' but read dominant 0: it lost arbitration and stops transmitting.',
            { 'font-size': 6.2, fill: COLS[i] });
      });
    }
    function reset() { read(); k = 0; draw(); }
    document.querySelectorAll('[data-arb]').forEach(b => b.addEventListener('click', () => {
      const a = b.dataset.arb;
      if (a === 'step') k = Math.min(13, k + 1); else if (a === 'all') k = 13; else reset();
      draw();
    }));
    on(['arb-a', 'arb-b', 'arb-c'], reset);
    reset();
  })();

  /* ---------------------------------------------------------------- Figure 5.2: frame time calculator */
  const classicBits = (n, worst) => 8 * n + 47 + (worst ? Math.floor((34 + 8 * n - 1) / 4) : 0);
  function fdBits(n, worst) {
    const nom = 17, crc = n <= 16 ? 17 : 21, fsb = crc === 17 ? 6 : 7, dyn = 1 + 4 + 8 * n;
    const data = dyn + 4 + crc + fsb + (worst ? Math.floor((dyn - 1) / 4) : 0);
    return [nom + (worst ? Math.floor((nom - 1) / 4) : 0) + 13, data];
  }
  (() => {
    const g = $('fdcalc-dyn');
    if (!g) return;
    function draw() {
      clear(g);
      const n = +val('fd-n'), nom = +val('fd-nom'), dat = +val('fd-dat'), worst = val('fd-worst');
      const frames = Math.max(1, Math.ceil(n / 8));
      const rows = [];
      // classic: frames of 8 bytes, last frame the remainder
      let tc = 0; const segs = [];
      for (let i = 0; i < frames; i++) {
        const b = Math.min(8, n - i * 8), t = classicBits(Math.max(0, b), worst) / nom * 1e6;
        segs.push([tc, t, 'nom', b]); tc += t;
      }
      rows.push(['Classic CAN', frames + (frames > 1 ? ' frames' : ' frame') + ' of ≤ 8 B', segs, tc]);
      const [a, b] = fdBits(n, worst);
      const tNoBrs = (a + b) / nom * 1e6;
      rows.push(['CAN FD, no BRS', '1 frame, all at ' + (nom / 1e3) + ' kbit/s', [[0, tNoBrs, 'nom', n]], tNoBrs]);
      const tA = a / nom * 1e6, tB = b / dat * 1e6;
      const tH = tA * (a - 13) / a;
      rows.push(['CAN FD with BRS', '1 frame, data phase ' + (dat / 1e6) + ' Mbit/s', [[0, tH, 'nom'], [tH, tB, 'dat', n], [tH + tB, tA - tH, 'nom']], tA + tB]);
      const tmax = Math.max(...rows.map(r => r[3]));
      const x0 = 120, w = 330, X = t => x0 + t / tmax * w;
      rows.forEach((r, i) => {
        const y = 14 + i * 40;
        txt(g, 10, y + 10, r[0], { 'font-weight': 700 });
        txt(g, 10, y + 19, r[1], { 'font-size': 5.8, fill: COL.muted });
        r[2].forEach(sg => {
          const isD = sg[2] === 'dat';
          rect(g, X(sg[0]), y, X(sg[0] + sg[1]) - X(sg[0]) - (i === 0 ? 1 : 0), 18,
            { fill: isD ? COL.tealBg : i === 0 ? COL.navyBg : COL.greenBg, stroke: isD ? COL.teal : i === 0 ? COL.ink : COL.green, 'stroke-width': 0.7 });
        });
        const thr = 8 * n / (r[3] * 1e-6) / 1e6;
        txt(g, X(r[3]) + 5, y + 8, r[3].toFixed(0) + ' µs', { 'font-weight': 700, 'font-size': 6.8 });
        txt(g, X(r[3]) + 5, y + 17, (n ? thr.toFixed(2) + ' Mbit/s payload' : 'no payload'), { 'font-size': 5.8, fill: COL.muted });
        const load = r[3] / 10000 * 100;
        txt(g, 590, y + 12, load.toFixed(1) + ' % of the bus', { 'text-anchor': 'end', 'font-size': 6, fill: load > 5 ? COL.amberD : COL.muted });
      });
      txt(g, 590, 6, 'if sent every 10 ms', { 'text-anchor': 'end', 'font-size': 5.6, fill: COL.muted });
      const speed = rows[0][3] / rows[2][3];
      txt(g, 10, 140, n + ' bytes: CAN FD with bit-rate switch is ' + speed.toFixed(1) + ' × faster than classic CAN' +
        (n > 8 ? ', and the payload arrives in one frame with one CRC and one E2E header instead of ' + frames + '.' : '.'), { 'font-weight': 700 });
      txt(g, 10, 152, 'Green: bits at the nominal rate (arbitration, ACK, EOF). Teal: data phase at the fast rate. ' +
        (worst ? 'Worst-case dynamic stuff bits included.' : 'No dynamic stuff bits counted.'), { 'font-size': 6, fill: COL.muted });
      txt(g, 10, 163, 'The slow part is fixed overhead, so the gain grows with payload and with the ratio of data rate to nominal rate.', { 'font-size': 6, fill: COL.muted });
      out('fd-n', n + ' B');
    }
    on(['fd-n', 'fd-nom', 'fd-dat', 'fd-worst'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 7.4: worst-case latency through switches */
  (() => {
    const g = $('tsn-dyn');
    if (!g) return;
    const OVH = 42, PROC = 3.0, CTRL = 128;
    const wire = p => (Math.max(p, 42) + OVH) * 8;
    function draw() {
      clear(g);
      const rate = +val('tsn-rate'), big = +val('tsn-size'), links = +val('tsn-hops');
      out('tsn-size', big + ' B'); out('tsn-hops', links + (links > 1 ? ' links' : ' link'));
      const own = wire(CTRL) / rate * 1e6;
      const modes = [
        ['Strict priority', wire(big) / rate * 1e6, 'waits for a frame on the wire'],
        ['+ frame preemption', Math.min(wire(big), 143 * 8) / rate * 1e6, 'large frame is cut'],
        ['Time-aware shaper', 0, 'other gates closed in time'],
      ];
      const totals = modes.map(m => links * (own + m[1]) + (links - 1) * PROC);
      const tmax = Math.max(...totals);
      const x0 = 120, w = 380, X = t => x0 + t / tmax * w;
      modes.forEach((m, i) => {
        const y = 16 + i * 46;
        txt(g, 10, y + 11, m[0], { 'font-weight': 700 });
        txt(g, 10, y + 20, m[2], { 'font-size': 5.4, fill: COL.muted });
        let t = 0;
        for (let h = 0; h < links; h++) {
          if (m[1] > 0) { rect(g, X(t), y, X(t + m[1]) - X(t), 18, { fill: COL.redBg, stroke: COL.red, 'stroke-width': 0.6, rx: 1 }); t += m[1]; }
          rect(g, X(t), y, X(t + own) - X(t), 18, { fill: COL.tealBg, stroke: COL.teal, 'stroke-width': 0.6, rx: 1 }); t += own;
          if (h < links - 1) { rect(g, X(t), y, X(t + PROC) - X(t), 18, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.6, rx: 1 }); t += PROC; }
        }
        txt(g, Math.min(X(t) + 5, 540), y + 12, t.toFixed(1) + ' µs', { 'font-weight': 700, 'font-size': 7 });
      });
      const ya = 152;
      line(g, x0, ya, x0 + w, ya, { stroke: COL.muted });
      for (let j = 0; j <= 4; j++) {
        const t = tmax * j / 4;
        line(g, X(t), ya - 2, X(t), ya + 2);
        txt(g, X(t), ya + 10, t.toFixed(t < 10 ? 1 : 0) + ' µs', { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted });
      }
      [[COL.tealBg, COL.teal, 'own 128 B frame, store and forward'], [COL.redBg, COL.red, 'blocking by a lower-priority frame'],
       [COL.grey, COL.line, 'switch processing (assumed 3 µs)']].forEach((l, i) => {
        rect(g, 120 + i * 150, 172, 10, 8, { fill: l[0], stroke: l[1], 'stroke-width': 0.6, rx: 1 });
        txt(g, 134 + i * 150, 179, l[2], { 'font-size': 5.8, fill: COL.muted });
      });
      const fifo = links * (own + 8 * wire(1500) / rate * 1e6) + (links - 1) * PROC;
      txt(g, 10, 200, 'Without priorities at all, eight queued 1500-byte frames ahead of it per port would give ' + (fifo / 1000).toFixed(2) + ' ms.', { 'font-size': 6.4 });
      txt(g, 10, 212, 'Blocking dominates at 100 Mbit/s; at 1 Gbit/s everything shrinks tenfold and switch processing starts to matter.', { 'font-size': 6.4, fill: COL.muted });
    }
    on(['tsn-rate', 'tsn-size', 'tsn-hops'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 11.1: eye diagram */
  (() => {
    const g = $('eye-dyn');
    if (!g) return;
    const OS = 32, NB = 254;
    // PRBS7
    const bits = []; let r = 0x7f;
    for (let i = 0; i < NB; i++) { const b = ((r >> 6) ^ (r >> 5)) & 1; r = ((r << 1) | b) & 0x7f; bits.push(b); }
    let seed = 12345;
    const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
    const gauss = () => { let s = 0; for (let i = 0; i < 6; i++) s += rnd(); return (s - 3) / Math.sqrt(0.5); };
    const noise = Array.from({ length: NB * OS }, () => gauss());
    function channel(fcRel) {
      const a = 1 - Math.exp(-2 * Math.PI * fcRel / OS);
      const x = []; bits.forEach(b => { for (let i = 0; i < OS; i++) x.push(b ? 1 : -1); });
      let y1 = 0, y2 = 0; const y = [];
      for (const v of x) { y1 += a * (v - y1); y2 += a * (y1 - y2); y.push(y2); }
      // pulse response cursors for the FFE
      let p1 = 0, p2 = 0; const p = [];
      for (let i = 0; i < 4 * OS; i++) { const v = i < OS ? 1 : 0; p1 += a * (v - p1); p2 += a * (p1 - p2); p.push(p2); }
      let im = 0; for (let i = 0; i < p.length; i++) if (p[i] > p[im]) im = i;
      return { y, c: (p[im + OS] || 0) / p[im], peak: im };
    }
    function draw() {
      clear(g);
      const fc = +val('eye-fc'), eq = val('eye-eq');
      const lossDb = 20 * Math.log10(1 + Math.pow(0.5 / fc, 2));
      out('eye-fc', lossDb.toFixed(1) + ' dB at Nyquist');
      const ch = channel(fc);
      let y = ch.y;
      if (eq) { const c = ch.c; y = y.map((v, i) => (v - c * (i >= OS ? ch.y[i - OS] : 0)) / (1 - c)); }
      const sig = 0.03;
      y = y.map((v, i) => v + sig * noise[i]);
      // find best sampling phase and eye height
      let best = { h: -9, ph: 0 };
      for (let ph = 0; ph < OS; ph++) {
        let lo1 = 9, hi0 = -9;
        for (let b = 8; b < NB - 2; b++) { const v = y[b * OS + ph]; if (bits[b]) lo1 = Math.min(lo1, v); else hi0 = Math.max(hi0, v); }
        if (lo1 - hi0 > best.h) best = { h: lo1 - hi0, ph, lo1, hi0 };
      }
      const ymax = Math.max(1.4, 1.05 * Math.max(...y.map(Math.abs)));
      const x0 = 70, w = 300, top = 20, h = 160, Y = v => top + h / 2 - v / ymax * (h / 2), X = s => x0 + s / (2 * OS) * w;
      rect(g, x0, top, w, h, { fill: '#fbfcfd', stroke: COL.line, 'stroke-width': 0.6, rx: 0 });
      line(g, x0, Y(0), x0 + w, Y(0), { stroke: COL.line, 'stroke-dasharray': '2 2' });
      [1, -1].forEach(v => { line(g, x0, Y(v), x0 + w, Y(v), { stroke: COL.line, 'stroke-dasharray': '2 2' }); txt(g, x0 - 4, Y(v) + 2, (v > 0 ? '+1' : '−1'), { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }); });
      const sh = (best.ph + OS / 2) % OS;  // centre the eye
      let d = '';
      for (let b = 8; b < NB - 3; b++) {
        const s0 = b * OS + sh;
        for (let i = 0; i <= 2 * OS; i++) d += (i === 0 ? 'M' : 'L') + X(i).toFixed(1) + ',' + Y(y[s0 + i]).toFixed(1);
      }
      g.appendChild(mk('path', { d, fill: 'none', stroke: eq ? COL.teal : COL.ink, 'stroke-width': 0.5, 'stroke-opacity': 0.35 }));
      const xs = X(OS / 2 + (best.ph - sh + OS) % OS);
      line(g, xs, top, xs, top + h, { stroke: COL.red, 'stroke-dasharray': '3 2' });
      if (best.h > 0) {
        rect(g, xs - 3, Y(best.lo1), 6, Y(best.hi0) - Y(best.lo1), { fill: COL.redBg, stroke: COL.red, 'stroke-width': 0.8, rx: 0 });
      }
      txt(g, x0 + w / 2, top + h + 12, 'two unit intervals; 246 bits of a PRBS-7 pattern overlaid', { 'text-anchor': 'middle', 'font-size': 5.8, fill: COL.muted });
      const pct = Math.max(0, best.h / 2 * 100);
      const xr = 400;
      txt(g, xr, 40, 'Eye height at the best sampling point', { 'font-weight': 700 });
      txt(g, xr, 56, best.h > 0 ? pct.toFixed(0) + ' % of the full swing' : 'eye closed', { 'font-size': 10, 'font-weight': 700, fill: pct >= 25 ? COL.greenD : pct >= 10 ? COL.amberD : COL.red });
      const verdict = pct >= 50 ? 'wide open: plenty of margin for noise and jitter' : pct >= 25 ? 'open: enough margin for typical noise and jitter' :
        pct >= 10 ? 'marginal: a little more loss, noise or crosstalk and bits flip' : best.h > 0 ? 'nearly closed: the receiver will make errors' :
        'closed: ones and zeros overlap at every sampling phase';
      txt(g, xr, 70, verdict, { 'font-size': 6.2 });
      txt(g, xr, 92, 'What the slider changes', { 'font-weight': 700 });
      ['A longer or thinner cable attenuates high frequencies', 'more than low ones. Each bit smears into the next', '(intersymbol interference), so the level at the',
       'sampling instant depends on the previous bits.'].forEach((l, i) => txt(g, xr, 104 + i * 9, l, { 'font-size': 6, fill: COL.muted }));
      txt(g, xr, 148, 'Equaliser (2-tap FFE): ' + (eq ? 'on, subtracts ' + (ch.c * 100).toFixed(0) + ' % of the previous bit' : 'off'), { 'font-weight': 700, 'font-size': 6.4, fill: eq ? COL.tealD : COL.ink });
      txt(g, xr, 160, 'Real SerDes and Ethernet PHYs adapt CTLE, FFE and', { 'font-size': 6, fill: COL.muted });
      txt(g, xr, 169, 'DFE taps to the actual cable during link training.', { 'font-size': 6, fill: COL.muted });
    }
    on(['eye-fc', 'eye-eq'], draw);
    draw();
  })();
});
