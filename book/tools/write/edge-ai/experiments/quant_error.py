#!/usr/bin/env python3
"""Numbers for the quantization sections of the edge-ai chapter (numpy only, seeded).

1. Weights after BatchNorm folding: one scale per tensor versus one per output channel.
2. A heavy-tailed activation tensor: clipping range from min/max, a percentile, or minimum MSE.
SQNR = 10 log10(signal power / error power); every 6 dB is about one bit of effective resolution.
"""
import numpy as np
rng = np.random.default_rng(3)


def sqnr(x, xq):
    return 10 * np.log10(np.sum(x * x) / np.sum((x - xq) ** 2))


def q_sym(x, amax, bits=8):            # symmetric signed, zero point 0 (weights)
    qmax = 2 ** (bits - 1) - 1
    s = amax / qmax
    return np.clip(np.round(x / s), -qmax, qmax) * s


def q_asym(x, lo, hi, bits=8):         # asymmetric unsigned (activations)
    qmax = 2 ** bits - 1
    s = (hi - lo) / qmax
    zp = np.round(-lo / s)
    return (np.clip(np.round(x / s) + zp, 0, qmax) - zp) * s


# 1. 3x3 conv, 64 -> 64 channels, He init, then fold BN gamma/sqrt(var) per output channel
w = rng.normal(0, np.sqrt(2 / (64 * 9)), (64, 64, 3, 3))
fold = np.exp(rng.normal(0, 0.8, 64)) / np.sqrt(np.exp(rng.normal(0, 0.3, 64)))
wf = w * fold[:, None, None, None]
pt = q_sym(wf, np.abs(wf).max())
pc = np.stack([q_sym(wf[c], np.abs(wf[c]).max()) for c in range(64)])
small = np.argsort(np.abs(wf).reshape(64, -1).max(1))[:8]
print('folded weight channel ranges: max |w| from %.3f to %.3f (ratio %.0fx)' % (
    np.abs(wf).reshape(64, -1).max(1).min(), np.abs(wf).reshape(64, -1).max(1).max(),
    np.abs(wf).reshape(64, -1).max(1).max() / np.abs(wf).reshape(64, -1).max(1).min()))
print('weights per-tensor SQNR %.1f dB, per-channel %.1f dB' % (sqnr(wf, pt), sqnr(wf, pc)))
print('8 smallest channels: per-tensor %.1f dB, per-channel %.1f dB' % (sqnr(wf[small], pt[small]), sqnr(wf[small], pc[small])))
print('distinct int levels used by smallest channel per-tensor: %d' % len(np.unique(np.round(wf[small[0]] / (np.abs(wf).max() / 127)))))

# 2. activations after SiLU: mostly small, rare large outliers (e.g. a bright headlight region)
n = 1_000_000
pre = rng.normal(0, 1, n)
pre[rng.random(n) < 0.0002] *= 10                     # 0.02 % outliers
a = pre / (1 + np.exp(-pre))                          # SiLU
lo = a.min()
res = {}
for tag, hi in [('min/max', a.max()), ('99.9th pct', np.percentile(a, 99.9)), ('99.99th pct', np.percentile(a, 99.99))]:
    res[tag] = (hi, sqnr(a, q_asym(a, lo, hi)))
cands = np.linspace(np.percentile(a, 99), a.max(), 400)
errs = [np.mean((a - q_asym(a, lo, c)) ** 2) for c in cands]
best = cands[int(np.argmin(errs))]
res['min MSE'] = (best, sqnr(a, q_asym(a, lo, best)))
print('activation max %.2f, 99.99th pct %.2f, share above 3.0: %.3f %%' % (a.max(), np.percentile(a, 99.99), 100 * np.mean(a > 3)))
for k, (hi, s) in res.items():
    step = (hi - lo) / 255
    print(f'{k:12s} clip at {hi:6.2f}  step {step:.4f}  SQNR {s:5.1f} dB')
for bits in (8, 6, 4):
    print(f'{bits}-bit, min-MSE-ish clip at 99.99th pct: SQNR %.1f dB' % sqnr(a, q_asym(a, lo, np.percentile(a, 99.99), bits)))
