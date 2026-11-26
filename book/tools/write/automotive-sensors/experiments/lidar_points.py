#!/usr/bin/env python3
"""How many lidar points land on a pedestrian and on a car's rear at a given range (Section 4.5, Figure 4.2).

Targets are flat rectangles facing the sensor: pedestrian 0.5 m x 1.75 m, car rear 1.8 m x 1.4 m (bottom 0.3 m above
the road). The sensor is at 1.8 m height (roof). Beam patterns are uniform angular grids; the expected count is
averaged over random grid offsets (the target never sits exactly on a beam). Prints a table; writes lidar_points.json
with one sample pattern per sensor and range for the figure.
"""
import json, math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
deg = math.pi / 180
SENSORS = {
    '32-beam spinning': (0.2, 40.0 / 31),      # horizontal, vertical step in degrees
    '128-beam spinning': (360 / 2048, 45.0 / 127),
    'long-range scanner (ROI)': (0.1, 0.1),
}
TARGETS = {'pedestrian': (0.5, 0.0, 1.75), 'car rear': (1.8, 0.3, 1.7)}   # width, z bottom, z top
H = 1.8
rng = np.random.default_rng(3)


def hits(dh, dv, R, w, z0, z1, ph, pv):
    az = (np.arange(-400, 401) + ph) * dh * deg
    el = (np.arange(-400, 401) + pv) * dv * deg
    az, el = az[np.abs(az) < 60 * deg], el[np.abs(el) < 60 * deg]
    ys = R * np.tan(az)
    zs = H + R * np.tan(el)
    yi = ys[np.abs(ys) <= w / 2]
    zi = zs[(zs >= z0) & (zs <= z1)]
    return yi, zi


table = {}
sample = {}
for sn, (dh, dv) in SENSORS.items():
    for tn, (w, z0, z1) in TARGETS.items():
        for R in (25, 50, 100, 200):
            cnt = []
            for _ in range(400):
                yi, zi = hits(dh, dv, R, w, z0, z1, rng.random(), rng.random())
                cnt.append(len(yi) * len(zi))
            table[(sn, tn, R)] = (np.mean(cnt), np.percentile(cnt, 10), np.percentile(cnt, 90))
            if tn == 'pedestrian':
                yi, zi = hits(dh, dv, R, w, z0, z1, 0.37, 0.61)
                sample[f'{sn}|{R}'] = [[round(float(y), 3), round(float(z), 3)] for y in yi for z in zi]
for sn in SENSORS:
    for tn in TARGETS:
        row = ' '.join(f'{R:>4d} m: {table[(sn, tn, R)][0]:6.1f} ({table[(sn, tn, R)][1]:.0f}-{table[(sn, tn, R)][2]:.0f})'
                       for R in (25, 50, 100, 200))
        print(f'{sn:26s} {tn:11s} {row}')
(HERE / 'lidar_points.json').write_text(json.dumps(dict(
    sensors={k: list(v) for k, v in SENSORS.items()},
    mean={f'{a}|{b}|{c}': round(float(v[0]), 1) for (a, b, c), v in table.items()},
    sample=sample), indent=0))
