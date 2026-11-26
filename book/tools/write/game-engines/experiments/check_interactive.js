// Numbers quoted in Sections 2.3 and 5.3. Run: node book/tools/write/game-engines/experiments/check_interactive.js
const M = require('../interactive.js');
const base = { frameMs: 16.7, jitter: 0.3, hz: 60, updMs: 3, renderMs: 2, maxSteps: 0, nFrames: 60 };
const cases = [
  ['60 fps display, 60 Hz sim', {}],
  ['144 fps display (6.9 ms)', { frameMs: 6.9 }],
  ['30 fps display (33 ms)', { frameMs: 33.3 }],
  ['update 18 ms > step, no cap', { updMs: 18 }],
  ['update 18 ms, cap 4', { updMs: 18, maxSteps: 4 }],
  ['update 12 ms, 30 fps, cap 4', { updMs: 12, frameMs: 33.3, maxSteps: 4 }],
];
for (const [name, o] of cases) {
  const m = M.timestep(Object.assign({}, base, o));
  const hist = [0, 1, 2, 3, 4, 5].map(k => m.frames.filter(f => f.n === k).length);
  console.log(`${name.padEnd(30)} avgN=${m.avgN.toFixed(2)} speed=${(m.speed * 100).toFixed(0)}% lastAcc=${m.lastAcc.toFixed(0)}ms spiral=${m.spiral} lastFrame=${m.frames[m.frames.length-1].dur.toFixed(0)}ms/${m.frames[m.frames.length-1].n}steps firstOver100=${m.firstLong} owedMax=${Math.max(...m.frames.map(f=>f.owed)).toFixed(0)} ticks-hist=${hist}`);
}
for (const [n, cell] of [[100, 2], [300, 2], [300, 1], [300, 4], [300, 16], [300, 60]]) {
  const g = M.grid({ n, W: 100, r: 1.6, cell: cell * 1.6 });
  console.log(`grid n=${n} cell=${cell}r: brute=${g.brute} inserts=${g.inserts} tests=${g.tests} cand=${g.candidates} overlaps=${g.overlaps} G=${g.G}`);
}
