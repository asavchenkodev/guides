// Numbers quoted in Sections 8.2 and 8.4 of the project-management chapter.
// Run: node book/tools/write/project-management/experiments/check_interactive.js
const M = require('../interactive.js');
const pc = v => (100 * v).toFixed(1) + ' %';
for (const [n, tail, buf] of [[1, 6, 0], [5, 6, 0], [5, 6, 2], [5, 6, 4], [1, 2, 0], [5, 2, 0], [8, 6, 0], [5, 12, 0], [3, 6, 0]]) {
  const m = M.milestone({ n, tail, buffer: buf });
  console.log(`n=${n} tail=${tail} buf=${buf}: pOne=${pc(m.pOne)} pAll=${pc(m.pAll)} p50=${m.p50.toFixed(2)} p80=${m.p80.toFixed(2)} buffer80=${m.buffer80.toFixed(2)} oneMean=${m.oneMean.toFixed(2)} oneP50=${M.inv(m.tri, 0.5).toFixed(2)} oneP80=${m.oneP80.toFixed(2)}`);
}
// Monte Carlo cross-check of the analytic max-of-n for n=5, tail=6
let s = 7, hits = 0; const r = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
const t = M.tri(6), N = 200000, arr = [];
for (let k = 0; k < N; k++) { let mx = 0; for (let i = 0; i < 5; i++) mx = Math.max(mx, M.inv(t, r())); arr.push(mx); if (mx <= 10) hits++; }
arr.sort((a, b) => a - b);
console.log('MC n=5 tail=6: P(on time)=' + pc(hits / N) + ' P80=' + arr[Math.floor(0.8 * N)].toFixed(2));
// PERT example: perception feature estimate 6 / 8 / 16 weeks
const p = M.pert(6, 8, 16);
console.log('PERT 6/8/16: mean=' + p.mean.toFixed(2) + ' sd=' + p.sd.toFixed(2));
// sum of 4 independent PERT tasks vs sum of most-likely
const ps = [M.pert(3, 4, 8), M.pert(5, 6, 12), M.pert(6, 8, 16), M.pert(2, 3, 6)];
const mu = ps.reduce((a, q) => a + q.mean, 0), sd = Math.sqrt(ps.reduce((a, q) => a + q.sd * q.sd, 0));
console.log('chain of 4: sum ML=' + (4 + 6 + 8 + 3) + ' sum mean=' + mu.toFixed(2) + ' sd=' + sd.toFixed(2) + ' P80~' + (mu + 0.84 * sd).toFixed(2));
