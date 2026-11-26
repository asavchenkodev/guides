// Numbers quoted in Section 13.3. Run: node book/tools/restructure/camera-gpu-display/experiments/check_interactive.js
const M = require('../interactive.js');
const base = { mode: 'video', D: 40, pitch: 0, heading: 0, delay: 0, yaw: 0, pred: false, eye: 0, vid: 10 };
const r = (o) => { const m = M.model(Object.assign({}, base, o)); return `Dp=${m.Dp.toFixed(1)} lat=${m.lat.toFixed(2)} wrong=${m.wrongLane}`; };
console.log('pitch +0.5 @40', r({ pitch: 0.5 }), '| pitch -0.5 @40', r({ pitch: -0.5 }));
console.log('pitch -0.5 @80', r({ D: 80, pitch: -0.5 }), '| pitch +0.5 @80', r({ D: 80, pitch: 0.5 }));
console.log('100ms 10deg/s', r({ delay: 100, yaw: 10 }), '| predicted', r({ delay: 100, yaw: 10, pred: true }));
console.log('100ms 20deg/s @60 + heading 0.5', r({ D: 60, delay: 100, yaw: 20, heading: 0.5 }));
console.log('hud eye 50mm vid 10', r({ mode: 'hud', eye: 50, vid: 10 }), '| vid 2.5', r({ mode: 'hud', eye: 50, vid: 2.5 }));
