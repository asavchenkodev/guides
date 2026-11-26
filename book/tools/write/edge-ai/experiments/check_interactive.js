// Numbers quoted in Section 12.7 (Figure 12.4). Run: node book/tools/write/edge-ai/experiments/check_interactive.js
const M = require('../interactive.js');
for (const [n, skew, a, c] of [[4, 8, 1.5, 3], [4, 0, 1.5, 3], [4, 25, 1.5, 3], [4, 0, 0.3, 3], [8, 0, 1.5, 3]]) {
  const m = M.model({ n, skew, a, c });
  console.log(`n=${n} skew=${skew} a=${a} c=${c}: per-camera worst ${m.perWorst.toFixed(1)} mean ${m.perMean.toFixed(1)} busy ${m.perBusy.toFixed(1)} | batch worst ${m.batWorst.toFixed(1)} mean ${m.batMean.toFixed(1)} busy ${m.batBusy.toFixed(1)}`);
}
