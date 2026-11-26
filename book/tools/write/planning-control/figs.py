import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from svglib import Svg, Timeline, C, KIND

FIGS = {}
def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco

SJ = json.loads((HERE / 'experiments' / 'search.json').read_text())
MJ = json.loads((HERE / 'experiments' / 'mpc.json').read_text())

def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()

def poly(pts):
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)

def quintic(D, T, t):
    u = min(max(t / T, 0), 1); return D * (10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5)

def car(s, x, y, w=14, h=7, fill=C['teal'], label=None, lsize=5.8, ldy=-5):
    s.rect(x - w / 2, y - h / 2, w, h, fill=fill, stroke='none', rx=1.5)
    if label: s.text(x, y + ldy, label, size=lsize, fill=fill)

# ------------------------------------------------------------------ 1.1 the stack
@fig('stack')
def _():
    s = Svg(600, 290, 'f11', 'The driving stack as a chain of questions, with typical update rates, look-ahead and output of each layer')
    rows = [('Localization', 'Where exactly am I?', '50–200 Hz out', 'now', 'pose + covariance in map frame', 'run'),
            ('Perception, world model', 'What is around me?', '10–30 Hz', 'now (50–150 ms old)', 'objects, lanes, free space, signs', 'run'),
            ('Prediction', 'What will the others do?', '10 Hz', '3–8 s', 'trajectories with probabilities', 'run'),
            ('Route planning', 'Which roads and lanes?', 'on change', 'whole trip, km', 'lane-level route', 'work'),
            ('Behaviour planning', 'Which manoeuvre now?', '1–10 Hz', '5–15 s', 'manoeuvre, target lane and gap', 'work'),
            ('Motion planning', 'Which exact trajectory?', '10–20 Hz', '5–8 s', 'x, y, v, a over time', 'work'),
            ('Control', 'Which command, now?', '50–100 Hz', '0.5–2 s', 'steering angle/torque, accel request', 'wait'),
            ('Actuators', 'Make it happen', '100–1000 Hz', '—', 'wheel angle, brake pressure, torque', 'idle')]
    for x, t in [(250, 'typical rate'), (335, 'looks ahead'), (470, 'output')]:
        s.text(x, 16, t, size=6.6, weight=700, fill=C['muted'], anchor='start')
    for i, (name, q, rate, hor, outp, kind) in enumerate(rows):
        y = 24 + i * 33
        s.box(20, y, 210, 26, name, [q], kind=kind, size=6.2, tsize=7)
        s.text(250, y + 16, rate, size=6.4, anchor='start')
        s.text(335, y + 16, hor, size=6.4, anchor='start')
        s.text(470, y + 16, outp, size=6.2, anchor='start', fill=C['muted'])
        if i < len(rows) - 1:
            s.line(125, y + 26, 125, y + 33, C['muted'], 0.9, arrow='a')
    s.path('M 232 37 C 245 37 245 288 232 288', C['line'], 0.8)
    s.text(16, 287, ' ', size=6)
    return s.render()

# ------------------------------------------------------------------ 1.2 lane change timeline
@fig('timeline')
def _():
    s = Svg(600, 210, 'f12', 'Timeline of one automated lane change on a motorway, layer by layer')
    tl = Timeline(s, ['Route', 'Behaviour', 'Prediction', 'Motion', 'Control', 'Vehicle'], x0=78, y0=14, lane_h=20, gap=7, t0=0, t1=10, x1=590)
    tl.seg(0, 0, 10, 'route: stay on motorway 12 km, no exit soon (recomputed only on change)', kind='idle', size=6)
    tl.seg(1, 0, 1.0, 'keep lane', kind='idle', size=6)
    tl.seg(1, 1.0, 3.0, 'prepare: indicate, check gap', kind='wait', size=6)
    tl.seg(1, 3.0, 8.0, 'execute lane change', kind='run', size=6)
    tl.seg(1, 8.0, 10, 'keep lane', kind='idle', size=6)
    tl.seg(2, 0, 10, 'every 100 ms: slow car ahead, fast car in target lane, 5 s ahead', kind='work', size=6)
    tl.seg(3, 0, 10, 'every 100 ms: new 6 s trajectory, about 100 replans for one manoeuvre', kind='work', size=6)
    tl.seg(4, 0, 10, 'every 10 ms: steering and acceleration request (1000 commands)', kind='run', size=6)
    tl.seg(5, 0, 3.0, 'in lane', kind='idle', size=6)
    tl.seg(5, 3.0, 8.0, 'lateral 0 → 3.5 m, peak 0.8 m/s²', kind='ok', size=6)
    tl.seg(5, 8.0, 10, 'in new lane', kind='idle', size=6)
    tl.mark(1, 1.0, 'slow car: decide', color=C['amber_d'])
    tl.mark(1, 3.0, 'gap accepted', color=C['teal_d'])
    tl.axis([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], unit=' s', y=tl.bottom() + 12)
    return s.render()

# ------------------------------------------------------------------ 2.1 localization architecture
@fig('locarch')
def _():
    s = Svg(600, 225, 'f21', 'Localization architecture: sensors feed an error-state filter that is corrected by map matching')
    ins = [('GNSS receiver', ['position, velocity, 1–10 Hz', 'RTK/PPP: cm–dm, else m'], 'work'),
           ('IMU', ['accel + gyro, 100–1000 Hz', 'drifts: bias, scale'], 'work'),
           ('Wheel speeds, steering', ['speed, yaw rate, 50–100 Hz', 'slip, tyre radius error'], 'work'),
           ('Camera', ['lane lines, signs, poles', 'lateral offset, heading'], 'work'),
           ('Lidar / radar', ['scan vs prior map', 'ICP / NDT match'], 'work')]
    for i, (t, r, k) in enumerate(ins):
        y = 10 + i * 42
        s.box(15, y, 150, 36, t, r, kind=k, size=5.9, tsize=6.7)
        s.line(165, y + 18, 235 if i in (0, 1, 2) else 245, 66 if i in (0, 1, 2) else 160, C['muted'], 0.8, arrow='a')
    s.box(237, 38, 150, 62, 'Fusion filter', ['error-state EKF', 'predict with IMU + wheels', 'correct with GNSS, map match'], kind='run', size=6, tsize=7.2)
    s.box(247, 135, 140, 50, 'Map matching', ['match lanes / landmarks', 'to HD map → pose fix'], kind='wait', size=6, tsize=7)
    s.box(247, 196, 140, 24, 'HD map tile', [], kind='idle', size=6, tsize=6.6)
    s.line(317, 196, 317, 185, C['muted'], 0.8, arrow='a')
    s.line(312, 135, 312, 100, C['amber'], 1.0, arrow='m')
    s.text(318, 121, 'correction', size=5.8, anchor='start', fill=C['amber_d'])
    s.line(330, 100, 330, 135, C['muted'], 0.8, arrow='a', dash='3 2')
    s.text(336, 112, 'prior pose', size=5.8, anchor='start', fill=C['muted'])
    s.box(430, 30, 155, 80, 'Localization output', ['pose x, y, z, roll, pitch, yaw', 'velocity, yaw rate', 'covariance (how sure)', 'integrity / status flag', 'timestamp'], kind='ok', size=6, tsize=7)
    s.line(387, 69, 430, 69, C['teal'], 1.1, arrow='t')
    s.box(430, 135, 155, 50, 'Consumers', ['planning (map frame)', 'AR navigation, perception'], kind='idle', size=6, tsize=7)
    s.line(507, 110, 507, 135, C['muted'], 0.8, arrow='a')
    return s.render()

# ------------------------------------------------------------------ 2.2 error ellipses
@fig('locerr')
def _():
    s = Svg(600, 170, 'f22', 'Localization error ellipses from the experiment: what each correction source constrains')
    cfg = [('GNSS + odometry', 'GNSS noise white (the filter\'s', 'assumption)', 0.29, 0.26, 0.26, 0.32),
           ('GNSS + odometry', 'real GNSS: errors correlated', 'over ~20 s', 0.77, 0.96, 0.26, 0.32),
           ('+ lane markings', 'camera lateral offset 20 Hz', '', 0.76, 0.05, 0.26, 0.07),
           ('+ lane markings + signs', 'sign every 150 m', '', 0.67, 0.05, 0.25, 0.07)]
    k = 26  # px per metre
    for i, (t, a, b, lo, la, slo, sla) in enumerate(cfg):
        x0 = 10 + i * 147; cx, cy = x0 + 70, 82
        s.text(cx, 14, t, size=6.8, weight=700)
        s.text(cx, 24, a, size=5.9, fill=C['muted'])
        if b: s.text(cx, 32, b, size=5.9, fill=C['muted'])
        s.rect(x0 + 2, cy - 1.75 * k, 136, 3.5 * k, fill=C['grey_bg'], stroke='none', rx=0)
        s.line(x0 + 2, cy - 1.75 * k, x0 + 138, cy - 1.75 * k, C['muted'], 0.8)
        s.line(x0 + 2, cy + 1.75 * k, x0 + 138, cy + 1.75 * k, C['muted'], 0.8)
        s.rect(cx - 2.35 * k, cy - 0.95 * k, 4.7 * k, 1.9 * k, fill='none', stroke=C['line'], sw=0.8, rx=3)
        s.raw(f'<ellipse cx="{cx}" cy="{cy}" rx="{max(lo*k,1.5):.1f}" ry="{max(la*k,1.2):.1f}" fill="{C["teal"]}" fill-opacity="0.25" stroke="{C["teal"]}" stroke-width="1.2"/>')
        s.raw(f'<ellipse cx="{cx}" cy="{cy}" rx="{slo*k:.1f}" ry="{sla*k:.1f}" fill="none" stroke="{C["red"]}" stroke-width="0.9" stroke-dasharray="2.5 2"/>')
        s.text(cx, 145, f'actual RMS: along {lo:.2f} m, across {la:.2f} m', size=5.9)
        s.text(cx, 155, f'filter believes: {slo:.2f} m / {sla:.2f} m', size=5.9, fill=C['red'])
    s.line(20, 164, 46, 164, C['muted'], 0.8, arrow='a'); s.text(50, 166, 'direction of travel; lane 3.5 m, car outline 4.7 × 1.9 m', size=5.8, anchor='start', fill=C['muted'])
    return s.render()

# ------------------------------------------------------------------ 3.1 lane graph
@fig('lanegraph')
def _():
    s = Svg(600, 175, 'f31', 'Lane-level map: lanelets on the road and the routing graph built from them')
    y1, y2, y3, y4 = 40, 60, 80, 100
    s.text(160, 16, 'Lanelets on the road (driving direction →)', size=6.8, weight=700)
    s.rect(20, y1, 280, 40, fill=C['grey_bg'], stroke='none', rx=0)
    s.path(f'M 120 {y3} L 205 {y3} L 205 {y4} L 135 {y4} Z', C['grey_bg'], 0, fill=C['grey_bg'])
    s.path(f'M 205 {y3} L 300 {y4+40} L 300 {y4+60} L 205 {y4} Z', C['grey_bg'], 0, fill=C['grey_bg'])
    s.line(20, y1, 300, y1, C['muted'], 1)
    s.line(20, y2, 300, y2, C['muted'], 0.8, dash='5 4')
    s.path(f'M 20 {y3} L 120 {y3} L 135 {y4} L 205 {y4} L 300 {y4+60}', C['muted'], 1)
    s.line(135, y3, 205, y3, C['muted'], 0.8, dash='5 4')
    s.line(205, y3, 300, y3, C['muted'], 1)
    s.path(f'M 205 {y3} L 300 {y4+40}', C['muted'], 1)
    for x in (120, 205):
        s.line(x, y1, x, y3 if x == 120 else y4, C['line'], 0.6, dash='1.5 2')
    for lab, x, y in [('A1', 70, 52), ('A2', 70, 72), ('B1', 162, 52), ('B2', 162, 72), ('B3', 170, 92), ('C1', 255, 52), ('C2', 255, 72), ('X3', 262, 124)]:
        s.text(x, y, lab, size=6.6, weight=700, fill=C['ink'])
    s.text(160, 166, 'solid line between C2 and X3: no lane change (gore area)', size=5.9, fill=C['muted'])
    s.text(470, 16, 'Routing graph (lanelet = node)', size=6.8, weight=700)
    P = {'A1': (360, 50), 'A2': (360, 92), 'B1': (440, 50), 'B2': (440, 92), 'B3': (440, 134), 'C1': (530, 50), 'C2': (530, 92), 'X3': (530, 134)}
    for a, b in [('A1', 'B1'), ('B1', 'C1'), ('A2', 'B2'), ('B2', 'C2'), ('B3', 'X3')]:
        (xa, ya), (xb, yb) = P[a], P[b]
        s.line(xa + 11, ya, xb - 12, yb, C['ink'], 1.0, arrow='k')
    for a, b in [('A1', 'A2'), ('B1', 'B2'), ('C1', 'C2'), ('B2', 'B3')]:
        (xa, ya), (xb, yb) = P[a], P[b]
        s.line(xa, ya + 11, xb, yb - 12, C['amber'], 1.0, arrow='m', dash='3 2', start_arrow=(a != 'B2'))
    for n, (x, y) in P.items():
        s.circle(x, y, 10, fill=C['navy_bg'] if n != 'X3' else C['green_bg'], stroke=C['ink'], sw=0.9)
        s.text(x, y + 2.3, n, size=6.4, weight=700)
    s.text(560, 137, 'exit', size=6, anchor='start', fill=C['green_d'])
    s.line(345, 160, 365, 160, C['ink'], 1.0, arrow='k'); s.text(369, 162, 'successor (cost = length)', size=5.9, anchor='start')
    s.line(470, 160, 490, 160, C['amber'], 1.0, arrow='m', dash='3 2'); s.text(494, 162, 'lane change (penalty)', size=5.9, anchor='start')
    return s.render()

# ------------------------------------------------------------------ 4.1 Frenet frame
@fig('frenet')
def _():
    s = Svg(600, 200, 'f41', 'Frenet frame: positions along a curved lane expressed as arc length s and lateral offset d')
    s.text(150, 14, 'Cartesian (map) frame', size=6.8, weight=700)
    cx, cy = 150, 330
    def arc(r, a0=-130, a1=-50, n=40):
        return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    for r, dash, col in [(290, None, C['muted']), (272, '5 4', C['muted']), (254, None, C['muted'])]:
        s.path(poly(arc(r)), col, 0.9, dash=dash)
    s.path(poly(arc(281)), C['teal'], 1.4)
    s.text(42, 128, 'reference line (lane centre)', size=5.9, anchor='start', fill=C['teal_d'])
    a = math.radians(-100)
    px, py = cx + 281 * math.cos(a), cy + 281 * math.sin(a)
    qx, qy = cx + 263 * math.cos(a), cy + 263 * math.sin(a)
    s.path(poly(arc(281, -130, -100)), C['amber'], 2.0)
    s.circle(px, py, 2, fill=C['amber'], stroke='none')
    s.line(px, py, qx, qy, C['red'], 1.1, arrow='r')
    s.raw(f'<rect x="{qx-7}" y="{qy-3.5}" width="14" height="7" rx="1.5" fill="{C["red"]}" transform="rotate({-10:.1f} {qx:.1f} {qy:.1f})"/>')
    s.text(qx + 14, qy + 11, 'other car', size=5.9, fill=C['red'], anchor='start')
    s.text(px - 50, py - 8, 's = 52 m along the lane', size=5.9, fill=C['amber_d'])
    s.text(qx + 14, qy + 2, 'd = 1.8 m', size=5.9, fill=C['red'], anchor='start')
    e = math.radians(-118); ex, ey = cx + 281 * math.cos(e), cy + 281 * math.sin(e)
    s.raw(f'<rect x="{ex-7}" y="{ey-3.5}" width="14" height="7" rx="1.5" fill="{C["teal"]}" transform="rotate({-35:.1f} {ex:.1f} {ey:.1f})"/>')
    s.text(ex + 2, ey + 16, 'ego, s = 0', size=5.9, fill=C['teal_d'])
    s.line(300, 100, 330, 100, C['muted'], 1, arrow='a')
    s.text(450, 14, 'Frenet frame: the lane straightened', size=6.8, weight=700)
    X = lambda sv: 345 + sv * 3.4; Y = lambda d: 120 - d * 12
    s.rect(345, Y(5.25), 240, 42 + 42, fill=C['grey_bg'], stroke='none', rx=0)
    for d, dash in [(-1.75, None), (1.75, '5 4'), (5.25, None)]:
        s.line(345, Y(d), 585, Y(d), C['muted'], 0.9, dash=dash)
    s.line(345, Y(0), 585, Y(0), C['teal'], 1.3)
    s.line(X(0), Y(0), X(52), Y(0), C['amber'], 2.0)
    car(s, X(0), Y(0), fill=C['teal'])
    car(s, X(52), Y(1.8), fill=C['red'])
    s.line(X(52), Y(0), X(52), Y(1.8) + 4, C['red'], 1.0, arrow='r')
    s.text(X(26), Y(0) + 12, 's (m, along the lane)', size=5.9, fill=C['amber_d'])
    s.text(X(52) + 6, Y(0.9), 'd', size=6.2, fill=C['red'], anchor='start')
    s.text(465, 160, 'lane keeping = keep d ≈ 0; lane change = move d from 0 to 3.5 m', size=5.9, fill=C['muted'])
    s.text(465, 170, 'longitudinal and lateral motion can be planned separately', size=5.9, fill=C['muted'])
    return s.render()

# ------------------------------------------------------------------ 5.1 prediction
@fig('predict')
def _():
    s = Svg(600, 195, 'f51', 'Multimodal prediction of one car and the error of two simple physics models for a car that starts a lane change')
    s.text(150, 14, 'One car, three hypotheses (5 s ahead)', size=6.8, weight=700)
    X = lambda sv: 25 + sv * 2.0; Y = lambda d: 120 - d * 14
    s.rect(25, Y(5.25), 250, 7 * 14, fill=C['grey_bg'], stroke='none', rx=0)
    for d, dash in [(-1.75, None), (1.75, '5 4'), (5.25, None)]:
        s.line(25, Y(d), 275, Y(d), C['muted'], 0.9, dash=dash)
    s.text(150, Y(-1.75) + 10, 'its current lane', size=5.8, fill=C['muted'])
    modes = [('keep lane 0.62', 0, 125, C['teal']), ('change left 0.30', 3.5, 120, C['amber']), ('brake for exit 0.08', 0, 70, C['violet'])]
    for lab, D, L_, col in modes:
        pts = [(X(10 + L_ * i / 30), Y(quintic(D, 1, i / 30))) for i in range(31)]
        s.path(poly(pts), col, 1.4)
        for i in (10, 20, 30):
            x, y = pts[i]
            r = 2 + i * 0.12
            s.raw(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{r*1.8:.1f}" ry="{r*0.7:.1f}" fill="{col}" fill-opacity="0.12" stroke="{col}" stroke-width="0.5"/>')
        s.text(pts[-1][0] + (0 if L_ < 100 else -2), pts[-1][1] + (11 if L_ < 100 else (-6 if D else -6)), lab, size=5.9, fill=col, anchor='middle' if L_ < 100 else 'end')
    car(s, X(10), Y(0), fill=C['ink'])
    s.text(X(10), Y(0) + 12, 'now', size=5.8, fill=C['ink'])
    s.text(150, 182, 'ellipses grow with time: uncertainty along each mode', size=5.9, fill=C['muted'])
    # right: error bars
    s.text(450, 14, 'Error after the car has started to move over (1 s in)', size=6.8, weight=700)
    data = [(1, 0.91, 0.37), (2, 2.19, 1.11), (3, 3.09, 1.48), (4, 3.30, 1.15)]
    x0, y0, k = 345, 160, 30
    s.line(x0, y0, 585, y0, C['muted'], 0.8); s.line(x0, y0, x0, 40, C['muted'], 0.8)
    for v in (1, 2, 3):
        s.line(x0, y0 - v * k, 585, y0 - v * k, C['line'], 0.4, dash='2 2'); s.text(x0 - 4, y0 - v * k + 2, f'{v} m', size=5.8, anchor='end', fill=C['muted'])
    for i, (h, a, b) in enumerate(data):
        bx = x0 + 18 + i * 58
        s.rect(bx, y0 - a * k, 18, a * k, fill=C['red_bg'], stroke=C['red'], sw=0.8, rx=0)
        s.rect(bx + 20, y0 - b * k, 18, b * k, fill=C['teal_bg'], stroke=C['teal'], sw=0.8, rx=0)
        s.text(bx + 19, y0 + 9, f'{h} s ahead', size=5.9)
    s.rect(352, 38, 8, 6, fill=C['red_bg'], stroke=C['red'], sw=0.8, rx=0); s.text(364, 43.5, 'constant velocity along the lane', size=5.9, anchor='start')
    s.rect(352, 50, 8, 6, fill=C['teal_bg'], stroke=C['teal'], sw=0.8, rx=0); s.text(364, 55.5, 'constant velocity along its heading', size=5.9, anchor='start')
    s.text(465, 182, 'lateral error of the predicted position (lane change 3.5 m in 5 s)', size=5.9, fill=C['muted'])
    return s.render()

# ------------------------------------------------------------------ 6.1 planning layers
@fig('layers')
def _():
    s = Svg(600, 200, 'f61', 'Route, behaviour and motion planning: what each layer outputs, how far it looks and how often it runs')
    hdr = [('Route planning', 'road graph, km ahead, on change', 15), ('Behaviour planning', 'scene, 5–15 s, 1–10 Hz', 215), ('Motion planning', 'trajectory, 5–8 s, 10–20 Hz', 415)]
    for t, sub, x in hdr:
        s.box(x, 8, 170, 30, t, [sub], kind='work', size=6, tsize=7.2)
    # route: graph
    nodes = {'A': (35, 70), 'B': (85, 55), 'C': (90, 110), 'D': (140, 80), 'E': (150, 140), 'F': (170, 60)}
    edges = [('A', 'B'), ('A', 'C'), ('B', 'D'), ('C', 'D'), ('C', 'E'), ('D', 'F'), ('E', 'F')]
    best = {('A', 'B'), ('B', 'D'), ('D', 'F')}
    for a, b in edges:
        (xa, ya), (xb, yb) = nodes[a], nodes[b]
        s.line(xa, ya, xb, yb, C['teal'] if (a, b) in best else C['line'], 2.0 if (a, b) in best else 1.0)
    for n, (x, y) in nodes.items():
        s.circle(x, y, 3.2, fill=C['ink'] if n in 'AF' else C['paper'], stroke=C['ink'], sw=0.8)
    s.text(35, 84, 'start', size=5.8); s.text(170, 52, 'goal', size=5.8)
    s.lines(100, 162, ['Output: sequence of roads and lanes', 'Dijkstra / A* / contraction hierarchies', 'cost = time, tolls, lane changes'], size=5.9, fill=C['muted'])
    # behaviour: two lanes with gaps
    X = lambda sv: 220 + sv * 1.6; Y = lambda d: 105 - d * 12
    s.rect(220, Y(5.25), 160, 84, fill=C['grey_bg'], stroke='none', rx=0)
    for d, dash in [(-1.75, None), (1.75, '5 4'), (5.25, None)]:
        s.line(220, Y(d), 380, Y(d), C['muted'], 0.9, dash=dash)
    car(s, X(10), Y(0), fill=C['teal']); car(s, X(45), Y(0), fill=C['amber'], label='slow')
    car(s, X(5), Y(3.5), fill=C['red']); car(s, X(75), Y(3.5), fill=C['red'])
    s.rect(X(20), Y(3.5) - 6, X(62) - X(20), 12, fill='none', stroke=C['teal'], sw=1.0, rx=2, extra='stroke-dasharray="3 2"')
    s.text(X(41), Y(3.5) - 9, 'target gap', size=5.8, fill=C['teal_d'])
    s.lines(300, 162, ['Output: "change left into this gap"', 'state machine, rules, cost of options', 'traffic rules and route needs'], size=5.9, fill=C['muted'])
    # motion: trajectory with time ticks
    X2 = lambda sv: 420 + sv * 1.6; Y2 = lambda d: 105 - d * 12
    s.rect(420, Y2(5.25), 160, 84, fill=C['grey_bg'], stroke='none', rx=0)
    for d, dash in [(-1.75, None), (1.75, '5 4'), (5.25, None)]:
        s.line(420, Y2(d), 580, Y2(d), C['muted'], 0.9, dash=dash)
    pts = [(X2(10 + 90 * i / 40), Y2(quintic(3.5, 1, i / 40))) for i in range(41)]
    s.path(poly(pts), C['teal'], 1.4)
    for i in range(0, 41, 8):
        s.circle(*pts[i], 1.8, fill=C['teal'], stroke='none')
        s.text(pts[i][0], pts[i][1] + (9 if i < 20 else -5), f'{i//8} s', size=5.6, fill=C['teal_d'])
    car(s, X2(10), Y2(0), fill=C['teal'])
    s.lines(500, 162, ['Output: x, y, heading, v, a at each 0.1 s', 'sampling, lattice or optimisation', 'checked against predicted obstacles'], size=5.9, fill=C['muted'])
    return s.render()

# ------------------------------------------------------------------ 6.2 lane change state machine
@fig('fsm')
def _():
    s = Svg(600, 170, 'f62', 'Behaviour state machine for an automated lane change, with its abort paths')
    st = [('Keep lane', ['follow lane, ACC'], 20, 'idle'), ('Prepare', ['indicator on', 'wait for gap, nudge'], 150, 'wait'),
          ('Execute', ['track lane-change', 'trajectory'], 290, 'run'), ('Complete', ['centre in new lane', 'indicator off'], 430, 'ok')]
    for t, r, x, k in st:
        s.box(x, 60, 110, 44, t, r, kind=k, size=6, tsize=7.2)
    s.line(130, 74, 150, 74, C['ink'], 1, arrow='k'); s.text(140, 52, 'need: slow car,', size=5.8); s.text(140, 45, ' ', size=5)
    s.text(140, 58, 'route, driver', size=5.8)
    s.line(260, 74, 290, 74, C['ink'], 1, arrow='k'); s.text(275, 52, 'gap OK for', size=5.8); s.text(275, 58, '≥ min time', size=5.8)
    s.line(400, 74, 430, 74, C['ink'], 1, arrow='k'); s.text(415, 52, 'centre line', size=5.8); s.text(415, 58, 'crossed', size=5.8)
    s.path('M 485 60 C 485 15, 75 15, 75 60', C['ink'], 1, arrow='k'); s.text(280, 22, 'done', size=5.9)
    s.path('M 205 104 C 205 140, 75 140, 75 104', C['amber'], 1, arrow='m'); s.text(140, 124, 'gap closes, timeout, driver cancels', size=5.8, fill=C['amber_d'])
    s.path('M 345 104 C 345 158, 60 158, 60 104', C['red'], 1, arrow='r'); s.text(250, 166, 'abort before crossing: steer back to own lane', size=5.8, fill=C['red'])
    s.lines(485, 116, ['after crossing, aborting is the', 'riskier option: finish instead'], size=5.8, fill=C['muted'], anchor='middle')
    return s.render()

# ------------------------------------------------------------------ 7.1 sampled candidates
@fig('samples')
def _():
    s = Svg(600, 175, 'f71', 'Sampled trajectory candidates in the Frenet frame, classified by the checks that reject them')
    X = lambda sv: 40 + sv * 2.1; Y = lambda d: 112 - d * 13
    s.rect(40, Y(5.25), 550, 7 * 13, fill=C['grey_bg'], stroke='none', rx=0)
    for d, dash in [(-1.75, None), (1.75, '5 4'), (5.25, None)]:
        s.line(40, Y(d), 590, Y(d), C['muted'], 0.9, dash=dash)
    ve = 27.8
    cands = [(3, C['amber'], '3 s: 2.25 m/s², too harsh', '0'), (4, C['line'], '4 s: feasible', None), (5, C['teal'], '5 s: lowest cost', None),
             (6, C['line'], '6 s: feasible', None), (8, C['red'], '8 s: 9.7 m to slow car', '3 2')]
    for T, col, lab, dash in cands:
        pts = [(X(ve * t), Y(quintic(3.5, T, t))) for t in [i * 0.1 for i in range(int(T * 10) + 15)] if ve * t <= 260]
        s.path(poly(pts), col, 2.0 if T == 5 else 1.1, dash=None if dash in (None, '0') else dash)
    # stay-in-lane candidate with braking
    s.path(poly([(X(x), Y(0)) for x in (0, 260)]), C['violet'], 1.1, dash='1.5 2')
    s.text(X(170), Y(0) + 10, 'stay and slow to 22 m/s: feasible, costs time', size=5.8, fill=C['violet'])
    car(s, X(0), Y(0), fill=C['ink']); car(s, X(45), Y(0), fill=C['amber'], label='slow car (22 m/s)', ldy=12)
    car(s, X(-14) if X(-14) > 46 else 48, Y(3.5), fill=C['red'], label='fast car', ldy=-6)
    labs = [(3, '3 s: 2.25 m/s² — too harsh', C['amber_d']), (4, '4 s: feasible', C['muted']), (5, '5 s: chosen (lowest cost)', C['teal_d']),
            (6, '6 s: feasible', C['muted']), (8, '8 s: only 9.7 m behind slow car', C['red'])]
    for i, (T, lab, col) in enumerate(labs):
        s.text(410, 15 + i * 9, lab, size=5.9, fill=col, anchor='start')
    s.text(300, 168, 's (m) — 0 to 260 m, lateral scale exaggerated', size=5.8, fill=C['muted'])
    s.text(46, 15, 'ego 27.8 m/s', size=5.9, anchor='start', fill=C['ink'])
    return s.render()

FIGS['lc-plot'] = dyn(600, 255, 'f72', 'Lane change: ego trajectory, the slow car ahead, the fast car in the target lane and the lateral acceleration over time', 'lc-dyn')

# ------------------------------------------------------------------ 7.3 ST graph
@fig('stgraph')
def _():
    s = Svg(600, 200, 'f73', 'Speed planning in the s–t graph: other cars become forbidden regions and the speed profile is a path between them')
    x0, y0, x1, y1 = 60, 175, 400, 15
    X = lambda t: x0 + t * (x1 - x0) / 8; Y = lambda sv: y0 - sv * (y0 - y1) / 230
    lead = [(t, 40 + 22 * t) for t in (0, 8)]
    s.path(poly([(X(0), Y(40)), (X(8), Y(216)), (X(8), Y(230)), (X(0), Y(230))]) + ' Z', C['amber'], 0.8, fill=C['amber_bg'])
    s.text(X(1.2), Y(120), 'slow car ahead', size=6, fill=C['amber_d'])
    s.path(poly([(X(2), Y(75)), (X(8), Y(75 + 24 * 6)), (X(8), Y(230)), (X(2), Y(230))]) + ' Z', C['red'], 0.8, fill=C['red_bg'])
    s.text(X(3.2), Y(200), 'car cutting in at 2 s', size=6, fill=C['red'])
    s.line(x0, y0, x1, y0, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for t in range(9): s.text(X(t), y0 + 9, f'{t} s', size=5.8, fill=C['muted'])
    for sv in (0, 50, 100, 150, 200): s.text(x0 - 4, Y(sv) + 2, f'{sv} m', size=5.8, anchor='end', fill=C['muted'])
    s.path(poly([(X(t / 10), Y(27.8 * t / 10)) for t in range(0, 81)]), C['muted'], 1.2, dash='4 3')
    def prof(t):
        return 27.8 * t - 0.725 * t * t if t <= 4 else 99.6 + 22 * (t - 4)
    s.path(poly([(X(t / 10), Y(prof(t / 10))) for t in range(0, 81)]), C['teal'], 1.8)
    s.text(X(6.6), Y(195) - 4, 'keep 100 km/h: enters', size=5.8, fill=C['muted'], anchor='end')
    s.text(X(6.6), Y(195) + 4, 'the region at 6.9 s', size=5.8, fill=C['muted'], anchor='end')
    s.text(X(4.3), Y(prof(4.3)) + 14, 'chosen: −1.45 m/s² for 4 s, then 22 m/s', size=5.8, fill=C['teal_d'], anchor='start')
    s.lines(420, 30, ['How to read it', '', 'Each car in the ego lane blocks', 'the region above its rear bumper', '(the ego car cannot pass through).', '',
                      'The slope of a curve is speed.', 'The planner looks for the smoothest', 'curve that stays below every region,', 'with a margin, and within limits on', 'acceleration and jerk.', '',
                      'Path (where) and speed (when) are', 'often planned separately: first the', 'path in s–d, then speed in s–t.'], size=6, anchor='start', fill=C['ink'])
    return s.render()

# ------------------------------------------------------------------ 8.1 Dijkstra vs A*
def runs(cells):
    rows = {}
    for x, y in cells: rows.setdefault(y, []).append(x)
    out = []
    for y, xs in rows.items():
        xs.sort(); a = p = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == p + 1: p = x; continue
            out.append((a, y, p - a + 1))
            if x is not None: a = p = x
    return out

@fig('astar')
def _():
    s = Svg(600, 232, 'f81', 'Dijkstra and A* on the same car-park grid: cells expanded after the same number of steps', svg_id='astar-svg')
    s.raw('<style>#astar-svg [data-step]:not(.on){opacity:0}</style>')
    W, H, cs = SJ['W'], SJ['H'], 9
    for pi, (name, title) in enumerate([('dijkstra', 'Dijkstra: no sense of direction'), ('astar', 'A*: cost so far + octile distance to goal')]):
        ox, oy = 20 + pi * 300, 28
        s.text(ox + W * cs / 2, 14, title, size=6.8, weight=700)
        s.rect(ox, oy, W * cs, H * cs, fill=C['paper'], stroke=C['line'], sw=0.8, rx=0)
        closed = [tuple(c) for c in SJ[name]['closed']]
        groups = [(closed[:60], '1 2 3'), (closed[60:180], '2 3'), (closed[180:], '3')]
        for cells, st in groups:
            s.g(step=st)
            for x, y, n in runs(cells):
                s.rect(ox + x * cs, oy + y * cs, n * cs, cs, fill=C['teal_bg'], stroke='none', rx=0)
            s.end()
        for x, y, w, h in SJ['obs']:
            s.rect(ox + x * cs, oy + y * cs, w * cs, h * cs, fill=C['ink'], stroke='none', rx=0)
        s.g(step='3')
        s.path(poly([(ox + (x + .5) * cs, oy + (y + .5) * cs) for x, y in SJ[name]['path']]), C['red'], 1.6)
        s.end()
        (sx, sy), (gx, gy) = SJ['start'], SJ['goal']
        s.circle(ox + (sx + .5) * cs, oy + (sy + .5) * cs, 3.5, fill=C['teal'], stroke='none')
        s.circle(ox + (gx + .5) * cs, oy + (gy + .5) * cs, 3.5, fill=C['red'], stroke='none')
        n = len(closed)
        for st, lab in [('1', '60 cells expanded'), ('2', '180 cells expanded'), ('3', f'goal reached after {n} expansions, path cost {SJ[name]["cost"]:.1f}')]:
            s.g(step=st); s.text(ox + W * cs / 2, oy + H * cs + 12, lab, size=6.2, fill=C['ink']); s.end()
    return s.render()

# ------------------------------------------------------------------ 8.2 RRT vs RRT*
@fig('rrt')
def _():
    s = Svg(600, 232, 'f82', 'RRT and RRT* growing a tree in the same car park; RRT* rewires the tree and its path shortens', svg_id='rrt-svg')
    s.raw('<style>#rrt-svg [data-step]:not(.on){opacity:0}</style>')
    W, H, cs = SJ['W'], SJ['H'], 9
    for pi, (name, title) in enumerate([('rrt', 'RRT: keeps the first path it finds'), ('rrtstar', 'RRT*: chooses the best parent and rewires')]):
        ox, oy = 20 + pi * 300, 28
        s.text(ox + W * cs / 2, 14, title, size=6.8, weight=700)
        s.rect(ox, oy, W * cs, H * cs, fill=C['paper'], stroke=C['line'], sw=0.8, rx=0)
        for x, y, w, h in SJ['obs']:
            s.rect(ox + x * cs, oy + y * cs, w * cs, h * cs, fill=C['ink'], stroke='none', rx=0)
        snaps = ['60', '250', '1200']
        for i, k in enumerate(snaps):
            sh = SJ[name][k]
            if name == 'rrt':
                prev = 0 if i == 0 else int(snaps[i - 1]) - 1
                edges = sh['edges'][prev:]; st = ' '.join(str(j + 1) for j in range(i, 3))
            else:
                edges = sh['edges']; st = str(i + 1)
            d = ''.join(f'M{ox+a*cs:.1f} {oy+b*cs:.1f}L{ox+c*cs:.1f} {oy+e*cs:.1f}' for a, b, c, e in edges)
            s.g(step=st); s.raw(f'<path d="{d}" stroke="{C["teal"]}" stroke-width="0.5" fill="none" opacity="0.8"/>'); s.end()
            s.g(step=str(i + 1))
            if sh['path']:
                s.path(poly([(ox + x * cs, oy + y * cs) for x, y in sh['path']]), C['red'], 1.6)
            lab = f'{k} nodes: ' + (f'path length {sh["cost"]:.1f}' if sh['cost'] else 'no path yet')
            s.text(ox + W * cs / 2, oy + H * cs + 12, lab, size=6.2)
            s.end()
        (sx, sy), (gx, gy) = SJ['start'], SJ['goal']
        s.circle(ox + (sx + .5) * cs, oy + (sy + .5) * cs, 3.5, fill=C['teal'], stroke='none')
        s.circle(ox + (gx + .5) * cs, oy + (gy + .5) * cs, 3.5, fill=C['red'], stroke='none')
    return s.render()

# ------------------------------------------------------------------ 8.3 grid vs motion primitives
@fig('prims')
def _():
    s = Svg(600, 150, 'f83', 'Grid neighbours versus the motion primitives of a lattice or Hybrid A* planner')
    s.text(120, 14, 'Grid A*: 8 neighbours', size=6.8, weight=700)
    cx, cy, k = 120, 80, 34
    for i in range(-1, 2):
        for j in range(-1, 2):
            s.rect(cx + i * k - k / 2, cy + j * k - k / 2, k, k, fill=C['paper'], stroke=C['line'], sw=0.7, rx=0)
            if i or j: s.line(cx, cy, cx + i * k * 0.8, cy + j * k * 0.8, C['teal'], 1.0, arrow='t')
    s.circle(cx, cy, 3, fill=C['ink'], stroke='none')
    s.text(120, 142, 'ignores heading: a path can turn 90° on the spot', size=5.9, fill=C['muted'])
    s.text(420, 14, 'Hybrid A* / lattice: drivable arcs from a pose (x, y, θ)', size=6.8, weight=700)
    px, py = 420, 85
    car(s, px, py, w=20, h=10, fill=C['ink'])
    R = 70
    for sign in (1, -1):
        for steer in (-1, 0, 1):
            pts = []
            for i in range(21):
                a = i / 20 * 0.75
                if steer == 0: pts.append((px + sign * R * a, py))
                else: pts.append((px + sign * R * math.sin(a), py - steer * R * (1 - math.cos(a))))
            col = C['teal'] if sign > 0 else C['amber']
            s.path(poly(pts), col, 1.2, arrow='t' if sign > 0 else 'm')
    s.text(500, 112, 'forward: left, straight, right', size=5.9, fill=C['teal_d'], anchor='start')
    s.text(345, 112, 'reverse', size=5.9, fill=C['amber_d'], anchor='end')
    s.text(420, 142, 'each arc respects the minimum turning radius; reversing costs extra', size=5.9, fill=C['muted'])
    return s.render()

# ------------------------------------------------------------------ 9.1 bicycle model
@fig('bicycle')
def _():
    s = Svg(600, 212, 'f91', 'Kinematic bicycle model: wheelbase, steering angle and turning radius, with the numbers for a 3 degree steering-wheel input')
    rx, ry, L = 110, 155, 100
    fx, fy = rx + L, ry
    d = math.radians(38)
    icr_y = ry - L / math.tan(d)
    s.text(150, 12, 'Geometry (angles exaggerated)', size=6.8, weight=700)
    s.rect(rx - 12, ry - 4, 24, 8, fill=C['ink'], stroke='none', rx=1.5)
    s.raw(f'<rect x="{fx-12}" y="{fy-4}" width="24" height="8" rx="1.5" fill="{C["teal"]}" transform="rotate({-38} {fx} {fy})"/>')
    s.line(rx, ry, fx, fy, C['ink'], 1.2)
    s.text((rx + fx) / 2, ry + 14, 'wheelbase L = 2.8 m', size=6)
    s.line(rx, ry, rx, max(icr_y, 20), C['muted'], 0.8, dash='3 2')
    ix = rx
    s.line(fx, fy, ix, icr_y, C['muted'], 0.8, dash='3 2')
    s.circle(ix, icr_y, 2.5, fill=C['red'], stroke='none')
    s.text(ix + 6, icr_y + 2, 'turn centre', size=5.9, anchor='start', fill=C['red'])
    s.text(rx - 6, (ry + icr_y) / 2, 'R', size=7, anchor='end', weight=700)
    s.line(fx, fy, fx + 40, fy, C['line'], 0.7, dash='2 2')
    s.path(f'M {fx+30} {fy} A 30 30 0 0 0 {fx + 30*math.cos(d):.1f} {fy - 30*math.sin(d):.1f}', C['teal'], 0.9)
    s.text(fx + 40, fy - 6, 'δ', size=7.5, anchor='start', fill=C['teal_d'], weight=700)
    s.text(rx, ry + 26, 'rear axle', size=5.9, fill=C['muted']); s.text(fx, ry + 26, 'front axle', size=5.9, fill=C['muted'])
    s.lines(30, 204, ['κ = 1/R = tan δ / L ;  ψ̇ = v·κ ;  a_y = v²·κ'], size=6.4, anchor='start', mono=True)
    s.text(450, 14, 'Worked example at 100 km/h (27.8 m/s)', size=6.8, weight=700)
    rows = [('steering wheel', '3°'), ('÷ steering ratio 15', '0.20° at the road wheel'), ('kinematic curvature', 'tan(0.20°)/2.8 = 1/802 m'),
            ('kinematic lateral accel.', '27.8² / 802 = 0.96 m/s²'), ('with understeer 2°/g', 'R ≈ 1589 m, a_y ≈ 0.49 m/s²'),
            ('the quintic lane change (5 s)', 'peak 0.81 m/s² → ~5° of wheel'), ('parking, road wheel 33°', 'R = 4.3 m at walking pace')]
    for i, (a, b) in enumerate(rows):
        y = 34 + i * 23
        s.rect(320, y - 9, 265, 20, fill=C['navy_bg'] if i % 2 == 0 else C['paper'], stroke='none', rx=2)
        s.text(328, y + 3, a, size=6.2, anchor='start')
        s.text(578, y + 3, b, size=6.2, anchor='end', weight=700)
    return s.render()

# ------------------------------------------------------------------ 9.2 yaw gain + tyre curve
@fig('dynamics')
def _():
    s = Svg(600, 190, 'f92', 'Left: yaw-rate response per unit steering versus speed, kinematic and with understeer. Right: tyre lateral force versus slip angle')
    L, K = 2.8, math.radians(2) / 9.81
    x0, y0, x1, y1 = 50, 160, 280, 25
    X = lambda v: x0 + v * (x1 - x0) / 45; Y = lambda g: y0 - g * (y0 - y1) / 16
    s.text(165, 14, 'Yaw-rate gain (rad/s per rad of road wheel)', size=6.8, weight=700)
    s.line(x0, y0, x1, y0, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for v in (0, 10, 20, 30, 40): s.text(X(v), y0 + 9, f'{v} m/s', size=5.8, fill=C['muted'])
    for g in (0, 5, 10, 15): s.text(x0 - 4, Y(g) + 2, str(g), size=5.8, anchor='end', fill=C['muted'])
    s.path(poly([(X(v), Y(v / L)) for v in [i * 0.5 for i in range(0, 91) if i * 0.5 / L <= 16]]), C['muted'], 1.2, dash='4 3')
    s.path(poly([(X(v), Y(v / (L + K * v * v))) for v in [i * 0.5 for i in range(91)]]), C['teal'], 1.6)
    vch = math.sqrt(L / K)
    s.line(X(vch), Y(0), X(vch), Y(vch / (2 * L)), C['red'], 0.8, dash='2 2')
    s.text(X(vch) + 3, Y(2), f'characteristic speed {vch*3.6:.0f} km/h:', size=5.8, anchor='start', fill=C['red'])
    s.text(X(vch) + 3, Y(2) + 7, 'half the kinematic gain', size=5.8, anchor='start', fill=C['red'])
    s.text(X(31), Y(14.5), 'kinematic v/L', size=5.9, fill=C['muted'], anchor='end')
    s.text(X(40), Y(6.6), 'understeer 2°/g', size=5.9, fill=C['teal_d'])
    s.text(330 + 125, 14, 'Tyre lateral force vs slip angle', size=6.8, weight=700)
    x0, y0, x1, y1 = 345, 160, 585, 25
    X2 = lambda a: x0 + a * (x1 - x0) / 15; Y2 = lambda f: y0 - f * (y0 - y1) / 1.1
    s.line(x0, y0, x1, y0, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    Bc, Cc = 0.3, 1.6
    fy = lambda a: math.sin(Cc * math.atan(Bc * a))
    s.path(poly([(X2(a / 4), Y2(fy(a / 4))) for a in range(0, 61)]), C['teal'], 1.6)
    s.path(poly([(X2(a), Y2(Bc * Cc * a)) for a in (0, 2.2)]), C['muted'], 0.9, dash='3 2')
    for a in (0, 3, 6, 9, 12, 15): s.text(X2(a), y0 + 9, f'{a}°', size=5.8, fill=C['muted'])
    s.text(x0 - 4, Y2(1) + 2, 'μ·Fz', size=5.8, anchor='end', fill=C['muted'])
    s.text(X2(2.3), Y2(0.25), 'linear: F = Cα·α', size=5.9, anchor='start', fill=C['ink'])
    s.text(X2(8), Y2(1.06), 'peak (grip limit)', size=5.9, fill=C['ink'])
    s.text(X2(12.5), Y2(0.82), 'sliding', size=5.9, fill=C['red'])
    s.rect(X2(0), Y2(0.32), X2(1.2) - X2(0), Y2(0) - Y2(0.32), fill=C['green_bg'], stroke='none', rx=0)
    s.text(X2(1.5), Y2(0.08), '← normal driving', size=5.6, anchor='start', fill=C['green_d'])
    return s.render()

# ------------------------------------------------------------------ 10.1 control loop + pure pursuit geometry
@fig('loop')
def _():
    s = Svg(600, 190, 'f101a', 'Control architecture: feedforward from the planned trajectory plus feedback on the tracking error, split into lateral and longitudinal loops')
    s.box(15, 70, 110, 50, 'Motion planner', ['trajectory at 10 Hz', 'x, y, ψ, κ, v, a (t)'], kind='work', size=6, tsize=7)
    s.box(165, 20, 170, 58, 'Lateral controller', ['feedforward: δ_ff from κ (+ understeer)', 'feedback: pure pursuit, Stanley,', 'LQR or MPC on lateral and', 'heading error · 100 Hz'], kind='run', size=5.9, tsize=7)
    s.box(165, 112, 170, 58, 'Longitudinal controller', ['feedforward: planned a + drag, slope', 'feedback: PI on speed / gap error', 'blend drive torque and brake', '· 50–100 Hz'], kind='run', size=5.9, tsize=7)
    s.box(375, 25, 95, 46, 'EPS', ['angle or torque', 'request, rate limited'], kind='wait', size=5.9, tsize=7)
    s.box(375, 118, 95, 46, 'Brake / powertrain', ['accel request', 'ESC, motor, engine'], kind='wait', size=5.9, tsize=7)
    s.box(505, 70, 80, 50, 'Vehicle', ['tyres, mass,', 'road'], kind='idle', size=6, tsize=7)
    s.line(125, 88, 165, 50, C['muted'], 0.9, arrow='a'); s.line(125, 102, 165, 140, C['muted'], 0.9, arrow='a')
    s.line(335, 48, 375, 48, C['muted'], 0.9, arrow='a'); s.line(335, 141, 375, 141, C['muted'], 0.9, arrow='a')
    s.line(470, 48, 505, 82, C['muted'], 0.9, arrow='a'); s.line(470, 141, 505, 108, C['muted'], 0.9, arrow='a')
    s.path('M 545 120 L 545 182 L 250 182 L 250 170', C['teal'], 0.9, arrow='t')
    s.path('M 545 70 L 545 8 L 250 8 L 250 20', C['teal'], 0.9, arrow='t')
    s.text(400, 5.5, ' ', size=5)
    s.text(420, 178, 'state from localization: position, heading, speed, yaw rate', size=5.8, fill=C['teal_d'])
    return s.render()

@fig('ppgeo')
def _():
    s = Svg(600, 190, 'f101b', 'Pure pursuit geometry: the arc from the rear axle through a look-ahead point on the path')
    pts = [(40 + x, 150 - 90 * quintic(1, 1, x / 400)) for x in range(0, 521, 10)]
    s.path(poly(pts), C['line'], 3)
    s.text(500, 52, 'reference path', size=5.9, fill=C['muted'])
    rx, ry = 120, 150
    s.rect(rx - 12, ry - 5, 30, 10, fill=C['ink'], stroke='none', rx=1.5)
    s.circle(rx, ry, 2.2, fill=C['red'], stroke='none')
    gx = 300; gy = 150 - 90 * quintic(1, 1, (gx - 40) / 400)
    s.circle(gx, gy, 3, fill=C['red'], stroke='none')
    s.line(rx, ry, gx, gy, C['red'], 1.0, dash='3 2')
    s.text((rx + gx) / 2 + 4, (ry + gy) / 2 + 12, 'look-ahead distance ℓ', size=6, fill=C['red'], anchor='start')
    s.line(rx, ry, rx + 140, ry, C['muted'], 0.8, dash='2 2')
    a = math.atan2(ry - gy, gx - rx)
    s.path(f'M {rx+60} {ry} A 60 60 0 0 0 {rx + 60*math.cos(a):.1f} {ry - 60*math.sin(a):.1f}', C['amber'], 1)
    s.text(rx + 66, ry - 6, 'α', size=7.5, fill=C['amber_d'], anchor='start', weight=700)
    R = math.hypot(gx - rx, gy - ry) / (2 * math.sin(a))
    s.path(f'M {rx} {ry} A {R:.1f} {R:.1f} 0 0 0 {gx} {gy:.1f}', C['teal'], 1.4)
    s.text(rx, ry + 16, 'rear axle, heading →', size=5.9, fill=C['muted'])
    s.lines(380, 115, ['arc through the point:  κ = 2·sin α / ℓ', 'steering:  δ = atan(2·L·sin α / ℓ)', '', 'short ℓ: tight tracking, oscillates', 'long ℓ: smooth, cuts corners', 'common: ℓ = ℓ₀ + k·v (≈1–2 s of travel)'], size=6.3, anchor='start')
    return s.render()

FIGS['pp-plot'] = dyn(600, 180, 'f102', 'Pure pursuit tracking a lane change: reference path and the simulated car path, lateral scale exaggerated', 'pp-dyn')

# ------------------------------------------------------------------ 10.3 MPC horizon stepper
@fig('mpc')
def _():
    s = Svg(600, 210, 'f103', 'Model predictive control of a lane change: the optimised prediction over the horizon at three moments, and a short-horizon controller for comparison', svg_id='mpc-svg')
    s.raw('<style>#mpc-svg [data-step]:not(.on){opacity:0}</style>')
    x0, y0, x1, y1 = 55, 180, 585, 20
    X = lambda t: x0 + t * (x1 - x0) / 7; Y = lambda y: y0 - y * (y0 - y1) / 5.2
    s.line(x0, y0, x1, y0, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for t in range(8): s.text(X(t), y0 + 9, f'{t} s', size=5.8, fill=C['muted'])
    for y in (0, 1, 2, 3, 3.5, 5): s.text(x0 - 4, Y(y) + 2, f'{y:g} m', size=5.8, anchor='end', fill=C['muted'])
    s.line(x0, Y(3.5), x1, Y(3.5), C['line'], 0.5, dash='2 2')
    hl = MJ['long']['hist']; hs = MJ['short']['hist']
    s.path(poly([(X(h[0]), Y(h[3])) for h in hl]), C['line'], 3.2)
    s.text(X(1.6), Y(3.0), 'requested: 3 s lane change from t = 1 s', size=5.9, fill=C['muted'], anchor='end')
    for i, tk in enumerate(['0.5', '1.5', '2.5']):
        t = float(tk)
        s.g(step=str(i + 1))
        s.path(poly([(X(h[0]), Y(h[1])) for h in hl if h[0] <= t + 1e-6]), C['teal'], 1.6)
        pr = MJ['long']['shots'][tk]['pred']
        s.raw(f'<rect x="{X(t):.1f}" y="{y1}" width="{X(t+2)-X(t):.1f}" height="{y0-y1}" fill="{C["amber_bg"]}" opacity="0.6"/>')
        s.path(poly([(X(t), Y([h for h in hl if abs(h[0]-t) < 1e-6][0][1]))] + [(X(a), Y(b)) for a, b in pr]), C['amber'], 1.3, dash='3 2')
        s.line(X(t), y1, X(t), y0, C['amber'], 0.8)
        s.text(X(t) + 3, y1 + 8, f'now = {tk} s; horizon 2 s (40 steps)', size=5.9, anchor='start', fill=C['amber_d'])
        s.end()
    s.g(step='4')
    s.path(poly([(X(h[0]), Y(h[1])) for h in hl]), C['teal'], 1.6)
    s.path(poly([(X(h[0]), Y(h[1])) for h in hs]), C['red'], 1.4)
    s.text(X(4.3), Y(1.5), 'horizon 0.4 s: starts late, hits the 2 m/s² limit, overshoots 1.5 m', size=5.9, anchor='start', fill=C['red'])
    s.text(X(4.3), Y(2.5), 'horizon 2 s: starts 0.75 s early, error ≤ 0.2 m', size=5.9, anchor='start', fill=C['teal_d'])
    s.end()
    return s.render()

# ------------------------------------------------------------------ 11.1 safety architecture
@fig('safety')
def _():
    s = Svg(600, 200, 'f111', 'Safety architecture around the planner: a simple checker validates each trajectory and a fallback is always ready')
    s.box(15, 20, 130, 52, 'Planner (doer)', ['complex, possibly learned', 'proposes trajectory'], kind='work', size=6, tsize=7)
    s.box(185, 20, 150, 52, 'Safety checker', ['simple, verifiable rules', 'RSS distances, drivable area,', 'limits, traffic rules'], kind='lock', size=5.9, tsize=7)
    s.box(375, 20, 100, 52, 'Arbiter', ['pass nominal', 'or switch to fallback'], kind='run', size=6, tsize=7)
    s.box(505, 20, 80, 52, 'Control', ['tracks the', 'chosen one'], kind='idle', size=6, tsize=7)
    s.box(185, 95, 150, 40, 'Fallback planner', ['always keeps a valid minimal-', 'risk trajectory ready'], kind='wait', size=5.9, tsize=7)
    s.line(145, 46, 185, 46, C['muted'], 0.9, arrow='a'); s.line(335, 46, 375, 46, C['green'], 1.0, arrow='g'); s.text(355, 40, 'OK', size=5.8, fill=C['green_d'])
    s.line(475, 46, 505, 46, C['muted'], 0.9, arrow='a')
    s.path('M 335 115 L 425 115 L 425 72', C['amber'], 1.0, arrow='m'); s.text(430, 105, 'if rejected', size=5.8, anchor='start', fill=C['amber_d'])
    modes = [('Nominal', 'full function', 'ok'), ('Degraded', 'lower speed, no lane change', 'wait'), ('Minimal risk manoeuvre', 'stop in lane or on shoulder, hazard lights', 'bad'), ('Minimal risk condition', 'standstill, secured', 'idle')]
    for i, (t, r, k) in enumerate(modes):
        x = 15 + i * 145
        s.box(x, 150, 130, 40, t, [r], kind=k, size=5.6, tsize=6.6)
        if i < 3: s.line(x + 130, 170, x + 145, 170, C['muted'], 0.9, arrow='a')
    s.text(300, 145, 'degradation chain, triggered by monitors: localization integrity, sensor health, compute watchdog, driver not taking over', size=5.9, fill=C['muted'])
    return s.render()

FIGS['rss-plot'] = dyn(600, 185, 'f112', 'RSS minimum safe following distance versus speed compared with the 2-second rule', 'rss-dyn')

# ------------------------------------------------------------------ 12.1 modular vs end-to-end
@fig('e2e')
def _():
    s = Svg(600, 240, 'f121', 'Three ways to build the planner: modular pipeline, planning-oriented end-to-end network, vision-language-action model')
    cols = [('Modular pipeline', 15, [('Perception', 'boxes, lanes'), ('Tracking + prediction', 'trajectories'), ('Planning', 'rules + optimisation'), ('Control', 'commands')], 'work'),
            ('UniAD-style end-to-end', 215, [('Shared BEV features', 'from cameras'), ('Track / map / motion queries', 'learned interfaces'), ('Occupancy + planner head', 'trained for planning'), ('Control', 'often classical')], 'run'),
            ('Vision-language-action', 415, [('Vision + language encoder', 'large pre-trained model'), ('Reasoning in tokens', '"cyclist ahead, slow down"'), ('Action decoder', 'waypoints / trajectory'), ('Control', 'classical')], 'wait')]
    for t, x, rows, k in cols:
        s.text(x + 85, 14, t, size=7, weight=700)
        for i, (a, b) in enumerate(rows):
            y = 22 + i * 40
            s.box(x, y, 170, 30, a, [b], kind=k if i < 3 else 'idle', size=5.9, tsize=6.8)
            if i < 3: s.line(x + 85, y + 30, x + 85, y + 40, C['muted'], 0.9, arrow='a')
    s.lines(100, 186, ['explicit, inspectable interfaces', 'each module tested alone', 'errors compound, hand-tuned rules'], size=5.9, fill=C['muted'])
    s.lines(300, 186, ['one network trained end to end', 'intermediate outputs still supervised', 'needs large data, closed-loop tests'], size=5.9, fill=C['muted'])
    s.lines(500, 186, ['world knowledge, explanations', 'slow (100s of ms), can hallucinate', 'often a slow "advisor" to a fast planner'], size=5.9, fill=C['muted'])
    s.rect(15, 222, 570, 14, fill=C['red_bg'], stroke=C['red'], sw=0.7, rx=3)
    s.text(300, 231.5, 'in production, all three sit behind a rule-based safety checker and fallback (Chapter 11)', size=6, fill=C['red'])
    return s.render()

# ------------------------------------------------------------------ 13.1 AR navigation
@fig('arnav')
def _():
    s = Svg(600, 200, 'f131', 'Augmented navigation: the chain from route to overlay, and why a small pitch error moves a far overlay by metres')
    items = [('Route + map horizon', 'next manoeuvre: exit in 300 m', 'work'), ('Localization', 'lane-level pose, heading', 'run'),
             ('Camera pose', 'extrinsics + live pitch/roll', 'run'), ('Placement in 3D', 'arrow on the lane, 30–80 m', 'wait'),
             ('Render', 'project, latency compensation', 'idle')]
    for i, (a, b, k) in enumerate(items):
        y = 14 + i * 36
        s.box(15, y, 170, 28, a, [b], kind=k, size=5.9, tsize=6.8)
        if i < 4: s.line(100, y + 28, 100, y + 36, C['muted'], 0.9, arrow='a')
    s.text(400, 14, 'Side view: camera 1.3 m above the road', size=6.8, weight=700)
    gx0, gy = 230, 150
    X = lambda d: gx0 + d * 5.6
    s.line(gx0 - 10, gy, 590, gy, C['muted'], 1)
    s.rect(gx0 - 6, gy - 1.3 * 18 - 4, 10, 8, fill=C['ink'], stroke='none', rx=1.5)
    cy = gy - 1.3 * 18
    s.line(gx0, cy, X(60), gy, C['teal'], 1.0)
    s.circle(X(60), gy, 2.6, fill=C['teal'], stroke='none'); s.text(X(60), gy + 11, 'true point 60 m', size=5.8, fill=C['teal_d'])
    s.circle(X(42.8), gy, 2.6, fill=C['red'], stroke='none'); s.text(X(42.8), gy + 11, 'drawn at 42.8 m', size=5.8, fill=C['red'])
    s.line(gx0, cy, X(42.8), gy, C['red'], 1.0, dash='3 2')
    s.circle(X(30), gy, 2.2, fill=C['teal'], stroke='none'); s.circle(X(25), gy, 2.2, fill=C['red'], stroke='none')
    s.text(X(27.5), gy + 22, '30 m → 25 m', size=5.8, fill=C['ink'])
    s.text(gx0 + 6, cy - 8, 'pitch error 0.5° (bump, braking, load)', size=5.9, anchor='start', fill=C['red'])
    s.lines(400, 180, ['ground rays are nearly parallel to the road, so a tiny pitch error moves the overlay', 'along the road by metres; heading error 1° moves it 0.87 m sideways at 50 m'], size=5.9, fill=C['muted'])
    return s.render()

FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
