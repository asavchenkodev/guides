/* Interactive figures of ch/backend-system-design.html: Figure 1.3 capacity estimate, Figure 7.2 consistent-hash ring,
   Figure 10.2 p99 latency against utilisation (M/M/c). */
var BsdModels = (function () {
  const DAU = [0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000];          // millions
  const UPL = [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1];               // uploads per user per day

  function capacity(p) {          // p: dau (millions), up, views, mb, peak
    const users = p.dau * 1e6, day = 86400;
    const wAvg = users * p.up / day, rAvg = users * p.views / day;
    const wPeak = wAvg * p.peak, rPeak = rAvg * p.peak;
    const apiPeak = wPeak + rPeak / 10;                            // one feed page shows 10 photos
    const servers = Math.max(2, Math.ceil(apiPeak / 500));         // ~1000 req/s per server, run at 50 %
    const tbYear = users * p.up * 365 * p.mb / 1e6;                // originals and variants, one copy
    const gbps = rPeak * p.mb / 4 * 8 / 1000;                      // a view downloads a copy ~1/4 the size
    const metaGB = users * p.up * 365 * 500 / 1e9;                 // 500 B of metadata per photo
    return { wAvg, rAvg, wPeak, rPeak, apiPeak, servers, tbYear, gbps, metaGB };
  }

  function fmix(h) {               // murmur3 finaliser on top of FNV-1a: good spread for short strings
    h ^= h >>> 16; h = Math.imul(h, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16; return h >>> 0;
  }
  function hash(s) {
    let h = 0x811c9dc5;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return fmix(h >>> 0);
  }
  function ringOf(n, v) {
    const pts = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < v; j++) pts.push([hash('node' + i + '#' + j), i]);
    pts.sort((a, b) => a[0] - b[0]);
    return pts;
  }
  function owner(pts, x) {
    let lo = 0, hi = pts.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (pts[m][0] < x) lo = m + 1; else hi = m; }
    return pts[lo % pts.length][1];
  }
  function ring(n, v, K) {
    K = K || 20000;
    const a = ringOf(n, v), b = ringOf(n + 1, v), load = new Array(n).fill(0);
    let moved = 0, movedMod = 0;
    for (let i = 0; i < K; i++) {
      const x = hash('key' + i), o = owner(a, x);
      load[o]++;
      if (owner(b, x) !== o) moved++;
      if (x % n !== x % (n + 1)) movedMod++;
    }
    const mean = K / n, max = Math.max.apply(null, load);
    return { pts: a, ptsNew: b, load: load.map(l => l / mean), maxOverMean: max / mean,
             moved: moved / K, movedMod: movedMod / K, ideal: 1 / (n + 1) };
  }

  function erlangC(c, a) {         // probability that an arrival waits, M/M/c, offered load a = lambda/mu
    let B = 1;
    for (let k = 1; k <= c; k++) B = a * B / (k + a * B);
    return c * B / (c - a * (1 - B));
  }
  function tail(c, rho, t, mu) {   // P(response time > t)
    const Cw = erlangC(c, c * rho), th = c * mu * (1 - rho);
    const both = Math.abs(th - mu) < 1e-9 ? (1 + mu * t) * Math.exp(-mu * t)
      : (th * Math.exp(-mu * t) - mu * Math.exp(-th * t)) / (th - mu);
    return (1 - Cw) * Math.exp(-mu * t) + Cw * both;
  }
  function pct(c, rho, q, svcMs) {  // q-quantile of response time in ms
    const mu = 1 / svcMs;
    let lo = 0, hi = svcMs * 1000;
    for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; if (tail(c, rho, m, mu) > 1 - q) lo = m; else hi = m; }
    return (lo + hi) / 2;
  }
  function queue(c, rho, svcMs) {
    svcMs = svcMs || 10;
    return { wait: erlangC(c, c * rho), p50: pct(c, rho, 0.5, svcMs), p99: pct(c, rho, 0.99, svcMs),
             p99single: pct(1, rho, 0.99, svcMs) };
  }
  return { DAU, UPL, capacity, ring, queue, pct, hash };
})();
if (typeof module !== 'undefined') module.exports = BsdModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const M = BsdModels, $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', red: '#c4473a', amber: '#d48a1e', green: '#3a8a4f' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });
  const fmt = v => v >= 1e6 ? (v / 1e6).toFixed(v >= 1e7 ? 0 : 1) + 'M' : v >= 1e4 ? Math.round(v / 1e3) + 'k' : v >= 1000 ? (v / 1e3).toFixed(1) + 'k'
    : v >= 100 ? Math.round(v).toString() : v >= 10 ? v.toFixed(0) : v >= 1 ? v.toFixed(1) : v.toFixed(2);

  (() => {                                          // Figure 1.3 capacity estimate
    const g = $('cap-dyn'); if (!g) return;
    function draw() {
      const dau = M.DAU[+$('cap-dau').value], up = M.UPL[+$('cap-up').value];
      const views = +$('cap-views').value, mb = +$('cap-mb').value, peak = +$('cap-peak').value;
      out('cap-dau', dau >= 1 ? dau + 'M' : dau * 1000 + 'k'); out('cap-up', up); out('cap-views', views);
      out('cap-mb', mb.toFixed(1) + ' MB'); out('cap-peak', '×' + peak);
      const m = M.capacity({ dau, up, views, mb, peak });
      clear(g);
      const rows = [
        ['Uploads/s at peak', m.wPeak, '', m.wPeak < 1000 ? 'one database primary is plenty' : m.wPeak < 10000 ? 'one big primary, batch the writes' : 'partition the writes (Chapter 7)'],
        ['Photo views/s at peak', m.rPeak, '', m.rPeak < 1000 ? 'origin can serve them' : 'CDN and cache in front (Chapters 3, 4)'],
        ['API requests/s at peak', m.apiPeak, '', m.servers + ' app servers at ~500 req/s each (50 % headroom)'],
        ['Photo storage per year', m.tbYear, ' TB', m.tbYear < 10 ? 'fits a few disks; still object storage' : 'object storage, never the database'],
        ['Egress at peak', m.gbps, ' Gbit/s', m.gbps < 10 ? 'a few servers can push it' : 'needs a CDN; one origin NIC is 10–25 Gbit/s'],
        ['Metadata per year', m.metaGB, ' GB', m.metaGB < 1000 ? 'fits one PostgreSQL node (+ replicas)' : 'plan sharding by user_id']];
      const X0 = 150, X1 = 330, L = v => Math.max(0, Math.min(1, (Math.log10(Math.max(v, 1e-3)) + 1) / 8));
      [-1, 0, 1, 2, 3, 4, 5, 6, 7].forEach((e, i) => {
        const x = X0 + (i / 8) * (X1 - X0);
        g.appendChild(mk('line', { x1: x, y1: 14, x2: x, y2: 172, stroke: COL.line, 'stroke-width': 0.5, 'stroke-dasharray': '2 3' }));
        txt(g, x, 184, e < 0 ? '0.1' : e < 3 ? String(Math.pow(10, e)) : e < 6 ? Math.pow(10, e - 3) + 'k' : Math.pow(10, e - 6) + 'M', { 'font-size': 5.8, fill: COL.muted });
      });
      txt(g, 240, 194, 'log scale', { 'font-size': 5.8, fill: COL.muted });
      rows.forEach((r, i) => {
        const y = 18 + i * 26;
        txt(g, X0 - 6, y + 8, r[0], { 'text-anchor': 'end', 'font-size': 6.3 });
        g.appendChild(mk('rect', { x: X0, y, width: Math.max(1, L(r[1]) * (X1 - X0)), height: 11, rx: 1.5, fill: '#e3f1f1', stroke: COL.teal, 'stroke-width': 0.7 }));
        txt(g, X0 + L(r[1]) * (X1 - X0) + 4, y + 8.5, fmt(r[1]) + r[2], { 'text-anchor': 'start', 'font-weight': 600, 'font-size': 6.3 });
        txt(g, 384, y + 8.5, r[3], { 'text-anchor': 'start', 'font-size': 6.1, fill: COL.muted });
      });
      $('cap-read').textContent = `${fmt(dau * 1e6)} daily users uploading ${up} photos a day and viewing ${views}: ` +
        `${fmt(m.wAvg)} uploads/s and ${fmt(m.rAvg)} views/s on average, ${fmt(m.wPeak)} and ${fmt(m.rPeak)} at peak. ` +
        `Read-to-write ratio ${fmt(views / up)}:1, so the read path decides the design.`;
    }
    on(['cap-dau', 'cap-up', 'cap-views', 'cap-mb', 'cap-peak'], draw); draw();
  })();

  (() => {                                          // Figure 7.2 consistent hashing
    const g = $('ring-dyn'); if (!g) return;
    const PAL = ['#0f8b8d', '#d48a1e', '#6b5ca5', '#c4473a', '#3a8a4f', '#1f3a5f', '#b5651d', '#2a7fb8', '#8a3a6b', '#7a8a2a', '#4a4a4a', '#c06a9a', '#5a9a9a'];
    const VN = [1, 2, 5, 10, 20, 50, 100, 200];
    function draw() {
      const n = +$('ring-n').value, v = VN[+$('ring-v').value], add = $('ring-add').checked;
      out('ring-n', n + ' nodes'); out('ring-v', v + (v === 1 ? ' point' : ' points') + ' per node');
      const m = M.ring(n, v);
      clear(g);
      const cx = 118, cy = 112, R = 88, A = x => x / 4294967296 * 2 * Math.PI - Math.PI / 2;
      g.appendChild(mk('circle', { cx, cy, r: R, fill: 'none', stroke: COL.line, 'stroke-width': 6 }));
      const pts = add ? m.ptsNew : m.pts;
      for (let i = 0; i < pts.length; i++) {         // arc owned by each point: from previous point to this one
        const a0 = A(pts[(i - 1 + pts.length) % pts.length][0]) - (i === 0 ? 2 * Math.PI : 0), a1 = A(pts[i][0]);
        const large = a1 - a0 > Math.PI ? 1 : 0, o = pts[i][1];
        g.appendChild(mk('path', { d: `M ${cx + R * Math.cos(a0)} ${cy + R * Math.sin(a0)} A ${R} ${R} 0 ${large} 1 ${cx + R * Math.cos(a1)} ${cy + R * Math.sin(a1)}`,
          fill: 'none', stroke: o === n ? '#111' : PAL[o % PAL.length], 'stroke-width': 6 }));
      }
      txt(g, cx, cy - 4, 'hash ring', { 'font-size': 6.6, 'font-weight': 600 });
      txt(g, cx, cy + 6, '0 … 2³² − 1', { 'font-size': 6, fill: COL.muted });
      txt(g, cx, 224, add ? 'black arcs: what the added node takes over' : 'arc colour = node that owns the keys', { 'font-size': 6, fill: COL.muted });
      const bx = 250, bw = 340, by0 = 30, by1 = 180, ymax = 2.4, Y = r => by1 - Math.min(r, ymax) / ymax * (by1 - by0);
      [0, 0.5, 1, 1.5, 2].forEach(r => { g.appendChild(mk('line', { x1: bx, y1: Y(r), x2: bx + bw, y2: Y(r), stroke: r === 1 ? COL.ink : COL.line, 'stroke-width': r === 1 ? 0.8 : 0.5, 'stroke-dasharray': r === 1 ? '' : '2 3' }));
        txt(g, bx - 4, Y(r) + 2, Math.round(r * 100) + ' %', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }); });
      txt(g, bx + bw / 2, 16, 'keys per node, % of the fair share (20 000 keys)', { 'font-size': 6.4, 'font-weight': 600 });
      const w = bw / n;
      m.load.forEach((r, i) => {
        g.appendChild(mk('rect', { x: bx + i * w + w * 0.15, y: Y(r), width: w * 0.7, height: by1 - Y(r), fill: PAL[i % PAL.length], opacity: 0.85 }));
        txt(g, bx + i * w + w / 2, by1 + 9, 'N' + (i + 1), { 'font-size': 5.8, fill: COL.muted });
      });
      txt(g, bx + bw / 2, 206, `busiest node: ${Math.round(m.maxOverMean * 100)} % of fair share`, { 'font-size': 6.4, fill: m.maxOverMean > 1.3 ? COL.red : COL.ink, 'font-weight': 600 });
      $('ring-read').textContent = `Adding node ${n + 1} moves ${(m.moved * 100).toFixed(1)} % of the keys on the ring (ideal ${(m.ideal * 100).toFixed(1)} %); ` +
        `hash mod N would move ${(m.movedMod * 100).toFixed(0)} %. With ${v} point${v === 1 ? '' : 's'} per node the busiest node holds ${(m.maxOverMean).toFixed(2)}× its fair share.`;
    }
    on(['ring-n', 'ring-v', 'ring-add'], draw); draw();
  })();

  (() => {                                          // Figure 10.2 queueing
    const g = $('q-dyn'); if (!g) return;
    const CS = [1, 2, 4, 8, 16, 32];
    function draw() {
      const c = CS[+$('q-c').value], rho = +$('q-rho').value / 100;
      out('q-c', c === 1 ? '1 server' : c + ' servers'); out('q-rho', Math.round(rho * 100) + ' %');
      clear(g);
      const x0 = 60, x1 = 585, y0 = 16, y1 = 180, ymax = 300;
      const X = r => x0 + r * (x1 - x0), Y = v => y1 - Math.min(v, ymax) / ymax * (y1 - y0);
      [0, 50, 100, 150, 200, 250, 300].forEach(v => { g.appendChild(mk('line', { x1: x0, y1: Y(v), x2: x1, y2: Y(v), stroke: COL.line, 'stroke-width': 0.5, 'stroke-dasharray': '2 3' }));
        txt(g, x0 - 4, Y(v) + 2, v + ' ms', { 'text-anchor': 'end', 'font-size': 5.8, fill: COL.muted }); });
      [0, 0.2, 0.4, 0.6, 0.8, 1].forEach(r => txt(g, X(r), y1 + 10, Math.round(r * 100) + ' %', { 'font-size': 5.8, fill: COL.muted }));
      txt(g, (x0 + x1) / 2, y1 + 22, 'utilisation of the servers (arrival rate ÷ capacity)', { 'font-size': 6.2, fill: COL.muted });
      const curve = (cc, col, dash) => {
        const pts = [];
        for (let r = 0.02; r <= 0.985; r += 0.01) pts.push(X(r) + ',' + Y(M.pct(cc, r, 0.99, 10)));
        g.appendChild(mk('polyline', { points: pts.join(' '), fill: 'none', stroke: col, 'stroke-width': 1.5, 'stroke-dasharray': dash || '' }));
      };
      curve(1, COL.amber, '4 2');
      if (c > 1) curve(c, COL.teal);
      const q = M.queue(c, rho, 10);
      g.appendChild(mk('circle', { cx: X(rho), cy: Y(q.p99), r: 3.2, fill: COL.red }));
      if (c > 1) g.appendChild(mk('circle', { cx: X(rho), cy: Y(q.p99single), r: 3.2, fill: COL.amber }));
      txt(g, x0 + 6, 26, `teal: ${c} servers sharing one queue · amber dashed: one server, or ${c > 1 ? c + ' separate queues with random routing' : 'separate queues'}`, { 'text-anchor': 'start', 'font-size': 6.2 });
      txt(g, x0 + 6, 36, 'p99 response time, service time 10 ms (exponential)', { 'text-anchor': 'start', 'font-size': 6, fill: COL.muted });
      $('q-read').textContent = `At ${Math.round(rho * 100)} % utilisation: p99 = ${q.p99.toFixed(0)} ms with ${c} server${c > 1 ? 's' : ''} sharing one queue ` +
        `(p50 ${q.p50.toFixed(0)} ms, ${(q.wait * 100).toFixed(0)} % of requests wait)` + (c > 1 ? `; ${c} separate queues with random routing: p99 ≈ ${q.p99single.toFixed(0)} ms.` : '.');
    }
    on(['q-c', 'q-rho'], draw); draw();
  })();
});
