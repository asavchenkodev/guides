// Checks the numbers quoted in sections 4.2 and 9.4 against the same models the interactive figures use.
// Run: node check_interactive.js
const M = require('../interactive.js');
const base = { init: 40, base: 30, rep: 3, cyc: 1000, ttl: 3, client: 1450, find: true, crash: 0, restart: false };
const sd = o => M.sd(Object.assign({}, base, o));
let r = sd({});
console.log('offers (first 6):', r.offers.slice(0, 6).map(o => o.t).join(', '));
console.log('client with Find: found after', r.found - 1450, 'ms via', r.via);
r = sd({ find: false });
console.log('client without Find: found after', r.found - 1450, 'ms via', r.via);
for (const c of [3300, 5100]) {
  r = sd({ crash: c });
  console.log(`crash ${c}: last offer ${r.lastOffer}, lost at ${r.expiry} -> ${(r.expiry - c) / 1000} s after crash`);
}
r = sd({ crash: 3300, restart: true });
console.log('restart: first offer with reboot flag at', r.reboot, 'before expiry', r.expiry, r.rebootFirst);
for (const mode of ['explicit', 'implicit']) {
  for (const phase of [0, 1, 2.4, 4.8]) {
    const c = M.consistency(mode, phase, 6);
    console.log(mode, 'phase', phase, 'reads', c.reads.map(x => `${x.t.toFixed(2)}ms:${x.v}`).join(' '), 'preemptions', c.preemptions,
      'copyT', c.copyT);
  }
}
