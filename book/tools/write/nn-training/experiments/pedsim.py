#!/usr/bin/env python3
"""Synthetic "pedestrian patch" data for the nn-training chapter experiments.

A camera crop of 32 x 32 grey pixels either contains a pedestrian-like figure (body, head, legs) or only
background and clutter, including hard negatives that look similar (poles, sign posts, bushes). Every crop
belongs to a *drive*: frames of one drive share the background texture and lighting and differ only by small
shifts, new noise and new objects, like consecutive frames of a recording. Per-crop attributes allow slicing:
light (day/night), size (near/far), occluded, hard_negative.

The point is not realism but a dataset with the same *structure* as a real one (drives, slices, near-duplicate
frames, a long tail of hard cases), small enough to train many runs on a laptop CPU.
"""
import numpy as np

S = 32
_yy, _xx = np.mgrid[0:S, 0:S].astype(np.float32)


def _soft(d, edge=0.7):
    """soft inside-mask from a signed distance (negative inside)"""
    return 1.0 / (1.0 + np.exp(d / edge))


def _ellipse(cx, cy, rx, ry):
    d = np.sqrt(((_xx - cx) / rx) ** 2 + ((_yy - cy) / ry) ** 2)
    return _soft((d - 1.0) * min(rx, ry))


def _rect(x0, y0, x1, y1):
    dx = np.maximum(x0 - _xx, _xx - x1)
    dy = np.maximum(y0 - _yy, _yy - y1)
    return _soft(np.maximum(dx, dy))


def _drive_params(rng, night):
    # a drive: background level, a low-frequency texture, a gain and noise level for its light condition
    p = dict(night=night, bg=rng.uniform(0.35, 0.65), tex=[], )
    for _ in range(4):
        p['tex'].append((rng.uniform(-6, 38), rng.uniform(-6, 38), rng.uniform(4, 14), rng.uniform(4, 14),
                         rng.uniform(-0.15, 0.15)))
    if night:
        p['gain'] = rng.uniform(0.22, 0.4); p['noise'] = rng.uniform(0.035, 0.06); p['lamps'] = rng.uniform(0.2, 0.6)
    else:
        p['gain'] = rng.uniform(0.85, 1.15); p['noise'] = rng.uniform(0.015, 0.03); p['lamps'] = 0.0
    return p


def _person(img, rng, near, occluded, contrast):
    h = rng.uniform(17, 24) if near else rng.uniform(8, 12.5)
    cx = 16 + rng.uniform(-3, 3); top = 16 - h / 2 + rng.uniform(-2.5, 2.5)
    w = h / rng.uniform(3.2, 4.2); head = h / 7.5
    sign = rng.choice([-1.0, 1.0])
    m = _ellipse(cx, top + head, head, head)                                         # head
    m = np.maximum(m, _ellipse(cx, top + 2 * head + 0.28 * h, w / 2, 0.27 * h))      # torso
    leg_top = top + 2 * head + 0.48 * h; leg_w = max(w * 0.22, 0.7)
    spread = rng.uniform(0.0, 0.25) * w
    for s in (-1, 1):
        m = np.maximum(m, _rect(cx + s * (w * 0.18 + spread) - leg_w / 2, leg_top,
                                cx + s * (w * 0.18 + spread) + leg_w / 2, top + h))
    if occluded:  # a car bonnet / box hides the lower part
        cut = top + h * rng.uniform(0.45, 0.7)
        m = m * (1.0 - _rect(-2, cut, 34, 34))
    return img + sign * contrast * m


def _clutter(img, rng, hard):
    # generic clutter: boxes and blobs; hard negatives: poles, sign posts, bushes on a stem
    for _ in range(rng.integers(0, 3)):
        x0, y0 = rng.uniform(-4, 30, 2); img = img + rng.uniform(-0.2, 0.2) * _rect(x0, y0, x0 + rng.uniform(3, 12),
                                                                                       y0 + rng.uniform(3, 10))
    if hard:
        kind = rng.integers(0, 3); cx = 16 + rng.uniform(-4, 4); c = rng.choice([-1, 1]) * rng.uniform(0.15, 0.4)
        if kind == 0:   # pole
            wpole = rng.uniform(1.0, 2.6); img = img + c * _rect(cx - wpole / 2, rng.uniform(-4, 6), cx + wpole / 2, 34)
        elif kind == 1:  # sign post: a disc on a thin pole (head + body look-alike)
            r = rng.uniform(2.2, 4.0); cy = rng.uniform(5, 12)
            img = img + c * np.maximum(_ellipse(cx, cy, r, r), _rect(cx - 0.6, cy, cx + 0.6, 34))
        else:            # bush on a stem
            img = img + c * np.maximum(_ellipse(cx, rng.uniform(8, 16), rng.uniform(4, 7), rng.uniform(4, 8)),
                                       _rect(cx - 1, 14, cx + 1, 34))
    return img


def make(n_drives, frames_per_drive, seed, night_frac=0.3, pos_frac=0.5, far_frac=0.4, occ_frac=0.2, hard_frac=0.35,
         night_only=False, day_only=False, burst=1):
    """Returns dict of arrays: x (N,1,32,32) float32 in [0,1], y, drive, night, far, occluded, hard.

    burst > 1: the drive is a sequence of scenes, each seen in `burst` consecutive frames that differ only by a
    one-pixel jitter and new sensor noise (the same pedestrian or pole in neighbouring frames, as at 30 fps)."""
    rng = np.random.default_rng(seed)
    N = n_drives * frames_per_drive
    X = np.empty((N, 1, S, S), np.float32)
    out = {k: np.zeros(N, np.int64) for k in ('y', 'drive', 'night', 'far', 'occluded', 'hard')}
    i = 0
    for d in range(n_drives):
        night = bool(rng.random() < night_frac) if not (night_only or day_only) else night_only
        p = _drive_params(rng, night)
        base = np.full((S + 8, S + 8), p['bg'], np.float32)
        yy, xx = np.mgrid[0:S + 8, 0:S + 8]
        for (tx, ty, sx, sy, a) in p['tex']:
            base += a * np.exp(-(((xx - tx) / sx) ** 2 + ((yy - ty) / sy) ** 2))
        for fi in range(frames_per_drive):
            if fi % burst == 0:                                                 # a new scene
                ox, oy = rng.integers(1, 8, 2)                                  # frames of a drive: small shifts
                pos = rng.random() < pos_frac
                far = rng.random() < far_frac; occ = pos and rng.random() < occ_frac
                hard = (not pos) and rng.random() < hard_frac
                scene_seed = int(rng.integers(0, 2 ** 31))
            r2 = np.random.default_rng(scene_seed)                              # same objects for the whole burst
            jx, jy = (rng.integers(-1, 2, 2) if burst > 1 else (0, 0))
            img = base[oy + jy:oy + jy + S, ox + jx:ox + jx + S].copy()
            img = _clutter(img, r2, hard)
            if pos:
                img = _person(img, r2, not far, occ, r2.uniform(0.15, 0.42))
            img = img * p['gain']
            if p['lamps'] and r2.random() < p['lamps']:                          # a lamp or headlight glare
                img = img + r2.uniform(0.4, 0.9) * _ellipse(*r2.uniform(0, 32, 2), *r2.uniform(1.5, 4, 2))
            img = img + rng.normal(0, p['noise'], img.shape)
            X[i, 0] = np.clip(img, 0, 1)
            for k, v in (('y', pos), ('drive', d), ('night', night), ('far', far), ('occluded', occ), ('hard', hard)):
                out[k][i] = int(v)
            i += 1
    out['x'] = X
    return out


def subset(data, idx):
    return {k: v[idx] for k, v in data.items()}


if __name__ == '__main__':
    import time
    t = time.time(); d = make(40, 50, 0); print('2000 crops in %.1f s' % (time.time() - t))
    print({k: (v.mean() if k != 'x' else v.shape) for k, v in d.items()})
