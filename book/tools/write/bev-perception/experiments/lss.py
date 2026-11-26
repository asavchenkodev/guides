"""Lift-splat geometry with real tensor shapes (section 4 and section 10 of the BEV chapter).

Two rigs share the same code:
  * 'pinhole': a nuScenes-like ring of six pinhole cameras, network input 704 x 256, feature stride 16 (44 x 16),
    59 depth bins from 1 to 60 m, BEV grid 128 x 128 at 0.8 m (+-51.2 m), as in BEVDet.
  * 'fisheye': four 190-degree fisheye cameras (equidistant model r = f * theta) on the bumpers and mirrors, input
    640 x 480 (stride 16 -> 40 x 30), 40 depth bins from 0.25 to 10.25 m, BEV grid 128 x 128 at 0.2 m (+-12.8 m).
Features are random: this script is about geometry, shapes and how many frustum points land in each BEV cell.

Run: python3 experiments/lss.py   (prints the numbers quoted in the chapter)
"""
import math
import time

import numpy as np
import torch

torch.manual_seed(0)


# ------------------------------------------------------------------ camera rigs (vehicle frame: x fwd, y left, z up)
def rot_vehicle_from_optical(yaw_deg, pitch_down_deg):
    base = np.array([[0, 0, 1.0], [-1.0, 0, 0], [0, -1.0, 0]])
    p, y = math.radians(pitch_down_deg), math.radians(yaw_deg)
    Ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
    Rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    return Rz @ Ry @ base


RIGS = {
    'pinhole': dict(
        img=(256, 704), stride=16, depth=(1.0, 60.0, 1.0), bev=(-51.2, 51.2, 0.8), z=(-5.0, 3.0),
        # name, x, y, z, yaw, pitch-down, focal (px at network resolution), model
        cams=[('front', 1.7, 0.0, 1.5, 0, 0, 560, 'pin'), ('front-left', 1.5, 0.5, 1.5, 55, 0, 560, 'pin'),
              ('front-right', 1.5, -0.5, 1.5, -55, 0, 560, 'pin'), ('back-left', 1.0, 0.5, 1.5, 110, 0, 560, 'pin'),
              ('back-right', 1.0, -0.5, 1.5, -110, 0, 560, 'pin'), ('back', 0.0, 0.0, 1.5, 180, 0, 300, 'pin')]),
    'fisheye': dict(
        img=(480, 640), stride=16, depth=(0.25, 10.25, 0.25), bev=(-12.8, 12.8, 0.2), z=(-1.0, 3.0),
        # equidistant fisheye: r = f * theta; f chosen so that 95 degrees off-axis reaches r = 300 px
        cams=[('front', 3.8, 0.0, 0.6, 0, 20, 300 / math.radians(95), 'fish'),
              ('rear', -1.0, 0.0, 0.9, 180, 30, 300 / math.radians(95), 'fish'),
              ('left', 2.0, 1.0, 1.0, 90, 45, 300 / math.radians(95), 'fish'),
              ('right', 2.0, -1.0, 1.0, -90, 45, 300 / math.radians(95), 'fish')]),
}


def pixel_rays(cam, H, W, stride):
    """Unit-free ray directions (optical frame) for every feature-map cell centre: (h, w, 3)."""
    _, _, _, _, _, _, f, model = cam
    hf, wf = H // stride, W // stride
    v = (torch.arange(hf) + 0.5) * stride
    u = (torch.arange(wf) + 0.5) * stride
    vv, uu = torch.meshgrid(v, u, indexing='ij')
    x, y = (uu - W / 2) / f, (vv - H / 2) / f
    if model == 'pin':
        d = torch.stack([x, y, torch.ones_like(x)], -1)
        valid = torch.ones_like(x, dtype=torch.bool)
    else:
        r = torch.sqrt(x ** 2 + y ** 2)          # = theta for the equidistant model (r_px / f)
        theta = r
        phi = torch.atan2(y, x)
        d = torch.stack([torch.sin(theta) * torch.cos(phi), torch.sin(theta) * torch.sin(phi), torch.cos(theta)], -1)
        valid = theta < math.radians(95)        # inside the image circle
    return d, valid


def frustum_points(rig):
    """3D points of every (camera, depth bin, feature row, feature col): (N, D, h, w, 3) in the vehicle frame."""
    H, W = rig['img']
    d0, d1, dd = rig['depth']
    depths = torch.arange(d0, d1, dd)                       # (D,)
    pts, valids = [], []
    for cam in rig['cams']:
        _, cx, cy, cz, yaw, pitch, _, model = cam
        rays, valid = pixel_rays(cam, H, W, rig['stride'])    # (h, w, 3)
        R = torch.tensor(rot_vehicle_from_optical(yaw, pitch), dtype=torch.float32)
        rv = rays @ R.T                                       # rays in vehicle orientation
        if model == 'pin':
            # depth bins are distances along the optical axis (z of the optical frame), as in LSS/BEVDet
            p = depths[:, None, None, None] * rv[None]        # (D, h, w, 3)
        else:
            # for a fisheye there is no image plane: bins are distances along the (unit) ray
            p = depths[:, None, None, None] * rv[None]
        p = p + torch.tensor([cx, cy, cz])
        pts.append(p)
        valids.append(valid[None].expand(len(depths), -1, -1))
    return torch.stack(pts), torch.stack(valids), depths


def splat(feats, pts, valid, rig):
    """Sum-pool frustum features into BEV cells. feats: (N, D, h, w, C); returns (C, X, Y) and per-cell counts."""
    lo, hi, res = rig['bev']
    nx = int(round((hi - lo) / res))
    C = feats.shape[-1]
    ix = ((pts[..., 0] - lo) / res).floor().long()
    iy = ((pts[..., 1] - lo) / res).floor().long()
    keep = valid & (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < nx) & (pts[..., 2] >= rig['z'][0]) & (pts[..., 2] < rig['z'][1])
    flat = (ix * nx + iy)[keep]                              # one linear BEV index per kept point
    bev = torch.zeros(nx * nx, C)
    bev.index_add_(0, flat, feats[keep])                     # the "splat": scatter-add
    counts = torch.bincount(flat, minlength=nx * nx)
    return bev.T.reshape(C, nx, nx), counts.reshape(nx, nx), keep


def report(name, C=64):
    rig = RIGS[name]
    H, W = rig['img']
    N = len(rig['cams'])
    pts, valid, depths = frustum_points(rig)
    D, h, w = pts.shape[1:4]
    print(f'== {name}: {N} cameras, input {W}x{H}, features {w}x{h}, D={D} bins')
    img = torch.randn(N, 3, H, W)
    print('  images               ', tuple(img.shape))
    ctx = torch.randn(N, C, h, w)                            # context features from the image backbone + neck
    logits = torch.randn(N, D, h, w) * 2
    prob = logits.softmax(1)                                 # depth distribution per pixel
    print('  context features     ', tuple(ctx.shape))
    print('  depth distribution   ', tuple(prob.shape))
    lifted = prob[:, :, None] * ctx[:, None]                 # outer product: (N, D, C, h, w)
    print('  lifted frustum       ', tuple(lifted.shape), f'= {lifted.numel() / 1e6:.1f} M values, '
          f'{lifted.numel() * 2 / 2**20:.0f} MiB in FP16')
    print('  frustum point xyz    ', tuple(pts.shape))
    feats = lifted.permute(0, 1, 3, 4, 2)                    # (N, D, h, w, C)
    t = time.perf_counter()
    bev, counts, keep = splat(feats, pts, valid, rig)
    dt = (time.perf_counter() - t) * 1e3
    lo, hi, res = rig['bev']
    nx = counts.shape[0]
    print('  BEV features         ', tuple(bev.shape), f'({nx}x{nx} cells of {res} m)')
    tot = pts.shape[0] * D * h * w
    print(f'  points: {tot} total, {int(keep.sum())} inside the grid ({keep.float().mean() * 100:.0f}%), '
          f'splat on CPU {dt:.0f} ms')
    occ = (counts > 0).float().mean() * 100
    print(f'  BEV cells that receive at least one point: {occ:.0f}%')
    # density versus range from the vehicle centre
    c = (torch.arange(nx) + 0.5) * res + lo
    XX, YY = torch.meshgrid(c, c, indexing='ij')
    rr = torch.sqrt(XX ** 2 + YY ** 2)
    edges = [0, 5, 10, 20, 30, 40, 51.2] if name == 'pinhole' else [0, 2, 4, 6, 8, 10, 12.8]
    for a, b in zip(edges[:-1], edges[1:]):
        m = (rr >= a) & (rr < b)
        cm = counts[m].float()
        print(f'    {a:5.1f}-{b:5.1f} m: mean {cm.mean():6.1f} points/cell, empty {(cm == 0).float().mean() * 100:4.0f}%')
    # one pixel's journey: front camera, centre column, a row below the horizon, the most likely depth bin
    cam = 0
    r, col = (h * 3) // 4 if name == 'pinhole' else h - 4, w // 2
    k = int(prob[cam, :, r, col].argmax())
    p = pts[cam, k, r, col]
    ix, iy = int(((p[0] - lo) / res).floor()), int(((p[1] - lo) / res).floor())
    print(f'  pixel journey: cam {rig["cams"][cam][0]}, feature cell (row {r}, col {col}) = image pixel '
          f'({(col + .5) * rig["stride"]:.0f}, {(r + .5) * rig["stride"]:.0f}); most likely bin {k} = {depths[k]:.2f} m '
          f'(p = {prob[cam, k, r, col]:.2f}) -> xyz ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f}) -> BEV cell ({ix}, {iy})')
    return dict(counts=counts.numpy(), rig=rig)


if __name__ == '__main__':
    report('pinhole')
    report('fisheye')
