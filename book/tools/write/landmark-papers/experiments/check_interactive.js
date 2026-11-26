// Numbers quoted in Section 7.3 (Figure 7.1). Run: node book/tools/write/landmark-papers/experiments/check_interactive.js
const M = require('../interactive.js');
for (const d of [4, 16, 64, 256, 1024]) for (const s of [false, true]) {
  const a = M.average(d, 8, s, 300);
  console.log(`d=${d} ${s ? 'scaled  ' : 'unscaled'}: max weight ${a.maxw.toFixed(2)}, entropy ${a.H.toFixed(2)} bits, grad ${a.grad.toFixed(3)}`);
}
