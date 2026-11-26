// Numbers quoted in Sections 7.2, 10.2 and 11.1. Run: node check_interactive.js
const M = require('../interactive.js');
for (const rear of [25, 40, 60]) for (const T of [3, 4, 5, 6, 8]) {
  const r = M.laneChange({ T, rearGap: rear, leadGap: 40 });
  console.log(`rear ${rear} T=${T}: aMax ${r.aMax.toFixed(2)} minLead ${r.minLead.toFixed(1)} tEnter ${r.tEnter.toFixed(2)} gapEnter ${r.gapEnter.toFixed(1)} aRear ${r.aRear.toFixed(2)} ok ${r.ok}`);
}
for (const v of [27.8]) for (const delay of [0, 0.1, 0.2, 0.3]) for (const ld of [5, 10, 20, 30, 50]) {
  const r = M.purePursuit({ ld, delay, v });
  console.log(`v ${v} delay ${delay} ld ${ld}: rms ${r.rms.toFixed(3)} max ${r.maxErr.toFixed(2)} over ${r.maxOver.toFixed(2)} aMax ${r.aMax.toFixed(2)} unstable ${r.unstable}`);
}
for (const v of [10]) for (const ld of [3, 5, 10]) { const r = M.purePursuit({ ld, delay: 0.1, v }); console.log(`v10 ld ${ld}: rms ${r.rms.toFixed(3)} over ${r.maxOver.toFixed(2)} unstable ${r.unstable}`); }
const v = 100 / 3.6; console.log('rss 100', M.rss(v, v, 0.5, 2, 4, 8).toFixed(1), 'rho1', M.rss(v, v, 1, 2, 4, 8).toFixed(1));
