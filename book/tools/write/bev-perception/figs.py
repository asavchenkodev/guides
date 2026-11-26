"""Figures for ch/bev-perception.html (inline SVG). Run through tools/write/assemble.py.

Numbers drawn here come from experiments/ipm.py (worked IPM example) and are recomputed on import, so the figures
and the text quote the same values. Top views are drawn with the vehicle's x axis (forward) pointing up.
"""
import importlib.util
import math
from pathlib import Path

import numpy as np

from svglib import Svg, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}
AC = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}


def _load(name):
    spec = importlib.util.spec_from_file_location(f'bev_{name}', HERE / 'experiments' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


IPM = _load('ipm')


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash)


class Top:
    """Top-view mapping: vehicle (x fwd, y left) in metres -> svg, x up."""

    def __init__(self, cx, cy, scale):
        self.cx, self.cy, self.k = cx, cy, scale

    def __call__(self, x, y):
        return self.cx - y * self.k, self.cy - x * self.k


def poly(s, pts, fill, stroke, sw=0.8, extra=''):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + ' Z'
    s.raw(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')


def wedge(s, T, x0, y0, yaw_deg, fov_deg, r, fill, stroke, opacity=0.22, n=40):
    pts = [T(x0, y0)]
    for i in range(n + 1):
        a = math.radians(yaw_deg - fov_deg / 2 + fov_deg * i / n)
        pts.append(T(x0 + r * math.cos(a), y0 + r * math.sin(a)))
    poly(s, pts, fill, stroke, 0.6, f' fill-opacity="{opacity}" stroke-opacity="0.8"')


def vrect(s, T, x, y, l, w, yaw=0.0, fill=C['navy_bg'], stroke=C['ink'], sw=0.8, extra=''):
    """Oriented rectangle in vehicle coordinates (centre x, y, length along heading, width)."""
    c, sn = math.cos(yaw), math.sin(yaw)
    pts = []
    for dx, dy in [(l / 2, w / 2), (l / 2, -w / 2), (-l / 2, -w / 2), (-l / 2, w / 2)]:
        pts.append(T(x + c * dx - sn * dy, y + sn * dx + c * dy))
    poly(s, pts, fill, stroke, sw, extra)


def ego(s, T, l=4.6, w=1.9, xr=1.4):
    vrect(s, T, xr, 0, l, w, fill=C['grey_bg'], stroke=C['ink'], sw=0.9)
    a, b = T(xr + l / 2 - 0.3, 0), T(xr + l / 2 + 0.6, 0)


def ped(s, T, x, y, col=C['red'], r=2.6):
    px, py = T(x, y)
    s.circle(px, py, r, C['red_bg'] if col == C['red'] else C['paper'], col, 0.9)


def mono(s, x, y, t, size=6.2, fill=C['ink'], anchor='middle', weight=400):
    s.text(x, y, t, size=size, mono=True, fill=fill, anchor=anchor, weight=weight)


# ---------------------------------------------------------------- 1.1 pipeline
@fig('pipeline')
def _():
    s = Svg(560, 262, 'f11', 'The five stages of a camera-only BEV network with tensor shapes')
    stages = [
        (8, 'Cameras', ['6 images,', 'calibrated'], 'idle', 'N×3×256×704'),
        (116, 'Image encoder', ['shared backbone', '+ FPN, stride 16'], 'work', 'N×C×16×44'),
        (224, 'View transformer', ['depth + lift + splat,', 'or BEV queries'], 'run', 'C×128×128'),
        (332, 'Temporal fusion', ['warp past BEV', 'by ego motion'], 'lock', '2C×128×128'),
        (440, 'BEV encoder', ['2D CNN on the', 'metric grid'], 'work', 'C′×128×128'),
    ]
    for x, t, rows, k, shape in stages:
        s.box(x, 36, 100, 50, t, rows, kind=k, size=6.2, tsize=7.2)
        mono(s, x + 50, 100, shape, size=6.3)
    for x in [108, 216, 324, 432]:
        arrow(s, x + 1, 61, x + 7, 61, 'k')
    s.text(8, 20, 'One forward pass, shapes of a BEVDet-style configuration (N = 6 cameras, C = 64, D = 59 depth bins, 0.8 m cells)',
           size=6.6, anchor='start', fill=C['muted'])
    # inside the view transformer
    s.rect(196, 118, 162, 72, C['teal_bg'], C['teal'], 0.8, rx=4)
    s.text(277, 130, 'inside the view transformer (Lift-Splat)', size=6.4, weight=700, fill=C['teal_d'])
    rows = [('depth distribution', 'N×D×16×44'), ('context features', 'N×C×16×44'),
            ('lifted frustum', 'N×D×C×16×44'), ('frustum xyz (constant)', 'N×D×16×44×3'), ('splat → BEV', 'C×128×128')]
    for i, (a, b) in enumerate(rows):
        y = 142 + i * 10.5
        s.text(204, y, a, size=6, anchor='start')
        mono(s, 350, y, b, size=6, anchor='end', fill=C['teal_d'])
    s.line(274, 104, 274, 117, C['teal'], 0.7, dash='2 2')
    # heads
    heads = [('3D boxes', 'class, x y z, l w h, θ, v'), ('Map', 'raster or vectors'), ('Occupancy', 'voxels, flow'),
             ('Free space', 'free / occ. / unknown')]
    for i, (t, r) in enumerate(heads):
        y = 118 + i * 33
        s.box(440, y, 100, 28, t, [r], kind='ok', size=5.9, tsize=6.8)
    s.line(490, 105, 434, 105, C['green'], 0.8)
    for i in range(1, 4):
        s.line(434, 132, 434, 132 + i * 33, C['green'], 0.8)
        arrow(s, 434, 132 + i * 33, 439, 132 + i * 33, 'g', 0.8)
    s.line(434, 106, 434, 132, C['green'], 0.8)
    arrow(s, 434, 132, 439, 132, 'g', 0.8)
    # side inputs
    s.box(8, 128, 150, 36, 'Calibration per camera', ['K (or fisheye model), R, t'], kind='wait', size=6.0, tsize=6.8)
    s.path('M158,146 L195,146', C['amber'], 1.0, arrow='m')
    s.box(8, 176, 150, 36, 'Ego motion and timestamps', ['pose at each exposure time'], kind='wait', size=6.0, tsize=6.8)
    s.path('M158,194 L382,194 L382,104', C['amber'], 1.0, arrow='m')
    s.text(8, 238, 'amber: inputs the network cannot check itself; an error in them moves features before any layer sees them',
           size=6.3, anchor='start', fill=C['amber_d'])
    s.text(8, 251, 'teal: the only stage that knows the geometry; the other stages are ordinary image or grid networks',
           size=6.3, anchor='start', fill=C['teal_d'])
    return s.render()


# ---------------------------------------------------------------- 1.2 rigs
SCENE_CAR = (32.9, 0.4, 4.5, 1.85)      # centre x, y, l, w (rear bumper at 30.65)
SCENE_VAN = (13.0, -3.6, 5.5, 2.1)
SCENE_PED = (15.5, -5.6)


@fig('rigs')
def _():
    s = Svg(560, 262, 'f12', 'A six-camera research ring and a four-fisheye surround rig, from above')
    # left: research ring, 60 m radius in 108 px
    T = Top(140, 140, 108 / 60)
    s.text(140, 14, 'Research ring: 6 pinhole cameras (to 60 m)', size=7, weight=700)
    cams = [(1.7, 0, 0, 70), (1.5, 0.5, 55, 70), (1.5, -0.5, -55, 70), (1.0, 0.5, 110, 70), (1.0, -0.5, -110, 70),
            (0.0, 0, 180, 110)]
    for x, y, yaw, fov in cams:
        wedge(s, T, x, y, yaw, fov, 60, C['teal'], C['teal'], 0.13)
    cx, cy = T(0, 0)
    s.circle(cx, cy, 108, 'none', C['line'], 0.6)
    ego(s, T)
    vrect(s, T, *SCENE_CAR, fill=C['navy_bg'])
    vrect(s, T, *SCENE_VAN, fill=C['grey_bg'], stroke=C['muted'])
    ped(s, T, *SCENE_PED, r=2.2)
    s.text(T(32.9, 0)[0] + 8, T(32.9, 0)[1] + 2, 'car, 31 m', size=5.8, anchor='start')
    s.text(T(13, -3.6)[0] + 5, T(13, -3.6)[1] + 12, 'van + pedestrian', size=5.8, anchor='start')
    s.text(140, 258, 'overlaps of 10–20°: objects at the seams are cut in two', size=6.1, fill=C['muted'])
    # right: fisheye rig, 12 m radius in 108 px
    T2 = Top(420, 140, 108 / 12)
    s.text(420, 14, 'Surround rig: 4 fisheye cameras, 190° (to 12 m)', size=7, weight=700)
    fcams = [(3.8, 0, 0), (-1.0, 0, 180), (2.0, 1.0, 90), (2.0, -1.0, -90)]
    for x, y, yaw in fcams:
        wedge(s, T2, x, y, yaw, 190, 12, C['violet'], C['violet'], 0.11)
    cx, cy = T2(1.4, 0)
    s.circle(T2(0, 0)[0], T2(0, 0)[1], 108, 'none', C['line'], 0.6)
    ego(s, T2)
    for x, y, yaw in fcams:
        px, py = T2(x, y)
        s.circle(px, py, 2.2, C['violet'], C['violet'], 0.6)
    vrect(s, T2, 5.5, -3.6, 5.5, 2.1, fill=C['grey_bg'], stroke=C['muted'])
    ped(s, T2, 8.0, -5.6, r=2.4)
    s.text(T2(5.5, -3.6)[0] + 14, T2(5.5, -3.6)[1] + 2, 'van', size=5.8, anchor='start')
    s.text(420, 258, 'large overlaps near the corners; nothing seen under the car', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.1 grid
@fig('grid')
def _():
    s = Svg(560, 236, 'f21', 'The ego frame, a BEV grid over it and the tensor layout')
    # left panel: schematic grid 16 x 16 representing 128 x 128 (each drawn cell = 8 x 8 cells = 6.4 m)
    x0, y0, n, cs = 30, 22, 16, 11.5
    for i in range(n + 1):
        s.line(x0, y0 + i * cs, x0 + n * cs, y0 + i * cs, C['line'], 0.5)
        s.line(x0 + i * cs, y0, x0 + i * cs, y0 + n * cs, C['line'], 0.5)
    T = Top(x0 + n * cs / 2, y0 + n * cs / 2, cs / 6.4)
    # highlight the coarse cell containing the car ahead
    cx, cy = T(30.7, 0.4)
    gx = x0 + math.floor((cx - x0) / cs) * cs
    gy = y0 + math.floor((cy - y0) / cs) * cs
    s.rect(gx, gy, cs, cs, C['teal_bg'], C['teal'], 1.1, rx=0)
    ego(s, T)
    vrect(s, T, *SCENE_CAR, fill=C['navy_bg'])
    # axes at origin
    ox, oy = T(0, 0)
    arrow(s, ox, oy, ox, oy - 34, 'r', 1.2)
    arrow(s, ox, oy, ox - 34, oy, 'g', 1.2)
    s.text(ox + 4, oy - 30, 'x (forward)', size=6.2, anchor='start', fill=C['red'])
    s.text(ox - 36, oy + 9, 'y (left)', size=6.2, anchor='start', fill=C['green_d'])
    s.text(gx + cs + 4, gy + 8, 'cell (102, 64)', size=6.2, anchor='start', fill=C['teal_d'], weight=700)
    s.text(gx + cs + 4, gy + 16, 'x = 30.7, y = 0.4 m', size=5.8, anchor='start', fill=C['teal_d'])
    s.text(x0 + n * cs / 2, y0 + n * cs + 12, 'x, y from −51.2 to 51.2 m, Δ = 0.8 m: 128 × 128 cells', size=6.2, fill=C['muted'])
    s.text(x0 + n * cs / 2, y0 + n * cs + 21, '(drawn: each square = 8 × 8 cells)', size=5.8, fill=C['muted'])
    # middle: formulas
    fx = 248
    s.text(fx, 40, 'point → cell', size=7, weight=700, anchor='start')
    mono(s, fx, 54, 'i = ⌊(x − x_min) / Δ⌋', size=6.4, anchor='start')
    mono(s, fx, 65, '  = ⌊(30.7 + 51.2) / 0.8⌋ = 102', size=6.4, anchor='start')
    mono(s, fx, 78, 'j = ⌊(y − y_min) / Δ⌋', size=6.4, anchor='start')
    mono(s, fx, 89, '  = ⌊(0.4 + 51.2) / 0.8⌋ = 64', size=6.4, anchor='start')
    s.text(fx, 112, 'cell → centre', size=7, weight=700, anchor='start')
    mono(s, fx, 126, 'x = x_min + (i + ½) Δ = 30.8 m', size=6.4, anchor='start')
    s.text(fx, 150, 'Conventions to fix and test:', size=6.6, weight=700, anchor='start', fill=C['red'])
    for k, t in enumerate(['which tensor axis is x, which is y', 'does row 0 hold x_max (forward up)?',
                           'origin: rear axle, lidar, or grid centre?', 'yaw zero along x, positive to the left?']):
        s.text(fx, 162 + k * 10, '· ' + t, size=6.2, anchor='start')
    # right: tensor block
    bx, by, bw, bh, dep = 452, 60, 70, 70, 16
    for k in range(4, -1, -1):
        off = k * dep / 4
        s.rect(bx + off, by - off, bw, bh, C['navy_bg'] if k else C['teal_bg'], C['ink'], 0.7, rx=0)
    s.text(bx + bw / 2, by + bh + 12, 'W = 128 (y)', size=6.2)
    s.text(bx - 6, by + bh / 2, 'H = 128', size=6.2, anchor='end')
    s.text(bx - 6, by + bh / 2 + 8, '(x)', size=6.2, anchor='end')
    s.text(bx + bw / 2 + dep / 2, by - dep - 4, 'C channels', size=6.2)
    s.text(bx + bw / 2, by + 8, 'row 0 = x max', size=5.6, fill=C['teal_d'])
    s.text(bx + bw / 2, by + bh - 4, 'last row = x min', size=5.6, fill=C['teal_d'])
    s.text(487, 168, 'tensor C × H × W', size=6.6, weight=700)
    s.text(487, 179, 'convolutions treat it', size=6.0, fill=C['muted'])
    s.text(487, 188, 'as an image of metres', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.2 representations
@fig('reps')
def _():
    s = Svg(560, 214, 'f22', 'One scene in five representations')
    titles = ['Dense features', '3D boxes', 'Occupancy', 'Semantic raster', 'Vector map']
    subs = ['inside the network', 'objects: where, how fast', 'space: what blocks', 'road: where, what kind', 'road: polylines, polygons']
    W, H, gap, x0, y0 = 104, 150, 7, 7, 26
    rng = np.random.default_rng(3)
    for p in range(5):
        px = x0 + p * (W + gap)
        s.text(px + W / 2, 13, titles[p], size=6.9, weight=700)
        s.text(px + W / 2, y0 + H + 12, subs[p], size=6.0, fill=C['muted'])
        s.rect(px, y0, W, H, C['paper'], C['line'], 0.7, rx=2)
        T = Top(px + W / 2, y0 + H - 14, H / 44)
        road = [T(-5, 6), T(36, 6), T(36, -6), T(-5, -6)]
        s.raw(f'<clipPath id="rclip{p}"><rect x="{px}" y="{y0}" width="{W}" height="{H}"/></clipPath><g clip-path="url(#rclip{p})">')
        if p == 0:
            n = 13
            cw, ch = W / n, H / n
            for i in range(n):
                for j in range(n):
                    v = rng.uniform(0.15, 0.55)
                    xx, yy = px + j * cw, y0 + i * ch
                    mx, my = xx + cw / 2, yy + ch / 2
                    # stronger features where objects are
                    for (ox, oy) in [T(32.9, 0.4), T(13, -3.6), T(15.5, -5.6), T(1.4, 0)]:
                        if abs(mx - ox) < 9 and abs(my - oy) < 11:
                            v = 0.9
                    s.rect(xx, yy, cw, ch, C['teal'], 'none', 0, rx=0, extra=f' fill-opacity="{v * 0.55:.2f}"')
            mono(s, px + W / 2, y0 + 12, 'C × H × W', size=6.0, fill=C['ink'])
            s.raw('</g>')
            continue
        if p in (3, 4):
            poly(s, road, '#dfe5ec' if p == 3 else C['grey_bg'], 'none', 0)
        if p == 1:
            vrect(s, T, *SCENE_CAR, fill=C['navy_bg'])
            vrect(s, T, *SCENE_VAN, fill=C['navy_bg'])
            vrect(s, T, 15.5, -5.6, 0.7, 0.7, fill=C['red_bg'], stroke=C['red'])
            a, b = T(33.5, 0.4), T(36.6, 0.4)
            s.line(a[0], a[1], b[0], b[1] + 2, C['teal'], 1.0, arrow='t')
            a, b = T(15.5, -5.6), T(15.5, -2.4)
            s.line(a[0], a[1], b[0], b[1], C['red'], 1.0, arrow='r')
            s.text(T(32.9, 0)[0] + 9, T(32.9, 0)[1], 'v = 8 m/s', size=5.6, anchor='start', fill=C['teal_d'])
            s.text(T(15.5, -5.6)[0] + 2, T(15.5, -5.6)[1] + 12, 'ped', size=5.6, anchor='start', fill=C['red'])
        if p == 2:
            cs = 2.0
            for gx in np.arange(-10, 10, cs):
                for gy in np.arange(-5, 37, cs):
                    cxm, cym = gy + cs / 2, gx + cs / 2   # x forward, y lateral
                    a = T(cxm + cs / 2, cym + cs / 2)
                    occ = (abs(cxm - 32.9) < 2.6 and abs(cym - 0.4) < 1.2) or (abs(cxm - 13) < 3 and abs(cym + 3.6) < 1.3) \
                        or (abs(cxm - 1.4) < 2.6 and abs(cym) < 1.2)
                    # unknown: behind van (to the right, beyond), behind car
                    unk = (cym < -4.6 and 11 < cxm < 30) or (abs(cym - 0.3) < 1.6 and cxm > 34.5) or abs(cym) > 6.5
                    col = C['red'] if occ else (C['line'] if unk else C['green'])
                    op = 0.75 if occ else (0.55 if unk else 0.28)
                    s.rect(a[0], a[1], cs * T.k, cs * T.k, col, 'none', 0, rx=0, extra=f' fill-opacity="{op}"')
            # an irregular object: overhanging load (L shape) as extra occupied
            for (xm, ym) in [(23, 2.0), (23, 4.0), (25, 4.0)]:
                a = T(xm + 1, ym + 1)
                s.rect(a[0], a[1], cs * T.k, cs * T.k, C['red'], 'none', 0, rx=0, extra=' fill-opacity="0.75"')
        if p == 3:
            for yy in [-2.0, 2.0]:
                a, b = T(-5, yy), T(36, yy)
                s.line(a[0], a[1], b[0], b[1], C['paper'], 1.6, dash='4 3')
            for yy in [6, -6]:
                a, b = T(-5, yy), T(36, yy)
                s.line(a[0], a[1], b[0], b[1], C['ink'], 1.4)
            for k in range(6):
                a = T(22, -5 + k * 2)
                s.rect(a[0], a[1], 1.0 * T.k, 3 * T.k, C['paper'], 'none', 0, rx=0)
            a = T(24.5, 0)
            s.text(a[0], a[1], 'crossing', size=5.6, anchor='middle', fill=C['ink'])
            for k in range(6):
                pass
        if p == 4:
            for yy, col in [(-2.0, C['amber']), (2.0, C['amber']), (6, C['ink']), (-6, C['ink'])]:
                pts = [T(-5 + 41 * i / 9, yy) for i in range(10)]
                s.path('M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts), col, 1.1)
                for x, y in pts:
                    s.circle(x, y, 1.3, col, col, 0.5)
            pg = [T(23, -5.6), T(23, 5.6), T(19.5, 5.6), T(19.5, -5.6)]
            poly(s, pg, 'none', C['violet'], 1.1)
            for x, y in pg:
                s.circle(x, y, 1.5, C['violet'], C['violet'], 0.5)
        if p in (1, 2, 3, 4):
            ego(s, T)
        s.raw('</g>')
    # legend for occupancy
    lx = x0 + 2 * (W + gap) + 4
    for k, (lab, col, op) in enumerate([('occupied', C['red'], 0.75), ('free', C['green'], 0.28), ('unknown', C['line'], 0.55)]):
        s.rect(lx + k * 34, y0 + H + 18, 7, 7, col, 'none', 0, rx=0, extra=f' fill-opacity="{op}"')
        s.text(lx + k * 34 + 9, y0 + H + 24, lab, size=5.6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 3.1 IPM worked example
@fig('ipm-example')
def _():
    s = Svg(560, 236, 'f31', 'Image rows of the worked example mapped to ranges on the road')
    # side view: x from 0 to 62 m in 380 px, vertical exaggerated: 1.5 m camera height -> 60 px
    X0, Yg, kx, kz = 30, 176, 380 / 62, 40
    cam = (X0, Yg - IPM.CAM_H * kz)
    s.line(X0 - 10, Yg, X0 + 392, Yg, C['ink'], 1.1)
    s.text(X0 + 392, Yg + 30, 'road (assumed flat)', size=6.0, anchor='end', fill=C['muted'])
    s.rect(cam[0] - 7, cam[1] - 5, 14, 10, C['teal_bg'], C['teal'], 0.9, rx=2)
    s.line(cam[0], cam[1] + 5, cam[0], Yg, C['muted'], 0.6, dash='2 2')
    s.text(cam[0] - 4, (cam[1] + Yg) / 2 + 2, 'h = 1.5 m', size=6.0, anchor='end')
    s.text(cam[0] + 2, cam[1] - 9, 'camera, pitched 5° down', size=6.0, anchor='start')
    s.line(cam[0], cam[1], X0 + 392, cam[1], C['amber'], 0.7, dash='1 2')
    s.text(X0 + 392, cam[1] - 3, 'horizon: row 435', size=5.8, anchor='end', fill=C['amber_d'])
    rows = []
    for d in [5, 10, 20, 40, 60]:
        u, v = IPM.ground_to_pixel(IPM.CAM_X + d, 0)
        rows.append((d, v))
        gx = X0 + d * kx
        s.line(cam[0], cam[1], gx, Yg, C['teal'], 0.8)
        s.circle(gx, Yg, 1.8, C['teal'], C['teal'], 0.5)
        s.text(gx, Yg + 11, f'{d} m', size=6.2, weight=700)
        s.text(gx, Yg + 20, f'row {v:.0f}', size=5.8, fill=C['teal_d'])
    # worked pixel (row 700) -> 6.71 m
    g = IPM.pixel_to_ground(1300, 700)
    gx = X0 + (g[0] - IPM.CAM_X) * kx
    s.line(cam[0], cam[1], gx, Yg, C['red'], 1.1)
    s.circle(gx, Yg, 2.2, C['red'], C['red'], 0.5)
    s.text(gx, Yg + 30, 'row 700 → 6.71 m', size=6.0, anchor='start', fill=C['red'], weight=700)
    s.text(X0 + 200, Yg + 42, 'side view, vertical scale exaggerated ×6.5', size=5.8, fill=C['muted'])
    # right: image column 1080 rows -> 180 px
    ix, iy, ih = 470, 24, 180
    s.rect(ix, iy, 34, ih, C['grey_bg'], C['ink'], 0.8, rx=1)
    s.text(ix + 17, iy - 6, 'image rows', size=6.4, weight=700)
    def ry(v):
        return iy + v / 1080 * ih
    s.rect(ix, iy, 34, ry(435) - iy, C['navy_bg'], 'none', 0, rx=0)
    s.text(ix + 17, ry(200), 'sky', size=6.0, fill=C['muted'])
    prev = -1e9
    for d, v in sorted(rows, key=lambda r: r[1]):
        s.line(ix, ry(v), ix + 34, ry(v), C['teal'], 0.9)
        ly = max(ry(v) + 2, prev + 7.5)
        prev = ly
        s.line(ix + 34, ry(v), ix + 37, ly - 2, C['teal'], 0.5)
        s.text(ix + 39, ly, f'{v:.0f} · {d} m', size=5.6, anchor='start', fill=C['teal_d'])
    s.line(ix, ry(435), ix + 34, ry(435), C['amber'], 1.0)
    s.text(ix - 3, ry(435) + 2, '435', size=5.6, anchor='end', fill=C['amber_d'])
    s.line(ix, ry(700), ix + 34, ry(700), C['red'], 1.1)
    s.text(ix - 3, ry(700) + 2, '700', size=5.6, anchor='end', fill=C['red'])
    s.text(ix - 3, ry(1080) - 1, '1080', size=5.6, anchor='end', fill=C['muted'])
    s.text(ix + 17, iy + ih + 14, '40–60 m: 15 rows', size=6.0, fill=C['red'])
    s.text(ix + 17, iy + ih + 23, '5–10 m: 175 rows', size=6.0, fill=C['teal_d'])
    return s.render()


# ---------------------------------------------------------------- 4.1 lift
@fig('lift')
def _():
    s = Svg(560, 236, 'f41', 'Lift: depth distribution times context feature for one feature-map cell')
    # feature map of one camera
    fx, fy, fw, fh = 14, 34, 132, 48
    s.text(fx + fw / 2, 22, 'feature map of one camera', size=6.6, weight=700)
    for i in range(17):
        s.line(fx + i * fw / 44 * 2.75, fy, fx + i * fw / 44 * 2.75, fy + fh, C['line'], 0.3)
    s.rect(fx, fy, fw, fh, 'none', C['ink'], 0.8, rx=0)
    cx, cy = fx + 21 * fw / 44, fy + 9 * fh / 16
    s.rect(cx, cy, fw / 44, fh / 16, C['red'], C['red'], 0.6, rx=0)
    mono(s, fx + fw / 2, fy + fh + 11, 'C × 16 × 44 (+ D depth logits)', size=5.9)
    # depth distribution bars
    bx, by = 14, 120
    s.text(bx, by - 6, 'depth distribution α (softmax over D = 59 bins)', size=6.4, weight=700, anchor='start')
    D = 59
    mu, sd = 29, 3.0
    al = np.exp(-0.5 * ((np.arange(1, D + 1) - mu) / sd) ** 2)
    al = al / al.sum()
    for k in range(D):
        h = al[k] / al.max() * 40
        s.rect(bx + k * 2.3, by + 44 - h, 1.9, h, C['teal'], 'none', 0, rx=0)
    s.line(bx, by + 44, bx + D * 2.3, by + 44, C['ink'], 0.7)
    s.text(bx, by + 53, '1 m', size=5.6, anchor='start')
    s.text(bx + D * 2.3, by + 53, '59 m', size=5.6, anchor='end')
    s.text(bx + 29 * 2.3, by + 53, 'peak ≈ 29 m', size=5.6, fill=C['teal_d'])
    # context vector
    s.text(bx, by + 72, 'context c (C = 64)', size=6.4, weight=700, anchor='start')
    rng = np.random.default_rng(1)
    for k in range(32):
        v = rng.uniform(0.2, 1)
        s.rect(bx + k * 4.2, by + 77, 3.6, 8, C['violet'], 'none', 0, rx=0, extra=f' fill-opacity="{v:.2f}"')
    s.text(bx + 140, by + 84, '…', size=7, anchor='start')
    # outer product block
    ox, oy = 200, 40
    s.text(ox + 60, 22, 'outer product α ⊗ c', size=6.6, weight=700)
    nb, nc = 24, 20
    for k in range(nb):
        a = al[k + 17] / al.max()
        for j in range(nc):
            v = rng.uniform(0.2, 1) * a
            s.rect(ox + j * 6, oy + k * 6, 5.4, 5.4, C['teal'], 'none', 0, rx=0, extra=f' fill-opacity="{max(v, 0.03):.2f}"')
    s.rect(ox - 1, oy - 1, nc * 6 + 1, nb * 6 + 1, 'none', C['ink'], 0.7, rx=0)
    s.text(ox - 4, oy + 6, '18 m', size=5.5, anchor='end')
    s.text(ox - 4, oy + nb * 6, '41 m', size=5.5, anchor='end')
    s.text(ox + nc * 3, oy + nb * 6 + 11, 'D × C block for one cell', size=6.0)
    mono(s, ox + nc * 3, oy + nb * 6 + 21, 'all cells: N × D × C × 16 × 44', size=5.9)
    mono(s, ox + nc * 3, oy + nb * 6 + 31, '= 15.9 M values, 30 MiB FP16', size=5.9, fill=C['muted'])
    arrow(s, 150, 100, 194, 100, 'k')
    # frustum view: camera, rays, depth points
    T = Top(470, 214, 190 / 60)
    s.text(470, 22, 'frustum points in 3D (top view)', size=6.6, weight=700)
    cam = T(1.7, 0)
    for a in np.linspace(-33, 33, 9):
        r = math.radians(a)
        for dk in range(4, 60, 4):
            x = 1.7 + dk
            y = dk * math.tan(r)
            p = T(x, y)
            if abs(a - 0) < 1:
                w = np.exp(-0.5 * ((dk - 29) / 3) ** 2)
                s.circle(p[0], p[1], 1.0 + 2.2 * w, C['teal'], C['teal'], 0.3)
            else:
                s.circle(p[0], p[1], 0.9, C['line'], C['line'], 0.2)
    s.rect(cam[0] - 5, cam[1] - 3, 10, 6, C['teal_bg'], C['teal'], 0.8, rx=1)
    a = T(30.7, 0)
    s.text(a[0] + 8, a[1] + 2, 'weight of each bin', size=5.6, anchor='start', fill=C['teal_d'])
    s.text(a[0] + 8, a[1] + 10, 'on the cell\'s ray', size=5.6, anchor='start', fill=C['teal_d'])
    arrow(s, 330, 100, 372, 100, 'k')
    return s.render()


# ---------------------------------------------------------------- 4.2 journey stepper
@fig('journey')
def _():
    s = Svg(560, 226, 'f42', "One pixel's journey from the front image to a BEV cell", svg_id='journey')
    s.raw('<style>#journey [data-step]:not(.on){opacity:0}</style>')
    # image panel 704x256 -> 220 x 80
    ix, iy, iw, ih = 12, 30, 220, 80
    s.text(ix + iw / 2, 20, 'front image 704 × 256 → features 44 × 16', size=6.5, weight=700)
    s.rect(ix, iy, iw, ih, C['grey_bg'], C['ink'], 0.8, rx=1)
    hz = iy + ih * 0.5
    poly(s, [(ix, iy + ih), (ix + iw, iy + ih), (ix + iw, hz + 2), (ix, hz + 2)], C['navy_bg'], 'none', 0)
    # car rear in image: at 29 m the 1.85 m wide car spans 560*1.85/29 = 36 px of 704 -> 11 px drawn
    u0 = 352 - 560 * 0.4 / 29
    cw = 560 * 1.85 / 29 / 704 * iw
    ccx = ix + u0 / 704 * iw
    v_top, v_bot = 128 + 560 * (1.5 - 1.45) / 29, 128 + 560 * 1.5 / 29     # car roof and road contact rows
    s.rect(ccx - cw / 2, iy + v_top / 256 * ih, cw, (v_bot - v_top) / 256 * ih, C['ink'], C['ink'], 0.6, rx=1)
    fcx = ix + 21 * iw / 44
    fcy = iy + 9 * ih / 16
    for k in range(45):
        s.line(ix + k * iw / 44, iy, ix + k * iw / 44, iy + ih, C['line'], 0.2)
    for k in range(17):
        s.line(ix, iy + k * ih / 16, ix + iw, iy + k * ih / 16, C['line'], 0.2)
    s.g(1)
    s.rect(fcx, fcy, iw / 44, ih / 16, 'none', C['red'], 1.4, rx=0)
    s.text(fcx + 8, fcy + 18, 'feature cell (row 9, col 21)', size=6.0, anchor='start', fill=C['red'], weight=700)
    s.text(fcx + 8, fcy + 26, 'context: "rear of a car, lower part"', size=5.8, anchor='start', fill=C['red'])
    s.end()
    # top view panel
    T = Top(330, 214, 180 / 52)
    s.text(330, 20, 'ego frame, top view', size=6.5, weight=700)
    cam = T(1.7, 0)
    ego(s, T)
    vrect(s, T, *SCENE_CAR, fill=C['navy_bg'], stroke=C['muted'])
    ang = math.atan2(0.4, 29)
    def onray(d):
        return T(1.7 + d, d * math.tan(ang))
    s.g('2 3 4 5')
    a, b = onray(0), onray(50)
    s.line(a[0], a[1], b[0], b[1], C['teal'], 1.0, dash='3 2')
    s.text(b[0] + 4, b[1] + 4, 'ray of the cell', size=5.8, anchor='start', fill=C['teal_d'])
    s.end()
    s.g('3 4 5')
    for dk in range(1, 50):
        w = math.exp(-0.5 * ((dk - 29) / 2.5) ** 2) + 0.03
        p = onray(dk)
        s.circle(p[0], p[1], 0.5 + 2.8 * w, C['teal'], C['teal'], 0.2)
    s.text(onray(29)[0] - 8, onray(29)[1] + 3, 'α peaks at 29 m', size=5.8, anchor='end', fill=C['teal_d'])
    s.end()
    s.g('4 5')
    p = onray(29)
    s.circle(p[0], p[1], 3.2, C['paper'], C['red'], 1.3)
    s.text(p[0] + 6, p[1] - 6, '(30.7, 0.4, 0.6) m', size=6.0, anchor='start', fill=C['red'], weight=700)
    s.end()
    # BEV grid panel
    gx, gy, gs = 430, 38, 118
    s.text(gx + gs / 2, 20, 'BEV grid, 0.8 m cells (detail)', size=6.5, weight=700)
    n = 10
    for k in range(n + 1):
        s.line(gx, gy + k * gs / n, gx + gs, gy + k * gs / n, C['line'], 0.5)
        s.line(gx + k * gs / n, gy, gx + k * gs / n, gy + gs, C['line'], 0.5)
    s.text(gx - 3, gy + 5.5 * gs / n + 2, 'i = 102', size=5.6, anchor='end')
    s.text(gx + 4.5 * gs / n, gy + gs + 9, 'j = 64', size=5.6)
    s.g(5)
    for k, wv in [(-2, 0.15), (-1, 0.5), (1, 0.5), (2, 0.15)]:
        s.rect(gx + 4 * gs / n, gy + (5 - k) * gs / n, gs / n, gs / n, C['teal'], 'none', 0, rx=0, extra=f' fill-opacity="{wv * 0.6:.2f}"')
    s.rect(gx + 4 * gs / n, gy + 5 * gs / n, gs / n, gs / n, C['red'], C['red'], 1.0, rx=0, extra=' fill-opacity="0.8"')
    s.text(gx + gs / 2, gy + gs + 22, 'cell (102, 64) += 64-vector', size=6.0, fill=C['red'], weight=700)
    s.text(gx + gs / 2, gy + gs + 31, 'weaker bins smear along the ray', size=5.8, fill=C['teal_d'])
    s.end()
    # shapes strip
    shapes = ['image 6×3×256×704 → features 6×64×16×44', 'ray from K⁻¹ and R, t (precomputed)',
              'α: 6×59×16×44, lifted 6×59×64×16×44', 'xyz table 6×59×16×44×3', 'splat → BEV 64×128×128']
    for k, t in enumerate(shapes):
        s.g(k + 1)
        mono(s, 12, 136, f'step {k + 1}: ' + t, size=6.3, anchor='start', fill=C['ink'], weight=700)
        s.end()
    s.text(12, 152, 'Shapes are those of the research ring (N = 6, C = 64, D = 59).', size=5.9, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.1 BEVFormer
@fig('bevformer')
def _():
    s = Svg(560, 232, 'f51', 'Spatial cross-attention of one BEV query in BEVFormer')
    # left: BEV top view with the query cell
    gx, gy, gs, n = 14, 30, 140, 10
    s.text(gx + gs / 2, 20, 'BEV queries (detail)', size=6.6, weight=700)
    for k in range(n + 1):
        s.line(gx, gy + k * gs / n, gx + gs, gy + k * gs / n, C['line'], 0.5)
        s.line(gx + k * gs / n, gy, gx + k * gs / n, gy + gs, C['line'], 0.5)
    qx, qy = gx + 5 * gs / n, gy + 3 * gs / n
    s.rect(qx, qy, gs / n, gs / n, C['violet_bg'], C['violet'], 1.3, rx=0)
    s.text(qx + gs / n + 4, qy + 9, 'query q', size=6.2, anchor='start', fill=C['violet'], weight=700)
    s.text(gx + gs / 2, gy + gs + 12, '200 × 200 queries × 256 channels', size=5.9)
    s.text(gx + gs / 2, gy + gs + 21, '+ positional encoding of (x, y)', size=5.9, fill=C['muted'])
    # middle: side view with pillar
    X0, Yg = 200, 190
    s.line(X0 - 10, Yg, X0 + 150, Yg, C['ink'], 1.0)
    cam = (X0, Yg - 42)
    s.rect(cam[0] - 6, cam[1] - 4, 12, 8, C['teal_bg'], C['teal'], 0.9, rx=1)
    px = X0 + 120
    s.text(X0 + 70, 20, 'pillar of reference points (side view)', size=6.6, weight=700)
    heights = [Yg - 6, Yg - 38, Yg - 70, Yg - 102]
    s.line(px, Yg, px, Yg - 112, C['violet'], 1.0, dash='3 2')
    cols = [C['teal'], C['amber'], C['violet'], C['red']]
    for h, col in zip(heights, cols):
        s.line(cam[0], cam[1], px, h, col, 0.8)
        s.circle(px, h, 2.8, col, col, 0.5)
    s.text(px + 6, Yg - 112, '4 heights in the cell', size=5.8, anchor='start', fill=C['violet'])
    s.text(X0 + 70, Yg + 12, 'each height projects to a different image row', size=5.8, fill=C['muted'])
    # right: camera image with projected points and sampling offsets
    ix, iy, iw, ih = 392, 40, 156, 110
    s.text(ix + iw / 2, 20, 'front camera features', size=6.6, weight=700)
    s.rect(ix, iy, iw, ih, C['grey_bg'], C['ink'], 0.8, rx=1)
    rng = np.random.default_rng(5)
    pys = [iy + 92, iy + 66, iy + 44, iy + 24]
    for py, col in zip(pys, cols):
        pxx = ix + 82
        s.circle(pxx, py, 2.6, col, col, 0.5)
        for k in range(4):
            dx, dy = rng.normal(0, 7), rng.normal(0, 4)
            s.line(pxx, py, pxx + dx, py + dy, col, 0.5)
            s.circle(pxx + dx, py + dy, 1.4, C['paper'], col, 0.8)
    s.text(ix + iw / 2, iy + ih + 12, 'deformable attention: a few learned', size=5.9)
    s.text(ix + iw / 2, iy + ih + 21, 'offsets and weights per point', size=5.9)
    arrow(s, 158, 80, 196, 120, 'a')
    arrow(s, 352, 110, 388, 100, 'a')
    s.text(280, 226, 'Outputs of all hit cameras are averaged; 6 such layers refine the query.', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.2 temporal alignment
@fig('temporal')
def _():
    s = Svg(560, 222, 'f52', 'Aligning the previous BEV grid to the current ego frame')
    W, H = 160, 170
    dx, dpsi = 7.0, math.radians(4.0)
    # world positions in the previous ego frame
    van_prev = (13.0 + dx, -3.6 + 0.0)
    ped_prev = (15.5 + dx - 0.0, -6.6)
    van_now, ped_now = (13.0, -3.6), (15.5, -5.6)
    def to_now(x, y):
        # previous ego frame -> current: translate by -dx along previous x, rotate by -dpsi
        xt, yt = x - dx, y
        c, sn = math.cos(-dpsi), math.sin(-dpsi)
        return c * xt - sn * yt, sn * xt + c * yt
    def from_now(x, y):
        c, sn = math.cos(dpsi), math.sin(dpsi)
        return c * x - sn * y + dx, sn * x + c * y
    titles = ['t − 1: previous grid', 'previous grid warped to t', 't: current grid']
    for p in range(3):
        px = 12 + p * (W + 20)
        s.text(px + W / 2, 14, titles[p], size=6.7, weight=700)
        s.rect(px, 22, W, H, C['paper'], C['line'], 0.7, rx=2)
        T = Top(px + W / 2, 22 + H - 22, H / 32)
        clip = f'tclip{p}'
        s.raw(f'<clipPath id="{clip}"><rect x="{px}" y="22" width="{W}" height="{H}"/></clipPath><g clip-path="url(#{clip})">')
        if p == 1:
            # hatched: cells of the current grid outside the previous grid (x_prev beyond its forward limit)
            T0 = T
            pts = [T(-6, 12), T(28, 12), T(28, -12), T(-6, -12)]
            # region not covered by previous grid: previous grid covered x_prev in [-6, 28]; in current frame that ends at ~21
            for k in range(14):
                a = T(21 + k * 1.2, -12)
                b = T(21 + k * 1.2 - 6, 12)
            hx = [T(*to_now(28, yy)) for yy in np.linspace(-14, 14, 8)]
            far = [T(30, 14), T(30, -14)]
            poly(s, hx + far[::-1][::-1], C['amber_bg'], 'none', 0)
            s.text(px + W / 2, 40, 'no history here', size=6.0, fill=C['amber_d'])
        if p == 0:
            ego(s, T)
            vrect(s, T, *van_prev, 5.5, 2.1, fill=C['grey_bg'], stroke=C['muted'])
            ped(s, T, *ped_prev)
            s.text(T(*van_prev)[0] + 14, T(*van_prev)[1], 'van', size=5.8, anchor='start')
        elif p == 1:
            # warped: van and ped drawn at to_now positions, the ego of t-1 shown dashed behind
            x, y = to_now(*van_prev)
            vrect(s, T, x, y, 5.5, 2.1, yaw=-dpsi, fill=C['grey_bg'], stroke=C['muted'])
            x2, y2 = to_now(*ped_prev)
            ped(s, T, x2, y2)
            ego(s, T)
            a = T(x2, y2)
            s.text(a[0] + 2, a[1] + 26, 'pedestrian', size=5.6, anchor='middle', fill=C['red'])
            s.text(a[0] + 2, a[1] + 33, 'where she was', size=5.6, anchor='middle', fill=C['red'])
            a = T(x, y)
            s.text(a[0] - 12, a[1] + 2, 'van', size=5.8, anchor='end')
        else:
            ego(s, T)
            x, y = to_now(*van_prev)
            vrect(s, T, x, y, 5.5, 2.1, yaw=-dpsi, fill=C['grey_bg'], stroke=C['muted'])
            x2, y2 = to_now(*ped_prev)
            xn, yn = x2 + 0.3, y2 + 1.0
            ped(s, T, x2, y2, col=C['line'])
            ped(s, T, xn, yn)
            a, b = T(x2, y2), T(xn, yn)
            s.line(a[0], a[1], b[0], b[1], C['red'], 0.9, arrow='r')
            s.text(b[0] + 16, b[1] - 16, 'moved 1 m in 0.5 s:', size=5.6, anchor='end', fill=C['red'])
            s.text(b[0] + 16, b[1] - 9, 'velocity 2 m/s', size=5.6, anchor='end', fill=C['red'])
            a = T(x, y)
            s.text(a[0] - 12, a[1] + 2, 'van lines up', size=5.8, anchor='end')
        s.raw('</g>')
    arrow(s, 12 + W + 2, 107, 12 + W + 18, 107, 'k')
    arrow(s, 12 + 2 * W + 22, 107, 12 + 2 * W + 38, 107, 'k')
    s.text(12 + W + 10, 100, 'warp', size=5.6)
    s.text(280, 210, 'ego motion between the two exposures: 7 m forward, 4° left; static objects line up after the warp', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.3 BEVFormer encoder (redraw)
@fig('bevformer-encoder')
def _():
    s = Svg(560, 236, 'f53', 'BEVFormer encoder: temporal self-attention, spatial cross-attention, six layers')
    sz = 6.0
    # history and its alignment
    s.box(20, 26, 104, 34, 'history B(t−1)', ['previous BEV, 200 × 200 × 256'], kind='wait', size=5.6, tsize=6.4)
    s.box(152, 26, 96, 34, 'ego-motion align', ['warp into current frame'], kind='wait', size=5.6, tsize=6.4)
    arrow(s, 124, 43, 150, 43, 'm')
    # encoder layer frame
    s.rect(140, 78, 296, 74, 'none', C['ink'], 0.8, rx=6, extra=' stroke-dasharray="4 3"')
    s.text(430, 89, 'one encoder layer, repeated × 6', size=5.8, anchor='end', fill=C['ink'], weight=700)
    s.box(20, 98, 104, 40, 'BEV queries Q', ['200 × 200 × 256, learned', '+ positional encoding'], kind='lock', size=5.6, tsize=6.4)
    s.box(150, 96, 88, 46, 'temporal self-attn', ['Q samples itself and', 'the aligned B(t−1)'], kind='run', size=5.6, tsize=6.3)
    s.box(250, 96, 88, 46, 'spatial cross-attn', ['pillar points project', 'into the cameras'], kind='run', size=5.6, tsize=6.3)
    s.box(350, 96, 76, 46, 'feed-forward', ['each step:', 'add & norm'], kind='work', size=5.6, tsize=6.3)
    arrow(s, 124, 118, 148, 118, 'k')
    arrow(s, 238, 119, 248, 119, 'k')
    arrow(s, 338, 119, 348, 119, 'k')
    arrow(s, 200, 60, 200, 94, 'm')
    # cameras and backbone
    s.box(150, 182, 88, 36, '6 camera images', ['one timestamp'], kind='idle', size=5.6, tsize=6.3)
    s.box(250, 182, 88, 36, 'backbone + FPN', ['multi-scale features F(t)'], kind='idle', size=5.6, tsize=6.3)
    arrow(s, 238, 200, 248, 200, 'a')
    arrow(s, 294, 182, 294, 144, 't')
    s.text(298, 168, 'deformable sampling at the projections', size=5.4, anchor='start', fill=C['teal_d'])
    # output and heads
    s.box(458, 96, 88, 46, 'current BEV B(t)', ['200 × 200 × 256'], kind='ok', size=5.6, tsize=6.4)
    arrow(s, 426, 119, 456, 119, 'g')
    s.box(458, 166, 88, 24, '3D box head', [], kind='work', size=5.6, tsize=6.2)
    s.box(458, 196, 88, 24, 'map segmentation head', [], kind='work', size=5.6, tsize=5.8)
    arrow(s, 502, 142, 502, 164, 'k')
    s.path('M 546,180 L 552,180 L 552,208 L 548,208', C['ink'], 0.8, arrow='k')
    s.line(546, 119, 552, 119, C['ink'], 0.8)
    s.line(552, 119, 552, 180, C['ink'], 0.8)
    # recurrence
    s.path('M 502,96 L 502,14 L 72,14 L 72,24', C['amber'], 0.9, arrow='m', dash='4 3')
    s.text(290, 11, 'B(t) is kept and becomes the history of the next frame', size=sz - 0.4, fill=C['amber_d'])
    s.text(280, 232, 'Temporal attention reads the past grid; spatial attention reads the current images; both are deformable, so each query samples only a few points.', size=5.6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 a real lidar sweep
@fig('real-lidar')
def _():
    s = Svg(560, 560, 'f71', 'A real 128-beam lidar sweep of a street: signal image, range image and top view')
    sx = 540 / 1024
    s.text(10, 12, '(a) signal image: return strength per beam and column, 128 rows × 1024 columns = 360°', size=6.2, anchor='start', weight=700)
    s.raw('<image href="../img/bev-perception/lidar-street-signal.jpg" x="10" y="17" width="540" height="67.5" preserveAspectRatio="none"/>')
    s.text(10, 103, '(b) range image of the same pixels: near is bright, black = no return', size=6.2, anchor='start', weight=700)
    s.raw('<image href="../img/bev-perception/lidar-street-range.jpg" x="10" y="108" width="540" height="67.5" preserveAspectRatio="none"/>')
    for c, lab in [(0, 'behind'), (256, 'left'), (512, 'ahead'), (768, 'right'), (1024, 'behind')]:
        x = 10 + c * sx
        s.line(x, 85, x, 89, C['ink'], 0.7)
        s.text(min(max(x, 22), 538), 95, lab, size=5.6, fill=C['muted'])
    # top view: bev.png is 520 x 840 px at 10 px/m, x in [-32, 52] m (up), y in [-26, 26] m (left)
    k, X0, Y0 = 0.4, 14, 208
    s.text(10, 199, '(c) top view, ahead up', size=6.2, anchor='start', weight=700)
    s.raw(f'<image href="../img/bev-perception/lidar-street-bev.png" x="{X0}" y="{Y0}" width="{520 * k:.0f}" height="{840 * k:.0f}" preserveAspectRatio="none"/>')
    s.rect(X0, Y0, 520 * k, 840 * k, 'none', C['line'], 0.6, rx=0)

    def P(col, row):
        return X0 + col * k, Y0 + row * k
    sxp, syp = P(260, 520)
    s.circle(sxp, syp, 2.4, C['red'], C['red'], 0.5)
    s.raw(f'<circle cx="{sxp:.1f}" cy="{syp:.1f}" r="{96.5 * k:.1f}" fill="none" stroke="{C["red"]}" stroke-width="0.7" stroke-dasharray="3 2"/>')
    # scale bar 10 m
    bx, by = X0 + 6, Y0 + 840 * k - 8
    s.line(bx, by, bx + 100 * k, by, C['ink'], 1.2)
    s.text(bx + 50 * k, by - 3, '10 m', size=5.6)
    # legend
    lx, ly = 244, 214
    for i, (col, lab) in enumerate([('#c8ced6', 'road and ground (< 0.3 m above local ground)'),
                                    ('#0f8b8d', 'low objects: cars, kerbs, bushes (0.3 to 1.5 m)'),
                                    ('#1f3a5f', 'tall objects: walls, trees, poles (above 2 m)')]):
        s.rect(lx, ly + i * 10 - 5, 7, 6, col, 'none', 0, rx=1)
        s.text(lx + 11, ly + i * 10, lab, size=5.8, anchor='start')

    def note(px, py, ty, rows, col=C['ink']):
        tx = 262
        s.line(px, py, tx - 4, ty - 2, C['muted'], 0.6)
        s.circle(px, py, 1.6, C['paper'], C['muted'], 0.7)
        for i, r in enumerate(rows):
            s.text(tx, ty + i * 8.2, r, size=5.9, anchor='start', fill=col if i == 0 else C['ink'], weight=700 if i == 0 else 400)
    note(*P(200, 60), 262, ['Beyond 40 m: 6% of the returns', 'Walls and a few points on cars; a pedestrian here would get one or two.'])
    note(*P(215, 230), 294, ['Rings on the road spread with range', 'Each beam draws one ring; the street climbs a hill ahead, so the rings bend.'])
    note(*P(140, 360), 326, ['Facades are dense lines', 'Vertical surfaces are hit by many beams at once.'])
    note(*P(305, 380), 358, ['Shadows', 'Grey road ends where a car or tree blocks the beams; behind it nothing is measured.'])
    note(*P(232, 476), 398, ['No road returns inside ~10 m (dashed)', 'The lowest beam points 11° down from 1.9 m: the road is first hit at 1.9 / tan 11° ≈ 9.7 m.',
                             'Objects close to the car are still seen, because they rise into the beams.'], C['red'])
    note(*P(470, 560), 446, ['Side street on the right', 'Open space shows as long ground streaks between the corner buildings.'])
    s.text(262, 488, '119 682 returns from 131 072 beam-column pairs (91%), one sweep at 10 Hz.', size=5.9, anchor='start', fill=C['muted'])
    s.text(262, 497, 'Horizontal distance of the returns: 17% within 10 m, 58% at 10 to 20 m,', size=5.9, anchor='start', fill=C['muted'])
    s.text(262, 506, '20% at 20 to 40 m, 6% beyond 40 m.', size=5.9, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 PointPillars
@fig('pillars')
def _():
    s = Svg(560, 210, 'f72', 'PointPillars with tensor shapes')
    rng = np.random.default_rng(2)
    # point cloud blob
    s.text(52, 18, 'lidar sweep', size=6.6, weight=700)
    for k in range(260):
        r = abs(rng.normal(0, 16)) + 4
        a = rng.uniform(0, 2 * math.pi)
        x, y = 52 + r * math.cos(a) * 1.2, 78 + r * math.sin(a) * 0.8
        if 8 < x < 96 and 28 < y < 128:
            s.circle(x, y, 0.8, C['ink'], 'none', 0)
    mono(s, 52, 142, '25 001 × 4', size=6.1)
    s.text(52, 152, '(x, y, z, intensity)', size=5.7, fill=C['muted'])
    # pillar grid
    gx, gy, gs, n = 116, 30, 96, 12
    s.text(gx + gs / 2, 18, 'pillars on a 2D grid', size=6.6, weight=700)
    for i in range(n):
        for j in range(n):
            occ = rng.uniform() < (0.5 if abs(i - 6) + abs(j - 6) < 4 else 0.08)
            s.rect(gx + j * gs / n, gy + i * gs / n, gs / n, gs / n, C['teal'] if occ else C['paper'], C['line'], 0.3, rx=0,
                   extra=' fill-opacity="0.7"' if occ else '')
    mono(s, gx + gs / 2, 142, '512 × 512, 0.2 m', size=6.1)
    s.text(gx + gs / 2, 152, '6 711 non-empty (2.6%)', size=5.7, fill=C['teal_d'])
    # dense tensor
    bx = 232
    s.text(bx + 40, 18, 'stack', size=6.6, weight=700)
    for k in range(3, -1, -1):
        s.rect(bx + k * 5, 40 - k * 5, 60, 60, C['navy_bg'], C['ink'], 0.6, rx=0)
    mono(s, bx + 40, 142, '(P, N, D)', size=6.1)
    mono(s, bx + 40, 152, '6 711 × 20 × 9', size=6.1, fill=C['muted'])
    s.text(bx + 40, 116, '9 = x y z r, offsets to', size=5.6, fill=C['muted'])
    s.text(bx + 40, 124, 'point mean (3), centre (2)', size=5.6, fill=C['muted'])
    # PointNet
    s.box(326, 46, 70, 46, 'PointNet', ['linear 9→64,', 'BN, ReLU, max'], kind='run', size=5.9, tsize=6.8)
    mono(s, 361, 142, '(P, 64)', size=6.1)
    s.text(361, 152, 'one vector per pillar', size=5.7, fill=C['muted'])
    # pseudo image
    px = 412
    s.text(px + 34, 18, 'scatter', size=6.6, weight=700)
    for k in range(3, -1, -1):
        s.rect(px + k * 4, 40 - k * 4, 56, 56, C['paper'], C['ink'], 0.6, rx=0)
    for k in range(30):
        s.rect(px + rng.uniform(8, 50), 40 + rng.uniform(4, 50), 2.5, 2.5, C['teal'], 'none', 0, rx=0)
    mono(s, px + 34, 142, '64 × 512 × 512', size=6.1)
    s.text(px + 34, 152, '32 MiB, 97.4% zeros', size=5.7, fill=C['muted'])
    s.box(484, 46, 68, 46, '2D CNN + head', ['dense convs,', 'CenterPoint'], kind='ok', size=5.9, tsize=6.6)
    for a, b in [(98, 114), (214, 230), (300, 324), (398, 410), (472, 482)]:
        arrow(s, a, 70, b, 70, 'k')
    s.text(280, 182, 'Only the PointNet and the scatter see the sparse points; everything after the scatter is dense 2D work.',
           size=6.2, fill=C['muted'])
    s.text(280, 196, 'Numbers from experiments/pillars.py (simulated 32-beam sweep, nuScenes-style 0.2 m pillar grid).',
           size=5.9, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.2 fusion networks
@fig('fusion-nets')
def _():
    s = Svg(560, 236, 'f73', 'Four places where camera and lidar meet inside a network')
    cols = [('Point decoration', 'PointPainting, MVX-Net'), ('Proposal level', 'Frustum PointNets, MV3D'),
            ('BEV level', 'BEVFusion'), ('Query level', 'TransFusion, CMT')]
    W = 128
    for i, (t, sub) in enumerate(cols):
        x = 10 + i * (W + 10)
        s.text(x + W / 2, 14, t, size=7, weight=700)
        s.text(x + W / 2, 24, sub, size=5.9, fill=C['muted'])
        s.rect(x, 30, W, 170, C['grey_bg'], C['line'], 0.6, rx=4)
    def b(x, y, w, t, k, rows=()):
        s.box(x, y, w, 24 if not rows else 30, t, list(rows), kind=k, size=5.6, tsize=6.2)
    # 1 decoration
    x = 10
    b(x + 6, 38, 54, 'Image', 'idle'); b(x + 68, 38, 54, 'Lidar', 'idle')
    b(x + 6, 74, 54, '2D seg.', 'work')
    b(x + 30, 112, 70, 'Paint points', 'run', ['project, append scores'])
    b(x + 30, 156, 70, 'Lidar detector', 'ok')
    arrow(s, x + 33, 63, x + 33, 73); arrow(s, x + 33, 99, x + 50, 111); arrow(s, x + 95, 63, x + 80, 111)
    arrow(s, x + 65, 143, x + 65, 155)
    # 2 proposal
    x = 148
    b(x + 6, 38, 54, 'Image', 'idle'); b(x + 68, 38, 54, 'Lidar', 'idle')
    b(x + 6, 74, 54, '2D boxes', 'work')
    b(x + 30, 112, 70, 'Frustum crop', 'run', ['points in each box'])
    b(x + 30, 156, 70, 'PointNet box', 'ok')
    arrow(s, x + 33, 63, x + 33, 73); arrow(s, x + 33, 99, x + 50, 111); arrow(s, x + 95, 63, x + 80, 111)
    arrow(s, x + 65, 143, x + 65, 155)
    # 3 BEV
    x = 286
    b(x + 6, 38, 54, 'Image', 'idle'); b(x + 68, 38, 54, 'Lidar', 'idle')
    b(x + 6, 74, 54, 'Camera BEV', 'work'); b(x + 68, 74, 54, 'Lidar BEV', 'work')
    b(x + 30, 112, 70, 'Concat + conv', 'run', ['one grid, one frame'])
    b(x + 30, 156, 70, 'BEV heads', 'ok')
    arrow(s, x + 33, 63, x + 33, 73); arrow(s, x + 95, 63, x + 95, 73)
    arrow(s, x + 33, 99, x + 50, 111); arrow(s, x + 95, 99, x + 80, 111); arrow(s, x + 65, 143, x + 65, 155)
    # 4 query
    x = 424
    b(x + 6, 38, 54, 'Image', 'idle'); b(x + 68, 38, 54, 'Lidar', 'idle')
    b(x + 6, 74, 54, 'Image feats', 'work'); b(x + 68, 74, 54, 'Heatmap → Q', 'work')
    b(x + 30, 112, 70, 'Cross-attention', 'run', ['queries look at image'])
    b(x + 30, 156, 70, 'Box per query', 'ok')
    arrow(s, x + 33, 63, x + 33, 73); arrow(s, x + 95, 63, x + 95, 73)
    arrow(s, x + 33, 99, x + 50, 111); arrow(s, x + 95, 99, x + 80, 111); arrow(s, x + 65, 143, x + 65, 155)
    notes = ['needs exact calib. and time', 'bounded by 2D recall', 'modular, robust to dropout', 'tolerates misalignment']
    for i, t in enumerate(notes):
        x = 10 + i * (W + 10)
        s.text(x + W / 2, 214, t, size=6.1, fill=C['red'] if i < 2 else C['green_d'])
    s.text(280, 230, 'early ← → late; all four need the camera–lidar extrinsics and synchronised timestamps', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.1 vector map
@fig('mapvec')
def _():
    s = Svg(560, 176, 'f81', 'Map elements as ordered point sets and their equivalent orderings')
    s.text(140, 16, 'Lane divider: polyline, 20 points', size=6.8, weight=700)
    pts = [(30 + 12 * k, 90 - 30 * math.sin(k / 19 * 2.6)) for k in range(20)]
    for k, (x, y) in enumerate(pts):
        if k:
            s.line(pts[k - 1][0], pts[k - 1][1], x, y, C['amber'], 1.1)
    for k, (x, y) in enumerate(pts):
        s.circle(x, y, 2.0, C['amber_bg'], C['amber'], 0.8)
    s.circle(pts[0][0], pts[0][1], 3.6, 'none', C['teal'], 1.4)
    s.circle(pts[-1][0], pts[-1][1], 3.6, 'none', C['red'], 1.4)
    s.text(pts[0][0], pts[0][1] + 14, 'start A', size=6.0, fill=C['teal_d'])
    s.text(pts[-1][0], pts[-1][1] + 14, 'start B', size=6.0, fill=C['red'])
    s.text(140, 140, '2 equivalent orderings: A→B and B→A', size=6.4)
    s.text(140, 151, 'the loss takes the better of the two', size=6.0, fill=C['muted'])
    # polygon
    cx, cy = 420, 82
    s.text(cx, 16, 'Pedestrian crossing: polygon, 20 points', size=6.8, weight=700)
    P = []
    for k in range(20):
        t = k / 20
        if t < 0.25:
            P.append((cx - 90 + 720 * t, cy - 36))
        elif t < 0.5:
            P.append((cx + 90, cy - 36 + 288 * (t - 0.25)))
        elif t < 0.75:
            P.append((cx + 90 - 720 * (t - 0.5), cy + 36))
        else:
            P.append((cx - 90, cy + 36 - 288 * (t - 0.75)))
    poly(s, P, C['violet_bg'], C['violet'], 1.1)
    for x, y in P:
        s.circle(x, y, 1.9, C['paper'], C['violet'], 0.8)
    for k in (0, 7, 13):
        s.circle(P[k][0], P[k][1], 3.6, 'none', C['teal'], 1.3)
    s.text(cx, 140, '2 × 20 = 40 equivalent orderings', size=6.4)
    s.text(cx, 151, '(any start point, either direction)', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.1 free space
@fig('freespace')
def _():
    s = Svg(560, 250, 'f91', 'Free, occupied and unknown cells by ray casting from the front camera')
    res = 0.5
    xs = np.arange(0, 36, res)     # forward
    ys = np.arange(-10, 10, res)   # lateral
    occ = np.zeros((len(xs), len(ys)), bool)
    def fill_box(cx, cy, l, w):
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                if abs(x + res / 2 - cx) <= l / 2 and abs(y + res / 2 - cy) <= w / 2:
                    occ[i, j] = True
    fill_box(SCENE_CAR[0] - 1.7, SCENE_CAR[1], SCENE_CAR[2], SCENE_CAR[3])
    fill_box(SCENE_VAN[0] - 1.7, SCENE_VAN[1], SCENE_VAN[2], SCENE_VAN[3])
    # parked cars / kerb row on the left
    fill_box(9.0, 6.5, 4.5, 1.9)
    fill_box(20.0, 6.5, 4.5, 1.9)
    state = np.full(occ.shape, 2)   # 0 free, 1 occupied, 2 unknown
    half = math.radians(35)
    for a in np.linspace(-half, half, 900):
        for r in np.arange(0.2, 45, res / 3):
            x, y = r * math.cos(a), r * math.sin(a)
            i, j = int(x // res), int((y + 10) // res)
            if not (0 <= i < len(xs) and 0 <= j < len(ys)):
                break
            if occ[i, j]:
                state[i, j] = 1
                break
            state[i, j] = 0
    # draw: forward up, 40 m -> 200 px, 20 m wide -> 100 px... use 5 px per cell
    cs = 3.0
    ox, oy = 150, 232
    cols = {0: (C['green'], 0.35), 1: (C['red'], 0.8), 2: (C['line'], 0.45)}
    def style(i, j):
        return cols[int(state[i, j])]
    ny = len(ys)
    for i in range(len(xs)):
        j = 0
        while j < ny:       # run-length: one rect per run of equal cells (screen x decreases with j)
            st = style(i, j)
            k = j
            while k + 1 < ny and style(i, k + 1) == st:
                k += 1
            x = ox - (k - ny / 2 + 1) * cs
            y = oy - (i + 1) * cs
            s.rect(x, y, (k - j + 1) * cs, cs, st[0], 'none', 0, rx=0, extra=f' fill-opacity="{st[1]}"')
            j = k + 1
    for i in range(len(xs) + 1):
        s.line(ox - ny / 2 * cs, oy - i * cs, ox + ny / 2 * cs, oy - i * cs, C['paper'], 0.25)
    for j in range(ny + 1):
        s.line(ox - (j - ny / 2) * cs, oy, ox - (j - ny / 2) * cs, oy - len(xs) * cs, C['paper'], 0.25)
    T = Top(ox, oy, cs / res)
    # pedestrian behind van (in camera coordinates offset by 1.7)
    pp = T(SCENE_PED[0] - 1.7, SCENE_PED[1])
    s.circle(pp[0], pp[1], 3.4, 'none', C['red'], 1.4)
    s.text(pp[0] + 6, pp[1] + 3, 'pedestrian', size=6.0, anchor='start', fill=C['red'], weight=700)
    s.text(pp[0] + 6, pp[1] + 11, '(in unknown space)', size=5.8, anchor='start', fill=C['red'])
    c0 = T(0, 0)
    s.rect(c0[0] - 4, c0[1] - 2, 8, 6, C['teal_bg'], C['teal'], 0.9, rx=1)
    s.text(c0[0], c0[1] + 14, 'front camera', size=6.0, fill=C['teal_d'])
    a = T(30.5, -1.2)
    s.text(a[0] + 2, a[1], 'car ahead', size=6.0, anchor='start')
    a = T(8.6, -3.6)
    s.text(a[0], a[1] + 4, 'van', size=6.0)
    # legend + notes
    lx = 290
    s.text(lx, 40, 'Three states, not two', size=7.2, weight=700, anchor='start')
    for k, (lab, key, txt) in enumerate([('free', 0, 'a ray passed through and hit nothing'),
                                         ('occupied', 1, 'a ray ended on a detected obstacle'),
                                         ('unknown', 2, 'no ray reached it: behind obstacles,'),
                                         ('', 2, 'outside the field of view')]):
        col, op = cols[key]
        y = 56 + k * 14
        if lab:
            s.rect(lx, y - 7, 9, 9, col, 'none', 0, rx=0, extra=f' fill-opacity="{op}"')
            s.text(lx + 14, y, lab, size=6.4, anchor='start', weight=700)
        s.text(lx + 64, y, txt, size=6.2, anchor='start')
    s.text(lx, 128, 'Drivable area is not free space:', size=6.6, weight=700, anchor='start', fill=C['red'])
    s.text(lx, 139, 'the parked cars stand on drivable road,', size=6.2, anchor='start')
    s.text(lx, 149, 'and the road behind the van is drivable but unknown.', size=6.2, anchor='start')
    s.text(lx, 168, 'A planner must treat unknown as possibly occupied;', size=6.6, weight=700, anchor='start')
    s.text(lx, 179, 'collapsing it into free is how a system drives', size=6.2, anchor='start')
    s.text(lx, 189, 'into the pedestrian it could not see.', size=6.2, anchor='start')
    s.text(lx, 212, '0.5 m cells, 70° field of view, 900 rays (computed in figs.py)', size=5.9, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 10.1 fisheye rays
@fig('fisheye')
def _():
    s = Svg(560, 226, 'f101', 'Frustum points of a pinhole camera and of a 190-degree fisheye')
    # left: pinhole
    T = Top(140, 196, 160 / 12)
    s.text(140, 16, 'Pinhole: depth along the optical axis', size=6.8, weight=700)
    for a in np.linspace(-35, 35, 9):
        r = math.radians(a)
        p0, p1 = T(0, 0), T(11.5, 11.5 * math.tan(r))
        s.line(p0[0], p0[1], p1[0], p1[1], C['line'], 0.5)
        for dk in np.arange(1, 12, 1.0):
            p = T(dk, dk * math.tan(r))
            s.circle(p[0], p[1], 1.3, C['teal'], C['teal'], 0.3)
    for dk in [3, 6, 9]:
        a, b = T(dk, -dk * math.tan(math.radians(37))), T(dk, dk * math.tan(math.radians(37)))
        s.line(a[0], a[1], b[0], b[1], C['teal'], 0.6, dash='2 2')
        s.text(b[0] - 3, b[1] + 2, f'z = {dk} m', size=5.6, anchor='end', fill=C['teal_d'])
    c = T(0, 0)
    s.rect(c[0] - 6, c[1] - 3, 12, 7, C['teal_bg'], C['teal'], 0.9, rx=1)
    s.text(140, 214, 'P = R (d K⁻¹ (u, v, 1)) + t', size=6.4, mono=True)
    # right: fisheye
    T2 = Top(420, 150, 112 / 10)
    s.text(420, 16, 'Fisheye 190°: depth along each ray', size=6.8, weight=700)
    for a in np.linspace(-95, 95, 17):
        r = math.radians(a)
        p0, p1 = T2(0, 0), T2(9.6 * math.cos(r), 9.6 * math.sin(r))
        beyond = abs(a) > 90
        s.line(p0[0], p0[1], p1[0], p1[1], C['red'] if beyond else C['line'], 0.7 if beyond else 0.5)
        for dk in np.arange(1, 10, 1.0):
            p = T2(dk * math.cos(r), dk * math.sin(r))
            s.circle(p[0], p[1], 1.3, C['red'] if beyond else C['violet'], 'none', 0)
    for dk in [3, 6, 9]:
        pts = [T2(dk * math.cos(math.radians(a)), dk * math.sin(math.radians(a))) for a in np.linspace(-95, 95, 40)]
        s.path('M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts), C['violet'], 0.6, dash='2 2')
    p = T2(9, 0)
    s.text(p[0] + 3, p[1] - 3, 'd = 9 m', size=5.6, anchor='start', fill=C['violet'])
    a, b = T2(0, 11), T2(0, -11)
    s.line(a[0], a[1], b[0], b[1], C['ink'], 0.6, dash='1 2')
    s.text(a[0] + 2, a[1] - 3, 'plane z = 0', size=5.6, anchor='start')
    c = T2(0, 0)
    s.rect(c[0] - 6, c[1] - 3, 12, 7, C['violet_bg'], C['violet'], 0.9, rx=1)
    s.text(T2(-1.9, -8.0)[0], T2(-1.9, -8.0)[1], 'rays > 90°: z ≤ 0', size=6.0, fill=C['red'], weight=700)
    s.text(420, 214, 'P = R (d r̂(u, v)) + t,  r̂ from the fisheye ray table', size=6.4, mono=True)
    return s.render()


# ---------------------------------------------------------------- 11.1 failure gallery
@fig('failures')
def _():
    s = Svg(560, 262, 'f111', 'Four characteristic BEV failure modes')
    W, H = 128, 210
    titles = ['(a) Occlusion', '(b) Missing depth', '(c) Calibration', '(d) Synchronisation']
    notes = ['miss or hallucinate', 'smear and duplicates along the ray', 'doubled object at a seam',
             'two places at once, false velocity']
    cam = (1.7, 0.0)
    for p in range(4):
        px = 8 + p * (W + 10)
        s.text(px + W / 2, 14, titles[p], size=7, weight=700)
        s.rect(px, 22, W, H, C['paper'], C['line'], 0.7, rx=2)
        s.text(px + W / 2, 22 + H + 14, notes[p], size=6.1, fill=C['muted'])
        s.raw(f'<clipPath id="fclip{p}"><rect x="{px}" y="22" width="{W}" height="{H}"/></clipPath><g clip-path="url(#fclip{p})">')
        if p == 0:
            T = Top(px + W / 2 - 30, 22 + H - 14, H / 24)
            vx, vy, vl, vw = SCENE_VAN
            corners = [(vx + a * vl / 2, vy + b * vw / 2) for a in (-1, 1) for b in (-1, 1)]
            angs = [math.atan2(y - cam[1], x - cam[0]) for x, y in corners]
            c_hi, c_lo = corners[int(np.argmax(angs))], corners[int(np.argmin(angs))]
            lo, hi = min(angs), max(angs)
            far_hi = T(cam[0] + 60 * math.cos(hi), cam[1] + 60 * math.sin(hi))
            far_lo = T(cam[0] + 60 * math.cos(lo), cam[1] + 60 * math.sin(lo))
            poly(s, [T(*c_hi), far_hi, far_lo, T(*c_lo)], C['line'], 'none', 0, ' fill-opacity="0.55"')
            c0 = T(*cam)
            for q in (far_hi, far_lo):
                s.line(c0[0], c0[1], q[0], q[1], C['muted'], 0.5, dash='2 2')
            vrect(s, T, *SCENE_VAN, fill=C['navy_bg'], stroke=C['ink'])
            ped(s, T, *SCENE_PED, col=C['red'], r=3)
            a = T(*SCENE_PED)
            s.text(a[0] + 2, a[1] + 12, 'pedestrian,', size=5.8, fill=C['red'])
            s.text(a[0] + 2, a[1] + 19, 'not seen', size=5.8, fill=C['red'])
            a = T(19, -8.4)
            s.text(a[0], a[1], 'unknown', size=5.8, fill=C['muted'])
            a = T(*SCENE_VAN[:2])
            s.text(a[0] - 14, a[1] + 2, 'van', size=5.8, anchor='end')
        elif p == 1:
            T = Top(px + W / 2 - 14, 22 + H - 14, H / 48)
            ang = math.atan2(0.4, 31)
            for dk in range(12, 50, 1):
                w = math.exp(-0.5 * ((dk - 31) / 6) ** 2)
                q = T(cam[0] + dk * math.cos(ang), dk * math.sin(ang))
                s.rect(q[0] - 3.5, q[1] - 2, 7, 4, C['teal'], 'none', 0, rx=0, extra=f' fill-opacity="{0.08 + 0.6 * w:.2f}"')
            vrect(s, T, *SCENE_CAR, fill='none', stroke=C['ink'], extra=' stroke-dasharray="2 2"')
            for dk in (22, 38):
                vrect(s, T, cam[0] + dk + 2.2, 0.4 * (dk / 31), 4.5, 1.85, fill='none', stroke=C['red'], sw=1.1)
                a = T(cam[0] + dk + 2.2, 0)
                s.text(a[0] + 10, a[1] + 2, 'duplicate', size=5.8, anchor='start', fill=C['red'])
            a = T(32.9, 0)
            s.text(a[0] + 10, a[1] + 2, 'true car', size=5.8, anchor='start')
            a = T(16, 0)
            s.text(a[0] + 10, a[1] + 2, 'feature smeared', size=5.6, anchor='start', fill=C['teal_d'])
            s.text(a[0] + 10, a[1] + 9, 'along the ray', size=5.6, anchor='start', fill=C['teal_d'])
        elif p == 2:
            T = Top(px + 26, 22 + H - 14, H / 34)
            c0 = T(*cam)
            for a_deg, col, lab in [(-35, C['teal'], 'front edge'), (-20, C['violet'], 'front-right edge')]:
                a = math.radians(a_deg)
                q = T(cam[0] + 45 * math.cos(a), cam[1] + 45 * math.sin(a))
                s.line(c0[0], c0[1], q[0], q[1], col, 0.8, dash='3 2')
            az = math.radians(-27.5)
            d = 28
            ox, oy = cam[0] + d * math.cos(az), d * math.sin(az)
            e = 3 * d * math.tan(math.radians(1.0))       # drawn three times larger
            ux, uy = math.cos(az), math.sin(az)
            nx_, ny_ = -math.sin(az), math.cos(az)
            vrect(s, T, ox, oy, 4.5, 1.85, yaw=az, fill='none', stroke=C['ink'], extra=' stroke-dasharray="2 2"')
            vrect(s, T, ox - 1.1 * ux, oy - 1.1 * uy, 2.25, 1.85, yaw=az, fill=C['teal'], stroke=C['teal'], extra=' fill-opacity="0.4"')
            vrect(s, T, ox + 1.1 * ux + e * nx_, oy + 1.1 * uy + e * ny_, 2.25, 1.85, yaw=az, fill=C['violet'], stroke=C['violet'],
                  extra=' fill-opacity="0.4"')
            a = T(ox, oy)
            rx = px + W - 4
            s.text(rx, a[1] + 28, 'half from front: teal', size=5.6, anchor='end', fill=C['teal_d'])
            s.text(rx, a[1] + 35, 'half from front-right: violet', size=5.6, anchor='end', fill=C['violet'])
            s.text(rx, a[1] + 46, '1° yaw error: 0.5 m at 30 m', size=5.8, anchor='end', fill=C['red'], weight=700)
            s.text(rx, a[1] + 53, '(offset drawn ×3)', size=5.6, anchor='end', fill=C['red'])
            q = T(14, -4.5)
            s.text(q[0], q[1], 'overlap', size=5.6, fill=C['muted'])
        else:
            T = Top(px + W / 2, 22 + H - 14, H / 36)
            cx, cy = 16, -1.0
            ped(s, T, cx, cy, col=C['teal'], r=3)
            ped(s, T, cx, cy + 6 * 0.033 * 5, col=C['violet'], r=3)
            a, b = T(cx, cy - 3), T(cx, cy + 3)
            s.line(a[0], a[1], b[0], b[1], C['muted'], 0.6, dash='2 2')
            q = T(cx, cy)
            s.text(q[0] - 4, q[1] + 14, 'cyclist crossing at 6 m/s,', size=5.6)
            s.text(q[0] - 4, q[1] + 21, 'two cameras 33 ms apart:', size=5.6)
            s.text(q[0] - 4, q[1] + 28, '0.2 m apart (drawn ×5)', size=5.6, fill=C['red'])
            for k, op in enumerate([0.15, 0.3, 0.55]):
                vrect(s, T, 27 + k * 0.7, 3.5, 4.5, 1.85, fill=C['amber'], stroke=C['amber'], extra=f' fill-opacity="{op}"')
            q = T(27, 3.5)
            s.text(q[0] + 10, q[1] - 2, 'parked car', size=5.6, anchor='start', fill=C['amber_d'])
            s.text(q[0] + 10, q[1] + 5, '"moves" when the', size=5.6, anchor='start', fill=C['amber_d'])
            s.text(q[0] + 10, q[1] + 12, 'ego pose jitters', size=5.6, anchor='start', fill=C['amber_d'])
        ego(s, T)
        cc = T(*cam)
        s.circle(cc[0], cc[1], 1.8, C['teal'], C['teal'], 0.5)
        s.raw('</g>')
    return s.render()


# ---------------------------------------------------------------- JS for the interactive figures
@fig('interactive-js')
def _():
    js = (HERE / 'interactive.js').read_text(encoding='utf-8')
    return js
