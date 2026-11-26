// Numbers quoted in Section 15.2. Run: node book/tools/write/nn-training/experiments/data_engine/check_trigger.js
const M = require('../../interactive_de.js');
const base = { rate: 1, ff: 20, rec: 0.9, budget: 1000, want: 2000 };
for (const ver of ['none', 'ver']) for (const ff of [2, 20, 200]) {
  const m = M.trigger(Object.assign({}, base, { ver, ff }));
  console.log(`ver=${ver} ff=${ff}/100h: events ${m.events.toFixed(0)}/d true ${m.tf.toFixed(0)} false ${m.ff.toFixed(0)} prec ${(m.prec*100).toFixed(1)}% up ${m.up.toFixed(0)} useful ${m.useful.toFixed(0)} days ${m.days.toFixed(1)}`);
}
for (const rate of [0.1, 10]) { const m = M.trigger(Object.assign({}, base, { ver: 'none', rate })); console.log(`rate ${rate}: prec ${(m.prec*100).toFixed(1)}% useful ${m.useful.toFixed(0)} days ${m.days.toFixed(1)}`); }
