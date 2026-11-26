"""Figures for ch/automotive-sensors.html (inline SVG). Run through tools/write/assemble.py.

Numbers drawn here come from experiments/ (sensor_numbers.py, fmcw_sim.py -> detections.json and rd_map.png,
lidar_points.py -> lidar_points.json). The three interactive figures (FMCW explorer, angle resolution, dead
reckoning) are SVG frames with an empty dynamic group that interactive.js fills.
"""
import base64
import json
import math
from pathlib import Path

import numpy as np

from svglib import Svg, C

HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments'
FIGS = {}
AC = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}
deg = math.pi / 180


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash)


def label(s, x, y, t, size=6.2, fill=C['muted'], anchor='middle', weight=400, mono=False, italic=False):
    s.text(x, y, t, size=size, fill=fill, anchor=anchor, weight=weight, mono=mono, italic=italic)


# ---------------------------------------------------------------- 1.1 wavelengths and particle sizes
@fig('spectrum')
def _():
    s = Svg(560, 236, 'f11', 'Wavelengths of automotive sensors compared with the sizes of fog droplets, rain and snow')
    x0, x1 = 70, 548

    def X(lam):
        return x0 + (math.log10(lam) + 7) / 7 * (x1 - x0)

    # axis
    ya = 206
    s.line(x0, ya, x1, ya, C['muted'], 0.8)
    for e in range(-7, 1):
        x = X(10 ** e)
        s.line(x, ya - 3, x, ya + 3, C['muted'], 0.7)
        lab = {-7: '100 nm', -6: '1 µm', -5: '10 µm', -4: '100 µm', -3: '1 mm', -2: '1 cm', -1: '10 cm', 0: '1 m'}[e]
        label(s, x, ya + 12, lab, size=6.4)
        if e < 0:
            for k in range(2, 10):
                xx = X(k * 10 ** e)
                s.line(xx, ya - 1.5, xx, ya + 1.5, C['line'], 0.5)
    label(s, (x0 + x1) / 2, ya + 24, 'wavelength (log scale)', size=6.6, fill=C['ink'])

    # row titles
    rows = [(30, 'Light and radio'), (30 + 58, 'Sound in air'), (30 + 104, 'What is in the air')]
    for i, (y, t) in enumerate(rows):
        label(s, x0 - 6, y + 12, t, size=6.6, fill=C['ink'], anchor='end', weight=700)
        if i < 2:
            s.line(x0, y + 30, x1, y + 30, C['line'], 0.5, dash='2 3')

    def band(a, b, y, h, kind, t1, t2=None, tx=None):
        fill, stroke, tc = {'t': (C['teal_bg'], C['teal'], C['teal_d']), 'r': (C['red_bg'], C['red'], C['red']),
                            'v': (C['violet_bg'], C['violet'], C['violet']), 'm': (C['amber_bg'], C['amber'], C['amber_d']),
                            'k': (C['navy_bg'], C['ink'], C['ink']), 'g': (C['grey_bg'], C['muted'], C['muted'])}[kind]
        xa, xb = X(a), X(b)
        w = max(xb - xa, 3)
        s.rect(xa, y, w, h, fill, stroke, rx=2)
        cx = tx if tx is not None else xa + w / 2
        label(s, cx, y - 9 if t2 else y - 3, t1, size=6.3, fill=tc, weight=700)
        if t2:
            label(s, cx, y - 2, t2, size=5.8, fill=C['muted'])

    y = 30 + 14
    band(0.4e-6, 0.7e-6, y, 12, 't', 'camera', '0.4–0.7 µm', tx=X(0.53e-6) - 10)
    band(0.9e-6, 0.95e-6, y, 12, 'k', 'lidar', '905 nm', tx=X(0.93e-6) + 10)
    s.rect(X(1.55e-6) - 1.5, y, 3, 12, C['navy_bg'], C['ink'], rx=1)
    label(s, X(1.55e-6) + 14, y + 8, '1550 nm', size=5.8)
    band(8e-6, 14e-6, y, 12, 'v', 'thermal camera', '8–14 µm')
    band(3.8e-3, 4.0e-3, y, 12, 'r', 'radar 77 GHz', '3.9 mm', tx=X(3.9e-3) - 6)
    s.rect(X(12.5e-3) - 1.5, y, 3, 12, C['red_bg'], C['red'], rx=1)
    label(s, X(12.5e-3) + 4, y + 21, '24 GHz (older)', size=5.6)
    band(0.19, 0.255, y, 12, 'g', 'GNSS', '19–25 cm')
    y2 = 30 + 58 + 14
    band(5.9e-3, 8.6e-3, y2, 12, 'm', 'ultrasonic 40–58 kHz', '6–9 mm', tx=X(7e-3))
    label(s, X(0.5e-6) + 8, y2 + 9, 'sound: a pressure wave at 343 m/s, not light', size=6, fill=C['muted'], anchor='start')
    y3 = 30 + 104 + 14
    band(1e-6, 20e-6, y3, 10, 'g', 'fog and haze droplets', '1–20 µm')
    band(0.5e-3, 5e-3, y3, 10, 'k', 'rain drops', '0.5–5 mm', tx=X(1.2e-3) - 14)
    band(2e-3, 15e-3, y3 + 26, 8, 'g', '', None)
    label(s, X(5.5e-3), y3 + 44, 'snowflakes 2–15 mm', size=6, fill=C['muted'])
    band(0.1e-6, 10e-6, y3 + 26, 8, 'm', '', None)
    label(s, X(1e-6), y3 + 44, 'dust, smoke, exhaust 0.1–10 µm', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 1.3 coverage of an L2+ sensor set
@fig('coverage')
def _():
    s = Svg(560, 372, 'f12', 'Top view of a typical L2+ sensor set: fields of view and ranges on a square-root scale')
    cx, cy = 205, 214
    k = 170 / math.sqrt(250)

    def P(r, th, ox=0, oy=0):          # th from forward, positive to the left
        rr = k * math.sqrt(r)
        return cx + ox - rr * math.sin(th * deg), cy + oy - rr * math.cos(th * deg)

    def wedge(r, a, b, fill, stroke, op=0.16, dash=None, ox=0, oy=0, sw=0.8, r0=0.0):
        pts = []
        n = 40
        for i in range(n + 1):
            th = a + (b - a) * i / n
            pts.append(P(r, th, ox, oy))
        if r0 > 0:
            inner = [P(r0, a + (b - a) * i / n, ox, oy) for i in range(n, -1, -1)]
        else:
            inner = [(cx + ox, cy + oy)]
        d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in inner + pts) + ' Z'
        da = f' stroke-dasharray="{dash}"' if dash else ''
        s.raw(f'<path d="{d}" fill="{fill}" fill-opacity="{op}" stroke="none"/>')
        arc = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        s.raw(f'<path d="{arc}" fill="none" stroke="{stroke}" stroke-width="{sw}"{da}/>')

    # rings
    for r in (5, 20, 50, 100, 200):
        rr = k * math.sqrt(r)
        s.raw(f'<circle cx="{cx}" cy="{cy}" r="{rr:.1f}" fill="none" stroke="{C["line"]}" stroke-width="0.6" stroke-dasharray="2 3"/>')
        label(s, cx + rr * math.sin(28 * deg) + 2, cy - rr * math.cos(28 * deg) - 2, f'{r} m', size=5.6, anchor='start')
    # corner radars, rear first so front sensors are drawn on top
    for b in (135, -135, 45, -45):
        oy = -9 if abs(b) == 45 else 9
        ox = -5 if b > 0 else 5
        wedge(90, b - 75, b + 75, C['red'], C['red'], op=0.07, ox=ox, oy=oy, sw=0.6)
    # front radar: wide near beam and narrow far beam
    wedge(70, -60, 60, C['red'], C['red'], op=0.08, oy=-12, sw=0.6)
    wedge(250, -9, 9, C['red'], C['red'], op=0.18, oy=-12)
    # front camera
    wedge(150, -60, 60, C['teal'], C['teal'], op=0.12, oy=-6, sw=0.9)
    # lidar, optional
    wedge(200, -60, 60, 'none', C['ink'], op=0, oy=-8, dash='4 3', sw=0.8)
    # fisheye
    for b, ox, oy in ((0, 0, -12), (180, 0, 12), (90, -6, -2), (-90, 6, -2)):
        wedge(15, b - 95, b + 95, C['violet'], C['violet'], op=0.10, ox=ox, oy=oy, sw=0.6)
    # ultrasonic
    wedge(5, -80, 80, C['amber'], C['amber'], op=0.35, oy=-12, sw=0.7)
    wedge(5, 100, 260, C['amber'], C['amber'], op=0.35, oy=12, sw=0.7)
    # car
    s.rect(cx - 5, cy - 12, 10, 24, C['paper'], C['ink'], sw=1.0, rx=3)
    s.rect(cx - 3.5, cy - 7, 7, 4, C['navy_bg'], C['ink'], sw=0.5, rx=1)
    label(s, cx + 44, cy - 178, 'forward', size=6.4, fill=C['ink'], anchor='start')
    arrow(s, cx + 38, cy - 168, cx + 38, cy - 190, 'k')

    # legend
    lx, ly = 400, 34
    items = [
        ('t', 0.25, 'Front camera', '1 × 8 MP, 120°, objects to ~150 m'),
        ('r', 0.35, 'Front radar', '±9° to 250 m, ±60° to 70 m'),
        ('r', 0.15, 'Corner radars', '4 × 150°, ~90 m, at ±45° and ±135°'),
        ('v', 0.2, 'Surround fisheye', '4 × 190°, useful to ~15 m'),
        ('m', 0.5, 'Ultrasonic', '12 sensors in the bumpers, 0.2–5 m'),
        ('k', 0.0, 'Lidar (optional)', '120° × 25°, 200 m at 10 % reflectivity'),
    ]
    colmap = {'t': C['teal'], 'r': C['red'], 'v': C['violet'], 'm': C['amber'], 'k': C['ink']}
    for i, (kk, op, t1, t2) in enumerate(items):
        y = ly + i * 34
        col = colmap[kk]
        da = ' stroke-dasharray="4 3"' if kk == 'k' else ''
        s.raw(f'<rect x="{lx}" y="{y}" width="14" height="10" rx="2" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-width="0.8"{da}/>')
        label(s, lx + 20, y + 5, t1, size=7, fill=C['ink'], anchor='start', weight=700)
        label(s, lx + 20, y + 14, t2, size=6.0, anchor='start')
    label(s, lx, ly + 6 * 34 + 8, 'Radius drawn as √range, so that', size=6.0, anchor='start')
    label(s, lx, ly + 6 * 34 + 17, 'parking range and highway range', size=6.0, anchor='start')
    label(s, lx, ly + 6 * 34 + 26, 'fit in one picture.', size=6.0, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2.5 reflected sunlight versus thermal emission
@fig('planck')
def _():
    s = Svg(560, 236, 'f21', 'Spectral radiance of reflected sunlight and of thermal emission from a 300 K surface')
    h, cc, kb = 6.62607015e-34, 299792458.0, 1.380649e-23

    def B(lam, T):
        return 2 * h * cc ** 2 / lam ** 5 / (np.exp(h * cc / (lam * kb * T)) - 1)

    lam = np.logspace(math.log10(0.3e-6), math.log10(20e-6), 300)
    omega_sun = 6.8e-5
    sun = 0.2 * B(lam, 5772) * omega_sun / math.pi * 1e-6          # W/(m2 sr um), road albedo 0.2
    body = 0.97 * B(lam, 306) * 1e-6
    road = 0.95 * B(lam, 290) * 1e-6
    x0, x1, y0, y1 = 64, 470, 18, 188
    lx0, lx1 = math.log10(0.3e-6), math.log10(20e-6)
    ly0, ly1 = -3, 3

    def X(l):
        return x0 + (math.log10(l) - lx0) / (lx1 - lx0) * (x1 - x0)

    def Y(v):
        v = max(v, 10 ** ly0)
        return y1 - (math.log10(v) - ly0) / (ly1 - ly0) * (y1 - y0)

    # bands
    for a, b, col, t in [(0.4e-6, 0.7e-6, C['teal_bg'], 'visible'), (8e-6, 14e-6, C['violet_bg'], 'LWIR camera 8–14 µm')]:
        s.rect(X(a), y0, X(b) - X(a), y1 - y0, col, 'none', rx=0)
        label(s, (X(a) + X(b)) / 2, y0 + 8, t, size=6, fill=C['ink'])
    for l, t in [(0.905e-6, '905'), (1.55e-6, '1550 nm')]:
        s.line(X(l), y0 + 12, X(l), y1, C['ink'], 0.6, dash='2 2')
        label(s, X(l) + 2, y0 + 18, t, size=5.6, anchor='start')
    # glass transmission
    s.line(X(0.3e-6), y1 + 14, X(2.7e-6), y1 + 14, C['green'], 2.0)
    label(s, X(0.3e-6), y1 + 23, 'windscreen glass transmits ≈ 0.3–2.7 µm, opaque in the LWIR', size=6, fill=C['green_d'], anchor='start')
    # axes
    s.line(x0, y1, x1, y1, C['muted'], 0.8)
    s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for l, t in [(0.3e-6, '0.3'), (0.5e-6, '0.5'), (1e-6, '1'), (2e-6, '2'), (5e-6, '5'), (10e-6, '10'), (20e-6, '20 µm')]:
        s.line(X(l), y1, X(l), y1 + 3, C['muted'], 0.7)
        label(s, X(l), y1 + 10, t, size=6)
    for e in range(ly0, ly1 + 1):
        s.line(x0 - 3, Y(10 ** e), x0, Y(10 ** e), C['muted'], 0.7)
        label(s, x0 - 5, Y(10 ** e) + 2, f'10{"⁻" if e < 0 else ""}{"⁰¹²³"[abs(e)]}', size=6, anchor='end')
    s.raw(f'<text x="14" y="{(y0 + y1) / 2}" transform="rotate(-90 14 {(y0 + y1) / 2})" text-anchor="middle" '
          f'font-family="Inter, system-ui, sans-serif" font-size="6.2" fill="{C["muted"]}">radiance W/(m² sr µm)</text>')

    def curve(vals, col, dash=None, sw=1.4):
        d = 'M' + ' L'.join(f'{X(l):.1f},{Y(v):.1f}' for l, v in zip(lam, vals) if v > 10 ** ly0)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        s.raw(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}"{da}/>')

    curve(sun, C['amber'])
    curve(body, C['red'])
    curve(road, C['red'], dash='3 2', sw=1.0)
    # crossover
    i = int(np.argmin(np.abs(np.log(sun[lam > 2e-6]) - np.log(road[lam > 2e-6]))))
    lc = lam[lam > 2e-6][i]
    s.circle(X(lc), Y(float(road[lam > 2e-6][i])), 2.4, C['paper'], C['ink'], 1.0)
    # labels
    lx = x1 + 8
    label(s, lx, 40, 'Daylight reflected by', size=6.4, fill=C['amber_d'], anchor='start', weight=700)
    label(s, lx, 49, 'a road (albedo 0.2)', size=6.4, fill=C['amber_d'], anchor='start', weight=700)
    label(s, lx, 75, 'Thermal emission:', size=6.4, fill=C['red'], anchor='start', weight=700)
    label(s, lx, 84, 'skin 306 K (solid),', size=6.2, fill=C['red'], anchor='start')
    label(s, lx, 93, 'road 290 K (dashed)', size=6.2, fill=C['red'], anchor='start')
    label(s, lx, 118, 'Crossover ≈ ' + f'{lc * 1e6:.1f} µm:', size=6.2, fill=C['ink'], anchor='start')
    label(s, lx, 127, 'shorter wavelengths see', size=6.2, anchor='start')
    label(s, lx, 136, 'reflected light, longer', size=6.2, anchor='start')
    label(s, lx, 145, 'ones see emitted heat,', size=6.2, anchor='start')
    label(s, lx, 154, 'day or night.', size=6.2, anchor='start')
    global PLANCK_CROSS
    PLANCK_CROSS = round(float(lc) * 1e6, 1)
    return s.render()


# ---------------------------------------------------------------- 3.2 FMCW explorer (interactive frame)
@fig('fmcw')
def _():
    s = Svg(560, 262, 'f31', 'FMCW radar: transmitted and received chirps, beat frequency, range and velocity resolution',
            svg_id='fmcw-svg')
    s.raw('<g id="fmcw-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 3.6 the processing chain (stepper)
@fig('radar-chain')
def _():
    s = Svg(560, 214, 'f32', 'Radar signal processing chain from ADC samples to a point cloud', svg_id='rchain', cls='g-dim')

    def cube(x, y, w, h, d, col, labels, step):
        s.g(step)
        fill, stroke = col
        dx, dy = d * 0.7, -d * 0.5
        s.raw(f'<path d="M{x},{y} l{w},0 l0,{h} l{-w},0 Z" fill="{fill}" stroke="{stroke}" stroke-width="0.8"/>')
        s.raw(f'<path d="M{x},{y} l{dx},{dy} l{w},0 l{-dx},{-dy} Z" fill="{fill}" stroke="{stroke}" stroke-width="0.8"/>')
        s.raw(f'<path d="M{x + w},{y} l{dx},{dy} l0,{h} l{-dx},{-dy} Z" fill="{fill}" stroke="{stroke}" stroke-width="0.8"/>')
        a, b, cc = labels
        label(s, x + w / 2, y + h + 9, a, size=5.8)
        s.raw(f'<text x="{x - 5}" y="{y + h / 2}" transform="rotate(-90 {x - 5} {y + h / 2})" text-anchor="middle" '
              f'font-family="Inter, system-ui, sans-serif" font-size="5.8" fill="{C["muted"]}">{b}</text>')
        label(s, x + w + dx + 3, y + dy + 4, cc, size=5.8, anchor='start')
        s.end()

    teal = (C['teal_bg'], C['teal'])
    navy = (C['navy_bg'], C['ink'])
    # step 1: ADC cube
    s.g(1)
    label(s, 52, 22, '1 · ADC samples', size=7, fill=C['ink'], weight=700)
    s.end()
    cube(30, 52, 54, 54, 26, navy, ('fast time: 512 samples', '128 chirps', '12 ch'), 1)
    # step 2: range FFT
    s.g(2)
    label(s, 158, 22, '2 · Range FFT', size=7, fill=C['ink'], weight=700)
    arrow(s, 104, 80, 124, 80, 'a')
    s.end()
    cube(132, 52, 54, 54, 26, teal, ('range bin (0.15 m)', 'chirp', '12 ch'), 2)
    s.g(2)
    for i in range(6):
        s.rect(132 + 36, 54 + i * 8.6, 3, 7, C['teal'], 'none', rx=0.5)
    s.end()
    # step 3: Doppler FFT
    s.g(3)
    label(s, 268, 22, '3 · Doppler FFT', size=7, fill=C['ink'], weight=700)
    arrow(s, 214, 80, 234, 80, 'a')
    s.end()
    cube(242, 52, 54, 54, 26, teal, ('range bin', 'velocity bin (0.5 m/s)', '12 ch'), 3)
    s.g(3)
    for (a, b) in [(14, 36), (36, 12), (42, 30)]:
        s.circle(242 + a, 52 + b, 2.2, C['teal'], C['teal_d'], 0.5)
    s.end()
    # step 4: integrate + CFAR
    s.g(4)
    label(s, 378, 22, '4 · Sum channels, CFAR', size=7, fill=C['ink'], weight=700)
    arrow(s, 322, 80, 344, 80, 'a')
    s.rect(352, 44, 62, 62, C['paper'], C['ink'], rx=1)
    for (a, b, r) in [(14, 36, 3), (36, 12, 2.4), (42, 30, 2.8), (50, 50, 1.6)]:
        s.circle(352 + a, 44 + b, r, C['teal_bg'], C['teal'], 0.6)
    for (a, b) in [(14, 36), (36, 12), (42, 30)]:
        s.raw(f'<rect x="{352 + a - 5}" y="{44 + b - 5}" width="10" height="10" fill="none" stroke="{C["red"]}" stroke-width="0.9"/>')
    label(s, 383, 115, 'range × velocity map,', size=5.8)
    label(s, 383, 123, 'cells above local noise', size=5.8)
    s.end()
    # step 5: angle FFT per detection
    s.g(5)
    label(s, 488, 22, '5 · Angle per detection', size=7, fill=C['ink'], weight=700)
    arrow(s, 420, 80, 442, 80, 'a')
    for i in range(12):
        s.circle(452 + i * 7.6, 50, 1.8, C['navy_bg'], C['ink'], 0.6)
    label(s, 494, 42, '12 values, one per channel', size=5.6)
    xs = np.linspace(-1, 1, 81)
    pts = []
    for xv in xs:
        a = abs(np.sum(np.exp(1j * math.pi * np.arange(12) * (xv - 0.18)))) / 12
        pts.append((452 + (xv + 1) / 2 * 84, 108 - 44 * a))
    s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f'" fill="none" stroke="{C["teal"]}" stroke-width="1"/>')
    s.line(452, 108, 536, 108, C['muted'], 0.6)
    label(s, 494, 117, 'azimuth spectrum → peak', size=5.6)
    s.end()
    # step 6: point list
    s.g(6)
    label(s, 280, 146, '6 · Detection list (the radar "point cloud") → clustering and tracking', size=7, fill=C['ink'], weight=700)
    s.rect(60, 154, 440, 50, C['grey_bg'], C['line'], rx=3)
    rows = ['range m   velocity m/s   azimuth °   RCS dBsm   SNR dB',
            ' 25.18      −15.2          −6.7        −3        26',
            ' 41.97       −4.1           0.0        10        34',
            ' 60.11      +29.9*          4.9        10        24   * aliased: really −34.9']
    for i, r in enumerate(rows):
        label(s, 72, 165 + i * 10, r.replace(' ', ' '), size=6.2, fill=C['ink'] if i else C['muted'], anchor='start',
              mono=True, weight=700 if i == 0 else 400)
    s.end()
    return s.render()


# ---------------------------------------------------------------- 3.6 simulated range-Doppler map
@fig('rd-map')
def _():
    det = json.loads((EXP / 'detections.json').read_text())
    png = base64.b64encode((EXP / 'rd_map.png').read_bytes()).decode()
    p = det['params']
    s = Svg(560, 286, 'f33', 'Simulated range-Doppler map of one radar frame with CFAR detections')
    x0, y0, w, h = 56, 18, 448, 224
    rmax = p['Ns'] * p['range_bin']
    vmax = p['vmax']
    s.raw(f'<image x="{x0}" y="{y0}" width="{w}" height="{h}" preserveAspectRatio="none" style="image-rendering:pixelated" '
          f'href="data:image/png;base64,{png}"/>')
    s.rect(x0, y0, w, h, 'none', C['muted'], sw=0.7, rx=0)

    def X(r):
        return x0 + r / rmax * w

    def Y(v):
        return y0 + (vmax - v) / (2 * vmax) * h

    for r in range(0, 80, 10):
        s.line(X(r), y0 + h, X(r), y0 + h + 3, C['muted'], 0.7)
        label(s, X(r), y0 + h + 11, f'{r}', size=6.2)
    label(s, x0 + w / 2, y0 + h + 22, 'range (m), 0.15 m bins', size=6.6, fill=C['ink'])
    for v in (-30, -20, -10, 0, 10, 20, 30):
        s.line(x0 - 3, Y(v), x0, Y(v), C['muted'], 0.7)
        label(s, x0 - 5, Y(v) + 2, f'{v:+d}' if v else '0', size=6.2, anchor='end')
    s.raw(f'<text x="18" y="{y0 + h / 2}" transform="rotate(-90 18 {y0 + h / 2})" text-anchor="middle" '
          f'font-family="Inter, system-ui, sans-serif" font-size="6.6" fill="{C["ink"]}">range rate (m/s), 0.51 m/s bins</text>')
    for d in det['detections']:
        s.raw(f'<circle cx="{X(d["range"]):.1f}" cy="{Y(d["v"]):.1f}" r="4.2" fill="none" stroke="{C["red"]}" stroke-width="0.9"/>')
    tr = {t['label']: t for t in det['truth']}
    # annotations
    car = tr['car ahead, left edge']
    label(s, X(car['range']) + 6, Y(car['v_reported']) - 8, 'car ahead: two corners at ±1.1°, one detection', size=6.2, fill=C['ink'], anchor='start')
    onc = tr['oncoming car']
    label(s, X(onc['range']) - 6, Y(onc['v_reported']) + 14, 'oncoming car: −34.9 m/s folds to +30', size=6.2, fill=C['red'], anchor='end')
    ped = tr['pedestrian']
    label(s, X(ped['range']) - 2, Y(ped['v_reported']) + 22, 'pedestrian (25 m)', size=6.2, fill=C['ink'], anchor='middle')
    s.line(X(ped['range']), Y(ped['v_reported']) + 5, X(ped['range']), Y(ped['v_reported']) + 15, C['ink'], 0.6)
    label(s, X(48), Y(-15) - 10, 'stationary world: guardrail posts and a sign at −v·cos θ', size=6.2, fill=C['teal_d'])
    label(s, X(66), Y(-15) + 16, 'posts beyond 60 m: below threshold', size=6.0, fill=C['muted'])
    label(s, x0 + w + 6, y0 + 8, 'ego 15 m/s', size=6, anchor='start')
    label(s, x0 + w + 6, y0 + 17, 'B = 1 GHz', size=6, anchor='start')
    label(s, x0 + w + 6, y0 + 26, '128 chirps', size=6, anchor='start')
    label(s, x0 + w + 6, y0 + 35, '12 channels', size=6, anchor='start')
    # scale bar
    for i, (t, col) in enumerate([('noise', '#fafbfc'), ('', '#cde6e7'), ('', C['teal']), ('+38 dB', C['ink'])]):
        s.rect(x0 + w + 8, y0 + 60 + i * 14, 10, 14, col, C['line'], sw=0.4, rx=0)
        if t:
            label(s, x0 + w + 22, y0 + 70 + i * 14, t, size=5.8, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 3.5 angle resolution (interactive frame)
@fig('angle')
def _():
    s = Svg(560, 250, 'f34', 'Angle estimation with a virtual antenna array: two targets resolved or merged', svg_id='angle-svg')
    s.raw('<g id="angle-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 4.2 lidar: time of flight and architectures
@fig('lidar-arch')
def _():
    s = Svg(560, 318, 'f41', 'Lidar time of flight and the four scanning architectures')
    # time of flight panel
    label(s, 12, 14, 'Time of flight: a 5 ns pulse out, a weak copy back after 2R/c', size=7.2, fill=C['ink'], anchor='start', weight=700)
    x0, x1, yb = 30, 540, 96
    s.line(x0, yb, x1, yb, C['muted'], 0.8, arrow='a')
    label(s, x1, yb + 10, 'time', size=6, anchor='end')

    def X(ns):
        return x0 + ns / 1500 * (x1 - x0 - 10)

    rng = np.random.default_rng(5)
    pts = []
    for i in range(0, 1501, 3):
        v = 2.2 + rng.normal(0, 0.9)
        for c0, amp, wd in ((0, 60, 3), (667, 14, 3.5), (1334, 5, 3.5)):
            v += amp * math.exp(-((i - c0) / wd) ** 2)
        pts.append((X(i), yb - max(v, 0)))
    s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f'" fill="none" stroke="{C["ink"]}" stroke-width="0.8"/>')
    s.line(x0, yb - 8, x1 - 10, yb - 8, C['red'], 0.8, dash='3 2')
    label(s, X(330), yb - 11, 'threshold above the sunlight background', size=5.8, fill=C['red'])
    label(s, X(0) + 6, yb - 52, 'outgoing pulse', size=6.2, anchor='start')
    label(s, X(667), yb - 24, 'echo from 100 m: 667 ns', size=6.2, fill=C['teal_d'])
    label(s, X(1334), yb - 22, '200 m: 1334 ns, 4× weaker,', size=6.2, fill=C['teal_d'])
    label(s, X(1334), yb - 14, 'below threshold: missed', size=6.2, fill=C['red'])
    for ns in (0, 667, 1334):
        s.line(X(ns), yb, X(ns), yb + 3, C['muted'], 0.7)
        label(s, X(ns), yb + 11, f'{ns} ns', size=6)
    label(s, 280, yb + 24, '1 ns of timing = 15 cm of range; R = c·t/2', size=6.6, fill=C['ink'])

    # four architectures
    py, pw, ph = 140, 128, 168
    panels = ['Spinning', 'MEMS / polygon scanner', 'Flash', 'FMCW (coherent)']
    for i, t in enumerate(panels):
        px = 12 + i * (pw + 8)
        s.rect(px, py, pw, ph, C['grey_bg'], C['line'], rx=4)
        label(s, px + pw / 2, py + 12, t, size=7, fill=C['ink'], weight=700)
    # spinning
    px = 12
    s.rect(px + 46, py + 30, 36, 60, C['navy_bg'], C['ink'], rx=4)
    for j in range(8):
        s.circle(px + 64, py + 38 + j * 6.6, 1.6, C['red'], C['red'], 0.3)
    s.raw(f'<path d="M{px + 40},{py + 96} q24,10 48,0" fill="none" stroke="{C["muted"]}" stroke-width="0.9" '
          f'marker-end="url(#f41-aha)"/>')
    for j in range(8):
        s.line(px + 84, py + 38 + j * 6.6, px + 122, py + 26 + j * 9.0, C['red'], 0.5)
    label(s, px + pw / 2, py + 116, 'a column of 32–128 lasers', size=5.9)
    label(s, px + pw / 2, py + 125, 'rotates 10–20 times a second', size=5.9)
    label(s, px + pw / 2, py + 140, '360° view, moving parts,', size=5.9, fill=C['ink'])
    label(s, px + pw / 2, py + 149, 'roof mounted, robotaxis', size=5.9, fill=C['ink'])
    # MEMS / polygon
    px = 12 + (pw + 8)
    s.rect(px + 10, py + 52, 22, 14, C['red_bg'], C['red'], rx=2)
    label(s, px + 21, py + 61, 'laser', size=5.4, fill=C['red'])
    s.line(px + 32, py + 59, px + 58, py + 59, C['red'], 0.8)
    s.raw(f'<rect x="{px + 56}" y="{py + 50}" width="5" height="20" fill="{C["ink"]}" transform="rotate(-30 {px + 58} {py + 60})"/>')
    for j in range(5):
        s.line(px + 60, py + 60, px + 120, py + 30 + j * 15, C['red'], 0.5)
    for j in range(5):
        y = py + 30 + j * 15
        s.raw(f'<path d="M{px + 100},{y} l18,0" stroke="{C["muted"]}" stroke-width="0.4" stroke-dasharray="1 1.5"/>')
    label(s, px + pw / 2, py + 116, 'a mirror steers one or a few', size=5.9)
    label(s, px + pw / 2, py + 125, 'beams across a raster', size=5.9)
    label(s, px + pw / 2, py + 140, 'forward 120° × 25°, no spin,', size=5.9, fill=C['ink'])
    label(s, px + pw / 2, py + 149, 'fits behind grille or windscreen', size=5.9, fill=C['ink'])
    # flash
    px = 12 + 2 * (pw + 8)
    s.rect(px + 12, py + 50, 22, 18, C['red_bg'], C['red'], rx=2)
    label(s, px + 23, py + 61, 'laser', size=5.4, fill=C['red'])
    s.raw(f'<path d="M{px + 34},{py + 59} L{px + 120},{py + 26} L{px + 120},{py + 92} Z" fill="{C["red"]}" fill-opacity="0.10" stroke="{C["red"]}" stroke-width="0.5"/>')
    for a in range(4):
        for b in range(4):
            s.rect(px + 14 + a * 5, py + 76 + b * 5, 4.2, 4.2, C['navy_bg'], C['ink'], sw=0.4, rx=0.5)
    label(s, px + 48, py + 92, 'SPAD array', size=5.4, anchor='start')
    label(s, px + pw / 2, py + 116, 'one wide flash lights the whole', size=5.9)
    label(s, px + pw / 2, py + 125, 'scene; every pixel times its echo', size=5.9)
    label(s, px + pw / 2, py + 140, 'no moving parts, but energy is', size=5.9, fill=C['ink'])
    label(s, px + pw / 2, py + 149, 'spread: short range, near field', size=5.9, fill=C['ink'])
    # FMCW
    px = 12 + 3 * (pw + 8)
    ox, oy = px + 14, py + 92
    s.line(ox, oy, ox + 104, oy, C['muted'], 0.6, arrow='a')
    s.line(ox, oy, ox, oy - 64, C['muted'], 0.6, arrow='a')
    label(s, ox + 102, oy + 8, 't', size=5.6)
    label(s, ox - 4, oy - 56, 'f', size=5.6, anchor='end')
    s.raw(f'<path d="M{ox},{oy - 6} L{ox + 44},{oy - 54} L{ox + 88},{oy - 6}" fill="none" stroke="{C["teal"]}" stroke-width="1"/>')
    s.raw(f'<path d="M{ox + 10},{oy - 4} L{ox + 54},{oy - 52} L{ox + 98},{oy - 4}" fill="none" stroke="{C["red"]}" stroke-width="1" stroke-dasharray="3 1.5"/>')
    label(s, px + pw / 2, py + 116, 'a chirped laser, echo mixed with', size=5.9)
    label(s, px + pw / 2, py + 125, 'the outgoing light, like radar', size=5.9)
    label(s, px + pw / 2, py + 140, 'velocity per point, immune to', size=5.9, fill=C['ink'])
    label(s, px + pw / 2, py + 149, 'sunlight and other lidars', size=5.9, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 4.5 points on a pedestrian
@fig('lidar-points')
def _():
    d = json.loads((EXP / 'lidar_points.json').read_text())
    sensors = list(d['sensors'].keys())
    ranges = (25, 50, 100)
    s = Svg(560, 322, 'f42', 'Lidar points on a 0.5 m × 1.75 m pedestrian at 25, 50 and 100 m for three beam patterns')
    lx, cw, rh, top = 150, 136, 92, 30
    for j, R in enumerate(ranges):
        label(s, lx + j * cw + cw / 2, top - 10, f'{R} m', size=7.4, fill=C['ink'], weight=700)
    names = {'32-beam spinning': ('32-beam spinning', '0.2° × 1.29°'),
             '128-beam spinning': ('128-beam spinning', '0.18° × 0.35°'),
             'long-range scanner (ROI)': ('Forward scanner, ROI', '0.1° × 0.1°')}
    sc = 40.0                          # px per metre
    for i, sn in enumerate(sensors):
        y = top + i * rh
        label(s, 12, y + 38, names[sn][0], size=7, fill=C['ink'], anchor='start', weight=700)
        label(s, 12, y + 48, names[sn][1] + ' (H × V)', size=6.2, anchor='start')
        for j, R in enumerate(ranges):
            cx = lx + j * cw + cw / 2
            base = y + 80
            # pedestrian outline: body 0.5 x 1.5 m, head
            s.rect(cx - 0.25 * sc, base - 1.5 * sc, 0.5 * sc, 1.5 * sc, C['grey_bg'], C['line'], sw=0.6, rx=3)
            s.circle(cx, base - 1.62 * sc, 0.12 * sc, C['grey_bg'], C['line'], 0.6)
            s.line(cx - 40, base, cx + 40, base, C['line'], 0.6)
            for (yy, zz) in d['sample'][f'{sn}|{R}']:
                s.circle(cx + yy * sc, base - zz * sc, 1.6, C['teal'], C['teal_d'], 0.3)
            m = d['mean'][f'{sn}|pedestrian|{R}']
            label(s, cx + 30, base - 30, f'≈ {m:.0f}' if m >= 2 else f'≈ {m:.1f}', size=6.6, fill=C['ink'], anchor='start', weight=700)
            label(s, cx + 30, base - 21, 'points', size=5.8, anchor='start')
    label(s, 280, top + 3 * rh + 8, 'Dots: one sample beam grid; numbers: average over random grid positions (experiments/lidar_points.py). Sensor at 1.8 m height.',
          size=5.8)
    return s.render()


# ---------------------------------------------------------------- 5.2 ultrasonic: echo timing and trilateration
@fig('uss')
def _():
    s = Svg(560, 232, 'f51', 'Ultrasonic sensor: echo envelope over time and position from two sensors')
    # left: envelope
    label(s, 12, 14, 'One sensor: send, ring, listen', size=7.2, fill=C['ink'], anchor='start', weight=700)
    x0, x1, yb = 26, 300, 170

    def X(ms):
        return x0 + ms / 16 * (x1 - x0)

    s.line(x0, yb, x1 + 6, yb, C['muted'], 0.8, arrow='a')
    s.line(x0, yb, x0, 30, C['muted'], 0.8, arrow='a')
    label(s, x1 + 4, yb + 10, 'ms', size=6, anchor='end')
    label(s, x0 + 3, 36, 'echo amplitude', size=6, anchor='start')
    s.rect(x0, 40, X(0.87) - x0, yb - 40, C['amber_bg'], 'none', rx=0)
    pts = []
    rng = np.random.default_rng(2)
    for i in range(0, 1601):
        t = i / 100.0
        v = 0.0
        if t < 0.3:
            v = 120
        else:
            v = 120 * math.exp(-(t - 0.3) / 0.15)
        v += 34 * math.exp(-((t - 5.82) / 0.18) ** 2) + 12 * math.exp(-((t - 14.56) / 0.2) ** 2)
        v += abs(rng.normal(0, 1.2))
        pts.append((X(t), yb - min(v, 125)))
    s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts[::2]) + f'" fill="none" stroke="{C["ink"]}" stroke-width="0.8"/>')
    th = []
    for i in range(0, 161):
        t = i / 10.0
        v = 8 + 110 * math.exp(-t / 0.5)
        th.append((X(t), yb - min(v, 118)))
    s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in th) + f'" fill="none" stroke="{C["red"]}" stroke-width="0.8" stroke-dasharray="3 2"/>')
    label(s, X(0.9) + 4, 52, 'burst 0.3 ms, then the membrane rings:', size=6, anchor='start', fill=C['amber_d'])
    label(s, X(0.9) + 4, 61, 'blind for ~0.9 ms = the first 15 cm', size=6, anchor='start', fill=C['amber_d'])
    label(s, X(5.82), yb - 42, 'object at 1.0 m', size=6.2, fill=C['teal_d'])
    label(s, X(5.82), yb - 34, '5.8 ms', size=6.2, fill=C['teal_d'])
    label(s, X(14.56), yb - 20, 'wall at 2.5 m', size=6.2, fill=C['teal_d'])
    label(s, X(14.56), yb - 12, '14.6 ms', size=6.2, fill=C['teal_d'])
    label(s, X(9.5), yb - 30, 'threshold falls with time', size=6, fill=C['red'])
    for ms in (0, 2, 4, 6, 8, 10, 12, 14, 16):
        s.line(X(ms), yb, X(ms), yb + 3, C['muted'], 0.7)
        label(s, X(ms), yb + 11, str(ms), size=6)
    label(s, (x0 + x1) / 2, yb + 26, 'R = c·t/2 with c = 331.3 + 0.606·T(°C) m/s', size=6.6, fill=C['ink'])
    label(s, (x0 + x1) / 2, yb + 36, '(343 m/s at 20 °C: 1 m ↔ 5.8 ms)', size=6.2)

    # right: trilateration, 1 m = 90 px
    label(s, 330, 14, 'Two sensors: where circles cross', size=7.2, fill=C['ink'], anchor='start', weight=700)
    k = 70.0
    bx, by = 440, 204
    a = 0.2
    tx, ty = 0.3, 1.0
    s1 = (bx - a * k, by)
    s2 = (bx + a * k, by)
    s.rect(340, by, 210, 10, C['grey_bg'], C['line'], rx=2)
    label(s, 346, by + 7.5, 'bumper', size=5.8, anchor='start')
    r1 = math.hypot(tx + a, ty)
    r2 = math.hypot(tx - a, ty)
    for (sx, sy), r, col in ((s1, r1, C['teal']), (s2, r2, C['red'])):
        a0, a1 = math.radians(205), math.radians(335)
        pts = [(sx + r * k * math.cos(t), sy + r * k * math.sin(t)) for t in np.linspace(a0, a1, 60)]
        s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f'" fill="none" stroke="{col}" stroke-width="0.9"/>')
    # cross-echo ellipse: foci s1, s2, sum r1+r2
    L = r1 + r2
    aa = L / 2
    bb = math.sqrt(aa * aa - a * a)
    pts = [(bx + aa * k * math.cos(t), by - bb * k * math.sin(t)) for t in np.linspace(0.15, math.pi - 0.15, 60)]
    s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f'" fill="none" stroke="{C["violet"]}" stroke-width="0.8" stroke-dasharray="3 2"/>')
    for (sx, sy), t in ((s1, 'S1'), (s2, 'S2')):
        s.circle(sx, sy, 3.2, C['navy_bg'], C['ink'], 0.8)
        label(s, sx, sy + 20, t, size=6.2, fill=C['ink'], weight=700)
    ox, oy = bx + tx * k, by - ty * k
    s.circle(ox, oy, 3.2, C['amber'], C['amber_d'], 0.8)
    label(s, ox + 6, oy - 4, 'pole', size=6.2, fill=C['amber_d'], anchor='start')
    label(s, 334, 38, 'S1 direct echo: circle r₁', size=6, fill=C['teal_d'], anchor='start')
    label(s, 334, 47, 'S2 direct echo: circle r₂', size=6, fill=C['red'], anchor='start')
    label(s, 334, 56, 'S1 sends, S2 listens: ellipse r₁ + r₂', size=6, fill=C['violet'], anchor='start')
    label(s, 334, 72, 'sensors 0.4 m apart, 1 cm range noise:', size=6, anchor='start')
    label(s, 334, 81, 'at 1 m ≈ 4 cm sideways, at 2.5 m ≈ 9 cm', size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 6.2 GNSS in a street canyon
@fig('gnss')
def _():
    s = Svg(560, 210, 'f61', 'GNSS signals in a street canyon: direct, multipath and non-line-of-sight reception')
    gy = 180
    s.line(10, gy, 550, gy, C['muted'], 0.8)
    s.rect(150, 100, 70, gy - 100, C['grey_bg'], C['muted'], rx=0)
    s.rect(380, 40, 80, gy - 40, C['grey_bg'], C['muted'], rx=0)
    label(s, 185, 150, 'building', size=6.2)
    label(s, 420, 150, 'building', size=6.2)
    cx, cy = 300, gy - 8
    s.rect(cx - 18, cy - 6, 36, 10, C['navy_bg'], C['ink'], rx=3)
    s.circle(cx, cy - 9, 2.4, C['paper'], C['ink'], 0.8)
    label(s, cx, gy + 12, 'antenna on the roof', size=6.2, fill=C['ink'])
    ant = (cx, cy - 11)

    def sat(x, y, col):
        s.rect(x - 7, y - 4, 14, 8, C['paper'], col, sw=1.0, rx=1)
        s.line(x - 13, y, x - 7, y, col, 1.2)
        s.line(x + 7, y, x + 13, y, col, 1.2)

    # A: line of sight
    sat(250, 14, C['green'])
    arrow(s, 252, 20, ant[0] - 1, ant[1] - 2, 'g', 0.9)
    label(s, 240, 12, 'A: line of sight,', size=6.2, fill=C['green_d'], anchor='end')
    label(s, 240, 21, 'true range', size=6.2, fill=C['green_d'], anchor='end')
    # B: direct plus a reflection from the right building's left face
    sat(352, 12, C['amber'])
    arrow(s, 350, 18, ant[0] + 2, ant[1] - 2, 'm', 0.9)
    s.line(355, 18, 380, 110, C['amber'], 0.8, dash='3 2')
    arrow(s, 380, 110, ant[0] + 4, ant[1], 'm', 0.8, dash='3 2')
    label(s, 470, 14, 'B: direct plus a reflected copy:', size=6.2, fill=C['amber_d'], anchor='start')
    label(s, 470, 23, 'the code correlation peak is', size=6.2, fill=C['amber_d'], anchor='start')
    label(s, 470, 32, 'distorted, metres of error', size=6.2, fill=C['amber_d'], anchor='start')
    # C: low on the left; direct path blocked, reflection from the right building
    sat(24, 80, C['red'])
    s.line(30, 82, 150, 118, C['red'], 0.9)
    s.raw(f'<path d="M146,113 l8,8 M154,113 l-8,8" stroke="{C["red"]}" stroke-width="1"/>')
    s.line(30, 80, 380, 100, C['red'], 0.8, dash='3 2')
    arrow(s, 380, 100, ant[0] + 5, ant[1] + 2, 'r', 0.8, dash='3 2')
    label(s, 14, 102, 'C: direct path blocked;', size=6.2, fill=C['red'], anchor='start')
    label(s, 14, 111, 'only the reflection arrives,', size=6.2, fill=C['red'], anchor='start')
    label(s, 14, 120, 'range too long by the detour', size=6.2, fill=C['red'], anchor='start')
    label(s, 14, 129, '(tens of metres possible)', size=6.2, fill=C['red'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 6.6 dead reckoning (interactive frame)
@fig('deadreck')
def _():
    s = Svg(560, 250, 'f62', 'Position error during a GNSS outage for wheel odometry with a gyro and for an IMU alone',
            svg_id='dr-svg')
    s.raw('<g id="dr-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 7.4 uncertainty versus range
@fig('errors')
def _():
    s = Svg(560, 236, 'f71', 'One-sigma position error along and across the line of sight versus range, per sensor')
    f_px, Bl, dd = 1600.0, 0.25, 0.25
    models_long = [('mono camera (8 %)', C['teal'], None, lambda d: 0.08 * d, 40, -6),
                   ('stereo, 25 cm baseline', C['teal'], '4 2', lambda d: d * d * dd / (f_px * Bl), 75, 12),
                   ('radar', C['red'], None, lambda d: 0.25, 120, -5),
                   ('lidar', C['ink'], None, lambda d: 0.03, 120, -5)]
    models_lat = [('camera 0.15°', C['teal'], None, lambda d: d * 0.15 * deg, 110, -6),
                  ('radar 1°', C['red'], None, lambda d: d * 1.0 * deg, 45, -8),
                  ('lidar 0.05°', C['ink'], None, lambda d: d * 0.05 * deg, 110, 12)]
    ly0, ly1 = -2, 1.5

    def panel(px, title, models, refs):
        x0, x1, y0, y1 = px + 30, px + 250, 26, 192

        def X(d):
            return x0 + d / 150 * (x1 - x0)

        def Y(v):
            return y1 - (math.log10(max(v, 10 ** ly0)) - ly0) / (ly1 - ly0) * (y1 - y0)

        label(s, (x0 + x1) / 2, 14, title, size=7.2, fill=C['ink'], weight=700)
        s.line(x0, y1, x1, y1, C['muted'], 0.8)
        s.line(x0, y0, x0, y1, C['muted'], 0.8)
        for d in range(0, 151, 25):
            s.line(X(d), y1, X(d), y1 + 3, C['muted'], 0.7)
            label(s, X(d), y1 + 11, str(d), size=6)
        label(s, (x0 + x1) / 2, y1 + 22, 'range (m)', size=6.4, fill=C['ink'])
        for v, t in [(0.01, '1 cm'), (0.1, '10 cm'), (1, '1 m'), (10, '10 m')]:
            s.line(x0 - 3, Y(v), x1, Y(v), C['line'], 0.4, dash='1 2')
            label(s, x0 - 5, Y(v) + 2, t, size=6, anchor='end')
        for v, t in refs:
            s.line(x0, Y(v), x1, Y(v), C['amber'], 0.7, dash='4 2')
            label(s, x1 - 2, Y(v) - 2, t, size=5.6, fill=C['amber_d'], anchor='end')
        for name, col, dash, fn, ld, dy in models:
            pts = [(X(d), Y(fn(d))) for d in np.linspace(2, 150, 75)]
            da = f' stroke-dasharray="{dash}"' if dash else ''
            s.raw('<path d="M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + f'" fill="none" stroke="{col}" stroke-width="1.3"{da}/>')
            label(s, X(ld), Y(fn(ld)) + dy, name, size=6.0, fill=col, anchor='middle', weight=700)

    panel(0, 'Along the line of sight (range)', models_long, [])
    panel(282, 'Across the line of sight (lateral)', models_lat, [(1.75, 'half a lane'), (0.25, 'half a pedestrian')])
    return s.render()


# ---------------------------------------------------------------- 4.7 a real lidar frame (Ouster OS0-128, BSD-3)
# Images from experiments/ouster_frame.py; label positions are pixel positions in those images times the scale.
IMG = '../img/automotive-sensors/'


def tag(s, x, y, t, anchor='start', size=6.6):
    """White label on a dark plate, for text on top of a real image."""
    w = len(t) * size * 0.52 + 6
    x0 = x - (w if anchor == 'end' else w / 2 if anchor == 'middle' else 0)
    s.raw(f'<rect x="{x0:.1f}" y="{y - size - 1.6:.1f}" width="{w:.1f}" height="{size + 4.2:.1f}" rx="2" '
          f'fill="#000000" fill-opacity="0.68"/>')
    s.text(x0 + 3, y, t, size=size, fill='#ffffff', anchor='start')


def lead(s, x1, y1, x2, y2):
    s.line(x1, y1, x2, y2, '#ffd166', 0.9)
    s.circle(x2, y2, 1.6, fill='#ffd166', stroke='none', sw=0)


@fig('lidar-real-strips')
def _():
    k = 600 / 1024                       # strips image is 1024 x 780: three 256-row strips with 6-row gaps
    H = 780 * k
    s = Svg(600, H + 30, 'f43', 'One real lidar frame unrolled into three images: range, reflectivity and ambient light')
    s.raw(f'<image href="{IMG}lidar-frame-strips.jpg" x="0" y="0" width="600" height="{H:.1f}"/>')
    y1, y2, y3 = 0, 262 * k, 524 * k
    for y, t in [(y1, 'Range'), (y2, 'Reflectivity'), (y3, 'Ambient near-infrared (sunlight)')]:
        tag(s, 4, y + 10, t, size=7)
    # range strip
    tag(s, 300, y1 + 24, 'no echo: open sky', anchor='middle'); lead(s, 300, y1 + 26, 300, y1 + 44)
    tag(s, 470, y1 + 98, "own car's roof, about 1 m", anchor='middle'); lead(s, 470, y1 + 100, 470, y1 + 141)
    tag(s, 30, y1 + 80, 'cyclist, 4 m'); lead(s, 80, y1 + 82, 125, y1 + 95)
    # reflectivity strip
    tag(s, 220, y2 + 30, 'retroreflective lane paint and stop line'); lead(s, 290, y2 + 32, 293, y2 + 98)
    lead(s, 300, y2 + 32, 400, y2 + 92)
    tag(s, 10, y2 + 130, 'cyclist'); lead(s, 45, y2 + 128, 115, y2 + 112)
    tag(s, 560, y2 + 34, 'dark SUV, 2 m', anchor='end'); lead(s, 520, y2 + 36, 520, y2 + 98)
    # ambient strip
    tag(s, 350, y3 + 14, 'the sun', anchor='start'); lead(s, 352, y3 + 12, 272, y3 + 4)
    # range colour bar, log scale 1..60 m (viridis, near = yellow)
    import math as _m
    stops = ''.join(f'<stop offset="{i / 9:.3f}" stop-color="#{r:02x}{g:02x}{b:02x}"/>' for i, (r, g, b) in
                    enumerate([(253, 231, 37), (180, 222, 44), (109, 205, 89), (53, 183, 121), (31, 158, 137),
                               (38, 130, 142), (49, 104, 142), (62, 74, 137), (72, 40, 120), (68, 1, 84)]))
    s.raw(f'<defs><linearGradient id="f43-cb">{stops}</linearGradient></defs>')
    bx, bw, by = 330, 220, H + 8
    s.raw(f'<rect x="{bx}" y="{by:.1f}" width="{bw}" height="6" fill="url(#f43-cb)"/>')
    for r in [1, 2, 4, 8, 15, 30, 60]:
        x = bx + bw * _m.log(r) / _m.log(60)
        s.line(x, by + 6, x, by + 9, C['muted'], 0.6)
        s.text(x, by + 16, f'{r}', size=5.8, fill=C['muted'])
    s.text(bx - 6, by + 6, 'range (m, top strip)', size=6.2, fill=C['muted'], anchor='end')
    s.text(4, by + 6, 'Front half of one 360° sweep: 512 of 1024 columns, all 128 beams', size=6.2,
           fill=C['muted'], anchor='start')
    return s.render()


@fig('lidar-real-bev')
def _():
    k = 400 / 1152                       # bev image is 1152 x 1080 px at 36 px per metre
    H = 1080 * k
    s = Svg(600, H + 4, 'f44', 'The same lidar frame seen from above, points coloured by height')
    s.raw(f'<image href="{IMG}lidar-frame-bev.jpg" x="0" y="0" width="400" height="{H:.1f}"/>')
    P = lambda u, v: (u * k, v * k)
    notes = [                            # ordered top to bottom by target so the leader lines do not cross
        ((620, 120), 'Beyond 15–20 m only a few rings and', 'scattered hits remain', ''),
        ((520, 420), 'Road surface: one ring per beam; the rings', 'spread out with distance as the beams fan', 'out (0.7° apart)'),
        ((215, 500), 'House walls: vertical surfaces give dense', 'lines; the gaps are windows and doors', ''),
        ((467, 701), 'Cyclist at 4 m: only the side facing the', 'sensor returns points; behind it a wedge-', 'shaped shadow with no points'),
        ((645, 760), 'SUV at 2 m: one wall of points, then shadow', '', ''),
        ((576, 792), 'Sensor on the roof; the car-shaped blob is', "the car's own roof, the dark area around it the", 'ground the car body hides'),
    ]
    ys = [40, 96, 150, 200, 256, 292]
    for (pt, a, b, c), ty in zip(notes, ys):
        x, y = P(*pt)
        s.line(408, ty - 2, x, y, C['amber'], 0.8)
        s.circle(x, y, 2.0, fill=C['amber'], stroke='#ffffff', sw=0.6)
        s.lines(412, ty, [t for t in (a, b, c) if t], size=6.4, fill=C['ink'], anchor='start')
    # 5 m scale bar
    x0, y0 = 14, H - 14
    s.line(x0, y0, x0 + 5 * 36 * k, y0, '#ffffff', 1.4)
    s.text(x0 + 5 * 36 * k / 2, y0 - 4, '5 m', size=6.4, fill='#ffffff')
    s.text(x0, 14, 'height above road: purple 0 m → yellow 3 m (canopy above 3 m removed)', size=6.0,
           fill='#ffffff', anchor='start')
    return s.render()


@fig('sensor-car-photo')
def _():
    w, h = 600, round(876 * 600 / 1104, 1)
    s = Svg(w, h, 'f101', 'A research sensor car with its sensors stacked on a roof rack')
    s.raw(f'<image href="{IMG}boreas-sensor-car.jpg" x="0" y="0" width="{w}" height="{h}"/>')
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8') if (HERE / 'interactive.js').exists() else ''
