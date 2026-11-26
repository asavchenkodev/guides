// Numbers quoted in Sections 12.2 and 12.9. Run: node book/tools/write/functional-safety/experiments/check_ml.js
const M = require('../interactive_ml.js');
const f = v => v.toExponential(2);
for (const [Mx, N] of [[3, 5], [2, 3]]) for (const K of [15, 24]) for (const r of [0.8, 0.9, 0.95]) {
  const row = [null, 3, 5, 10, 20].map(L => f(M.lateConfirm({ r, L, M: Mx, N, K })));
  console.log(`${Mx}/${N} K=${K} r=${r}: ind ${row[0]} L3 ${row[1]} L5 ${row[2]} L10 ${row[3]} L20 ${row[4]}`);
}
// Monte Carlo cross-check of the DP for one setting
function mc(r, L, Mx, N, K, n) { const q = 1 - r, a = L ? 1 - 1 / L : q, b = L ? q * (1 - a) / r : q; let late = 0;
  for (let t = 0; t < n; t++) { let prevHit = Math.random() < r, w = prevHit ? 1 : 0, ok = false; if (prevHit && Mx <= 1) ok = true;
    for (let k = 1; k < K && !ok; k++) { const pm = prevHit ? b : a; prevHit = Math.random() >= pm; w = ((w << 1) | (prevHit ? 1 : 0)) & ((1 << N) - 1);
      let c = 0, x = w; while (x) { c += x & 1; x >>= 1; } if (c >= Mx) ok = true; }
    if (!ok) late++; } return late / n; }
console.log('MC r=0.9 L=10 3/5 K=24:', mc(0.9, 10, 3, 5, 24, 400000), 'DP', f(M.lateConfirm({ r: 0.9, L: 10, M: 3, N: 5, K: 24 })));
console.log('MC r=0.9 ind 3/5 K=15:', mc(0.9, null, 3, 5, 15, 400000), 'DP', f(M.lateConfirm({ r: 0.9, L: null, M: 3, N: 5, K: 15 })));
for (const [nm, l0] of [['guardrail', 2e-3], ['takeover', 1e-4], ['near-coll', 1e-5], ['collision', 1e-6]])
  for (const reg of [0.2, 0.5]) { const p = M.power({ l0, reg, D: 1e5 }); console.log(`${nm} reg ${reg}: need ${p.need.toExponential(2)} km; power at 100k km ${p.power.toFixed(2)}`); }
