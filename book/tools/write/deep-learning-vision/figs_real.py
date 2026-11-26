"""Real-image and architecture-redraw figures added 2026-11-14 (IMAGE_PLAN step for deep-learning-vision).
Loaded by figs.py (FIGS.update), filled into inserts-src/09..14-*.html by make_inserts.py.
Raster parts live in book/img/deep-learning-vision/ (made by experiments/real_images.py); the SVGs reference
them with <image href="../img/deep-learning-vision/...">. Credits: book/img/CREDITS.json."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from svglib import Svg, C  # noqa: E402

FIGS = {}
IMG = '../img/deep-learning-vision/'
NUM = HERE / 'experiments' / 'real_images.json'      # numbers measured by experiments/real_images.py


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def nums():
    return json.loads(NUM.read_text()) if NUM.exists() else {}


def img(s, x, y, w, h, name, border=True):
    s.raw(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{IMG}{name}" preserveAspectRatio="none"/>')
    if border:
        s.rect(x, y, w, h, fill='none', stroke=C['line'], sw=0.8, rx=0)


# ---------------------------------------------------------------- Figure 2.2b: Distill feature visualisation
@fig('distill-hierarchy')
def _():
    s = Svg(640, 306, 'f22b', 'Feature visualisation of GoogLeNet: images optimised to excite single channels, from edges in the first layer to object parts and objects in late layers')
    tile, gap, x0, y0 = 116, 10, 12, 34
    labels = [('Edges', 'conv2d0'), ('Textures', 'mixed3a'), ('Patterns', 'mixed4a'), ('Parts', 'mixed4b, 4c'), ('Objects', 'mixed4d, 4e')]
    img(s, x0, y0, 5 * tile + 4 * gap, 2 * tile + gap, 'distill-feature-vis.jpg', border=False)
    s.line(x0, 18, x0 + 5 * tile + 4 * gap, 18, C['amber'], 1.2, arrow='m')
    s.text(x0, 12, 'early layer', size=6.4, anchor='start', fill=C['amber_d'])
    s.text(x0 + 5 * tile + 4 * gap - 8, 12, 'late layer', size=6.4, anchor='end', fill=C['amber_d'])
    s.text(x0 + (5 * tile + 4 * gap) / 2, 12, 'deeper = larger receptive field, more abstract feature', size=6.4, fill=C['amber_d'])
    for k, (a, b) in enumerate(labels):
        cx = x0 + k * (tile + gap) + tile / 2
        s.text(cx, y0 + 2 * tile + gap + 14, a, size=7.2, weight=700)
        s.text(cx, y0 + 2 * tile + gap + 24, b, size=6, fill=C['muted'], mono=True)
    return s.render()


# ---------------------------------------------------------------- Figure 2.3b: ResNet-50 bottleneck + stages
@fig('resnet50')
def _():
    s = Svg(660, 284, 'f23b', 'ResNet-50: the bottleneck block and the four stages with their tensor shapes for a 224 by 224 input')
    # --- left: bottleneck block, box width proportional to channels
    cx = 96
    s.text(cx, 16, 'Bottleneck block (1 of the 16)', size=7.2, weight=700)
    s.text(cx, 32, 'in: 56 × 56 × 256', size=6.4, fill=C['muted'], mono=True)
    s.line(cx, 36, cx, 48, C['muted'], 1, arrow='a')
    rows = [(48, 70, '1×1 conv, 64', 'run'), (88, 70, '3×3 conv, 64', 'work'), (128, 130, '1×1 conv, 256', 'run')]
    for y, w, t, kind in rows:
        s.box(cx - w / 2, y, w, 26, t, [], kind=kind, size=6.4, tsize=6.8)
    s.text(cx - 40, 64, '256 → 64', size=5.6, anchor='end', fill=C['muted'])
    s.text(cx - 40, 104, 'spatial mixing', size=5.6, anchor='end', fill=C['muted'])
    s.text(cx - 40, 113, 'at only 64 ch', size=5.6, anchor='end', fill=C['muted'])
    s.line(cx, 74, cx, 88, C['muted'], 1, arrow='a'); s.line(cx, 114, cx, 128, C['muted'], 1, arrow='a')
    s.text(cx + 6, 84, 'BN, ReLU', size=5.6, anchor='start', fill=C['muted'])
    s.text(cx + 6, 124, 'BN, ReLU', size=5.6, anchor='start', fill=C['muted'])
    s.text(cx + 6, 163, 'BN', size=5.6, anchor='start', fill=C['muted'])
    s.line(cx, 154, cx, 166, C['muted'], 1, arrow='a')
    s.circle(cx, 174, 8, fill=C['amber_bg'], stroke=C['amber'], sw=1.1)
    s.text(cx, 177.5, '+', size=10, weight=700, fill=C['amber_d'])
    s.path(f'M{cx},40 L{cx + 82},40 L{cx + 82},174 L{cx + 10},174', C['amber'], 1.2, arrow='m')
    s.text(cx + 86, 100, 'identity', size=6, anchor='start', fill=C['amber_d'])
    s.text(cx + 86, 109, 'skip', size=6, anchor='start', fill=C['amber_d'])
    s.line(cx, 182, cx, 194, C['muted'], 1, arrow='a')
    s.text(cx, 204, 'ReLU → out: 56 × 56 × 256', size=6.4, fill=C['muted'], mono=True)
    s.lines(12, 226, ['Weights: 256·64 + 9·64·64 + 64·256 ≈ 70 k,',
                      'two plain 3×3 convs at 256 ch would need 1.18 M.',
                      'First block of a stage: stride 2 and a 1×1',
                      'projection conv on the skip, since the shape changes.'], size=6, anchor='start', fill=C['ink'])
    # --- right: stages, box height ~ spatial size
    s.line(212, 10, 212, 276, C['line'], 0.8, dash='3 3')
    s.text(440, 16, 'ResNet-50 for a 224 × 224 image: 4 stages, 3 + 4 + 6 + 3 = 16 blocks', size=7.2, weight=700)
    items = [('image', '224×224×3', 112, 'idle', '', ''),
             ('stem', '56×56×64', 56, 'work', '7×7 conv /2', 'max pool /2'),
             ('conv2_x', '56×56×256', 56, 'run', '3 blocks', '/4 · C2'),
             ('conv3_x', '28×28×512', 28, 'run', '4 blocks', '/8 · C3'),
             ('conv4_x', '14×14×1024', 14, 'run', '6 blocks', '/16 · C4'),
             ('conv5_x', '7×7×2048', 7, 'run', '3 blocks', '/32 · C5'),
             ('head', '1000 classes', 4, 'idle', 'avg pool', 'fc 1000')]
    x, base = 224, 140
    xs = []
    for k, (name, shape, sz, kind, l1, l2) in enumerate(items):
        w = 50
        h = max(12, sz * 0.9)
        s.box(x, base - h / 2, w, h, None, [], kind=kind)
        s.text(x + w / 2, base - h / 2 - 6 if h > 14 else base - 12, name, size=6.6, weight=700, fill=C['ink'])
        s.text(x + w / 2, base + max(h / 2, 8) + 11, shape, size=5.6, fill=C['muted'], mono=True)
        if l1:
            s.text(x + w / 2, base + max(h / 2, 8) + 21, l1, size=5.8, fill=C['ink'])
        if l2:
            s.text(x + w / 2, base + max(h / 2, 8) + 30, l2, size=5.8, fill=C['teal_d'] if '/' in l2 and 'C' in l2 else C['ink'])
        xs.append(x + w / 2)
        if k:
            s.line(x - 12, base, x - 2, base, C['muted'], 1, arrow='a')
        x += w + 14
    for k in (2, 3, 4, 5):
        s.line(xs[k], 204, xs[k], 222, C['teal'], 1, arrow='t')
    s.text((xs[2] + xs[5]) / 2, 234, 'C2 … C5 feed the FPN and the task heads (Section 2.5), the strides of Figure 2.2', size=6.2, fill=C['teal_d'])
    s.lines(224, 258, ['50 weight layers = 1 stem conv + 16 blocks × 3 convs + 1 fc.  25.6 M parameters, 3.8 billion multiply-adds per image.',
                       'Each stage halves the resolution and doubles the channels, so every block costs about the same: 0.22 billion multiply-adds.'], size=6.1, anchor='start', fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- Figure 2.2c: a real ResNet-50 on a road frame
@fig('resnet-real')
def _():
    s = Svg(660, 344, 'f22c', 'A trained ResNet-50 on a road frame: the 64 first-layer filters and two feature maps from each of the four stages')
    s.text(12, 14, 'input (640 × 248 px)', size=6.8, weight=700, anchor='start')
    img(s, 12, 20, 300, 116, 'road-resnet-input.jpg')
    s.line(320, 78, 352, 78, C['muted'], 1, arrow='a')
    s.text(362, 14, 'conv1: 64 filters, 7 × 7 × 3, stride 2', size=6.8, weight=700, anchor='start')
    img(s, 362, 20, 116, 116, 'road-resnet-filters.jpg', border=False)
    s.lines(490, 34, ['Learned, not designed:', 'oriented edges at many', 'angles, colour blobs and', 'colour-opponent pairs.',
                      'Classic image processing', 'used hand-made Gabor', 'filters of the same kind.'], size=6.2, anchor='start', fill=C['ink'])
    W, gap = 636 / 4 - 6, 8
    y0 = 172
    stages = [('conv2_x  /4', '62 × 160 × 256'), ('conv3_x  /8', '31 × 80 × 512'), ('conv4_x  /16', '16 × 40 × 1024'), ('conv5_x  /32', '8 × 20 × 2048')]
    s.text(12, 156, 'two channels from the output of each stage (bright = strong activation), drawn over the dimmed input',
           size=6.6, weight=700, anchor='start')
    img(s, 12, y0, 636, 636 * 256 / 1304, 'road-resnet-stages.jpg', border=False)
    for k, (a, b) in enumerate(stages):
        cx = 12 + k * (636 + 0) / 4 + 636 / 8
        s.text(cx, y0 + 636 * 256 / 1304 + 14, a, size=6.8, weight=700, fill=C['teal_d'])
        s.text(cx, y0 + 636 * 256 / 1304 + 24, b, size=6, fill=C['muted'], mono=True)
    s.text(330, 338, 'Early maps follow edges and lines pixel-accurately; late maps are coarse cells that fire on whole cars or the signal head.',
           size=6.3, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- Figure 4.1b: ViT on a real image
@fig('vit-real')
def _():
    N = nums()
    order = N.get('vit_token_order', list(range(12)))
    pe = N.get('vit_posemb', {})
    s = Svg(660, 330, 'f41b', 'A real 224 by 224 image cut into 196 patches of 16 by 16 pixels, some of the resulting tokens, and the similarity of the learned position embeddings of ViT-B/16')
    s.text(12, 14, '① 224 × 224 image → 14 × 14 patches', size=6.8, weight=700, anchor='start')
    img(s, 12, 20, 196, 196, 'vit-patches.jpg')
    s.text(226, 14, '② each patch becomes one token', size=6.8, weight=700, anchor='start')
    s.lines(226, 32, ['16 × 16 × 3 = 768 pixel values', '→ linear projection (one 16 × 16 conv,', '    stride 16, 768 filters) → 768-d vector',
                      '+ learned position embedding', '→ sequence: [CLS] + 196 tokens = 197 × 768',
                      '→ 12 transformer blocks, 12 heads each'], size=6.2, anchor='start', fill=C['ink'])
    s.lines(226, 126, ['Nothing in the transformer knows that', 'token 23 sits under token 9. The only', 'hint is the position embedding, and the',
                       'network has to learn the 2-D layout', 'from data (③).'], size=6.2, anchor='start', fill=C['muted'])
    s.text(436, 14, '③ position embeddings: learned 2-D layout', size=6.8, weight=700, anchor='start')
    img(s, 436, 20, 196, 196, 'vit-posemb.jpg', border=False)
    s.lines(436, 230, ['Tile (r, c): cosine similarity of patch (2r, 2c)\'s', 'embedding to all 196, shown ≥ 0.6. Each patch is',
                       f'closest to itself and its row and column neighbours', f'(neighbours {pe.get("neighbour_mean", 0):.2f} on average, far patches {pe.get("far_mean", 0):.2f}).'],
            size=6, anchor='start', fill=C['ink'])
    # token strip
    y = 270
    s.text(12, y - 8, 'some of the 196 tokens, in sequence order (index = 14 × row + column)', size=6.6, weight=700, anchor='start')
    w = 600
    img(s, 12, y, w, w * 64 / 834, 'vit-tokens.jpg', border=False)
    sc = w / 834
    for k, t in enumerate(order):
        s.text(12 + (k * 70 + 32) * sc, y + 64 * sc + 10, str(t), size=6, fill=C['muted'], mono=True)
    return s.render()


def boxes(s, x0, y0, sc, dets, label=True, minconf=0.0, size=5.6, labelmin=0.5, right=None):
    col = {'car': C['teal'], 'person': C['red'], 'traffic light': C['amber']}
    placed, labels = [], []
    for d in sorted(dets, key=lambda t: -t['conf']):
        if d['conf'] < minconf:
            continue
        b = d['box']; c = col.get(d['cls'], C['violet'])
        s.rect(x0 + b[0] * sc, y0 + b[1] * sc, (b[2] - b[0]) * sc, (b[3] - b[1]) * sc, fill='none', stroke=c, sw=1.1, rx=0)
        if not (label and d['conf'] >= labelmin):
            continue
        t = f"{d['cls'].replace('traffic light', 'light')} {d['conf']:.2f}"
        w, h = len(t) * size * 0.56 + 4, size + 3
        lx = x0 + b[0] * sc if right is None else min(x0 + b[0] * sc, right - w)
        for ly in (y0 + b[1] * sc - h, y0 + b[3] * sc, y0 + b[3] * sc + h, y0 + b[1] * sc - 2 * h):
            if not any(lx < px + pw and px < lx + w and ly < py + ph and py < ly + h for px, py, pw, ph in placed):
                break
        placed.append((lx, ly, w, h))
        labels.append((lx, ly, w, h, c, t))
    for lx, ly, w, h, c, t in labels:              # labels last, so no box line crosses them
        s.rect(lx, ly, w, h, fill=c, stroke=c, sw=0.5, rx=0)
        s.text(lx + 2, ly + h - 2.2, t, size=size, anchor='start', fill='#ffffff')


# ---------------------------------------------------------------- Figure 5.1b: the tasks on a real frame
@fig('tasks-real')
def _():
    N = nums()
    s = Svg(660, 186, 'f51b', 'Object detection, instance segmentation and relative depth computed for the same real road frame')
    W, H, gap = 208, 124.8, 10
    sc = W / 750
    heads = [('detection: class + box + score', 'YOLO11n-seg, all boxes ≥ 0.25, labels on ≥ 0.75'),
             ('instance segmentation: one mask per object', 'same network, mask branch'),
             ('monocular depth (relative): bright = near', 'Depth Anything V2 Small')]
    for k, name in enumerate(('road-crop.jpg', 'road-masks.jpg', 'road-depth.jpg')):
        x = 12 + k * (W + gap)
        s.text(x, 16, heads[k][0], size=6.6, weight=700, anchor='start')
        img(s, x, 24, W, H, name)
        s.text(x, 24 + H + 12, heads[k][1], size=6, anchor='start', fill=C['muted'])
        if k == 0:
            boxes(s, x, 24, sc, N.get('yolo_seg', []), size=5, labelmin=0.75, right=x + W)
    s.text(330, 180, 'One forward pass each, on a CPU. The far cars in the fog get low scores or no box at all; the depth map has no units.',
           size=6.2, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- Figure 8.1b: DETR queries on a real frame
@fig('detr-real')
def _():
    R = nums().get('rtdetr', {})
    q = R.get('queries', [])
    s = Svg(660, 252, 'f81b', 'The 300 object queries of RT-DETR on a real road frame: every query outputs a box, only a few are confident, and the confident ones do not duplicate each other')
    W = 318; H = W * 0.6; sc = W / 750
    s.text(12, 16, f'all {R.get("n", 300)} query outputs, before any threshold', size=6.8, weight=700, anchor='start')
    img(s, 12, 24, W, H, 'road-crop.jpg')
    for d in sorted(q, key=lambda t: t['conf']):
        b = d['box']
        c, sw, op = ((C['teal'], 1.1, 1) if d['conf'] >= 0.5 else (C['amber'], 0.7, 0.9) if d['conf'] >= 0.1 else ('#ffffff', 0.5, 0.45))
        s.raw(f'<rect x="{12 + b[0] * sc:.1f}" y="{24 + b[1] * sc:.1f}" width="{(b[2] - b[0]) * sc:.1f}" height="{(b[3] - b[1]) * sc:.1f}" '
              f'fill="none" stroke="{c}" stroke-width="{sw}" stroke-opacity="{op}"/>')
    x2 = 12 + W + 12
    s.text(x2, 16, 'score ≥ 0.5: the output, with no NMS step', size=6.8, weight=700, anchor='start')
    img(s, x2, 24, W, H, 'road-crop.jpg')
    boxes(s, x2, 24, sc, q, minconf=0.5, size=5, right=x2 + W)
    y = 24 + H + 14
    for k, (c, t) in enumerate([(C['teal'], f'{R.get("above_0.5", 0)} queries with score ≥ 0.5'),
                                (C['amber'], f'{R.get("between_0.1_0.5", 0)} between 0.1 and 0.5'),
                                (C['line'], f'{R.get("below_0.1", 0)} below 0.1: "no object"')]):
        s.rect(12 + k * 112, y - 6, 12, 7, fill='none', stroke=c, sw=1.2, rx=0)
        s.text(28 + k * 112, y, t, size=6.2, anchor='start')
    s.text(x2, y, f'Largest IoU between any two confident boxes: {R.get("max_iou_among_confident", 0):.2f}.', size=6.2, anchor='start')
    s.text(x2, y + 10, 'One-to-one matching in training taught the queries not to duplicate.', size=6.2, anchor='start', fill=C['muted'])
    return s.render()
