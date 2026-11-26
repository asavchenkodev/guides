// Numbers quoted in Sections 1.1, 3.3 and 5.4. Run: node book/tools/write/algorithms/experiments/check_interactive.js
const M = require('../interactive.js');
for (const k of [3, 6, 9]) console.log('n=1e' + k + ': ' + M.growth(Math.pow(10, k)).map(r => r.id + ' ' + r.label).join(' | '));
for (const kind of ['good', 'bad']) for (const mode of ['linear', 'chain']) for (const n of [10, 15, 18]) {
  const r = M.hashTable(n, mode, kind);
  console.log(`hash ${kind} ${mode} n=${n} load=${r.load.toFixed(2)} avg=${r.avg.toFixed(2)} worst=${r.worst}`);
}
console.log('homes good', M.KEYS.map(k => M.hash(k, 'good')).join(','));
for (const a of ['bfs', 'dfs', 'dijkstra', 'astar']) {
  const r = M.search(a);
  console.log(`${a}: expanded ${r.order.length} of ${r.openCells}, moves ${r.steps}, cost ${r.pathCost}`);
}
