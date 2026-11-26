// A 10 ms "heartbeat" timer stands in for other clients' requests. While a handler runs a
// 200 ms synchronous loop, nothing else on the event loop runs; moving the work to a
// worker thread (or making it async) keeps the loop responsive.
const { Worker } = require('node:worker_threads');

function busy(ms) { const end = Date.now() + ms; let x = 0; while (Date.now() < end) x++; return x; }

function measure(label, work) {
  return new Promise(resolve => {
    let last = performance.now(), worst = 0, ticks = 0;
    const iv = setInterval(() => {
      const now = performance.now(); worst = Math.max(worst, now - last - 10); last = now; ticks++;
    }, 10);
    setTimeout(work, 50);
    setTimeout(() => { clearInterval(iv); console.log(`${label}: ${ticks} ticks in 500 ms, worst timer lateness ${worst.toFixed(0)} ms`); resolve(); }, 500);
  });
}

(async () => {
  await measure('idle loop             ', () => {});
  await measure('200 ms sync on loop   ', () => busy(200));
  await measure('200 ms in a worker    ', () => new Worker(`(${busy.toString()})(200)`, { eval: true }));
})();
