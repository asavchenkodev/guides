// Numbers quoted in Sections 4.2, 5.2 and 6.4. Run: node book/tools/write/truck-perception/experiments/check_interactive.js
const M = require('../interactive.js');
for (const th of [0, -15, -30, -45, 20]) for (const pan of [false, true]) {
  const v = M.cmsView({ theta: th, pan });
  console.log(`CMS theta=${th} pan=${pan}: corner ${v.corner.toFixed(1)} deg, window ${v.win.map(x => x.toFixed(1)).join('..')}, cover ${(v.cover * 100).toFixed(0)}%, corner visible ${v.cornerVisible}, cab limit ${v.cabLimit.toFixed(1)}`);
}
for (const [vt, vb] of [[10, 20], [20, 10], [10, 10], [5, 20], [30, 20], [20, 20]]) {
  const m = M.bsis({ vt, vb });
  console.log(`BSIS vt=${vt} vb=${vb}: dc ${m.dc.toFixed(1)} dd ${m.dd.toFixed(1)} LPI->CP ${m.tL.toFixed(1)} s, bike rel front at FPI ${m.relF.toFixed(1)} m, at LPI ${m.relL.toFixed(1)} m`);
}
for (const [Rf, L2, gap] of [[12, 7.7, 1.5], [12, 7.7, 3.5], [10, 7.7, 2], [16, 7.7, 2], [20, 7.7, 2], [12, 6.5, 2], [12, 8.5, 2]]) {
  const m = M.sweep({ Rf, L2, gap });
  console.log(`sweep Rf=${Rf} L2=${L2} gap=${gap}: R1 ${m.R1.toFixed(2)} offtrack ${m.offTrack.toFixed(2)} swept ${m.swept.toFixed(2)} maxTh ${m.maxTh.toFixed(1)} clearance ${m.clearance.toFixed(2)}`);
}
