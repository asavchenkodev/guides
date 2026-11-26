// Numbers quoted in Sections 5.3 and 9.3. Run: node book/tools/write/packaging-release/experiments/check_interactive.js
const M = require('../interactive.js');
const f = v => v.toFixed(1);
for (const p of [{ legs: 4, runners: 8, hit: 0, native: false }, { legs: 4, runners: 2, hit: 0, native: false },
                 { legs: 4, runners: 8, hit: 0.9, native: false }, { legs: 4, runners: 8, hit: 0.9, native: true },
                 { legs: 6, runners: 2, hit: 0, native: false }, { legs: 6, runners: 8, hit: 0, native: false }]) {
  const m = M.schedule(p);
  console.log(JSON.stringify(p), 'wall', f(m.wall), 'crit', f(m.critical), 'runner-min', f(m.minutes), 'queued', f(m.queued));
}
for (const p of [{ surge: 1, unav: 0 }, { surge: 3, unav: 0 }, { surge: 0, unav: 1 }, { surge: 2, unav: 2 }, { surge: 5, unav: 5 },
                 { surge: 1, unav: 0, bad: true }, { surge: 2, unav: 2, bad: true }]) {
  const m = M.rolling(Object.assign({ n: 10, startup: 20, tmax: 400 }, p));
  console.log('rolling', JSON.stringify(p), 'done', m.done, 'minCap', m.minCap, 'peak', m.peak, 'stuck', m.stuck);
}
