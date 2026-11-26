// Numbers quoted in Sections 3.3, 6.3 and 8.2. Run: node book/tools/write/financial-ml/experiments/check_interactive.js
const M = require('../interactive.js');
for (const [s, thin] of [[500, false], [2000, false], [5000, false], [10000, false], [5000, true], [3000, true]]) {
  const w = M.walk(s, thin); console.log(`walk ${s} ${thin ? 'thin' : 'normal'}: levels ${w.levels} vwap ${w.vwap.toFixed(4)} slip ${w.slipMidBp.toFixed(2)} bp (half-spread ${w.halfSpreadBp.toFixed(2)}) newAsk ${w.newAsk} unfilled ${w.unfilled}`);
}
for (const p of [{ q: 0, gamma: 0.1, sigma: 2, tau: 1 }, { q: 5, gamma: 0.1, sigma: 2, tau: 1 }, { q: 5, gamma: 0.1, sigma: 2, tau: 0.1 }, { q: 0, gamma: 0.1, sigma: 2, tau: 0 }]) {
  const a = M.as(p); console.log(`AS ${JSON.stringify(p)}: r ${a.r.toFixed(2)} spread ${a.spread.toFixed(2)} bid ${a.bid.toFixed(2)} ask ${a.ask.toFixed(2)} lb ${a.lb.toFixed(1)} la ${a.la.toFixed(1)}`);
}
for (const [n, years, sr] of [[1, 5, 1.0], [100, 5, 1.0], [100, 5, 1.5], [1000, 5, 1.5], [144, 4, 1.06], [12, 6, 2.92]]) {
  const b = M.bestOf({ n, years, sr }); console.log(`bestOf n=${n} years=${years} sr=${sr}: eBest ${b.eBest.toFixed(2)} pNoise ${(b.pNoise * 100).toFixed(1)}% single ${(b.single * 100).toFixed(2)}% need95 ${b.need95.toFixed(2)}`);
}
