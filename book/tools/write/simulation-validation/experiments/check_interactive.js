// Numbers quoted in Sections 9.3, 10.2 and 10.3. Run: node book/tools/write/simulation-validation/experiments/check_interactive.js
const M = require('../interactive.js');
const ms = (a, b) => (a === null || b === null) ? '-' : ((b - a) * 1000).toFixed(0);
const show = p => { const m = M.run(p); console.log(JSON.stringify(p), m.collided ? 'FAIL impact ' + m.vImpact.toFixed(1) + ' km/h' : 'PASS gap ' + (m.minGap === null ? 'clear' : m.minGap.toFixed(2) + ' m'),
  '| trigger dist', m.trigDist.toFixed(1), 'm | walk->visible', ms(m.tWalk, m.tVis), '| ->confirmed', ms(m.tVis, m.tConf), '| ->track out', ms(m.tConf, m.tOut), '| ->brake req', ms(m.tOut, m.tReq), '| req->stop', m.tStop === null ? '-' : (m.tStop - m.tReq).toFixed(2) + ' s'); };
console.log('== single runs (defaults: 30 Hz camera, 3-frame confirmation, 100 ms latency, mu 0.9, AEB at TTC 1.4 s)');
[[{ vEgo: 40 }], [{ vEgo: 60 }], [{ vEgo: 40, vPed: 8 }], [{ vEgo: 50, vPed: 8 }], [{ vEgo: 40, vPed: 8, latency: 300 }], [{ vEgo: 40, mu: 0.5 }]].forEach(a => show(a[0]));
const sp = [10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60], la = [0, 50, 100, 150, 200, 250, 300, 350, 400];
console.log('== sweeps, 11 speeds x 9 latencies = 99 concrete scenarios');
for (const [vPed, confirm, mu] of [[5, 3, 0.9], [8, 3, 0.9], [8, 1, 0.9], [8, 6, 0.9], [5, 3, 0.6], [5, 3, 0.5]]) {
  const g = M.sweep({ vPed, confirm, mu }, sp, la).flat();
  const f = g.filter(m => m.collided);
  console.log(`child ${vPed} km/h, confirm ${confirm}, mu ${mu}: ${f.length} fail` + (f.length ? `, worst impact ${Math.max(...f.map(m => m.vImpact)).toFixed(0)} km/h` : `, smallest gap ${Math.min(...g.filter(m => m.minGap !== null).map(m => m.minGap)).toFixed(1)} m`));
}
console.log('== determinism, borderline case child 8 km/h, ego 45 km/h, 100 ms');
const base = { vEgo: 45, vPed: 8, latency: 100 };
const stat = arr => { const f = arr.filter(m => m.collided); const gaps = arr.filter(m => !m.collided && m.minGap !== null).map(m => m.minGap);
  return `${f.length}/${arr.length} collide` + (f.length ? `, impact ${Math.min(...f.map(m => m.vImpact)).toFixed(1)}-${Math.max(...f.map(m => m.vImpact)).toFixed(1)} km/h` : '') + (gaps.length ? `, gaps ${Math.min(...gaps).toFixed(2)}-${Math.max(...gaps).toFixed(2)} m` : ''); };
const N = 1000, R = M.rng(12345);
console.log('lockstep, same seed x1000:      ', stat(Array.from({ length: N }, () => M.run(Object.assign({ seed: 7 }, base)))));
console.log('lockstep, seeds 1..1000:        ', stat(Array.from({ length: N }, (_, i) => M.run(Object.assign({ seed: i + 1 }, base)))));
console.log('free-running (phase 0-33 ms, latency jitter +-30 ms, 3% frame drops), detection seed 7, timing random:\n ',
  stat(Array.from({ length: N }, (_, i) => M.run(Object.assign({}, base, { seed: 7, phase: R() * 33, jitter: 60, drop: 0.03, timingSeed: i })))));
