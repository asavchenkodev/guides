"""Figures for ch/calibration-fusion.html (inline SVG). Run through tools/write/assemble.py.

Numbers drawn here come from the scripts in experiments/ (assoc.py, banana.py, radar_align.py), imported below,
so the figures and the text quote the same values.
"""
import importlib.util
import math
from pathlib import Path

import numpy as np

from svglib import Svg, Timeline, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}


def _load(name):
    spec = importlib.util.spec_from_file_location(f'cf_{name}', HERE / 'experiments' / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


AC = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash)


def ellipse_path(mean, cov, to_screen, k=1.0, n=64):
    """Closed path of the k-sigma ellipse of a 2x2 covariance; to_screen maps world (x, y) to svg (sx, sy)."""
    w, V = np.linalg.eigh(np.asarray(cov, float))
    w = np.sqrt(np.maximum(w, 0)) * k
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        p = np.asarray(mean, float) + V @ np.array([w[0] * math.cos(a), w[1] * math.sin(a)])
        pts.append(to_screen(p[0], p[1]))
    return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + ' Z'


def cross(s, x, y, col, r=3.0, sw=1.2):
    s.line(x - r, y - r, x + r, y + r, col, sw)
    s.line(x - r, y + r, x + r, y - r, col, sw)


# ---------------------------------------------------------------- 1.1 pipeline
@fig('pipeline')
def _():
    s = Svg(560, 250, 'f11', 'The fusion chain of the running example: two sensors, one fused track')
    # sensors
    s.text(10, 14, 'Sensors (own clocks, own rates)', size=7.2, weight=700, anchor='start')
    rows = [(26, 'Front camera', ['30 fps, rolling shutter'], 'ISP + detector', ['DNN on the central SoC'],
             'Camera detection', ['azimuth, mono range, class', 't = mid-exposure']),
            (96, 'Front radar', ['77 GHz, 20 Hz cycle'], 'FFTs, CFAR, angle', ['DSP inside the radar'],
             'Radar detection', ['range, azimuth, range rate', 't = centre of chirp frame'])]
    for y, a, ar, b, br, c, cr in rows:
        s.box(10, y, 74, 40, a, ar, kind='work', size=5.9, tsize=6.7)
        arrow(s, 85, y + 20, 95, y + 20)
        s.box(97, y, 66, 40, b, br, kind='idle', size=5.7, tsize=6.4)
        arrow(s, 164, y + 20, 174, y + 20)
        s.box(176, y, 86, 40, c, cr, kind='run', size=5.7, tsize=6.5)
        arrow(s, 263, y + 20, 284, y + 20 + (24 if y < 60 else -24) * 0.0, 't')
    # fusion block
    s.rect(286, 22, 168, 186, C['navy_bg'], C['ink'], rx=5)
    s.text(370, 34, 'Fusion (central ECU)', size=7.2, weight=700)
    stages = [('1', 'Order by measurement time', 'buffer, handle late data (ch. 5)'),
              ('2', 'Transform to world frame', 'extrinsics + ego pose at t (ch. 2, 6)'),
              ('3', 'Predict tracks to t', 'motion model, Q (ch. 8)'),
              ('4', 'Gate and associate', 'Mahalanobis, GNN / JPDA (ch. 9)'),
              ('5', 'Update the state', 'EKF / UKF with R of the sensor (ch. 8)'),
              ('6', 'Manage tracks', 'confirm, coast, delete (ch. 9, 11)')]
    for i, (n, t, sub) in enumerate(stages):
        y = 42 + i * 27
        s.rect(294, y, 152, 23, C['paper'], C['ink'], sw=0.7, rx=3)
        s.circle(304, y + 11.5, 6, C['teal_bg'], C['teal'], 0.8)
        s.text(304, y + 14, n, size=6.4, weight=700, fill=C['teal_d'])
        s.text(314, y + 10, t, size=6.4, weight=700, anchor='start')
        s.text(314, y + 19, sub, size=5.7, fill=C['muted'], anchor='start')
        if i < 5:
            s.line(370, y + 23, 370, y + 27, C['ink'], 0.7)
    # output
    s.box(470, 70, 82, 70, 'Fused track', ['position, velocity', 'covariance', 'existence, class', 'valid at time t'], kind='ok', size=5.9, tsize=6.8)
    arrow(s, 455, 105, 468, 105, 'g')
    s.box(470, 152, 82, 30, 'AEB, planning', ['extrapolate to now'], kind='idle', size=5.8, tsize=6.4)
    arrow(s, 511, 141, 511, 151, 'g')
    # supporting inputs
    s.text(10, 160, 'Inputs every stage depends on', size=7.2, weight=700, anchor='start')
    sup = [(10, 'Calibration', ['intrinsics, extrinsics', 'T_vehicle_sensor (ch. 2–3)'], 'wait'),
           (100, 'Time base', ['gPTP, HW timestamps', 'one clock for all (ch. 4)'], 'wait'),
           (190, 'Ego motion', ['wheel odometry + IMU', 'pose history (ch. 6)'], 'wait')]
    for x, t, r, k in sup:
        s.box(x, 168, 84, 40, t, r, kind=k, size=5.8, tsize=6.6)
        s.path(f'M{x + 42},{208} L{x + 42},{222} L{286 + 40 + (x / 10)},{222} L{286 + 40 + (x / 10)},{209}', C['amber'], 0.8, arrow='m')
    s.text(280, 242, 'teal: what each sensor delivers · amber: what fusion silently assumes is right', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 1.2 complementary uncertainty
@fig('complement')
def _():
    s = Svg(560, 262, 'f12', 'Camera and radar uncertainty of the same pedestrian and the fused result')
    # left: schematic
    s.text(95, 14, 'Geometry (not to scale)', size=7.2, weight=700)
    s.rect(70, 200, 50, 40, C['grey_bg'], C['ink'], rx=6)
    s.text(95, 224, 'ego', size=6.6, weight=700)
    s.circle(95, 202, 2.4, C['teal'], C['teal'])
    s.circle(102, 200, 2.4, C['red'], C['red'])
    s.text(64, 196, 'camera', size=6, fill=C['teal_d'], anchor='end')
    s.text(128, 196, 'radar', size=6, fill=C['red'], anchor='start')
    px, py = 120, 40
    s.line(95, 202, px, py, C['teal'], 0.8, dash='3 2')
    s.line(102, 200, px, py, C['red'], 0.8, dash='3 2')
    s.circle(px, py, 3, C['ink'], C['ink'])
    s.text(px - 26, py - 6, 'pedestrian', size=6.4, anchor='end')
    s.text(px - 26, py + 3, '34 m ahead, 3 m right,', size=6, fill=C['muted'], anchor='end')
    s.text(px - 26, py + 12, 'walking left at 1.4 m/s', size=6, fill=C['muted'], anchor='end')
    s.rect(px - 22, py - 22, 44, 44, 'none', C['muted'], 0.6, rx=2, extra=' stroke-dasharray="2 2"')
    s.line(px + 22, py - 22, 214, 26, C['muted'], 0.6, dash='2 2')
    s.line(px + 22, py + 22, 214, 238, C['muted'], 0.6, dash='2 2')
    # right: zoomed, to scale, 1-sigma ellipses; screen up = along the line of sight (range), right = across
    x0, y0, w, h = 214, 26, 236, 212
    s.rect(x0, y0, w, h, C['paper'], C['line'], 0.8, rx=3)
    sc = 40.0
    s.text(x0 + w / 2, 18, f'Zoom {w / sc:.1f} m × {h / sc:.1f} m, to scale, 1σ ellipses', size=7.2, weight=700)
    cx, cy = x0 + w / 2, y0 + h / 2

    def scr(a, b):          # a = along (range), b = across
        return cx + b * sc, cy - a * sc
    for k in range(-2, 3):
        s.line(x0 + 4, cy - k * sc, x0 + w - 4, cy - k * sc, C['grey_bg'], 0.7)
    for k in range(-2, 3):
        s.line(cx + k * sc, y0 + 4, cx + k * sc, y0 + h - 4, C['grey_bg'], 0.7)
    cam = np.diag([2.46 ** 2, 0.081 ** 2])
    rad = np.diag([0.25 ** 2, 0.53 ** 2])
    fus = np.linalg.inv(np.linalg.inv(cam) + np.linalg.inv(rad))
    s.raw(f'<clipPath id="f12-c"><rect x="{x0}" y="{y0}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#f12-c)">')
    s.path(ellipse_path([0, 0], rad, scr), C['red'], 1.2, fill=C['red_bg'])
    s.path(ellipse_path([0, 0], cam, scr), C['teal'], 1.2, fill='none')
    s.path(ellipse_path([0, 0], fus, scr), C['green_d'], 1.6, fill=C['green_bg'])
    s.raw('</g>')
    cross(s, cx, cy, C['ink'], 2.2, 0.9)
    # scale bar
    s.line(x0 + 10, y0 + h - 10, x0 + 10 + sc, y0 + h - 10, C['ink'], 1.2)
    s.text(x0 + 10 + sc / 2, y0 + h - 14, '1 m', size=6, anchor='middle')
    s.text(cx + 6, y0 + 12, '↑ along the line of sight (range)', size=6, fill=C['muted'], anchor='start')
    s.text(x0 + w - 6, cy - 6, 'across →', size=6, fill=C['muted'], anchor='end')
    # legend
    lx = 458
    s.text(lx, 40, 'Camera', size=7, weight=700, fill=C['teal_d'], anchor='start')
    s.lines(lx, 50, ['along 2.46 m', 'across 0.08 m', 'precise bearing,', 'range from image', 'geometry, 8 %'], size=6, fill=C['muted'], anchor='start')
    s.text(lx, 112, 'Radar', size=7, weight=700, fill=C['red'], anchor='start')
    s.lines(lx, 122, ['along 0.25 m', 'across 0.53 m', 'precise range and', 'range rate, coarse', 'azimuth (1°)'], size=6, fill=C['muted'], anchor='start')
    s.text(lx, 184, 'Fused', size=7, weight=700, fill=C['green_d'], anchor='start')
    a, b = math.sqrt(fus[0, 0]), math.sqrt(fus[1, 1])
    s.lines(lx, 194, [f'along {a:.2f} m', f'across {b:.2f} m', 'the best of both,', 'smaller than either'], size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2.1 frames
@fig('frames')
def _():
    s = Svg(560, 256, 'f21', 'Vehicle, sensor and world frames and the transform tree that connects them')
    s.text(140, 14, 'Frames on the vehicle (top view)', size=7.2, weight=700)
    # car body pointing right; screen x = vehicle x, screen up = vehicle y (left)
    ox, oy = 70, 120             # rear axle centre on screen
    s.rect(40, 88, 200, 64, C['grey_bg'], C['ink'], 0.9, rx=14)
    s.rect(150, 94, 38, 52, C['paper'], C['line'], 0.7, rx=6)
    for wx in (70, 196):
        for wy in (84, 148):
            s.rect(wx - 12, wy, 24, 8, C['ink'], C['ink'], 0.5, rx=2)
    # vehicle frame
    arrow(s, ox, oy, ox + 46, oy, 'k', 1.4)
    arrow(s, ox, oy, ox, oy - 46, 'k', 1.4)
    s.circle(ox, oy, 2.6, C['ink'], C['ink'])
    s.text(ox + 50, oy + 3, 'x', size=7, weight=700, anchor='start')
    s.text(ox - 2, oy - 50, 'y', size=7, weight=700)
    s.text(40, 172, 'vehicle frame at the rear axle (ISO 8855: x forward, y left, z up)', size=5.9, anchor='start')
    # camera at windscreen: optical frame z forward, x right (screen down)
    cxs, cys = 172, 120
    s.circle(cxs, cys, 3, C['teal'], C['teal'])
    arrow(s, cxs, cys, cxs + 34, cys, 't', 1.2)
    arrow(s, cxs, cys, cxs, cys + 30, 't', 1.2)
    s.text(cxs + 37, cys - 3, 'z', size=6.6, weight=700, fill=C['teal_d'], anchor='start')
    s.text(cxs + 4, cys + 36, 'x', size=6.6, weight=700, fill=C['teal_d'], anchor='start')
    s.text(cxs, 64, 'camera optical frame', size=5.9, fill=C['teal_d'])
    s.text(cxs, 72, '(z forward, x right, y down)', size=5.6, fill=C['teal_d'])
    s.line(cxs, 75, cxs, cys - 5, C['teal'], 0.5, dash='1 2')
    # radar at bumper, slightly yawed
    rxs, rys = 238, 128
    s.circle(rxs, rys, 3, C['red'], C['red'])
    ang = math.radians(4)
    arrow(s, rxs, rys, rxs + 34 * math.cos(ang), rys - 34 * math.sin(ang), 'r', 1.2)
    arrow(s, rxs, rys, rxs - 26 * math.sin(ang), rys - 26 * math.cos(ang), 'r', 1.2)
    s.text(rxs + 38, rys - 4, 'x', size=6.6, weight=700, fill=C['red'], anchor='start')
    s.text(rxs - 6, rys - 28, 'y', size=6.6, weight=700, fill=C['red'])
    s.text(rxs + 6, rys + 14, 'radar (mounted', size=5.9, fill=C['red'], anchor='start')
    s.text(rxs + 6, rys + 22, 'with a small yaw)', size=5.9, fill=C['red'], anchor='start')
    # IMU
    s.rect(112, 96, 12, 12, C['violet_bg'], C['violet'], 0.9, rx=2)
    s.text(128, 105, 'IMU', size=5.9, fill=C['violet'], anchor='start')
    # world frame
    s.line(20, 230, 52, 230, C['muted'], 1.1, arrow='a')
    s.line(20, 230, 20, 198, C['muted'], 1.1, arrow='a')
    s.text(56, 233, 'x', size=6.4, fill=C['muted'], anchor='start')
    s.text(20, 194, 'y', size=6.4, fill=C['muted'])
    s.text(28, 246, 'odometry / world frame, fixed to the ground', size=5.9, fill=C['muted'], anchor='start')
    # transform tree
    s.line(300, 10, 300, 248, C['line'], 0.8, dash='3 3')
    s.text(430, 14, 'Transform tree', size=7.2, weight=700)
    nodes = {'map': (430, 36, 'map', 'idle'), 'odom': (430, 80, 'odom', 'idle'), 'veh': (430, 128, 'vehicle', 'work'),
             'cam': (338, 186, 'camera_front', 'run'), 'rad': (430, 186, 'radar_front', 'bad'), 'imu': (520, 186, 'imu', 'lock')}
    for k, (x, y, t, kind) in nodes.items():
        s.box(x - 38, y - 10, 76, 20, t, [], kind=kind, size=6.2, tsize=6.6)
    edges = [('map', 'odom', 'localisation: jumps, slow', 'a'), ('odom', 'veh', 'ego motion: smooth, every 10 ms', 'k'),
             ('veh', 'cam', '', 't'), ('veh', 'rad', '', 'r'), ('veh', 'imu', '', 'a')]
    for a, b, lbl, col in edges:
        xa, ya = nodes[a][0], nodes[a][1] + 10
        xb, yb = nodes[b][0], nodes[b][1] - 10
        s.line(xa, ya, xb, yb, AC[col], 1.0, arrow=col)
        if lbl:
            s.text(xa + 6, (ya + yb) / 2 + 2, lbl, size=5.9, fill=C['muted'], anchor='start')
    s.text(430, 210, 'vehicle → sensor: static extrinsics from calibration', size=5.9, fill=C['ink'])
    s.text(430, 230, 'p_vehicle = T_vehicle_camera · p_camera', size=6.2, mono=True)
    s.text(430, 243, 'p_odom(t) = T_odom_vehicle(t) · p_vehicle', size=6.2, mono=True)
    return s.render()


# ---------------------------------------------------------------- 3.1 camera-radar target calibration
@fig('calib-target')
def _():
    s = Svg(560, 226, 'f31', 'Target-based camera-to-radar calibration with corner reflectors')
    s.text(170, 14, 'Corner reflectors with visual markers, seen by both sensors', size=7.2, weight=700)
    # car on the left, pointing right
    s.rect(14, 94, 64, 40, C['grey_bg'], C['ink'], 0.9, rx=8)
    s.circle(62, 112, 2.6, C['teal'], C['teal'])
    s.circle(77, 116, 2.6, C['red'], C['red'])
    s.text(46, 146, 'camera + radar', size=6, fill=C['muted'])
    targets = [(150, 60), (190, 160), (240, 100), (290, 40), (300, 180), (318, 112), (250, 140)]
    rng = np.random.default_rng(4)
    for i, (x, y) in enumerate(targets):
        s.path(f'M{x},{y - 7} L{x + 7},{y + 5} L{x - 7},{y + 5} Z', C['ink'], 0.9, fill=C['navy_bg'])
        s.rect(x - 3, y - 1, 6, 4, C['paper'], C['ink'], 0.5, rx=0)
        if i == 5:
            # residual of one target
            rx_, ry_ = x + 10, y - 12
            s.circle(rx_, ry_, 2.6, C['red'], C['red'])
            s.circle(x + 2, y - 2, 2.6, C['teal'], C['teal'])
            arrow(s, x + 3, y - 3, rx_ - 2, ry_ + 2, 'k', 0.9)
            s.text(rx_ + 6, ry_ - 2, 'residual e_i', size=6.2, anchor='start')
            s.text(rx_ + 6, ry_ + 7, 'radar point vs marker', size=5.8, fill=C['muted'], anchor='start')
            s.text(rx_ + 6, ry_ + 15, 'mapped by current T', size=5.8, fill=C['muted'], anchor='start')
        else:
            e = rng.normal(0, 2.4, 2)
            s.circle(x + 2 + e[0], y - 2 + e[1], 1.6, C['red'], C['red'])
    for x, y in targets:
        s.line(77, 116, x, y, C['line'], 0.4, dash='1 2')
    s.text(260, 214, 'spread targets over range and azimuth: a fit from one direction leaves yaw and offset correlated',
           size=6, fill=C['muted'])
    # right box: the optimisation
    s.rect(408, 26, 144, 170, C['navy_bg'], C['ink'], rx=5)
    s.text(480, 40, 'What is solved', size=7, weight=700)
    rows = ['unknown: T_radar_camera', '(yaw, x, y; height and', 'pitch measured separately:',
            'radar has little elevation)', '', 'for every target i:', 'camera: marker pose by PnP', '→ 3D point c_i',
            'radar: reflector at (r_i, θ_i)', '', 'minimise Σ ‖ e_i ‖²_Σ', 'e_i = radar_i − π(T · c_i)',
            'with Gauss–Newton / LM']
    s.lines(480, 54, rows, size=6.1, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 3.3 radar Doppler alignment
@fig('radar-align')
def _():
    ra = _load('radar_align')
    th, rr = ra.simulate()
    psi, sig = ra.estimate(th, rr)
    v = 15.0
    s = Svg(560, 228, 'f33', 'Radar yaw alignment from the Doppler of stationary targets')
    # left plot: rr / v versus measured azimuth
    X0, X1, Y0, Y1 = 40, 262, 30, 190

    def X(t):
        return X0 + (t + 60) / 120 * (X1 - X0)

    def Yl(u):
        return Y1 - (u + 1.05) / 0.6 * (Y1 - Y0)       # u from -1.05 to -0.45
    s.text((X0 + X1) / 2, 14, 'Range rate of stationary targets', size=7.2, weight=700)
    s.rect(X0, Y0, X1 - X0, Y1 - Y0, C['paper'], C['line'], 0.7, rx=0)
    for t in (-60, -30, 0, 30, 60):
        s.line(X(t), Y1, X(t), Y1 + 3, C['muted'], 0.7)
        s.text(X(t), Y1 + 11, f'{t}°', size=6, fill=C['muted'])
    for u in (-1.0, -0.8, -0.6):
        s.line(X0 - 3, Yl(u), X0, Yl(u), C['muted'], 0.7)
        s.text(X0 - 5, Yl(u) + 2, f'{u:.1f}', size=6, fill=C['muted'], anchor='end')
    s.text((X0 + X1) / 2, Y1 + 22, 'measured azimuth θ_m', size=6.3, fill=C['muted'])
    s.text(X0 - 30, Y0 - 5, 'ṙ / v_ego', size=6.3, fill=C['muted'], anchor='start')
    for t, r in list(zip(np.degrees(th), rr / v))[::3]:
        s.circle(X(t), Yl(r), 1.2, C['red_bg'], C['red'], 0.5)
    pa = 'M' + ' L'.join(f'{X(t):.1f},{Yl(-math.cos(math.radians(t))):.1f}' for t in range(-60, 61, 2))
    pb = 'M' + ' L'.join(f'{X(t):.1f},{Yl(-math.cos(math.radians(t) + psi)):.1f}' for t in range(-60, 61, 2))
    s.path(pa, C['muted'], 1.0, dash='3 2')
    s.path(pb, C['teal'], 1.4)
    s.text(X(0), Yl(-0.82), 'flat near 0°: almost no', size=6, fill=C['muted'])
    s.text(X(0), Yl(-0.82) + 8, 'information about ψ', size=6, fill=C['muted'])
    s.text(X(-58), Y0 + 10, 'dashed: expected for ψ = 0', size=6, fill=C['muted'], anchor='start')
    s.text(X(-58), Y0 + 19, 'teal: fit, −cos(θ_m + ψ)', size=6, fill=C['teal_d'], anchor='start')
    # right plot: residual against the psi = 0 model ~ psi * sin(theta)
    X0b, X1b = 318, 548

    def Xb(t):
        return X0b + (t + 60) / 120 * (X1b - X0b)

    def Yr(u):
        return (Y0 + Y1) / 2 - u / 0.05 * (Y1 - Y0) / 2     # residual range +-0.05
    s.text((X0b + X1b) / 2, 14, 'Residual against the ψ = 0 model', size=7.2, weight=700)
    s.rect(X0b, Y0, X1b - X0b, Y1 - Y0, C['paper'], C['line'], 0.7, rx=0)
    s.line(X0b, Yr(0), X1b, Yr(0), C['line'], 0.7)
    for t in (-60, -30, 0, 30, 60):
        s.line(Xb(t), Y1, Xb(t), Y1 + 3, C['muted'], 0.7)
        s.text(Xb(t), Y1 + 11, f'{t}°', size=6, fill=C['muted'])
    for u in (-0.04, 0, 0.04):
        s.text(X0b - 4, Yr(u) + 2, f'{u:+.2f}' if u else '0', size=6, fill=C['muted'], anchor='end')
    res = rr / v + np.cos(th)
    for t, r in list(zip(np.degrees(th), res))[::3]:
        s.circle(Xb(t), Yr(r), 1.2, C['red_bg'], C['red'], 0.5)
    pc = 'M' + ' L'.join(f'{Xb(t):.1f},{Yr(math.cos(math.radians(t)) - math.cos(math.radians(t) + psi)):.1f}' for t in range(-60, 61, 2))
    s.path(pc, C['teal'], 1.4)
    s.text((X0b + X1b) / 2, Y1 + 22, 'ṙ/v + cos θ_m  ≈  ψ · sin θ_m', size=6.3, fill=C['muted'])
    s.text(Xb(-56), Y0 + 10, f'fit: ψ = {math.degrees(psi):.2f}° ± {math.degrees(sig):.2f}° (true 2.00°)', size=6.1,
           fill=C['teal_d'], anchor='start')
    s.text(Xb(-56), Y0 + 19, '400 detections at 15 m/s, ±60°', size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 4.1 clock drift
@fig('clock-drift')
def _():
    s = Svg(560, 210, 'f41', 'Offset of a 20 ppm clock: free running, offset-only correction, and a disciplined servo')
    X0, X1, Y0, Y1 = 50, 400, 22, 180

    def X(t):
        return X0 + t * (X1 - X0)

    def Y(us):
        return Y1 - us / 22 * (Y1 - Y0)
    s.rect(X0, Y0, X1 - X0, Y1 - Y0, C['paper'], C['line'], 0.7, rx=0)
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        s.line(X(t), Y1, X(t), Y1 + 3, C['muted'], 0.7)
        s.text(X(t), Y1 + 11, f'{t:g} s', size=6, fill=C['muted'])
    for u in (0, 5, 10, 15, 20):
        s.line(X0 - 3, Y(u), X0, Y(u), C['muted'], 0.7)
        s.text(X0 - 5, Y(u) + 2, f'{u}', size=6, fill=C['muted'], anchor='end')
    s.text(18, (Y0 + Y1) / 2 - 6, 'offset', size=6.3, fill=C['muted'])
    s.text(18, (Y0 + Y1) / 2 + 3, '[µs]', size=6.3, fill=C['muted'])
    s.path(f'M{X(0)},{Y(0)} L{X(1)},{Y(20)}', C['red'], 1.4)
    saw = []
    for k in range(8):
        a, b = k * 0.125, (k + 1) * 0.125
        saw += [f'{X(a):.1f},{Y(0):.1f}', f'{X(b):.1f},{Y(2.5):.1f}']
    s.path('M' + ' L'.join(saw), C['amber'], 1.2)
    g = np.random.default_rng(1)
    pts = [f'{X(t):.1f},{Y(0.25 + 0.15 * g.standard_normal()):.1f}' for t in np.linspace(0, 1, 60)]
    s.path('M' + ' L'.join(pts), C['teal'], 1.2)
    # legend
    lx = 412
    s.line(lx, 40, lx + 16, 40, C['red'], 1.4)
    s.lines(lx + 20, 42, ['free running, +20 ppm', '20 µs per second,', '72 ms per hour'], size=6.1, anchor='start')
    s.line(lx, 92, lx + 16, 92, C['amber'], 1.2)
    s.lines(lx + 20, 94, ['offset stepped at every', 'Sync (125 ms): sawtooth', 'up to 2.5 µs'], size=6.1, anchor='start')
    s.line(lx, 144, lx + 16, 144, C['teal'], 1.2)
    s.lines(lx + 20, 146, ['servo also corrects the', 'rate: residual offset', 'is timestamp noise only'], size=6.1, anchor='start')
    s.text(225, 202, 'offset = how far apart two clocks are; drift = how fast that changes; jitter = noise on each reading',
           size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.4 PTP stepper
@fig('ptp')
def _():
    s = Svg(560, 262, 'f44', 'PTP delay request-response exchange, step by step', svg_id='ptp')
    s.raw('<style>#ptp [data-step]:not(.on){opacity:0}</style>')
    xm, xs = 120, 330
    yt, yb = 34, 236
    s.box(xm - 56, 8, 112, 20, 'Master (grandmaster)', [], kind='work', size=6.4, tsize=6.8)
    s.box(xs - 56, 8, 112, 20, 'Slave (radar ECU)', [], kind='bad', size=6.4, tsize=6.8)
    s.line(xm, yt, xm, yb, C['ink'], 1.0, arrow='k')
    s.line(xs, yt, xs, yb, C['ink'], 1.0, arrow='k')
    s.text(xm - 6, yb, 'time', size=6, fill=C['muted'], anchor='end')
    s.text(xs + 6, yb, 'time', size=6, fill=C['muted'], anchor='start')

    def msg(y1, y2, left_to_right, label, steps, col='t', ta=None, tb=None):
        s.g(step=steps)
        if left_to_right:
            s.line(xm, y1, xs - 2, y2, AC[col], 1.2, arrow=col)
        else:
            s.line(xs, y1, xm + 2, y2, AC[col], 1.2, arrow=col)
        s.text((xm + xs) / 2, (y1 + y2) / 2 - 4, label, size=6.6, weight=700, fill=AC[col])
        if ta:
            s.text(xm - 6, y1 + 3 if left_to_right else y2 + 3, ta, size=6.3, anchor='end', mono=True)
        if tb:
            s.text(xs + 6, y2 + 3 if left_to_right else y1 + 3, tb, size=6.3, anchor='start', mono=True)
        s.end()
    msg(50, 70, True, 'Sync', '1 2 3 4 5', ta='t1 = 0.0 µs', tb='t2 = 250.6 µs')
    msg(84, 104, True, 'Follow_Up (carries t1)', '2 3 4 5', col='a')
    msg(130, 150, False, 'Delay_Req', '3 4 5', col='r', tb='t3 = 1000.0 µs', ta='t4 = 750.6 µs')
    msg(162, 182, True, 'Delay_Resp (carries t4)', '4 5', col='a')
    s.g(step='1 2 3 4 5')
    s.text(xs + 6, 46, 'slave clock', size=5.8, fill=C['muted'], anchor='start')
    s.text(xm - 6, 46, 'master clock', size=5.8, fill=C['muted'], anchor='end')
    s.end()
    s.g(step='5')
    s.rect(392, 60, 160, 116, C['teal_bg'], C['teal'], rx=5)
    s.text(472, 74, 'Slave computes', size=7, weight=700, fill=C['teal_d'])
    s.lines(472, 90, ['t2 − t1 = delay + offset', '= 250.6 µs', 't4 − t3 = delay − offset', '= −249.4 µs', '',
                      'offset = (250.6 + 249.4)/2', '= 250.0 µs (slave ahead)', 'delay = (250.6 − 249.4)/2', '= 0.6 µs'],
            size=6.2, fill=C['ink'])
    s.end()
    s.g(step='1')
    s.box(392, 60, 160, 54, None, ['Sync leaves at t1 (stamped', 'by the master PHY/MAC) and', 'arrives at t2 (slave hardware)'], kind='idle', size=6.2)
    s.end()
    s.g(step='2')
    s.box(392, 60, 160, 54, None, ['two-step clock: the exact t1', 'is only known after sending,', 'so it follows in Follow_Up'], kind='idle', size=6.2)
    s.end()
    s.g(step='3')
    s.box(392, 60, 160, 54, None, ['slave sends Delay_Req at t3', '(own clock); the master', 'stamps its arrival t4'], kind='idle', size=6.2)
    s.end()
    s.g(step='4')
    s.box(392, 60, 160, 54, None, ['the master returns t4; the', 'slave now has four stamps', 'from two clocks'], kind='idle', size=6.2)
    s.end()
    s.text(225, 254, 'assumes the path is symmetric: any asymmetry a appears as an offset error of a/2', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.3 timeline
@fig('timeline')
def _():
    s = Svg(560, 214, 'f53', 'Camera and radar measurements of the pedestrian on one time axis')
    tl = Timeline(s, ['Camera sensor', 'ISP + detector', 'Radar', 'Fusion'], x0=92, y0=24, lane_h=24, gap=12,
                  t0=85, t1=165, x1=548)
    tl.seg(0, 96, 104, 'expose', 'run', size=6)
    tl.seg(0, 104, 111, 'readout', 'idle', size=6)
    tl.seg(1, 97, 113, 'ISP (line-based)', 'idle', size=6)
    tl.seg(1, 113, 118, 'queue', 'wait', size=5.6)
    tl.seg(1, 118, 142, 'detector DNN', 'work', size=6)
    tl.seg(1, 142, 148, 'NMS', 'work', size=5.6)
    tl.seg(2, 102, 122, 'chirp frame', 'run', size=6)
    tl.seg(2, 122, 140, 'FFT, CFAR, angle', 'work', size=6)
    tl.seg(2, 140, 142, '', 'wait')
    tl.seg(3, 142, 150, 'wait for camera', 'wait', size=5.8)
    tl.seg(3, 150, 154, 'fuse', 'ok', size=5.4)
    tl.mark(0, 100, 't_meas cam = 100', C['teal'])
    tl.mark(2, 112, 't_meas radar = 112', C['red'], above=False)
    tl.arrow(1, 148, 3, 150, 't')
    tl.arrow(2, 141, 3, 142, 'r')
    s.text(tl.x(150) + 5, tl.y(3) - 5, 'arrives 150', size=6.2, fill=C['teal_d'], anchor='start')
    s.text(tl.x(141) - 4, tl.y(3) - 5, 'arrives 142', size=6.2, fill=C['red'], anchor='end')
    tl.axis([90, 100, 110, 120, 130, 140, 150, 160], ' ms')
    s.text(320, 206, 'the radar measured 12 ms later but arrives 8 ms earlier: latency 30 ms vs 50 ms, so data arrive out of order',
           size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.4 OOSM stepper
@fig('oosm')
def _():
    s = Svg(560, 232, 'f54', 'Handling an out-of-sequence camera measurement, step by step', svg_id='oosm')
    s.raw('<style>#oosm [data-step]:not(.on){opacity:0}</style>')
    X0, X1 = 80, 540

    def X(t):
        return X0 + (t - 50) / 110 * (X1 - X0)
    ym, ya = 50, 128
    s.text(X0 - 8, ym + 3, 'measured', size=6.6, weight=700, anchor='end')
    s.text(X0 - 8, ya + 3, 'arrives', size=6.6, weight=700, anchor='end')
    s.line(X0, ym, X1, ym, C['muted'], 0.8, arrow='a')
    s.line(X0, ya, X1, ya, C['muted'], 0.8, arrow='a')
    for t in range(60, 161, 20):
        s.text(X(t), ym - 8, f'{t}', size=5.8, fill=C['muted'])
        s.text(X(t), ya + 12, f'{t}', size=5.8, fill=C['muted'])
    ev = [(62, 92, 'R'), (67, 117, 'C'), (100, 150, 'C'), (112, 142, 'R')]
    for tm, tarr, k in ev:
        col = C['red'] if k == 'R' else C['teal']
        s.line(X(tm), ym + 3, X(tarr), ya - 3, col, 0.8, dash='2 2')
        if k == 'R':
            s.rect(X(tm) - 3, ym - 3, 6, 6, col, col, rx=0)
            s.rect(X(tarr) - 3, ya - 3, 6, 6, col, col, rx=0)
        else:
            s.circle(X(tm), ym, 3.2, col, col)
            s.circle(X(tarr), ya, 3.2, col, col)
    s.text(X(100), ym - 18, 'camera @100', size=6, fill=C['teal_d'])
    s.text(X(112) + 4, ym - 18, 'radar @112', size=6, fill=C['red'], anchor='start')
    # step 1: the problem
    s.g(step='1')
    s.box(80, 150, 460, 66, 'The problem', ['At 142 ms the filter processes the radar detection and moves the track to t = 112.',
                                             'At 150 ms the camera detection of t = 100 arrives: it is older than the state.',
                                             'A filter cannot predict backwards; applying it as if taken at 112 ms, in a 20°/s turn, puts the pedestrian 0.14 m to the side.'],
          kind='bad', size=6.3, align='start')
    s.end()
    # step 2: fixed lag
    s.g(step='2')
    s.line(X(110), ym - 26, X(110), ya + 16, C['amber'], 1.4, dash='4 2')
    s.text(X(110) - 4, ym - 28, 'process up to now − 40 ms', size=6.2, fill=C['amber_d'], anchor='end')
    s.box(80, 150, 460, 66, 'Option A · fixed-lag buffer', ['Sort arrivals in a buffer and only process measurements older than now − L (L ≥ worst latency).',
                                                           'At 150 ms: camera @100 is processed; radar @112 waits for the next cycle.',
                                                           'Exact and simple, but every output is at least L old and must be extrapolated further.'],
          kind='wait', size=6.3, align='start')
    s.end()
    # step 3: rewind and replay
    s.g(step='3')
    for t in (62, 67, 112):
        s.circle(X(t), ym + 26, 3.4, C['paper'], C['ink'], 1.0)
    s.circle(X(100), ym + 26, 3.4, C['green_bg'], C['green'], 1.2)
    s.text(X(67), ym + 38, 'restore x(67)', size=6, fill=C['ink'])
    s.text(X(100) - 6, ym + 38, 'update @100', size=6, fill=C['green_d'], anchor='end')
    s.text(X(112) + 6, ym + 38, 're-apply @112', size=6, fill=C['ink'], anchor='start')
    s.path(f'M{X(112)},{ym + 22} C{X(100)},{ym + 8} {X(80)},{ym + 8} {X(67) + 4},{ym + 22}', C['ink'], 0.9, arrow='k')
    s.box(80, 150, 460, 66, 'Option B · rewind and replay', ['Keep a short history of filter states. When a late measurement arrives, restore the last state',
                                                            'before it, apply it, then re-apply every newer measurement in time order.',
                                                            'Low latency and exact; costs memory for the history and CPU for bursts of replays.'],
          kind='run', size=6.3, align='start')
    s.end()
    # step 4: drop or OOSM update
    s.g(step='4')
    s.box(80, 150, 460, 66, 'Option C · discard, or a direct OOSM update', ['Measurements older than the history window are dropped (and counted: a rising rate is a fault).',
                                                                            'OOSM algorithms (e.g. Bar-Shalom’s one-step retrodiction) update the current state directly',
                                                                            'with the old measurement using the cross-covariance of the two times: no history, approximate.'],
          kind='idle', size=6.3, align='start')
    s.end()
    return s.render()


# ---------------------------------------------------------------- 6.4 misalignment budget (drawn by the page script)
@fig('misalign')
def _():
    s = Svg(560, 236, 'f64', 'Interactive: how calibration and timestamp errors move the camera detection relative to the radar',
            svg_id='mis')
    s.raw('<g id="mis-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 7.1 fusion levels
@fig('levels')
def _():
    s = Svg(560, 268, 'f71', 'Early, feature-level and object-level fusion: where the information is combined')
    rows = [('Early (raw / low-level)', 'raw data', [('one network on raw data', 'run', 160)], 'objects'),
            ('Feature-level (mid)', 'features', [('per-sensor encoder', 'idle', 80), ('fuse in BEV', 'run', 72)], 'objects'),
            ('Detection-level (central tracking)', 'detections', [('per-sensor detector', 'idle', 80), ('one tracker', 'run', 72)], 'tracks'),
            ('Object-level (late, track-to-track)', 'tracks', [('per-sensor tracker', 'idle', 80), ('track fusion', 'run', 72)], 'tracks')]
    for i, (name, what, blocks, out) in enumerate(rows):
        y = 18 + i * 62
        s.text(10, y + 4, name, size=7, weight=700, anchor='start')
        s.box(10, y + 10, 52, 18, 'camera', [], kind='work', size=6, tsize=6.2)
        s.box(10, y + 32, 52, 18, 'radar', [], kind='bad', size=6, tsize=6.2)
        if len(blocks) == 1:
            t, k, w = blocks[0]
            s.box(96, y + 10, w, 40, t, ['pixels + radar cube or points'], kind=k, size=5.8, tsize=6.4)
            arrow(s, 63, y + 19, 94, y + 24, 'a')
            arrow(s, 63, y + 41, 94, y + 36, 'a')
            s.text(80, y + 56, 'fused here', size=5.8, fill=C['teal_d'])
            end = 96 + w
        else:
            (t1, k1, w1), (t2, k2, w2) = blocks
            s.box(80, y + 10, w1, 18, t1, [], kind=k1, size=5.6, tsize=5.9)
            s.box(80, y + 32, w1, 18, t1, [], kind=k1, size=5.6, tsize=5.9)
            arrow(s, 63, y + 19, 78, y + 19)
            arrow(s, 63, y + 41, 78, y + 41)
            s.box(184, y + 10, w2, 40, t2, [], kind=k2, size=5.8, tsize=6.4)
            arrow(s, 81 + w1, y + 19, 182, y + 25, 't')
            arrow(s, 81 + w1, y + 41, 182, y + 35, 't')
            s.text(170, y + 60, what + ' cross here', size=5.8, fill=C['teal_d'])
            end = 184 + w2
        arrow(s, end + 1, y + 30, 270, y + 30, 'g')
        s.text(274, y + 33, out, size=6.2, fill=C['green_d'], anchor='start')
    # properties column
    s.line(312, 10, 312, 262, C['line'], 0.8, dash='3 3')
    s.text(432, 14, 'What changes from top to bottom', size=7.2, weight=700)
    props = [('Information kept', 'all of it', 'abstracted, little'),
             ('Bandwidth to the fusion', 'Gbit/s', 'kbit/s'),
             ('Calibration and sync needed', 'µs, sub-pixel', 'ms, decimetres'),
             ('Learned vs modelled', 'learned end to end', 'explicit models, R and Q'),
             ('Sensor supplier boundary', 'raw interfaces', 'object lists'),
             ('Explaining a failure', 'hard', 'per-sensor evidence'),
             ('Typical owner', 'one perception team', 'sensor suppliers + OEM')]
    y = 34
    s.text(388, y, 'early', size=6.2, weight=700, fill=C['teal_d'])
    s.text(500, y, 'object-level', size=6.2, weight=700, fill=C['teal_d'])
    for i, (p, a, b) in enumerate(props):
        yy = y + 18 + i * 26
        s.text(322, yy, p, size=6.2, weight=700, anchor='start')
        s.text(388, yy + 10, a, size=6, fill=C['muted'])
        s.text(500, yy + 10, b, size=6, fill=C['muted'])
        if a:
            arrow(s, 426, yy + 7, 460, yy + 7, 'a', 0.7)
    s.text(432, 240, 'Production stacks mix levels: learned camera', size=6, fill=C['muted'])
    s.text(432, 249, 'BEV features, radar detections, one tracker.', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.3 Kalman stepper (drawn by the page script)
@fig('kf')
def _():
    s = Svg(560, 318, 'f83', 'Interactive: camera and radar updates of an extended Kalman filter, with covariance ellipses',
            svg_id='kf')
    s.raw('<g id="kf-dyn"></g>')
    return s.render()


@fig('kf-sim-js')
def _():
    return (HERE / 'experiments' / 'kf_sim.js').read_text(encoding='utf-8')


# ---------------------------------------------------------------- 8.5 banana: EKF vs UT vs Monte Carlo
@fig('banana')
def _():
    bn = _load('banana')
    s = Svg(560, 206, 'f85', 'Polar measurement converted to Cartesian: Monte Carlo, EKF linearisation and unscented transform')
    panels = [(10, 2.0, 0.02), (290, 15.0, 0.18)]
    for px0, sig_deg, _ in panels:
        c = bn.compute(sig_deg)
        pts = c['pts']
        W, H = 260, 120
        (mm, mP), (em, eP), (um, uP) = c['mc'], c['ekf'], c['ut']
        half = 3.2 * math.sqrt(mP[1, 1])
        sc = W / (2 * half)
        # vertical extent in metres for the panel at the same scale
        hy = H / sc
        top = 20.0 + 0.35 * hy

        def scr(x, y, px0=px0, sc=sc, top=top):
            return px0 + W / 2 + y * sc * -1, 34 + (top - x) * sc
        s.rect(px0, 34, W, H, C['paper'], C['line'], 0.7, rx=3)
        s.text(px0 + W / 2, 14, f'σ_θ = {sig_deg:g}°, σ_r = 0.3 m at 20 m', size=7.2, weight=700)
        s.text(px0 + W / 2, 26, f'1 m = {sc:.0f} px · the sensor is {20:.0f} m below the panel', size=6, fill=C['muted'])
        g = np.random.default_rng(0)
        idx = g.choice(len(pts), 400, replace=False)
        for x, y in pts[idx]:
            X, Y = scr(x, y)
            if px0 < X < px0 + W and 34 < Y < 34 + H:
                s.raw(f'<circle cx="{X:.0f}" cy="{Y:.0f}" r="0.9" fill="{C["line"]}"/>')
        s.raw(f'<clipPath id="f85-c{px0}"><rect x="{px0}" y="34" width="{W}" height="{H}"/></clipPath><g clip-path="url(#f85-c{px0})">')
        s.path(ellipse_path(mm, mP, scr, 2), C['ink'], 1.3, dash='3 2')
        s.path(ellipse_path(em, eP, scr, 2), C['red'], 1.3)
        s.path(ellipse_path(um, uP, scr, 2), C['teal'], 1.3)
        for y_ in c['sigma_pts']:
            X, Y = scr(*y_)
            s.circle(X, Y, 2.2, C['teal_bg'], C['teal'], 1.0)
        X, Y = scr(*em)
        cross(s, X, Y, C['red'], 3)
        X, Y = scr(*mm)
        cross(s, X, Y, C['ink'], 3)
        s.raw('</g>')
        ne = bn.nees(pts, em, eP)
        nu = bn.nees(pts, um, uP)
        s.text(px0 + 6, 34 + H + 12, f'EKF mean off by {em[0] - mm[0]:.2f} m, NEES {ne:.1f} (2 = consistent)', size=6.1,
               fill=C['red'], anchor='start')
        s.text(px0 + 6, 34 + H + 22, f'UT mean off by {abs(um[0] - mm[0]):.2f} m, NEES {nu:.1f}', size=6.1, fill=C['teal_d'], anchor='start')
    s.text(280, 200, 'grey: samples · dashed: their true 2σ ellipse · red: EKF (linearised) · teal: unscented transform and its 5 sigma points',
           size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.3 association
@fig('assoc')
def _():
    asc = _load('assoc')
    tracks, meas, d2, best, beta = asc.scenario()
    s = Svg(560, 236, 'f93', 'Gating and assignment of two tracks and three detections: GNN versus JPDA')
    x0, y0, W, H = 10, 22, 220, 200
    s.rect(x0, y0, W, H, C['paper'], C['line'], 0.7, rx=3)
    s.text(x0 + W / 2, 14, 'Bird’s-eye view (x up, y left), 99 % gates', size=7.2, weight=700)
    sc = 40.0
    cxw, cyw = 20.7, 1.1       # world point at the panel centre

    def scr(x, y):
        return x0 + W / 2 - (y - cyw) * sc, y0 + H / 2 - (x - cxw) * sc
    cols = {'T1': C['teal'], 'T2': C['violet']}
    s.raw(f'<clipPath id="f93-c"><rect x="{x0}" y="{y0}" width="{W}" height="{H}"/></clipPath>')
    for t, (x, S) in tracks.items():
        s.raw('<g clip-path="url(#f93-c)">')
        s.path(ellipse_path(x, S, scr, math.sqrt(asc.GATE)), cols[t], 1.1, fill='none', dash='4 2')
        s.raw('</g>')
        X, Y = scr(*x)
        s.circle(X, Y, 3.4, cols[t], cols[t])
        s.text(X + (6 if t == 'T1' else -6), Y + 3, t, size=6.8, weight=700, fill=cols[t], anchor='start' if t == 'T1' else 'end')
    for m, z in meas.items():
        X, Y = scr(*z)
        cross(s, X, Y, C['red'], 3.2, 1.4)
        s.text(X + 5, Y - 4, m, size=6.6, weight=700, fill=C['red'], anchor='start')
    # GNN lines
    for t, m in best[1].items():
        if m:
            a, b = scr(*tracks[t][0]), scr(*meas[m])
            s.line(a[0], a[1], b[0], b[1], cols[t], 1.4)
    s.text(x0 + 8, y0 + H - 8, 'z3: outside both gates → new tentative track', size=6, fill=C['muted'], anchor='start')
    # table of d2
    tx = 256
    s.text(tx + 140, 14, 'Squared Mahalanobis distance d² (gate 9.21)', size=7.2, weight=700)
    hdr = ['', 'z1', 'z2', 'z3']
    for j, h in enumerate(hdr):
        s.text(tx + 40 + j * 54, 34, h, size=6.8, weight=700, fill=C['red'] if h else C['ink'])
    for i, t in enumerate(tracks):
        y = 50 + i * 16
        s.text(tx + 40, y, t, size=6.8, weight=700, fill=cols[t])
        for j, m in enumerate(meas):
            v = d2[t, m]
            chosen = best[1].get(t) == m
            s.text(tx + 94 + j * 54, y, f'{v:.2f}' + ('' if v <= asc.GATE else ' ✕'), size=6.6,
                   weight=700 if chosen else 400, fill=C['ink'] if v <= asc.GATE else C['muted'])
    s.text(tx + 150, 92, f'GNN: T1←z1, T2←z2, total {best[0]:.2f}; the swap costs '
           f'{d2["T1", "z2"] + d2["T2", "z1"]:.2f}', size=6.3, fill=C['ink'])
    # JPDA bars
    s.text(tx + 140, 116, 'JPDA association probabilities β', size=7.2, weight=700)
    for i, t in enumerate(tracks):
        y = 130 + i * 40
        s.text(tx + 20, y + 14, t, size=6.8, weight=700, fill=cols[t])
        xx = tx + 40
        for m in list(meas) + [None]:
            b = beta[t, m]
            if b < 0.03:
                continue
            w = b * 240
            s.rect(xx, y + 4, w, 16, C['teal_bg'] if t == 'T1' else C['violet_bg'], cols[t], 0.7, rx=2)
            lbl = (m or 'none') + f' {b:.2f}'
            if w > 40:
                s.text(xx + w / 2, y + 15, lbl, size=6.2)
            else:
                s.text(xx + w / 2, y + 30, lbl, size=5.8, fill=C['muted'])
            xx += w
    s.text(tx + 150, 210, 'not shown: β(no detection) ≤ 0.01 for both tracks', size=6, fill=C['muted'])
    s.text(tx + 150, 222, 'JPDA updates T1 with 0.86·z1 + 0.13·z2 (and inflates P); GNN commits to one answer',
           size=6.2, fill=C['muted'])
    return s.render()
