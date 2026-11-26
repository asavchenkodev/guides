// Numbers quoted in Sections 7.2 and 10.2. Run: node book/tools/write/python/experiments/check_interactive.js
const M = require('../interactive.js');
for (const work of ['cpu', 'io', 'cext'])
  for (const rt of ['gil', 'ft'])
    console.log(work.padEnd(5), rt.padEnd(4), [1, 2, 4, 8].map(n => `n=${n}: ${M.gilSpeedup({ n, work, rt, cores: 4 }).speedup.toFixed(2)}x`).join('  '),
      ' switches(n=4,200ms):', M.gilSim({ n: 4, work, rt, cores: 4 }).switches);
for (const k of Object.keys(M.OPS)) { const m = M.strided(k); console.log(m.expr.padEnd(30), JSON.stringify(m.shape), JSON.stringify(m.strides), m.off, m.view ? 'view' : 'copy', 'C', m.C, 'F', m.F, 'src', m.cells.map(c => c.src).join(',')); }
