// Numbers quoted in Sections 3.6 and 5.2. Run: node book/tools/write/in-cabin-sensing/experiments/check_interactive.js
const M = require('../interactive.js');
const tr = M.trace();
const sh = tr.blinks.filter(b => !b.longc), lg = tr.blinks.filter(b => b.longc);
console.log(`trace: ${tr.blinks.length} blink events, ${lg.length} long closures; ordinary blink true duration ${Math.min(...sh.map(b => b.dur)).toFixed(2)}-${Math.max(...sh.map(b => b.dur)).toFixed(2)} s`);
for (const [win, thr, fps] of [[60, 0.15, 30], [20, 0.15, 30], [120, 0.15, 30], [60, 0.08, 30], [60, 0.25, 30], [20, 0.08, 30], [60, 0.15, 10], [60, 0.15, 5], [60, 0.15, 60]]) {
  const m = M.perclos({ win, thr, fps });
  const alertMax = Math.max(...m.curve.slice(win, 240).filter(v => v != null));
  console.log(`win ${win}s thr ${thr} fps ${fps}: first warning ${m.first == null ? '-' : (m.first / 60).toFixed(2) + ' min'}, false in alert ${m.falseAlert}, alert-phase max PERCLOS ${(alertMax * 100).toFixed(1)}%, end PERCLOS ${(m.curve[599] * 100).toFixed(1)}%, blinks missed ${m.missed}/${m.nShort}, dur err ${(m.meanErr * 100).toFixed(0)}%`);
}
for (const p of [{ n: 1, g: 4, r: 1, speed: 80 }, { n: 1, g: 4, r: 1, speed: 30 }, { n: 8, g: 2, r: 1, speed: 80 }, { n: 8, g: 2, r: 0.25, speed: 80 }, { n: 6, g: 1.5, r: 1.5, speed: 80 }, { n: 1, g: 5.5, r: 1, speed: 30 }]) {
  const m = M.glances(p); const f = v => v == null ? '-' : v.toFixed(1);
  console.log(`glances n=${p.n} g=${p.g} r=${p.r} v=${p.speed}: ADDW ${f(m.res.addw)}  NCAP long ${f(m.res.ncapLong)}  VATS ${f(m.res.vats)}  R171 ${f(m.res.r171)}`);
}
