// Numbers quoted in Section 3.6. Run: node book/tools/write/programming-languages/experiments/check_interactive.js
const M = require('../interactive.js');
for (const gogc of [25, 50, 100, 200, 400, 800]) {
  const m = M.gc({ gogc, live: 60, rate: 3562 });   // the experiments/gc workload: ~60 MB live, 4 GB in 1.15 s
  console.log(`GOGC=${gogc}: peak ${m.peak.toFixed(0)} MB, ${m.cyclesPerSec.toFixed(0)} cycles/s, ${m.cores.toFixed(2)} cores = ${(m.cores / 4 * 100).toFixed(1)} % of 4`);
}
for (const live of [64, 512]) { const m = M.gc({ gogc: 100, live, rate: 500 }); console.log(`live ${live} MB, 500 MB/s, GOGC 100: peak ${m.peak} MB, ${m.cyclesPerSec.toFixed(1)} cycles/s, ${m.cores.toFixed(3)} cores`); }
