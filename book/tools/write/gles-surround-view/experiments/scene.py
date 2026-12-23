"""Synthetic parking scene seen by four fisheye cameras. Writes NV12 frames, calibration and the car mesh for sv_gles.c.
Vehicle frame: x forward, y left, z up, origin on the ground under the middle of the car. Lens: r = f * theta."""
import sys, numpy as np
from pathlib import Path
W, H = 1920, 1536
F, CX, CY = 579.0, 960.0, 768.0            # 190 deg across 1920 px
CAMS = {                                   # position [m], yaw (0 = forward, + = left), pitch down [deg]
    'front': ((2.35, 0.0, 0.70), 0, 25), 'left': ((0.70, 1.05, 1.00), 90, 45),
    'rear': ((-2.35, 0.0, 0.95), 180, 30), 'right': ((0.70, -1.05, 1.00), -90, 45)}
NAMES = list(CAMS)
GAIN = {'front': (1, 1, 1), 'left': (0.80, 0.82, 0.88), 'rear': (1.10, 1.06, 0.98), 'right': (1.18, 1.16, 1.10)}
POLE = (3.75, 2.35, 0.11, 1.0)             # x, y, radius, height


def rot(yaw, pitch):
    """Rows: camera right, down, forward axes in the vehicle frame (R_cam_from_vehicle)."""
    a, p = np.radians(yaw), np.radians(pitch)
    fwd = np.array([np.cos(a) * np.cos(p), np.sin(a) * np.cos(p), -np.sin(p)])
    right = np.array([np.sin(a), -np.cos(a), 0.0])
    return np.stack([right, np.cross(fwd, right), fwd])


def project(name, P):
    """Vehicle points (...,3) -> pixel u, v and angle from the optical axis."""
    pos, yaw, pitch = CAMS[name]
    d = (P - np.array(pos)) @ rot(yaw, pitch).T
    rxy = np.hypot(d[..., 0], d[..., 1])
    th = np.arctan2(rxy, d[..., 2])
    k = np.where(rxy > 1e-9, F * th / np.maximum(rxy, 1e-9), 0)
    return CX + k * d[..., 0], CY + k * d[..., 1], th


def hashn(ix, iy):
    v = np.sin(ix * 127.1 + iy * 311.7) * 43758.5453
    return v - np.floor(v)


def ground(x, y):
    n = hashn(np.floor(x * 45), np.floor(y * 45)) * 0.05 + hashn(np.floor(x * 9), np.floor(y * 9)) * 0.03
    c = np.stack([0.30 + n, 0.31 + n, 0.33 + n], -1)
    white = np.zeros(x.shape, bool)
    for y0 in (1.6, -1.6):                                        # own slot
        white |= (abs(y - y0) < 0.06) & (abs(x) < 2.9)
    for xs in np.arange(-8.7, 9, 2.9):                             # slots on both sides
        white |= (abs(x - xs) < 0.06) & (abs(y) > 3.2) & (abs(y) < 8)
    white |= (abs(abs(y) - 3.2) < 0.06) & (abs(x) < 8.7)
    zebra = (x > 4.6) & (x < 7.0) & (abs(y) < 2.6) & (np.floor((y + 2.6) / 0.52) % 2 == 0)
    white |= zebra
    c[white] = (0.86, 0.86, 0.84)
    hatch = (x < -4.0) & (x > -6.6) & (abs(y) < 2.3) & (((x + y) % 0.9) < 0.16)
    c[hatch] = (0.88, 0.70, 0.18)
    return c


BOXES = [((-1.9, 4.0, 0.25), (2.5, 5.75, 1.45), (0.62, 0.16, 0.14)),      # parked red car: body
         ((-1.1, 4.15, 1.45), (1.5, 5.6, 1.95), (0.16, 0.18, 0.21)),      # its cabin
         ((-4.6, -6.3, 0.2), (-0.4, -4.5, 1.5), (0.15, 0.33, 0.55)),      # parked blue car
         ((-3.6, -6.1, 1.5), (-1.3, -4.7, 2.0), (0.16, 0.18, 0.21)),
         ((-14, 11.5, 0), (14, 12.5, 6), (0.66, 0.60, 0.52)), ((-14, -12.5, 0), (14, -11.5, 6), (0.58, 0.60, 0.60)),
         ((13, -12, 0), (14, 12, 5), (0.52, 0.45, 0.40)), ((-14, -12, 0), (-13, 12, 4), (0.45, 0.50, 0.45))]


def trace(o, d):
    """o: (3,), d: (N,3) unit rays -> colour (N,3)."""
    o = np.asarray(o, float); N = len(d)
    t = np.full(N, 1e9); col = np.empty((N, 3))
    k = np.clip(d[:, 2], 0, 1)[:, None]
    col[:] = (1 - k) * np.array([0.80, 0.85, 0.90]) + k * np.array([0.45, 0.62, 0.85])
    with np.errstate(divide='ignore', invalid='ignore'):
        tg = np.where(d[:, 2] < -1e-6, -o[2] / d[:, 2], 1e9)
        hit = tg < 60
        g = ground(o[0] + tg[hit] * d[hit, 0], o[1] + tg[hit] * d[hit, 1])
        col[hit] = g; t[hit] = tg[hit]
        for lo, hi, c in BOXES:
            t1 = (np.array(lo) - o) / d; t2 = (np.array(hi) - o) / d
            tn = np.minimum(t1, t2); ax = tn.argmax(1); tn = tn.max(1); tf = np.maximum(t1, t2).min(1)
            h = (tn < tf) & (tn > 0.01) & (tn < t)
            p = o + tn[h, None] * d[h]
            sh = np.array([0.78, 0.92, 1.10])[ax[h]][:, None] * np.array(c)
            if hi[2] >= 4:                                         # walls: windows
                q = np.where(ax[h] == 0, p[:, 1], p[:, 0])
                win = (q % 2.2 > 0.6) & (p[:, 2] % 2.0 > 0.8) & (p[:, 2] % 2.0 < 1.7)
                sh[win] = (0.25, 0.32, 0.38)
            col[h] = sh; t[h] = tn[h]
        px, py, r, hh = POLE                                       # striped pole
        a = d[:, 0] ** 2 + d[:, 1] ** 2; b = (o[0] - px) * d[:, 0] + (o[1] - py) * d[:, 1]
        c0 = (o[0] - px) ** 2 + (o[1] - py) ** 2 - r * r
        disc = b * b - a * c0
        tp = (-b - np.sqrt(np.maximum(disc, 0))) / a
        z = o[2] + tp * d[:, 2]
        h = (disc > 0) & (tp > 0.01) & (tp < t) & (z > 0) & (z < hh)
        nx = (o[0] + tp[h] * d[h, 0] - px) / r
        s = (0.75 + 0.25 * nx)[:, None]
        col[h] = np.where(((z[h] / 0.2).astype(int) % 2 == 0)[:, None], np.array([0.95, 0.45, 0.08]), np.array([0.93, 0.93, 0.93])) * s
    return np.clip(col, 0, 1)


def camera_image(name, ss=2):
    pos, yaw, pitch = CAMS[name]; R = rot(yaw, pitch)
    acc = np.zeros((H, W, 3), np.float32)
    for i in range(ss):
        for j in range(ss):
            v, u = np.mgrid[0:H, 0:W].astype(np.float64)
            x, y = u + (i + .5) / ss - CX, v + (j + .5) / ss - CY
            r = np.hypot(x, y); th = r / F
            s = np.where(r > 1e-9, np.sin(th) / np.maximum(r, 1e-9), 1 / F)
            d = np.stack([x * s, y * s, np.cos(th)], -1).reshape(-1, 3) @ R
            c = trace(pos, d).reshape(H, W, 3)
            c[th > np.radians(97)] = 0
            acc += c / ss ** 2
    return np.clip(acc * np.array(GAIN[name], np.float32), 0, 1)


def nv12(rgb, pitch=2048):
    """BT.709 full range, 4:2:0, padded rows."""
    Y = rgb @ np.array([0.2126, 0.7152, 0.0722]); Cb = (rgb[..., 2] - Y) / 1.8556; Cr = (rgb[..., 0] - Y) / 1.5748
    out = np.zeros((H * 3 // 2, pitch), np.uint8)
    out[:H, :W] = np.rint(Y * 255)
    sub = lambda c: np.clip(np.rint(c.reshape(H // 2, 2, W // 2, 2).mean((1, 3)) * 255 + 128), 0, 255)
    out[H:, 0:W:2] = sub(Cb); out[H:, 1:W:2] = sub(Cr)
    return out


if __name__ == '__main__':
    from PIL import Image
    out = Path(sys.argv[1]); out.mkdir(exist_ok=True)
    for n in NAMES:
        im = camera_image(n)
        nv12(im).tofile(out / f'{n}.nv12')
        Image.fromarray((im * 255).astype(np.uint8)).save(out / f'{n}.png')
        print(n, 'done', flush=True)
