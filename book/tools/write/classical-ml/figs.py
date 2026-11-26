"""Figures of ch/classical-ml.html. Data figures read the JSON written by experiments/*.py and check_interactive.js."""
import json, math
from pathlib import Path
import numpy as np
from svglib import Svg, C

HERE = Path(__file__).resolve().parent
OUTD = HERE / 'experiments' / 'out'
LD = lambda n: json.loads((OUTD / n).read_text())
T2, EV, BV, SC, PATHS = LD('toy2d.json'), LD('eval.json'), LD('bv.json'), LD('scores.json'), LD('paths.json')
FIGS = {}


def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco


CL = [C['teal'], C['amber'], C['violet'], C['red'], C['navy_bg']]


def dots(s, pts, color, r=1.6, op=0.9):
    """Many points as one path of zero-length round-capped segments (small SVG)."""
    if not len(pts): return
    d = ''.join(f'M{x:.1f} {y:.1f}h0' for x, y in pts)
    s.raw(f'<path d="{d}" stroke="{color}" stroke-width="{2*r}" stroke-linecap="round" fill="none" opacity="{op}"/>')


def axes(s, x0, y0, w, h, xr, yr, xt=(), yt=(), xl='', yl='', fmt=str, yfmt=None, grid=True, frame=True):
    X = lambda v: x0 + (v - xr[0]) / (xr[1] - xr[0]) * w
    Y = lambda v: y0 + h - (v - yr[0]) / (yr[1] - yr[0]) * h
    if frame: s.rect(x0, y0, w, h, fill=C['paper'], stroke=C['line'], sw=0.8, rx=0)
    for v in xt:
        if grid: s.line(X(v), y0, X(v), y0 + h, '#e3e7ed', 0.6)
        s.text(X(v), y0 + h + 8, fmt(v), size=5.8, fill=C['muted'])
    for v in yt:
        if grid: s.line(x0, Y(v), x0 + w, Y(v), '#e3e7ed', 0.6)
        s.text(x0 - 3, Y(v) + 2, (yfmt or fmt)(v), size=5.8, fill=C['muted'], anchor='end')
    if xl: s.text(x0 + w / 2, y0 + h + 17, xl, size=6, fill=C['muted'])
    if yl: s.raw(f'<text x="{x0-20}" y="{y0+h/2}" font-size="6" fill="{C["muted"]}" text-anchor="middle" '
                 f'font-family="Inter, system-ui, sans-serif" transform="rotate(-90 {x0-20} {y0+h/2})">{yl}</text>')
    return X, Y


def pline(s, pts, color, sw=1.3, dash=None):
    s.path('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts), color, sw, dash=dash)


def contour(P, X, Y, xs, ys, level=0.5):
    """Marching squares: line segments where the grid P crosses `level`."""
    P = np.asarray(P); segs = []
    for i in range(P.shape[0] - 1):
        for j in range(P.shape[1] - 1):
            c = [(xs[j], ys[i], P[i, j]), (xs[j + 1], ys[i], P[i, j + 1]), (xs[j + 1], ys[i + 1], P[i + 1, j + 1]), (xs[j], ys[i + 1], P[i + 1, j])]
            pts = []
            for k in range(4):
                (xa, ya, va), (xb, yb, vb) = c[k], c[(k + 1) % 4]
                if (va - level) * (vb - level) < 0:
                    t = (level - va) / (vb - va); pts.append((xa + t * (xb - xa), ya + t * (yb - ya)))
            for k in range(0, len(pts) - 1, 2): segs.append((pts[k], pts[k + 1]))
    return ''.join(f'M{X(a[0]):.1f} {Y(a[1]):.1f}L{X(b[0]):.1f} {Y(b[1]):.1f}' for a, b in segs)


# ================================================================ Chapter 1
@fig('setups')
def _():
    s = Svg(600, 200, 'f11', 'Four learning setups: supervised learning maps inputs to given labels; unsupervised learning finds structure '
            'without labels; self-supervised learning hides part of the input and predicts it; reinforcement learning acts and learns from reward.')
    W, H, Y0 = 138, 168, 16
    titles = [('Supervised', 'inputs + labels'), ('Unsupervised', 'inputs only'), ('Self-supervised', 'labels made from the data'), ('Reinforcement', 'actions + reward')]
    for k, (t, sub) in enumerate(titles):
        x = 8 + k * 148
        s.rect(x, Y0, W, H, fill=C['grey_bg'], stroke=C['line'], rx=5)
        s.text(x + W / 2, Y0 + 14, t, size=7.6, weight=600)
        s.text(x + W / 2, Y0 + 24, sub, size=6, fill=C['muted'])
    # supervised: table rows -> label
    x = 8
    for r_ in range(4):
        y = 52 + r_ * 16
        for c_ in range(3): s.rect(x + 14 + c_ * 20, y, 18, 11, fill=C['paper'], stroke=C['line'], sw=0.6, rx=1)
        s.line(x + 76, y + 5.5, x + 92, y + 5.5, C['muted'], 0.8, arrow='a')
        lab = ['churn', 'stay', 'stay', 'churn'][r_]
        s.rect(x + 95, y, 32, 11, fill=C['amber_bg'] if lab == 'churn' else C['teal_bg'], stroke=C['line'], sw=0.6, rx=1)
        s.text(x + 111, y + 8, lab, size=5.8)
    s.lines(x + W / 2, 130, ['learn f(x) ≈ y', 'churn, fraud, prices,', 'spam, demand'], size=6, fill=C['ink'])
    # unsupervised: points in two groups
    x = 156
    rs = np.random.default_rng(2)
    a = rs.normal([x + 45, 78], [9, 8], (25, 2)); b = rs.normal([x + 95, 98], [10, 8], (25, 2))
    dots(s, a, C['teal'], 1.8); dots(s, b, C['amber'], 1.8)
    s.circle(x + 45, 78, 22, fill='none', stroke=C['teal'], sw=0.7); s.circle(x + 95, 98, 23, fill='none', stroke=C['amber'], sw=0.7)
    s.lines(x + W / 2, 140, ['find groups, directions,', 'anomalies: segments, PCA'], size=6)
    # self-supervised: masked sequence
    x = 304
    words = ['the', 'bill', '▢', 'too', 'high']
    for i, w_ in enumerate(words):
        s.rect(x + 8 + i * 25, 60, 23, 13, fill=C['violet_bg'] if w_ == '▢' else C['paper'], stroke=C['line'], sw=0.6, rx=2)
        s.text(x + 19.5 + i * 25, 69, w_, size=6)
    s.line(x + 69, 76, x + 69, 92, C['violet'], 0.9, arrow='a'); s.text(x + 69, 101, 'predict "is"', size=6.2, fill=C['violet'])
    s.lines(x + W / 2, 125, ['mask part of the input,', 'predict it; gives features', 'for later supervised use', '(LLMs, image encoders)'], size=6)
    # RL: agent-environment loop
    x = 452
    s.box(x + 14, 52, 50, 22, 'Agent', kind='run', size=6.4)
    s.box(x + 76, 92, 50, 22, 'World', kind='work', size=6.4)
    s.path(f'M{x+64} 63 C{x+100} 63 {x+101} 75 {x+101} 92', C['teal'], 0.9, arrow='t')
    s.path(f'M{x+76} 103 C{x+39} 103 {x+39} 92 {x+39} 74', C['amber'], 0.9, arrow='a')
    s.text(x + 113, 72, 'action', size=5.8, fill=C['teal']); s.text(x + 28, 112, 'state, reward', size=5.8, fill=C['amber_d'])
    s.lines(x + W / 2, 135, ['maximise reward over time:', 'games, robots, ads,', 'RLHF for LLMs'], size=6)
    s.text(300, 197, 'This chapter is mostly about the first two columns, on tabular data.', size=6.2, fill=C['muted'])
    return s.render()


@fig('workflow')
def _():
    s = Svg(600, 150, 'f12', 'The workflow of a classical ML project from the business question to monitoring, with the chapter that covers each step.')
    steps = [('Question', ['what decision,', 'what cost?'], '1.2'), ('Data', ['one row per', 'entity + time'], '9.1'), ('Split', ['train / val /', 'test, by time'], '7'),
             ('Features', ['encode, scale,', 'aggregate'], '9'), ('Train', ['several model', 'families'], '3–6'), ('Evaluate', ['metric, threshold,', 'calibration'], '8'),
             ('Deploy', ['score, act,', 'monitor drift'], '10')]
    W, G = 76, 9
    for i, (t, rows, ch) in enumerate(steps):
        x = 10 + i * (W + G)
        s.box(x, 30, W, 46, t, rows, kind='work' if i in (4,) else ('run' if i in (5,) else 'idle'), size=6)
        s.text(x + W / 2, 88, 'ch. ' + ch, size=5.8, fill=C['muted'])
        if i < len(steps) - 1: s.line(x + W, 53, x + W + G, 53, C['muted'], 0.9, arrow='a')
    s.path('M532 76 C532 128 300 128 54 80', C['amber'], 0.9, arrow='a', dash='3 2')
    s.text(300, 122, 'monitoring finds drift or new questions: the loop starts again', size=6.2, fill=C['amber_d'])
    s.text(300, 16, 'Most of the effort sits left of "Train"; the model family is one choice of many.', size=6.4, fill=C['muted'])
    return s.render()


# ================================================================ Chapter 2
@fig('bv-curve')
def _():
    s = Svg(600, 200, 'f21', 'Bias squared, variance and expected test error of polynomial fits versus polynomial degree, estimated from 300 '
            'training sets of 20 points each. Bias falls and variance rises; the total error is lowest at degree 3.')
    D = [r for r in BV if r[0] <= 11]
    X, Y = axes(s, 60, 20, 330, 150, (0.5, 11.5), (0, 0.6), xt=range(1, 12), yt=[0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
                xl='model complexity: polynomial degree', yl='squared error', yfmt=lambda v: f'{v:.1f}')
    cl = lambda v: min(v, 0.6)
    s.line(X(0.5), Y(0.09), X(11.5), Y(0.09), C['muted'], 0.8, dash='3 2'); s.text(X(11.4), Y(0.09) - 3, 'noise σ² = 0.09 (irreducible)', size=5.8, fill=C['muted'], anchor='end')
    pline(s, [(X(r[0]), Y(cl(r[1]))) for r in D], C['amber'], 1.4)
    pline(s, [(X(r[0]), Y(cl(r[2]))) for r in D], C['violet'], 1.4)
    pline(s, [(X(r[0]), Y(cl(r[3]))) for r in D], C['ink'], 1.8)
    for r in D:
        s.circle(X(r[0]), Y(cl(r[3])), 1.8, fill=C['ink'], stroke=C['ink'], sw=0.5)
    best = min(D, key=lambda r: r[3])
    s.circle(X(best[0]), Y(best[3]), 4, fill='none', stroke=C['red'], sw=1.1)
    s.text(X(best[0]) + 6, Y(best[3]) + 14, f'best: degree {best[0]}, {best[3]:.2f}', size=6, fill=C['red'], anchor='start')
    s.text(X(11.3), Y(0.585), '↑ 1.18 at degree 11', size=5.8, fill=C['ink'], anchor='end')
    lx = 410
    for i, (lab, col, sub) in enumerate([('bias²', C['amber'], 'model too simple to follow the truth'), ('variance', C['violet'], 'fit changes with each training sample'),
                                          ('expected test error', C['ink'], '= bias² + variance + noise')]):
        y = 44 + i * 30
        s.line(lx, y, lx + 18, y, col, 1.8); s.text(lx + 24, y + 2, lab, size=6.6, weight=600, anchor='start')
        s.text(lx + 24, y + 11, sub, size=5.8, fill=C['muted'], anchor='start')
    s.rect(lx - 4, 140, 186, 34, fill=C['amber_bg'], stroke=C['line'], rx=3)
    s.lines(lx + 89, 151, ['left of the minimum: underfitting', 'right of the minimum: overfitting'], size=6)
    return s.render()


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()


FIGS['bv-plot'] = dyn(600, 222, 'f22', 'Interactive polynomial fit to 20 noisy points with a degree slider and a ridge penalty slider; bars show training '
                      'and test error.', 'bv-dyn')


@fig('learning-curve')
def _():
    s = Svg(600, 190, 'f23', 'Learning curves on the churn table: training and test ROC-AUC versus number of training rows for LightGBM and logistic '
            'regression. The gap between training and test closes as data grows.')
    lc = EV['lc']
    xs = [500, 1000, 2000, 5000, 10000, 20000, 40000]
    X, Y = axes(s, 60, 20, 330, 140, (math.log10(400), math.log10(50000)), (0.70, 1.0), xt=[], yt=[0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.0],
                xl='training rows (log scale)', yl='ROC-AUC', yfmt=lambda v: f'{v:.2f}')
    for n in xs:
        s.line(X(math.log10(n)), 20, X(math.log10(n)), 160, '#e3e7ed', 0.6)
        s.text(X(math.log10(n)), 168, f'{n//1000}k' if n >= 1000 else str(n), size=5.8, fill=C['muted'])
    s.line(X(math.log10(400)), Y(0.8223), X(math.log10(50000)), Y(0.8223), C['red'], 0.8, dash='3 2')
    s.text(X(math.log10(48000)), Y(0.8223) - 3, 'Bayes ceiling 0.822', size=5.8, fill=C['red'], anchor='end')
    for name, col in [('LightGBM', C['teal']), ('Logistic', C['amber'])]:
        rows = lc[name]
        pline(s, [(X(math.log10(r[0])), Y(min(r[1], 1.0))) for r in rows], col, 1.2, dash='4 2')
        pline(s, [(X(math.log10(r[0])), Y(r[2])) for r in rows], col, 1.6)
        for r in rows: s.circle(X(math.log10(r[0])), Y(r[2]), 1.7, fill=col, stroke=col, sw=0.4)
    lx = 410
    for i, (lab, col, dash) in enumerate([('LightGBM, test', C['teal'], None), ('LightGBM, train', C['teal'], '4 2'), ('logistic, test', C['amber'], None), ('logistic, train', C['amber'], '4 2')]):
        y = 40 + i * 14
        s.line(lx, y, lx + 18, y, col, 1.5, dash=dash); s.text(lx + 24, y + 2, lab, size=6.2, anchor='start')
    s.lines(lx, 112, ['Small data: the flexible model', 'overfits (big train/test gap) and', 'loses to the simple one.', 'Large data: the gap closes and',
                      'the flexible model wins.'], size=6, anchor='start', fill=C['muted'])
    return s.render()


# ================================================================ Chapter 3
@fig('linreg')
def _():
    import pandas as pd
    s = Svg(600, 200, 'f31', 'Linear regression on 150 California districts: median house value against median income with the least-squares line, '
            'vertical residuals, and the Gaussian noise assumed around the line at three incomes.')
    d = pd.read_csv(HERE / 'experiments' / 'data' / 'housing.csv').sample(150, random_state=4)
    x, y = d.median_income.values, d.median_house_value.values / 1000
    b, a = np.polyfit(x, y, 1)
    X, Y = axes(s, 60, 16, 360, 150, (0, 12), (0, 520), xt=[0, 2, 4, 6, 8, 10, 12], yt=[0, 100, 200, 300, 400, 500],
                xl='median income (tens of thousands of dollars)', yl='median house value ($k)')
    for xi, yi in zip(x, y):
        s.line(X(xi), Y(yi), X(xi), Y(a + b * xi), C['red'], 0.45)
    dots(s, [(X(xi), Y(yi)) for xi, yi in zip(x, y)], C['teal'], 1.7)
    xe = min(12, (520 - a) / b); s.line(X(0), Y(a), X(xe), Y(a + b * xe), C['ink'], 1.5)
    sd = np.std(y - (a + b * x))
    for xc in (3, 6, 9):
        mu = a + b * xc; pts = []
        for v in np.linspace(max(0, mu - 2.6 * sd), min(520, mu + 2.6 * sd), 40):
            pts.append((X(xc) + 26 * math.exp(-0.5 * ((v - mu) / sd) ** 2), Y(v)))
        pline(s, pts, C['violet'], 0.9)
        s.line(X(xc), Y(max(0, mu - 2.6 * sd)), X(xc), Y(min(520, mu + 2.6 * sd)), C['violet'], 0.5, dash='2 2')
    s.line(X(0), Y(500), X(12), Y(500), C['amber'], 0.8, dash='3 2'); s.text(X(0.2), Y(500) - 3, 'prices capped at $500k in the data', size=5.8, fill=C['amber_d'], anchor='start')
    lx = 440
    s.lines(lx, 32, [f'fitted: price ≈ {a:.0f}k + {b:.1f}k × income', '', 'red: residuals, the errors that', 'least squares makes as small as', 'possible (sum of squares)',
                     '', 'violet: the noise model. If errors', 'are Gaussian, minimising squared', 'error = maximum likelihood.'], size=6.2, anchor='start')
    return s.render()


@fig('l1l2-geo')
def _():
    s = Svg(600, 190, 'f32a', 'Why L1 gives zeros: loss contours (ellipses) around the unregularised solution meet the L1 diamond at a corner where one '
            'weight is exactly zero, and meet the L2 circle at a point where both weights are small but non-zero.')
    for k, (title, kind) in enumerate([('L2 (ridge): w₁² + w₂² ≤ t', 'l2'), ('L1 (lasso): |w₁| + |w₂| ≤ t', 'l1')]):
        cx, cy, R = 120 + k * 250, 100, 46
        s.line(cx - 80, cy, cx + 110, cy, C['muted'], 0.7, arrow='a'); s.line(cx, cy + 72, cx, cy - 78, C['muted'], 0.7, arrow='a')
        s.text(cx + 112, cy + 9, 'w₁', size=6.4, fill=C['muted']); s.text(cx + 8, cy - 74, 'w₂', size=6.4, fill=C['muted'])
        wx, wy = cx + 78, cy - 40
        for sc in (0.35, 0.65, 1.0, 1.4) if kind == 'l2' else (0.35, 0.65, 1.0, 1.55):
            s.raw(f'<ellipse cx="{wx}" cy="{wy}" rx="{40*sc}" ry="{20*sc}" transform="rotate(-25 {wx} {wy})" fill="none" stroke="{C["amber"]}" stroke-width="0.8"/>')
        s.circle(wx, wy, 2.2, fill=C['amber'], stroke=C['amber'])
        s.text(wx + 30, wy - 30, 'ŵ (no penalty)', size=5.8, fill=C['amber_d'], anchor='start')
        if kind == 'l2':
            s.circle(cx, cy, R, fill=C['teal_bg'], stroke=C['teal'], sw=1.1)
            px, py = cx + R * 0.86, cy - R * 0.51
            s.circle(px, py, 3, fill=C['red'], stroke=C['red'])
            s.text(px - 6, py + 22, 'both weights shrink,', size=5.8, anchor='end'); s.text(px - 6, py + 30, 'neither becomes zero', size=5.8, anchor='end')
        else:
            s.path(f'M{cx+R} {cy} L{cx} {cy-R} L{cx-R} {cy} L{cx} {cy+R} Z', C['teal'], 1.1, fill=C['teal_bg'])
            s.circle(cx + R, cy, 3, fill=C['red'], stroke=C['red'])
            s.text(cx + R + 6, cy + 20, 'corner: w₂ = 0 exactly', size=5.8, anchor='start')
        s.text(cx + 15, 14, title, size=7, weight=600)
    s.text(300, 186, 'The penalised solution is where the smallest loss contour first touches the allowed region.', size=6.2, fill=C['muted'])
    return s.render()


@fig('lasso-path')
def _():
    s = Svg(600, 200, 'f32b', 'Lasso coefficient paths on the California housing features: as the penalty weakens from left to right, features enter '
            'one by one; median income enters first.')
    names, al, co = PATHS['names'], np.array(PATHS['lasso_alpha']), np.array(PATHS['lasso'])
    la = np.log10(al)
    X, Y = axes(s, 60, 14, 400, 156, (la.max(), la.min()), (-60, 90), xt=[2, 1, 0, -1, -2], yt=[-60, -30, 0, 30, 60, 90],
                xl='penalty strength α (log₁₀, strong → weak)', yl='coefficient ($k per standard deviation)', fmt=lambda v: f'{v:g}')
    order = np.argsort(-np.abs(co[:, -1]))
    lab = {'median_income': 'median income', 'housing_median_age': 'house age', 'ocean_proximity_INLAND': 'inland', 'latitude': 'latitude',
           'longitude': 'longitude', 'bedrooms_per_room': 'bedrooms/room', 'population': 'population', 'ocean_proximity_ISLAND': 'island (5 rows)'}
    cols = {'median_income': C['teal'], 'ocean_proximity_INLAND': C['red'], 'latitude': C['violet'], 'longitude': C['amber'], 'housing_median_age': C['green_d']}
    used = []
    for i in order:
        col = cols.get(names[i], C['line'])
        pline(s, [(X(a), Y(max(-60, min(90, c)))) for a, c in zip(la, co[i])], col, 1.3 if names[i] in cols else 0.8)
        if names[i] in lab and names[i] != 'ocean_proximity_ISLAND':
            yv = max(-60, min(90, co[i, -1])); yy = Y(yv)
            while any(abs(yy - u) < 7 for u in used): yy += 7
            used.append(yy); s.text(466, yy + 2, lab[names[i]], size=5.8, anchor='start', fill=col if col != C['line'] else C['muted'])
    s.text(X(1.18), 162, 'α = 15: 3 features left', size=5.8, fill=C['muted']); s.line(X(1.18), 30, X(1.18), 170, C['muted'], 0.6, dash='2 2')
    s.text(X(0.36), 162, 'α = 2.3: 11 of 16', size=5.8, fill=C['muted']); s.line(X(0.36), 30, X(0.36), 170, C['muted'], 0.6, dash='2 2')
    return s.render()


@fig('logistic')
def _():
    s = Svg(600, 180, 'f33', 'Left: logistic regression squeezes a linear score into a probability with the sigmoid. Right: the log loss for a churner '
            'grows without bound as the predicted probability goes to zero, unlike squared error.')
    X, Y = axes(s, 50, 18, 220, 128, (-6, 6), (0, 1), xt=[-6, -4, -2, 0, 2, 4, 6], yt=[0, 0.5, 1], xl='score z = w·x + b (log-odds)', yl='P(churn)',
                fmt=lambda v: f'{v:g}')
    pline(s, [(X(z), Y(1 / (1 + math.exp(-z)))) for z in np.linspace(-6, 6, 60)], C['teal'], 1.8)
    s.line(X(0), Y(0), X(0), Y(1), C['muted'], 0.6, dash='2 2')
    s.text(X(0) + 3, Y(0.5) - 4, 'z = 0 → p = 0.5', size=5.8, anchor='start')
    s.text(X(2.8), Y(0.18), 'p = 1 / (1 + e^(−z))', size=6.4, weight=600)
    X2, Y2 = axes(s, 340, 18, 220, 128, (0, 1), (0, 4), xt=[0, 0.25, 0.5, 0.75, 1], yt=[0, 1, 2, 3, 4], xl='predicted P(churn) for a customer who churned',
                  yl='loss', fmt=lambda v: f'{v:g}')
    pline(s, [(X2(p), Y2(min(4, -math.log(p)))) for p in np.linspace(0.018, 1, 60)], C['red'], 1.8)
    pline(s, [(X2(p), Y2((1 - p) ** 2)) for p in np.linspace(0, 1, 30)], C['amber'], 1.4, dash='4 2')
    s.text(X2(0.32), Y2(3.2), 'log loss −log p', size=6.2, fill=C['red'], anchor='start')
    s.text(X2(0.42), Y2(0.62), 'squared error (1 − p)²', size=6.2, fill=C['amber_d'], anchor='start')
    s.text(X2(0.03), Y2(-0.75), '', size=5)
    s.text(300, 176, 'Confidently wrong costs a lot under log loss: p = 0.01 for a churner costs 4.6, p = 0.5 costs 0.69.', size=6.2, fill=C['muted'])
    return s.render()


# ================================================================ Chapter 4
@fig('tree-steps')
def _():
    t = T2['tree']; N = t['nodes']
    s = Svg(600, 220, 'f41', 'A depth-3 decision tree on monthly-contract customers grows step by step: each split cuts the tenure-by-support-calls plane '
            'into rectangles, and each rectangle predicts its churn rate.', svg_id='tree-svg')
    s.raw('<style>#tree-svg [data-step]:not(.on){opacity:0}</style>')
    X, Y = axes(s, 50, 16, 250, 170, (0, 72), (-0.5, 8.5), xt=[0, 12, 24, 36, 48, 60, 72], yt=[0, 2, 4, 6, 8],
                xl='tenure (months)', yl='support calls in last 90 days')
    rs = np.random.default_rng(0)
    pts = np.array(t['pts'], float); pts[:, 1] = np.minimum(pts[:, 1], 8.3) + rs.uniform(-0.3, 0.3, len(pts))
    ys_ = np.array(t['y'])
    def region_shade(rate):
        a = min(1.0, max(0.0, (rate - 0.1) / 0.6))
        return f'rgba(212,138,30,{0.10 + 0.55*a:.2f})'
    def depth_of(i, d=0, target=None):
        return d
    # collect regions per depth
    def leaves_at(depth):
        out = []
        def rec(i, d, b):
            n = N[i]
            if n['l'] == -1 or d == depth: out.append((i, b)); return
            f, th = n['f'], n['thr']
            bl, br = dict(b), dict(b)
            if f == 0: bl['x1'], br['x0'] = th, th
            else: bl['y1'], br['y0'] = th, th
            rec(n['l'], d + 1, bl); rec(n['r'], d + 1, br)
        rec(0, 0, {'x0': 0, 'x1': 72, 'y0': -0.5, 'y1': 8.5}); return out
    for step in (0, 1, 2, 3):
        s.g(step=str(step + 1))
        for i, b in leaves_at(step):
            x0, x1, y0, y1 = X(b['x0']), X(b['x1']), Y(b['y1']), Y(b['y0'])
            s.rect(x0, y0, x1 - x0, y1 - y0, fill=region_shade(N[i]['rate']), stroke=C['ink'], sw=0.9, rx=0)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if x1 - x0 > 14:
                s.text(cx, cy + 2.5, f"{100*N[i]['rate']:.0f}%", size=6.4 if x1 - x0 > 22 else 5.8, weight=600)
        s.end()
    dots(s, [(X(a), Y(b)) for (a, b), yy in zip(pts, ys_) if yy == 0], C['teal'], 1.15, 0.55)
    dots(s, [(X(a), Y(b)) for (a, b), yy in zip(pts, ys_) if yy == 1], C['red'], 1.25, 0.8)
    # tree diagram
    pos = {0: (450, 30)}
    def place(i, d, x, span):
        n = N[i]
        pos[i] = (x, 30 + d * 46)
        if n['l'] != -1: place(n['l'], d + 1, x - span / 2, span / 2); place(n['r'], d + 1, x + span / 2, span / 2)
    place(0, 0, 450, 140)
    def depth(i):
        d = 0; par = {c: p for p, n in enumerate(N) for c in (n['l'], n['r']) if c != -1}
        while i in par: i = par[i]; d += 1
        return d
    for i, n in enumerate(N):
        d = depth(i); steps = ' '.join(str(k) for k in range(d + 1, 5))
        s.g(step=steps)
        x, y = pos[i]
        leaf = n['l'] == -1
        if n['l'] != -1 and d < 3:
            for c in (n['l'], n['r']):
                pass
        lab = (('tenure' if n['f'] == 0 else 'calls') + f" ≤ {n['thr']:.1f}") if not leaf else 'leaf'
        w = 50 if not leaf else 36
        s.rect(x - w / 2, y - 9, w, 20, fill=C['paper'] if not leaf else region_shade(n['rate']), stroke=C['ink'] if not leaf else C['line'], sw=0.7, rx=3)
        s.text(x, y - 1, lab if not leaf else f"{100*n['rate']:.0f}%", size=5.8, weight=600)
        s.text(x, y + 7.5, f"n={n['n']:,}" + ('' if leaf else f" · {100*n['rate']:.0f}%"), size=5.6, fill=C['muted'])
        s.end()
        if n['l'] != -1:
            s.g(step=' '.join(str(k) for k in range(d + 2, 5)))
            for c, side in ((n['l'], 'yes'), (n['r'], 'no')):
                cx, cy = pos[c]; s.line(x, y + 11, cx, cy - 9, C['muted'], 0.7)
                s.text((x + cx) / 2 + (-6 if side == 'yes' else 6), (y + 11 + cy - 9) / 2, side, size=5.6, fill=C['muted'], anchor='end' if side == 'yes' else 'start')
            s.end()
    s.text(450, 214, 'shade = churn rate in the region; red dots churned, teal stayed (400 of 27,372 shown)', size=5.8, fill=C['muted'])
    return s.render()


@fig('bagging')
def _():
    s = Svg(600, 206, 'f42', 'Bagging and random forests: bootstrap samples train decorrelated trees whose votes are averaged. Right: the variance of '
            'the average falls with the number of trees but levels off at the correlation between trees.')
    s.box(10, 70, 70, 40, 'Training set', ['40,000 rows'], kind='idle', size=6)
    for k in range(3):
        y = 22 + k * 52
        s.line(80, 90, 102, y + 18, C['muted'], 0.8, arrow='a')
        s.box(104, y, 72, 36, f'Bootstrap {k+1}' if k < 2 else 'Bootstrap B', ['rows with replacement', '√p features per split'], kind='work', size=5.6)
        s.line(176, y + 18, 194, y + 18, C['muted'], 0.8, arrow='a')
        s.box(196, y + 4, 44, 28, f'Tree {k+1}' if k < 2 else 'Tree B', ['deep'], kind='run', size=5.8)
        s.line(240, y + 18, 262, 90, C['muted'], 0.8, arrow='a')
    s.text(140, 128.5, '⋮', size=9, fill=C['muted'])
    s.box(264, 72, 56, 36, 'Average', ['of B votes'], kind='ok', size=6)
    X, Y = axes(s, 380, 20, 190, 130, (0, 100), (0, 1), xt=[1, 25, 50, 75, 100], yt=[0, 0.25, 0.5, 0.75, 1], xl='number of trees B',
                yl='variance of the average / σ²', fmt=lambda v: f'{v:g}')
    for rho, col in [(0.0, C['teal']), (0.2, C['violet']), (0.5, C['amber'])]:
        pline(s, [(X(b), Y(rho + (1 - rho) / b)) for b in range(1, 101)], col, 1.5)
        s.text(X(98), Y(rho) - 4, f'ρ = {rho}', size=6, fill=col, anchor='end')
    s.text(475, 190, 'Var = ρσ² + (1 − ρ)σ² / B', size=6.6, weight=600)
    s.text(475, 200, 'more trees remove the second term; feature sampling lowers ρ', size=5.8, fill=C['muted'])
    return s.render()


@fig('boost-steps')
def _():
    b = T2['boost']
    s = Svg(600, 240, 'f43', 'Gradient boosting step by step on a one-dimensional regression: each stump is fitted to the residuals of the current model '
            'and added with learning rate 0.3; the top panel shows the model, the bottom panel the residuals the next tree will fit.', svg_id='boost-svg')
    s.raw('<style>#boost-svg [data-step]:not(.on){opacity:0}</style>')
    X, Y = axes(s, 50, 24, 520, 112, (0, 10), (-3, 5), xt=[0, 2, 4, 6, 8, 10], yt=[-2, 0, 2, 4], yl='y')
    X2, Y2 = axes(s, 50, 160, 520, 56, (0, 10), (-3, 3), xt=[0, 2, 4, 6, 8, 10], yt=[-2, 0, 2], xl='x', yl='residual')
    x, y, xg = b['x'], b['y'], b['xg']
    dots(s, [(X(a), Y(c)) for a, c in zip(x, y)], C['muted'], 1.6, 0.7)
    steps = [(0, [b['f0']] * len(xg), b['resid1'], 'start: predict the mean'), (1, b['steps']['1'], b['resid_k']['1'], 'after 1 tree'),
             (3, b['steps']['3'], b['resid_k']['3'], 'after 3 trees'), (10, b['steps']['10'], b['resid_k']['10'], 'after 10 trees'),
             (100, b['steps']['100'], b['resid_k']['100'], 'after 100 trees')]
    rm = {0: 1.639, 1: 1.362, 3: 1.109, 10: 0.894, 100: 0.348}
    for k, (n, pred, res, lab) in enumerate(steps):
        s.g(step=str(k + 1))
        pline(s, [(X(a), Y(c)) for a, c in zip(xg, pred)], C['teal'], 1.7)
        for a, r_ in zip(x, res):
            s.line(X2(a), Y2(0), X2(a), Y2(max(-3, min(3, r_))), C['red'], 1.2)
        s.text(50, 15, f'{lab}: training RMSE {rm[n]:.2f}', size=6.8, weight=600, anchor='start')
        s.end()
    s.text(570, 15, 'noise level 0.45', size=5.8, fill=C['muted'], anchor='end')
    return s.render()


@fig('leafwise')
def _():
    s = Svg(600, 130, 'f44', 'Level-wise growth splits every node of a level, as XGBoost does by default; leaf-wise growth splits the leaf with the largest '
            'loss reduction, as LightGBM does, giving deeper, unbalanced trees for the same number of leaves.')
    def node(x, y, on=True): s.circle(x, y, 6, fill=C['teal_bg'] if on else C['paper'], stroke=C['teal'] if on else C['line'], sw=0.9)
    def edge(a, b): s.line(a[0], a[1] + 6, b[0], b[1] - 6, C['muted'], 0.8)
    s.text(150, 14, 'Level-wise (depth-limited)', size=7, weight=600)
    r = (150, 32); l1 = [(100, 62), (200, 62)]; l2 = [(75, 94), (125, 94), (175, 94), (225, 94)]
    for c in l1: edge(r, c)
    for i, c in enumerate(l2): edge(l1[i // 2], c)
    for p in [r] + l1 + l2: node(*p)
    s.text(150, 120, '4 leaves, depth 2: balanced, regular', size=6, fill=C['muted'])
    s.text(450, 14, 'Leaf-wise (leaf-limited)', size=7, weight=600)
    r = (400, 32); a = [(370, 62), (430, 62)]; b_ = [(405, 90), (455, 90)]; c_ = [(430, 116), (480, 116)]
    for q in a: edge(r, q)
    for q in b_: edge(a[1], q)
    for q in c_: edge(b_[1], q)
    for p in [r] + a + b_ + c_: node(*p)
    s.text(530, 62, 'always split the leaf', size=6, fill=C['muted']); s.text(530, 71, 'that cuts the loss most', size=6, fill=C['muted'])
    s.text(530, 92, '4 leaves, depth 3', size=6, fill=C['muted'])
    return s.render()


MODELS = [('Majority class', 0.5000, 0.1528), ('Naive Bayes', 0.7916, 0.4049), ('Decision tree, depth 6', 0.7909, 0.4041),
          ('SVM RBF (20k rows)', 0.7435, 0.4221), ('k-NN, k = 100', 0.7962, 0.4324), ('Logistic regression', 0.8064, 0.4535),
          ('MLP 64-32', 0.8142, 0.4637), ('Random forest', 0.8156, 0.4702), ('HistGradientBoosting', 0.8164, 0.4667),
          ('XGBoost', 0.8173, 0.4767), ('LightGBM', 0.8175, 0.4749), ('Logistic + true features', 0.8222, 0.4865)]


@fig('model-results')
def _():
    s = Svg(600, 236, 'f45', 'Test ROC-AUC and PR-AUC of every model family on the churn table, with the Bayes ceiling computed from the true churn '
            'probabilities. Gradient boosting and random forests come within half a point of the ceiling without any feature engineering.')
    rows = MODELS[1:]
    X, Y = axes(s, 140, 16, 190, 180, (0.70, 0.83), (len(rows) - 0.5, -0.5), xt=[0.70, 0.74, 0.78, 0.82], yt=[], xl='test ROC-AUC (axis starts at 0.70)',
                fmt=lambda v: f'{v:.2f}')
    X2, _ = axes(s, 370, 16, 190, 180, (0.35, 0.50), (len(rows) - 0.5, -0.5), xt=[0.35, 0.40, 0.45, 0.50], yt=[], xl='test PR-AUC (base rate 0.153)',
                 fmt=lambda v: f'{v:.2f}')
    for i, (n, a, p) in enumerate(rows):
        col = C['teal'] if n in ('XGBoost', 'LightGBM', 'HistGradientBoosting', 'Random forest') else (C['violet'] if 'true' in n else C['amber'])
        s.text(134, Y(i) + 2, n, size=6, anchor='end', weight=600 if col == C['teal'] else 400)
        s.line(140, Y(i), X(a), Y(i), '#e3e7ed', 0.6); s.circle(X(a), Y(i), 2.6, fill=col, stroke=col)
        s.line(370, Y(i), X2(p), Y(i), '#e3e7ed', 0.6); s.circle(X2(p), Y(i), 2.6, fill=col, stroke=col)
    s.line(X(0.8223), 16, X(0.8223), 196, C['red'], 0.9, dash='3 2'); s.text(X(0.8223) - 2, 13, 'ceiling 0.822', size=5.8, fill=C['red'], anchor='end')
    s.line(X2(0.4879), 16, X2(0.4879), 196, C['red'], 0.9, dash='3 2'); s.text(X2(0.4879) - 2, 13, 'ceiling 0.488', size=5.8, fill=C['red'], anchor='end')
    s.text(350, 232, 'teal: tree ensembles · amber: other families · violet: logistic regression given the true functional form (not possible in real life)',
           size=5.8, fill=C['muted'])
    return s.render()


# ================================================================ Chapter 5
@fig('svm')
def _():
    s = Svg(600, 190, 'f51', 'Left: a linear SVM picks the separating line with the widest margin; only the circled support vectors determine it. '
            'Right: hinge loss is zero beyond the margin, unlike log loss.')
    rs = np.random.default_rng(4)
    A = rs.normal([95, 125], [16, 14], (18, 2)); B = rs.normal([175, 60], [16, 14], (18, 2))
    # separating line direction perpendicular to (B-A)
    w = np.array([80, -65]); w = w / np.linalg.norm(w); c = np.array([135, 92])
    proj = lambda P: (P - c) @ w
    m = min(proj(B).min(), -proj(A).max())
    A = A - np.outer(np.minimum(0, -(proj(A)) - m * 0.999) * 0, w)
    marg = min(proj(B).min(), -proj(A).max())
    d = np.array([w[1], -w[0]])
    for off, dash, col in [(0, None, C['ink']), (marg, '3 2', C['muted']), (-marg, '3 2', C['muted'])]:
        p0 = c + off * w - 95 * d; p1 = c + off * w + 95 * d
        s.line(p0[0], p0[1], p1[0], p1[1], col, 1.3 if off == 0 else 0.8, dash=dash)
    dots(s, A, C['teal'], 2.4); dots(s, B, C['amber'], 2.4)
    for P, sgn in ((A, -1), (B, 1)):
        k = np.argsort(np.abs(proj(P) - sgn * marg))[:2]
        for q in P[k]: s.circle(q[0], q[1], 4.6, fill='none', stroke=C['red'], sw=1)
    a0 = c - marg * w; a1 = c + marg * w
    s.line(a0[0], a0[1], a1[0], a1[1], C['red'], 0.8, arrow='r', start_arrow=True)
    s.text(c[0] + 14, c[1] + 26, 'margin', size=6.2, fill=C['red'], anchor='start')
    s.text(140, 180, 'circled: support vectors; the other points could move freely', size=6, fill=C['muted'])
    X, Y = axes(s, 340, 18, 220, 130, (-2, 3), (0, 3), xt=[-2, -1, 0, 1, 2, 3], yt=[0, 1, 2, 3], xl='margin y·f(x) (positive = correct side)',
                yl='loss', fmt=lambda v: f'{v:g}')
    pline(s, [(X(z), Y(min(3, max(0, 1 - z)))) for z in np.linspace(-2, 3, 60)], C['red'], 1.8)
    pline(s, [(X(z), Y(min(3, math.log2(1 + math.exp(-z))))) for z in np.linspace(-2, 3, 60)], C['teal'], 1.4, dash='4 2')
    pline(s, [(X(-2), Y(1)), (X(0), Y(1)), (X(0), Y(0)), (X(3), Y(0))], C['muted'], 0.9, dash='2 2')
    s.text(X(-1.15), Y(2.6), 'hinge max(0, 1 − m)', size=6, fill=C['red'], anchor='start')
    s.text(X(1.1), Y(0.85), 'log loss (scaled)', size=6, fill=C['teal'], anchor='start')
    s.text(X(-1.9), Y(1.1) - 2, '0-1 loss', size=5.8, fill=C['muted'], anchor='start')
    return s.render()


@fig('kernel')
def _():
    s = Svg(600, 170, 'f52', 'The kernel idea: points on a line that no threshold can separate become linearly separable after adding the feature x squared.')
    rs = np.random.default_rng(1)
    inner = rs.uniform(-1, 1, 12); outer = np.r_[rs.uniform(-2.6, -1.5, 7), rs.uniform(1.5, 2.6, 7)]
    X = lambda v: 150 + v * 48
    s.line(20, 90, 280, 90, C['muted'], 0.8, arrow='a'); s.text(282, 100, 'x', size=6.4, fill=C['muted'])
    dots(s, [(X(v), 90) for v in inner], C['teal'], 2.6); dots(s, [(X(v), 90) for v in outer], C['amber'], 2.6)
    s.text(150, 30, 'One feature: no single threshold works', size=7, weight=600)
    s.text(150, 120, 'stay (teal) in the middle, churn (amber) at both ends', size=6, fill=C['muted'])
    s.line(290, 90, 330, 90, C['ink'], 1, arrow='a'); s.text(310, 82, 'add x²', size=6.2)
    X2 = lambda v: 460 + v * 44; Y2 = lambda v: 150 - v * 18
    s.line(340, 150, 590, 150, C['muted'], 0.8, arrow='a'); s.line(460, 156, 460, 22, C['muted'], 0.8, arrow='a')
    s.text(590, 160, 'x', size=6.4, fill=C['muted']); s.text(466, 26, 'x²', size=6.4, fill=C['muted'], anchor='start')
    pline(s, [(X2(v), Y2(v * v)) for v in np.linspace(-2.75, 2.75, 40)], C['line'], 0.7, dash='2 2')
    dots(s, [(X2(v), Y2(v * v)) for v in inner], C['teal'], 2.6); dots(s, [(X2(v), Y2(v * v)) for v in outer], C['amber'], 2.6)
    s.line(350, Y2(1.6), 585, Y2(1.6), C['red'], 1.3); s.text(585, Y2(1.6) - 4, 'a straight line now separates', size=6, fill=C['red'], anchor='end')
    s.text(465, 14, 'Two features (x, x²): linearly separable', size=7, weight=600)
    return s.render()


@fig('db-grid')
def _():
    db = T2['db']; xs, ys = db['xs'], db['ys']
    s = Svg(600, 300, 'f53', 'Decision boundaries of eight model families trained on the same 300 noisy two-moons points, with training and test '
            'accuracy. Linear models draw one straight line; trees draw axis-aligned steps; k-NN and the RBF SVM follow the curve.')
    PW, PH = 136, 104
    pts = np.array(db['Xtr']); lab = np.array(db['ytr'])
    keep = (pts[:, 0] > xs[0]) & (pts[:, 0] < xs[-1]) & (pts[:, 1] > ys[0]) & (pts[:, 1] < ys[-1]); pts, lab = pts[keep], lab[keep]
    for k, m in enumerate(db['models']):
        col, row = k % 4, k // 4
        x0, y0 = 10 + col * (PW + 12), 18 + row * (PH + 44)
        X = lambda v, x0=x0: x0 + (v - xs[0]) / (xs[-1] - xs[0]) * PW
        Y = lambda v, y0=y0: y0 + PH - (v - ys[0]) / (ys[-1] - ys[0]) * PH
        s.rect(x0, y0, PW, PH, fill=C['teal_bg'], stroke=C['line'], sw=0.8, rx=0)
        P = np.array(m['p']); G = len(xs); cw = PW / (G - 1); ch = PH / (G - 1)
        for i in range(G):
            j = 0
            while j < G:
                if P[i, j] >= 0.5:
                    j2 = j
                    while j2 + 1 < G and P[i, j2 + 1] >= 0.5: j2 += 1
                    xa = max(x0, X(xs[j]) - cw / 2); xb = min(x0 + PW, X(xs[j2]) + cw / 2)
                    ya = max(y0, Y(ys[i]) - ch / 2); yb = min(y0 + PH, Y(ys[i]) + ch / 2)
                    s.raw(f'<rect x="{xa:.1f}" y="{ya:.1f}" width="{xb-xa:.1f}" height="{yb-ya+0.3:.1f}" fill="{C["amber_bg"]}"/>')
                    j = j2 + 1
                else: j += 1
        dots(s, [(X(a), Y(b)) for (a, b), l in zip(pts, lab) if l == 0], C['teal'], 1.15, 0.85)
        dots(s, [(X(a), Y(b)) for (a, b), l in zip(pts, lab) if l == 1], C['amber_d'], 1.15, 0.85)
        s.raw(f'<path d="{contour(P, X, Y, xs, ys)}" stroke="{C["ink"]}" stroke-width="1.1" fill="none"/>')
        s.text(x0 + PW / 2, y0 - 5, m['name'], size=6.6, weight=600)
        s.text(x0 + PW / 2, y0 + PH + 10, f"train {100*m['tr']:.0f}% · test {100*m['te']:.0f}%", size=6, fill=C['muted'])
    return s.render()


# ================================================================ Chapter 6
@fig('km-steps')
def _():
    km = T2['km']; P = np.array(km['X'])
    s = Svg(600, 210, 'f61', 'k-means from a poor start: each iteration assigns every point to the nearest centre, then moves each centre to the mean '
            'of its points; the within-cluster sum of squares falls every step until nothing changes.', svg_id='km-svg')
    s.raw('<style>#km-svg [data-step]:not(.on){opacity:0}</style>')
    X, Y = axes(s, 40, 14, 330, 180, (-4.5, 6), (-4, 4.5), xt=[], yt=[], grid=False)
    cols = [C['teal'], C['amber'], C['violet']]
    for k, st in enumerate(km['steps']):
        s.g(step=str(k + 1))
        a = np.array(st['a'])
        for c in range(3): dots(s, [(X(p[0]), Y(p[1])) for p in P[a == c]], cols[c], 1.7, 0.8)
        for c, (cx, cy) in enumerate(st['C']):
            if k > 0:
                px, py = km['steps'][k - 1]['C'][c]
                s.line(X(px), Y(py), X(cx), Y(cy), C['ink'], 0.8, dash='2 2')
            s.circle(X(cx), Y(cy), 5.5, fill=cols[c], stroke=C['ink'], sw=1.2)
            s.text(X(cx), Y(cy) + 2.2, '+', size=7, weight=700, fill=C['paper'])
        s.text(480, 40, 'initial centres' if k == 0 else f'iteration {k}', size=8, weight=600)
        s.text(480, 56, f"sum of squared distances: {st['inertia']:.0f}", size=6.6)
        s.end()
    s.lines(480, 90, ['1. assign: each point joins', 'its nearest centre', '2. update: each centre moves', 'to the mean of its points',
                      '', 'Repeat until assignments stop', 'changing. Each step can only', 'lower the sum of squares.'], size=6.2, fill=C['muted'])
    return s.render()


@fig('cluster-grid')
def _():
    s = Svg(600, 330, 'f62', 'k-means, Gaussian mixture and DBSCAN on three data sets: stretched blobs, two moons, and two blobs with scattered noise. '
            'Grey points are those DBSCAN labels as noise.')
    algos = ['k-means', 'GMM', 'DBSCAN']; cols = [C['teal'], C['amber'], C['violet'], C['red'], C['green_d']]
    ari = {'Stretched blobs': (0.51, 1.00, 0.57), 'Two moons': (0.47, 0.48, 0.99), 'Blobs plus noise': (0.81, 0.81, 0.79)}
    PW, PH = 150, 84
    for j, a in enumerate(algos): s.text(110 + j * 162 + PW / 2, 12, a, size=7.4, weight=600)
    for i, row in enumerate(T2['cl']):
        Z = np.array(row['X']); lo, hi = Z.min(0) - 0.2, Z.max(0) + 0.2
        s.text(8, 24 + i * 104 + PH / 2, row['name'], size=6.4, weight=600, anchor='start')
        for j, a in enumerate(algos):
            x0, y0 = 110 + j * 162, 20 + i * 104
            X = lambda v, x0=x0: x0 + (v - lo[0]) / (hi[0] - lo[0]) * PW
            Y = lambda v, y0=y0: y0 + PH - (v - lo[1]) / (hi[1] - lo[1]) * PH
            s.rect(x0, y0, PW, PH, fill=C['paper'], stroke=C['line'], sw=0.7, rx=0)
            L = np.array(row['labels'][a])
            for c in sorted(set(L)):
                dots(s, [(X(p[0]), Y(p[1])) for p in Z[L == c]], C['line'] if c == -1 else cols[c % 5], 1.3, 0.85)
            s.text(x0 + PW / 2, y0 + PH + 9, f'agreement with truth (ARI) {ari[row["name"]][j]:.2f}', size=5.8, fill=C['muted'])
    return s.render()


@fig('pca')
def _():
    s = Svg(600, 190, 'f63', 'Left: PCA finds the direction of largest variance (93 percent here) and the orthogonal one. Right: on the 64-pixel digits '
            'data, 31 components keep 90 percent of the variance and 40 keep 95 percent.')
    p = T2['pca2']; P = np.array(p['X']); comp = np.array(p['comp']); sd = np.array(p['sd'])
    X, Y = axes(s, 30, 14, 240, 160, (-6, 6), (-4, 4), xt=[], yt=[], grid=False)
    dots(s, [(X(a), Y(b)) for a, b in P], C['teal'], 1.5, 0.6)
    for k, col in ((0, C['red']), (1, C['amber'])):
        v = comp[k] * sd[k] * 2
        s.line(X(0), Y(0), X(v[0]), Y(v[1]), col, 1.6, arrow='r' if k == 0 else 'a')
    s.text(X(comp[0][0] * sd[0] * 2) + 4, Y(comp[0][1] * sd[0] * 2) - 3, 'PC1: 93% of variance', size=6.2, fill=C['red'], anchor='start')
    v = comp[1] * sd[1] * 2
    s.text(X(v[0]) - 3, Y(v[1]) - 4, 'PC2: 7%', size=6.2, fill=C['amber_d'], anchor='end')
    cum = T2['pca']['cum']
    X2, Y2 = axes(s, 340, 14, 230, 150, (0, 64), (0, 1), xt=[0, 16, 32, 48, 64], yt=[0, 0.25, 0.5, 0.75, 0.9, 1],
                  xl='number of components (of 64)', yl='cumulative explained variance', fmt=lambda v: f'{v:g}')
    pline(s, [(X2(i + 1), Y2(v)) for i, v in enumerate(cum)], C['violet'], 1.7)
    for n_, q in ((31, 0.9), (40, 0.95)):
        s.line(X2(n_), Y2(0), X2(n_), Y2(q), C['muted'], 0.7, dash='2 2'); s.circle(X2(n_), Y2(cum[n_ - 1]), 2.4, fill=C['violet'], stroke=C['violet'])
        s.text(X2(n_) + 3, Y2(q) + 10, f'{n_} → {int(q*100)}%', size=6, anchor='start')
    return s.render()


# ================================================================ Chapter 7
@fig('cv-schemes')
def _():
    s = Svg(600, 220, 'f71', 'Three ways to split for cross-validation: shuffled k-fold, group k-fold that keeps all rows of one customer together, '
            'and time-series splits that always train on the past and validate on the future.')
    def strip(x, y, w, cells, h=9):
        cw = w / len(cells)
        for i, c in enumerate(cells):
            fill = {'T': C['teal_bg'], 'V': C['amber'], '-': C['paper'], 'X': C['grey_bg']}[c]
            s.rect(x + i * cw, y, cw - 0.6, h, fill=fill, stroke=C['line'], sw=0.4, rx=0)
    s.text(100, 14, 'k-fold (k = 5)', size=7, weight=600)
    for f in range(5):
        strip(10, 24 + f * 16, 180, ['V' if i // 4 == f else 'T' for i in range(20)])
        s.text(196, 31 + f * 16, f'fold {f+1}', size=5.8, fill=C['muted'], anchor='start')
    s.lines(100, 118, ['rows shuffled first; each row', 'validates exactly once;', 'stratified: same churn rate', 'in every fold'], size=6, fill=C['muted'])
    s.text(320, 14, 'Group k-fold', size=7, weight=600)
    gcols = [C['teal_bg'], C['violet_bg'], C['amber_bg'], C['green_bg'], C['red_bg']]
    for f in range(5):
        y = 24 + f * 16
        for i in range(20):
            g = (i * 7) % 5
            s.rect(240 + i * 8, y, 7.4, 9, fill=C['amber'] if g == f else gcols[g], stroke=C['line'], sw=0.4, rx=0)
    s.lines(320, 118, ['colour = one customer (or', 'household, store, patient):', 'all their rows are in the', 'same fold, never on both sides'], size=6, fill=C['muted'])
    s.text(510, 14, 'Time-series split', size=7, weight=600)
    for f in range(5):
        cells = ['T'] * (6 + 2 * f) + ['V'] * 2 + ['-'] * (20 - 8 - 2 * f)
        strip(420, 24 + f * 16, 180, cells[:20])
    s.line(420, 108, 600, 108, C['muted'], 0.8, arrow='a'); s.text(596, 116, 'time', size=5.8, fill=C['muted'], anchor='end')
    s.lines(510, 128, ['train on months before,', 'validate on the next ones;', 'the model never sees', 'the future'], size=6, fill=C['muted'])
    for i, (lab, fill) in enumerate([('train', C['teal_bg']), ('validate', C['amber']), ('not used', C['paper'])]):
        s.rect(180 + i * 90, 196, 12, 9, fill=fill, stroke=C['line'], sw=0.5, rx=0); s.text(196 + i * 90, 203.5, lab, size=6, anchor='start')
    return s.render()


@fig('search')
def _():
    s = Svg(600, 190, 'f72', 'Grid search versus random search with the same nine trials when only one of two hyperparameters matters: the grid tests '
            'three values of the important one, random search tests nine.')
    f = lambda v: math.exp(-((v - 0.63) / 0.12) ** 2) * 0.8 + 0.1
    rs = np.random.default_rng(3); R = rs.uniform(0.04, 0.96, (9, 2))
    for k, (title, pts) in enumerate([('Grid search: 9 trials', [(a, b) for a in (1 / 6, 0.5, 5 / 6) for b in (1 / 6, 0.5, 5 / 6)]),
                                      ('Random search: 9 trials', [tuple(r) for r in R])]):
        x0 = 60 + k * 290
        s.text(x0 + 90, 12, title, size=7, weight=600)
        s.rect(x0, 50, 180, 120, fill=C['paper'], stroke=C['line'], rx=0)
        pline(s, [(x0 + v * 180, 46 - 28 * f(v)) for v in np.linspace(0, 1, 60)], C['violet'], 1.3)
        for a, b in pts:
            s.circle(x0 + a * 180, 170 - b * 120, 3, fill=C['teal'], stroke=C['ink'], sw=0.6)
            s.line(x0 + a * 180, 50, x0 + a * 180, 46 - 28 * f(a), C['teal'], 0.6, dash='2 2')
            s.circle(x0 + a * 180, 46 - 28 * f(a), 1.8, fill=C['teal'], stroke=C['teal'])
        s.text(x0 + 90, 182, 'important hyperparameter (e.g. learning rate)', size=5.8, fill=C['muted'])
        s.raw(f'<text x="{x0-8}" y="110" font-size="5.8" fill="{C["muted"]}" text-anchor="middle" font-family="Inter, system-ui, sans-serif" '
              f'transform="rotate(-90 {x0-8} 110)">unimportant one</text>')
    s.text(300, 30, 'violet: score vs the important parameter', size=5.8, fill=C['violet'])
    return s.render()


# ================================================================ Chapter 8
@fig('score-hist')
def _():
    s = Svg(600, 190, 'f81', 'Histogram of LightGBM churn scores on 10,000 test customers, stayers and churners stacked, with a threshold at 0.3 that '
            'divides them into true and false positives and negatives.')
    pos = np.array(SC['pos']).reshape(50, 2).sum(1); neg = np.array(SC['neg']).reshape(50, 2).sum(1)
    X, Y = axes(s, 60, 16, 420, 140, (0, 1), (0, 1100), xt=[0, 0.2, 0.4, 0.6, 0.8, 1.0], yt=[0, 250, 500, 750, 1000],
                xl='model score (predicted churn probability)', yl='customers per bin of 0.02', fmt=lambda v: f'{v:g}')
    t = 0.3
    for i in range(50):
        xa, xb = X(i / 50) + 0.4, X((i + 1) / 50) - 0.4
        hn, hp = min(neg[i], 1100), pos[i]
        s.rect(xa, Y(hn), xb - xa, Y(0) - Y(hn), fill=C['teal_bg'] if i / 50 < t else C['amber_bg'], stroke=C['teal'] if i / 50 < t else C['amber'], sw=0.4, rx=0)
        s.rect(xa, Y(min(1100, hn + hp)), xb - xa, Y(hn) - Y(min(1100, hn + hp)), fill=C['red'] if i / 50 >= t else C['red_bg'], stroke=C['red'], sw=0.4, rx=0)
    s.line(X(t), 16, X(t), 156, C['ink'], 1.2, dash='4 2'); s.text(X(t) + 3, 26, 'threshold 0.3', size=6.2, weight=600, anchor='start')
    s.text(X(0.02), Y(1060), '↑ peak bins hold up to 1,300 stayers', size=5.8, fill=C['muted'], anchor='start')
    lx = 500
    for i, (lab, fill, st, sub) in enumerate([('stayers below t', C['teal_bg'], C['teal'], 'true negatives 7,632'), ('stayers above t', C['amber_bg'], C['amber'], 'false positives 840'),
                                              ('churners below t', C['red_bg'], C['red'], 'false negatives 794'), ('churners above t', C['red'], C['red'], 'true positives 734')]):
        y = 34 + i * 26
        s.rect(lx, y, 10, 9, fill=fill, stroke=st, sw=0.5, rx=0); s.text(lx + 14, y + 7, lab, size=6.2, anchor='start')
        s.text(lx + 14, y + 16, sub, size=5.8, fill=C['muted'], anchor='start')
    return s.render()


FIGS['th-plot'] = dyn(600, 214, 'f83', 'Interactive ROC curve, precision-recall curve and confusion matrix of the churn model with a threshold slider and a '
                      'prevalence switch.', 'th-dyn')


# ================================================================ Chapter 9
@fig('leak-timeline')
def _():
    s = Svg(600, 170, 'f91', 'One customer on a time line: features may only use data before the prediction time; the label comes from the window '
            'after it. The retention offer is a consequence of the cancellation request, so a feature built from it leaks the label.')
    x0, x1 = 30, 580
    s.line(x0, 90, x1, 90, C['ink'], 1.1, arrow='a')
    s.rect(80, 62, 230, 22, fill=C['teal_bg'], stroke=C['teal'], rx=3); s.text(195, 76, 'feature window: last 90 days', size=6.6, weight=600)
    s.rect(330, 62, 200, 22, fill=C['amber_bg'], stroke=C['amber'], rx=3); s.text(430, 76, 'label window: next 30 days', size=6.6, weight=600)
    s.line(320, 40, 320, 128, C['red'], 1.4); s.text(320, 34, 'prediction time T (1 March)', size=6.6, weight=600, fill=C['red'])
    for x, lab, ok in [(120, 'login', True), (190, 'support call', True), (260, 'support call', True), (360, 'cancellation request', None),
                       (420, 'retention offer sent', False), (500, 'account closed = label', None)]:
        s.circle(x, 90, 3.2, fill=C['ink'] if ok is not False else C['red'], stroke=C['paper'], sw=0.8)
        s.text(x, 104, lab, size=5.8, fill=C['red'] if ok is False else C['ink'])
    s.path('M360 110 C375 128 405 128 420 110', C['red'], 0.9, arrow='r')
    s.text(392, 140, 'caused by the outcome', size=5.8, fill=C['red'])
    s.lines(300, 156, ['A feature is legal only if its value was known at T, in the form the production system will see it.'], size=6.2, fill=C['muted'])
    return s.render()


@fig('importance')
def _():
    imp, perm = EV['imp']['impurity'], EV['imp']['perm']
    s = Svg(600, 190, 'f92', 'Feature importance of a random forest on the churn table. Impurity importance ranks a pure-noise ID column highly; '
            'permutation importance on the test set gives it nothing.')
    def nice(n): return n.replace('_', ' ').replace('contract monthly', 'contract = monthly')
    for k, (title, dct, unit) in enumerate([('Impurity importance (training data)', imp, 'share of impurity decrease'),
                                            ('Permutation importance (test data)', perm, 'drop in test ROC-AUC')]):
        x0 = 120 + k * 300; items = list(dct.items())[:8]
        if 'account_hash' not in dict(items):
            items = items[:7] + [('account_hash', EV['imp']['imp_hash' if k == 0 else 'perm_hash'])]
        vmax = max(v for _, v in items) * 1.1
        s.text(x0 + 70, 12, title, size=7, weight=600)
        for i, (n, v) in enumerate(items):
            y = 22 + i * 18; col = C['red'] if n == 'account_hash' else C['teal']
            s.text(x0 - 4, y + 9, nice(n), size=6, anchor='end', fill=col if n == 'account_hash' else C['ink'])
            s.rect(x0, y + 2, max(0.5, v / vmax * 150), 10, fill=col, stroke=col, sw=0.3, rx=1)
            s.text(x0 + max(0.5, v / vmax * 150) + 3, y + 10, f'{v:.3f}', size=5.8, anchor='start', fill=C['muted'])
        s.text(x0 + 70, 176, unit, size=5.8, fill=C['muted'])
    return s.render()


@fig('shap-waterfall')
def _():
    sh = EV['shap']; base = sh['base']; items = list(sh['contrib'].items())
    top = items[:7]; rest = sum(v for _, v in items[7:])
    row = sh['row']
    def lab(n):
        v = row.get(n)
        if isinstance(v, float) and v == int(v): v = int(v)
        if n == 'account_hash': v = f'{float(v):.2f}'
        return f'{n.replace("_", " ")} = {v}'
    s = Svg(600, 220, 'f93', 'SHAP waterfall for one high-risk customer: starting from the average log-odds, each feature pushes the prediction up '
            '(red) or down (teal) until it reaches the model output.')
    lo, hi = min(base, -3.0) - 0.2, 1.6
    X = lambda v: 230 + (v - lo) / (hi - lo) * 330
    cur = base; y = 22
    s.text(225, y + 7, f'average customer (base value) {base:.2f}', size=6.2, anchor='end'); s.line(X(base), y, X(base), 190, C['muted'], 0.6, dash='2 2')
    s.circle(X(base), y + 4, 2.4, fill=C['ink'], stroke=C['ink'])
    for n, v in top + [('other features', rest)]:
        y += 19
        col = C['red'] if v > 0 else C['teal']
        xa, xb = sorted((X(cur), X(cur + v)))
        s.rect(xa, y, max(xb - xa, 0.8), 11, fill=col, stroke=col, sw=0.3, rx=1)
        s.text(225, y + 8, lab(n) if n != 'other features' else 'other features', size=6.2, anchor='end')
        s.text(xb + 3 if v > 0 else xa - 3, y + 8.5, f'{v:+.2f}', size=5.8, anchor='start' if v > 0 else 'end', fill=col)
        cur += v
    y += 22
    p = 1 / (1 + math.exp(-cur))
    s.circle(X(cur), y + 4, 2.6, fill=C['red'], stroke=C['red']); s.line(X(cur), 30, X(cur), y + 4, C['red'], 0.6, dash='2 2')
    s.text(225, y + 7, f'model output {cur:.2f} log-odds = {100*p:.0f}% churn', size=6.4, weight=600, anchor='end')
    for v in (-3, -2, -1, 0, 1):
        if lo <= v <= hi: s.text(X(v), 212, f'{v:g}', size=5.8, fill=C['muted'])
    s.text(X((lo + hi) / 2), 220, '', size=5)
    return s.render()


@fig('shap-dep')
def _():
    dep = EV['dep']
    s = Svg(600, 170, 'f94', 'Mean SHAP value of tenure per tenure band: the model has learned that new customers are far more likely to leave and that '
            'the effect fades after about a year, the shape of the true generating process.')
    X, Y = axes(s, 70, 16, 420, 120, (0, 72), (-0.6, 1.6), xt=[0, 6, 12, 24, 36, 48, 72], yt=[-0.5, 0, 0.5, 1.0, 1.5], xl='tenure (months)',
                yl='SHAP value (log-odds)', fmt=lambda v: f'{v:g}')
    s.line(X(0), Y(0), X(72), Y(0), C['ink'], 0.7)
    for a, b, v in dep:
        col = C['red'] if v > 0 else C['teal']
        s.rect(X(a) + 1, min(Y(v), Y(0)), X(min(b, 72)) - X(a) - 2, abs(Y(v) - Y(0)), fill=col, stroke=col, sw=0.3, rx=0)
    pline(s, [(X(t), Y(1.9 * math.exp(-t / 8) - 1.9 * 0.2)) for t in np.linspace(0, 72, 60)], C['ink'], 1, dash='3 2')
    s.text(X(16), Y(1.2), 'dashed: true effect 1.9·e^(−tenure/8), shifted to mean ≈ 0', size=6, anchor='start', fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = 'var CML_SCORES = ' + json.dumps(SC) + ';\n' + (HERE / 'interactive.js').read_text(encoding='utf-8')
