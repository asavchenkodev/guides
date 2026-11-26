/* Interactive figures of ch/algorithms.html: Figure 1.1 growth of complexity classes, Figure 3.2 hash table
   step-through (probing vs chaining, good vs bad hash), Figure 5.2 grid search (BFS, DFS, Dijkstra, A*). */
var AlgoModels = (function () {
  // ---- Figure 1.1: operations and time at 1e9 simple operations per second
  const CLASSES = [
    { id: 'O(1)', f: n => 1 },
    { id: 'O(log n)', f: n => Math.max(1, Math.log2(n)) },
    { id: 'O(n)', f: n => n },
    { id: 'O(n log n)', f: n => n * Math.max(1, Math.log2(n)) },
    { id: 'O(n²)', f: n => n * n },
    { id: 'O(n³)', f: n => n * n * n },
    { id: 'O(2ⁿ)', f: n => Math.pow(2, n) },
  ];
  function human(sec) {
    if (!isFinite(sec) || sec > 3.15e17) return 'longer than the age of the universe';
    const u = [[3.15e7, 'years'], [86400, 'days'], [3600, 'hours'], [60, 'min'], [1, 's'], [1e-3, 'ms'], [1e-6, 'µs'], [1e-9, 'ns']];
    for (const [s, name] of u) if (sec >= s) { const v = sec / s; return (v >= 100 ? v.toExponential(1).replace('e+', 'e') : v.toPrecision(v >= 10 ? 3 : 2)) + ' ' + name; }
    return '1 ns';
  }
  function growth(n, opsPerSec) {
    opsPerSec = opsPerSec || 1e9;
    return CLASSES.map(c => { const ops = c.f(n); const sec = ops / opsPerSec; return { id: c.id, ops, sec, label: human(sec) }; });
  }

  // ---- Figure 3.2: 20-slot hash table, keys are order ids (multiples of 10)
  const SLOTS = 20;
  const KEYS = [1260, 1450, 1250, 1740, 1040, 1790, 1110, 1810, 1320, 1560, 1990, 1210, 1240, 1940, 1650, 1500, 1870, 1570, 1960, 1670];
  function hash(k, kind) {
    if (kind === 'bad') return k % SLOTS;                       // identity hash: order ids ending in 0 hit 2 slots
    let h = Math.imul(k, 0x9E3779B1) >>> 0; h ^= h >>> 15; h = Math.imul(h, 0x85EBCA6B) >>> 0; h ^= h >>> 13;
    return (h >>> 0) % SLOTS;
  }
  function hashTable(n, mode, kind) {
    const keys = KEYS.slice(0, n), homes = keys.map(k => hash(k, kind));
    if (mode === 'chain') {
      const chains = Array.from({ length: SLOTS }, () => []); let total = 0;
      keys.forEach((k, i) => { chains[homes[i]].push(k); total += chains[homes[i]].length; });
      const longest = Math.max(0, ...chains.map(c => c.length));
      return { mode, keys, homes, chains, avg: n ? total / n : 0, worst: longest, load: n / SLOTS };
    }
    const slots = new Array(SLOTS).fill(null), probes = []; let total = 0, worst = 0, lastPath = [];
    keys.forEach((k, i) => {
      let j = homes[i], p = 1; const path = [j];
      while (slots[j] !== null) { j = (j + 1) % SLOTS; p++; path.push(j); }
      slots[j] = { key: k, home: homes[i], probes: p }; probes.push(p); total += p; worst = Math.max(worst, p); lastPath = path;
    });
    return { mode, keys, homes, slots, avg: n ? total / n : 0, worst, load: n / SLOTS, lastPath };
  }

  // ---- Figure 5.2: grid search
  const W = 30, H = 14, START = [2, 7], GOAL = [27, 7];
  function grid() {
    const g = [];
    for (let y = 0; y < H; y++) { g.push([]); for (let x = 0; x < W; x++) g[y].push(1); }
    for (let y = 0; y <= 12; y++) g[y][9] = 0;                  // wall with a gap in the bottom row
    for (let y = 1; y < H; y++) for (let x = 14; x <= 18; x++) g[y][x] = 5;     // mud band, free only in the top row
    return g;
  }
  function search(algo) {
    const g = grid(), id = (x, y) => y * W + x, start = id(...START), goal = id(...GOAL);
    const h = v => Math.abs(v % W - GOAL[0]) + Math.abs(Math.floor(v / W) - GOAL[1]);
    const cost = v => g[Math.floor(v / W)][v % W];
    const dist = new Map([[start, 0]]), parent = new Map(), disc = new Map([[start, 0]]), done = new Set(), order = [];
    const nbrs = v => { const x = v % W, y = Math.floor(v / W), out = [];
      for (const [dx, dy] of [[1, 0], [0, 1], [-1, 0], [0, -1]]) { const nx = x + dx, ny = y + dy;
        if (nx >= 0 && ny >= 0 && nx < W && ny < H && g[ny][nx] > 0) out.push(id(nx, ny)); }
      return out; };
    let open = [{ v: start, k: 0, s: 0 }], seq = 1;
    const popMin = () => { let b = 0; for (let i = 1; i < open.length; i++) { const a = open[i], c = open[b];
      if (a.k < c.k || (a.k === c.k && a.t < c.t) || (a.k === c.k && a.t === c.t && a.s < c.s)) b = i; }
      return open.splice(b, 1)[0]; };
    while (open.length) {
      let cur;
      if (algo === 'bfs') cur = open.shift();
      else if (algo === 'dfs') cur = open.pop();
      else cur = popMin();
      const v = cur.v; if (done.has(v)) continue;
      done.add(v); order.push(v);
      if (v === goal) break;
      let ns = nbrs(v); if (algo === 'dfs') ns = ns.slice().reverse();
      for (const u of ns) {
        if (done.has(u)) continue;
        const nd = (algo === 'bfs' || algo === 'dfs') ? dist.get(v) + 1 : dist.get(v) + cost(u);
        if (algo === 'bfs' || algo === 'dfs') { if (dist.has(u) && algo === 'bfs') continue; }
        else if (dist.has(u) && dist.get(u) <= nd) continue;
        dist.set(u, nd); parent.set(u, v); if (!disc.has(u)) disc.set(u, order.length);
        const k = algo === 'astar' ? nd + h(u) : nd;
        open.push({ v: u, k, t: algo === 'astar' ? h(u) : 0, s: seq++ });
      }
    }
    const path = []; if (done.has(goal)) { let v = goal; while (v !== undefined) { path.push(v); v = parent.get(v); } path.reverse(); }
    let pathCost = 0; for (let i = 1; i < path.length; i++) pathCost += cost(path[i]);
    let openCells = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (g[y][x] > 0) openCells++;
    return { W, H, g, start, goal, order, disc, path, steps: path.length - 1, pathCost, openCells };
  }
  return { growth, human, hashTable, hash, KEYS, SLOTS, search };
})();
if (typeof module !== 'undefined') module.exports = AlgoModels;

if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
  const $ = id => document.getElementById(id);
  const mk = (tag, a, t) => { const n = Guide.svg(tag, a); if (t != null) n.textContent = t; return n; };
  const F = 'Inter, system-ui, sans-serif', M = 'JetBrains Mono, Menlo, monospace';
  const COL = { ink: '#1f3a5f', muted: '#5b6678', line: '#b7c0cc', teal: '#0f8b8d', tealbg: '#dff1f1', red: '#c4473a', redbg: '#f8e1de', amber: '#d48a1e', amberbg: '#fbefd9', green: '#3b8f4f', greenbg: '#e3f2e5', grey: '#eef1f5', navy: '#1f3a5f', violet: '#6b4fa0' };
  const txt = (g, x, y, s, o) => g.appendChild(mk('text', Object.assign({ x, y, 'font-family': F, 'font-size': 6.4, fill: COL.ink, 'text-anchor': 'middle' }, o || {}), s));
  const rect = (g, x, y, w, h, o) => g.appendChild(mk('rect', Object.assign({ x, y, width: w, height: h }, o || {})));
  const clear = g => { while (g.firstChild) g.removeChild(g.firstChild); };
  const out = (id, s) => { const o = document.querySelector('output[for="' + id + '"]'); if (o) o.textContent = s; };
  const on = (ids, fn) => ids.forEach(id => { const e = $(id); if (e) { e.addEventListener('input', fn); e.addEventListener('change', fn); } });

  (() => {                                          // Figure 1.1
    const g = $('gr-dyn'); if (!g) return;
    const SUP = ['⁰','¹','²','³','⁴','⁵','⁶','⁷','⁸','⁹'], fmtN = k => k <= 3 ? String(Math.round(Math.pow(10, k))) : '10' + SUP[k];
    function draw() {
      const k = +$('gr-k').value, n = Math.pow(10, k);
      out('gr-k', 'n = ' + (k <= 6 ? Math.round(n).toLocaleString('en-US') : '10' + SUP[k]));
      const rows = AlgoModels.growth(n);
      clear(g);
      const x0 = 78, x1 = 470, lmin = -9, lmax = 10;           // log10 seconds axis: 1 ns .. 1e10 s (~300 years)
      const X = sec => x0 + (Math.min(lmax, Math.max(lmin, Math.log10(Math.max(sec, 1e-9)))) - lmin) / (lmax - lmin) * (x1 - x0);
      for (const [l, lab] of [[-9, '1 ns'], [-6, '1 µs'], [-3, '1 ms'], [0, '1 s'], [Math.log10(3600), '1 h'], [Math.log10(3.15e7), '1 yr']]) {
        const x = X(Math.pow(10, l));
        g.appendChild(mk('line', { x1: x, y1: 14, x2: x, y2: 172, stroke: COL.line, 'stroke-width': 0.5, 'stroke-dasharray': '2 2' }));
        txt(g, x, 182, lab, { fill: COL.muted, 'font-size': 6 });
      }
      const budget = X(0.1);
      g.appendChild(mk('line', { x1: budget, y1: 10, x2: budget, y2: 172, stroke: COL.amber, 'stroke-width': 1 }));
      txt(g, budget, 8, '100 ms request budget', { fill: COL.amber, 'font-size': 6 });
      rows.forEach((r, i) => {
        const y = 18 + i * 22, w = Math.max(1.5, X(r.sec) - x0), over = r.sec > 0.1;
        txt(g, x0 - 6, y + 10, r.id, { 'text-anchor': 'end', 'font-family': M, 'font-size': 6.6 });
        rect(g, x0, y, w, 14, { fill: over ? COL.redbg : COL.tealbg, stroke: over ? COL.red : COL.teal, 'stroke-width': 0.8, rx: 2 });
        txt(g, Math.min(x0 + w, x1) + 5, y + 10, r.label, { 'text-anchor': 'start', fill: over ? COL.red : COL.ink });
      });
      txt(g, 300, 194, 'time at 10⁹ simple operations per second (log scale)', { fill: COL.muted, 'font-size': 6 });
      const nlogn = rows[3], n2 = rows[4];
      $('gr-read').textContent = `n = ${fmtN(k)}: a linear pass takes ${rows[2].label}, n log n (a good sort) ${nlogn.label}, n² (comparing every pair) ${n2.label}` +
        (k >= 2 ? `, and 2ⁿ ${rows[6].label}.` : '.') + ' Everything right of the amber line misses a typical web request budget.';
    }
    on(['gr-k'], draw); draw();
  })();

  (() => {                                          // Figure 3.2
    const g = $('ht-dyn'); if (!g) return;
    function draw() {
      const n = +$('ht-n').value, mode = $('ht-mode').value, kind = $('ht-hash').value;
      out('ht-n', n + (n === 1 ? ' key' : ' keys'));
      const m = AlgoModels.hashTable(n, mode, kind), S = AlgoModels.SLOTS;
      clear(g);
      const x0 = 30, cw = 27, y0 = 26;
      txt(g, 300, 10, (kind === 'bad' ? 'hash(k) = k mod 20' : 'hash(k) = mix(k) mod 20') + (n ? '   ·   last insert: ' + m.keys[n - 1] + ' → home slot ' + m.homes[n - 1] : ''), { fill: COL.muted, 'font-size': 6.4 });
      for (let i = 0; i < S; i++) {
        const x = x0 + i * cw;
        txt(g, x + cw / 2, y0 - 4, String(i), { fill: COL.muted, 'font-size': 5.8 });
        if (mode === 'chain') {
          rect(g, x + 1, y0, cw - 2, 14, { fill: COL.grey, stroke: COL.line, 'stroke-width': 0.7, rx: 1.5 });
          const c = m.chains[i];
          if (c.length) txt(g, x + cw / 2, y0 + 10, '•', { fill: COL.ink });
          c.forEach((k, d) => {
            const y = y0 + 22 + d * 18, last = k === m.keys[n - 1];
            if (d < 7) {
              g.appendChild(mk('line', { x1: x + cw / 2, y1: y - 8, x2: x + cw / 2, y2: y, stroke: COL.muted, 'stroke-width': 0.7 }));
              rect(g, x + 1, y, cw - 2, 13, { fill: last ? COL.amberbg : (d === 0 ? COL.tealbg : d < 3 ? COL.amberbg : COL.redbg), stroke: last ? COL.amber : COL.line, 'stroke-width': last ? 1.2 : 0.7, rx: 1.5 });
              txt(g, x + cw / 2, y + 9, String(k), { 'font-family': M, 'font-size': 5.8 });
            } else if (d === 7) txt(g, x + cw / 2, y + 9, '+' + (c.length - 7), { fill: COL.red, 'font-size': 6 });
          });
        } else {
          const s = m.slots[i], last = s && s.key === m.keys[n - 1];
          const fill = !s ? '#ffffff' : s.probes === 1 ? COL.tealbg : s.probes <= 3 ? COL.amberbg : COL.redbg;
          rect(g, x + 1, y0, cw - 2, 26, { fill, stroke: last ? COL.amber : COL.line, 'stroke-width': last ? 1.4 : 0.7, rx: 1.5 });
          if (s) { txt(g, x + cw / 2, y0 + 11, String(s.key), { 'font-family': M, 'font-size': 5.8 });
                   txt(g, x + cw / 2, y0 + 21, s.probes + 'p', { fill: COL.muted, 'font-size': 5.8 }); }
        }
      }
      if (mode !== 'chain' && n) {
        const p = m.lastPath;
        for (let j = 1; j < p.length; j++) {
          const a = x0 + p[j - 1] * cw + cw / 2, b = x0 + p[j] * cw + cw / 2, wrap = p[j] < p[j - 1];
          if (wrap) continue;
          g.appendChild(mk('path', { d: `M${a},${y0 + 30} Q${(a + b) / 2},${y0 + 42} ${b},${y0 + 30}`, fill: 'none', stroke: COL.amber, 'stroke-width': 1 }));
        }
        txt(g, 300, y0 + 62, 'Colour = probes needed to find the key: teal 1, amber 2–3, red 4 or more. Amber arcs: the probe sequence of the last insert.', { fill: COL.muted, 'font-size': 6 });
      }
      if (mode === 'chain') txt(g, 300, 176, 'Each bucket holds a pointer to a linked chain of heap-allocated nodes; colour = position in the chain (lookups walk it).', { fill: COL.muted, 'font-size': 6 });
      const ideal = mode === 'chain' ? 1 + m.load / 2 : 0.5 * (1 + 1 / (1 - Math.min(m.load, 0.99)));
      $('ht-read').textContent = `${n} keys in ${S} slots: load factor ${m.load.toFixed(2)}. Average ${mode === 'chain' ? 'nodes visited' : 'probes'} for a successful lookup: ${m.avg.toFixed(2)}` +
        ` (a perfectly random hash averages about ${ideal.toFixed(2)}); worst ${mode === 'chain' ? 'chain' : 'probe sequence'}: ${m.worst}.` +
        (kind === 'bad' && n > 4 ? ' The identity hash maps every id ending in 0 to slot 0 or 10, so the table degrades into two lists.' : '');
    }
    on(['ht-n', 'ht-mode', 'ht-hash'], draw); draw();
  })();

  (() => {                                          // Figure 5.2
    const g = $('gs-dyn'); if (!g) return;
    const cache = {};
    function draw() {
      const algo = $('gs-algo').value, pct = +$('gs-t').value;
      const r = cache[algo] || (cache[algo] = AlgoModels.search(algo));
      const k = Math.round(r.order.length * pct / 100);
      out('gs-t', pct + ' %');
      clear(g);
      const cs = 18, x0 = (600 - r.W * cs) / 2, y0 = 4;
      const seen = new Set(r.order.slice(0, k));
      for (let y = 0; y < r.H; y++) for (let x = 0; x < r.W; x++) {
        const v = y * r.W + x, c = r.g[y][x];
        let fill = c === 0 ? '#4a5568' : c > 1 ? '#e6d3b3' : '#ffffff';
        if (c > 0 && seen.has(v)) fill = c > 1 ? '#b9d9c9' : COL.tealbg;
        else if (c > 0 && r.disc.has(v) && r.disc.get(v) <= k && k > 0 && !seen.has(v)) fill = COL.amberbg;
        rect(g, x0 + x * cs, y0 + y * cs, cs, cs, { fill, stroke: '#d5dbe3', 'stroke-width': 0.4 });
        if (c > 1 && !seen.has(v)) txt(g, x0 + x * cs + cs / 2, y0 + y * cs + 12, '~', { fill: '#a07c3c', 'font-size': 8 });
      }
      if (k >= r.order.length && r.path.length) {
        const pts = r.path.map(v => (x0 + (v % r.W) * cs + cs / 2) + ',' + (y0 + Math.floor(v / r.W) * cs + cs / 2)).join(' ');
        g.appendChild(mk('polyline', { points: pts, fill: 'none', stroke: COL.red, 'stroke-width': 2.2, 'stroke-linejoin': 'round' }));
      }
      for (const [v, lab, col] of [[r.start, 'S', COL.navy], [r.goal, 'G', COL.red]]) {
        const cx = x0 + (v % r.W) * cs + cs / 2, cy = y0 + Math.floor(v / r.W) * cs + cs / 2;
        g.appendChild(mk('circle', { cx, cy, r: 7, fill: col }));
        txt(g, cx, cy + 3, lab, { fill: '#fff', 'font-weight': 700, 'font-size': 7.5 });
      }
      const ly = y0 + r.H * cs + 12;
      [[COL.tealbg, 'expanded'], [COL.amberbg, 'frontier (discovered, waiting)'], ['#e6d3b3', 'mud: cost 5 per cell'], ['#4a5568', 'wall']].forEach(([f, l], i) => {
        rect(g, 80 + i * 120, ly - 7, 9, 9, { fill: f, stroke: COL.line, 'stroke-width': 0.5 });
        txt(g, 93 + i * 120, ly, l, { 'text-anchor': 'start', fill: COL.muted, 'font-size': 6.2 });
      });
      const name = { bfs: 'BFS', dfs: 'DFS', dijkstra: 'Dijkstra', astar: 'A*' }[algo];
      $('gs-read').textContent = `${name}: ${k} of ${r.order.length} expansions shown (${r.openCells} open cells on the map). ` +
        (k >= r.order.length ? `Path found: ${r.steps} moves, cost ${r.pathCost} (plain cells cost 1, mud costs 5).` : 'Drag to 100 % to see the path.') +
        (algo === 'bfs' ? ' BFS minimises the number of moves and ignores the mud cost.' : algo === 'dfs' ? ' DFS finds a path, not the shortest one.' : algo === 'astar' ? ' The Manhattan-distance heuristic pulls the search towards G.' : ' Dijkstra expands in rings of equal cost.');
    }
    on(['gs-algo', 'gs-t'], draw); draw();
  })();
});
