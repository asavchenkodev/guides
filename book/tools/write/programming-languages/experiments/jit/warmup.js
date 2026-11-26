// Per-iteration time of the same loop in V8 (Ignition -> Sparkplug -> Maglev -> TurboFan).
function kernel(lat, threshold) {
  let slow = 0, sum = 0;
  for (let i = 0; i < lat.length; i++) {
    const v = lat[i];
    sum += v;
    if (v > threshold) slow += (v * 31) % 7 + 1;
  }
  return slow * 1000003 + sum;
}
const n = 1000000, lat = new Int32Array(n); let s = 7n;
for (let i = 0; i < n; i++) { s = (s * 6364136223846793005n + 1442695040888963407n) & 0xffffffffffffffffn; lat[i] = Number((s >> 33n) % 400n); }
let chk = 0;
for (let it = 1; it <= 40; it++) {
  const t0 = process.hrtime.bigint(); chk += kernel(lat, 300); const t1 = process.hrtime.bigint();
  console.log(it, (Number(t1 - t0) / 1e6).toFixed(3));
}
console.error('checksum', chk);
