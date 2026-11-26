// Numbers quoted for Figure 3.4. Run: node book/tools/restructure/camera-pipeline/supplement/experiments/check_interactive.js
const M = require('../../interactive.js');
for (const p of [{pitch_um:3.0,fnum:1.6,t_ms:33,read:2},{pitch_um:2.1,fnum:1.6,t_ms:33,read:2},{pitch_um:3.0,fnum:1.6,t_ms:11,read:2},{pitch_um:3.0,fnum:2.0,t_ms:33,read:2},{pitch_um:3.0,fnum:1.6,t_ms:33,read:5}])
  console.log(JSON.stringify(p), '1 lx:', M.electrons(1,p).toFixed(1), 'e- SNR', M.snr(1,p).toFixed(2), '| SNR1', M.luxAt(1,p).toFixed(3), 'lx SNR10', M.luxAt(10,p).toFixed(2), 'lx');
