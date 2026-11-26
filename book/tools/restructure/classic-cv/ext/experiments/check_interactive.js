// Numbers quoted in Sections 18.2 and 13.4. Run: node book/tools/restructure/classic-cv/ext/experiments/check_interactive.js
const M = require('../../interactive.js');
for (const gap of [4, 8]) for (const sigma of [0, 1, 2, 3, 4, 6]) for (const noise of [10, 25]) {
  const r = M.scale({ sigma, noise, gap, w: 5 });
  console.log(`scale gap=${gap} sigma=${sigma} noise=${noise}: resolved=${r.resolved} contrast=${(100 * r.peakContrast / r.A).toFixed(0)}% snr=${r.snr.toFixed(1)} edgeErr=${Math.abs(r.edgeFound - r.edgeTrue).toFixed(2)}`);
}
for (const [b, Z, s, yaw] of [[0.3, 10, 0.25, 0], [0.3, 20, 0.25, 0], [0.3, 40, 0.25, 0], [0.3, 80, 0.25, 0], [0.3, 20, 0.25, 0.01], [0.3, 40, 0.25, 0.01], [1.0, 40, 0.25, 0], [0.3, 60, 0.5, 0], [0.12, 60, 0.5, 0]]) {
  const r = M.tri({ Z, b, sigma: s, yaw, f: 1200, samples: 20000 });
  console.log(`tri b=${b} Z=${Z} s=${s} yaw=${yaw}: d=${r.d.toFixed(1)} sigZ=${r.sigZ.toFixed(3)} mcSdZ=${r.mcSdZ.toFixed(3)} mcMeanZ-Z=${(r.mcMeanZ - Z).toFixed(3)} medianZ-Z=${(r.mcMedianZ - Z).toFixed(3)} sigX=${r.sigX.toFixed(4)} ratio=${r.axisRatio.toFixed(0)} bias=${r.calibBiasZ.toFixed(3)} invalid=${r.invalid}`);
}
