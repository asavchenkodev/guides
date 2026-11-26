/* Interactive figures of ch/gpu-cuda.html: coalescing and bank explorer (3.2), latency hiding (4.1) and the
   occupancy calculator (4.2). The rules match experiments/numbers.py (sm_87 limits, 32-byte sectors, 32 banks). */
document.addEventListener('DOMContentLoaded', () => {
  const NS = 'http://www.w3.org/2000/svg', F = 'Inter, system-ui, sans-serif', MONO = 'ui-monospace, Menlo, Consolas, monospace';
  const $ = id => document.getElementById(id);
  const mk = (tag, a, txt) => { const n = document.createElementNS(NS, tag); for (const k in a) n.setAttribute(k, a[k]); if (txt != null) n.textContent = txt; return n; };
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', grey: '#f3f6f9', paper: '#ffffff', teal: '#0f8b8d', tealD: '#0b6466',
                tealBg: '#e9f5f5', red: '#c4473a', redBg: '#fbeceb', green: '#3f8f4a', greenD: '#2f6e37', greenBg: '#f1f6ee',
                amber: '#d48a1e', amberD: '#9a5c08', amberBg: '#fdf4e6', violet: '#6a55c2', violetBg: '#efecfa', navyBg: '#eaf0f8' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.6, fill: COL.ink }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: Math.max(0, w), height: h, rx: 1.5 }, o || {})));
  const line = (g, x1, y1, x2, y2, o) => g.appendChild(mk('line', Object.assign({ x1, y1, x2, y2, stroke: COL.line, 'stroke-width': 0.5 }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const val = id => { const n = $(id); return n ? (n.type === 'checkbox' ? n.checked : parseFloat(n.value)) : 0; };

  /* ---------------------------------------------------------------- Figure 3.2: coalescing and banks */
  (() => {
    const g = $('coal-dyn');
    if (!g) return;
    function draw() {
      clear(g);
      const shared = $('coal-mode') && $('coal-mode').value === 'shared';
      const size = shared ? 4 : val('coal-size'), stride = val('coal-stride'), off = shared ? 0 : val('coal-off');
      if ($('coal-size')) $('coal-size').disabled = shared;
      if ($('coal-off')) $('coal-off').disabled = shared;
      const addr = Array.from({ length: 32 }, (_, i) => off + i * stride * size);
      // lanes
      txt(g, 10, 12, 'Lanes of one warp and the byte offset each one accesses (element ' + size + ' B, stride ' + stride + ')',
          { 'font-weight': 700, 'font-size': 6.8 });
      const lw = 16.6, lx = 12;
      addr.forEach((a, i) => {
        rect(g, lx + i * lw, 18, lw - 1.6, 16, { fill: COL.navyBg, stroke: COL.ink, 'stroke-width': 0.5 });
        txt(g, lx + i * lw + (lw - 1.6) / 2, 25, String(i), { 'font-size': 4.8, 'text-anchor': 'middle', fill: COL.muted });
        txt(g, lx + i * lw + (lw - 1.6) / 2, 32, a > 9999 ? (a / 1024).toFixed(0) + 'K' : String(a),
            { 'font-size': 4.6, 'text-anchor': 'middle', 'font-family': MONO });
      });
      if (!shared) {
        const sec = new Map();
        addr.forEach((a, i) => { for (let b = a; b < a + size; b++) { const s = Math.floor(b / 32); if (!sec.has(s)) sec.set(s, { bytes: new Set(), lanes: new Set() }); sec.get(s).bytes.add(b); sec.get(s).lanes.add(i); } });
        const keys = [...sec.keys()].sort((a, b) => a - b);
        const lines128 = new Set(keys.map(k => Math.floor(k / 4)));
        const sw = keys.length > 32 ? 8.2 : 16.6, per = keys.length > 32 ? 64 : 32;
        const pos = new Map(keys.map((k, j) => [k, j]));
        txt(g, 10, 56, 'Distinct 32-byte sectors the request touches (bar = bytes used in the sector), in address order:',
            { 'font-weight': 700, 'font-size': 6.6 });
        keys.forEach((k, j) => {
          const x = lx + (j % per) * sw, y = 104 + Math.floor(j / per) * 26;
          const used = sec.get(k).bytes.size;
          rect(g, x, y, sw - 1.6, 20, { fill: COL.paper, stroke: COL.teal, 'stroke-width': 0.6 });
          rect(g, x, y + 20 - 20 * used / 32, sw - 1.6, 20 * used / 32, { fill: used === 32 ? COL.tealBg : COL.amberBg, stroke: 'none' });
          if (sw > 10) txt(g, x + (sw - 1.6) / 2, y + 28, '#' + k, { 'font-size': 4.4, 'text-anchor': 'middle', fill: COL.muted });
        });
        addr.forEach((a, i) => {
          const j = pos.get(Math.floor(a / 32));
          const x2 = lx + (j % per) * sw + (sw - 1.6) / 2, y2 = 104 + Math.floor(j / per) * 26;
          line(g, lx + i * lw + (lw - 1.6) / 2, 35, x2, y2, { stroke: COL.teal, 'stroke-width': 0.45 });
        });
        const req = 32 * size, fetched = keys.length * 32, eff = req / fetched * 100;
        const y = keys.length > 32 ? 166 : 150;
        txt(g, 10, y, `Requested ${req} B; touched ${keys.length} sector${keys.length > 1 ? 's' : ''} = ${fetched} B in ${lines128.size} ` +
            `128-byte line${lines128.size > 1 ? 's' : ''}.  Efficiency ${eff.toFixed(1)} %.`,
            { 'font-size': 7, 'font-weight': 700, fill: eff >= 99 ? COL.greenD : eff >= 50 ? COL.amberD : COL.red });
        txt(g, 10, y + 12, keys.length <= Math.ceil(req / 32) + 1 ? 'Coalesced: neighbouring lanes read neighbouring bytes, one or a few transactions serve the warp.'
            : 'Each extra sector is another transaction; unused bytes still cost bandwidth unless the cache keeps them for a later request.',
            { 'font-size': 6.3, fill: COL.muted });
      } else {
        txt(g, 10, 56, 'Shared memory: 32 banks of 4-byte words; word w lives in bank w mod 32. Lanes stacked per bank:',
            { 'font-weight': 700, 'font-size': 6.6 });
        const banks = Array.from({ length: 32 }, () => new Map());
        addr.forEach((a, i) => { const w = a / 4, b = w % 32; if (!banks[b].has(w)) banks[b].set(w, []); banks[b].get(w).push(i); });
        let deg = 0;
        banks.forEach((m, b) => {
          const x = lx + b * lw;
          txt(g, x + (lw - 1.6) / 2, 66, String(b), { 'font-size': 4.8, 'text-anchor': 'middle', fill: COL.muted });
          let k = 0;
          m.forEach((lanes, w) => {
            const y = 70 + k * 9;
            if (k < 8) {
              const bad = m.size > 1;
              rect(g, x, y, lw - 1.6, 8, { fill: bad ? COL.redBg : COL.tealBg, stroke: bad ? COL.red : COL.teal, 'stroke-width': 0.5 });
              txt(g, x + (lw - 1.6) / 2, y + 6, lanes.length > 1 ? lanes.length + 'x' : 'L' + lanes[0],
                  { 'font-size': 4.4, 'text-anchor': 'middle', fill: bad ? COL.red : COL.tealD });
            }
            k++;
          });
          if (m.size > 8) txt(g, x + (lw - 1.6) / 2, 70 + 8 * 9 + 6, '+' + (m.size - 8), { 'font-size': 4.6, 'text-anchor': 'middle', fill: COL.red });
          deg = Math.max(deg, m.size);
        });
        const bc = stride === 0;
        txt(g, 10, 166, bc ? 'All lanes read the same word: broadcast, one access, no conflict.'
            : deg === 1 ? 'Conflict-free: every lane hits a different bank, one shared-memory cycle for the warp.'
            : `${deg}-way bank conflict: the hardware splits the request into ${deg} serialised accesses.`,
            { 'font-size': 7, 'font-weight': 700, fill: deg === 1 ? COL.greenD : deg <= 2 ? COL.amberD : COL.red });
        txt(g, 10, 178, 'Lanes that read the same word share it (shown as 2x, 3x...). Try stride 32 (a column of float tile[32][32]), then 33.',
            { 'font-size': 6.3, fill: COL.muted });
      }
    }
    ['coal-size', 'coal-mode'].forEach(id => $(id) && $(id).addEventListener('change', draw));
    Guide.range('#coal-stride', draw, v => v + (v === 1 ? ' element' : ' elements'));
    Guide.range('#coal-off', draw, v => v + ' B');
  })();

  /* ---------------------------------------------------------------- Figure 4.1: latency hiding */
  (() => {
    const g = $('lat-dyn');
    if (!g) return;
    const CYC = 640;
    function draw() {
      clear(g);
      const N = val('lat-warps'), k = val('lat-k'), L = val('lat-L');
      // simulate: each warp alternates k compute instructions and one load, then waits L cycles
      // greedy-then-oldest: keep issuing from the current warp until it stalls, then take the warp ready longest
      const st = Array.from({ length: N }, () => ({ left: k, wait: 0, since: 0 }));
      const issue = [];
      let cur = -1, busy = 0;
      for (let c = 0; c < CYC; c++) {
        st.forEach(w => { if (w.wait > 0 && --w.wait === 0) w.since = c; });
        let picked = cur >= 0 && st[cur].wait === 0 ? cur : -1;
        if (picked < 0) for (let j = 0; j < N; j++) if (st[j].wait === 0 && (picked < 0 || st[j].since < st[picked].since)) picked = j;
        issue.push(picked);
        if (picked >= 0) {
          busy++;
          const w = st[picked];
          if (w.left > 0) w.left--; else { w.wait = L; w.left = k; }
          cur = picked;
        }
      }
      const X0 = 70, X1 = 548, sx = (X1 - X0) / CYC;
      const rows = Math.min(N, 12), lh = Math.min(10, 116 / rows);
      txt(g, 10, 12, `${N} warp${N > 1 ? 's' : ''} on one scheduler: ${k} independent instructions, then a load that takes ${L} cycles`,
          { 'font-weight': 700, 'font-size': 6.8 });
      for (let w = 0; w < rows; w++) {
        const y = 20 + w * lh;
        txt(g, X0 - 4, y + lh * 0.75, 'warp ' + w, { 'font-size': 5, 'text-anchor': 'end', fill: COL.muted });
        rect(g, X0, y, X1 - X0, lh - 1.5, { fill: COL.amberBg, stroke: 'none', rx: 0.5 });
        let a = -1;
        for (let c = 0; c <= CYC; c++) {
          const on = c < CYC && issue[c] === w;
          if (on && a < 0) a = c;
          if (!on && a >= 0) { rect(g, X0 + a * sx, y, (c - a) * sx, lh - 1.5, { fill: COL.teal, stroke: 'none', rx: 0 }); a = -1; }
        }
      }
      if (N > rows) txt(g, X0, 20 + rows * lh + 6, `(${N - rows} more warps not drawn)`, { 'font-size': 5, fill: COL.muted });
      const yS = 148;
      txt(g, X0 - 4, yS + 7, 'issue slot', { 'font-size': 5.4, 'text-anchor': 'end', 'font-weight': 700 });
      rect(g, X0, yS, X1 - X0, 9, { fill: COL.redBg, stroke: COL.red, 'stroke-width': 0.4, rx: 0.5 });
      let a = -1;
      for (let c = 0; c <= CYC; c++) {
        const on = c < CYC && issue[c] >= 0;
        if (on && a < 0) a = c;
        if (!on && a >= 0) { rect(g, X0 + a * sx, yS, (c - a) * sx, 9, { fill: COL.green, stroke: 'none', rx: 0 }); a = -1; }
      }
      for (let c = 0; c <= CYC; c += 80) {
        line(g, X0 + c * sx, yS + 10, X0 + c * sx, yS + 13, { stroke: COL.muted });
        txt(g, X0 + c * sx, yS + 20, String(c), { 'font-size': 5, 'text-anchor': 'middle', fill: COL.muted });
      }
      const util = busy / CYC * 100, need = Math.ceil((k + 1 + L) / (k + 1));
      txt(g, 10, 184, `Issue-slot utilisation ${util.toFixed(0)} %.  Rule of thumb: about (k + 1 + L) / (k + 1) = ${need} warps keep the slot busy.`,
          { 'font-size': 7, 'font-weight': 700, fill: util > 95 ? COL.greenD : util > 60 ? COL.amberD : COL.red });
      txt(g, 10, 196, 'teal = this warp issues, amber = waiting for memory or for its turn; green / red row = scheduler busy / idle (cycles)',
          { 'font-size': 6, fill: COL.muted });
    }
    Guide.range('#lat-warps', draw, v => v + (v > 1 ? ' warps' : ' warp'));
    Guide.range('#lat-k', draw, v => v + ' instr.');
    Guide.range('#lat-L', draw, v => v + ' cycles');
  })();

  /* ---------------------------------------------------------------- Figure 4.2: occupancy */
  (() => {
    const g = $('occ-dyn');
    if (!g) return;
    const LIM = { warps: 48, blocks: 16, regs: 65536, smem: 164 * 1024, regUnit: 256, smemUnit: 128, smemRes: 1024 };
    function draw() {
      clear(g);
      const T = val('occ-threads'), R = val('occ-regs'), S = val('occ-smem') * 1024;
      const wpb = Math.ceil(T / 32);
      const rpw = Math.ceil(R * 32 / LIM.regUnit) * LIM.regUnit;
      const smemB = Math.ceil((S + LIM.smemRes) / LIM.smemUnit) * LIM.smemUnit;
      const lim = [
        ['warp slots (48 per SM)', Math.floor(LIM.warps / wpb), `${wpb} warps per block`],
        ['registers (64 K per SM)', Math.floor(Math.floor(LIM.regs / rpw) / wpb), `${R} per thread -> ${rpw} per warp (allocated in 256s)`],
        ['shared memory (164 KB)', S > 0 ? Math.floor(LIM.smem / smemB) : Infinity, S > 0 ? `${(smemB / 1024).toFixed(1)} KB per block incl. 1 KB reserved` : 'not used'],
        ['blocks (16 per SM)', LIM.blocks, 'hardware block slots'],
      ];
      const blocks = Math.min(...lim.map(l => l[1]));
      const warps = blocks * wpb, occ = warps / LIM.warps * 100;
      txt(g, 10, 12, 'Blocks per SM allowed by each resource (the smallest one wins):', { 'font-weight': 700, 'font-size': 6.8 });
      const X0 = 120, X1 = 330, max = 16;
      lim.forEach((l, i) => {
        const y = 20 + i * 18, n = Math.min(l[1], max), win = l[1] === blocks;
        txt(g, X0 - 4, y + 8, l[0], { 'font-size': 5.8, 'text-anchor': 'end', fill: win ? COL.red : COL.ink, 'font-weight': win ? 700 : 400 });
        rect(g, X0, y, X1 - X0, 11, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.4 });
        rect(g, X0, y, (X1 - X0) * n / max, 11, { fill: win ? COL.redBg : COL.tealBg, stroke: win ? COL.red : COL.teal, 'stroke-width': 0.6 });
        txt(g, X1 + 4, y + 8, (l[1] === Infinity ? 'no limit' : l[1] + (l[1] === 1 ? ' block' : ' blocks')) + ',  ' + l[2], { 'font-size': 5.6, fill: COL.muted });
      });
      txt(g, 10, 108, `Resident: ${blocks} block${blocks !== 1 ? 's' : ''} x ${wpb} warps = ${warps} of 48 warps  ->  occupancy ${occ.toFixed(0)} %`,
          { 'font-size': 7.2, 'font-weight': 700, fill: occ >= 66 ? COL.greenD : occ >= 33 ? COL.amberD : COL.red });
      for (let w = 0; w < 48; w++) {
        const x = 10 + w * 11.4, on = w < warps;
        const blk = Math.floor(w / wpb);
        rect(g, x, 116, 10, 14, { fill: on ? (blk % 2 ? COL.tealBg : COL.greenBg) : COL.paper, stroke: on ? (blk % 2 ? COL.teal : COL.green) : COL.line, 'stroke-width': 0.5 });
      }
      txt(g, 10, 142, 'warp slots of one SM (colours alternate per block)', { 'font-size': 5.6, fill: COL.muted });
      txt(g, 10, 156, blocks === 0 ? 'The block does not fit on an SM at all: the launch fails with "too many resources requested".'
          : 'Occupancy only needs to be high enough to hide latency (Figure 4.1); more registers per thread can be worth a lower value.',
          { 'font-size': 6.2, fill: blocks === 0 ? COL.red : COL.muted });
    }
    Guide.range('#occ-threads', draw, v => v + ' threads');
    Guide.range('#occ-regs', draw, v => v + ' regs');
    Guide.range('#occ-smem', draw, v => v + ' KB');
  })();
});
