// Numbers quoted in Section 7.3. Run: node book/tools/write/isp-engineering/experiments/check_interactive.js
const M = require('../interactive.js');
for (const [speed, delay, zone] of [[0.2, 2, 0.05], [0.3, 2, 0.05], [0.5, 2, 0.05], [0.8, 2, 0.05], [1.0, 2, 0.05], [1.0, 1, 0.05], [0.5, 1, 0.05], [0.3, 3, 0.05], [0.5, 3, 0.05], [0.5, 2, 0], [0.5, 2, 0.1]]) {
  const r = M.ae({ speed, delay, zone, step: 40, frames: 90 });
  const a = M.ae({ speed, delay, zone, step: 40, frames: 90, aware: true });
  console.log(`aware settle ${a.settle} crossings ${a.crossings} | speed ${speed} delay ${delay} zone ${zone}: settle ${r.settle} frames, crossings ${r.crossings}, undershoot ${(r.undershoot * 100).toFixed(0)} %`);
}
const r = M.ae({ speed: 0.5, delay: 2, zone: 0.05, step: 40, frames: 90 });
console.log('luma right after the step (speed 0.5):', r.luma.slice(14, 22).map(v => v.toFixed(2)).join(' '));
