// Numbers quoted in Sections 2.5, 2.6 and 6.5. Run: node book/tools/write/engineering-management/experiments/check_interactive.js
const M = require('../interactive.js');
const f = v => (v * 100).toFixed(1) + '%';
console.log('Panel model (strong = top 25 % of true performance)');
for (const [r, k, rho, hire, tag] of [
  [0.42, 1, 0, 0.25, 'one structured'], [0.19, 1, 0, 0.25, 'one unstructured'],
  [0.42, 4, 0, 0.25, '4 structured independent'], [0.42, 4, 0.5, 0.25, '4 structured rho .5'],
  [0.42, 8, 0, 0.25, '8 structured independent'], [0.19, 4, 0, 0.25, '4 unstructured independent'],
  [0.19, 4, 0.5, 0.25, '4 unstructured rho .5'], [0.42, 4, 0, 0.10, '4 structured, top 10 %'],
  [0.42, 4, 0, 0.40, '4 structured, top 40 %'], [0.42, 6, 0.2, 0.25, '6 structured rho .2'], [0.42, 4, 0.2, 0.25, '4 structured rho .2'] ]) {
  const m = M.panel({ r, k, rho, hire });
  console.log(`${tag.padEnd(28)} R=${m.R.toFixed(3)} kEff=${m.kEff.toFixed(2)} strong|hired=${f(m.precision)} strong rejected=${f(m.missed)} pHire=${f(m.pHire)}`);
}
console.log('\nCapacity model (team of 6, offers for 6 months)');
for (const [h, notice, ramp, ih, tag] of [[1.5, 1, 6, 55, 'default US-like notice'], [1.5, 3, 6, 55, 'German notice'], [3, 1, 6, 55, 'fast'], [3, 3, 6, 55, 'fast German'], [0.5, 1, 6, 55, 'slow'], [1.5, 1, 3, 55, 'ramp 3'], [1.5, 1, 9, 55, 'ramp 9']]) {
  const m = M.capacity({ base: 6, months: 6, perMonth: h, notice, ramp, ih, horizon: 24 });
  console.log(`${tag.padEnd(22)} hires=${m.hires} min=${m.minCap.toFixed(2)}@${m.minAt} breakEven=${m.breakEven} m3=${m.cap[3].toFixed(2)} m6=${m.cap[6].toFixed(2)} m9=${m.cap[9].toFixed(2)} m12=${m.cap[12].toFixed(2)} end=${m.end.toFixed(2)} heads_end=${m.heads[23]}`);
}
console.log('\nFunnel hours per hire: tech screens 12x1.25 =', 12*1.25, '; onsite 5 loops x 4 x 1.5 =', 5*4*1.5, '; debriefs 5 x 4 x 0.5 =', 5*4*0.5, '; total', 12*1.25+5*4*1.5+5*4*0.5);
console.log('Communication paths n(n-1)/2:', [4,6,8,11,15,22].map(n => n + ':' + n*(n-1)/2).join(' '));
