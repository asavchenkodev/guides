"""Figures for ch/nn-training.html (inline SVG). Run through tools/write/assemble.py.

Data-driven figures read experiments/results/*.json (python3 experiments/runs.py <group> regenerates them).
"""
import json, math
from pathlib import Path
from svglib import Svg, C, KIND, f as fmt

HERE = Path(__file__).resolve().parent
RES = HERE / 'experiments' / 'results'
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def load(name):
    return json.loads((RES / f'{name}.json').read_text())


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    s.line(x1, y1, x2, y2, {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'],
                            'm': C['amber']}[col], sw, arrow=col, dash=dash)


class Plot:
    """a small x/y panel inside an Svg"""

    def __init__(self, s, x, y, w, h, xr, yr, logy=False, title=None, xlabel=None, ylabel=None, xticks=(), yticks=(),
                 tsize=6.8, grid=True, yfmt=None, xfmt=None):
        self.s, self.x0, self.y0, self.w, self.h, self.xr, self.yr, self.logy = s, x, y, w, h, xr, yr, logy
        s.rect(x, y, w, h, '#ffffff', C['line'], 0.7, rx=0)
        if title:
            s.text(x, y - 5, title, size=tsize, weight=700, anchor='start')
        for t in yticks:
            yy = self.Y(t)
            if grid:
                s.line(x, yy, x + w, yy, '#e6eaef', 0.5)
            s.text(x - 3, yy + 2, (yfmt or fmt)(t), size=5.6, anchor='end', fill=C['muted'])
        for t in xticks:
            xx = self.X(t)
            s.line(xx, y + h, xx, y + h + 2, C['muted'], 0.6)
            s.text(xx, y + h + 8, (xfmt or fmt)(t), size=5.6, fill=C['muted'])
        if xlabel:
            s.text(x + w / 2, y + h + 16, xlabel, size=5.8, fill=C['muted'])
        if ylabel:
            s.raw(f'<text x="{x - 22}" y="{y + h / 2}" transform="rotate(-90 {x - 22} {y + h / 2})" text-anchor="middle" '
                  f'font-family="Inter, system-ui, sans-serif" font-size="5.8" fill="{C["muted"]}">{ylabel}</text>')

    def X(self, v):
        return self.x0 + (v - self.xr[0]) / (self.xr[1] - self.xr[0]) * self.w

    def Y(self, v):
        if self.logy:
            v = math.log10(max(v, 1e-300)); a, b = math.log10(self.yr[0]), math.log10(self.yr[1])
        else:
            a, b = self.yr
        v = min(max(v, a), b)
        return self.y0 + self.h - (v - a) / (b - a) * self.h

    def line(self, xs, ys, color, sw=1.2, dash=None, op=None, clip=False):
        if clip:
            ys = [min(max(y, self.yr[0]), self.yr[1]) if y == y else y for y in ys]
        pts = ' '.join(f'{self.X(x):.1f},{self.Y(y):.1f}' for x, y in zip(xs, ys) if y == y)
        d = f' stroke-dasharray="{dash}"' if dash else ''
        o = f' stroke-opacity="{op}"' if op else ''
        self.s.raw(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{sw}"{d}{o} '
                   f'stroke-linejoin="round"/>')

    def dot(self, x, y, color, r=1.8):
        self.s.circle(self.X(x), self.Y(y), r, color, color, 0.5)


# ------------------------------------------------------------------ 1.1 the improvement loop
@fig('loop')
def _():
    s = Svg(560, 250, 'f11', 'The improvement loop: data and recipe, training, sliced evaluation, error analysis, one change')
    nodes = [
        (20, 30, 150, 52, 'Dataset version', ['frames + labels + guideline', 'split by drive / region'], 'work'),
        (20, 150, 150, 52, 'Recipe (config)', ['loss, optimizer, LR schedule', 'augmentation, regularisation'], 'work'),
        (205, 90, 140, 52, 'Train', ['curves: loss, LR, grad norm', 'checkpoint + EMA weights'], 'run'),
        (380, 30, 165, 52, 'Evaluate (frozen test set)', ['per slice: night, distance,', 'occlusion, camera; at op. point'], 'ok'),
        (380, 150, 165, 52, 'Error analysis', ['cluster failures by cause,', 'rank by KPI cost'], 'wait'),
    ]
    for x, y, w, h, t, r, k in nodes:
        s.box(x, y, w, h, t, r, kind=k, size=6.4, tsize=7.4)
    arrow(s, 171, 56, 205, 104, 'k'); arrow(s, 171, 176, 205, 128, 'k')
    arrow(s, 346, 104, 380, 62, 'k'); arrow(s, 462, 83, 462, 149, 'k')
    # back edges from analysis to data / recipe
    s.path('M380,190 C300,232 220,232 172,196', C['amber'], 1.1, arrow='m')
    s.path('M380,168 C340,168 352,78 284,76 C236,74 204,66 173,64', C['amber'], 1.1, arrow='m', dash='3 2')
    s.text(276, 244, 'one change per comparison: data, labels, recipe or (last) architecture', size=6.4, fill=C['amber_d'])
    s.text(270, 68, 'mined data, label fixes', size=6, fill=C['amber_d'])
    s.text(276, 224, 'recipe changes', size=6, fill=C['amber_d'])
    s.text(462, 18, 'release gate: KPI met on every slice?', size=6.4, fill=C['green_d'])
    s.line(462, 21, 462, 29, C['green'], 0.8)
    return s.render()


# ------------------------------------------------------------------ 2.1 splits
@fig('splits')
def _():
    s = Svg(560, 182, 'f21', 'Frame-level versus drive-level versus region-level splits')
    cols = [C['teal'], C['amber'], C['violet'], C['green'], C['red'], C['ink']]
    labels = ['Frame-level split (leaks)', 'Drive-level split', 'Region-level split']
    import random
    rnd = random.Random(3)
    for row, lab in enumerate(labels):
        y = 26 + row * 52
        s.text(10, y - 6, lab, size=7, weight=700, anchor='start')
        for d in range(6):
            x0 = 10 + d * 90
            s.rect(x0, y, 84, 22, C['grey_bg'], C['line'], 0.6, rx=3)
            s.text(x0 + 42, y + 31, f'drive {d + 1}' + ('  (city B)' if d >= 4 and row == 2 else ('  (city A)' if row == 2 else '')),
                   size=5.6, fill=C['muted'])
            for k in range(12):
                if row == 0:
                    test = rnd.random() < 0.25
                elif row == 1:
                    test = d in (2, 5)
                else:
                    test = d >= 4
                fill = C['amber_bg'] if test else C['teal_bg']; st = C['amber'] if test else C['teal']
                s.rect(x0 + 3 + k * 6.6, y + 4, 5.4, 14, fill, st, 0.5, rx=1)
    s.rect(380, 4, 9, 7, C['teal_bg'], C['teal'], 0.5, rx=1); s.text(392, 10.5, 'training frame', size=6, anchor='start')
    s.rect(460, 4, 9, 7, C['amber_bg'], C['amber'], 0.5, rx=1); s.text(472, 10.5, 'test frame', size=6, anchor='start')
    return s.render()


# ------------------------------------------------------------------ 3.1 optimizer playground (drawn by JS)
@fig('optim')
def _():
    s = Svg(520, 230, 'f31', 'Interactive: SGD, momentum and Adam on a narrow quadratic valley', svg_id='optim')
    s.raw('<g id="optim-g"></g>')
    return s.render()


# ------------------------------------------------------------------ 3.2 schedules
@fig('schedules')
def _():
    s = Svg(560, 170, 'f32', 'Learning-rate schedules: constant, step decay, warm-up plus cosine, one-cycle')
    p = Plot(s, 46, 18, 330, 124, (0, 100), (0, 1.05), xticks=(0, 25, 50, 75, 100), yticks=(0, 0.5, 1.0),
             xlabel='training progress (%)', ylabel='learning rate / peak')
    xs = [i / 2 for i in range(201)]
    step = [1.0 if x < 50 else (0.1 if x < 80 else 0.01) for x in xs]
    cos = [(x / 5 if x < 5 else 0.5 * (1 + math.cos(math.pi * (x - 5) / 95)) * 0.97 + 0.03) for x in xs]
    one = [(0.04 + 0.96 * x / 30 if x < 30 else 0.04 + 0.96 * 0.5 * (1 + math.cos(math.pi * (x - 30) / 70))) for x in xs]
    p.line(xs, [1.0] * len(xs), C['line'], 1.2, dash='3 2')
    p.line(xs, step, C['amber'], 1.4); p.line(xs, cos, C['teal'], 1.6); p.line(xs, one, C['violet'], 1.3)
    leg = [('constant (rarely a good idea)', C['line']), ('step decay ÷10 at 50 % and 80 %', C['amber']),
           ('warm-up 5 % + cosine (default)', C['teal']), ('one-cycle', C['violet'])]
    for i, (t, c) in enumerate(leg):
        y = 30 + i * 16
        s.line(392, y, 410, y, c, 1.6); s.text(414, y + 2.2, t, size=6.2, anchor='start')
    s.text(392, 110, 'the loss drops visibly each time', size=6, anchor='start', fill=C['muted'])
    s.text(392, 118, 'the rate is reduced; warm-up', size=6, anchor='start', fill=C['muted'])
    s.text(392, 126, 'protects the first steps', size=6, anchor='start', fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ 6.1 curve gallery (real runs)
@fig('curves')
def _():
    s = Svg(560, 372, 'f61', 'Training and validation loss of six real runs with diagnoses')
    panels = [('healthy', 'Healthy', 'both fall together, settle as the LR decays'),
              ('lr_high', 'LR far too high', 'dead at ln 2 from the first epoch'),
              ('lr_low', 'LR far too low', 'slow parallel decline, still falling'),
              ('underfit', 'Underfitting (tiny model)', 'plateau high, no gap'),
              ('overfit', 'Overfitting (600 crops, no reg.)', 'train → 0, validation turns up'),
              ('shuffled', 'Labels shuffled (bug)', 'train memorises, validation never learns')]
    W, H = 220, 76
    for i, (k, title, diag) in enumerate(panels):
        h = load(k); ep = h['epoch']
        col, row = i % 2, i // 2
        x0, y0 = 46 + col * 268, 26 + row * 120
        ymax = 1.0 if k not in ('overfit', 'shuffled') else max(1.0, min(2.0, max(h['val_loss']) * 1.05))
        ymax = math.ceil(ymax * 4) / 4
        yt = [0, 0.5, 1.0] + ([1.5] if ymax >= 1.5 else []) + ([2.0] if ymax >= 2.0 else [])
        n = len(ep)
        xt = [1] + [t for t in (10, 20, 50, 100, 150) if t <= n]
        p = Plot(s, x0, y0, W, H, (1, n), (0, ymax), xticks=xt, yticks=yt, tsize=7)
        s.text(x0, y0 - 13, title, size=7.2, weight=700, anchor='start')
        s.text(x0, y0 - 4, diag, size=6, anchor='start', fill=C['muted'])
        p.line([1, n], [math.log(2)] * 2, C['line'], 0.9, dash='3 2')
        p.line(ep, h['train_loss'], C['teal'], 1.4)
        if n >= 50:  # long, noisy runs: thin per-epoch line plus a 5-epoch moving average
            v = h['val_loss']; sm = [sum(v[max(0, j - 4):j + 1]) / len(v[max(0, j - 4):j + 1]) for j in range(n)]
            p.line(ep, v, C['amber'], 0.7, op=0.35, clip=True)
            p.line(ep, sm, C['amber'], 1.6, clip=True)
        else:
            p.line(ep, h['val_loss'], C['amber'], 1.4, clip=True)
        acc = h['val_acc'][-1]
        s.text(x0 + W - 3, y0 + 9, f'val acc {acc * 100:.1f} %', size=6, anchor='end', fill=C['ink'])
    s.line(150, 364, 168, 364, C['teal'], 1.6); s.text(172, 366, 'training loss', size=6.4, anchor='start')
    s.line(250, 364, 268, 364, C['amber'], 1.6); s.text(272, 366, 'validation loss', size=6.4, anchor='start')
    s.line(350, 364, 368, 364, C['line'], 1.0, dash='3 2'); s.text(372, 366, 'ln 2 (chance)', size=6.4, anchor='start')
    s.text(500, 366, 'x: epochs', size=6.2, fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ 6.2 gradient norms per layer (real)
@fig('grads')
def _():
    g = load('grads_summary')
    s = Svg(560, 196, 'f62', 'Relative gradient per layer of a 20-layer stack at initialisation')
    p = Plot(s, 56, 14, 330, 150, (1, 20), (1e-21, 1), logy=True, xticks=(1, 5, 10, 15, 20),
             yticks=(1e-20, 1e-15, 1e-10, 1e-5, 1), yfmt=lambda t: '1' if t == 1 else f'1e{int(round(math.log10(t)))}',
             xlabel='convolution layer (1 = next to the input)', ylabel='‖∇W‖ / ‖W‖')
    cfg = [('sigmoid_plain', 'sigmoid, no normalisation', C['red']), ('relu_plain', 'ReLU, no normalisation (default init)', C['amber']),
           ('relu_bn', 'ReLU + BatchNorm', C['teal']), ('relu_bn_residual', 'ReLU + BatchNorm + residual', C['violet'])]
    for k, lab, c in cfg:
        ys = g[k]; p.line(list(range(1, len(ys) + 1)), ys, c, 1.5)
    for i, (k, lab, c) in enumerate(cfg):
        y = 30 + i * 18; ys = g[k]
        s.line(400, y, 416, y, c, 1.8); s.text(420, y + 2.3, lab, size=6.2, anchor='start')
        s.text(420, y + 10, f'first/last layer: {ys[0] / ys[-1]:.1e}', size=5.7, anchor='start', fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ 7.1 threshold playground (JS)
@fig('thr')
def _():
    s = Svg(560, 210, 'f71', 'Interactive: score threshold, counts, precision, recall and the PR curve', svg_id='thr')
    s.raw('<g id="thr-g"></g>')
    return s.render()


# ------------------------------------------------------------------ 7.2 AP worked example
@fig('ap')
def _():
    s = Svg(560, 210, 'f72', 'Worked AP example: raw precision, interpolated envelope and the area under it')
    seq = [1, 1, 0, 1, 1, 0, 1, 0, 1, 0]; G = 8
    tp = fp = 0; pts = []
    for t in seq:
        tp += t; fp += 1 - t; pts.append((tp / G, tp / (tp + fp)))
    env = []
    for i in range(len(pts)):
        env.append(max(p_ for _, p_ in pts[i:]))
    p = Plot(s, 56, 14, 300, 160, (0, 1), (0, 1.05), xticks=(0, 0.25, 0.5, 0.75, 1), yticks=(0, 0.25, 0.5, 0.75, 1),
             xlabel='recall', ylabel='precision', xfmt=lambda t: f'{t:g}', yfmt=lambda t: f'{t:g}')
    # area: rectangles from previous recall to current recall at TP rows with envelope precision
    prev = 0.0
    for (r, _), e, t in zip(pts, env, seq):
        if t:
            s.rect(p.X(prev), p.Y(e), p.X(r) - p.X(prev), p.Y(0) - p.Y(e), C['teal_bg'], 'none', 0, rx=0)
            prev = r
    # envelope staircase
    path = f'M{p.X(0):.1f},{p.Y(env[0]):.1f}'
    for (r, _), e in zip(pts, env):
        path += f' L{p.X(r):.1f},{p.Y(e):.1f}'
    s.path(path, C['teal'], 1.6)
    s.line(p.X(0.75), p.Y(0.6), p.X(0.75), p.Y(0), C['teal'], 1.0, dash='2 2')
    for i, (r, pr) in enumerate(pts):
        s.circle(p.X(r), p.Y(pr), 2.2, C['paper'] if not seq[i] else C['muted'], C['muted'], 0.8)
        if i in (0, 2, 4, 6, 8):
            s.text(p.X(r) + 4, p.Y(pr) - 4, str(i + 1), size=5.6, anchor='start', fill=C['muted'])
    s.rect(p.X(0.75), p.Y(1.0), p.X(1) - p.X(0.75), p.Y(0) - p.Y(1.0), C['red_bg'], 'none', 0, rx=0)
    s.text(p.X(0.875), p.Y(0.5), 'never', size=6.2, fill=C['red'])
    s.text(p.X(0.875), p.Y(0.5) + 8, 'reached', size=6.2, fill=C['red'])
    x = 376
    s.text(x, 26, 'AP = Σ ΔR × P_interp', size=7.4, weight=700, anchor='start')
    rows = ['= 0.125 × (1 + 1 + 0.8 + 0.8', '              + 0.714 + 0.667)', '= 0.623   (COCO 101-point: 0.626)']
    s.lines(x, 42, rows, size=6.6, anchor='start', lh=11)
    s.circle(x + 4, 92, 2.2, C['muted'], C['muted'], 0.8); s.text(x + 11, 94, 'TP (rank shown)', size=6.2, anchor='start')
    s.circle(x + 4, 106, 2.2, C['paper'], C['muted'], 0.8); s.text(x + 11, 108, 'FP: precision dips', size=6.2, anchor='start')
    s.line(x, 120, x + 10, 120, C['teal'], 1.6); s.text(x + 14, 122, 'interpolated envelope', size=6.2, anchor='start')
    s.rect(x, 130, 10, 7, C['teal_bg'], 'none', 0, rx=0); s.text(x + 14, 136, 'area = AP', size=6.2, anchor='start')
    s.text(x, 156, 'Best F1 = 0.706 at rank 9', size=6.4, anchor='start', fill=C['ink'])
    s.text(x, 166, '(threshold 0.43, P 0.667, R 0.75)', size=6.2, anchor='start', fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ 7.3 detection confusion matrix
@fig('confusion')
def _():
    s = Svg(560, 148, 'f73', 'Detection confusion matrix with a background row and column')
    labels = ['pedestrian', 'cyclist', 'background']
    M = [[912, 23, 65], [41, 341, 18], [57, 12, None]]
    x0, y0, cw, ch = 150, 34, 92, 34
    s.text(x0 + 1.5 * cw, 14, 'predicted', size=7, weight=700)
    s.raw(f'<text x="{x0 - 72}" y="{y0 + 1.5 * ch}" transform="rotate(-90 {x0 - 72} {y0 + 1.5 * ch})" text-anchor="middle" '
          f'font-family="Inter, system-ui, sans-serif" font-weight="700" font-size="7" fill="{C["ink"]}">true</text>')
    for j, l in enumerate(labels):
        s.text(x0 + j * cw + cw / 2, y0 - 6, l, size=6.6, fill=C['muted'])
        s.text(x0 - 6, y0 + j * ch + ch / 2 + 2, l, size=6.6, anchor='end', fill=C['muted'])
    for i in range(3):
        tot = sum(v for v in M[i] if v is not None)
        for j in range(3):
            v = M[i][j]; x, y = x0 + j * cw, y0 + i * ch
            if v is None:
                s.rect(x, y, cw, ch, C['grey_bg'], C['line'], 0.6, rx=0); s.text(x + cw / 2, y + ch / 2 + 2, '—', size=7, fill=C['muted'])
                continue
            diag = i == j
            kind = 'ok' if diag else ('bad' if (i == 2 or j == 2) else 'wait')
            fill, stroke, tc = KIND[kind]
            s.rect(x, y, cw, ch, fill, stroke, 0.6, rx=0)
            s.text(x + cw / 2, y + ch / 2, str(v), size=8, weight=700, fill=tc)
            if i < 2:
                s.text(x + cw / 2, y + ch / 2 + 9, f'{v / tot * 100:.1f} % of row', size=5.8, fill=C['muted'])
    nx = x0 + 3 * cw + 16
    notes = [('misses (FN): object, no detection', C['red']), ('false alarms (FP): detection on nothing', C['red']),
             ('class confusion: matched by IoU,', C['amber_d']), ('   wrong class', C['amber_d']), ('correct class', C['green_d'])]
    for i, (t, c) in enumerate(notes):
        s.text(nx, y0 + 8 + i * 12, t, size=6.2, anchor='start', fill=c)
    s.text(nx, y0 + 80, 'background row has no "correct" cell:', size=6, anchor='start', fill=C['muted'])
    s.text(nx, y0 + 89, 'true negatives are not countable', size=6, anchor='start', fill=C['muted'])
    s.text(nx, y0 + 98, 'in detection', size=6, anchor='start', fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ 8.1 reliability diagram (JS)
@fig('calib')
def _():
    s = Svg(560, 200, 'f81', 'Interactive: reliability diagram with temperature scaling', svg_id='calib')
    s.raw('<g id="calib-g"></g>')
    return s.render()


# ------------------------------------------------------------------ 10.1 the story (real)
@fig('story')
def _():
    st = load('story_summary')
    vs = [('v0', 'v0 baseline'), ('v1_aug', 'v1 + augmentation'), ('v2_night_data', 'v2 + night data'),
          ('v3_hard_negatives', 'v3 + hard negatives')]
    cols = [C['line'], C['violet'], C['teal'], C['green']]
    groups = [('recall_day', 'day'), ('recall_night', 'night'), ('recall_near', 'near'), ('recall_far', 'far'),
              ('recall_occluded', 'occluded')]
    s = Svg(560, 206, 'f101', 'Recall per slice and hard-negative false-positive rate for four model versions')
    p = Plot(s, 46, 18, 360, 150, (0, len(groups)), (0, 1.0), yticks=(0, 0.25, 0.5, 0.75, 1.0),
             yfmt=lambda t: f'{int(t * 100)} %', ylabel='recall at 95 % precision')
    bw = 13
    for gi, (key, lab) in enumerate(groups):
        cx = p.X(gi + 0.5)
        for vi, (vk, _) in enumerate(vs):
            v = st[vk][key] or 0
            x = cx - 2 * bw + vi * bw
            s.rect(x, p.Y(v), bw - 2, p.Y(0) - p.Y(v), cols[vi], 'none', 0, rx=1)
        s.text(cx, p.Y(0) + 9, lab, size=6.4, fill=C['ink'])
        s.text(cx, p.Y(0) + 17, f'n = {st["val_counts"][key.replace("recall_", "")]}', size=5.6, fill=C['muted'])
    # hard negative FP rate panel
    q = Plot(s, 450, 18, 92, 150, (0, 1), (0, max(0.2, max(st[v]['fpr_hard'] for v, _ in vs) * 1.15)),
             yticks=(0, 0.05, 0.1, 0.15, 0.2), yfmt=lambda t: f'{int(round(t * 100))} %')
    s.text(496, 12, 'FP rate on hard negatives', size=6.2, weight=700)
    for vi, (vk, _) in enumerate(vs):
        v = st[vk]['fpr_hard']; x = 458 + vi * 20
        s.rect(x, q.Y(v), 16, q.Y(0) - q.Y(v), cols[vi], 'none', 0, rx=1)
        s.text(x + 8, q.Y(v) - 3, f'{v * 100:.1f}', size=5.6, fill=C['muted'])
    s.text(496, q.Y(0) + 9, f'n = {st["val_counts"]["hard_neg"]} poles, signs, bushes', size=5.6, fill=C['muted'])
    for vi, (vk, lab) in enumerate(vs):
        x = 60 + vi * 100
        s.rect(x, 192, 10, 7, cols[vi], 'none', 0, rx=1); s.text(x + 14, 198, lab, size=6.2, anchor='start')
    return s.render()


# ------------------------------------------------------------------ 12.1 memory accounting
@fig('memory')
def _():
    s = Svg(560, 198, 'f121', 'Training state per parameter and per GPU for DDP and FSDP')
    s.text(14, 16, 'Bytes per parameter (AdamW, mixed precision)', size=7.2, weight=700, anchor='start')
    parts = [('weights 16-bit', 2, 'work'), ('grads 16-bit', 2, 'wait'), ('FP32 master', 4, 'idle'),
             ('Adam m (FP32)', 4, 'run'), ('Adam v (FP32)', 4, 'run')]
    x = 14; sc = 13.5
    for t, b, k in parts:
        fill, stroke, tc = KIND[k]
        s.rect(x, 26, b * sc, 26, fill, stroke, 0.8, rx=2)
        s.text(x + b * sc / 2, 42, f'{b}', size=7.2, weight=700, fill=tc)
        x += b * sc
    for i, (t, b, k) in enumerate(parts):
        s.text(14 + (i % 3) * 76, 66 + (i // 3) * 10, f'{t}: {b} B', size=6, anchor='start', fill=C['muted'])
    s.text(14 + 16 * sc + 6, 43, '= 16 B', size=7.4, weight=700, anchor='start')
    s.text(14, 104, 'Activations come on top: they scale with batch × resolution', size=6.2, anchor='start', fill=C['muted'])
    s.text(14, 114, 'and are cut by activation checkpointing, not by sharding.', size=6.2, anchor='start', fill=C['muted'])
    s.text(14, 134, 'Example from the companion code: 8 conv layers,', size=6.2, anchor='start', fill=C['ink'])
    s.text(14, 144, '0.3 MB of parameters, 202 MB saved for backward', size=6.2, anchor='start', fill=C['ink'])
    s.text(14, 154, '(batch 16 at 64 × 64); 0 bytes under no_grad.', size=6.2, anchor='start', fill=C['ink'])
    # right: per-GPU state, log scale
    p = Plot(s, 330, 22, 210, 136, (0.005, 1000), (0, 3), xticks=(), yticks=(), grid=False)
    lg = lambda v: (math.log10(v) - math.log10(0.005)) / (math.log10(1000) - math.log10(0.005)) * 210 + 330
    s.text(330, 14, 'Training state per GPU (GB, log scale)', size=7.2, weight=700, anchor='start')
    for t in (0.01, 0.1, 1, 10, 100, 1000):
        s.line(lg(t), 22, lg(t), 158, '#e6eaef', 0.5); s.text(lg(t), 166, f'{t:g}', size=5.6, fill=C['muted'])
    s.line(lg(80), 22, lg(80), 158, C['red'], 1.0, dash='3 2'); s.text(lg(80) - 2, 30, '80 GB GPU', size=5.8, anchor='end', fill=C['red'])
    models = [('detector 7 M', 7e6), ('ViT-L 304 M', 304e6), ('LLM 7 B', 7e9)]
    for i, (name, P) in enumerate(models):
        y = 40 + i * 40
        ddp = P * 16 / 1e9; fsdp = ddp / 8
        s.text(326, y + 10, name, size=6.4, anchor='end', weight=700)
        s.rect(330, y, lg(ddp) - 330, 11, C['navy_bg'], C['ink'], 0.7, rx=1)
        s.text(lg(ddp) + 3, y + 8.5, f'DDP {ddp:.3g} GB', size=5.8, anchor='start')
        s.rect(330, y + 13, lg(fsdp) - 330, 11, C['teal_bg'], C['teal'], 0.7, rx=1)
        s.text(lg(fsdp) + 3, y + 21.5, f'FSDP ÷ 8: {fsdp:.2g} GB', size=5.8, anchor='start', fill=C['teal_d'])
    return s.render()


# ------------------------------------------------------------------ 12.2 ring all-reduce stepper
@fig('ring')
def _():
    s = Svg(560, 214, 'f122', 'Ring all-reduce on four GPUs, step by step', svg_id='ring')
    s.raw('<style>#ring [data-step]:not(.on){opacity:0}</style>')
    N = 4; names = 'abcd'
    gcol = [C['teal'], C['amber'], C['violet'], C['green']]
    gbg = [C['teal_bg'], C['amber_bg'], C['violet_bg'], C['green_bg']]
    X = [26 + g * 134 for g in range(N)]
    for g in range(N):
        s.rect(X[g], 18, 112, 132, C['grey_bg'], C['line'], 0.8, rx=5)
        s.text(X[g] + 56, 32, f'GPU {g}', size=7.6, weight=700)
    for g in range(N - 1):
        arrow(s, X[g] + 113, 84, X[g + 1] - 2, 84, 'k', 1.0)
    s.path(f'M{X[3] + 56},151 C{X[3] + 56},178 {X[0] + 56},178 {X[0] + 56},152', C['ink'], 1.0, arrow='k')
    s.text(280, 189, 'ring: each GPU sends only to its right neighbour; GPU 3 sends to GPU 0', size=6.2, fill=C['muted'])
    # states
    state = [[{g} for _ in range(N)] for g in range(N)]
    states = [([[set(x) for x in row] for row in state], [])]
    for k in range(N - 1):
        moves = []; new = [[set(x) for x in row] for row in state]
        for g in range(N):
            c = (g - k) % N; d = (g + 1) % N
            new[d][c] = state[d][c] | state[g][c]; moves.append((g, d, c))
        state = new; states.append(([[set(x) for x in row] for row in state], moves))
    final = [[set(range(N)) for _ in range(N)] for _ in range(N)]
    ag_moves = [(g, (g + 1) % N, (g + 1) % N) for g in range(N)]
    states.append((final, ag_moves))
    for si, (st, moves) in enumerate(states):
        s.g(si + 1)
        for g in range(N):
            for c in range(N):
                y = 42 + c * 26; x = X[g] + 10
                full = len(st[g][c]) == N
                owner_full = si == 3 and c == (g + 1) % N
                fill = C['green_bg'] if full else gbg[g] if st[g][c] == {g} else C['amber_bg']
                stroke = C['green'] if full else (gcol[g] if st[g][c] == {g} else C['amber'])
                s.rect(x, y, 92, 20, fill, stroke, 1.6 if owner_full else 0.7, rx=3)
                lab = f'{names[c]}: Σ all' if full else f'{names[c]}: ' + '+'.join(str(v) for v in sorted(st[g][c]))
                s.text(x + 46, y + 13, lab, size=6.6, weight=700 if full else 400, fill=C['green_d'] if full else C['ink'])
        for (a, b, c) in moves:
            y = 42 + c * 26 + 10
            xa = X[a] + 103; xb = X[b] + 8
            if b > a:
                s.line(xa, y, xb, y, C['red'], 1.3, arrow='r')
            else:   # wrap-around: leave GPU 3 on the right, enter GPU 0 from the left
                s.line(xa, y, X[a] + 128, y, C['red'], 1.3, arrow='r')
                s.text(X[a] + 116, y - 4, 'to 0', size=5.6, fill=C['red'])
                s.line(X[0] - 14, y, xb, y, C['red'], 1.3, arrow='r')
                s.text(X[0] - 5, y - 4, 'from 3', size=5.6, fill=C['red'])
        cap = ['every GPU has its own gradient (number = which GPUs are summed in)',
               'reduce-scatter 1: send one chunk right, receiver adds',
               'reduce-scatter 2: forward partial sums, add again',
               'reduce-scatter 3: each GPU owns one complete sum (thick border)',
               'all-gather: 3 more steps pass the complete chunks round (end state; first transfers shown)']
        s.text(280, 206, cap[si], size=6.6, weight=700, fill=C['ink'])
        s.end()
    return s.render()


# ------------------------------------------------------------------ 13.1 autograd graph
@fig('autograd')
def _():
    s = Svg(560, 190, 'f131', 'Forward pass records backward nodes; backward multiplies local derivatives')
    s.text(14, 16, 'forward (records the graph)', size=7, weight=700, anchor='start', fill=C['teal_d'])
    fw = [('w = (0.5, −1)', 14, 'work'), ('w · x', 104, 'idle'), ('+ b → z = 0.1', 194, 'idle'), ('σ → p = 0.525', 296, 'idle'),
          ('−log → L = 0.644', 400, 'idle')]
    for t, x, k in fw:
        s.box(x, 24, 84 if x != 400 else 100, 24, None, [t], kind=k, size=6.6)
    for x in (98, 188, 290, 394):
        arrow(s, x, 36, x + 6, 36, 'k')
    s.text(56, 60, 'x = (2, 1) constant', size=6, fill=C['muted'])
    s.text(14, 84, 'grad_fn nodes and what they save', size=7, weight=700, anchor='start', fill=C['ink'])
    nodes = [('AccumulateGrad', '→ w.grad', 14), ('MulBackward0', 'saves x, w', 104), ('AddBackward0', '(nothing)', 194),
             ('SigmoidBackward0', 'saves p (output)', 296), ('Log, NegBackward0', 'Log saves p', 400)]
    for t, sub, x in nodes:
        s.box(x, 92, 84 if x != 400 else 100, 30, t, [sub], kind='lock', size=5.8, tsize=6.4)
    for x in (104, 194, 296, 400):
        arrow(s, x - 1, 107, x - 6 - 4, 107, 'm')
    s.text(14, 144, 'backward (reverse order, chain rule)', size=7, weight=700, anchor='start', fill=C['amber_d'])
    bw = [('∂L/∂w = (p−1)·x', 14), ('= (−0.95, −0.475)', 14), ('∂L/∂z = (p−1)', 194), ('= −0.475', 194),
          ('∂L/∂p · ∂p/∂z', 296), ('= −1/p · p(1−p)', 296), ('∂L/∂L = 1', 400), ('start here', 400)]
    for i, (t, x) in enumerate(bw):
        s.text(x + 4, 158 + (i % 2) * 10, t, size=6.4, anchor='start', fill=C['amber_d'] if i % 2 == 0 else C['muted'])
    return s.render()


# ------------------------------------------------------------------ 13.2 torch.compile stack
@fig('compile')
def _():
    s = Svg(560, 168, 'f132', 'The torch.compile and torch.export pipeline')
    st = [(14, 'Python function', ['model.forward, loss', 'any Python code'], 'idle'),
          (124, 'TorchDynamo', ['bytecode → FX graph', '+ guards; graph breaks', 'fall back to Python'], 'work'),
          (244, 'AOTAutograd', ['joint forward +', 'backward graph,', 'decomposed to ATen'], 'work'),
          (364, 'TorchInductor', ['fusion, scheduling,', 'Triton (GPU) or', 'C++/OpenMP (CPU)'], 'run'),
          (474, 'Kernels', ['cached, reused', 'while guards hold'], 'ok')]
    for x, t, r, k in st:
        s.box(x, 20, 100 if x < 474 else 74, 58, t, r, kind=k, size=6.2, tsize=7)
    for x in (115, 225, 345, 465):
        arrow(s, x, 49, x + 8, 49, 'k')
    s.path('M174,79 C174,104 120,112 64,112 L64,80', C['amber'], 1.0, arrow='m', dash='3 2')
    s.text(16, 124, 'graph break: this part runs in Python', size=6.2, fill=C['amber_d'], anchor='start')
    s.box(124, 128, 220, 32, 'torch.export (strict capture)', ['one full graph or an error; ExportedProgram'], kind='wait', size=6.2, tsize=7)
    arrow(s, 174, 79, 174, 127, 'k')
    s.box(364, 128, 182, 32, 'Deployment', ['ONNX (dynamo=True), ExecuTorch, AOTInductor'], kind='idle', size=6.2, tsize=7)
    arrow(s, 345, 144, 362, 144, 'k')
    return s.render()


# ------------------------------------------------------------------ 14.1 production loop
@fig('prod')
def _():
    s = Svg(560, 236, 'f141', 'The production loop: fleet triggers, upload, auto-labelling, training, shadow mode, staged rollout')
    s.text(14, 14, 'in the vehicle', size=7, weight=700, anchor='start', fill=C['teal_d'])
    s.text(300, 14, 'in the back end', size=7, weight=700, anchor='start', fill=C['ink'])
    s.line(284, 8, 284, 228, C['line'], 0.8, dash='3 3')
    s.box(14, 22, 120, 44, 'Released model', ['acts on the function'], kind='run', size=6.2, tsize=7)
    s.box(14, 76, 120, 44, 'Candidate (shadow)', ['same input, no action', 'outputs compared'], kind='run', size=6.2, tsize=7)
    s.box(150, 40, 120, 60, 'Triggers + monitors', ['low confidence, camera–', 'radar disagreement, hard', 'braking, drift scores'], kind='wait', size=6.2, tsize=7)
    arrow(s, 135, 44, 149, 56, 'k'); arrow(s, 135, 98, 149, 86, 'k')
    s.box(300, 22, 118, 44, 'Upload + storage', ['selected snippets,', 'anonymised'], kind='work', size=6.2, tsize=7)
    arrow(s, 271, 60, 299, 46, 'm')
    s.box(432, 22, 118, 44, 'Selection', ['active learning:', 'uncertainty + diversity'], kind='wait', size=6.2, tsize=7)
    arrow(s, 419, 44, 431, 44, 'k')
    s.box(432, 80, 118, 44, 'Auto-label + human QA', ['offline big models,', 'audit set per slice'], kind='work', size=6.2, tsize=7)
    arrow(s, 491, 67, 491, 79, 'k')
    s.box(432, 138, 118, 44, 'New dataset version', ['+ new test slices', 'and regression cases'], kind='work', size=6.2, tsize=7)
    arrow(s, 491, 125, 491, 137, 'k')
    s.box(300, 138, 118, 44, 'Train + evaluate', ['frozen test set, slices,', 'seeds, calibration'], kind='work', size=6.2, tsize=7)
    arrow(s, 431, 160, 419, 160, 'k')
    s.box(300, 80, 118, 44, 'Release gates', ['KPIs per slice, parity', 'on target, safety case'], kind='wait', size=6.2, tsize=7)
    arrow(s, 359, 137, 359, 125, 'k')
    s.box(150, 150, 120, 60, 'Staged rollout (OTA)', ['test fleet → 1 % → all', 'monitoring between', 'stages, rollback'], kind='ok', size=6.2, tsize=7)
    arrow(s, 299, 102, 210, 149, 'g')
    s.path('M150,180 C80,180 70,140 70,121', C['green'], 1.1, arrow='g')
    s.text(14, 222, 'candidate becomes released model after shadow results and gates', size=6, anchor='start', fill=C['green_d'])
    return s.render()


# ------------------------------------------------------------------ JS for the interactive figures
@fig('js')
def _():
    js = (HERE / 'interactive.js').read_text(encoding='utf-8')
    d = load('calib_logits')
    js = js.replace('__CALIB__', json.dumps(d, separators=(',', ':')))
    return js + '\n' + (HERE / 'interactive_de.js').read_text(encoding='utf-8')


# ------------------------------------------------------------------ Chapter 15 (data engine): figs_de.py
import sys as _sys
_sys.path.insert(0, str(HERE))
import figs_de as _figs_de
_figs_de.add(FIGS)
