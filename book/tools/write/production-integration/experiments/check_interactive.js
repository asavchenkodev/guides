// Checks the numbers quoted in the chapter against the models the interactive figures use.
// Run: node check_interactive.js
const M = require('../interactive.js');

console.log('--- start-up (Figure 3.2)');
for (const o of [{}, { logdep: true }, { verity: true }, { early: true }, { calboot: true }, { verity: true, calboot: true },
                 { early: true, logdep: true }, { verity: true, logdep: true }]) {
  const r = M.startup(o);
  console.log(JSON.stringify(o), 'total', r.total, 'path', r.path.join('>'));
}

console.log('--- flash (Figure 5.3)');
const base = { sizeMB: 4, link: 'can500', blk: 4093, stmin: 0, bs: 0, mem: 'mcu', pipe: false };
const fl = o => M.flash(Object.assign({}, base, o));
const show = (name, r) => console.log(name.padEnd(42), 'total', r.total.toFixed(1), 's | transfer', r.transfer.toFixed(1), 'erase', r.erase.toFixed(1),
  'prog', r.prog.toFixed(1), 'verify', r.verify.toFixed(2), '| net', (r.net / 1024).toFixed(1), 'KB/s | blk', r.blk, 'tTrans', (r.tTrans * 1e3).toFixed(2), 'ms');
show('4 MB CAN 500k stmin0', fl({}));
show('4 MB CAN 500k stmin1', fl({ stmin: 1 }));
show('4 MB CAN 500k stmin0 blk256', fl({ blk: 256 }));
show('4 MB CAN FD 2M', fl({ link: 'canfd2' }));
show('4 MB CAN FD 5M', fl({ link: 'canfd5' }));
show('4 MB DoIP100 blk4093', fl({ link: 'doip100' }));
show('4 MB DoIP100 blk64K', fl({ link: 'doip100', blk: 65536 }));
show('4 MB DoIP100 blk64K pipe', fl({ link: 'doip100', blk: 65536, pipe: true }));
show('2 GB DoIP100 SoC blk1M', fl({ link: 'doip100', sizeMB: 2048, mem: 'soc', blk: 1048576 }));
show('2 GB DoIP1000 SoC blk1M', fl({ link: 'doip1000', sizeMB: 2048, mem: 'soc', blk: 1048576 }));
show('2 GB DoIP1000 SoC blk1M pipe', fl({ link: 'doip1000', sizeMB: 2048, mem: 'soc', blk: 1048576, pipe: true }));
show('2 GB DoIP100 SoC blk4093', fl({ link: 'doip100', sizeMB: 2048, mem: 'soc', blk: 4093 }));

console.log('--- A/B (Figure 7.3)');
for (const f of ['none', 'sig', 'pwr-install', 'boot', 'health', 'pwr-commit']) {
  const fr = M.ab(f);
  const last = fr[fr.length - 1];
  console.log(f.padEnd(12), fr.length, 'steps; end: target', last.active, 'A', last.A.v, last.A.s, 'B', last.B.v, last.B.s, 'trial', last.trial, 'count', last.count);
}

console.log('--- leak (Figure 12.2)');
for (const [rate, sigma, hours] of [[20, 2, 8], [20, 2, 24], [20, 2, 72], [50, 2, 8], [50, 2, 24], [0, 2, 72], [20, 0.5, 8], [5, 2, 168]]) {
  const r = M.leak({ rate, sigma, hours, interval: 1, seed: 11 });
  console.log(`rate ${rate} KB/h sigma ${sigma} MB ${hours} h: slope ${(r.b * 1024).toFixed(1)} [${(r.lo * 1024).toFixed(1)}, ${(r.hi * 1024).toFixed(1)}] detect ${r.detect} mdl ${r.mdl.toFixed(1)} KB/h`);
}
