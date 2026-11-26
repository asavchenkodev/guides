// Numbers quoted in Sections 15.3 and 16.2. Run: node experiments/check_interactive.js
const M = require('../interactive.js');
const r = M.ce([2, 1, 0.1], 1, 0); console.log('CE', r.p.map(v => v.toFixed(3)), r.nats.toFixed(3), r.grad.map(v => v.toFixed(3)));
for (const T of [0.5, 2, 4]) console.log('T', T, M.softmax([2, 1, 0.1], T).map(v => v.toFixed(3)));
for (const k of [0, 1, 2, 3]) { const n = M.nRequired(1e-4, 0.95, k); console.log(`k=${k} n=${n} pass@target ${M.passProb(n,k,1e-4).toFixed(3)} @1/3 ${M.passProb(n,k,1e-4/3).toFixed(3)} @1/10 ${M.passProb(n,k,1e-5).toFixed(3)}`); }
console.log('99% k=0', M.nRequired(1e-4, 0.99, 0));
