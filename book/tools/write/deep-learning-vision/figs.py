"""Figures added to the imported chapter deep-learning-vision (Sections 4.5, 5.7, 10.5, 15.4, 15.5).
The chapter itself is ch/deep-learning-vision.html (imported, restructured by tools/restructure/apply.py);
make_inserts.py fills these figures into tools/restructure/deep-learning-vision/insert/*.html."""
import base64, io, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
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


def png_uri(rgb):
    from PIL import Image
    im = Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8))
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def gray(x, up=3):
    x = np.kron(x, np.ones((up, up)))
    return np.repeat(x[..., None], 3, -1)


def heat(x, cam, up=3):
    """grey input with the CAM (28x28, cell i covers input pixels i..i+4) as a red-amber overlay"""
    full = np.zeros((32, 32)); full[2:30, 2:30] = cam / (cam.max() + 1e-9)
    g = gray(x * 0.75, up)
    h = np.kron(full, np.ones((up, up)))[..., None]
    col = np.array([0.85, 0.28, 0.16]) * (1 - h) + np.array([0.98, 0.78, 0.2]) * h
    a = np.clip(h * 1.1, 0, 0.85)
    return g * (1 - a) + col * a


def image(s, x, y, rgb, w):
    s.raw(f'<image x="{x}" y="{y}" width="{w}" height="{w}" href="{png_uri(rgb)}" style="image-rendering:pixelated"/>')
    s.rect(x, y, w, w, fill='none', stroke=C['line'], sw=0.8, rx=0)


# ---------------------------------------------------------------- Figure 4.3: self-supervised families (tabs)
@fig('ssl-contrastive')
def _():
    s = Svg(600, 210, 'f43a', 'Contrastive learning: two augmented views of the same image are pulled together, views of other images pushed apart')
    s.box(20, 80, 70, 44, 'image', ['unlabelled'], kind='idle', size=6.2)
    s.box(120, 40, 80, 36, 'view 1', ['crop, colour, blur'], kind='work', size=6)
    s.box(120, 128, 80, 36, 'view 2', ['other crop, colour'], kind='work', size=6)
    s.line(90, 95, 120, 60, C['muted'], 1, arrow='a'); s.line(90, 110, 120, 144, C['muted'], 1, arrow='a')
    s.box(230, 40, 80, 36, 'encoder f', ['shared weights'], kind='run', size=6)
    s.box(230, 128, 80, 36, 'encoder f', ['same network'], kind='run', size=6)
    s.line(200, 58, 230, 58, C['teal'], 1.1, arrow='t'); s.line(200, 146, 230, 146, C['teal'], 1.1, arrow='t')
    s.box(340, 40, 64, 36, 'projector', ['small MLP'], kind='idle', size=6)
    s.box(340, 128, 64, 36, 'projector', ['small MLP'], kind='idle', size=6)
    s.line(310, 58, 340, 58, C['teal'], 1.1, arrow='t'); s.line(310, 146, 340, 146, C['teal'], 1.1, arrow='t')
    # embedding sphere
    cx, cy, r = 500, 102, 62
    s.circle(cx, cy, r, fill='#f7f8fa', stroke=C['line'])
    s.line(404, 58, cx - 18, cy - 14, C['teal'], 1, arrow='t'); s.line(404, 146, cx - 14, cy + 4, C['teal'], 1, arrow='t')
    s.circle(cx - 16, cy - 12, 4, fill=C['teal'], stroke=C['teal_d']); s.circle(cx - 12, cy + 4, 4, fill=C['teal'], stroke=C['teal_d'])
    s.path(f'M{cx-14},{cy-8} L{cx-12},{cy}', C['green_d'], 1.4)
    for (dx, dy) in ((34, -36), (40, 20), (-6, 46), (-44, 30), (16, -50)):
        s.circle(cx + dx, cy + dy, 3.4, fill=C['grey_bg'], stroke=C['muted'])
        s.line(cx - 10, cy - 4, cx + dx * 0.8, cy + dy * 0.8, C['red'], 0.7, dash='2 2')
    s.text(cx + 2, cy + r + 14, 'positive pair pulled together, other images in the batch pushed apart', size=6, fill=C['muted'])
    s.text(cx, cy - r - 6, 'embedding space (unit sphere)', size=6.2, fill=C['muted'])
    s.text(160, 196, 'loss: InfoNCE over the batch; at chance it equals log(2N − 1), e.g. 9.0 for N = 4096 images', size=6.2, fill=C['ink'])
    return s.render()


@fig('ssl-distill')
def _():
    s = Svg(600, 210, 'f43b', 'Self-distillation (DINO): a student must match a slowly moving teacher on different crops; no negatives')
    s.box(20, 80, 70, 44, 'image', ['unlabelled'], kind='idle', size=6.2)
    s.box(120, 34, 92, 40, 'global crops', ['2 large views'], kind='work', size=6)
    s.box(120, 130, 92, 40, 'all crops', ['2 global + several local'], kind='work', size=6)
    s.line(90, 95, 120, 54, C['muted'], 1, arrow='a'); s.line(90, 110, 120, 150, C['muted'], 1, arrow='a')
    s.box(246, 34, 100, 40, 'teacher', ['EMA of student weights'], kind='wait', size=6)
    s.box(246, 130, 100, 40, 'student', ['trained by gradients'], kind='run', size=6)
    s.line(212, 54, 246, 54, C['amber'], 1.1, arrow='a'); s.line(212, 150, 246, 150, C['teal'], 1.1, arrow='t')
    s.path('M296,130 L296,74', C['amber'], 1, arrow='a', dash='3 2')
    s.text(300, 104, 'weights copied slowly', size=6, anchor='start', fill=C['amber_d'])
    s.text(300, 113, '(momentum 0.996 → 1)', size=6, anchor='start', fill=C['amber_d'])
    s.box(380, 34, 100, 40, 'centre + sharpen', ['softmax, low temperature'], kind='idle', size=6)
    s.box(380, 130, 100, 40, 'softmax', ['K-dimensional output'], kind='idle', size=6)
    s.line(346, 54, 380, 54, C['amber'], 1.1, arrow='a'); s.line(346, 150, 380, 150, C['teal'], 1.1, arrow='t')
    s.box(508, 82, 76, 44, 'cross-entropy', ['student ≈ teacher'], kind='ok', size=6)
    s.line(480, 54, 520, 82, C['muted'], 1, arrow='a'); s.line(480, 150, 520, 126, C['muted'], 1, arrow='a')
    s.text(300, 198, 'centring stops one output from winning, sharpening stops the uniform answer: together they prevent collapse', size=6.2)
    return s.render()


@fig('ssl-mae')
def _():
    s = Svg(600, 210, 'f43c', 'Masked autoencoder: 75 percent of patches are hidden, the encoder sees only the visible quarter, a light decoder reconstructs the pixels')
    rng = np.random.default_rng(3)
    mask = np.zeros(36, bool); mask[rng.choice(36, 27, replace=False)] = True
    x0, y0, c = 20, 46, 18
    for k in range(36):
        i, j = divmod(k, 6)
        s.rect(x0 + j * c, y0 + i * c, c - 2, c - 2, fill=C['grey_bg'] if mask[k] else C['teal_bg'],
               stroke=C['line'] if mask[k] else C['teal'], sw=0.7, rx=1)
    s.text(x0 + 3 * c, y0 - 8, 'image as 6 × 6 patches, 27 of 36 masked', size=6.2, fill=C['muted'])
    s.line(132, 100, 160, 100, C['teal'], 1.1, arrow='t')
    vis = [k for k in range(36) if not mask[k]]
    for n, k in enumerate(vis):
        s.rect(166 + n * 13, 92, 11, 16, fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=1)
    s.text(166 + len(vis) * 13 / 2, 84, 'only the 9 visible tokens', size=6.2, fill=C['muted'])
    s.box(166, 122, 118, 40, 'ViT encoder', ['large; runs on 25 % of tokens'], kind='run', size=6)
    s.line(225, 108, 225, 122, C['teal'], 1, arrow='t')
    s.line(284, 142, 312, 142, C['teal'], 1.1, arrow='t')
    s.box(312, 122, 112, 40, 'light decoder', ['+ mask tokens, all 36'], kind='idle', size=6)
    s.line(424, 142, 452, 142, C['muted'], 1.1, arrow='a')
    x1 = 456
    for k in range(36):
        i, j = divmod(k, 6)
        s.rect(x1 + j * c * 0.7, 100 + i * c * 0.7, c * 0.7 - 1.5, c * 0.7 - 1.5, fill=C['amber_bg'] if mask[k] else C['teal_bg'],
               stroke=C['amber'] if mask[k] else C['teal'], sw=0.6, rx=1)
    s.text(x1 + 2.1 * c, 92, 'reconstructed pixels', size=6.2, fill=C['muted'])
    s.text(x1 + 2.1 * c, 190, 'loss only on masked patches', size=6, fill=C['amber_d'])
    s.text(225, 186, 'after pretraining the decoder is thrown away;', size=6.2)
    s.text(225, 196, 'the encoder is fine-tuned on the real task', size=6.2)
    return s.render()


# ---------------------------------------------------------------- Figure 5.6: NMS vs Soft-NMS (interactive)
FIGS['softnms'] = dyn(600, 240, 'f56', 'Crowded scene with three people and seven candidate boxes; the plot shows which boxes survive greedy NMS or Soft-NMS and their final scores', 'sn-dyn')


# ---------------------------------------------------------------- Figure 10.3: keypoint paradigms
@fig('kp-paradigms')
def _():
    s = Svg(600, 228, 'f103', 'Three ways to detect keypoints of several people: top-down, bottom-up and one-stage')
    rows = [('Top-down', 20, [('person detector', 'boxes', 'work'), ('crop + resize', '256 × 192 each', 'idle'),
                              ('pose network', 'HRNet, ViTPose', 'run'), ('decode heatmaps', 'per person', 'idle')],
             'cost grows with the number of people; best accuracy per person'),
            ('Bottom-up', 92, [('one network', 'whole image', 'run'), ('all keypoints', 'heatmaps', 'idle'),
                               ('grouping cues', 'PAFs or embeddings', 'work'), ('assemble people', 'graph matching', 'wait')],
             'constant network cost; grouping fails in dense crowds'),
            ('One-stage', 164, [('detector', 'YOLO-style head', 'run'), ('box + K points', 'per anchor point', 'idle'),
                                ('NMS on boxes', 'points ride along', 'work'), ('people', 'already grouped', 'ok')],
             'one pass, embedded-friendly; coarser points')]
    for name, y, steps, note in rows:
        s.text(14, y + 22, name, size=7.2, weight=600, anchor='start')
        for k, (t, sub, kind) in enumerate(steps):
            x = 90 + k * 110
            s.box(x, y, 96, 38, t, [sub], kind=kind, size=6)
            if k:
                s.line(x - 14, y + 19, x, y + 19, C['muted'], 1, arrow='a')
        s.text(90, y + 52, note, size=6.2, anchor='start', fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- Figures 15.3 and 15.4 from the toy CNN
D = np.load(HERE / 'experiments' / 'xai_adv.npz')


@fig('gradcam')
def _():
    s = Svg(600, 262, 'f153', 'Grad-CAM maps of two toy CNNs on the same images: the model trained with a shortcut looks at the corner square, not at the bar')
    W = 96
    cols = [('input', None), ('clean model', 'clean'), ('shortcut model', 'short')]
    rows = [('v_cue', ['vertical bar', '+ corner square', '(test image)']), ('h_cue', ['horizontal bar', '+ corner square', '(test image)'])]
    for j, (title, _) in enumerate(cols):
        s.text(150 + j * 140 + W / 2, 24, title, size=7, weight=600)
    for i, (key, lab) in enumerate(rows):
        y = 34 + i * 110
        s.lines(16, y + 40, lab, size=6.6, anchor='start')
        x = D['x_' + key]
        image(s, 150, y, gray(x), W)
        for j, net in ((1, 'clean'), (2, 'short')):
            image(s, 150 + j * 140, y, heat(x, D[f'cam_{key}_{net}']), W)
            p = float(D[f'p_{key}_{net}'])
            s.text(150 + j * 140 + W / 2, y + W + 10, f'P(vertical) = {p:.2f}', size=6.4,
                   fill=C['red'] if (key == 'h_cue' and p > 0.5) else C['ink'])
    return s.render()


@fig('fgsm')
def _():
    s = Svg(600, 230, 'f154', 'An FGSM perturbation of 8/255 per pixel flips the toy CNN; the same size of random noise does nothing')
    W = 92
    x, xa, d = D['adv_x'], D['adv_xa'], D['adv_d']
    image(s, 14, 40, gray(x), W)
    dd = 0.5 + d / (2 * np.abs(d).max())
    image(s, 126, 40, gray(dd), W)
    image(s, 238, 40, gray(xa), W)
    s.text(14 + W / 2, 30, 'clean', size=7, weight=600)
    s.text(126 + W / 2, 30, 'perturbation (amplified)', size=7, weight=600)
    s.text(238 + W / 2, 30, 'adversarial', size=7, weight=600)
    s.text(116, 90, '+', size=12, fill=C['muted']); s.text(230, 90, '=', size=12, fill=C['muted'])
    s.text(14 + W / 2, 146, f'P(vertical) = {float(D["adv_p0"]):.2f}', size=6.4)
    s.text(238 + W / 2, 146, f'P(vertical) = {float(D["adv_p1"]):.2f}', size=6.4, fill=C['red'])
    s.text(126 + W / 2, 146, 'each pixel ±8/255', size=6.4, fill=C['muted'])
    s.lines(14, 172, ['The change is the sign of the input gradient, scaled to 8/255 (3 % of the', 'grey range). White = pixel made brighter, black = darker.'], size=6.2, anchor='start', fill=C['muted'])
    # accuracy vs eps chart (numbers from experiments/xai_adv_output.txt)
    eps = [0, 2, 4, 8, 16]
    series = [('FGSM', [1, 0.893, 0.469, 0.013, 0.0], C['red'], None),
              ('PGD-10', [1, None, 0.439, 0.002, None], C['violet'], '2 2'),
              ('random ±ε', [1, 1.0, 1.0, 0.998, 0.994], C['muted'], '4 2'),
              ('adv.-trained, PGD-10', [None, None, None, 0.845, None], C['teal'], None)]
    X0, Y0, Wc, Hc = 392, 40, 180, 120
    X = lambda e: X0 + Wc * e / 16
    Y = lambda a: Y0 + Hc * (1 - a)
    s.rect(X0, Y0, Wc, Hc, fill='#fbfcfd', stroke=C['line'], sw=0.7, rx=0)
    for a in (0, 0.5, 1):
        s.text(X0 - 4, Y(a) + 2, f'{a:.1f}', size=5.8, anchor='end', fill=C['muted'])
    for e in eps:
        s.text(X(e), Y0 + Hc + 10, f'{e}', size=5.8, fill=C['muted'])
    s.text(X0 + Wc / 2, Y0 + Hc + 20, 'ε in 1/255 per pixel', size=6, fill=C['muted'])
    s.text(X0 + Wc / 2, Y0 - 8, 'accuracy on correctly classified test images', size=6.2, fill=C['muted'])
    for k, (name, ys, col, dash) in enumerate(series):
        pts = [(X(e), Y(a)) for e, a in zip(eps, ys) if a is not None]
        if len(pts) > 1:
            s.path('M' + ' L'.join(f'{px:.1f},{py:.1f}' for px, py in pts), col, 1.3, dash=dash)
        for px, py in pts:
            s.circle(px, py, 2, fill=col, stroke=col)
        s.line(X0 + 4, Y0 + Hc + 34 + k * 9, X0 + 18, Y0 + Hc + 34 + k * 9, col, 1.3, dash=dash)
        s.text(X0 + 22, Y0 + Hc + 36 + k * 9, name, size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2026-11-14: real-image figures and redraws
import importlib.util as _ilu  # noqa: E402
_sp = _ilu.spec_from_file_location('dlv_figs_real', HERE / 'figs_real.py')
_m = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_m)
FIGS.update(_m.FIGS)
