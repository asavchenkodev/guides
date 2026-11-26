# Per-iteration time of the same loop in CPython (bytecode interpreter; no JIT by default in 3.13).
import time
def kernel(lat, threshold):
    slow = total = 0
    for v in lat:
        total += v
        if v > threshold:
            slow += (v * 31) % 7 + 1
    return slow * 1000003 + total
n, s, lat = 1_000_000, 7, []
for i in range(n):
    s = (s * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
    lat.append((s >> 33) % 400)
for it in range(1, 41):
    t0 = time.perf_counter(); kernel(lat, 300); t1 = time.perf_counter()
    print(it, f"{(t1 - t0) * 1e3:.3f}")
