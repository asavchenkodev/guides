"""Figures for ch/truck-perception.html. Numbers come from experiments/truck_numbers.py and
experiments/articulation_fusion.py (articulation_series.json)."""
import json, math
from pathlib import Path
from svglib import Svg, C

HERE = Path(__file__).resolve().parent
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def poly(s, pts, fill, stroke='none', sw=0.8, op=1.0, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    s.raw('<polygon points="%s" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-width="%.2f"%s/>' % (
        ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts), fill, op, stroke, sw, d))


def rot(p, ang, c=(0, 0)):
    x, y = p[0] - c[0], p[1] - c[1]
    ca, sa = math.cos(ang), math.sin(ang)
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


# ---------------------------------------------------------------- 1.1 eye height, side view
@fig('eye-height')
def _():
    s = Svg(600, 205, 'f11', 'Side view: sight lines from a high truck cab and from a passenger car over the window sill and bonnet to the ground')
    k = 20.0
    gy = 172
    s.line(15, gy, 585, gy, C['muted'], 1.0)
    # truck: front at x=170, eye 1.2 m behind front at 2.5 m, sill 0.9 m ahead of eye at 1.9 m
    fx = 170
    ex, ey = fx - 1.2 * k, gy - 2.5 * k
    sx, sy = ex + 0.9 * k, gy - 1.9 * k
    s.path(f'M{fx-2.3*k:.1f},{gy-0.5*k:.1f} L{fx:.1f},{gy-0.5*k:.1f} L{fx:.1f},{gy-3.7*k:.1f} L{fx-2.3*k:.1f},{gy-3.7*k:.1f} Z',
           C['ink'], 0.9, fill=C['navy_bg'])
    s.path(f'M{sx:.1f},{sy:.1f} L{fx-0.05*k:.1f},{gy-3.3*k:.1f}', C['teal'], 2.2)  # windscreen
    s.circle(fx - 1.6 * k, gy - 0.5 * k, 0.5 * k, fill=C['grey_bg'], stroke=C['ink'])
    gx = ex + 2.5 / ((2.5 - 1.9) / 0.9) * k
    s.line(ex, ey, gx, gy, C['amber_d'], 1.0, dash='4 3')
    poly(s, [(sx, sy), (gx, gy), (fx, gy), (fx, sy)], C['red_bg'], op=0.55)
    s.circle(ex, ey, 2.6, fill=C['ink'], stroke=C['ink'])
    s.text(ex - 6, ey - 4, 'eye 2.5 m', size=6.2, anchor='end')
    # child 0.5 m ahead, 1.1 m tall
    cx = fx + 0.5 * k
    s.rect(cx - 3, gy - 0.85 * k, 6, 0.85 * k, fill=C['red'], stroke='none', rx=2)
    s.circle(cx, gy - 0.97 * k, 0.13 * k, fill=C['red'], stroke='none')
    s.text(gx, gy + 11, 'ground visible from 2.55 m', size=6.2, fill=C['amber_d'])
    s.text(cx + 8, gy - 1.0 * k, 'child, 1.1 m:', size=6.2, anchor='start', fill=C['red'])
    s.text(cx + 8, gy - 1.0 * k + 8, 'hidden closer than 0.9 m', size=6.2, anchor='start', fill=C['red'])
    s.text(130, 22, 'High long-haul cab', size=7.6, weight=600)
    s.text(130, 33, 'driver sits about 2.5 m above the road', size=6.2, fill=C['muted'])
    # car: front at x=370, eye 2.1 m behind front at 1.2 m, bonnet edge 1.9 m ahead of eye at 1.0 m
    fx = 372
    ex, ey = fx - 2.1 * k, gy - 1.2 * k
    bx, by = ex + 1.9 * k, gy - 1.0 * k
    s.path(f'M{fx-3.6*k:.1f},{gy-0.3*k:.1f} L{fx:.1f},{gy-0.3*k:.1f} L{fx:.1f},{gy-0.8*k:.1f} L{bx:.1f},{by:.1f} '
           f'L{ex+0.6*k:.1f},{gy-1.45*k:.1f} L{fx-3.6*k:.1f},{gy-1.45*k:.1f} Z', C['ink'], 0.9, fill=C['navy_bg'])
    s.circle(fx - 0.9 * k, gy - 0.3 * k, 0.32 * k, fill=C['grey_bg'], stroke=C['ink'])
    gx = ex + 1.2 / ((1.2 - 1.0) / 1.9) * k
    s.line(ex, ey, gx, gy, C['amber_d'], 1.0, dash='4 3')
    poly(s, [(bx, by), (gx, gy), (fx, gy), (fx, by)], C['red_bg'], op=0.4)
    s.circle(ex, ey, 2.6, fill=C['ink'], stroke=C['ink'])
    s.text(ex - 4, ey - 6, 'eye 1.2 m', size=6.2, anchor='end')
    cx = fx + 0.5 * k
    s.rect(cx - 3, gy - 0.85 * k, 6, 0.85 * k, fill=C['green'], stroke='none', rx=2)
    s.circle(cx, gy - 0.97 * k, 0.13 * k, fill=C['green'], stroke='none')
    s.text(cx + 8, gy - 1.25 * k, 'child seen at any distance:', size=6.2, anchor='start', fill=C['green_d'])
    s.text(cx + 8, gy - 1.25 * k + 8, 'the eye is at the child’s head height', size=6.2, anchor='start', fill=C['green_d'])
    s.text(gx - 4, gy + 11, 'ground visible from 9.3 m', size=6.2, fill=C['amber_d'], anchor='end')
    s.text(445, 22, 'Passenger car', size=7.6, weight=600)
    s.text(445, 33, 'low eye, long bonnet', size=6.2, fill=C['muted'])
    s.text(300, 196, 'Same scale for both (20 px per metre). Shaded: ground hidden below the sill or bonnet line. Illustrative geometry; real cabs differ.',
           size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.1 mirror fields (two tabs)
def truck_top(s, X, Y, theta=0.0, trailer=True, fill_t=C['grey_bg']):
    """Tractor-semitrailer, x forward (front at 0), y left; theta = articulation (rad, + = tractor turned left)."""
    cab = [(0, 1.25), (0, -1.25), (-2.3, -1.25), (-2.3, 1.25)]
    ch = [(-2.3, 1.1), (-2.3, -1.1), (-6.0, -1.1), (-6.0, 1.1)]
    poly(s, [(X(x), Y(y)) for x, y in ch], C['paper'], C['ink'], 0.6)
    if trailer:
        k = (-4.55, 0)
        tr = [rot((k[0] + x, y), -theta, k) for x, y in [(1.6, 1.275), (1.6, -1.275), (-12.0, -1.275), (-12.0, 1.275)]]
        poly(s, [(X(x), Y(y)) for x, y in tr], fill_t, C['ink'], 0.8)
    poly(s, [(X(x), Y(y)) for x, y in cab], C['navy_bg'], C['ink'], 0.9)


@fig('fields-rear')
def _():
    s = Svg(600, 275, 'f21a', 'Top view of a tractor-semitrailer with the ground fields of vision of the class II and class IV mirrors on both sides')
    k = 7.0
    X = lambda x: 478 + k * x
    Y = lambda y: 138 - k * y
    e = -1.2
    for sg in (1, -1):
        w = 1.275 * sg
        cl2 = [(e - 4, w), (e - 4, w + 1 * sg), (e - 30, w + 1 * sg), (e - 30, w + 5 * sg), (-65, w + 5 * sg), (-65, w)]
        cl4 = [(e - 1.5, w), (e - 1.5, w + 4.5 * sg), (e - 10, w + 4.5 * sg), (e - 10, w + 15 * sg), (e - 25, w + 15 * sg), (e - 25, w)]
        poly(s, [(X(x), Y(y)) for x, y in cl4], C['amber_bg'], C['amber'], 0.8, 0.85)
        poly(s, [(X(x), Y(y)) for x, y in cl2], C['teal_bg'], C['teal'], 0.9, 0.85)
    truck_top(s, X, Y)
    s.circle(X(e), Y(0.6), 2.0, fill=C['ink'], stroke=C['ink'])
    s.text(X(-45), Y(4.1) + 2, 'Class II: 5 m wide from 30 m behind the eyes to the horizon', size=6.2, fill=C['teal_d'])
    s.text(X(-45), Y(2.0) + 2, '+ 1 m strip from 4 m behind', size=6.2, fill=C['teal_d'])
    s.text(X(-17.7), Y(10) + 2, 'Class IV (wide angle): 15 m wide,', size=6.2, fill=C['amber_d'])
    s.text(X(-17.7), Y(10) + 10, '10 m to 25 m behind the eyes', size=6.2, fill=C['amber_d'])
    s.text(X(-6), Y(5.0) + 2, '4.5 m strip', size=6.0, fill=C['amber_d'])
    s.text(X(-6), Y(5.0) + 9, 'from 1.5 m', size=6.0, fill=C['amber_d'])
    s.text(X(-17.7), Y(-12) + 2, 'nearside (right in right-hand traffic)', size=6.2, fill=C['muted'])
    s.text(X(-17.7), Y(12.6) - 4, 'driver side', size=6.2, fill=C['muted'])
    s.text(X(0) + 8, Y(0) - 2, '→ forward', size=6.2, anchor='start', fill=C['muted'])
    s.text(X(e) + 4, Y(0.6) - 18, 'driver’s eyes', size=6.0, anchor='start', fill=C['muted'])
    s.line(X(e) + 3, Y(0.6) - 15, X(e), Y(0.6) - 3, C['muted'], 0.6)
    s.text(300, 268, 'UN R46 15.2.4, distances from the driver’s ocular points; fields are areas on flat ground, drawn to scale (7 px per metre).',
           size=6.0, fill=C['muted'])
    return s.render()


@fig('fields-close')
def _():
    s = Svg(600, 275, 'f21b', 'Close-up of the cab: class V and VI mirror fields on the ground and the ground area the driver cannot see directly through the windows')
    k = 24.0
    X = lambda x: 330 + k * x
    Y = lambda y: 112 - k * y
    e = -1.2
    # direct-vision hidden ground (illustrative cab): front to 2.55 m, nearside to 5.86 m, driver side 2.06 m
    hid = [(X(2.55), Y(3.31)), (X(2.55), Y(-1.25 - 1.6)), (X(1.0), Y(-4.4)), (X(-4.0), Y(-4.4)), (X(-4.0), Y(-1.25)),
           (X(-2.3), Y(-1.25)), (X(-2.3), Y(1.25)), (X(-4.0), Y(1.25)), (X(-4.0), Y(3.31))]
    poly(s, hid, C['red_bg'], C['red'], 0.7, 0.6, dash='3 2')
    # class VI: 2 m ahead, 2 m beyond each side
    poly(s, [(X(0), Y(3.25)), (X(2.0), Y(3.25)), (X(2.0), Y(-3.25)), (X(0), Y(-3.25))], C['violet_bg'], C['violet'], 0.9, 0.8)
    # class V nearside: 2 m from cab side, 1.75 m behind to 1 m ahead of the eyes
    poly(s, [(X(e + 1.0), Y(-1.25)), (X(e + 1.0), Y(-3.25)), (X(e - 1.75), Y(-3.25)), (X(e - 1.75), Y(-1.25))],
         C['green_bg'], C['green'], 0.9, 0.85)
    # start of class IV strip and class II strip on the nearside
    poly(s, [(X(e - 1.5), Y(-1.275)), (X(e - 1.5), Y(-5.775)), (X(-11.5), Y(-5.775)), (X(-11.5), Y(-1.275))],
         C['amber_bg'], C['amber'], 0.8, 0.55)
    poly(s, [(X(e - 4), Y(-1.275)), (X(e - 4), Y(-2.275)), (X(-11.5), Y(-2.275)), (X(-11.5), Y(-1.275))],
         C['teal_bg'], C['teal'], 0.8, 0.8)
    truck_top(s, X, Y)
    s.circle(X(e), Y(0.6), 2.4, fill=C['ink'], stroke=C['ink'])
    s.text(X(1.0), Y(2.6), 'Class VI (front)', size=6.4, fill=C['violet'])
    s.text(X(1.0), Y(2.6) + 8, '2 m ahead, 2 m beyond', size=6.0, fill=C['violet'])
    s.text(X(e - 0.4), Y(-2.25) + 2, 'Class V', size=6.4, fill=C['green_d'])
    s.text(X(-7.6), Y(-4.9) + 2, 'Class IV strip (4.5 m)', size=6.2, fill=C['amber_d'])
    s.text(X(-8.4), Y(-1.75) + 2, 'Class II strip (1 m)', size=6.0, fill=C['teal_d'])
    s.text(X(3.0), Y(-3.3), 'red dashed: ground the driver', size=6.2, anchor='start', fill=C['red'])
    s.text(X(3.0), Y(-3.3) + 8, 'cannot see through the windows', size=6.2, anchor='start', fill=C['red'])
    s.text(X(3.0), Y(-3.3) + 16, '(cut at 4.4 m; it reaches 5.9 m)', size=6.2, anchor='start', fill=C['red'])
    s.text(X(3.0), Y(0.9), 'mirrors V and VI are mounted', size=6.2, anchor='start', fill=C['muted'])
    s.text(X(3.0), Y(0.9) + 8, 'at least 2 m above the road', size=6.2, anchor='start', fill=C['muted'])
    s.text(300, 268, 'Scale 24 px per metre. Mirror fields from UN R46 15.2.4; hidden ground from the illustrative cab of Figure 1.1 (eye 2.5 m, sills 1.9 m).',
           size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.1 sensor suite
@fig('suite')
def _():
    s = Svg(600, 330, 'f31', 'Top view of a tractor-semitrailer with the typical perception sensors, their positions and fields of view')
    k = 19.0
    X = lambda x: 395 + k * x
    Y = lambda y: 112 - k * y

    def wedge(px, py, ang, half, rng, fill, stroke, op=0.35):
        pts = [(X(px), Y(py))]
        for i in range(13):
            a = math.radians(ang - half + 2 * half * i / 12)
            pts.append((X(px + rng * math.cos(a)), Y(py + rng * math.sin(a))))
        poly(s, pts, fill, stroke, 0.6, op)
    wedge(0.1, 0, 0, 25, 10, C['teal_bg'], C['teal'])                  # forward camera (clipped range)
    wedge(0.2, 0, 0, 9, 10.3, C['violet_bg'], C['violet'], 0.5)        # forward radar
    wedge(0.2, -0.3, 0, 70, 4.2, C['green_bg'], C['green'], 0.5)       # front close range
    wedge(-0.4, -1.55, 186, 8, 12, C['amber_bg'], C['amber'], 0.45)   # CMS nearside
    wedge(-0.4, 1.55, 174, 8, 12, C['amber_bg'], C['amber'], 0.45)    # CMS driver side
    wedge(-3.0, -1.3, 235, 55, 5.0, C['red_bg'], C['red'], 0.45)       # nearside BSIS radar
    wedge(-16.6, 0, 180, 60, 3.6, C['grey_bg'], C['muted'], 0.7)       # trailer reversing
    truck_top(s, X, Y)
    # rear-of-cab camera looking at trailer front
    wedge(-2.4, 0, 180, 35, 1.0, C['teal_bg'], C['teal'], 0.9)
    marks = [(1, 0.15, 0.55), (2, 0.15, -0.55), (3, 0.15, -1.05), (4, -0.4, 1.7), (4, -0.4, -1.7), (5, -0.3, -1.25),
             (6, -3.0, -1.25), (7, -2.4, 0.0), (8, -16.55, 0.0), (9, -1.0, 0.6)]
    for n, x, y in marks:
        s.circle(X(x), Y(y), 5.2, fill=C['paper'], stroke=C['ink'], sw=0.8)
        s.text(X(x), Y(y) + 2.3, str(n), size=6.2, weight=600)
    s.text(X(7.2), Y(3.4), 'forward range 150–250 m →', size=6.2, fill=C['muted'])
    s.text(X(-2), Y(4.4), 'driver side', size=6.2, fill=C['muted'])
    s.text(X(-12), Y(-2.4), 'nearside', size=6.2, fill=C['muted'])
    leg = ['1  forward camera, high on the windscreen (AEBS, LDW, signs)',
           '2  forward radar in the bumper (AEBS, ACC)',
           '3  front close-range camera or radar (moving-off, MOIS)',
           '4  camera monitor system arms (class II/IV views)',
           '5  class V/VI camera or wide mirror, nearside top corner',
           '6  nearside radar (or camera) for the blind-spot system',
           '7  rear-of-cab camera on the trailer front (articulation)',
           '8  trailer rear: reversing camera, ultrasonics (if fitted)',
           '9  driver-monitoring camera in the cab']
    for i, t in enumerate(leg):
        s.text(30 + (i // 5) * 290, 258 + (i % 5) * 12, t, size=6.4, anchor='start')
    s.text(300, 322, 'Scale 19 px per metre; wedges show direction and rough coverage, long ranges are cut at the figure edge.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.2 cab suspension
@fig('cab-mount')
def _():
    s = Svg(600, 200, 'f32', 'Side view of a truck cab on its suspension pitching against the chassis, with a cab-mounted and a chassis-mounted sensor')
    gy = 175
    s.line(20, gy, 580, gy, C['muted'], 1.0)
    # chassis frame
    s.rect(60, gy - 52, 330, 10, fill=C['grey_bg'], stroke=C['ink'], rx=1)
    for cx in (110, 300, 345):
        s.circle(cx, gy - 18, 18, fill=C['paper'], stroke=C['ink'])
    s.rect(385, gy - 62, 12, 26, fill=C['violet_bg'], stroke=C['violet'], rx=2)
    s.text(398, gy - 24, 'radar on the', size=6.0, anchor='start', fill=C['violet'])
    s.text(398, gy - 16, 'chassis bumper', size=6.0, anchor='start', fill=C['violet'])
    # cab nominal and pitched (pivot near the front lower mount)
    cab = [(300, gy - 60), (390, gy - 60), (390, gy - 160), (300, gy - 160)]
    poly(s, cab, C['navy_bg'], C['ink'], 0.9, 0.9)
    piv = (385, gy - 60)
    pc = [rot(p, math.radians(4), piv) for p in cab]
    poly(s, pc, 'none', C['red'], 1.0, 1.0, dash='4 3')
    cam = (380, gy - 150)
    pcam = rot(cam, math.radians(4), piv)
    s.rect(cam[0] - 6, cam[1] - 3, 10, 7, fill=C['teal'], stroke='none', rx=1)
    s.rect(pcam[0] - 6, pcam[1] - 3, 10, 7, fill=C['red'], stroke='none', rx=1)
    s.line(cam[0] + 4, cam[1], 580, cam[1] + 22, C['teal'], 1.0, dash='5 3')
    s.line(pcam[0] + 4, pcam[1], 580, pcam[1] + 22 + (580 - pcam[0]) * math.tan(math.radians(4)), C['red'], 1.0, dash='5 3')
    # springs
    for x0 in (305, 380):
        pts = ' '.join(f'{x0 + (4 if i % 2 else -4)},{gy - 52 - i * 1.0}' for i in range(0, 9))
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{C["ink"]}" stroke-width="0.8"/>')
    s.text(345, gy - 110, 'cab on air springs', size=6.4)
    s.text(345, gy - 101, 'and dampers', size=6.4)
    s.text(470, gy - 150, 'camera on the cab: sight line', size=6.2, anchor='start', fill=C['teal_d'])
    s.text(470, gy - 141, 'moves with every cab pitch', size=6.2, anchor='start', fill=C['teal_d'])
    s.text(470, gy - 95, 'dashed red: cab pitched under', size=6.2, anchor='start', fill=C['red'])
    s.text(470, gy - 86, 'braking (angle exaggerated)', size=6.2, anchor='start', fill=C['red'])
    s.text(200, gy - 80, 'chassis frame: carries the radar,', size=6.2, fill=C['muted'])
    s.text(200, gy - 71, 'the fifth wheel and the trailer', size=6.2, fill=C['muted'])
    s.text(300, 194, 'The cab moves relative to the chassis; sensors on the cab and sensors on the chassis see the road from different, time-varying poses.',
           size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.1 CMS interactive
FIGS['cms-plot'] = dyn(600, 200, 'f41', 'Top view of the tractor and articulated trailer with the nearside camera view, and a strip showing which outward angles the trailer occupies and which part is displayed', 'cms-dyn')


# ---------------------------------------------------------------- 5.1 turning cyclist stepper
@fig('bsis-steps')
def _():
    s = Svg(600, 245, 'f51', 'Step-through of a right-turn scenario: a cyclist approaches alongside a truck, the information signal comes on between the first and last points of information, and a warning follows when the turn starts', svg_id='bsis-svg')
    s.raw('<style>#bsis-svg [data-step]:not(.on){opacity:0}</style>')
    k = 6.0
    X = lambda x: 470 + k * x
    Y = lambda y: 95 - k * y
    # roads: main road (two lanes + cycle lane) and a side road to the right (down)
    s.rect(0, Y(4.5), 600, Y(-5.2) - Y(4.5), fill=C['grey_bg'], stroke='none', rx=0)
    s.rect(X(2), Y(-5.2), 13 * k, 245 - Y(-5.2), fill=C['grey_bg'], stroke='none', rx=0)
    s.line(0, Y(-3.0), X(2), Y(-3.0), C['green'], 1.0, dash='6 4')
    s.text(30, Y(-4.1) + 2, 'cycle lane', size=6.0, anchor='start', fill=C['green_d'])
    s.circle(X(4.5), Y(-4.1), 3.2, fill=C['red'], stroke='none')
    s.text(X(4.5) + 6, Y(-4.1) + 13, 'collision point', size=6.0, anchor='start', fill=C['red'])

    def truck(xf, step, ang=0.0, lamp=None):
        s.g(step=step)
        if ang:
            piv = (X(xf - 3.6), Y(-0.6))
            s.raw(f'<g transform="rotate({ang:.1f} {piv[0]:.1f} {piv[1]:.1f})">')
        s.rect(X(xf - 2.3), Y(0.65), 2.3 * k, 2.5 * k, fill=C['navy_bg'], stroke=C['ink'], rx=1)
        if ang:
            s.raw('</g>')
        s.rect(X(xf - 16.5), Y(0.65), 13.6 * k, 2.55 * k, fill=C['paper'], stroke=C['ink'], rx=1)
        # BSIS lateral zone 0.9-4.25 m from the nearside
        if not ang:
            s.rect(X(xf - 16.5), Y(-1.9 - 0.9), 16.5 * k, (4.25 - 0.9) * k, fill=C['amber_bg'], stroke=C['amber'], rx=0,
                   extra='fill-opacity="0.35" stroke-dasharray="3 2"')
        s.end()

    def bike(x, step, col=C['ink']):
        s.g(step=step)
        s.rect(X(x) - 5, Y(-4.1) - 2, 10, 4, fill=col, stroke='none', rx=2)
        s.circle(X(x) + 1, Y(-4.1) - 4, 2.2, fill=col, stroke='none')
        s.end()

    def lamp(step, kind):
        s.g(step=step)
        col = {'off': C['grey_bg'], 'info': C['amber'], 'warn': C['red']}[kind]
        lab = {'off': 'no signal', 'info': 'information signal', 'warn': 'warning: lamp + sound'}[kind]
        s.rect(440, 8, 150, 20, fill=C['paper'], stroke=C['line'], rx=3)
        s.circle(454, 18, 5.5, fill=col, stroke=C['ink'], sw=0.6)
        s.text(466, 20.5, lab, size=6.6, anchor='start')
        s.end()

    def mark(x, label, step, col):
        s.g(step=step)
        s.line(X(x), Y(4.5) - 2, X(x), Y(-5.2) + 2, col, 1.0, dash='3 2')
        s.text(X(x), Y(4.5) - 6, label, size=6.2, fill=col)
        s.end()

    # step 1: early, cyclist behind the trailer (case vt=10, vb=20; 2 s before FPI)
    truck(-31.7, '1')
    bike(-63.3, '1', C['teal'])
    lamp('1', 'off')
    mark(-26.1, 'FPI', '1 2 3 4', C['teal'])
    mark(-15.0, 'LPI', '1 2 3 4', C['amber_d'])
    # step 2: at FPI
    truck(-26.1, '2')
    bike(-52.2, '2', C['teal'])
    lamp('2', 'info')
    # step 3: at LPI
    truck(-15.0, '3')
    bike(-30.0, '3', C['amber_d'])
    lamp('3', 'info')
    # step 4: turn starts, cyclist alongside the cab
    truck(-3.0, '4', ang=22)
    bike(-6.0, '4', C['red'])
    lamp('4', 'warn')
    # step 5: no cyclist, static objects in the zone
    truck(-15.0, '5')
    s.g(step='5')
    s.rect(X(-24), Y(-3.4), 4.5 * k, 1.8 * k, fill=C['grey_bg'], stroke=C['ink'], rx=2)
    s.text(X(-21.7), Y(-5.2) + 9, 'parked car', size=6.0, fill=C['muted'])
    s.line(X(-8), Y(-3.2), X(-8), Y(-5.2), C['ink'], 1.2)
    s.circle(X(-8), Y(-3.2), 3.4, fill=C['paper'], stroke=C['red'], sw=1.2)
    s.text(X(-8) + 6, Y(-5.0), 'sign post', size=6.0, anchor='start', fill=C['muted'])
    s.end()
    lamp('5', 'off')
    s.text(300, 238, 'Truck 10 km/h, cyclist 20 km/h (R151 Table 1, case 1, straight-line simplification). Amber band: lateral zone 0.9–4.25 m.',
           size=6.0, fill=C['muted'])
    return s.render()


FIGS['bsis-plot'] = dyn(600, 180, 'f52', 'Road strip with the truck at the last point of information and the cyclist positions at the first and last points of information, plus a time bar', 'bsis-dyn')


# ---------------------------------------------------------------- 5.3 MOIS and reversing zones
@fig('close-zones')
def _():
    s = Svg(600, 225, 'f53', 'Top view of the front close zone of UN R159 and the rear zone of UN R158 with their test objects')
    k = 26.0
    # left: front of the cab, x forward = up on the screen
    cx, fy = 150, 165
    X = lambda y: cx - k * y
    Y = lambda x: fy - k * x
    poly(s, [(X(1.775), Y(0.8)), (X(-1.775), Y(0.8)), (X(-1.775), Y(3.7)), (X(1.775), Y(3.7))], C['amber_bg'], C['amber'], 0.9, 0.7)
    poly(s, [(X(1.275), Y(0.8)), (X(-1.275), Y(0.8)), (X(-1.275), Y(3.7)), (X(1.275), Y(3.7))], C['teal_bg'], C['teal'], 0.9, 0.55)
    s.rect(X(1.275), fy, 2.55 * k, 24, fill=C['navy_bg'], stroke=C['ink'], rx=2)
    s.text(cx, fy + 15, 'cab front', size=6.4)
    s.line(X(-1.6), Y(2.6), X(1.4), Y(2.6), C['red'], 1.1, arrow='r')
    s.text(X(-1.85), Y(2.6) + 2.3, 'child or adult crossing 3–5 km/h', size=6.2, anchor='start', fill=C['red'])
    s.line(X(-0.4), Y(0.8) - 4, X(-0.4), Y(3.4), C['green'], 1.0, arrow='g')
    s.text(X(-0.4) + 3, Y(1.4), 'cyclist 0–10 km/h', size=6.0, anchor='start', fill=C['green_d'])
    s.text(X(2.2), Y(0.8) + 2, '0.8 m', size=6.0, anchor='end', fill=C['muted'])
    s.text(X(2.2), Y(3.7) + 2, '3.7 m', size=6.0, anchor='end', fill=C['muted'])
    s.text(X(1.53), Y(3.7) - 4, '0.5 m', size=5.8, fill=C['amber_d'])
    s.text(cx, 18, 'UN R159 moving-off zone (front)', size=7.2, weight=600)
    s.text(cx, 28, 'amber: pedestrians, teal: cyclists', size=6.0, fill=C['muted'])
    # right: rear of the vehicle, x backward = down on the screen
    rx, ry = 440, 60
    Xr = lambda y: rx - k * y
    Yr = lambda x: ry + k * x
    poly(s, [(Xr(1.275), Yr(0.3)), (Xr(-1.275), Yr(0.3)), (Xr(-1.275), Yr(3.5)), (Xr(1.275), Yr(3.5))], C['violet_bg'], C['violet'], 0.9, 0.6)
    s.rect(Xr(1.275), ry - 40, 2.55 * k, 40, fill=C['grey_bg'], stroke=C['ink'], rx=2)
    s.text(rx, ry - 18, 'vehicle rear', size=6.4)
    s.rect(Xr(0.15), Yr(1.9), 0.3 * k, 0.3 * k * 0.9, fill=C['red'], stroke='none', rx=1)
    s.text(Xr(0.15) - 4, Yr(2.05) + 2, 'test object', size=6.0, anchor='end', fill=C['red'])
    s.text(Xr(0.15) - 4, Yr(2.05) + 10, '0.8 m tall, 0.3 m wide', size=6.0, anchor='end', fill=C['red'])
    s.text(Xr(-1.6), Yr(0.3) + 2, '0.3 m', size=6.0, anchor='start', fill=C['muted'])
    s.text(Xr(-1.6), Yr(3.5) + 2, '3.5 m', size=6.0, anchor='start', fill=C['muted'])
    s.text(rx, 18, 'UN R158 reversing zone (rear)', size=7.2, weight=600)
    s.text(rx, 216, 'camera view zone behind the vehicle; trucks may also use detection', size=6.0, fill=C['muted'])
    s.text(150, 216, 'lateral limits 0.5 m outboard of the vehicle sides', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.1 articulation geometry and camera image
@fig('artic-geom')
def _():
    s = Svg(600, 240, 'f61', 'Top view of a tractor and trailer at 20 degrees articulation with the rear-of-cab camera rays to the trailer front corners, and the camera image at 0 and 20 degrees')
    k = 14.0
    th = math.radians(20)
    X = lambda x: 300 + k * x
    Y = lambda y: 120 - k * y
    # tractor rotated left by 20 deg relative to the trailer: draw trailer straight, tractor rotated about kingpin
    kp = (-4.55, 0)
    tr = [(kp[0] + x, y) for x, y in [(1.6, 1.275), (1.6, -1.275), (-12.0, -1.275), (-12.0, 1.275)]]
    poly(s, [(X(x), Y(y)) for x, y in tr], C['grey_bg'], C['ink'], 0.8)
    tract = [(0, 1.25), (0, -1.25), (-2.3, -1.25), (-2.3, 1.25)]
    chas = [(-2.3, 1.1), (-2.3, -1.1), (-6.0, -1.1), (-6.0, 1.1)]
    R = lambda p: rot(p, th, kp)
    poly(s, [(X(x), Y(y)) for x, y in map(R, chas)], C['paper'], C['ink'], 0.6)
    poly(s, [(X(x), Y(y)) for x, y in map(R, tract)], C['navy_bg'], C['ink'], 0.9)
    # axes
    s.line(X(kp[0]), Y(0), X(kp[0] - 14.5), Y(0), C['muted'], 0.7, dash='4 3')
    a1 = R((kp[0] + 6, 0))
    s.line(X(kp[0]), Y(0), X(a1[0]), Y(a1[1]), C['muted'], 0.7, dash='4 3')
    b1 = R((kp[0] - 6, 0))
    s.line(X(kp[0]), Y(0), X(b1[0]), Y(b1[1]), C['red'], 0.9, dash='2 2')
    # angle arc between trailer axis (backward) and the tractor's backward axis
    r = 4.0
    pts = ' '.join(f'{X(kp[0] - r * math.cos(t)):.1f},{Y(-r * math.sin(t)):.1f}' for t in [i / 10 * th for i in range(11)])
    s.raw(f'<polyline points="{pts}" fill="none" stroke="{C["red"]}" stroke-width="1.2"/>')
    s.text(X(kp[0] - 4.8), Y(-0.9), 'θ', size=8.5, fill=C['red'], italic=True)
    s.circle(X(kp[0]), Y(0), 2.4, fill=C['red'], stroke=C['red'])
    s.text(X(kp[0]) + 2, Y(0) + 26, 'kingpin', size=6.0, anchor='start', fill=C['red'])
    # camera at back of cab, rays to trailer front corners
    cam = R((-2.4, 0))
    s.circle(X(cam[0]), Y(cam[1]), 2.6, fill=C['teal'], stroke=C['teal'])
    for c in tr[:2]:
        s.line(X(cam[0]), Y(cam[1]), X(c[0]), Y(c[1]), C['teal'], 0.8)
    s.text(X(cam[0]) + 30, Y(cam[1]) - 34, 'rear-of-cab camera', size=6.0, anchor='start', fill=C['teal_d'])
    s.line(X(cam[0]) + 30, Y(cam[1]) - 31, X(cam[0]) + 2, Y(cam[1]) - 3, C['teal'], 0.6)
    s.text(X(-9), Y(1.275) - 5, 'trailer (drawn as the reference)', size=6.2, fill=C['muted'])
    s.text(X(-3.2), Y(4.4), 'tractor, turned 20° left', size=6.2, fill=C['muted'])
    # image panel: horizontal image coordinate of the trailer front corners for theta 0 and 20 deg
    px0, pw, py0, ph = 455, 130, 150, 70
    s.rect(px0, py0, pw, ph, fill=C['paper'], stroke=C['line'], rx=2)
    s.text(px0 + pw / 2, py0 - 6, 'fisheye image (looking back)', size=6.4)
    f = 42.0

    def u_of(theta_deg, side):
        t = math.radians(theta_deg)
        camp = (-2.4, 0)
        # trailer corner in tractor frame: rotate trailer about kingpin by -theta
        c = rot((kp[0] + 1.6, 1.275 * side), -t, kp)
        dx, dy = c[0] - camp[0], c[1] - camp[1]
        return px0 + pw / 2 + f * math.atan2(dy, -dx)   # equidistant fisheye; looking back, vehicle left is image right
    for td, col, dash in ((0, C['muted'], '3 2'), (20, C['teal'], None)):
        ul, ur = u_of(td, 1), u_of(td, -1)
        lo, hi = min(ul, ur), max(ul, ur)
        attrs = f' stroke-dasharray="{dash}"' if dash else ''
        s.raw(f'<rect x="{lo:.1f}" y="{py0 + 18}" width="{hi - lo:.1f}" height="38" fill="none" stroke="{col}" stroke-width="1.3"{attrs}/>')
    s.text(px0 + pw / 2, py0 + ph + 10, 'grey dashed: θ = 0°, teal: θ = 20°', size=6.0, fill=C['muted'])
    s.text(px0 + pw / 2, py0 + ph + 19, 'the trailer face shifts and narrows', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.2 fusion errors
@fig('artic-fusion')
def _():
    d = json.loads((HERE / 'experiments' / 'articulation_series.json').read_text())
    s = Svg(600, 215, 'f62', 'Articulation angle error over a 120 second drive for camera only, kinematic model only and the fused estimate, with a 6 second camera dropout')
    x0, x1, y0, y1 = 60, 585, 30, 175
    T = lambda t: x0 + (x1 - x0) * t / 120
    lim = 6.0
    V = lambda e: (y0 + y1) / 2 - (y1 - y0) / 2 * max(-lim, min(lim, e)) / lim
    s.rect(T(60), y0, T(66) - T(60), y1 - y0, fill=C['grey_bg'], stroke='none', rx=0)
    s.text((T(60) + T(66)) / 2, y0 - 4, 'camera dropout', size=6.0, fill=C['muted'])
    for e in (-6, -3, 0, 3, 6):
        s.line(x0, V(e), x1, V(e), C['line'], 0.5 if e else 0.9)
        s.text(x0 - 5, V(e) + 2, f'{e:+d}°' if e else '0', size=6.0, anchor='end', fill=C['muted'])
    for t in range(0, 121, 20):
        s.text(T(t), y1 + 11, f'{t} s', size=6.0, fill=C['muted'])
    tt, tr = d['t'], d['truth']
    for key, col, w in (('cam', C['amber'], 0.7), ('model', C['violet'], 1.0), ('fused', C['teal_d'], 1.4)):
        pts = ' '.join(f'{T(t):.1f},{V(v - g):.1f}' for t, v, g in zip(tt, d[key], tr))
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')
    s.text(30, 105, 'error', size=6.2, fill=C['muted'])
    lg = [(C['amber'], 'camera only: RMSE 2.06°, outliers clipped at ±6°'),
          (C['violet'], 'kinematic model only (wrong wheelbase, gyro bias): 1.41°'),
          (C['teal_d'], 'fused with a 3-sigma gate: 0.45°, max 1.69°')]
    for i, (col, t) in enumerate(lg):
        s.line(70 + i * 180, 203, 86 + i * 180, 203, col, 1.6)
        s.text(90 + i * 180, 205, t, size=5.8, anchor='start')
    return s.render()


FIGS['sweep-plot'] = dyn(600, 240, 'f63', 'Top view of a 90 degree right turn with the paths of the outer front corner, the inner front wheel and the inner trailer wheels, the swept area and a waiting cyclist', 'sweep-dyn')


# ---------------------------------------------------------------- 7.1 surround view rigid vs articulated
def sv_fig(fid, theta_deg, label):
    s = Svg(600, 230, fid, label)
    k = 11.0
    X = lambda x: 400 + k * x
    Y = lambda y: 112 - k * y
    th = math.radians(theta_deg)
    kp = (-4.55, 0)
    T = lambda p: rot(p, -th, kp)

    def cov(pts, fill, stroke, op=0.45):
        poly(s, [(X(x), Y(y)) for x, y in pts], fill, stroke, 0.7, op)
    # tractor cameras: front, left, right (cab), rear-of-cab blocked by the trailer
    cov([(0.3, 3.5), (4.5, 3.5), (4.5, -3.5), (0.3, -3.5)], C['teal_bg'], C['teal'])
    cov([(1.5, 1.3), (1.5, 5.0), (-6.0, 5.0), (-6.0, 1.3)], C['amber_bg'], C['amber'])
    cov([(1.5, -1.3), (1.5, -5.0), (-6.0, -5.0), (-6.0, -1.3)], C['amber_bg'], C['amber'])
    if theta_deg is not None and abs(theta_deg) > 0:
        # trailer cameras: both sides and rear, in the trailer frame
        tl = [T((kp[0] + x, y)) for x, y in [(-1.0, 1.35), (-1.0, 5.0), (-12.5, 5.0), (-12.5, 1.35)]]
        trr = [T((kp[0] + x, y)) for x, y in [(-1.0, -1.35), (-1.0, -5.0), (-12.5, -5.0), (-12.5, -1.35)]]
        tb = [T((kp[0] + x, y)) for x, y in [(-12.2, 3.5), (-16.5, 3.5), (-16.5, -3.5), (-12.2, -3.5)]]
        for p in (tl, trr, tb):
            cov(p, C['violet_bg'], C['violet'])
    truck_top(s, X, Y, theta=th)
    if theta_deg:
        # seam markers: where tractor side coverage ends and trailer side coverage starts, outside of the turn
        s.text(X(-5.5), Y(5.9), 'seam moves with θ: blend region must be re-placed every frame', size=6.2, fill=C['red'])
        g1 = T((kp[0] - 1.0, -5.0))
        s.circle(X(-6.0), Y(-5.0), 3, fill=C['red'], stroke='none')
        s.circle(X(g1[0]), Y(g1[1]), 3, fill=C['red'], stroke='none')
        s.text(X(-3.0), Y(-6.0), 'gap or overlap opens at the coupling', size=6.2, fill=C['red'])
    return s


@fig('sv-rigid')
def _():
    s = sv_fig('f71a', 0, 'Top view: tractor with front and side surround cameras and an unequipped trailer; the trailer hides everything behind the tractor')
    s.text(400 - 110, 112 + 65, 'trailer without cameras: rear and sides of the trailer unseen', size=6.2, fill=C['muted'])
    s.text(300, 224, 'Tractor-only surround view: the rear camera of the tractor would look at the trailer front, so the view ends at the coupling.', size=6.0, fill=C['muted'])
    return s.render()


@fig('sv-artic')
def _():
    s = sv_fig('f71b', -25, 'Top view: tractor and camera-equipped trailer at 25 degrees articulation; the trailer camera coverage rotates with the trailer and the stitching seams move')
    s.text(300, 224, 'Tractor and trailer cameras at θ = −25° (turning right): two rigid bodies, one bird’s-eye image, seams placed from the measured angle.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.1 forward distances
@fig('aebs-dist')
def _():
    s = Svg(600, 150, 'f81', 'Bars comparing the distance a car and a loaded truck need at 80 km/h for warning, brake build-up and braking')
    k = 4.6
    x0 = 120
    rows = [('car', [(33.3, 'warning 1.5 s', C['amber_bg'], C['amber']), (4.4, '', C['violet_bg'], C['violet']),
                     (27.4, 'braking 9 m/s²', C['teal_bg'], C['teal'])]),
            ('loaded truck', [(33.3, 'warning 1.5 s', C['amber_bg'], C['amber']), (10.0, 'build-up', C['violet_bg'], C['violet']),
                              (49.4, 'braking 5 m/s²', C['teal_bg'], C['teal'])])]
    for i, (lab, segs) in enumerate(rows):
        y = 30 + i * 42
        s.text(x0 - 8, y + 14, lab, size=7.0, anchor='end')
        x = x0
        for d, t, f, st in segs:
            s.rect(x, y, d * k, 22, fill=f, stroke=st, rx=1)
            if t:
                s.text(x + d * k / 2, y + 14, t, size=6.2)
            x += d * k
        s.text(x + 6, y + 14, f'{sum(d for d, *_ in segs):.0f} m', size=7.0, anchor='start', weight=600)
    for m in range(0, 101, 20):
        s.line(x0 + m * k, 118, x0 + m * k, 122, C['muted'], 0.6)
        s.text(x0 + m * k, 131, f'{m} m', size=6.0, fill=C['muted'])
    s.text(300, 146, 'Assumed values (see text): brake build-up 0.2 s car, 0.45 s truck air brakes; 9 and 5 m/s²; plus the time to confirm the track.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 9.1 regulation map
@fig('reg-map')
def _():
    s = Svg(600, 260, 'f91', 'Map of the zones around a tractor-semitrailer and the regulations that cover detection or vision in each zone')
    k = 13.0
    X = lambda x: 330 + k * x
    Y = lambda y: 120 - k * y

    def zone(pts, fill, stroke):
        poly(s, [(X(x), Y(y)) for x, y in pts], fill, stroke, 0.8, 0.6)
    zone([(0.3, 2.5), (14, 2.5), (14, -2.5), (0.3, -2.5)], C['teal_bg'], C['teal'])            # forward
    zone([(0.8, 1.8), (3.7, 1.8), (3.7, -1.8), (0.8, -1.8)], C['amber_bg'], C['amber'])        # MOIS
    zone([(0, -2.2), (0, -5.5), (-16.5, -5.5), (-16.5, -2.2)], C['red_bg'], C['red'])          # BSIS nearside
    zone([(-16.8, 1.3), (-20.0, 1.3), (-20.0, -1.3), (-16.8, -1.3)], C['violet_bg'], C['violet'])  # reversing
    zone([(-2.0, 1.4), (-2.0, 4.5), (-22, 4.5), (-22, 1.4)], C['grey_bg'], C['muted'])          # indirect vision rear
    truck_top(s, X, Y)
    s.raw(f'<rect x="{X(-0.4):.1f}" y="{Y(1.6):.1f}" width="{0.9*k:.1f}" height="{3.2*k:.1f}" fill="none" stroke="{C["ink"]}" stroke-width="1.6" stroke-dasharray="3 2"/>')

    def lab(x, y, rows, col, anchor='middle'):
        for i, r in enumerate(rows):
            s.text(X(x), Y(y) + i * 8.5, r, size=6.3 if i else 6.6, weight=600 if i == 0 else 400, fill=col, anchor=anchor)
    lab(9.0, 0.3, ['forward', 'R131 AEBS', 'R130 LDWS'], C['teal_d'])
    lab(2.3, 3.6, ['close front: R159 MOIS'], C['amber_d'])
    s.line(X(2.3), Y(3.3), X(2.3), Y(1.8), C['amber'], 0.6)
    lab(-8.0, -6.5, ['nearside: R151 BSIS (turning cyclist)', 'R46 class V, IV, II fields'], C['red'])
    lab(-21.0, -2.4, ['rear: R158', 'reversing'], C['violet'], 'middle')
    lab(-12.0, 6.6, ['rear-view fields (both sides, one drawn): R46 class II and IV,', 'mirror or CMS (ISO 16505)'], C['muted'])
    lab(-0.0, -7.6, ['cab: R167 direct vision,', 'R46 class VI, DVS stars'], C['ink'])
    s.line(X(-0.0), Y(-7.0), X(0.0), Y(-1.6), C['ink'], 0.6)
    s.text(300, 252, 'Zones are schematic. Vehicle categories: N2/N3 trucks, M2/M3 buses; R151 is mandatory for N2 over 8 t and N3, optional for others.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 11.1 signal sources
@fig('signals')
def _():
    s = Svg(600, 185, 'f111', 'Block diagram of the signals a truck perception ECU reads from the tractor and trailer networks and what it drives')
    s.box(20, 20, 170, 74, 'Tractor CAN (SAE J1939)', ['wheel-based speed, gear / reverse', 'direction indicators', 'steering angle, yaw rate', 'brake and retarder state'], kind='work', size=6.2)
    s.box(20, 106, 170, 60, 'Trailer link (ISO 11992)', ['trailer present, EBS and ABS state', 'axle load (laden or empty)', 'via the coupling cable'], kind='idle', size=6.2)
    s.box(225, 50, 150, 90, 'Perception ECU', ['cameras over SerDes or Ethernet', 'radar objects over CAN/Ethernet', 'tracks, intent, signal logic', 'articulation estimate'], kind='run', size=6.2)
    s.box(410, 20, 170, 46, 'Driver HMI', ['information lamp (A-pillar)', 'warning: lamp + sound'], kind='ok', size=6.2)
    s.box(410, 76, 170, 40, 'CMS displays', ['panning from articulation'], kind='ok', size=6.2)
    s.box(410, 126, 170, 40, 'Brake system (AEBS)', ['deceleration request'], kind='bad', size=6.2)
    for y in (57, 136):
        s.line(190, y, 225, y if y < 100 else 120, C['teal'], 1.1, arrow='t')
    for y in (43, 96, 146):
        s.line(375, 95, 410, y, C['teal'], 1.1, arrow='t')
    s.text(300, 160, '24 V supply (load-dump and jump-start transients)', size=6.2, fill=C['muted'])
    s.text(300, 178, 'Perception consumes vehicle signals to decide when to inform; the networks are the source, not the topic of this chapter.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- real photos (comma10k, MIT; see book/img/CREDITS.json)
IMG = '../img/truck-perception/'


def photo_callouts(fid, label, fn, size, crop0, disp_h, x_img, left, right, note=None, h=None):
    """Photo in the middle, labels left (anchor end) and right (anchor start) with leader lines.
    left/right: lists of (label_y, rows, (x_full, y_full)) in full-resolution pixel coordinates."""
    w0, h0 = size
    k = disp_h / h0
    dw = w0 * k
    s = Svg(600, h or disp_h + (24 if note else 12), fid, label)
    s.rect(0, 0, 600, s.h, fill='#ffffff', stroke='none', rx=0)   # stays readable inside dark-mode tabs
    s.raw(f'<image href="{IMG}{fn}" x="{x_img}" y="6" width="{dw:.1f}" height="{disp_h}"/>')
    P = lambda q: (x_img + (q[0] - crop0[0]) * k, 6 + (q[1] - crop0[1]) * k)
    for side, items in (('l', left), ('r', right)):
        for ly, rows, q in items:
            px, py = P(q)
            if side == 'l':
                tx, anchor, ex = x_img - 10, 'end', x_img - 6
            else:
                tx, anchor, ex = x_img + dw + 10, 'start', x_img + dw + 6
            s.line(ex, ly - 2.5, px, py, C['amber'], 0.9)
            s.circle(px, py, 2.2, fill=C['amber'], stroke='#ffffff', sw=0.8)
            for i, r in enumerate(rows):
                s.text(tx, ly + i * 8.2, r, size=6.6 if i == 0 else 6.2, weight=600 if i == 0 else 400,
                       anchor=anchor, fill=C['ink'] if i == 0 else C['muted'])
    if note:
        s.text(300, 6 + disp_h + 14, note, size=6.0, fill=C['muted'])
    return s.render()


FIGS['photo-profile'] = photo_callouts(
    'f12a', 'Photo of a US tractor-semitrailer from the next lane with its parts labelled: cab, mirrors, steer axle, fuel tank, '
    'trailer front corner, side marker lamps, the hidden fifth wheel and kingpin above the drive axles',
    'truck-profile.jpg', (374, 640), (790, 60), 330, 204,
    left=[(70, ['Sleeper cab', 'rides on its own springs', 'on the chassis'], (930, 235)),
          (160, ['Mirrors', 'main and wide-angle'], (826, 345)),
          (228, ['Steer axle'], (826, 498)),
          (275, ['Fuel tank'], (950, 480))],
    right=[(40, ['Trailer front corner', 'the trailer body starts here'], (1008, 150)),
           (150, ['Side marker lamps', 'and reflectors'], (1040, 421)),
           (215, ['Fifth wheel and kingpin', 'hidden under the trailer front,', 'above the drive axles:',
                  'the articulation point'], (1062, 468)),
           (300, ['Drive axles (tandem)', 'carry the trailer’s front end'], (1045, 560))],
    note='US conventional tractor (bonnet ahead of the cab). The chapter’s European example is a cab-over; the coupling is the same.')

FIGS['photo-bobtail'] = photo_callouts(
    'f12b', 'Photo of a tractor without a trailer seen from behind on the left: the back wall of the cab, the coiled trailer lines, '
    'the deck plate and the drive axle',
    'tractor-no-trailer.jpg', (464, 680), (700, 0), 330, 188,
    left=[(60, ['Side of the sleeper cab'], (930, 330)),
          (250, ['Steer axle'], (790, 480))],
    right=[(40, ['Back wall of the cab', 'where a rear-of-cab camera', 'looks back at the trailer', 'front (Figure 6.1)'], (1080, 120)),
           (120, ['Coiled air and electrical', 'lines that plug into', 'the trailer'], (1115, 330)),
           (190, ['Deck plate behind the cab'], (1100, 382)),
           (250, ['Drive axle', 'the fifth wheel sits above it,', 'just out of the picture'], (1080, 570))],
    note='No trailer is coupled, so the cab’s back wall and the deck are in view; with a trailer the trailer’s side would hide them.')


@fig('photo-rain')
def _():
    w0, h0 = 1164, 690
    k = 600 / w0
    H = round(h0 * k, 1)
    s = Svg(600, H + 4, 'f33', 'Night photo through a wet windscreen next to a trailer: raindrops turn lights into blurred discs, '
            'the trailer side has almost no texture, the wheels are smeared')
    s.raw(f'<image href="{IMG}trailer-night-rain.jpg" x="0" y="0" width="600" height="{H}"/>')

    def tag(x, y, rows, q, anchor='start'):
        px, py = q[0] * k, q[1] * k
        wmax = max(len(r) for r in rows) * 6.4 * 0.55 + 10
        bx = x if anchor == 'start' else x - wmax
        s.line(bx + (0 if anchor == 'start' else wmax), y + 4, px, py, '#ffffff', 0.9)
        s.circle(px, py, 2.4, fill=C['amber'], stroke='#ffffff', sw=0.8)
        s.rect(bx, y - 4, wmax, 9 + 8.4 * (len(rows) - 1) + 3, fill='#ffffff', stroke='none', rx=2, extra=' fill-opacity="0.9"')
        for i, r in enumerate(rows):
            s.text(bx + 5, y + 4 + i * 8.4, r, size=6.4 if i == 0 else 6.0, weight=600 if i == 0 else 400,
                   anchor='start', fill=C['ink'] if i == 0 else C['muted'])
    tag(14, 40, ['Drops on the glass', 'every light becomes a blurred disc'], (470, 330))
    tag(330, 30, ['Trailer side', 'large, smooth, almost no texture'], (900, 200))
    tag(14, 300, ['Wheels and lamps', 'smeared by the long night exposure'], (860, 560))
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
