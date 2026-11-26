// Checks the numbers quoted in the chapter against the models the interactive figures use.
// Run: node check_interactive.js
const M = require('../interactive.js');
const f = v => v.toFixed(1);

console.log('--- trigger (Figure 8.2)');
for (const aMax of [18, 24, 30]) for (const pB of [5, 1000 / 120, 10, 1000 / 60]) {
  const row = ['event', 'time', 'let'].map(m => { const r = M.trigger({ mode: m, aMin: 12, aMax, pB });
    return `${m} ${f(r.min)}..${f(r.max)} mean ${f(r.mean)} jit ${f(r.jitter)}`; });
  console.log(`aMax ${aMax} pB ${f(pB)} | ` + row.join(' | '));
}

console.log('--- retry (Figure 9.2)');
for (const o of [{ layers: 3, attempts: 3, pf: 0.01 }, { layers: 3, attempts: 3, pf: 0.3 }, { layers: 3, attempts: 3, pf: 0.9 },
                 { layers: 3, attempts: 3, pf: 1 }, { layers: 3, attempts: 3, pf: 1, onlyLowest: true },
                 { layers: 3, attempts: 3, pf: 1, budget: true }, { layers: 3, attempts: 3, pf: 0.01, budget: true },
                 { layers: 3, attempts: 3, pf: 0.3, budget: true }, { layers: 4, attempts: 4, pf: 1 }, { layers: 1, attempts: 3, pf: 0.3 }]) {
  const r = M.retry(Object.assign({ tMs: 200 }, o));
  console.log(JSON.stringify(o).padEnd(62), 'load', r.load.toFixed(2), 'fail', (r.fail * 100).toFixed(3) + '%', 'worst', r.worstMs, 'ms');
}

console.log('--- latency (Figure 11.1)');
for (const o of [{}, { render: 'arrival' }, { render: 'arrival', isp: 'inline' }, { path: 'headunit' },
                 { render: 'arrival', path: 'headunit' }, { render: 'arrival', isp: 'inline', path: 'headunit' },
                 { exposure: 33 }, { exposure: 33, render: 'arrival' }, { exposure: 2 }]) {
  const r = M.latency(Object.assign({ exposure: 20, isp: 'm2m', render: 'timer', path: 'direct' }, o));
  console.log(JSON.stringify(o).padEnd(56), 'best', f(r.best), 'typ', f(r.typ), 'worst', f(r.worst), 'waits', f(r.waits));
}
const r = M.latency({ exposure: 20, isp: 'm2m', render: 'timer', path: 'direct' });
r.stages.forEach(s => console.log('  ', s.name.padEnd(52), s.v.map(f).join(' / ')));
