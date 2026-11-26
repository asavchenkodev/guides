// Numbers quoted in Sections 2.3 and 5.1. Run: node book/tools/write/video-streaming/experiments/check_interactive.js
const M = require('../interactive.js');
for (const q of [90, 75, 50, 20, 10]) { const m = M.jpeg(q); console.log(`JPEG q=${q}: nonzero ${m.nz}, last zigzag ${m.last}, PSNR ${m.psnr.toFixed(1)} dB, max err ${m.maxerr}, Q[0]=${m.T[0]} Q[63]=${m.T[63]}`); }
for (const mode of ['idr', 'ir']) for (const [mbps, k, n] of [[4, 5, 30], [2, 8, 30], [4, 5, 60]]) {
  const m = M.vbv({ mbps, ratio: k, gop: n, mode });
  console.log(`VBV ${mode} ${mbps} Mbit/s I/P ${k} GOP ${n}: budget ${(m.budget/8000).toFixed(1)} kB, I ${(m.I/8000).toFixed(1)} kB, I tx ${m.tx.toFixed(0)} ms, max delay ${m.maxDelay.toFixed(0)} ms`);
}
