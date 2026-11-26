// Numbers quoted in Sections 6.4 and 14.3. Run: node book/tools/write/senior-engineering/experiments/check_interactive.js
const M = require('../interactive.js');
const f = v => (Math.round(v * 100) / 100).toFixed(2);
console.log('# value of information (decide now vs spike); spike removes 3/4 of remaining doubt');
for (const [p, s, R] of [[0.7, 2, 4], [0.7, 2, 26], [0.9, 2, 26], [0.9, 2, 4], [0.6, 1, 10], [0.8, 3, 52]]) {
  const m = M.voi({ p, s, R });
  console.log(`p=${p} s=${s} R=${R}: now=${f(m.now)} spike=${f(m.spike)} breakeven=${f(m.breakeven)} -> ${m.choice}`);
}
console.log('# review queue M/M/c, 8 h day');
for (const [perDay, minutes, share, c] of [[6, 30, 0.5, 1], [6, 30, 0.5, 2], [7, 30, 0.5, 1], [7.5, 30, 0.5, 1], [4, 30, 0.5, 1], [6, 30, 0.5, 3], [6, 20, 0.5, 1]]) {
  const q = M.queue({ perDay, minutes, share, c });
  console.log(`n=${perDay}/day m=${minutes} share=${share} c=${c}: rho=${f(q.rho)} wq=${f(q.wq)} h (${f(q.wq * 60)} min) service=${f(q.service)} h pwait=${f(q.pwait)}`);
}
console.log('# M/M/1 wait / service time = rho/(1-rho)');
for (const r of [0.5, 0.7, 0.8, 0.9, 0.95]) console.log(`rho=${r}: Wq/S=${f(r / (1 - r))}`);
console.log('# Brooks: communication paths n(n-1)/2');
for (const n of [3, 5, 8, 10, 15]) console.log(`n=${n}: ${n * (n - 1) / 2}`);
