// Numbers quoted in sections 5 to 7. Run: node check_interactive.js
const M = require('../interactive.js');
for (const [slots, targets, gpu, fence] of [[3, 3, 10, true], [2, 3, 10, true], [2, 3, 40, true], [2, 3, 40, false], [3, 3, 40, true], [3, 3, 40, false], [4, 3, 40, true], [3, 3, 25, true], [3, 2, 10, true], [3, 2, 25, true], [2, 3, 25, false]]) {
  const r = M.own({ slots, targets, gpu, fence });
  console.log(`slots ${slots} targets ${targets} gpu ${gpu} fence ${fence}: shown ${r.st.shown} dropped ${r.st.dropped} torn ${r.st.torn} skipped ${r.st.skipped} latency ${r.lat.toFixed(1)}`);
}
for (const c of [4, 2, 1, 0.5, 0.25]) { const m = M.mesh(c); console.log(`cell ${c}: verts ${m.verts} mean ${m.mean.toFixed(2)} max ${m.max.toFixed(1)}`); }
const B = [2.35 + 2 * Math.SQRT1_2, 0.95 + 2 * Math.SQRT1_2];
for (const h of [0.3, 0.5]) for (const s of ['flat', 'bowl']) for (const c of ['front', 'left']) { const q = M.hit(c, [B[0], B[1], h], s); console.log(`pole 2 m from corner, height ${h}, ${s}, ${c}: ${q ? Math.hypot(q[0] - B[0], q[1] - B[1]).toFixed(2) + ' m from foot' : 'none'}`); }
