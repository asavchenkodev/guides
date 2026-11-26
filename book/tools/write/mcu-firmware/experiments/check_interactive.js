// Numbers quoted in Section 5.3 (Figure 5.3). Run: node book/tools/write/mcu-firmware/experiments/check_interactive.js
const M = require('../interactive.js');
const cases = [[25, 'higher'], [40, 'higher'], [40, 'equal'], [40, 'lower'], [95, 'higher'], [100, 'equal'], [130, 'equal']];
for (const [tB, rel] of cases) {
  const m = M.model({ tA: 20, dA: 60, tB, dB: 30, rel });
  console.log(`tB=${tB} ${rel.padEnd(6)} latency B=${m.latencyB} cycles end=${m.end}: ${m.what}`);
}
