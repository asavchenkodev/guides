"""Figures for ch/automotive-networks.html (inline SVG). Run through tools/write/assemble.py.

Numbers drawn here come from experiments/netnumbers.py (protocol arithmetic and the illustrative example vehicle).
The interactive figures (canarb, fdcalc, tsn, eye) are SVGs with an empty <g id="...-dyn"> filled by interactive.js.
"""
import math
from pathlib import Path

from svglib import Svg, Timeline, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}
AC = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None, both=False):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash, start_arrow=both)


def label(s, x, y, t, size=6.2, fill=C['muted'], anchor='middle', weight=400, mono=False):
    s.text(x, y, t, size=size, fill=fill, anchor=anchor, weight=weight, mono=mono)


def poly(s, pts, color=C['ink'], sw=1.0, dash=None, fill='none'):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    s.path(d, color, sw, fill=fill, dash=dash)


def car(s, x, y, w, h):
    """Top view of a car, front to the right."""
    s.rect(x, y, w, h, '#fbfcfd', C['line'], sw=1.2, rx=h * 0.28)
    for wx in (x + w * 0.16, x + w * 0.76):
        for wy in (y - 5, y + h - 3):
            s.rect(wx, wy, w * 0.1, 8, C['line'], C['line'], rx=2)
    label(s, x + w + 4, y + h / 2 + 2, 'front', size=5.6, anchor='start')


def ecu(s, x, y, t, kind='work', w=34, h=14, size=5.4):
    fill, stroke, tc = KIND[kind]
    s.rect(x - w / 2, y - h / 2, w, h, fill, stroke, sw=0.8, rx=2.5)
    s.text(x, y + size * 0.36, t, size=size, fill=tc, weight=600)


# ---------------------------------------------------------------- 1.3 the link ladder
@fig('linkmap')
def _():
    s = Svg(600, 300, 'f13', 'Data rates of in-vehicle links on a logarithmic scale, with typical data needs')
    x0, x1, lo, hi = 150, 585, 1e3, 3e10
    X = lambda v: x0 + (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (x1 - x0)
    rows = [
        ('LIN', 2.4e3, 2e4, 'wait', 'body actuators, sensors'),
        ('CAN (classic)', 1.25e5, 1e6, 'wait', 'state signals, diagnostics'),
        ('CAN FD (data phase)', 2e6, 8e6, 'wait', 'chassis, powertrain, SecOC'),
        ('FlexRay', 2.5e6, 1e7, 'wait', 'deterministic chassis (legacy)'),
        ('CAN XL', 1e7, 2e7, 'wait', 'CAN with Ethernet-size frames'),
        ('10BASE-T1S', 1e7, 1e7, 'run', 'multidrop Ethernet at the edge'),
        ('100BASE-T1', 1e8, 1e8, 'run', 'ECU links, radars'),
        ('1000BASE-T1', 1e9, 1e9, 'run', 'backbone, lidar, imaging radar'),
        ('2.5–10GBASE-T1', 2.5e9, 1e10, 'run', 'central compute backbone'),
        ('SerDes (GMSL, FPD-Link)', 3e9, 1.2e10, 'lock', 'cameras, displays (one way)'),
        ('MIPI CSI-2 (on the board)', 2.5e9, 2e10, 'lock', 'sensor or deserializer to SoC'),
    ]
    top, rh = 46, 20
    # decade grid
    for e in range(3, 11):
        v = 10 ** e
        x = X(v)
        s.line(x, top - 6, x, top + len(rows) * rh + 2, C['line'], 0.5, dash='2 2')
        lab = {3: '1 k', 4: '10 k', 5: '100 k', 6: '1 M', 7: '10 M', 8: '100 M', 9: '1 G', 10: '10 G'}[e]
        label(s, x, top + len(rows) * rh + 12, lab + 'bit/s', size=5.8)
    for i, (n, a, b, k, use) in enumerate(rows):
        y = top + i * rh
        fill, stroke, tc = KIND[k]
        xa, xb = X(a), X(b)
        if xb - xa < 6:
            xa, xb = xa - 3, xa + 3
        s.rect(xa, y + 3, xb - xa, rh - 7, fill, stroke, sw=0.9, rx=3)
        s.text(x0 - 6, y + rh / 2 + 2.2, n, size=6.4, weight=700, anchor='end')
        if xb > 470:
            label(s, xa - 5, y + rh / 2 + 2.2, use, anchor='end', size=5.8)
        else:
            label(s, xb + 5, y + rh / 2 + 2.2, use, anchor='start', size=5.8)
    # needs
    needs = [(3e5, 'busy chassis CAN', 0), (1e7, 'radar detection list', 1), (1.5e8, 'lidar point cloud', 0),
             (3e9, 'one 8 MP camera, raw', 1)]
    for v, t, alt in needs:
        x = X(v)
        s.line(x, 24 + alt * 9, x, top + len(rows) * rh, C['red'], 0.9, dash='3 2')
        label(s, x, 20 + alt * 9, t + ' ≈ ' + (f'{v/1e9:.0f} Gbit/s' if v >= 1e9 else f'{v/1e6:g} Mbit/s'), size=5.8, fill=C['red'])
    # legend
    ly = 286
    for i, (k, t) in enumerate([('wait', 'control buses'), ('run', 'automotive Ethernet'), ('lock', 'video and chip-to-chip links')]):
        fill, stroke, tc = KIND[k]
        s.rect(160 + i * 140, ly - 7, 12, 8, fill, stroke, rx=2)
        label(s, 176 + i * 140, ly, t, anchor='start', size=6)
    return s.render()


# ---------------------------------------------------------------- 2 E/E architectures (three tabs)
def _arch_base(fid, label_):
    s = Svg(600, 250, fid, label_)
    car(s, 40, 30, 520, 190)
    return s


@fig('arch-dist')
def _():
    s = _arch_base('f21a', 'Distributed E/E architecture: one ECU per function, buses grouped by function')
    pts = {'Engine': (470, 90), 'Gearbox': (420, 120), 'ESC': (450, 175), 'EPS': (500, 150), 'Airbag': (330, 125),
           'Front cam': (395, 65), 'Radar': (530, 125), 'Park': (90, 125), 'BCM': (320, 75), 'Door FL': (360, 40),
           'Door RL': (200, 40), 'Door FR': (360, 210), 'Door RR': (200, 210), 'Seat': (260, 160), 'Climate': (350, 160),
           'Cluster': (380, 100), 'Head unit': (180, 185), 'Amp': (110, 75), 'Tailgate': (60, 160), 'Gateway': (250, 105)}
    groups = {
        'Powertrain CAN': (['Engine', 'Gearbox'], C['amber']),
        'Chassis CAN / FlexRay': (['ESC', 'EPS', 'Radar', 'Front cam', 'Airbag'], C['red']),
        'Body CAN + LIN': (['BCM', 'Door FL', 'Door RL', 'Door FR', 'Door RR', 'Seat', 'Climate', 'Tailgate', 'Park'], C['green']),
        'Infotainment (MOST / Ethernet)': (['Head unit', 'Cluster', 'Amp'], C['violet']),
    }
    for gi, (gname, (members, col)) in enumerate(groups.items()):
        gx, gy = pts['Gateway']
        for m in members:
            x, y = pts[m]
            s.path(f'M{gx},{gy} Q{(gx + x) / 2},{gy + (-16 if gi % 2 else 16)} {x},{y}', col, 0.9, dash=None)
        label(s, 70, 238 - gi * 0, '', size=5)
    for n, (x, y) in pts.items():
        ecu(s, x, y, n, 'ok' if n == 'Gateway' else 'work', w=max(30, len(n) * 3.6 + 6))
    for i, (gname, (m, col)) in enumerate(groups.items()):
        s.line(60 + i * 135, 244, 74 + i * 135, 244, col, 1.6)
        label(s, 78 + i * 135, 246, gname, anchor='start', size=5.8)
    label(s, 300, 16, 'Every function brings its own ECU and its own wires; 70 to 150 ECUs, a gateway between bus groups',
          size=6.4, fill=C['ink'])
    return s.render()


@fig('arch-domain')
def _():
    s = _arch_base('f21b', 'Domain architecture: domain controllers on an Ethernet backbone')
    doms = {'ADAS DC': (440, 105, 'run'), 'Chassis DC': (430, 165, 'work'), 'Body DC': (300, 70, 'work'),
            'Cockpit DC': (330, 140, 'lock'), 'Powertrain DC': (480, 60, 'work')}
    gw = (240, 120)
    for n, (x, y, k) in doms.items():
        s.line(gw[0], gw[1], x, y, C['teal'], 2.0)
    leaves = {'ADAS DC': [(530, 125), (395, 50), (100, 60), (100, 190), (520, 200)],
              'Chassis DC': [(470, 205), (510, 150), (160, 205)],
              'Body DC': [(360, 40), (200, 40), (360, 210), (200, 210), (70, 140)],
              'Cockpit DC': [(380, 100), (130, 90)],
              'Powertrain DC': [(520, 80), (400, 85)]}
    for n, pts in leaves.items():
        x0, y0, k = doms[n]
        col = {'run': C['teal'], 'work': C['ink'], 'lock': C['violet']}[k]
        for (x, y) in pts:
            s.line(x0, y0, x, y, col, 0.7, dash='3 2')
            s.rect(x - 5, y - 4, 10, 8, C['grey_bg'], col, sw=0.7, rx=1.5)
    ecu(s, gw[0], gw[1], 'Central gateway', 'ok', w=70, h=16, size=5.8)
    for n, (x, y, k) in doms.items():
        ecu(s, x, y, n, k, w=len(n) * 3.7 + 8, h=15, size=5.6)
    s.line(60, 244, 74, 244, C['teal'], 2.0)
    label(s, 78, 246, 'Ethernet backbone', anchor='start', size=5.8)
    s.line(180, 244, 194, 244, C['ink'], 0.8, dash='3 2')
    label(s, 198, 246, 'CAN / LIN / sensor wires: still run to wherever the domain controller sits', anchor='start', size=5.8)
    label(s, 300, 16, 'Functions grouped by domain onto a few powerful controllers; wiring still follows the function',
          size=6.4, fill=C['ink'])
    return s.render()


@fig('arch-zonal')
def _():
    s = _arch_base('f21c', 'Zonal architecture: zone controllers by location, central compute, Ethernet backbone')
    hpc = (300, 125)
    zones = {'Zone FL': (430, 70), 'Zone FR': (430, 180), 'Zone RL': (150, 70), 'Zone RR': (150, 180)}
    bat = (190, 100)
    for n, (x, y) in zones.items():
        s.line(hpc[0], hpc[1], x, y, C['teal'], 2.2)
        s.line(bat[0], bat[1], x, y, C['red'], 1.0, dash='4 2')
    # ring between zones (optional redundancy)
    poly(s, [zones['Zone RL'], zones['Zone FL'], zones['Zone FR'], zones['Zone RR'], zones['Zone RL']], C['teal'], 0.8, dash='2 2')
    leaves = {'Zone FL': [(500, 45), (530, 90), (470, 40), (380, 40)], 'Zone FR': [(500, 205), (530, 160), (470, 210), (380, 210)],
              'Zone RL': [(70, 50), (100, 40), (220, 40), (60, 95)], 'Zone RR': [(70, 200), (100, 210), (220, 210), (60, 160)]}
    for n, pts in leaves.items():
        x0, y0 = zones[n]
        for (x, y) in pts:
            s.line(x0, y0, x, y, C['ink'], 0.7)
            s.rect(x - 5, y - 4, 10, 8, C['grey_bg'], C['ink'], sw=0.7, rx=1.5)
    for (x, y) in [(545, 125), (395, 52), (62, 125), (300, 210), (300, 40)]:
        s.line(hpc[0], hpc[1], x, y, C['violet'], 1.0)
        s.circle(x, y, 4, C['violet_bg'], C['violet'], 0.8)
    ecu(s, hpc[0], hpc[1], 'Central compute', 'run', w=72, h=18, size=6)
    for n, (x, y) in zones.items():
        ecu(s, x, y, n, 'ok', w=40, h=15, size=5.8)
    ecu(s, bat[0], bat[1], 'Battery', 'bad', w=34, h=13)
    items = [(C['teal'], 2.2, None, 'Ethernet backbone (1–10 Gbit/s)'), (C['red'], 1.0, '4 2', 'power from battery, eFuses in zones'),
             (C['ink'], 0.7, None, 'short local wires, CAN, LIN, 10BASE-T1S'), (C['violet'], 1.0, None, 'cameras on SerDes')]
    xs = [44, 196, 352, 506]
    for (col, sw, dash, t), x in zip(items, xs):
        s.line(x, 244, x + 12, 244, col, sw, dash=dash)
        label(s, x + 15, 246, t, anchor='start', size=5.6)
    label(s, 300, 16, 'Controllers by location, functions by software in the central computer; wires only to the nearest zone',
          size=6.4, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 3.1 differential signalling
@fig('diff')
def _():
    s = Svg(600, 250, 'f31', 'Differential signalling on CAN: common-mode noise on both wires cancels in the difference')
    bits = [1, 0, 0, 1, 0, 1, 1, 0, 1]
    x0, bw = 70, 52
    def yv(v, top, scale):
        return top - v * scale
    # top panel: CANH, CANL with common-mode noise
    top, sc = 120, 18
    for v in (1.5, 2.5, 3.5):
        s.line(x0, yv(v, top, sc), x0 + bw * len(bits), yv(v, top, sc), C['line'], 0.5, dash='2 2')
        label(s, x0 - 5, yv(v, top, sc) + 2, f'{v} V', anchor='end', size=5.8)
    H, L = [], []
    n = 400
    for i in range(n + 1):
        t = i / n * len(bits)
        b = bits[min(int(t), len(bits) - 1)]
        noise = 1.1 * math.sin(2 * math.pi * t / 3.1) + 0.35 * math.sin(2 * math.pi * t * 1.7)
        h = (2.5 if b else 3.5) + noise
        l = (2.5 if b else 1.5) + noise
        H.append((x0 + t * bw, yv(h, top, sc)))
        L.append((x0 + t * bw, yv(l, top, sc)))
    poly(s, H, C['teal'], 1.1)
    poly(s, L, C['amber'], 1.1)
    label(s, x0 + bw * len(bits) + 6, H[-1][1] + 2, 'CAN_H', anchor='start', fill=C['teal'], weight=700)
    label(s, x0 + bw * len(bits) + 6, L[-1][1] + 10, 'CAN_L', anchor='start', fill=C['amber_d'], weight=700)
    for i, b in enumerate(bits):
        label(s, x0 + bw * i + bw / 2, 22, 'recessive (1)' if b else 'dominant (0)', size=5.6,
              fill=C['muted'] if b else C['ink'], weight=400 if b else 700)
        s.line(x0 + bw * i, 26, x0 + bw * i, 236, C['line'], 0.4)
    label(s, 30, 70, 'each wire', size=6, weight=700, fill=C['ink'])
    label(s, 30, 79, 'to ground:', size=6, fill=C['ink'])
    label(s, 30, 88, 'noisy', size=6, fill=C['red'])
    # bottom panel: difference
    top2, sc2 = 222, 22
    for v, t in ((0, '0 V'), (0.5, '0.5'), (0.9, '0.9'), (2, '2 V')):
        s.line(x0, yv(v, top2, sc2), x0 + bw * len(bits), yv(v, top2, sc2), C['line'] if v in (0, 2) else C['red'], 0.5,
               dash='2 2')
        label(s, x0 - 5, yv(v, top2, sc2) + 2, t, anchor='end', size=5.8, fill=C['muted'] if v in (0, 2) else C['red'])
    D = [(hx, yv((yv(0, top, sc) - hy) / sc - (yv(0, top, sc) - ly) / sc, top2, sc2)) for (hx, hy), (lx, ly) in zip(H, L)]
    poly(s, D, C['ink'], 1.4)
    label(s, 30, 180, 'difference', size=6, weight=700, fill=C['ink'])
    label(s, 30, 189, 'H − L:', size=6, fill=C['ink'])
    label(s, 30, 198, 'clean', size=6, fill=C['green'])
    label(s, x0 + bw * len(bits) + 4, yv(0.7, top2, sc2) + 2, 'receiver', anchor='start', size=5.6, fill=C['red'])
    label(s, x0 + bw * len(bits) + 4, yv(0.7, top2, sc2) + 9, 'threshold', anchor='start', size=5.6, fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 3.2 reflections
@fig('tline')
def _():
    s = Svg(600, 200, 'f32', 'Step response at the far end of a line: matched termination versus open end')
    Rs, Z0 = 10.0, 100.0
    gs = (Rs - Z0) / (Rs + Z0)
    v1 = Z0 / (Rs + Z0)

    def wave(gl, n=7):
        pts, v = [(0, 0)], 0.0
        a = v1
        for k in range(n):
            t = 1 + 2 * k
            pts.append((t, v))
            v += a * (1 + gl)
            pts.append((t, v))
            a *= gl * gs
            if abs(a) < 1e-6:
                break
        pts.append((15, v))
        return pts

    panels = [(40, 'Terminated in Z₀ (Γ = 0): one clean step', 0.0, C['green']),
              (320, 'Open end (Γ = +1): reflections ring for many delays', 1.0, C['red'])]
    for px, title, gl, col in panels:
        w, h, top = 250, 110, 50
        X = lambda t: px + t / 15 * w
        Y = lambda v: top + h - v / 2.0 * h
        s.line(px, top + h, px + w, top + h, C['muted'], 0.7, arrow='a')
        s.line(px, top + h, px, top - 4, C['muted'], 0.7, arrow='a')
        for v in (1.0, 2.0):
            s.line(px, Y(v), px + w, Y(v), C['line'], 0.5, dash='2 2')
            label(s, px - 3, Y(v) + 2, f'{v:g}', anchor='end', size=5.6)
        for t in range(1, 15, 2):
            label(s, X(t), top + h + 9, f'{t}T', size=5.4)
        pts = wave(gl)
        poly(s, [(X(t), Y(v)) for t, v in pts], col, 1.4)
        label(s, px + w / 2, top - 14, title, size=6.4, weight=700, fill=C['ink'])
        label(s, px + w / 2, top + h + 22, 'time in one-way line delays T (about 5 ns per metre)', size=5.6)
    label(s, 300, 14, f'Driver: 1 V step, source resistance {Rs:g} Ω; line impedance {Z0:g} Ω (Γ at the source {gs:.2f})',
          size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.1 CAN frame and bit stream
EX_BITS = '0000110001000001001010111000001001011110100100101111'
EX_STUFF = {15, 30}


@fig('canframe')
def _():
    s = Svg(600, 250, 'f41', 'Classic CAN data frame fields and the real bit stream of a two-byte example frame')
    fields = [('SOF', 1, 'idle'), ('Identifier', 11, 'ok'), ('RTR', 1, 'ok'), ('IDE', 1, 'work'), ('r0', 1, 'work'),
              ('DLC', 4, 'work'), ('Data 0–8 bytes', 24, 'run'), ('CRC', 15, 'lock'), ('', 1, 'idle'), ('ACK', 1, 'wait'),
              ('', 1, 'idle'), ('EOF', 7, 'idle'), ('IFS', 3, 'idle')]
    total = sum(f[1] for f in fields)
    x, x0, w = 20, 20, 560
    for n, b, k in fields:
        fw = b / total * w
        fill, stroke, tc = KIND[k]
        s.rect(x, 40, fw, 22, fill, stroke, sw=0.8, rx=1.5)
        if n:
            s.text(x + fw / 2, 54, n, size=5.8 if fw > 18 else 4.8, weight=700, fill=tc)
        lab = '0–64' if n.startswith('Data') else str(b)
        label(s, x + fw / 2, 72, lab, size=5.4)
        x += fw
    label(s, 20, 82, 'bits per field (data drawn shortened)', anchor='start', size=5.4)
    # brackets
    def bracket(xa, xb, y, t, col=C['teal']):
        s.path(f'M{xa},{y + 4} L{xa},{y} L{xb},{y} L{xb},{y + 4}', col, 0.8)
        label(s, (xa + xb) / 2, y - 3, t, size=5.6, fill=col)
    bx = lambda bits: x0 + bits / total * w
    bracket(bx(0) + 2, bx(13), 30, 'arbitration field: ID + RTR')
    bracket(bx(13) + 2, bx(19), 30, 'control')
    bracket(bx(0) + 2, bx(58), 18, 'bit stuffing applies from SOF to the end of the CRC', C['red'])
    bracket(bx(58), bx(61), 30, 'delimiters', C['muted'])
    # bit stream
    tail = '101' + '1111111' + '111'
    bits = EX_BITS + tail
    names = ['SOF'] + ['ID'] * 11 + ['RTR', 'IDE', 'r0'] + ['DLC'] * 4 + ['D'] * 16 + ['CRC'] * 15
    # map stuffed stream to field labels
    lab, j = [], 0
    for i in range(len(EX_BITS)):
        if i in EX_STUFF:
            lab.append('stuff')
        else:
            lab.append(names[j]); j += 1
    lab += ['del', 'ACK', 'del'] + ['EOF'] * 7 + ['IFS'] * 3
    bw = 530 / len(bits)
    y0 = 150
    colk = {'SOF': 'idle', 'ID': 'ok', 'RTR': 'ok', 'IDE': 'work', 'r0': 'work', 'DLC': 'work', 'D': 'run', 'CRC': 'lock',
            'del': 'idle', 'ACK': 'wait', 'EOF': 'idle', 'IFS': 'idle', 'stuff': 'bad'}
    pts = []
    for i, (b, l) in enumerate(zip(bits, lab)):
        xx = 50 + i * bw
        fill, stroke, tc = KIND[colk[l]]
        s.rect(xx, y0 - 22, bw, 14, fill, stroke, sw=0.4, rx=0)
        s.text(xx + bw / 2, y0 - 12, b, size=5.6, mono=True, fill=tc, weight=700 if l == 'stuff' else 400)
        lvl = y0 + (4 if b == '1' else 24)
        pts += [(xx, lvl), (xx + bw, lvl)]
    poly(s, pts, C['ink'], 1.0)
    label(s, 46, y0 + 6, 'recessive', anchor='end', size=5.2)
    label(s, 46, y0 + 26, 'dominant', anchor='end', size=5.2)
    for i in EX_STUFF:
        xx = 50 + i * bw + bw / 2
        arrow(s, xx, y0 + 62, xx, y0 + 28, 'r')
    label(s, 50 + 15 * bw, y0 + 70, 'stuff bit after five 0s', size=5.6, fill=C['red'])
    label(s, 50 + 30 * bw + 14, y0 + 70, 'stuff bit after five 0s', size=5.6, fill=C['red'])
    groups = [(0, 1, 'SOF'), (1, 12, 'ID 0x0C4'), (12, 16, 'RTR IDE r0 (+stuff)'), (16, 20, 'DLC 2'), (20, 37, 'B8 0B (+stuff)'),
              (37, 52, 'CRC 0x692F'), (52, 55, 'del ACK del'), (55, 62, 'EOF'), (62, 65, 'IFS')]
    for a, b, t in groups:
        xa, xb = 50 + a * bw, 50 + b * bw
        s.line(xa + 0.5, y0 + 32, xb - 0.5, y0 + 32, C['muted'], 0.6)
        if a in (12, 52):
            label(s, (xa + xb) / 2, y0 + 50, t.split(' (')[0], size=4.8)
        else:
            label(s, (xa + xb) / 2, y0 + 41, t, size=5.2)
    label(s, 300, 112, 'Example: ID 0x0C4, 2 data bytes B8 0B (30.00 km/h). 50 bits SOF..CRC + 2 stuff bits + 13 = 65 bit times = 130 µs at 500 kbit/s',
          size=6, fill=C['ink'], weight=700)
    return s.render()


# ---------------------------------------------------------------- 4.2 arbitration (dynamic)
@fig('canarb')
def _():
    s = Svg(600, 230, 'f42', 'CAN arbitration, bit by bit, for three nodes', svg_id='canarb-svg')
    s.raw('<g id="canarb-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 4.3 bit timing
@fig('canbit')
def _():
    s = Svg(600, 220, 'f43', 'One CAN bit divided into time quanta, and why the propagation segment limits bus length')
    x0, w, tq = 110, 460, 16
    q = w / tq
    segs = [('SYNC', 1, 'idle'), ('PROP_SEG', 6, 'wait'), ('PHASE_SEG1', 7, 'run'), ('PHASE_SEG2', 2, 'lock')]
    x = x0
    for n, k, kind in segs:
        fill, stroke, tc = KIND[kind]
        s.rect(x, 34, k * q, 22, fill, stroke, sw=0.8, rx=1)
        s.text(x + k * q / 2, 48, n, size=5.8 if k > 1 else 4.6, weight=700, fill=tc)
        x += k * q
    for i in range(tq + 1):
        s.line(x0 + i * q, 56, x0 + i * q, 60, C['muted'], 0.5)
    sp = x0 + 14 * q
    s.line(sp, 24, sp, 200, C['red'], 1.2)
    label(s, sp, 20, 'sample point 87.5 % (14 of 16 tq)', fill=C['red'], weight=700)
    label(s, x0 + w / 2, 72, '500 kbit/s: bit time 2 µs = 16 time quanta of 125 ns', size=6)
    label(s, x0 - 4, 49, 'one bit', anchor='end', size=6, weight=700, fill=C['ink'])
    # lanes: A sends, seen at B, B's dominant seen back at A
    rows = [('A drives its bit', 0, C['ink']), ('arrives at B (40 m)', 0.35, C['teal']),
            ("B's dominant back at A", 0.7, C['amber'])]
    for i, (t, d, col) in enumerate(rows):
        y = 100 + i * 30
        label(s, x0 - 4, y + 9, t, anchor='end', size=5.8, fill=col, weight=700)
        xa = x0 + d / 2.0 * w
        s.rect(xa, y, w * 0.98 - (xa - x0) + 6, 14, KIND['work'][0], col, sw=0.9, rx=1)
        if d:
            s.line(x0, y + 7, xa, y + 7, col, 0.8, dash='2 2')
            label(s, (x0 + xa) / 2, y - 2, f'{d * 1000:.0f} ns', size=5.4, fill=col)
    label(s, x0 + w / 2 + 40, 200, 'Arbitration works only if the round trip (cable 2 × 5 ns/m plus two transceiver loops) ends before the sample point',
          size=5.8, fill=C['ink'])
    label(s, x0 + w / 2 + 40, 210, 'so that every node samples the same bus value in the same bit: 1 Mbit/s ≈ 40 m, 500 kbit/s ≈ 100 m, 125 kbit/s ≈ 500 m',
          size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.4 error confinement
@fig('canerr')
def _():
    s = Svg(600, 190, 'f44', 'CAN fault confinement: error counters move a node between error-active, error-passive and bus-off')
    st = [(100, 'Error active', ['sends active error flags', '(6 dominant bits)'], 'ok'),
          (300, 'Error passive', ['sends passive flags', '(6 recessive), waits', 'an extra 8 bits to send'], 'wait'),
          (500, 'Bus off', ['disconnected from', 'the bus, sends nothing'], 'bad')]
    for x, t, rows, k in st:
        s.box(x - 55, 40, 110, 64, t, rows, kind=k, size=6.2)
    arrow(s, 157, 64, 243, 64, 'm')
    label(s, 200, 58, 'TEC > 127 or REC > 127', size=5.4)
    arrow(s, 243, 84, 157, 84, 'g')
    label(s, 200, 94, 'TEC ≤ 127 and REC ≤ 127', size=5.4)
    arrow(s, 357, 72, 443, 72, 'r')
    label(s, 400, 66, 'TEC > 255', size=5.6, fill=C['red'])
    s.path('M500,105 C500,132 100,132 100,106', C['green'], 1.0, arrow='g', dash='4 2')
    label(s, 300, 146, 'after 128 × 11 consecutive recessive bits (and usually a software request): counters reset', size=5.8, fill=C['green_d'])
    label(s, 300, 166, 'Transmit error: TEC + 8.  Receive error: REC + 1 (+ 8 if this node saw the error first).  Each success: − 1.',
          size=6, fill=C['ink'])
    label(s, 300, 178, 'A node that keeps causing errors raises its own TEC 8 times faster than others raise theirs, so the faulty node removes itself.',
          size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.1 CAN FD frame and two bit rates
@fig('fdframe')
def _():
    s = Svg(600, 250, 'f51', 'CAN FD frame with bit-rate switch, and 64 bytes over classic CAN versus CAN FD on a time axis')
    fields = [('SOF', 1, 'idle'), ('ID 11', 4, 'ok'), ('RRS', 1, 'ok'), ('IDE', 1, 'work'), ('FDF', 1, 'work'),
              ('res', 1, 'work'), ('BRS', 1.4, 'bad'), ('ESI', 1.2, 'work'), ('DLC', 2, 'work'), ('Data 0–64 bytes', 14, 'run'),
              ('SBC', 2, 'lock'), ('CRC 17/21', 5, 'lock'), ('del', 1.2, 'idle'), ('ACK', 1.2, 'wait'), ('del', 1.2, 'idle'),
              ('EOF', 3, 'idle')]
    tot = sum(f[1] for f in fields)
    x, w = 20, 560
    xs = []
    for n, b, k in fields:
        fw = b / tot * w
        fill, stroke, tc = KIND[k]
        s.rect(x, 44, fw, 22, fill, stroke, sw=0.8, rx=1.5)
        s.text(x + fw / 2, 58, n, size=5.6 if fw > 16 else 4.6, weight=700, fill=tc)
        xs.append(x)
        x += fw
    xb = xs[6] + (fields[6][1] / tot * w) * 0.8
    xc = xs[12] + (fields[12][1] / tot * w) * 0.8
    s.rect(xb, 36, xc - xb, 38, 'none', C['red'], sw=1.0, rx=2, extra=' stroke-dasharray="3 2"')
    label(s, (20 + xb) / 2, 32, 'nominal rate (e.g. 500 kbit/s)', size=5.8)
    label(s, (xb + xc) / 2, 32, 'data rate (e.g. 2–8 Mbit/s)', size=5.8, fill=C['red'], weight=700)
    label(s, (xc + 580) / 2, 32, 'nominal rate', size=5.8)
    label(s, xb, 84, 'switch at the sample point of BRS', size=5.4, fill=C['red'])
    label(s, xc, 84, 'back at the CRC delimiter', size=5.4, fill=C['red'])
    # time axis comparison
    T = 1800.0
    X = lambda t: 70 + t / T * 500
    y = 120
    label(s, 66, y + 10, 'Classic CAN', anchor='end', size=6, weight=700, fill=C['ink'])
    label(s, 66, y + 19, '8 frames × 8 B', anchor='end', size=5.4)
    for i in range(8):
        s.rect(X(i * 222), y, X(222) - X(0) - 1, 16, KIND['work'][0], C['ink'], sw=0.6, rx=1)
        s.rect(X(i * 222 + 38), y + 3, X(128) - X(0), 10, KIND['run'][0], C['teal'], sw=0.5, rx=1)
    label(s, X(1776) + 4, y + 11, '1776 µs', anchor='start', size=6, weight=700)
    y2 = 160
    label(s, 66, y2 + 10, 'CAN FD', anchor='end', size=6, weight=700, fill=C['ink'])
    label(s, 66, y2 + 19, '1 frame × 64 B', anchor='end', size=5.4)
    s.rect(X(0), y2, X(34) - X(0), 16, KIND['ok'][0], C['green'], sw=0.6, rx=1)
    s.rect(X(34), y2, X(274.5) - X(0), 16, KIND['run'][0], C['teal'], sw=0.6, rx=1)
    s.rect(X(308.5), y2, X(26) - X(0), 16, KIND['idle'][0], C['line'], sw=0.6, rx=1)
    label(s, X(334.5) + 4, y2 + 11, '≈ 335 µs at 500 kbit/s / 2 Mbit/s,  ≈ 129 µs with an 8 Mbit/s data phase', anchor='start', size=6, weight=700)
    s.line(X(0), 196, X(1800), 196, C['muted'], 0.7, arrow='a')
    for t in range(0, 1801, 300):
        s.line(X(t), 194, X(t), 198, C['muted'], 0.6)
        label(s, X(t), 206, f'{t} µs', size=5.6)
    label(s, 300, 226, 'Teal: payload. Arbitration, acknowledgement and end of frame stay slow because every node must see every bit within one bit time.',
          size=5.8, fill=C['ink'])
    label(s, 300, 237, 'Times without stuff bits (worst-case dynamic stuffing adds about 20 %). Computed in experiments/netnumbers.py.',
          size=5.6, fill=C['muted'])
    return s.render()


@fig('fdcalc')
def _():
    s = Svg(600, 170, 'f52', 'CAN and CAN FD frame time calculator', svg_id='fdcalc-svg')
    s.raw('<g id="fdcalc-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 6.1 LIN
@fig('lin')
def _():
    s = Svg(600, 200, 'f61', 'LIN frame: the commander sends the header, one responder sends the response; a schedule table repeats')
    fields = [('Break ≥ 13 bits', 13, 'ink'), ('del', 1.5, 'idle'), ('Sync 0x55', 10, 'work'), ('PID', 10, 'ok'),
              ('Data 1', 10, 'run'), ('Data 2', 10, 'run'), ('…', 6, 'run'), ('Data n ≤ 8', 10, 'run'), ('Checksum', 10, 'lock')]
    tot = sum(f[1] for f in fields)
    x, w = 30, 540
    for n, b, k in fields:
        fw = b / tot * w
        if k == 'ink':
            s.rect(x, 50, fw, 22, C['navy_bg'], C['ink'], sw=0.9, rx=1.5)
            s.text(x + fw / 2, 64, n, size=5.8, weight=700)
        else:
            fill, stroke, tc = KIND[k]
            s.rect(x, 50, fw, 22, fill, stroke, sw=0.8, rx=1.5)
            s.text(x + fw / 2, 64, n, size=5.8 if fw > 20 else 5, weight=700, fill=tc)
        x += fw
    hx = 30 + (13 + 1.5 + 10 + 10) / tot * w
    s.path(f'M30,44 L30,40 L{hx},40 L{hx},44', C['ink'], 0.8)
    label(s, (30 + hx) / 2, 36, 'header: always sent by the commander', size=6, fill=C['ink'], weight=700)
    s.path(f'M{hx + 2},44 L{hx + 2},40 L570,40 L570,44', C['teal'], 0.8)
    label(s, (hx + 572) / 2, 36, 'response: sent by the one node that owns this ID', size=6, fill=C['teal_d'], weight=700)
    label(s, 300, 86, 'Each byte is a UART character: start bit, 8 data bits LSB first, stop bit. PID = 6-bit ID + 2 parity bits.', size=5.8)
    label(s, 300, 96, 'Typical 19.2 kbit/s: a frame with 8 data bytes takes about 6 ms including the allowed 40 % gaps.', size=5.8)
    # schedule
    y = 130
    label(s, 30, y - 8, 'Schedule table, 10 ms slots, repeated forever by the commander:', anchor='start', size=6, weight=700, fill=C['ink'])
    slots = [('0x10 mirror pos.', 'run'), ('0x11 switch panel', 'run'), ('0x20 window motor', 'ok'), ('0x10 mirror pos.', 'run'),
             ('0x30 rain sensor', 'run'), ('0x3C diag request', 'wait')]
    for i, (t, k) in enumerate(slots):
        fill, stroke, tc = KIND[k]
        xx = 30 + i * 90
        s.rect(xx, y, 86, 18, fill, stroke, sw=0.7, rx=2)
        s.text(xx + 43, y + 12, t, size=5.6, fill=tc, weight=600)
        label(s, xx, y + 28, f'{i * 10} ms', size=5.4, anchor='start')
    label(s, 300, 186, 'No arbitration and no collisions: timing is fully determined by the schedule. Cheap single wire, 12 V levels, up to 16 nodes, 40 m.',
          size=5.8, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 6.2 FlexRay
@fig('flexray')
def _():
    s = Svg(600, 200, 'f62', 'FlexRay communication cycle: static TDMA slots, dynamic minislots, symbol window and network idle time')
    x0, w = 30, 540
    parts = [('Static segment: fixed slots, one owner each', 0.55, 'run'), ('Dynamic segment: minislots', 0.30, 'wait'),
             ('SW', 0.04, 'lock'), ('NIT', 0.11, 'idle')]
    x = x0
    for n, frac, k in parts:
        fill, stroke, tc = KIND[k]
        s.rect(x, 40, frac * w, 24, fill, stroke, sw=0.9, rx=2)
        s.text(x + frac * w / 2, 55, n, size=5.8, weight=700, fill=tc)
        x += frac * w
    label(s, x0 + w / 2, 30, 'one communication cycle, typically 1–5 ms; 64 cycles form the cycle counter 0..63', size=6, fill=C['ink'], weight=700)
    # static slots
    sx, sw_ = x0, 0.55 * w / 10
    owners = ['ESC', 'EPS', 'ESC', 'Damper', 'ADAS', 'EPS', '—', 'Engine', 'ADAS', '—']
    for i, o in enumerate(owners):
        k = 'idle' if o == '—' else 'run'
        fill, stroke, tc = KIND[k]
        s.rect(sx + i * sw_ + 1, 86, sw_ - 2, 20, fill, stroke, sw=0.6, rx=1)
        s.text(sx + i * sw_ + sw_ / 2, 94, f'slot {i + 1}', size=4.6, fill=tc)
        s.text(sx + i * sw_ + sw_ / 2, 102, o, size=5, fill=tc, weight=700)
    s.line(x0, 64, x0, 86, C['muted'], 0.5, dash='2 2')
    s.line(x0 + 0.55 * w, 64, x0 + 0.55 * w, 86, C['muted'], 0.5, dash='2 2')
    dx = x0 + 0.55 * w
    mw = 0.30 * w
    s.rect(dx + 1, 86, mw * 0.42, 20, KIND['wait'][0], C['amber'], sw=0.6, rx=1)
    s.text(dx + mw * 0.21, 99, 'frame ID 40 sent', size=5, fill=C['amber_d'], weight=700)
    for i in range(10):
        xx = dx + mw * 0.44 + i * mw * 0.056
        s.rect(xx, 86, mw * 0.05, 20, C['grey_bg'], C['line'], sw=0.5, rx=0.5)
    label(s, dx + mw * 0.72, 114, 'empty minislots pass quickly', size=5.2)
    label(s, x0 + 0.275 * w, 118, 'TDMA: a frame always appears in the same slot of the same cycle, so latency is fixed', size=5.6)
    # channels
    for i, (ch, t) in enumerate([('Channel A', 'twisted pair, 10 Mbit/s'), ('Channel B', 'second pair: redundancy or more bandwidth')]):
        y = 140 + i * 22
        label(s, x0, y + 9, ch, anchor='start', size=6, weight=700, fill=C['ink'])
        s.line(x0 + 50, y + 6, x0 + 520, y + 6, C['teal'] if i == 0 else C['violet'], 2.0)
        label(s, x0 + 285, y + 2, t, size=5.6)
    label(s, 300, 192, 'All nodes share a global time (clock correction in the NIT); bus guardians stop a node from talking outside its slots.',
          size=5.8, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 7.1 full duplex on one pair
@fig('t1duplex')
def _():
    s = Svg(600, 210, 'f71', 'Full-duplex transmission on one twisted pair: hybrid and echo canceller in 100BASE-T1 and 1000BASE-T1 PHYs')
    for x, nm in ((20, 'PHY in ECU A'), (400, 'PHY in ECU B')):
        s.rect(x, 30, 180, 140, C['grey_bg'], C['ink'], sw=0.9, rx=5)
        label(s, x + 90, 44, nm, size=7, weight=700, fill=C['ink'])
    # A side
    s.box(30, 56, 60, 26, 'TX', ['PAM3 symbols'], kind='run', size=5.6)
    s.box(30, 128, 60, 30, 'RX', ['− echo estimate'], kind='ok', size=5.6)
    s.box(110, 88, 60, 32, 'Hybrid', ['joins TX/RX', 'on one pair'], kind='work', size=5.6)
    s.box(36, 94, 50, 22, 'Echo canc.', [], kind='lock', size=5.4)
    arrow(s, 90, 69, 120, 88, 't')
    arrow(s, 120, 121, 90, 140, 'g')
    arrow(s, 60, 82, 60, 94, 'm')
    arrow(s, 60, 116, 60, 128, 'm')
    # B side mirrored
    s.box(510, 56, 60, 26, 'TX', ['PAM3 symbols'], kind='run', size=5.6)
    s.box(510, 128, 60, 30, 'RX', ['− echo estimate'], kind='ok', size=5.6)
    s.box(430, 88, 60, 32, 'Hybrid', ['joins TX/RX', 'on one pair'], kind='work', size=5.6)
    s.box(514, 94, 50, 22, 'Echo canc.', [], kind='lock', size=5.4)
    arrow(s, 510, 69, 480, 88, 't')
    arrow(s, 480, 121, 510, 140, 'g')
    arrow(s, 540, 82, 540, 94, 'm')
    arrow(s, 540, 116, 540, 128, 'm')
    # pair
    pts1, pts2 = [], []
    for i in range(0, 101):
        x = 172 + i * 2.56
        pts1.append((x, 100 + 4 * math.sin(i / 3.0)))
        pts2.append((x, 100 - 4 * math.sin(i / 3.0)))
    poly(s, pts1, C['teal'], 1.2)
    poly(s, pts2, C['amber'], 1.2)
    label(s, 300, 84, 'one unshielded twisted pair, up to 15 m (100 Ω)', size=6, weight=700, fill=C['ink'])
    arrow(s, 240, 120, 360, 120, 't')
    arrow(s, 360, 130, 240, 130, 't')
    label(s, 300, 143, 'both directions at the same time;', size=5.8)
    label(s, 300, 152, 'each receiver subtracts its own echo', size=5.8)
    # PAM3 inset
    y = 186
    levels = [1, 0, -1, -1, 0, 1, 0, 1, -1, 0, 0, 1]
    pts = []
    for i, l in enumerate(levels):
        pts += [(220 + i * 14, y - l * 7), (234 + i * 14, y - l * 7)]
    poly(s, pts, C['ink'], 1.0)
    label(s, 214, y + 2, 'PAM3: −1, 0, +1', anchor='end', size=5.8, weight=700, fill=C['ink'])
    label(s, 396, y - 3, '100BASE-T1: 66.7 MBd, 3 bits per 2 symbols', anchor='start', size=5.6)
    label(s, 396, y + 6, '1000BASE-T1: 750 MBd with Reed-Solomon FEC', anchor='start', size=5.6)
    return s.render()


# ---------------------------------------------------------------- 7.2 PLCA
@fig('plca')
def _():
    s = Svg(600, 200, 'f72', '10BASE-T1S multidrop with PLCA: a beacon starts each cycle and every node gets one transmit opportunity')
    s.line(40, 50, 560, 50, C['teal'], 2.4)
    label(s, 300, 40, 'one unshielded pair, all nodes on it (at least 25 m, 8 nodes or more)', size=6, fill=C['ink'])
    nodes = [(80, 'Node 0', 'coordinator'), (200, 'Node 1', 'door module'), (320, 'Node 2', 'seat module'), (440, 'Node 3', 'mirror'),
             (530, 'Node 4', 'switch panel')]
    for x, n, t in nodes:
        s.line(x, 50, x, 62, C['teal'], 1.2)
        s.box(x - 34, 62, 68, 26, n, [t], kind='ok' if n == 'Node 0' else 'work', size=5.6)
    T = 300.0
    X = lambda t: 50 + t / T * 510
    y = 120
    seq = [('B', 6, 'bad'), ('TO 0: frame', 60, 'run'), ('TO 1', 10, 'idle'), ('TO 2: frame', 80, 'run'), ('TO 3', 10, 'idle'),
           ('TO 4', 10, 'idle'), ('B', 6, 'bad'), ('TO 0', 10, 'idle'), ('TO 1: frame', 50, 'run'), ('TO 2', 10, 'idle'),
           ('TO 3', 10, 'idle'), ('TO 4: frame', 35, 'run')]
    a = 0
    for n, d, k in seq:
        fill, stroke, tc = KIND[k]
        s.rect(X(a), y, X(a + d) - X(a), 18, fill, stroke, sw=0.6, rx=1)
        s.text((X(a) + X(a + d)) / 2, y + 12, n, size=5.6 if d > 20 else 4.6, fill=tc, weight=700)
        a += d
    s.line(X(0), y - 8, X(192), y - 8, C['muted'], 0.6, arrow='a', start_arrow=True)
    label(s, X(96), y - 11, 'one PLCA cycle', size=5.6)
    label(s, X(3), y + 30, 'B = beacon from node 0; empty opportunities drawn wider than they are', anchor='start', size=5.4)
    label(s, 300, 190, 'A node may send only in its own transmit opportunity (TO); an unused opportunity lasts a few bit times. No collisions,',
          size=5.8, fill=C['ink'])
    label(s, 300, 199, 'bounded latency, and the bus stays fully usable under load — the property that lets 10BASE-T1S replace CAN at the edge.',
          size=5.8, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 7.3 Ethernet frame with VLAN
@fig('ethframe')
def _():
    s = Svg(600, 250, 'f73', 'Ethernet frame with an IEEE 802.1Q VLAN tag, its priority field, and the headers inside the payload')
    fields = [('Preamble', 7, 'idle'), ('SFD', 1, 'idle'), ('Destination MAC', 6, 'work'), ('Source MAC', 6, 'work'),
              ('802.1Q tag', 4, 'bad'), ('Type', 2, 'work'), ('Payload 42–1500', 22, 'run'), ('FCS', 4, 'lock'), ('IFG', 6, 'idle')]
    tot = sum(f[1] for f in fields)
    x, w = 20, 560
    pos = {}
    for n, b, k in fields:
        fw = b / tot * w
        fill, stroke, tc = KIND[k]
        s.rect(x, 40, fw, 24, fill, stroke, sw=0.8, rx=1.5)
        s.text(x + fw / 2, 55, n, size=5.8 if fw > 26 else 5, weight=700, fill=tc)
        lab = {'Payload 42–1500': '42–1500', 'IFG': '12'}.get(n, str(b))
        label(s, x + fw / 2, 74, lab + ' B', size=5.4)
        pos[n] = (x, fw)
        x += fw
    label(s, 300, 28, 'On the wire: 7 + 1 + 6 + 6 + 4 + 2 + payload + 4 + 12 byte times; the overhead is 42 bytes per frame', size=6, weight=700,
          fill=C['ink'])
    # tag zoom
    tx, tw = pos['802.1Q tag']
    zx, zw, zy = 60, 300, 110
    s.path(f'M{tx},{64} L{zx},{zy}', C['red'], 0.6, dash='2 2')
    s.path(f'M{tx + tw},{64} L{zx + zw},{zy}', C['red'], 0.6, dash='2 2')
    tag = [('TPID = 0x8100', 16, 'bad'), ('PCP', 3, 'wait'), ('D', 1, 'idle'), ('VLAN ID (VID)', 12, 'ok')]
    xx = zx
    for n, b, k in tag:
        fw = b / 32 * zw
        fill, stroke, tc = KIND[k]
        s.rect(xx, zy, fw, 22, fill, stroke, sw=0.8, rx=1.5)
        s.text(xx + fw / 2, zy + 14, n, size=5.8, weight=700, fill=tc)
        label(s, xx + fw / 2, zy + 31, f'{b}', size=5.4)
        xx += fw
    label(s, zx, zy + 46, 'PCP: priority 0–7, mapped to one of up to 8 queues in each switch port', anchor='start', size=5.8,
          fill=C['amber_d'])
    label(s, zx, zy + 56, 'VID: up to 4094 virtual LANs, used to separate traffic classes and security domains', anchor='start',
          size=5.8, fill=C['green_d'])
    label(s, zx, zy + 66, 'DEI: frame may be dropped first under congestion', anchor='start', size=5.8)
    # payload zoom
    px, pw = pos['Payload 42–1500']
    qx, qw, qy = 380, 200, 110
    s.path(f'M{px},{64} L{qx},{qy}', C['teal'], 0.6, dash='2 2')
    s.path(f'M{px + pw},{64} L{qx + qw},{qy}', C['teal'], 0.6, dash='2 2')
    inner = [('IPv4 20', 20, 'work'), ('UDP 8', 10, 'work'), ('SOME/IP 16', 16, 'ok'), ('data', 40, 'run')]
    tot2 = sum(i[1] for i in inner)
    xx = qx
    for n, b, k in inner:
        fw = b / tot2 * qw
        fill, stroke, tc = KIND[k]
        s.rect(xx, qy, fw, 22, fill, stroke, sw=0.8, rx=1.5)
        s.text(xx + fw / 2, qy + 14, n, size=5.6, weight=700, fill=tc)
        xx += fw
    label(s, qx, qy + 34, 'a typical service message: 44 bytes of headers', anchor='start', size=5.6)
    label(s, qx, qy + 43, 'before the first byte of data', anchor='start', size=5.6)
    rows = [('Largest frame (1500 B payload + tag)', '1542 byte times', '123.4 µs at 100 Mbit/s', '12.3 µs at 1 Gbit/s'),
            ('Smallest frame (42 B payload + tag)', '84 byte times', '6.7 µs', '0.67 µs')]
    for i, r in enumerate(rows):
        y = 214 + i * 12
        label(s, 20, y, r[0], anchor='start', size=5.8, weight=700, fill=C['ink'])
        label(s, 230, y, r[1], anchor='start', size=5.8)
        label(s, 330, y, r[2], anchor='start', size=5.8)
        label(s, 460, y, r[3], anchor='start', size=5.8)
    return s.render()


@fig('tsn')
def _():
    s = Svg(600, 220, 'f74', 'Worst-case latency of a control frame through Ethernet switches', svg_id='tsn-svg')
    s.raw('<g id="tsn-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 8 signal path stepper
@fig('sigpath')
def _():
    s = Svg(600, 230, 'f81', 'Following one signal from a wheel-speed sensor to the perception software and a brake request back',
            svg_id='sigpath', cls='g-dim')
    s.raw('<style>#sigpath [data-step]:not(.on) .hl{opacity:0}</style>')
    nodes = {
        'esc': (20, 70, 100, 70, 'ESC', ['wheel-speed sensors', 'compute speed', 'every 10 ms']),
        'zone': (190, 70, 110, 70, 'Zone controller', ['CAN FD controller,', 'PDU router, switch', 'port, 1722 / SOME/IP']),
        'hpc': (380, 50, 200, 110, 'Central compute', []),
    }
    for k, (x, y, w, h, t, rows) in nodes.items():
        if k == 'hpc':
            s.rect(x, y, w, h, C['grey_bg'], C['line'], sw=0.9, rx=5)
            label(s, x + 8, y + 12, t, anchor='start', size=7, weight=700, fill=C['ink'])
        else:
            s.box(x, y, w, h, t, rows, kind='work', size=6)
    s.box(392, 70, 80, 34, 'Switch', ['in the HPC'], kind='work', size=5.8)
    s.box(488, 66, 82, 42, 'Middleware', ['SOME/IP or DDS', 'deserialise'], kind='work', size=5.8)
    s.box(430, 116, 140, 34, 'Perception and AEB', ['ego-motion, braking'], kind='work', size=5.8)
    s.line(120, 92, 190, 92, C['amber'], 2.0)
    label(s, 155, 86, 'CAN FD', size=5.8, fill=C['amber_d'], weight=700)
    s.line(300, 92, 392, 92, C['teal'], 2.4)
    label(s, 346, 86, '1000BASE-T1', size=5.8, fill=C['teal_d'], weight=700)
    s.line(472, 87, 488, 87, C['teal'], 1.4)
    s.line(529, 108, 529, 116, C['teal'], 1.4)
    steps = [
        (1, [(15, 62, 110, 86)], 'sample, compute, write signal VehSpeed into a PDU', 70, 172),
        (2, [(118, 78, 76, 22)], 'frame 0x0C4 wins arbitration, ~0.3–1.6 ms', 155, 172),
        (3, [(185, 62, 120, 86)], 'unpack signal, repack into an Ethernet PDU', 245, 182),
        (4, [(298, 78, 98, 22), (387, 65, 90, 44)], 'VLAN priority queue, 2 links at 1 Gbit/s, ~30 µs', 340, 172),
        (5, [(483, 61, 92, 52), (425, 111, 150, 44)], 'event delivered to the subscriber, value + timestamp', 500, 182),
        (6, [(15, 62, 110, 86), (118, 78, 76, 22), (185, 62, 120, 86), (298, 78, 98, 22), (387, 65, 90, 44), (425, 111, 150, 44)],
         'brake request back: E2E-protected, highest CAN priority, every 10 ms', 300, 214),
    ]
    for st, rects, t, tx, ty in steps:
        s.g(st)
        for (x, y, w, h) in rects:
            s.raw(f'<rect class="hl" x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="none" stroke="{C["red"]}" stroke-width="1.6"/>')
        s.raw(f'<g class="hl">')
        label(s, tx, ty, t, size=6.2, fill=C['red'], weight=700)
        s.raw('</g>')
        s.end()
    s.g(6)
    s.raw('<g class="hl">')
    s.path('M500,150 C500,200 70,200 70,140', C['red'], 1.4, arrow='r', dash='4 2')
    s.raw('</g>')
    s.end()
    label(s, 300, 30, 'Signal world (left) meets service world (right) in the zone controller', size=6.4, fill=C['ink'], weight=700)
    return s.render()


# ---------------------------------------------------------------- 10.1 cable cross-sections
@fig('cables')
def _():
    s = Svg(600, 200, 'f101', 'Cross-sections of automotive data cables: coax, unshielded and shielded twisted pair, star quad')
    cx = [85, 230, 375, 515]
    cy = 80
    # coax
    x = cx[0]
    s.circle(x, cy, 38, '#5b6678', '#5b6678', 0.8)
    s.circle(x, cy, 33, '#d9dee5', C['ink'], 0.6)
    for a in range(0, 360, 12):
        s.circle(x + 33 * math.cos(math.radians(a)), cy + 33 * math.sin(math.radians(a)), 1.6, '#b07a3a', '#8a5a26', 0.3)
    s.circle(x, cy, 30, '#f6f2e6', C['line'], 0.6)
    s.circle(x, cy, 6, '#c98b46', '#8a5a26', 0.8)
    # UTP
    x = cx[1]
    s.circle(x, cy, 30, '#5b6678', '#5b6678', 0.8)
    s.circle(x, cy, 26, '#eef1f5', C['line'], 0.6)
    for dx, col in ((-11, C['teal']), (11, C['amber'])):
        s.circle(x + dx, cy, 10, col, col, 0.6)
        s.circle(x + dx, cy, 4.5, '#c98b46', '#8a5a26', 0.6)
    # STP
    x = cx[2]
    s.circle(x, cy, 34, '#5b6678', '#5b6678', 0.8)
    s.circle(x, cy, 30, '#d9dee5', C['ink'], 0.6)
    for a in range(0, 360, 12):
        s.circle(x + 30 * math.cos(math.radians(a)), cy + 30 * math.sin(math.radians(a)), 1.5, '#b07a3a', '#8a5a26', 0.3)
    s.circle(x, cy, 27, '#eef1f5', C['line'], 0.6)
    for dx, col in ((-11, C['teal']), (11, C['amber'])):
        s.circle(x + dx, cy, 10, col, col, 0.6)
        s.circle(x + dx, cy, 4.5, '#c98b46', '#8a5a26', 0.6)
    # star quad
    x = cx[3]
    s.circle(x, cy, 36, '#5b6678', '#5b6678', 0.8)
    s.circle(x, cy, 32, '#d9dee5', C['ink'], 0.6)
    for a in range(0, 360, 12):
        s.circle(x + 32 * math.cos(math.radians(a)), cy + 32 * math.sin(math.radians(a)), 1.5, '#b07a3a', '#8a5a26', 0.3)
    s.circle(x, cy, 29, '#eef1f5', C['line'], 0.6)
    for (dx, dy), col in (((-12, 0), C['teal']), ((12, 0), C['teal']), ((0, -12), C['amber']), ((0, 12), C['amber'])):
        s.circle(x + dx, cy + dy, 8, col, col, 0.6)
        s.circle(x + dx, cy + dy, 3.5, '#c98b46', '#8a5a26', 0.6)
    texts = [('Coax, 50 Ω', ['centre conductor, dielectric,', 'foil + braid shield, jacket', 'FAKRA, HFM, MATE-AX',
                              'SerDes video + power, antennas']),
             ('Unshielded twisted pair', ['two wires twisted together,', 'balance cancels noise', 'CAN, 100BASE-T1, 10BASE-T1S',
                                          'impedance ≈ 100–120 Ω']),
             ('Shielded twisted pair', ['pair inside foil and braid', 'longer or faster links',
                                        '1000BASE-T1 (40 m), multi-gig', 'H-MTD, shielded MATEnet']),
             ('Star quad (HSD)', ['four wires, two diagonal pairs', 'cross each other at 90°',
                                  'LVDS, USB, Ethernet, SerDes', 'HSD connector, 100 Ω'])]
    for x, (t, rows) in zip(cx, texts):
        label(s, x, 136, t, size=6.6, weight=700, fill=C['ink'])
        for i, r in enumerate(rows):
            label(s, x, 148 + i * 10, r, size=5.7, fill=C['muted'] if i < 2 else C['teal_d'])
    return s.render()


@fig('eye')
def _():
    s = Svg(600, 220, 'f111', 'Eye diagram of a serial link: loss closes the eye, equalisation reopens it', svg_id='eye-svg')
    s.raw('<g id="eye-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 11.3 ground offset
@fig('ground')
def _():
    s = Svg(600, 210, 'f113', 'Ground offset between two ECUs: a single-ended signal sees it as an error, a differential pair as common mode')
    # chassis
    s.rect(20, 170, 560, 14, '#e6e9ee', C['muted'], sw=0.8, rx=2)
    label(s, 170, 180, 'vehicle body / chassis: return path for many amperes', size=6, fill=C['ink'])
    s.box(40, 40, 110, 70, 'ECU A', ['sends a signal', 'relative to its', 'own ground GND_A'], kind='work', size=6)
    s.box(450, 40, 110, 70, 'ECU B', ['receives relative to', 'its own ground GND_B'], kind='work', size=6)
    s.box(250, 110, 100, 34, 'Blower motor', ['20 A to chassis'], kind='wait', size=6)
    for x in (95, 505, 300):
        s.line(x, 110 if x != 300 else 144, x, 170, C['ink'], 1.2)
    label(s, 95, 160, 'GND_A', size=5.8, weight=700)
    label(s, 505, 160, 'GND_B', size=5.8, weight=700)
    arrow(s, 320, 176, 470, 176, 'm', 1.2)
    label(s, 400, 196, '20 A × 50 mΩ of body and wiring = 1 V between GND_A and GND_B', size=6, fill=C['amber_d'], weight=700)
    # single ended
    s.line(150, 55, 450, 55, C['red'], 1.2)
    label(s, 300, 50, 'single-ended wire: B sees signal + 1 V offset (and every current change as noise)', size=5.8, fill=C['red'])
    s.line(150, 80, 450, 80, C['teal'], 1.2)
    s.line(150, 88, 450, 88, C['teal'], 1.2)
    label(s, 300, 76, 'differential pair: both wires shift by 1 V together', size=5.8, fill=C['teal_d'])
    label(s, 300, 100, 'B looks only at the difference, so the offset is common mode and disappears', size=5.8, fill=C['teal_d'])
    return s.render()


# ---------------------------------------------------------------- 12.2 supply disturbances
@fig('supply')
def _():
    s = Svg(600, 220, 'f122', 'Supply voltage seen by a 12 V ECU: cold crank and load dump')
    def panel(px, w, title, ymax, pts, ticks, xt, note):
        top, h = 34, 140
        X = lambda t: px + t / xt[-1] * w
        Y = lambda v: top + h - v / ymax * h
        s.line(px, top + h, px + w, top + h, C['muted'], 0.7, arrow='a')
        s.line(px, top + h, px, top - 4, C['muted'], 0.7, arrow='a')
        for v in ticks:
            s.line(px, Y(v), px + w, Y(v), C['line'], 0.4, dash='2 2')
            label(s, px - 3, Y(v) + 2, f'{v} V', anchor='end', size=5.4)
        for t in xt:
            label(s, X(t), top + h + 9, f'{t:g}', size=5.4)
        for col, sw, dash, ps in pts:
            poly(s, [(X(t), Y(v)) for t, v in ps], col, sw, dash=dash)
        label(s, px + w / 2, top - 12, title, size=6.6, weight=700, fill=C['ink'])
        for i, n in enumerate(note):
            label(s, px + w / 2, top + h + 22 + i * 9, n, size=5.6)
    crank = [(0, 12.6), (0.05, 12.6), (0.06, 4.5), (0.075, 4.5), (0.1, 6.5)]
    t = 0.1
    while t < 1.0:
        crank += [(t + 0.025, 7.5), (t + 0.05, 6.5)]
        t += 0.05
    crank += [(1.1, 9.5), (1.3, 13.8), (1.6, 14.2)]
    panel(50, 220, 'Cold crank (start-stop warm cranks are milder)', 16, [(C['red'], 1.3, None, crank),
          (C['green'], 0.9, '4 2', [(0, 9), (1.6, 9)])], [4, 8, 12, 16], [0, 0.4, 0.8, 1.2, 1.6],
          ['time in seconds', 'green: typical lower limit of full function (9 V)', 'below it: defined behaviour, often reset-free survival'])
    ld = [(0, 14)] + [(0.01 + i * 0.01, 14 + 87 * math.exp(-(i * 0.01) / 0.12)) for i in range(0, 50)] + [(0.6, 14)]
    clamp = [(0, 14), (0.01, 35), (0.3, 35), (0.33, 14), (0.6, 14)]
    panel(350, 220, 'Load dump (battery disconnected while charging)', 110, [(C['red'], 1.0, '3 2', ld), (C['amber'], 1.4, None, clamp)],
          [14, 35, 60, 100], [0, 0.2, 0.4, 0.6],
          ['time in seconds', 'dashed: unsuppressed, up to ~100 V for up to 400 ms', 'solid: with central clamping, about 35 V'])
    return s.render()


# ---------------------------------------------------------------- 12.3 ECU power front end
@fig('frontend')
def _():
    s = Svg(600, 230, 'f123', 'Power path inside a camera or ADAS ECU from the vehicle connector to the SoC rails')
    chain = [('Connector', ['KL30 battery', 'KL31 ground', 'KL15 wake'], 'idle'),
             ('Reverse', ['polarity', 'ideal diode', '(MOSFET)'], 'work'),
             ('TVS + filter', ['clamps pulses,', 'π-filter keeps', 'noise inside'], 'work'),
             ('Bulk caps', ['hold-up for', 'short dropouts'], 'work'),
             ('Pre-regulator', ['wide-input buck', '3–40 V in → 5 V', '2.1 MHz switching'], 'run'),
             ('PMIC', ['bucks + LDOs,', 'sequencing,', 'power-good'], 'run')]
    x = 12
    for i, (t, rows, k) in enumerate(chain):
        s.box(x, 40, 84, 60, t, rows, kind=k, size=5.6)
        if i:
            arrow(s, x - 12, 70, x - 1, 70, 'k')
        x += 96
    rails = [('0.8 V CPU/NPU core, 20–40 A', 'ok'), ('1.1 V LPDDR, 1.8 V I/O', 'ok'), ('3.3 V flash, PHYs, sensors', 'ok')]
    for i, (t, k) in enumerate(rails):
        s.box(470, 116 + i * 26, 120, 22, None, [t], kind=k, size=5.6)
        s.path(f'M{512},100 L512,{127 + i * 26} L470,{127 + i * 26}' if False else f'M532,100 L532,{116 + i * 26}', C['green'], 0.9)
    s.box(250, 128, 180, 46, 'Safety supervisor', ['window over/under-voltage monitors on each rail,',
                                                  'watchdog for the safety MCU, reset and safe-state output'],
          kind='lock', size=5.6)
    arrow(s, 470, 150, 432, 150, 'm', dash='3 2')
    s.box(30, 128, 180, 46, 'Camera power (Power over Coax)', ['current-limited high-side switch per camera,',
                                                              'short/open detection, 1–3 W per camera'], kind='wait', size=5.6)
    s.path('M246,100 L246,116 L120,116 L120,126', C['amber'], 1.0, arrow='m')
    label(s, 300, 200, 'Every block is there because of one requirement: reverse battery, ISO 7637 pulses and load dump, conducted emissions (CISPR 25),',
          size=5.8, fill=C['ink'])
    label(s, 300, 210, 'cold crank, the SoC\'s strict rail sequence, and ISO 26262 monitoring of the supply that the safety argument depends on.',
          size=5.8, fill=C['ink'])
    label(s, 300, 26, 'Switching at 2.1 MHz keeps the converter\'s harmonics above the AM radio band (0.53–1.7 MHz)', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 12.6 thermal chain
@fig('thermal')
def _():
    s = Svg(600, 160, 'f126', 'Thermal resistance chain from the SoC die to the air around a passively cooled ECU')
    nodes = [('Junction', 130, 'bad'), ('Case', 124, 'wait'), ('Housing', 115, 'wait'), ('Ambient', 85, 'ok')]
    res = [('θJC 0.2 K/W', 6), ('TIM 0.3 K/W', 9), ('housing → air 1.0 K/W', 30)]
    xs = [60, 213, 366, 520]
    for i, ((n, t, k), x) in enumerate(zip(nodes, xs)):
        s.box(x - 40, 44, 80, 40, n, [f'{t} °C'], kind=k, size=6.4)
        if i < 3:
            r, dt = res[i]
            mx = (x + xs[i + 1]) / 2
            zig = [(x + 40, 64)]
            for j in range(8):
                zig.append((mx - 32 + j * 8 + 4, 58 if j % 2 == 0 else 70))
            zig.append((xs[i + 1] - 40, 64))
            poly(s, zig, C['ink'], 1.0)
            label(s, mx, 50, r, size=5.8, weight=700, fill=C['ink'])
            label(s, mx, 86, f'drop {dt} K', size=5.6)
    arrow(s, 60, 110, 520, 110, 'r', 1.4)
    label(s, 290, 122, '30 W of heat flows through every resistance: ΔT = P × θ', size=6.2, fill=C['red'], weight=700)
    label(s, 290, 138, 'Total 1.5 K/W at 85 °C ambient gives 130 °C at the junction: 5 K above a 125 °C limit. Allowed power: (125 − 85) / 1.5 = 26.7 W.',
          size=6, fill=C['ink'])
    label(s, 290, 150, 'Options: better heat path (fins, heat spreader, liquid cooling), lower ambient (mounting place), or less power (throttling).',
          size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 13.1 topologies
@fig('topo')
def _():
    s = Svg(600, 200, 'f131', 'Network topologies in a car: bus, star, daisy chain, ring and multidrop')
    pw = 116
    def node(x, y, k='work'):
        fill, stroke, tc = KIND[k]
        s.circle(x, y, 6, fill, stroke, 0.9)
    titles = ['Bus (CAN, LIN)', 'Star (switched Ethernet)', 'Daisy chain', 'Ring (redundant)', 'Multidrop (10BASE-T1S)']
    notes = [['cheap, broadcast,', 'one wire fault can', 'take all nodes down'],
             ['point-to-point links,', 'switch is a single', 'point of failure'],
             ['switch in every ECU,', 'short wires, latency', 'adds per hop'],
             ['two ways round:', 'survives one break', '(FRER, 802.1CB)'],
             ['one pair, PLCA', 'round robin, cheap', 'Ethernet at the edge']]
    for i, t in enumerate(titles):
        x0 = 6 + i * (pw + 2)
        cx, cy = x0 + pw / 2, 80
        s.rect(x0, 26, pw, 160, C['grey_bg'], C['line'], sw=0.6, rx=4)
        label(s, cx, 40, t, size=6.2, weight=700, fill=C['ink'])
        if i == 0 or i == 4:
            col = C['amber'] if i == 0 else C['teal']
            s.line(x0 + 10, cy, x0 + pw - 10, cy, col, 2.0)
            for j in range(5):
                x = x0 + 18 + j * 20
                s.line(x, cy, x, cy + (14 if j % 2 else -14), col, 1.0)
                node(x, cy + (14 if j % 2 else -14))
            s.rect(x0 + 8, cy - 3, 3, 6, C['ink'], C['ink'], rx=0)
            s.rect(x0 + pw - 11, cy - 3, 3, 6, C['ink'], C['ink'], rx=0)
        elif i == 1:
            for a in range(6):
                x, y = cx + 34 * math.cos(a * math.pi / 3), cy + 28 * math.sin(a * math.pi / 3)
                s.line(cx, cy, x, y, C['teal'], 1.4)
                node(x, y)
            node(cx, cy, 'run')
        elif i == 2:
            for j in range(5):
                x = x0 + 16 + j * 21
                if j:
                    s.line(x - 21 + 6, cy, x - 6, cy, C['teal'], 1.4)
                node(x, cy, 'run')
        else:
            pts = [(cx + 32 * math.cos(a * math.pi / 3 + 0.5), cy + 28 * math.sin(a * math.pi / 3 + 0.5)) for a in range(6)]
            poly(s, pts + [pts[0]], C['teal'], 1.4)
            for x, y in pts:
                node(x, y, 'run')
        for j, n in enumerate(notes[i]):
            label(s, cx, 136 + j * 10, n, size=5.6)
    return s.render()


# ---------------------------------------------------------------- 13.2 zonal bandwidth budget
@fig('zonal')
def _():
    s = Svg(600, 300, 'f132', 'Worked bandwidth budget of a zonal architecture: loads on each zone uplink and the camera links')
    s.box(230, 120, 140, 64, 'Central compute', ['2 SoCs, Ethernet switch,', '7 SerDes inputs, safety MCU'], kind='run', size=6)
    zones = [('Front zone', 300, 50, 150, ['imaging radar 255 · lidar 163', '2 corner radars 17', 'USS, CAN FD, LIN 4']),
             ('Rear zone', 300, 262, 150, ['2 corner radars 17', 'USS, CAN FD, LIN 4']),
             ('Left zone', 70, 152, 110, ['body CAN FD, LIN 4', 'doors on T1S 1']),
             ('Right zone', 530, 152, 110, ['body CAN FD, LIN 4', 'doors on T1S 1'])]
    loads = {'Front zone': 438.7, 'Rear zone': 21.0, 'Left zone': 5.0, 'Right zone': 5.0}
    for n, x, y, w, rows in zones:
        s.box(x - w / 2, y - 25, w, 50, n, rows, kind='ok', size=5.6)
    links = {'Front zone': ((300, 75), (300, 120)), 'Rear zone': ((300, 184), (300, 237)),
             'Left zone': ((125, 152), (230, 152)), 'Right zone': ((370, 152), (475, 152))}
    for n, (pa, pb) in links.items():
        s.line(pa[0], pa[1], pb[0], pb[1], C['teal'], 2.4)
        load = loads[n]
        frac = load / 1000
        if pa[0] == pb[0]:
            bx, by = 310, (pa[1] + pb[1]) / 2 - 4
        else:
            bx, by = (pa[0] + pb[0]) / 2 - 30, 160
        s.rect(bx, by, 60, 7, C['paper'], C['line'], sw=0.6, rx=1)
        hot = frac > 0.3
        s.rect(bx, by, max(60 * frac, 1.2), 7, C['amber_bg'] if hot else C['green_bg'], C['amber'] if hot else C['green'], sw=0.6, rx=1)
        t = f'{load:.0f} Mbit/s, {frac * 100:.0f} % of 1 Gbit/s' if load >= 10 else f'{load:.0f} Mbit/s'
        if pa[0] == pb[0]:
            label(s, bx + 64, by + 6.5, t, anchor='start', size=5.6, weight=700, fill=C['ink'])
        else:
            label(s, bx + 30, by - 13, t, size=5.6, weight=700, fill=C['ink'])
    # cameras
    cams = [('8 MP front', 3.0), ('3 MP left', 1.06), ('3 MP right', 1.06), ('3 MP rear', 1.06), ('3 MP front-left', 1.06),
            ('3 MP front-right', 1.06), ('3 MP rear-wide', 1.06)]
    for i, (n, g) in enumerate(cams):
        y = 205 + i * 12
        s.circle(26, y, 3.6, C['violet_bg'], C['violet'], 0.8)
        label(s, 34, y + 2, f'{n}  {g:.2f} Gbit/s', anchor='start', size=5.4, fill=C['violet'])
        s.path(f'M118,{y} C190,{y} 220,{186 - i * 2} 240,{184 - i * 0}', C['violet'], 0.7)
    label(s, 20, 194, 'Cameras: raw video on 7 SerDes coax links', anchor='start', size=5.8, weight=700, fill=C['violet'])
    s.box(462, 226, 132, 50, 'Other direction, on demand', ['actuator requests, configuration: tiny', 'software update to zones:',
                                                                  'best effort, parked, rate-limited'], kind='idle', size=5.4)
    label(s, 300, 292, 'Backbone into the central computer ≈ 470 Mbit/s; the cameras add ≈ 9.4 Gbit/s that never touch Ethernet.',
          size=6.2, fill=C['ink'], weight=700)
    label(s, 300, 12, 'All figures include Ethernet, IP, UDP and middleware overhead (experiments/netnumbers.py)', size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 13.3 latency chain
@fig('latency')
def _():
    s = Svg(600, 220, 'f133', 'Worst-case age of the vehicle-speed signal when the perception software reads it')
    lanes = ['ESC task', 'CAN bus', 'Zone gateway', 'Ethernet', 'Middleware', 'Consumer']
    tl = Timeline(s, lanes, x0=86, y0=30, lane_h=18, gap=8, t0=0, t1=50, x1=585)
    tl.seg(0, 0, 10, 'up to 10 ms old', 'wait')
    tl.seg(1, 10, 11.62, '', 'run')
    tl.seg(2, 11.62, 12.82, '', 'work')
    tl.seg(3, 12.82, 12.85, '', 'run')
    tl.seg(4, 12.85, 13.15, '', 'work')
    tl.seg(5, 13.15, 46.5, 'waits for the next 30 fps processing cycle: up to 33.3 ms', 'idle')
    for lane, t, txt in [(1, 11.62, '1.62 ms (response-time analysis)'), (2, 12.82, '1.2 ms routing task'),
                         (3, 12.85, '2 links ≈ 0.03 ms'), (4, 13.15, '0.3 ms')]:
        tl.s.text(tl.x(t) + 4, tl.y(lane) + 12, txt, size=5.8, anchor='start', fill=C['ink'])
    tl.axis([0, 10, 20, 30, 40, 50], ' ms')
    s.text(300, 208, 'The network adds about 3 ms; the producer and consumer cycles add up to 43 ms. Timestamps, not fast buses, fix this.',
           size=6.2, weight=700)
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8') if (HERE / 'interactive.js').exists() else ''
