/* Interactive figures of ch/autosar.html: RTE explicit vs implicit communication (Figure 4.1) and SOME/IP service
   discovery timing (Figure 9.2). The two models are plain functions so that experiments/check_interactive.js can run
   them in node and check the numbers quoted in the text. */
var AutosarModels = (function () {
  /* ---- Figure 4.1: a 20 ms low-priority task with one runnable reading the speed twice, a 5 ms high-priority writer */
  function consistency(mode, phase, runtime) {
    const dt = 0.01, W = 0.6, T = 20;            // writer runtime 0.6 ms, horizon one 20 ms period
    const val = k => 48 + 0.5 * k;               // value written by the k-th writer job
    const rel = [];
    for (let k = 0; phase + 5 * k < T; k++) rel.push(phase + 5 * k);
    let buf = val(0), bufT = phase - 5;          // value present before t = 0 (written by the previous job)
    const writes = [], wsegs = [], lsegs = [];
    let job = -1, wrem = 0, lrem = runtime, prog = 0, copy = null, copyT = null, copySrcT = null;
    const reads = [];
    let curW = null, curL = null;
    for (let i = 0; i <= Math.round(T / dt); i++) {
      const t = +(i * dt).toFixed(4);
      // writer releases
      if (job + 1 < rel.length && t >= rel[job + 1] - 1e-9 && wrem <= 1e-9) { job++; wrem = W; }
      if (wrem > 1e-9) {
        if (!curW) { curW = [t, t]; wsegs.push(curW); }
        curW[1] = t + dt; wrem -= dt; curL = null;
        if (wrem <= 1e-9) { buf = val(job + 1); bufT = t + dt; writes.push([bufT, buf]); curW = null; }
        continue;
      }
      curW = null;
      if (lrem > 1e-9) {
        if (!curL) { curL = [t, t]; lsegs.push(curL); }
        if (copy === null) { copy = buf; copyT = t; copySrcT = bufT; }
        curL[1] = t + dt;
        for (const at of [0.5, runtime - 0.5]) {
          if (prog < at - 1e-9 && prog + dt >= at - 1e-9) {
            reads.push(mode === 'implicit' ? { t: t + dt, v: copy, src: copySrcT } : { t: t + dt, v: buf, src: bufT });
          }
        }
        prog += dt; lrem -= dt;
      } else curL = null;
    }
    const end = lsegs.length ? lsegs[lsegs.length - 1][1] : runtime;
    return { wsegs, lsegs, writes, reads, copy, copyT, end, preemptions: Math.max(0, lsegs.length - 1), initial: val(0) };
  }

  /* ---- Figure 9.2: SOME/IP-SD timing of one server and one client */
  function sd(p) {
    const H = 9000, RR = 10, out = { offers: [], finds: [], answers: [], events: [] };
    function serverLife(t0, tEnd, reboot) {
      const o = [];
      let t = t0 + p.init;
      if (t < tEnd) o.push({ t, reboot, phase: 'initial' });
      for (let i = 0; i < p.rep; i++) { t += p.base * Math.pow(2, i); if (t < tEnd) o.push({ t, reboot, phase: 'repetition' }); }
      for (t += p.cyc; t < tEnd; t += p.cyc) o.push({ t, reboot, phase: 'main' });
      return { first: t0 + p.init, offers: o };
    }
    const crash = p.crash > 0 ? p.crash : Infinity;
    const lives = [Object.assign({ start: 0, end: Math.min(crash, H) }, serverLife(0, Math.min(crash, H), false))];
    if (p.crash > 0 && p.restart) {
      const rs = p.crash + 800;
      lives.push(Object.assign({ start: rs, end: H }, serverLife(rs, H, true)));
    }
    lives.forEach(l => l.offers.forEach(o => out.offers.push(o)));
    const alive = t => lives.find(l => t >= l.start && t < l.end && t >= l.first);
    // client: finds in its own initial wait + repetition phase until it has found the service
    let found = null, via = null;
    const firstOffer = out.offers.find(o => o.t >= p.client);
    if (p.find) {
      let t = p.client + p.init;
      const ft = [t];
      for (let i = 0; i < p.rep; i++) { t += p.base * Math.pow(2, i); ft.push(t); }
      for (const f of ft) {
        if (firstOffer && firstOffer.t <= f) break;
        out.finds.push({ t: f });
        if (alive(f)) { out.answers.push({ t: f + RR }); break; }
      }
    }
    const cands = [];
    if (firstOffer) cands.push({ t: firstOffer.t, via: 'offer' });
    if (out.answers.length) cands.push({ t: out.answers[0].t, via: 'answer' });
    cands.sort((a, b) => a.t - b.t);
    if (cands.length) { found = cands[0].t; via = cands[0].via; }
    out.found = found; out.via = via;
    // crash detection
    if (p.crash > 0 && found !== null && found < p.crash) {
      const before = out.offers.filter(o => o.t <= p.crash && o.t >= p.client).map(o => o.t);
      const last = Math.max(found, ...before);
      out.lastOffer = last;
      out.expiry = last + p.ttl * 1000;
      if (lives.length > 1) {
        const r1 = lives[1].offers.length ? lives[1].offers[0].t : Infinity;
        out.reboot = r1;
        out.rebootFirst = r1 < out.expiry;
      }
    }
    return out;
  }
  return { consistency, sd };
})();
if (typeof module !== 'undefined') module.exports = AutosarModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', teal: '#0f8b8d', tealD: '#0b6466', tealBg: '#e9f5f5',
                red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', greenBg: '#f1f6ee', amber: '#d48a1e', amberD: '#9a5c08',
                amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 2 }, o || {})));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.muted, 'stroke-width': 0.8 }, o || {})));
  const circ = (g, cx, cy, r, o) => g.appendChild(mk('circle', Object.assign({ cx, cy, r }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const val = id => { const e = $(id); return e ? (e.type === 'checkbox' ? e.checked : e.value) : null; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const times = n => n === 1 ? 'once' : n + ' times';
  const f1 = v => (Math.round(v * 10) / 10).toFixed(1);

  /* ---------------------------------------------------------------- Figure 4.1 */
  (() => {
    const g = $('cons-dyn');
    if (!g) return;
    function draw() {
      const mode = val('cons-mode'), phase = +val('cons-phase'), run = +val('cons-run');
      out('cons-phase', f1(phase) + ' ms'); out('cons-run', f1(run) + ' ms');
      const r = AutosarModels.consistency(mode, phase, run);
      clear(g);
      const x0 = 118, x1 = 588, X = t => x0 + t / 20 * (x1 - x0);
      const lanes = [['5 ms writer', 'high priority', 14], ['20 ms task', 'low priority', 46], ['speed in buffer', 'km/h', 82]];
      lanes.forEach(([a, b, y]) => {
        txt(g, x0 - 8, y + 9, a, { 'text-anchor': 'end', 'font-weight': 700 });
        txt(g, x0 - 8, y + 17, b, { 'text-anchor': 'end', fill: COL.muted, 'font-size': 5.6 });
        line(g, x0, y + 10, x1, y + 10, { stroke: COL.line, 'stroke-dasharray': '2 2', 'stroke-width': 0.6 });
      });
      r.wsegs.forEach(([a, b]) => rect(g, X(a), 14, X(b) - X(a), 20, { fill: COL.navyBg, stroke: COL.ink, 'stroke-width': 0.8 }));
      r.writes.forEach(([t, v]) => txt(g, X(t), 11, 'w ' + v.toFixed(1), { 'text-anchor': 'middle', 'font-size': 5.4, fill: COL.ink }));
      r.lsegs.forEach(([a, b]) => rect(g, X(a), 46, X(b) - X(a), 20, { fill: COL.tealBg, stroke: COL.teal, 'stroke-width': 0.8 }));
      for (let i = 1; i < r.lsegs.length; i++) {
        const a = r.lsegs[i - 1][1], b = r.lsegs[i][0];
        rect(g, X(a), 46, X(b) - X(a), 20, { fill: COL.amberBg, stroke: COL.amber, 'stroke-width': 0.8 });
      }
      if (mode === 'implicit' && r.copyT !== null) {
        line(g, X(r.copyT), 42, X(r.copyT), 70, { stroke: COL.teal, 'stroke-width': 1.4 });
        txt(g, X(r.copyT) + 2, 76, 'copy ' + r.copy.toFixed(1), { 'font-size': 5.6, fill: COL.tealD, 'font-weight': 700 });
      }
      // value step line
      let pts = [[0, r.initial]].concat(r.writes);
      const vmin = 47.5, vmax = 50.5, Y = v => 98 - (v - vmin) / (vmax - vmin) * 20;
      let d = 'M' + X(0) + ',' + Y(pts[0][1]);
      for (let i = 1; i < pts.length; i++) d += ' L' + X(pts[i][0]) + ',' + Y(pts[i - 1][1]) + ' L' + X(pts[i][0]) + ',' + Y(pts[i][1]);
      d += ' L' + X(20) + ',' + Y(pts[pts.length - 1][1]);
      g.appendChild(mk('path', { d, stroke: COL.ink, 'stroke-width': 1, fill: 'none' }));
      r.reads.forEach((rd, i) => {
        const x = X(rd.t), col = COL.red;
        g.appendChild(mk('path', { d: `M${x - 3.5},40 L${x + 3.5},40 L${x},46 z`, fill: col }));
        txt(g, x, 37, 'read ' + (i + 1) + ': ' + rd.v.toFixed(1), { 'text-anchor': 'middle', 'font-size': 5.6, fill: col, 'font-weight': 700 });
        line(g, x, 66, x, Y(rd.v), { stroke: col, 'stroke-dasharray': '2 2' });
      });
      // axis
      line(g, x0, 116, x1, 116, {});
      for (let t = 0; t <= 20; t += 2) { line(g, X(t), 114, X(t), 118, {}); txt(g, X(t), 126, t + ' ms', { 'text-anchor': 'middle', 'font-size': 5.6, fill: COL.muted }); }
      txt(g, x0, 142, 'blue: writer runs and writes a new value at its end · teal: 20 ms task runs · amber: 20 ms task preempted', { 'font-size': 5.6, fill: COL.muted });
      const [a, b] = r.reads;
      const rd = $('cons-read');
      if (!rd || !a || !b) return;
      if (mode === 'explicit') {
        rd.innerHTML = a.v === b.v
          ? `Explicit: read 1 at ${f1(a.t)} ms and read 2 at ${f1(b.t)} ms both return <b>${a.v.toFixed(1)} km/h</b>: no write happened in between, so this run is consistent by luck of timing (preempted ${times(r.preemptions)}).`
          : `Explicit: read 1 at ${f1(a.t)} ms returns <b>${a.v.toFixed(1)} km/h</b>, read 2 at ${f1(b.t)} ms returns <b>${b.v.toFixed(1)} km/h</b>. The runnable was preempted ${times(r.preemptions)} and mixed two different speeds in one calculation.`;
      } else {
        const age = b.t - b.src;
        rd.innerHTML = `Implicit: both reads use the copy made when the task started (${f1(r.copyT)} ms): <b>${a.v.toFixed(1)} km/h</b>, consistent. At the second read the value is <b>${f1(age)} ms</b> old` +
          (r.writes.some(w => w[0] > r.copyT && w[0] < b.t) ? ', and newer values exist in the RTE buffer.' : '.');
      }
    }
    on(['cons-mode', 'cons-phase', 'cons-run'], draw);
    draw();
  })();

  /* ---------------------------------------------------------------- Figure 9.2 */
  (() => {
    const g = $('sd-dyn');
    if (!g) return;
    function draw() {
      const p = { init: +val('sd-init'), base: +val('sd-base'), rep: +val('sd-rep'), cyc: +val('sd-cyc'), ttl: +val('sd-ttl'),
                  client: +val('sd-client'), find: val('sd-find'), crash: +val('sd-crash'), restart: val('sd-restart') };
      out('sd-init', p.init + ' ms'); out('sd-base', p.base + ' ms'); out('sd-rep', String(p.rep)); out('sd-cyc', p.cyc + ' ms');
      out('sd-ttl', p.ttl + ' s'); out('sd-client', p.client + ' ms');
      const r = AutosarModels.sd(p);
      clear(g);
      // zoom band: first 400 ms
      const zx0 = 90, zx1 = 588, Z = t => zx0 + t / 400 * (zx1 - zx0);
      txt(g, 8, 14, 'First 400 ms', { 'font-weight': 700 });
      txt(g, 8, 22, 'after OfferService', { 'font-size': 5.4, fill: COL.muted });
      line(g, zx0, 24, zx1, 24, { stroke: COL.line, 'stroke-width': 0.6 });
      rect(g, Z(0), 18, Z(p.init) - Z(0), 12, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.6 });
      if (p.init >= 20) txt(g, (Z(0) + Z(p.init)) / 2, 27, 'initial wait', { 'text-anchor': 'middle', 'font-size': 5.2, fill: COL.muted });
      const repEnd = r.offers.filter(o => o.phase === 'repetition' && !o.reboot).map(o => o.t);
      if (repEnd.length) {
        const a = p.init, b = Math.min(400, repEnd[repEnd.length - 1]);
        rect(g, Z(a), 31, Z(b) - Z(a), 4, { fill: COL.tealBg, stroke: COL.teal, 'stroke-width': 0.5, rx: 1 });
        txt(g, Z(a), 42, 'repetition phase', { 'font-size': 5.2, fill: COL.tealD });
      }
      r.offers.filter(o => o.t <= 400 && !o.reboot).forEach(o => { circ(g, Z(o.t), 24, 3, { fill: COL.teal }); txt(g, Z(o.t), 15, o.t + '', { 'text-anchor': 'middle', 'font-size': 5.2, fill: COL.tealD }); });
      for (let t = 0; t <= 400; t += 50) txt(g, Z(t), 52, t + '', { 'text-anchor': 'middle', 'font-size': 5.2, fill: COL.muted });
      // full timeline
      const x0 = 90, x1 = 588, H = 9000, X = t => x0 + t / H * (x1 - x0);
      const ys = 78, yc = 112;
      txt(g, 8, ys + 3, 'Server', { 'font-weight': 700 }); txt(g, 8, yc + 3, 'Client', { 'font-weight': 700 });
      line(g, x0, ys, x1, ys, { stroke: COL.line, 'stroke-width': 0.6 });
      line(g, X(p.client), yc, x1, yc, { stroke: COL.line, 'stroke-width': 0.6 });
      line(g, X(p.client), yc - 6, X(p.client), yc + 6, { stroke: COL.ink });
      txt(g, X(p.client), yc + 14, 'client starts', { 'text-anchor': 'middle', 'font-size': 5.2, fill: COL.muted });
      r.offers.forEach(o => {
        circ(g, X(o.t), ys, 2.6, { fill: o.reboot ? COL.violet : COL.teal });
        if (o.t >= p.client) line(g, X(o.t), ys + 3, X(o.t), yc - 3, { stroke: o.reboot ? COL.violet : COL.teal, 'stroke-width': 0.4, 'stroke-dasharray': '1.5 2' });
      });
      r.finds.forEach(f => circ(g, X(f.t), yc, 2.6, { fill: COL.amber }));
      r.answers.forEach(a => circ(g, X(a.t), ys + 8, 2.4, { fill: COL.ink }));
      if (r.found !== null) {
        line(g, X(r.found), yc - 9, X(r.found), yc + 9, { stroke: COL.green, 'stroke-width': 2 });
        txt(g, X(r.found) + 3, yc - 10, 'found', { 'font-size': 5.6, fill: COL.greenD, 'font-weight': 700 });
      }
      if (p.crash > 0) {
        rect(g, X(p.crash), ys - 8, X(p.restart ? p.crash + 800 : H) - X(p.crash), 16, { fill: COL.redBg, stroke: 'none' });
        line(g, X(p.crash), ys - 10, X(p.crash), ys + 10, { stroke: COL.red, 'stroke-width': 1.6 });
        txt(g, X(p.crash) + 2, ys - 12, 'crash', { 'font-size': 5.6, fill: COL.red, 'font-weight': 700 });
        if (r.expiry !== undefined && !(p.restart && r.rebootFirst)) {
          line(g, X(r.lastOffer), yc + 18, X(Math.min(r.expiry, H)), yc + 18, { stroke: COL.red, 'stroke-width': 1 });
          txt(g, (X(r.lastOffer) + X(Math.min(r.expiry, H))) / 2, yc + 26, 'TTL of the last offer', { 'text-anchor': 'middle', 'font-size': 5.4, fill: COL.red });
          if (r.expiry <= H) { line(g, X(r.expiry), yc - 9, X(r.expiry), yc + 9, { stroke: COL.red, 'stroke-width': 2 }); txt(g, X(r.expiry) + 3, yc - 10, 'lost', { 'font-size': 5.6, fill: COL.red, 'font-weight': 700 }); }
        }
        if (p.restart && r.reboot !== undefined && r.reboot < H) {
          line(g, X(r.reboot), yc - 9, X(r.reboot), yc + 9, { stroke: COL.violet, 'stroke-width': 2 });
          txt(g, X(r.reboot) + 3, yc + 18, r.rebootFirst ? 'reboot flag → re-subscribe' : 'found again', { 'font-size': 5.4, fill: COL.violet, 'font-weight': 700 });
        }
      }
      line(g, x0, 150, x1, 150, {});
      for (let t = 0; t <= H; t += 1000) { line(g, X(t), 148, X(t), 152, {}); txt(g, X(t), 160, (t / 1000) + ' s', { 'text-anchor': 'middle', 'font-size': 5.4, fill: COL.muted }); }
      const leg = [[COL.teal, 'offer (multicast)'], [COL.violet, 'offer with reboot flag'], [COL.amber, 'FindService'], [COL.ink, 'unicast answer']];
      leg.forEach(([c, t], i) => { circ(g, 96 + i * 120, 176, 2.6, { fill: c }); txt(g, 102 + i * 120, 178, t, { 'font-size': 5.6, fill: COL.muted }); });
      txt(g, 96, 196, 'server calls OfferService() at 0 ms; random delays replaced by the slider value; request-response delay 10 ms', { 'font-size': 5.4, fill: COL.muted });
      // readout
      const rd = $('sd-read');
      if (!rd) return;
      let s = '';
      if (r.found === null) s = 'The client never finds the service in this window.';
      else s = `The client finds the service <b>${r.found - p.client} ms</b> after it started, ` + (r.via === 'answer' ? 'through the answer to its FindService.' : 'from a multicast offer' + (p.find ? '.' : ' (it does not ask).'));
      if (p.crash > 0) {
        if (r.expiry === undefined) s += ' The server crashed before the client found it.';
        else if (p.restart && r.rebootFirst) s += ` After the crash at ${(p.crash / 1000).toFixed(1)} s the restarted server's first offer at <b>${(r.reboot / 1000).toFixed(2)} s</b> carries the reboot flag, so the client re-subscribes at once, before the old TTL (${(r.expiry / 1000).toFixed(2)} s) would have expired.`;
        else s += ` The last offer before the crash was at ${(r.lastOffer / 1000).toFixed(2)} s; the client considers the service lost at <b>${(r.expiry / 1000).toFixed(2)} s</b>, ${((r.expiry - p.crash) / 1000).toFixed(2)} s after the crash.`;
      }
      rd.innerHTML = s;
    }
    on(['sd-init', 'sd-base', 'sd-rep', 'sd-cyc', 'sd-ttl', 'sd-client', 'sd-find', 'sd-crash', 'sd-restart'], draw);
    draw();
  })();
});
