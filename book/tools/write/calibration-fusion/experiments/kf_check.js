// node kf_check.js : prints the steps of the Kalman stepper for each scenario
const K = require('./kf_sim.js');
for (const sc of ['both', 'camera', 'radar', 'drop']) {
  const st = K.run(sc);
  console.log('== scenario', sc, st.length, 'steps');
  st.forEach((r, i) => {
    const p = r.post, e = [p.x[0] - r.truth[0], p.x[1] - r.truth[1]];
    const sv = [Math.sqrt(p.P[2][2]), Math.sqrt(p.P[3][3])];
    console.log(String(i).padStart(2), (r.t * 1000).toFixed(0).padStart(4) + 'ms', r.s,
      'along', (r.prior ? r.prior.los.along.toFixed(2) : '  - ') + '->' + p.los.along.toFixed(2),
      'across', (r.prior ? r.prior.los.across.toFixed(3) : '  -  ') + '->' + p.los.across.toFixed(3),
      'err', e.map(v => v.toFixed(2)).join(','),
      'v', p.x[2].toFixed(2) + ',' + p.x[3].toFixed(2), '±', sv.map(v => v.toFixed(2)).join(','),
      'nis', r.nis != null ? r.nis.toFixed(2) : '-');
  });
}
// Section 12.1: state at 142 ms in arrival order (camera @100 not yet arrived) versus after the replay
const D2R = Math.PI / 180;
const arr = K.run('both', e => !(e.s === 'cam' && Math.abs(e.t - 0.1) < 1e-6) && e.t < 0.113);
const r = arr[arr.length - 1];
console.log('== 12.1 arrival order: radar@112 before camera@100');
console.log('radar z: r', r.z[0].toFixed(2), 'az', (r.z[1] / D2R).toFixed(2), 'rr', r.z[2].toFixed(2));
console.log('prior along', r.prior.los.along.toFixed(3), 'across', r.prior.los.across.toFixed(3), '-> post', r.post.los.along.toFixed(3), r.post.los.across.toFixed(3), 'nis', r.nis.toFixed(2));
const all = K.run('both');
const r2 = all.find(x => x.s === 'rad' && Math.abs(x.t - 0.112) < 1e-6);
console.log('after replay (in order): along', r2.post.los.along.toFixed(3), 'across', r2.post.los.across.toFixed(3), 'v', r2.post.x[2].toFixed(2), r2.post.x[3].toFixed(2), '±', Math.sqrt(r2.post.P[2][2]).toFixed(2), Math.sqrt(r2.post.P[3][3]).toFixed(2));
const c100 = all.find(x => x.s === 'cam' && Math.abs(x.t - 0.1) < 1e-6);
console.log('camera@100 z: az', (c100.z[0] / D2R).toFixed(2), 'range', c100.z[1].toFixed(2), 'prior across', c100.prior.los.across.toFixed(3), '->', c100.post.los.across.toFixed(3));
