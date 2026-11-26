// Numbers quoted in Sections 2.2 and 8.3 and the data of Figure 2.1.
// Run: node book/tools/write/classical-ml/experiments/check_interactive.js
const fs = require('fs'), path = require('path');
const M = require('../interactive.js');
const bv = [];
for (let d = 1; d <= 14; d++) { const r = M.biasVariance(d, 0, 300); bv.push([d, +r.bias2.toFixed(4), +r.variance.toFixed(4), +r.total.toFixed(4)]); }
bv.forEach(r => console.log(`deg ${r[0]}: bias2 ${r[1]} var ${r[2]} total ${r[3]}`));
for (const lam of [1e-6, 1e-4, 1e-3, 1e-2, 1e-1]) { const r = M.biasVariance(12, lam, 300); console.log(`deg 12 lam ${lam}: bias2 ${r.bias2.toFixed(4)} var ${r.variance.toFixed(4)} total ${r.total.toFixed(4)}`); }
for (const [d, l] of [[1, -9], [3, -9], [5, -9], [12, -9], [12, -3], [12, -1]]) {
  const m = M.polyModel({ deg: d, loglam: l, seed: 1 }); console.log(`seed1 deg ${d} loglam ${l}: train ${m.trainRmse.toFixed(3)} test ${m.testRmse.toFixed(3)}`);
}
fs.writeFileSync(path.join(__dirname, 'out', 'bv.json'), JSON.stringify(bv));
const H = JSON.parse(fs.readFileSync(path.join(__dirname, 'out', 'scores.json')));
for (const prev of [null, 0.05, 0.01, 0.005]) {
  const c = M.curves(H, prev); console.log(`prev ${prev || 'measured'}: base ${c.base.toFixed(4)} AUC ${c.auc.toFixed(4)} AP ${c.ap.toFixed(4)}`);
  for (const t of [0.1, 0.2, 0.3, 0.5]) { const p = M.at(H, prev, t); console.log(`   t ${t}: precision ${p.prec.toFixed(3)} recall ${p.tpr.toFixed(3)} fpr ${p.fpr.toFixed(3)} flagged/10k ${Math.round((p.tp + p.fp) / (p.tp + p.fp + p.fn + p.tn) * 1e4)}`); }
}
