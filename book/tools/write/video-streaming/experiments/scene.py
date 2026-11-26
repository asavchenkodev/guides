#!/usr/bin/env python3
"""Render a synthetic forward-camera driving sequence (1280x720, 30 fps) as lossless FFV1.

Ray-casts a textured road (asphalt noise, dashed lane markings), building facades on both sides, a lead car and a
sky; the ego car drives at 15 m/s. Optional Gaussian sensor noise (sigma in 8-bit levels). Used as the reference
for every encoder experiment of the video-streaming chapter (no natural test sequences can be downloaded here).

usage: scene.py OUT.mkv [--frames 180] [--noise 2.0] [--cut 90]   (--cut: frame of a hard scene cut into a tunnel)
"""
import argparse, subprocess, numpy as np

W, H, FPS = 1280, 720, 30
F = 900.0                      # focal length in pixels (~70 deg HFOV)
CX, CY = W / 2, H / 2 - 40     # horizon slightly above centre
CAM_H = 1.4                    # camera height (m)
rng = np.random.default_rng(7)

def tex(n, scale):
    """Tileable multi-octave value noise in [0,1], n x n."""
    t = np.zeros((n, n))
    for o, a in ((scale, 1), (scale // 2, .5), (scale // 4, .25), (scale // 8, .12)):
        o = max(o, 1); g = rng.random((n // o + 1, n // o + 1)); g[-1, :] = g[0, :]; g[:, -1] = g[:, 0]
        i = np.arange(n) / o; i0 = i.astype(int); f = i - i0
        r = g[i0][:, i0] * (1 - f)[None, :] + g[i0][:, i0 + 1] * f[None, :]
        r2 = g[i0 + 1][:, i0] * (1 - f)[None, :] + g[i0 + 1][:, i0 + 1] * f[None, :]
        t += a * (r * (1 - f)[:, None] + r2 * f[:, None])
    return (t - t.min()) / (t.max() - t.min())

ASPH = tex(1024, 64)           # 1 texel = 2 cm -> 20.48 m tile
FAC = tex(1024, 128)
SKY = tex(1024, 256)
BCOL = rng.uniform(0.35, 0.85, (64, 3))   # building colours

def render(t, tunnel=False):
    v, u = np.mgrid[0:H, 0:W].astype(np.float64)
    dx, dy = (u - CX) / F, (CY - v) / F          # ray direction (x right, y up, z forward = 1)
    zpos = 15.0 * t                              # ego travelled distance
    img = np.zeros((H, W, 3))
    # sky
    s = SKY[(v.astype(int) * 2) % 1024, ((u + 30 * t) * 0.8).astype(int) % 1024]
    img[:] = np.stack([0.55 + 0.25 * s, 0.70 + 0.2 * s, 0.92 + 0.05 * s], -1) * (1 - 0.25 * np.clip(dy * 3, 0, 1))[..., None]
    depth = np.full((H, W), np.inf)
    # side facades at x = +-8 m, height 0..12 m above road
    for side in (-1, 1):
        with np.errstate(divide='ignore', invalid='ignore'):
            z = np.where(dx * side > 1e-4, 8.0 / (dx * side), np.inf)
        yw = CAM_H + dy * z
        hit = (yw > 0) & (yw < 12 - 3 * (side > 0)) & (z < depth) & (z < 200)
        zw = z + zpos
        b = (np.floor(zw / 14).astype(int) * 7 + (side > 0) * 3) % 64
        n = FAC[(yw * 50).astype(int) % 1024, (zw * 50).astype(int) % 1024]
        win = ((zw % 3.5) > 1.0) & ((zw % 3.5) < 2.6) & ((yw % 3.0) > 1.0) & ((yw % 3.0) < 2.3) & (yw > 1.2)
        col = BCOL[b] * (0.75 + 0.35 * n)[..., None]
        col = np.where(win[..., None], np.array([0.18, 0.22, 0.28]) + 0.25 * n[..., None], col)
        col *= np.clip(1.15 - z / 160, 0.4, 1)[..., None]
        img = np.where(hit[..., None], col, img); depth = np.where(hit, z, depth)
    # road (y = -CAM_H)
    with np.errstate(divide='ignore', invalid='ignore'):
        z = np.where(dy < -1e-4, CAM_H / -dy, np.inf)
    xw = dx * z; zw = z + zpos
    hit = (z < depth)
    a = ASPH[(zw * 50).astype(int) % 1024, (xw * 50).astype(int) % 1024]
    road = 0.30 + 0.18 * a
    lane = (((np.abs(xw - 1.75) < 0.08) | (np.abs(xw + 5.25) < 0.08)) & ((zw % 12) < 3)) | (np.abs(xw + 1.75) < 0.08) | (np.abs(xw - 5.25) < 0.1)
    road = np.where(lane, 0.85 + 0.1 * a, road)
    road = np.where(np.abs(xw) > 7, 0.45 + 0.2 * a, road)         # pavement
    road *= np.clip(1.1 - z / 220, 0.5, 1)
    img = np.where(hit[..., None], road[..., None] * np.array([1, 1, 1.02]), img); depth = np.where(hit, z, depth)
    # lead car: box 1.8 m wide, 1.5 m high, distance oscillates 18..26 m, offset in the ego lane
    zc = 22 + 4 * np.sin(t * 0.9)
    x0, x1 = -0.9 + 0.3 * np.sin(t * 0.4), 0.9 + 0.3 * np.sin(t * 0.4)
    u0, u1 = CX + F * x0 / zc, CX + F * x1 / zc
    v0, v1 = CY - F * (1.5 - CAM_H) / zc, CY + F * CAM_H / zc
    car = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    cv = (v - v0) / (v1 - v0); cu = (u - u0) / (u1 - u0)
    body = np.where(cv < 0.35, 0.25, 0.62)[..., None] * np.array([0.75, 0.12, 0.12])
    light = (cv > 0.5) & (cv < 0.65) & ((cu < 0.18) | (cu > 0.82))
    body = np.where(light[..., None], np.array([0.95, 0.25, 0.2]), body)
    plate = (cv > 0.7) & (cv < 0.82) & (np.abs(cu - 0.5) < 0.13)
    body = np.where(plate[..., None], np.array([0.92, 0.92, 0.88]), body)
    img = np.where(car[..., None], body, img)
    if tunnel:
        img = img * np.array([0.42, 0.36, 0.22]) + 0.02
    return img

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--frames', type=int, default=180)
    ap.add_argument('--noise', type=float, default=2.0); ap.add_argument('--cut', type=int, default=-1)
    a = ap.parse_args()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                          '-i', '-', '-pix_fmt', 'yuv420p', '-c:v', 'ffv1', a.out], stdin=subprocess.PIPE)
    nrng = np.random.default_rng(1)
    for i in range(a.frames):
        im = render(i / FPS, tunnel=(a.cut >= 0 and i >= a.cut)) * 255
        if a.noise > 0: im = im + nrng.normal(0, a.noise, im.shape)
        p.stdin.write(np.clip(im + 0.5, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
