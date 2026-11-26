"""Figures for mathematics chapters 14-19 (supplement). FIGS = {name: svg}; used by gen.py.
Numbers come from the same models as experiments/*.py (seeded)."""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'write'))
from svglib import Svg, C  # noqa: E402

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


def poly(s, xs, ys, color, sw=1.3, dash=None):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in zip(xs, ys))
    s.path(d, color=color, sw=sw, dash=dash)


def axes(s, x0, y0, w, h, xlab, ylab=None, xt=(), yt=()):
    """x0,y0 = bottom-left corner. xt/yt: list of (pixel, label)."""
    s.line(x0, y0, x0 + w, y0, C['muted'], 0.8)
    s.line(x0, y0, x0, y0 - h, C['muted'], 0.8)
    for px, lab in xt:
        s.line(px, y0, px, y0 + 2.5, C['muted'], 0.7)
        s.text(px, y0 + 9, lab, size=5.8, fill=C['muted'])
    for py, lab in yt:
        s.line(x0 - 2.5, py, x0, py, C['muted'], 0.7)
        s.text(x0 - 4, py + 2, lab, size=5.8, fill=C['muted'], anchor='end')
    s.text(x0 + w / 2, y0 + 19, xlab, size=6.2, fill=C['ink'])
    if ylab:
        s.raw(f'<text x="{x0 - 24:.1f}" y="{y0 - h / 2:.1f}" font-size="6.2" fill="{C["ink"]}" text-anchor="middle" '
              f'font-family="Inter, system-ui, sans-serif" transform="rotate(-90 {x0 - 24:.1f} {y0 - h / 2:.1f})">{ylab}</text>')


# ---------------------------------------------------------------- 14.1 Poisson process
@fig('poisson-process')
def _():
    rng = np.random.default_rng(7)
    lam = 0.5                                   # events per hour
    s = Svg(600, 300, 'm141', 'A Poisson process: random event times on a 40 hour timeline, the histogram of counts per '
            '4 hour window compared with the Poisson distribution, and the histogram of gaps between events compared '
            'with the exponential distribution')
    # timeline
    t, ev = 0.0, []
    while True:
        t += rng.exponential(1 / lam)
        if t > 40:
            break
        ev.append(t)
    X = lambda h: 50 + h * 12.5
    s.text(50, 18, f'One 40-hour drive log: {len(ev)} false alarms at random times (rate 0.5 per hour)', size=6.8,
           anchor='start', weight=600)
    s.line(50, 50, 550, 50, C['muted'], 0.9)
    for k in range(11):
        s.line(X(4 * k), 50, X(4 * k), 54, C['muted'], 0.7)
        s.text(X(4 * k), 63, f'{4 * k} h', size=5.8, fill=C['muted'])
    for k in range(10):
        n = sum(1 for e in ev if 4 * k <= e < 4 * k + 4)
        s.rect(X(4 * k) + 1, 28, 48, 18, fill=C['teal_bg'] if k % 2 == 0 else C['grey_bg'], stroke='none', rx=2)
        s.text(X(4 * k) + 25, 40.5, f'{n}', size=6.4, fill=C['teal_d'], weight=600)
    for e in ev:
        s.line(X(e), 46, X(e), 54, C['red'], 1.4)
    s.text(550, 76, 'numbers in the bands: count per 4-hour window', size=5.8, fill=C['muted'], anchor='end')
    # big simulation for histograms
    gaps = rng.exponential(1 / lam, 20000)
    counts = rng.poisson(lam * 4, 20000)
    # left: counts
    x0, y0, w, h = 70, 270, 200, 150
    ks = np.arange(0, 9)
    emp = np.array([(counts == k).mean() for k in ks])
    pm = np.array([math.exp(-2) * 2 ** k / math.factorial(k) for k in ks])
    bw = w / len(ks)
    Y = lambda p: y0 - p / 0.3 * h
    for k in ks:
        s.rect(x0 + k * bw + 3, Y(emp[k]), bw - 6, y0 - Y(emp[k]), fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=1)
        s.circle(x0 + k * bw + bw / 2, Y(pm[k]), 2.2, fill=C['red'], stroke='none')
    axes(s, x0, y0, w, h, 'false alarms in a 4-hour window', 'probability',
         [(x0 + k * bw + bw / 2, str(k)) for k in ks], [(Y(v), f'{v:.1f}') for v in (0, .1, .2, .3)])
    s.text(x0 + w / 2, 104, 'Counts: Poisson(λt = 2)', size=6.8, weight=600)
    # right: gaps
    x1 = 360
    edges = np.linspace(0, 8, 17)
    hist, _ = np.histogram(gaps, edges, density=True)
    Xg = lambda g: x1 + g / 8 * w
    Yg = lambda p: y0 - p / 0.5 * h
    for i in range(16):
        s.rect(Xg(edges[i]) + 0.6, Yg(hist[i]), Xg(edges[1]) - x1 - 1.2, y0 - Yg(hist[i]), fill=C['amber_bg'],
               stroke=C['amber'], sw=0.7, rx=1)
    gs = np.linspace(0, 8, 80)
    poly(s, [Xg(g) for g in gs], [Yg(lam * math.exp(-lam * g)) for g in gs], C['red'], 1.3)
    axes(s, x1, y0, w, h, 'hours between consecutive false alarms', None,
         [(Xg(g), f'{g}') for g in (0, 2, 4, 6, 8)], [(Yg(v), f'{v:.1f}') for v in (0, .25, .5)])
    s.text(x1 + w / 2, 104, 'Gaps: exponential, mean 1/λ = 2 h', size=6.8, weight=600)
    s.text(x1 + w - 4, 132, 'red: theory', size=5.8, fill=C['red'], anchor='end')
    s.text(x1 + w - 4, 141, 'bars: 20 000 simulated', size=5.8, fill=C['muted'], anchor='end')
    return s.render()


# ---------------------------------------------------------------- 15.1 surprise and entropy
@fig('entropy')
def _():
    s = Svg(600, 200, 'm151', 'Left: surprise in bits, minus log2 of p, falls from large values for rare events to zero '
            'for certain ones. Right: entropy of a yes/no variable peaks at 1 bit when both outcomes are equally likely')
    x0, y0, w, h = 60, 170, 210, 130
    ps = np.linspace(0.01, 1, 120)
    X = lambda p: x0 + p * w
    Y = lambda b: y0 - b / 7 * h
    poly(s, [X(p) for p in ps], [Y(-math.log2(p)) for p in ps], C['teal'], 1.5)
    for p, lab in ((0.5, '1 bit'), (0.125, '3 bits'), (0.01, '6.6 bits')):
        s.circle(X(p), Y(-math.log2(p)), 2.2, fill=C['teal_d'], stroke='none')
        s.text(X(p) + 5, Y(-math.log2(p)) + 2, f'p = {p}: {lab}', size=5.9, anchor='start', fill=C['teal_d'])
    axes(s, x0, y0, w, h, 'probability p of the outcome', 'surprise (bits)',
         [(X(v), str(v)) for v in (0, .25, .5, .75, 1)], [(Y(v), str(v)) for v in (0, 2, 4, 6)])
    s.text(x0 + w / 2, 26, 'Surprise of one outcome: −log₂ p', size=6.8, weight=600)
    x1 = 350
    Yh = lambda b: y0 - b * h
    qs = np.linspace(0.001, 0.999, 150)
    poly(s, [x1 + q * w for q in qs], [Yh(-(q * math.log2(q) + (1 - q) * math.log2(1 - q))) for q in qs], C['amber_d'], 1.5)
    for q in (0.5, 0.9, 0.99):
        H = -(q * math.log2(q) + (1 - q) * math.log2(1 - q))
        s.circle(x1 + q * w, Yh(H), 2.2, fill=C['amber_d'], stroke='none')
        s.text(x1 + q * w - 4, Yh(H) - 4, f'{q}: {H:.2f}', size=5.9, anchor='end', fill=C['amber_d'])
    axes(s, x1, y0, w, h, 'probability of "yes"', 'entropy (bits)',
         [(x1 + v * w, str(v)) for v in (0, .25, .5, .75, 1)], [(Yh(v), str(v)) for v in (0, .5, 1)])
    s.text(x1 + w / 2, 26, 'Entropy = average surprise', size=6.8, weight=600)
    return s.render()


FIGS['softmax-plot'] = dyn(600, 190, 'm152', 'Bar charts of logits, softmax probabilities and the cross-entropy gradient '
                           'for three classes, redrawn as the sliders change', 'sm-dyn')


# ---------------------------------------------------------------- 15.3 forward vs reverse KL
@fig('kl-fit')
def _():
    from math import exp, sqrt, pi
    s = Svg(600, 190, 'm153', 'A two-peaked distribution p fitted by a single Gaussian q. Minimising KL(p||q) gives a '
            'wide Gaussian covering both peaks; minimising KL(q||p) gives a narrow Gaussian sitting on one peak')
    N = lambda x, m, sd: exp(-(x - m) ** 2 / (2 * sd * sd)) / (sd * sqrt(2 * pi))
    P = lambda x: 0.5 * N(x, -2, .6) + 0.5 * N(x, 2, .6)
    xs = np.linspace(-5, 5, 200)
    for k, (title, m, sd, col, note) in enumerate((
            ('Forward KL(p‖q): q must cover p', 0.0, 2.088, C['teal'], 'μ = 0, σ = 2.09: mass where p has none'),
            ('Reverse KL(q‖p): q must avoid where p is empty', 1.997, 0.605, C['red'], 'μ = 2.0, σ = 0.61: one peak ignored'))):
        x0, y0, w, h = 40 + k * 290, 160, 250, 120
        X = lambda x: x0 + (x + 5) / 10 * w
        Y = lambda v: y0 - v / 0.7 * h
        s.path('M' + ' L'.join(f'{X(x):.1f},{Y(P(x)):.1f}' for x in xs) + f' L{X(5):.1f},{y0} L{X(-5):.1f},{y0} Z',
               color=C['line'], sw=0.8, fill=C['grey_bg'])
        poly(s, [X(x) for x in xs], [Y(N(x, m, sd)) for x in xs], col, 1.6)
        axes(s, x0, y0, w, h, 'x', None, [(X(v), str(v)) for v in (-4, -2, 0, 2, 4)])
        s.text(x0 + w / 2, 24, title, size=6.8, weight=600)
        s.text(x0 + w / 2, 36, note, size=6.0, fill=col)
        s.text(X(-2), Y(P(-2)) - 5, 'p', size=6.4, fill=C['muted'], italic=True)
    return s.render()


FIGS['oc-plot'] = dyn(600, 200, 'm161', 'Probability that a validation campaign passes, plotted against the true failure '
                      'rate, for the sample size and allowed failures chosen with the sliders', 'oc-dyn')


# ---------------------------------------------------------------- 16.3 two kinds of error
@fig('test-errors')
def _():
    from math import exp, sqrt, pi
    s = Svg(600, 200, 'm162', 'Distribution of the measured recall gain if the new model is not better (grey) and if '
            'it is truly 1 point better (teal). A threshold controls false alarms (alpha) and misses (beta)')
    N = lambda x, m, sd: exp(-(x - m) ** 2 / (2 * sd * sd)) / (sd * sqrt(2 * pi))
    sd = 0.65                                   # standard error of the gain, points (n = 2000 per model, unpaired)
    thr = 1.96 * sd
    x0, y0, w, h = 60, 165, 480, 120
    X = lambda x: x0 + (x + 2.5) / 6 * w
    Y = lambda v: y0 - v / 0.65 * h
    xs = np.linspace(-2.5, 3.5, 240)
    # alpha region (right tail of null), beta region (left of thr under alt)
    xa = [x for x in xs if x >= thr]
    s.path(f'M{X(thr):.1f},{y0} L' + ' L'.join(f'{X(x):.1f},{Y(N(x, 0, sd)):.1f}' for x in xa) + f' L{X(xa[-1]):.1f},{y0} Z',
           color='none', fill=C['red_bg'])
    xb = [x for x in xs if x <= thr]
    s.path(f'M{X(xb[0]):.1f},{y0} L' + ' L'.join(f'{X(x):.1f},{Y(N(x, 1, sd)):.1f}' for x in xb) + f' L{X(thr):.1f},{y0} Z',
           color='none', fill=C['amber_bg'])
    poly(s, [X(x) for x in xs], [Y(N(x, 0, sd)) for x in xs], C['muted'], 1.4)
    poly(s, [X(x) for x in xs], [Y(N(x, 1, sd)) for x in xs], C['teal'], 1.4)
    s.line(X(thr), y0, X(thr), 30, C['ink'], 1.0, dash='3,2')
    s.text(X(thr) + 4, 34, f'decision threshold: +{thr:.2f} points (α = 5 %)', size=6.2, anchor='start')
    s.text(X(0), Y(N(0, 0, sd)) - 5, 'H₀: no real gain', size=6.4, fill=C['muted'])
    s.text(X(1) + 30, Y(N(1, 1, sd)) + 8, 'H₁: +1 point real gain', size=6.4, fill=C['teal_d'], anchor='start')
    s.text(X(1.75), y0 - 8, 'α: false "better"', size=5.9, fill=C['red'], anchor='start')
    s.text(X(0.75), y0 - 8, 'β: missed', size=5.9, fill=C['amber_d'], anchor='end')
    beta = 0.5 * (1 + math.erf((thr - 1) / sd / math.sqrt(2)))
    s.text(X(0.75), y0 - 1, f'real gain ({beta * 100:.0f} %)', size=5.9, fill=C['amber_d'], anchor='end')
    axes(s, x0, y0, w, h, 'measured recall gain of the new model (percentage points), 2 000 objects each, unpaired', None,
         [(X(v), f'{v:+g}') for v in (-2, -1, 0, 1, 2, 3)])
    return s.render()


# ---------------------------------------------------------------- 17.1 manifold
@fig('manifold')
def _():
    s = Svg(600, 220, 'm171', 'Left: rotations in the plane form a circle. A step along the tangent leaves the circle; '
            'the exponential map wraps the same step back onto it. Right: the on-manifold Gauss-Newton loop')
    cx, cy, r = 150, 132, 70
    s.circle(cx, cy, r, fill='none', stroke=C['line'], sw=1.2)
    s.text(cx, cy + 4, 'SO(2): all 2D', size=6.2, fill=C['muted'])
    s.text(cx, cy + 13, 'rotations', size=6.2, fill=C['muted'])
    a = math.radians(30)
    px, py = cx + r * math.cos(a), cy - r * math.sin(a)
    tx, ty = -math.sin(a), -math.cos(a)                # tangent direction (counter-clockwise on screen)
    L = 55
    s.line(px - tx * 34, py - ty * 34, px + tx * (L + 14), py + ty * (L + 14), C['amber'], 0.9, dash='3,2')
    s.text(px - tx * 34 + 4, py - ty * 34 + 8, 'tangent line: so(2)', size=6.0, fill=C['amber_d'], anchor='start')
    qx, qy = px + tx * L, py + ty * L
    s.line(px, py, qx, qy, C['red'], 1.4, arrow='r')
    s.circle(qx, qy, 2.8, fill=C['red'], stroke='none')
    s.text(qx + 7, qy + 3, 'R + δ: off the circle', size=6.0, fill=C['red'], anchor='start')
    b = a + L / r
    ex, ey = cx + r * math.cos(b), cy - r * math.sin(b)
    arc = ' '.join(f'{cx + r * math.cos(t):.1f},{cy - r * math.sin(t):.1f}' for t in np.linspace(a, b, 20))
    s.path('M' + arc.replace(' ', ' L'), color=C['teal'], sw=2.0, arrow='t')
    s.circle(ex, ey, 2.8, fill=C['teal'], stroke='none')
    s.text(ex - 6, ey - 6, 'R · exp(δ)', size=6.2, fill=C['teal_d'], anchor='end')
    s.circle(px, py, 3, fill=C['ink'], stroke='none')
    s.text(px + 6, py + 3, 'R', size=7, anchor='start', weight=600)
    s.text(cx, 22, 'Same step δ, two ways to apply it', size=6.8, weight=600)
    # loop
    bx = 330
    steps = [('1  Residuals r(R)', 'reprojection or alignment errors'),
             ('2  Jacobian J = ∂r/∂δ', 'derivative w.r.t. a small rotation δ ∈ ℝ³'),
             ('3  Solve (JᵀJ + λI) δ = −Jᵀr', 'an ordinary 3-vector, no constraints'),
             ('4  Retract: R ← R · exp(δ^)', 'stays a rotation, no re-normalising')]
    for i, (t, sub) in enumerate(steps):
        y = 34 + i * 44
        s.box(bx, y, 240, 32, t, [sub], kind='ok' if i == 3 else 'idle', size=6.0, tsize=6.9)
        if i < 3:
            s.line(bx + 120, y + 32, bx + 120, y + 44, C['muted'], 0.9, arrow='a')
    s.path(f'M{bx + 240},{34 + 3 * 44 + 16} C{bx + 268},{34 + 3 * 44 + 16} {bx + 268},{50} {bx + 240},{50}',
           color=C['muted'], sw=0.9, arrow='a')
    s.text(bx + 120, 214, 'repeat until δ is tiny', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 18.1 computational graph stepper
@fig('autodiff-graph')
def _():
    s = Svg(600, 210, 'm181', 'Computational graph of f(x, y) = x y + sin x at x = 2, y = 3, with the forward pass '
            'values and the backward pass adjoints that give df/dx = 2.584 and df/dy = 2', svg_id='m181svg')
    s.raw('<style>#m181svg [data-step]:not(.on){opacity:0}</style>')
    N = {'x': (70, 60), 'y': (70, 160), 'mul': (250, 110), 'sin': (250, 30), 'add': (430, 70), 'f': (560, 70)}
    lab = {'x': 'x', 'y': 'y', 'mul': 'a = x · y', 'sin': 'b = sin x', 'add': 'f = a + b', 'f': 'f'}
    for a_, b_ in (('x', 'mul'), ('y', 'mul'), ('x', 'sin'), ('mul', 'add'), ('sin', 'add'), ('add', 'f')):
        (x1, y1), (x2, y2) = N[a_], N[b_]
        s.line(x1 + 40 if a_ in ('x', 'y') else x1 + 48, y1, x2 - 48 if b_ != 'f' else x2 - 20, y2, C['line'], 1.0, arrow='a')
    for k, (x, y) in N.items():
        if k == 'f':
            continue
        wbox = 80 if k in ('x', 'y') else 96
        s.box(x - wbox / 2, y - 14, wbox, 28, lab[k], [], kind='idle', size=6.2, tsize=7.2)
    s.text(N['f'][0], N['f'][1] + 3, 'output', size=6.4, fill=C['muted'])
    # step 1: forward values
    s.g(step='1 2 3 4')
    for k, v in (('x', '2'), ('y', '3'), ('mul', '6'), ('sin', '0.909'), ('add', '6.909')):
        x, y = N[k]
        s.text(x, y - 18, '= ' + v, size=6.4, fill=C['teal_d'], weight=600)
    s.end()
    # step 2: seed
    s.g(step='2 3 4')
    s.text(N['add'][0], N['add'][1] + 26, 'f̄ = 1', size=6.4, fill=C['red'], weight=600)
    s.end()
    s.g(step='3 4')
    s.text(N['mul'][0], N['mul'][1] + 26, 'ā = f̄ · ∂f/∂a = 1', size=6.4, fill=C['red'], weight=600)
    s.text(N['sin'][0] + 52, N['sin'][1] + 4, 'b̄ = 1', size=6.4, fill=C['red'], weight=600, anchor='start')
    s.end()
    s.g(step='4')
    s.text(N['x'][0] - 40, N['x'][1] + 26, 'x̄ = ā·y + b̄·cos x', size=6.4, fill=C['red'], weight=600, anchor='start')
    s.text(N['x'][0] - 40, N['x'][1] + 35, '   = 3 − 0.416 = 2.584', size=6.4, fill=C['red'], weight=600, anchor='start')
    s.text(N['y'][0], N['y'][1] + 26, 'ȳ = ā · x = 2', size=6.4, fill=C['red'], weight=600)
    s.end()
    return s.render()


# ---------------------------------------------------------------- 19.1 BA structure
@fig('ba-structure')
def _():
    s = Svg(600, 240, 'm191', 'Bundle adjustment structure for 3 cameras and 6 points: the graph of parameter blocks '
            'and residual blocks, the sparse Jacobian it produces, and the small reduced camera system after the Schur '
            'complement')
    cams, pts = 3, 6
    seen = [(c, p) for p in range(pts) for c in range(cams) if not (p in (0, 1) and c == 2) and not (p in (4, 5) and c == 0)]
    # left: graph
    s.text(95, 18, '1  Problem as a graph', size=6.8, weight=600)
    CX = lambda c: 40 + c * 55
    PX = lambda p: 20 + p * 30
    for c, p in seen:
        s.line(CX(c), 52, PX(p), 150, C['line'], 0.8)
    for c in range(cams):
        s.box(CX(c) - 18, 36, 36, 18, f'cam {c}', [], kind='work', size=6, tsize=6.2)
    for p in range(pts):
        s.circle(PX(p), 156, 7, fill=C['teal_bg'], stroke=C['teal'], sw=0.8)
        s.text(PX(p), 158.5, f'P{p}', size=5.6, fill=C['teal_d'])
    s.text(95, 186, 'each line = one residual block', size=6.0, fill=C['muted'])
    s.text(95, 195, '(2 residuals: u and v error)', size=6.0, fill=C['muted'])
    s.text(95, 210, 'cam 0 fixed: removes the gauge', size=6.0, fill=C['muted'])
    # middle: Jacobian
    x0, y0 = 220, 34
    cw, ph = 9, 4.6
    s.text(300, 18, '2  Jacobian sparsity', size=6.8, weight=600)
    ncol = cams * 2 + pts
    s.rect(x0, y0, ncol * cw, len(seen) * ph * 2 / 2, fill='none', stroke=C['line'], sw=0.6, rx=0)
    for i, (c, p) in enumerate(sorted(seen, key=lambda t: (t[1], t[0]))):
        y = y0 + i * ph
        s.rect(x0 + c * 2 * cw, y, 2 * cw, ph, fill=C['amber'], stroke='none', rx=0)
        s.rect(x0 + cams * 2 * cw + p * cw, y, cw, ph, fill=C['teal'], stroke='none', rx=0)
    s.line(x0 + cams * 2 * cw, y0 - 3, x0 + cams * 2 * cw, y0 + len(seen) * ph + 3, C['ink'], 0.7, dash='2,2')
    s.text(x0 + cams * cw, y0 + len(seen) * ph + 10, 'cameras (6 each)', size=5.8, fill=C['amber_d'])
    s.text(x0 + cams * 2 * cw + pts * cw / 2, y0 + len(seen) * ph + 10, 'points (3)', size=5.8, fill=C['teal_d'])
    s.text(x0 + ncol * cw / 2, y0 + len(seen) * ph + 22, 'rows: residual blocks; most entries zero', size=5.8, fill=C['muted'])
    # right: normal equations / Schur
    s.text(500, 18, '3  Schur complement', size=6.8, weight=600)
    bx, by, sz = 440, 40, 110
    k = sz * 0.4
    s.rect(bx, by, k, k, fill=C['amber_bg'], stroke=C['amber'], sw=0.7, rx=0)
    s.rect(bx + k, by, sz - k, k, fill=C['grey_bg'], stroke=C['line'], sw=0.6, rx=0)
    s.rect(bx, by + k, k, sz - k, fill=C['grey_bg'], stroke=C['line'], sw=0.6, rx=0)
    s.rect(bx + k, by + k, sz - k, sz - k, fill='#ffffff', stroke=C['line'], sw=0.6, rx=0)
    for p in range(pts):
        d = (sz - k) / pts
        s.rect(bx + k + p * d + 0.5, by + k + p * d + 0.5, d - 1, d - 1, fill=C['teal'], stroke='none', rx=0)
    s.text(bx + k / 2, by + k / 2 + 2, 'B', size=7, weight=600)
    s.text(bx + k + (sz - k) / 2, by + k / 2 + 2, 'E', size=7, weight=600)
    s.text(bx + sz + 4, by + k + (sz - k) / 2, 'C: 3×3 blocks,', size=5.8, anchor='start', fill=C['teal_d'])
    s.text(bx + sz + 4, by + k + (sz - k) / 2 + 8, 'trivial to invert', size=5.8, anchor='start', fill=C['teal_d'])
    s.text(bx + sz / 2, by + sz + 14, 'eliminate points:', size=6.0, fill=C['muted'])
    s.text(bx + sz / 2, by + sz + 25, '(B − E C⁻¹ Eᵀ) δcam = …', size=6.4, mono=True)
    s.text(bx + sz / 2, by + sz + 37, 'size = cameras only', size=6.0, fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8') if (HERE / 'interactive.js').exists() else ''
