"""Real lidar frame for Figures 4.3 and 4.4: decode one Ouster OS0-128 frame (numpy only) and render it.

Input: tools/images/sources/automotive-sensors/OS-0-128-U1_v2.3.0_1024x10.{pcap,json}, the test recording in
ouster-lidar/ouster-sdk (tests/pcaps, BSD-3-Clause, Ouster Inc.). One full frame: 64 UDP packets x 16 columns,
profile RNG15_RFL8_NIR8 (range in 8 mm units, 8-bit reflectivity, 8-bit ambient near-infrared).

Output (book/img/automotive-sensors/):
  lidar-frame-strips.jpg   range / reflectivity / ambient, front half of the sweep, 2x nearest-neighbour upscaled
  lidar-frame-bev.jpg      the same frame from above (bird's-eye view), coloured by height
Prints the numbers the captions quote.

    python3 book/tools/write/automotive-sensors/experiments/ouster_frame.py
"""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

BOOK = Path(__file__).resolve().parents[4]
SRC = BOOK / 'tools/images/sources/automotive-sensors/OS-0-128-U1_v2.3.0_1024x10'
OUT = BOOK / 'img/automotive-sensors'

# viridis control points (matplotlib's viridis, CC0)
VIR = np.array([[68, 1, 84], [72, 40, 120], [62, 74, 137], [49, 104, 142], [38, 130, 142], [31, 158, 137],
                [53, 183, 121], [109, 205, 89], [180, 222, 44], [253, 231, 37]], float) / 255


def cmap(v):
    v = np.clip(v, 0, 1) * (len(VIR) - 1)
    i = np.minimum(v.astype(int), len(VIR) - 2)
    f = (v - i)[..., None]
    return VIR[i] * (1 - f) + VIR[i + 1] * f


def udp_payloads(fn):
    b = Path(fn).read_bytes()
    assert struct.unpack('<I', b[:4])[0] == 0xa1b2c3d4
    o = 24
    while o < len(b):
        _, _, incl, _ = struct.unpack('<IIII', b[o:o + 16])
        d = b[o + 16:o + 16 + incl]
        o += 16 + incl
        ip = d[14:]                                   # Ethernet header
        yield ip[(ip[0] & 15) * 4 + 8:]               # skip IPv4 + UDP headers


def decode():
    m = json.loads(Path(str(SRC) + '.json').read_text())
    df = m['data_format']
    W, H = df['columns_per_frame'], df['pixels_per_column']
    assert df['udp_profile_lidar'] == 'RNG15_RFL8_NIR8'
    colb = 12 + 4 * H
    rng, rfl, nir = (np.zeros((H, W)) for _ in range(3))
    for pay in udp_payloads(str(SRC) + '.pcap'):
        if len(pay) != 32 + 16 * colb + 32:
            continue                                  # IMU packets
        for c in range(16):
            o = 32 + c * colb
            _, mid, st = struct.unpack('<QHH', pay[o:o + 12])
            if not st & 1:
                continue
            px = np.frombuffer(pay[o + 12:o + colb], np.uint8).reshape(H, 4)
            rng[:, mid] = (px[:, :2].copy().view('<u2')[:, 0] & 0x7fff) * 8.0
            rfl[:, mid], nir[:, mid] = px[:, 2], px[:, 3]
    # 3D points in the staggered layout (Ouster sensor-frame formula), then destagger everything
    alt = np.radians(m['beam_altitude_angles'])[:, None]
    az = -np.radians(m['beam_azimuth_angles'])[:, None]
    n = m['lidar_origin_to_beam_origin_mm']
    enc = 2 * np.pi * (1 - np.arange(W)[None, :] / W)
    x = (rng - n) * np.cos(enc + az) * np.cos(alt) + n * np.cos(enc)
    y = (rng - n) * np.sin(enc + az) * np.cos(alt) + n * np.sin(enc)
    z = (rng - n) * np.sin(alt) * np.ones_like(enc)
    T = np.array(m['lidar_to_sensor_transform'], float).reshape(4, 4)
    P = np.stack([x, y, z], -1) @ T[:3, :3].T / 1000.0 + T[:3, 3] / 1000.0
    P[rng == 0] = np.nan
    shift = df['pixel_shift_by_row']

    def ds(a):
        return np.stack([np.roll(a[i], shift[i], axis=0) for i in range(H)])
    return m, ds(rng) / 1000.0, ds(rfl), ds(nir), ds(P)


def strips(r, rfl, nir, c0, c1):
    rr, ff, aa = r[:, c0:c1], rfl[:, c0:c1], nir[:, c0:c1]
    valid = rr > 0
    # range: viridis on log range 1..60 m (near = yellow, far = purple), no return = dark grey
    v = 1 - (np.log(np.clip(rr, 1, 60)) / np.log(60))
    rgb_r = cmap(v)
    rgb_r[~valid] = 0.16
    g = lambda a, hi: np.repeat(np.clip(a / hi, 0, 1)[..., None], 3, -1) ** 0.75
    rgb_f = g(ff, np.percentile(ff[valid], 99.5))
    rgb_f[~valid] = 0.16
    rgb_a = g(aa, np.percentile(aa, 99.5))
    gap = np.ones((3, c1 - c0, 3))
    im = np.concatenate([rgb_r, gap, rgb_f, gap, rgb_a])
    im = (im * 255).astype(np.uint8).repeat(2, 0).repeat(2, 1)
    Image.fromarray(im).save(OUT / 'lidar-frame-strips.jpg', quality=88, optimize=True, progressive=True)
    return im.shape


PX_M, XL, XR, YB, YF = 36, -16.0, 16.0, -8.0, 22.0       # BEV: 36 px per metre, lateral and forward window


def bev_xy(P, fwd):
    """Rotate sensor-frame x, y so that `fwd` points up; returns lateral (right +) and forward coordinates."""
    left = np.array([-fwd[1], fwd[0]])
    return -(P[..., :2] @ left), P[..., :2] @ fwd


def render_bev(P, c0, c1):
    """Top view of the frame, forward = strip centre direction, coloured by height above the lowest ground."""
    cc = (c0 + c1) // 2
    fwd = np.nanmedian(P[100:, cc - 3:cc + 3, :2].reshape(-1, 2), 0)
    fwd /= np.linalg.norm(fwd)
    pts = P.reshape(-1, 3)
    pts = pts[~np.isnan(pts[:, 0])]
    pts = pts[pts[:, 2] < 3.0]                          # drop tree canopy above 3 m so the street stays visible
    lat, fw = bev_xy(pts, fwd)
    W, H = int((XR - XL) * PX_M), int((YF - YB) * PX_M)
    u = ((lat - XL) * PX_M).astype(int)
    v = ((YF - fw) * PX_M).astype(int)
    ground = np.percentile(pts[:, 2], 5)
    col = cmap((pts[:, 2] - ground) / 4.0)
    k = (u >= 0) & (u < W - 1) & (v >= 0) & (v < H - 1)
    order = np.argsort(pts[k, 2])                        # higher points drawn last
    img = np.full((H, W, 3), 0.07)
    uu, vv, cc_ = u[k][order], v[k][order], col[k][order]
    for du, dv in [(0, 0), (1, 0), (0, 1), (1, 1)]:
        img[vv + dv, uu + du] = cc_
    Image.fromarray((img * 255).astype(np.uint8)).save(OUT / 'lidar-frame-bev.jpg', quality=86, optimize=True,
                                                        progressive=True)
    return fwd, ground, (W, H), int(k.sum())


def where(P, fwd, rows, cols):
    """Median BEV pixel position and range of an image region (for the SVG labels)."""
    q = P[rows[0]:rows[1], cols[0]:cols[1]].reshape(-1, 3)
    q = q[~np.isnan(q[:, 0])]
    lat, fw = bev_xy(q, fwd)
    la, fo = np.median(lat), np.median(fw)
    return round((la - XL) * PX_M), round((YF - fo) * PX_M), round(float(np.hypot(la, fo)), 1)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    m, r, rfl, nir, P = decode()
    H, W = r.shape
    valid = r > 0
    print(f"{m['prod_line']} fw {m['build_rev']}, {m['lidar_mode']}: {H} x {W} = {H * W} directions, "
          f"{valid.sum()} with an echo ({valid.mean():.0%})")
    alt = m['beam_altitude_angles']
    print(f'vertical field {alt[0]:+.1f} .. {alt[-1]:+.1f} deg, mean beam spacing {(alt[0] - alt[-1]) / (H - 1):.2f} deg, '
          f'horizontal step {360 / W:.3f} deg')
    print('range percentiles 1/50/90/99/max m:', np.percentile(r[valid], [1, 50, 90, 99, 100]).round(1))
    c0, c1 = 256, 768
    print('strips', strips(r, rfl, nir, c0, c1), 'columns', c0, c1)
    fwd, ground, size, n = render_bev(P, c0, c1)
    print('bev size', size, 'points', n, 'ground z', round(float(ground), 2))
    for name, rows, cols in [('cyclist', (70, 100), (355, 380)), ('suv', (75, 110), (660, 760))]:
        print(name, 'bev px x, y, range m:', where(P, fwd, rows, cols))
    # no-return share in the upper rows (sky) vs lower rows of the crop
    print('echo share top 40 rows / bottom 60 rows of the crop:', valid[:40, c0:c1].mean().round(2),
          valid[68:, c0:c1].mean().round(2))
