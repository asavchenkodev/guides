// Numbers quoted in Sections 5.4 and 10.3. Run: node book/tools/write/software-quality/experiments/check_interactive.js
const M = require('../interactive.js');
for (const sel of [['smoke'], ['de_small', 'free', 'express'], ['de_small', 'free', 'express', 'boundary'], ['de_small','boundary','express']]) {
  const r = M.mutation(sel); console.log(sel.join('+'), 'cov', r.covered + '/' + r.total, 'killed', r.killed + '/' + r.mutants);
}
for (const pn of [0.0075, 0.01, 0.02, 1.0]) for (const f of [0.005, 0.01, 0.05, 0.25, 0.5]) {
  const r = M.canary(f, pn);
  console.log(`pNew=${pn} f=${f}: n=${r.n.toFixed(1)} t=${r.t / 60}min missed=${r.missed} extra=${r.extra == null ? '-' : r.extra.toFixed(1)}`);
}
