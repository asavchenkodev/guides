#!/usr/bin/env python3
"""FMCW radar simulation for ch/automotive-sensors.html, Figure 3.3 and the detection list in Section 3.6.

One frame of the chapter's example waveform (77 GHz, B = 1 GHz, 25 us ramp, 30 us chirp period, 128 chirps,
512 complex samples at 20.48 MHz, 12 virtual channels at lambda/2) is synthesised as the de-chirped IF signal of
point scatterers, then processed like a radar: range FFT, Doppler FFT, non-coherent sum over channels, 2D CA-CFAR,
local-maximum grouping and an angle FFT per detection.

Writes rd_map.png (range-Doppler map, dB) and detections.json. Run: python3 fmcw_sim.py
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
c = 299_792_458.0
f0, B, Tramp, Tr, N, Ns, NV = 77e9, 1e9, 25e-6, 30e-6, 128, 512, 12
fs = Ns / Tramp
lam = c / f0
S = B / Tramp
dR = c / (2 * B) * 1.0          # bin width = fs/Ns in beat frequency -> c/(2B)
vmax = lam / (4 * Tr)
dv = lam / (2 * N * Tr)
ego = 15.0                      # m/s, straight ahead
rng = np.random.default_rng(7)

# scatterers: x forward, y left (m), velocity (vx, vy) over ground, RCS m2, label
T = []
T.append((42.0, 0.8, 11.0, 0.0, 5.0, 'car ahead, left edge'))
T.append((42.0, -0.8, 11.0, 0.0, 5.0, 'car ahead, right edge'))
T.append((60.0, 5.0, -20.0, 0.0, 10.0, 'oncoming car'))
T.append((25.0, -3.0, 0.0, 1.4, 0.5, 'pedestrian'))
T.append((35.0, 6.0, 0.0, 0.0, 3.0, 'sign'))
for x in np.arange(10.0, 74.0, 4.0):
    T.append((float(x), -4.5, 0.0, 0.0, 0.6, 'guardrail post'))

n = np.arange(Ns) / fs                       # fast time within the ramp
m = np.arange(N)[:, None, None]              # chirp index
k = np.arange(NV)[None, :, None]             # virtual channel
sig = np.zeros((N, NV, Ns), complex)
truth = []
for (x, y, vx, vy, rcs, lab) in T:
    R0 = math.hypot(x, y)
    th = math.atan2(y, x)
    u = np.array([x, y]) / R0
    vr = float(np.dot(np.array([vx - ego, vy]), u))          # range rate relative to the radar
    amp = math.sqrt(rcs) / R0**2 * 1e3
    R = R0 + vr * (m * Tr + n[None, None, :])                 # range during the frame (includes migration)
    fb_phase = 2 * math.pi * (2 * S * R / c) * n[None, None, :] + 4 * math.pi * R / lam
    ang_phase = math.pi * k * math.sin(th)
    sig += amp * np.exp(1j * (fb_phase + ang_phase))
    va = (vr + vmax) % (2 * vmax) - vmax
    truth.append(dict(label=lab, range=round(R0, 2), az_deg=round(math.degrees(th), 2), vr=round(vr, 2),
                      v_reported=round(va, 2), rcs=rcs))
noise = (rng.normal(size=sig.shape) + 1j * rng.normal(size=sig.shape)) * 6.0
x = sig + noise

wr = np.hanning(Ns)[None, None, :]
wd = np.hanning(N)[:, None, None]
Rf = np.fft.fft(x * wr, axis=2)                                   # range FFT per chirp and channel
RD = np.fft.fftshift(np.fft.fft(Rf * wd, axis=0), axes=0)         # Doppler FFT per range bin and channel
P = (np.abs(RD) ** 2).sum(axis=1)                                 # non-coherent sum over channels: (N, Ns)
P = P[:, : Ns]                                                    # complex sampling: bins 0..Ns-1 are 0..76.8 m
noise_floor = np.median(P)
PdB = 10 * np.log10(P / noise_floor)

# 2D cell-averaging CFAR
g, t = 2, 8
from numpy.lib.stride_tricks import sliding_window_view
pad = g + t
Pp = np.pad(P, pad, mode='wrap')
win = sliding_window_view(Pp, (2 * pad + 1, 2 * pad + 1))
tot = win.sum(axis=(2, 3))
inner = sliding_window_view(np.pad(P, g, mode='wrap'), (2 * g + 1, 2 * g + 1)).sum(axis=(2, 3))
ntrain = (2 * pad + 1) ** 2 - (2 * g + 1) ** 2
est = (tot - inner) / ntrain
alpha = 10 ** (13 / 10)                      # threshold 13 dB over the local average
det = P > alpha * est
# local maxima in a 3x3 neighbourhood only
loc = sliding_window_view(np.pad(P, 1, mode='wrap'), (3, 3)).max(axis=(2, 3)) == P
det &= loc
det[:, :8] = False                           # ignore the first bins (leakage near DC / bumper)
dets = []
for (di, ri) in zip(*np.nonzero(det)):
    vec = RD[di, :, ri]
    A = np.fft.fftshift(np.fft.fft(vec * np.hanning(NV), 256))
    kk = int(np.argmax(np.abs(A)))
    s = (kk - 128) / 128.0                   # sin(theta) for d = lambda/2
    az = math.degrees(math.asin(max(-1, min(1, s))))
    rr = ri * dR
    vv = (di - N // 2) * dv
    dets.append(dict(range=round(float(rr), 2), v=round(float(vv), 2), az_deg=round(az, 1),
                     x=round(float(rr) * math.cos(math.radians(az)), 2), y=round(float(rr) * math.sin(math.radians(az)), 2),
                     snr_db=round(float(10 * math.log10(P[di, ri] / noise_floor)), 1)))
dets.sort(key=lambda d: d['range'])

out = dict(params=dict(f0=f0, B=B, Tramp=Tramp, Tr=Tr, N=N, Ns=Ns, NV=NV, fs=fs, range_bin=dR, vmax=vmax, dv=dv,
                       ego=ego), truth=truth, detections=dets)
(HERE / 'detections.json').write_text(json.dumps(out, indent=1))

# image for Figure 3.3: max-pool 2 range bins (512 -> 256 columns), Doppler rows top = +vmax.
# palette: noise light grey-teal, strong returns navy; the figure overlays the CFAR detections.
lo, hi = 3.0, 38.0
Q = PdB.reshape(N, Ns // 2, 2).max(axis=2)
z = np.clip((Q - lo) / (hi - lo), 0, 1)[::-1, :] ** 0.8
stops = np.array([[250, 251, 252], [205, 230, 231], [15, 139, 141], [31, 58, 95]], float)
pos = np.array([0, 0.35, 0.65, 1.0])
img = np.zeros(z.shape + (3,))
for ch in range(3):
    img[..., ch] = np.interp(z, pos, stops[:, ch])
Image.fromarray(img.astype(np.uint8)).save(HERE / 'rd_map.png', optimize=True)

print(f'fs={fs/1e6:.2f} MHz range bin {dR:.3f} m, R_max {Ns*dR:.1f} m, vmax {vmax:.2f} m/s, dv {dv:.3f} m/s')
print('truth:')
for tr in truth:
    print('  ', tr)
print(f'detections ({len(dets)}):')
for d in dets:
    print('  ', d)
