// Numbers quoted in Sections 1.3, 7.2 and 10.2. Run: node book/tools/write/backend-system-design/experiments/check_interactive.js
const M = require('../interactive.js');
const c = M.capacity({ dau: 10, up: 0.1, views: 50, mb: 1, peak: 3 });
console.log('capacity default:', Object.fromEntries(Object.entries(c).map(([k, v]) => [k, +v.toFixed(2)])));
const c2 = M.capacity({ dau: 100, up: 0.1, views: 50, mb: 1, peak: 3 });
console.log('capacity 100M DAU:', Object.fromEntries(Object.entries(c2).map(([k, v]) => [k, +v.toFixed(2)])));
for (const [n, v] of [[4, 1], [4, 100], [10, 1], [10, 10], [10, 100], [10, 200]]) {
  const r = M.ring(n, v);
  console.log(`ring n=${n} v=${v}: max/mean ${r.maxOverMean.toFixed(2)}, moved ${(r.moved * 100).toFixed(1)}% (ideal ${(r.ideal * 100).toFixed(1)}%), mod-N ${(r.movedMod * 100).toFixed(1)}%`);
}
for (const cc of [1, 8, 32]) for (const rho of [0.5, 0.7, 0.8, 0.9, 0.95]) {
  const q = M.queue(cc, rho, 10);
  console.log(`M/M/${cc} rho=${rho}: wait ${(q.wait * 100).toFixed(0)}%, p50 ${q.p50.toFixed(1)} ms, p99 ${q.p99.toFixed(1)} ms`);
}
