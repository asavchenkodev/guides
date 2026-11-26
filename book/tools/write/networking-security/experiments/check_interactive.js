// Numbers quoted in Sections 3.5 and 4.2. Run: node book/tools/write/networking-security/experiments/check_interactive.js
const M = require('../interactive.js');
for (const algo of ['reno', 'cubic', 'bbr'])
  for (const loss of [0, 0.001, 0.01, 0.05]) {
    const r = M.cc({ algo, loss, rtt: 40, buf: 1 });
    console.log(`cc ${algo.padEnd(5)} loss ${(loss * 100).toFixed(1)}% rtt 40 buf 1: ${r.mbps.toFixed(2)} Mbit/s, avg RTT ${r.avgRtt.toFixed(0)} ms, Mathis ${r.mathis.toFixed(2)}`);
  }
for (const algo of ['cubic', 'bbr']) for (const buf of [1, 5]) {
  const r = M.cc({ algo, loss: 0, rtt: 40, buf });
  console.log(`bufferbloat ${algo} buf ${buf}: ${r.mbps.toFixed(2)} Mbit/s, avg RTT ${r.avgRtt.toFixed(0)} ms`);
}
for (const rtt of [10, 40, 160]) { const r = M.cc({ algo: 'reno', loss: 0.01, rtt, buf: 1 }); console.log(`reno 1% rtt ${rtt}: ${r.mbps.toFixed(2)} Mbit/s (Mathis ${r.mathis.toFixed(2)})`); }
for (const [n, loss] of [[1, 0.02], [4, 0.02], [8, 0.02], [8, 0], [8, 0.05]]) {
  const r = M.hol({ streams: n, loss, rtt: 40 });
  console.log(`hol n=${n} loss ${loss * 100}%: delayed by HOL tcp ${(r.fracT * 100).toFixed(0)}% (${r.waitT.toFixed(1)} ms), quic ${(r.fracQ * 100).toFixed(0)}% (${r.waitQ.toFixed(1)} ms), lost/run ${r.lostPerRun.toFixed(1)}`);
}
