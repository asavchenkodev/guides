"""PointPillars input encoding on a simulated 32-beam lidar sweep (section 7 of the BEV chapter).

The scene: flat road, the sensor 1.8 m above it, five parked cars (4.5 x 1.8 x 1.5 m boxes), one truck
(10 x 2.5 x 3.5 m) and three pedestrians (0.6 x 0.6 x 1.8 m). The lidar has 32 beams from -30 to +10 degrees and
1080 azimuth steps per turn (one sweep at 20 Hz), maximum range 70 m. Only the geometry matters here.

Pillar grid as in CenterPoint's pillar configuration for nuScenes: 0.2 m pillars over +-51.2 m (512 x 512), at most 20 points per
pillar, at most 30 000 non-empty pillars, 9 input features per point.

Run: python3 experiments/pillars.py
"""
import numpy as np

rng = np.random.default_rng(0)
SENSOR_Z = 1.8
BOXES = [  # cx, cy, length, width, height, yaw (rad); z from the road
    (8, 3.5, 4.5, 1.8, 1.5, 0.0), (14, 3.5, 4.5, 1.8, 1.5, 0.05), (20, -3.5, 4.5, 1.8, 1.5, 0.0),
    (-9, 3.4, 4.5, 1.8, 1.5, 0.0), (32, 6.0, 4.5, 1.8, 1.5, 1.57), (25, 3.8, 10, 2.5, 3.5, 0.0),
    (6, -6.0, 0.6, 0.6, 1.8, 0.0), (11, 7.0, 0.6, 0.6, 1.8, 0.0), (-4, -5.0, 0.6, 0.6, 1.8, 0.0)]


def ray_box(o, d, box):
    cx, cy, L, W, Hh, yaw = box
    c, s = np.cos(-yaw), np.sin(-yaw)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    oo = R @ (o - np.array([cx, cy, -SENSOR_Z]))
    dd = d @ R.T
    lo = np.array([-L / 2, -W / 2, 0.0])
    hi = np.array([L / 2, W / 2, Hh])
    with np.errstate(divide='ignore', invalid='ignore'):
        t1 = (lo - oo) / dd
        t2 = (hi - oo) / dd
    tmin = np.nanmax(np.minimum(t1, t2), axis=1)
    tmax = np.nanmin(np.maximum(t1, t2), axis=1)
    hit = (tmax >= tmin) & (tmax > 0)
    return np.where(hit, np.maximum(tmin, 0), np.inf)


def sweep():
    el = np.radians(np.linspace(-30, 10, 32))
    az = np.radians(np.arange(1080) / 3.0)
    E, A = np.meshgrid(el, az, indexing='ij')
    d = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], -1).reshape(-1, 3)
    o = np.zeros(3)
    t = np.full(len(d), np.inf)
    with np.errstate(divide='ignore'):
        tg = np.where(d[:, 2] < 0, -SENSOR_Z / d[:, 2], np.inf)
    t = np.minimum(t, tg)
    for b in BOXES:
        t = np.minimum(t, ray_box(o, d, b))
    keep = t < 70
    p = d[keep] * t[keep, None]
    p += rng.normal(0, 0.02, p.shape)          # 2 cm range noise
    inten = rng.uniform(0, 1, len(p))
    return np.column_stack([p, inten]), len(d)


def pillarize(pts, lo=-51.2, hi=51.2, res=0.2, max_pts=20, max_pillars=30000):
    n = int(round((hi - lo) / res))
    ix = np.floor((pts[:, 0] - lo) / res).astype(int)
    iy = np.floor((pts[:, 1] - lo) / res).astype(int)
    ok = (ix >= 0) & (ix < n) & (iy >= 0) & (iy < n)
    pts, ix, iy = pts[ok], ix[ok], iy[ok]
    key = ix * n + iy
    uniq, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    P = min(len(uniq), max_pillars)
    tensor = np.zeros((P, max_pts, 9), np.float32)
    fill = np.zeros(P, int)
    for i, (pt, k) in enumerate(zip(pts, inv)):
        if k >= P or fill[k] >= max_pts:
            continue
        tensor[k, fill[k], :4] = pt
        fill[k] += 1
    # augment: offsets to the pillar's point mean (xc, yc, zc) and to the pillar centre (xp, yp)
    for k in range(P):
        m = fill[k]
        q = tensor[k, :m, :3]
        mean = q.mean(0)
        cx = lo + (uniq[k] // n + 0.5) * res
        cy = lo + (uniq[k] % n + 0.5) * res
        tensor[k, :m, 4:7] = q - mean
        tensor[k, :m, 7] = q[:, 0] - cx
        tensor[k, :m, 8] = q[:, 1] - cy
    return tensor, fill, n, cnt


def main():
    pts, nrays = sweep()
    print(f'rays {nrays}, returns {len(pts)}')
    tensor, fill, n, cnt = pillarize(pts)
    P = tensor.shape[0]
    print(f'grid {n} x {n} = {n * n} pillars; non-empty {P} ({P / (n * n) * 100:.2f}%)')
    print(f'points per non-empty pillar: mean {cnt.mean():.1f}, median {np.median(cnt):.0f}, max {cnt.max()}; '
          f'pillars truncated at 20: {(cnt > 20).sum()}')
    print('dense input tensor (P, N, D) =', tensor.shape, f'{tensor.nbytes / 2**20:.1f} MiB FP32')
    # PointNet: shared linear 9 -> 64 + BN + ReLU, max over points
    Wt = rng.normal(0, 0.3, (9, 64)).astype(np.float32)
    h = np.maximum(tensor @ Wt, 0)
    mask = (np.arange(20)[None, :] < fill[:, None])
    h[~mask] = 0
    feat = h.max(1)
    print('after shared MLP (P, N, C) =', h.shape, '-> max over points (P, C) =', feat.shape)
    print(f'scatter to pseudo-image (C, H, W) = (64, {n}, {n}): {64 * n * n * 2 / 2**20:.0f} MiB FP16, '
          f'{(1 - P / (n * n)) * 100:.1f}% of it zeros')
    # where the points are
    r = np.hypot(pts[:, 0], pts[:, 1])
    for a, b in [(0, 10), (10, 20), (20, 40), (40, 70)]:
        print(f'  returns at {a}-{b} m: {((r >= a) & (r < b)).mean() * 100:.0f}%')


if __name__ == '__main__':
    main()
