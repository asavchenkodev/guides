// Numbers quoted in Sections 1.4 and 3.2. Run: node book/tools/write/perception-tasks/experiments/check_interactive.js
const M = require('../interactive.js');
console.log('Leaderboard noise (p=0.5, rho=0.6):');
for (const [n, gap, seed] of [[5000, 0.5, 0], [5000, 0.5, 0.2], [20000, 0.5, 0.2], [100000, 0.3, 0], [1000, 1.0, 0.2]]) {
  const r = M.gapNoise({ n, gap, seed });
  console.log(`  n=${n} gap=${gap} seed=${seed}: +-95% ${(1.96 * r.s).toFixed(2)} (sample ${(1.96 * r.sSample).toFixed(2)}, seed ${(1.96 * r.sSeed).toFixed(2)}), P(wrong order)=${(100 * r.pWrong).toFixed(1)}%`);
}
console.log('Tracking through an occlusion:');
for (const [tau, occ, maxAge] of [[0.5, 12, 3], [0.5, 12, 30], [0.5, 20, 3], [0.2, 12, 3], [0.6, 6, 3], [0.5, 4, 3]]) {
  const r = M.run({ tau, occ, maxAge });
  const f = s => `B ids ${s.B.ids}, idsw ${s.idsw}, false ${s.falseTracks}`;
  console.log(`  tau=${tau} occ=${occ} maxAge=${maxAge}: SORT [${f(r.sSort)}]  BYTE [${f(r.sByte)}]`);
}
