// Numbers quoted in Section 12.5 (supervision staffing). Run: node book/tools/write/standards-regulations/experiments/check_interactive.js
const M = require('../interactive.js');
const base = { r: 0.5, h: 4, t: 2, hours: 16 };
for (const [n, c] of [[10, 1], [20, 1], [25, 1], [40, 2], [40, 3], [80, 3], [80, 4], [120, 5]]) {
  const m = M.model(Object.assign({ n, c }, base));
  console.log(`n=${n} c=${c}: A=${m.A.toFixed(2)} rho=${(m.rho*100).toFixed(0)}% Pwait=${(m.pw*100).toFixed(1)}% Wq=${m.stable ? m.wq.toFixed(2) : 'inf'} min P(>2min)=${(m.pLate*100).toFixed(1)}% strand=${m.stable ? Math.round(m.strandMin) : 'inf'} need=${M.minStaff(Object.assign({ n }, base), 0.05)} cap(c)=${M.maxFleet(Object.assign({ c }, base), 0.05)}`);
}
for (const c of [1, 2, 3, 4, 6, 8]) console.log(`c=${c}: max fleet at 5% = ${M.maxFleet(Object.assign({ c }, base), 0.05)}  (per supervisor ${(M.maxFleet(Object.assign({ c }, base), 0.05)/c).toFixed(1)})`);
// burst: weather event doubles rate for whole fleet
for (const r of [0.5, 1.0, 1.5]) { const m = M.model({ n: 80, c: 4, r, h: 4, t: 2 }); console.log(`burst r=${r} n=80 c=4: rho=${(m.rho*100).toFixed(0)}% Wq=${m.stable ? m.wq.toFixed(2) : 'inf'} P(>2)=${(m.pLate*100).toFixed(1)}%`); }
