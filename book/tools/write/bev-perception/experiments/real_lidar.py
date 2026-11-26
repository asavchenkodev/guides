"""Decode one real Ouster OS-2-128 sweep and render the images for Figure 7.1 of bev-perception.

Source: ouster-lidar/ouster-sdk, tests/pcaps/OS-2-128-U1_v2.3.0_1024x10.pcap + .json (BSD 3-Clause,
commit 46b7bce), copied to book/tools/images/sources/bev-perception/. The pcap holds exactly one frame:
64 UDP packets, profile RNG19_RFL8_SIG16_NIR16, 16 columns x 128 pixels each. Decoded here with the
packet layout and the beam-angle formula from Ouster's sensor documentation (no SDK needed).

Writes (to OUT, default the scratch dir given as argv[1]):
  signal.png  destaggered 1024 x 128 signal (return strength) image
  range.png   destaggered range image, near = bright
  bev.png     top view, x (along the street) up, coloured by height above the local ground
and prints the statistics quoted in the caption.

Usage: python3 -I real_lidar.py OUT_DIR
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SRC = Path(__file__).resolve().parents[3] / 'images' / 'sources' / 'bev-perception'
STEM = 'OS-2-128-U1_v2.3.0_1024x10'


def read_frame(pcap, meta):
    d = json.load(open(meta))
    df = d['data_format']
    H, W, cpp = df['pixels_per_column'], df['columns_per_frame'], df['columns_per_packet']
    pix = 12                                   # RNG19_RFL8_SIG16_NIR16: 12 bytes per pixel
    colsz = 12 + H * pix                       # column header: timestamp u64, measurement id u16, status u16
    psz = 32 + cpp * colsz + 32                # packet header + columns + footer
    buf = open(pcap, 'rb').read()
    off = 24                                   # pcap global header
    rng = np.zeros((H, W), np.uint32)
    sig = np.zeros((H, W), np.uint16)
    while off + 16 <= len(buf):
        incl = struct.unpack_from('<I', buf, off + 8)[0]
        off += 16
        p = buf[off + 42: off + incl]          # strip Ethernet/IPv4/UDP headers
        off += incl
        if len(p) != psz:
            continue
        for c in range(cpp):
            b = 32 + c * colsz
            mid, status = struct.unpack_from('<HH', p, b + 8)
            if not status & 1:
                continue
            a = np.frombuffer(p, np.uint8, H * pix, b + 12).reshape(H, pix)
            rng[:, mid] = a[:, 0:4].copy().view('<u4')[:, 0] & 0x7FFFF     # mm
            sig[:, mid] = a[:, 6:8].copy().view('<u2')[:, 0]
    return d, rng, sig


def destagger(img, shifts):
    return np.stack([np.roll(img[i], s) for i, s in enumerate(shifts)])


def to_xyz(d, rng):
    H, W = rng.shape
    n = d['lidar_origin_to_beam_origin_mm']
    th_e = 2 * np.pi * (1 - np.arange(W) / W)
    th_a = -2 * np.pi * np.array(d['beam_azimuth_angles']) / 360
    phi = 2 * np.pi * np.array(d['beam_altitude_angles']) / 360
    r = rng.astype(float) - n
    ang = th_e[None, :] + th_a[:, None]
    x = r * np.cos(ang) * np.cos(phi)[:, None] + n * np.cos(th_e)[None, :]
    y = r * np.sin(ang) * np.cos(phi)[:, None] + n * np.sin(th_e)[None, :]
    z = r * np.sin(phi)[:, None] * np.ones((1, W))
    T = np.array(d['lidar_to_sensor_transform']).reshape(4, 4)
    P = np.stack([x, y, z, np.ones_like(x)], -1) @ T.T
    return P[..., :3] / 1000.0, rng > 0


def lerp(c0, c1, t):
    return (np.array(c0)[None] * (1 - t[:, None]) + np.array(c1)[None] * t[:, None])


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    d, rng, sig = read_frame(SRC / f'{STEM}.pcap', SRC / f'{STEM}.json')
    sh = d['data_format']['pixel_shift_by_row']
    H, W = rng.shape

    s = destagger(sig.astype(float), sh)
    v = np.percentile(s[s > 0], 99.5)
    Image.fromarray((np.clip(s / v, 0, 1) ** 0.5 * 255).astype(np.uint8)).save(out / 'signal.png')
    r = destagger(rng.astype(float), sh) / 1000.0
    img = np.where(r > 0, 255 * (1 - np.clip(np.log(np.maximum(r, 1)) / np.log(80), 0, 1)) ** 1.2, 0)
    Image.fromarray(img.astype(np.uint8)).save(out / 'range.png')

    P, valid = to_xyz(d, rng)
    p = P[valid]
    dist = np.linalg.norm(p[:, :2], axis=1)
    ground = np.percentile(p[dist < 15, 2], 5)          # road surface height near the sensor
    # the street climbs a hill ahead, so measure height against the local ground: lowest return within
    # a 5 m x 5 m neighbourhood of 1 m cells (falls back to the near-sensor ground where nothing is low)
    ci = np.floor(p[:, :2]).astype(int) + 400
    low = np.full((800, 800), np.inf)
    np.minimum.at(low, (ci[:, 0], ci[:, 1]), p[:, 2])
    pad = np.pad(low, 2, constant_values=np.inf)
    loc = np.min([pad[i:i + 800, j:j + 800] for i in range(5) for j in range(5)], axis=0)
    loc = np.where(np.isfinite(loc), loc, ground)
    hz = p[:, 2] - np.minimum(loc[ci[:, 0], ci[:, 1]], p[:, 2])
    print(f'returns {valid.sum()} of {H * W} ({valid.mean():.1%}); ground at z = {ground:.2f} m (sensor height)')
    for a, b in [(0, 10), (10, 20), (20, 40), (40, 1e9)]:
        print(f'  {a:>3}-{b if b < 1e8 else "inf":>3} m: {((dist >= a) & (dist < b)).mean():.1%}')
    print('  max horizontal range %.1f m, 99th pct %.1f m' % (dist.max(), np.percentile(dist, 99)))
    # points on a car-sized target: count returns in 0.5 m rings at given ranges with 0.3 < h < 1.6
    for R in (10, 20, 40):
        print(f'  ring spacing on the road at {R} m: beams hitting ground between {R-2} and {R+2} m:',
              len(np.unique(np.nonzero(valid)[0][(np.abs(dist - R) < 2) & (hz < 0.25)])))

    # top view: x up, y left; 10 px per metre over x in [-30, 50], y in [-25, 25]
    k, x0, x1, y0, y1 = 10, -32, 52, -26, 26
    Wb, Hb = (y1 - y0) * k, (x1 - x0) * k
    bev = np.full((Hb, Wb, 3), 255.0)
    keep = (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)
    q, hq = p[keep], hz[keep]
    order = np.argsort(hq)                                # draw high points last
    q, hq = q[order], hq[order]
    t_low = np.clip(hq / 0.3, 0, 1)
    t_hi = np.clip((hq - 0.3) / 2.5, 0, 1)
    col = np.where((hq < 0.3)[:, None], lerp((200, 206, 214), (150, 160, 175), t_low),
                   lerp((15, 139, 141), (31, 58, 95), t_hi))
    rows = ((x1 - q[:, 0]) * k).astype(int)
    cols = ((y1 - q[:, 1]) * k).astype(int)
    ok = (rows >= 0) & (rows < Hb) & (cols >= 0) & (cols < Wb)
    for dr, dc in [(0, 0), (0, 1), (1, 0), (1, 1)]:           # 2x2 px dots
        rr, cc = np.clip(rows[ok] + dr, 0, Hb - 1), np.clip(cols[ok] + dc, 0, Wb - 1)
        bev[rr, cc] = col[ok]
    Image.fromarray(bev.astype(np.uint8)).save(out / 'bev.png')
    print('bev extent x', (x0, x1), 'y', (y0, y1), 'px/m', k, 'size', (Wb, Hb))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
