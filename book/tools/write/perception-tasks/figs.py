from pathlib import Path
import json, math
from svglib import Svg, C

HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments'
FIGS = {}
IMG = '../img/perception-tasks/'
IW, IH = 1164, 450                     # street.jpg: comma2k19 frame (MIT), see book/img/CREDITS.json
SC = 600 / IW
IHS = round(IH * SC, 1)                 # image height in the 600-wide figure


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


def arrow(s, x1, y1, x2, y2, col='t', sw=1.1, dash=None):
    cmap = {'t': C['teal'], 'm': C['muted'], 'r': C['red'], 'a': C['amber'], 'k': C['ink'], 'g': C['green']}
    s.line(x1, y1, x2, y2, cmap.get(col, col), sw, arrow=col if col in 'tmrakg' else 'm', dash=dash)


# ---------------------------------------------------------------- 1.1 task map
@fig('taskmap')
def _():
    s = Svg(600, 300, 'f11', 'Map of perception tasks: sensors on the left feed object, scene and road tasks in the '
            'middle, which feed prediction, planning and driver functions on the right; arrows show which tasks '
            'depend on others.')
    s.text(60, 14, 'Inputs', size=7.4, weight=600)
    s.text(300, 14, 'Perception tasks (this chapter)', size=7.4, weight=600)
    s.text(540, 14, 'Consumers', size=7.4, weight=600)
    ins = [('Cameras', 'colour, texture, text'), ('Lidar', 'metric 3D points'), ('Radar', 'range, Doppler'),
           ('Ego motion', 'IMU, odometry'), ('SD / HD map', 'prior, optional')]
    for i, (a, b) in enumerate(ins):
        s.box(10, 26 + i * 52, 100, 38, a, [b], kind='idle', size=6.2)
    groups = [('Objects', 26, ['2D / 3D detection (§2)', 'multi-object tracking (§3)'], 'run'),
              ('Pixels and space', 98, ['segmentation (§4)', 'depth (§7) · flow (§8)', 'occupancy, free space (§9)'], 'work'),
              ('Road and rules', 186, ['lanes, road topology (§5)', 'traffic lights, signs (§6)'], 'ok')]
    for t, y, rows, k in groups:
        h = 18 + 11 * len(rows) + 6
        s.box(170, y, 260, h, t, rows, kind=k, size=6.5, align='start')
    s.box(170, 256, 260, 34, 'Cross-cutting', ['temporal fusion · open vocabulary · robustness (§10, §12, §13)'],
          kind='idle', size=6.2)
    outs = [('Prediction', 'where objects go'), ('Planning', 'drivable path, rules'), ('ADAS functions', 'AEB, LKA, TSR, ACC'),
            ('Driver display', 'surround view, warnings'), ('Data engine', 'mining, auto-labels')]
    for i, (a, b) in enumerate(outs):
        s.box(490, 26 + i * 52, 100, 38, a, [b], kind='idle', size=6.2)
    for y in (45, 97, 149):
        arrow(s, 110, y, 168, y if y < 150 else 140, 'm', 0.8)
    arrow(s, 110, 201, 168, 205, 'm', 0.8)
    arrow(s, 110, 253, 168, 215, 'm', 0.8)
    for y in (45, 97, 149, 201, 253):
        arrow(s, 432, min(max(y, 40), 220) if y < 250 else 270, 488, y, 'm', 0.8)
    # dependencies
    s.path('M 420 120 C 455 110, 455 70, 420 62', C['amber'], 1.0, arrow='a', dash='3 2')
    s.text(452, 92, 'depth helps 3D', size=5.8, fill=C['amber_d'], anchor='start')
    s.path('M 300 70 L 300 68', C['amber'], 0.1)
    s.path('M 420 206 C 445 214, 445 222, 420 226', C['amber'], 1.0, arrow='a', dash='3 2')
    s.text(447, 235, 'lights need lanes', size=5.8, fill=C['amber_d'], anchor='start')
    return s.render()


FIGS['leaderboard'] = dyn(600, 190, 'f12', 'Distribution of the observed metric gap between two models on a finite '
                          'test set; the shaded area is the chance that the worse model ranks first.', 'lb-dyn')


# ---------------------------------------------------------------- 2.1 real-time DETR
@fig('rtdetr')
def _():
    s = Svg(600, 250, 'f21', 'Data flow of a real-time detection transformer: backbone, hybrid encoder, top-K query '
            'selection, decoder layers that refine box-edge distributions, and a set of boxes without NMS.')
    s.box(10, 40, 80, 70, 'Backbone', ['CNN (HGNetv2)', 'or ViT (DINOv2/v3)', '→ S3, S4, S5'], kind='idle', size=6)
    s.box(110, 30, 120, 90, 'Hybrid encoder', ['attention only on S5', '(1/32, few tokens:', 'cheap global context)',
                                                '+ CNN fusion of', 'S3–S5 (multi-scale)'], kind='run', size=6)
    s.box(250, 40, 90, 70, 'Query selection', ['score every encoder', 'token, keep top K', '(K = 300)'], kind='work', size=6)
    s.box(360, 30, 120, 90, 'Decoder × N layers', ['deformable cross-attn', 'to features; each layer', 'refines the boxes',
                                                    'of the previous one'], kind='run', size=6)
    s.box(500, 40, 90, 70, 'Set of boxes', ['one box per object', 'Hungarian-matched', 'in training, no NMS'], kind='ok', size=6)
    for x1, x2 in ((90, 108), (230, 248), (340, 358), (480, 498)):
        arrow(s, x1, 75, x2, 75, 't')
    # D-FINE inset
    s.rect(330, 140, 260, 100, fill=C['grey_bg'], stroke=C['line'])
    s.text(460, 153, 'D-FINE: each edge is a distribution, refined layer by layer', size=6.4, weight=600)
    bins = 15
    for li, (yb, mu, sd, col) in enumerate(((205, 9.2, 2.6, C['muted']), (232, 7.4, 1.0, C['teal']))):
        for i in range(bins):
            v = math.exp(-0.5 * ((i - mu) / sd) ** 2)
            s.rect(350 + i * 9, yb - 38 * v, 7, 38 * v, fill=col, stroke='none', rx=0.5)
    s.text(500, 180, 'layer 1: wide, offset', size=6, fill=C['muted'], anchor='start')
    s.text(500, 210, 'last layer: sharp', size=6, fill=C['teal_d'], anchor='start')
    s.text(500, 220, 'expected value = edge', size=6, fill=C['teal_d'], anchor='start')
    s.text(500, 230, 'offset (FDR)', size=6, fill=C['teal_d'], anchor='start')
    s.line(420, 120, 420, 138, C['muted'], 0.8, dash='2 2')
    # left: training notes
    s.rect(10, 140, 300, 100, fill=C['paper'], stroke=C['line'])
    s.lines(20, 156, ['What the 2023–2026 papers changed', '', 'RT-DETR (CVPR 2024): hybrid encoder → DETR at YOLO speed',
                      'D-FINE (ICLR 2025): boxes as refined distributions + self-distillation',
                      'DEIM (CVPR 2025): denser one-to-one matching → faster training',
                      'DEIMv2 (2025): DINOv3 features via a light adapter',
                      'RF-DETR (ICLR 2026): DINOv2 backbone + NAS per target device'],
            size=6.1, anchor='start')
    return s.render()


def boxes_svg(fid, label, bxs, color_of, note=None):
    col_of = color_of
    sc = SC
    s = Svg(600, IHS + 14, fid, label)
    s.raw(f'<image href="{IMG}street.jpg" x="0" y="0" width="600" height="{IHS}"/>')
    for b in bxs:
        name, conf, x0, y0, x1, y1 = b
        col = color_of(name)
        s.rect(x0 * sc, y0 * sc, (x1 - x0) * sc, (y1 - y0) * sc, fill='none', stroke=col, sw=1.1, rx=0.5)
    placed = []
    def free(r):
        return all(r[0] + r[2] < q[0] or q[0] + q[2] < r[0] or r[1] + r[3] < q[1] or q[1] + q[3] < r[1] for q in placed)
    for b in sorted(bxs, key=lambda b: -b[1]):
        name, conf, x0, y0, x1, y1 = b
        lab = f'{name} {conf:.2f}'
        tw = 5.6 * 0.56 * len(lab) + 4
        lx = min(x0 * sc, 600 - tw)
        for ly in (y0 * sc - 8, y1 * sc):
            r = (lx, ly, tw, 8)
            if ly >= 0 and ly + 8 <= IHS and free(r):
                placed.append(r)
                s.rect(lx, ly, tw, 8, fill=col_of(name), stroke='none', rx=0.5)
                s.text(lx + 2, ly + 6, lab, size=5.6, fill='#ffffff', anchor='start')
                break
    if note:
        s.rect(0, IHS, 600, 14, fill='#ffffff', stroke='none', rx=0)
        s.text(300, IHS + 10, note, size=6.2, fill=C['ink'])
    return s.render()


BX = json.loads((EXP / 'boxes.json').read_text())
COCO_COL = lambda n: {'car': C['teal'], 'person': C['amber'], 'truck': C['violet'], 'traffic light': C['green']}.get(n, C['red'])
FIGS['det-nms'] = boxes_svg('f22a', 'YOLO11n detections after NMS on the street image.', BX['yolo11n_iou0.7'], COCO_COL,
                            'YOLO11n, NMS at IoU 0.7: 13 boxes (score ≥ 0.25)')
FIGS['det-raw'] = boxes_svg('f22b', 'YOLO11n candidate boxes with NMS switched off: many overlapping duplicates.',
                            BX['yolo11n_iou0.999'], COCO_COL, 'Same network, NMS off: 57 boxes, most of them duplicates')
FIGS['det-rtdetr'] = boxes_svg('f22c', 'RT-DETR-L detections, no NMS, on the street image.', BX['rtdetr'], COCO_COL,
                               'RT-DETR-L, no NMS by design: 33 boxes, a few still overlapping (van as car and truck)')


# ---------------------------------------------------------------- 2.4 sparse query 3D
@fig('sparse3d')
def _():
    s = Svg(600, 240, 'f23', 'Sparse query-based 3D detection: each 3D query projects sample points into the camera '
            'images, gathers features, updates its box, and the best queries are carried to the next frame.')
    # BEV panel
    s.rect(10, 20, 190, 200, fill=C['grey_bg'], stroke=C['line'])
    s.text(105, 14, 'Ego frame, top view', size=6.6, weight=600)
    s.rect(97, 150, 16, 30, fill=C['navy_bg'], stroke=C['ink'], sw=0.8)
    s.text(105, 192, 'ego', size=5.8, fill=C['muted'])
    import random
    r = random.Random(3)
    for _ in range(26):
        s.circle(20 + r.random() * 170, 30 + r.random() * 110, 1.6, fill=C['line'], stroke='none')
    for (x, y, k) in ((70, 70, 'teal'), (150, 95, 'teal'), (120, 45, 'amber')):
        s.rect(x - 9, y - 5, 18, 10, fill='none', stroke=C[k], sw=1.1, rx=1)
        for dx, dy in ((-9, -5), (9, -5), (-9, 5), (9, 5), (0, 0)):
            s.circle(x + dx, y + dy, 1.4, fill=C[k], stroke='none')
    s.text(105, 210, 'grey: 900 learned query anchors · teal: anchors', size=5.6, fill=C['muted'])
    s.text(105, 217, 'with an object · amber: propagated from t−1', size=5.6, fill=C['muted'])
    # cameras
    for i in range(6):
        x = 230 + (i % 3) * 82; y = 24 + (i // 3) * 58
        s.rect(x, y, 76, 46, fill=C['paper'], stroke=C['line'])
        s.text(x + 38, y + 8, ['front-left', 'front', 'front-right', 'back-left', 'back', 'back-right'][i], size=5.6, fill=C['muted'])
    for (x, y) in ((262, 52), (270, 56), (348, 48), (352, 60), (342, 112)):
        s.circle(x, y, 1.6, fill=C['teal'], stroke='none')
    arrow(s, 160, 92, 228, 60, 't', 0.9)
    s.text(205, 66, 'project', size=5.8, fill=C['teal_d'])
    s.box(230, 150, 110, 70, 'Per query, per layer', ['project K points', 'sample image features', '(deformable, multi-view)',
                                                       'fuse → update box'], kind='run', size=5.9)
    s.box(355, 150, 110, 70, 'Temporal', ['keep top-K queries', 'warp by ego motion', '(+ their velocity)', 'feed into frame t+1'],
          kind='work', size=5.9)
    s.box(480, 150, 110, 70, 'Output', ['3D boxes, class,', 'velocity, track id', '(Sparse4D v3:', 'tracking for free)'],
          kind='ok', size=5.9)
    arrow(s, 340, 185, 353, 185, 't')
    arrow(s, 465, 185, 478, 185, 't')
    s.path('M 410 220 C 410 236, 228 236, 202 150', C['amber'], 1.0, arrow='a', dash='3 2')
    s.box(490, 24, 100, 104, 'Why sparse', ['cost ∝ queries,', 'not BEV cells', '', 'no dense BEV grid', 'to compute or store',
                                             '', 'range set by anchors', '(Far3D: 150 m)'], kind='idle', size=5.8)
    return s.render()


FIGS['track-int'] = dyn(600, 270, 'f31', 'Two trackers on the same detections over 60 frames; colours are track '
                        'identities, grey dots are low-score detections, the amber band is the occlusion.', 'tk-dyn')


# ---------------------------------------------------------------- 3.3 tracking paradigms
@fig('trackpar')
def _():
    s = Svg(600, 248, 'f32', 'Tracking-by-detection with a motion model and an assignment step, compared with '
            'query-based tracking where track queries carry identity through a transformer decoder.')
    s.text(10, 14, 'Tracking-by-detection (SORT, ByteTrack, OC-SORT, BoT-SORT)', size=6.8, weight=600, anchor='start')
    xs = [10, 128, 246, 364, 482]
    items = [('Detector', ['boxes + scores', 'per frame'], 'idle'), ('Predict', ['Kalman filter', 'constant velocity'], 'work'),
             ('Cost matrix', ['IoU, distance,', 'appearance (ReID)'], 'work'), ('Assign', ['Hungarian,', 'gated'], 'run'),
             ('Manage', ['birth after k hits,', 'death after max age'], 'ok')]
    for x, (t, rows, k) in zip(xs, items):
        s.box(x, 22, 108, 44, t, rows, kind=k, size=6)
    for x in xs[:-1]:
        arrow(s, x + 108, 44, x + 126, 44, 't')
    s.path('M 536 66 C 536 84, 182 84, 182 68', C['muted'], 0.9, arrow='m', dash='3 2')
    s.text(360, 90, 'tracks feed back as predictions; identity lives in the tracker, not in the network', size=6, fill=C['muted'])
    s.text(10, 116, 'Query-based end-to-end (MOTR, MOTRv2, MOTIP, MATR)', size=6.8, weight=600, anchor='start')
    s.box(10, 126, 108, 44, 'Frame t features', ['backbone + encoder'], kind='idle', size=6)
    s.box(10, 178, 108, 44, 'Queries', ['detect queries (new)', '+ track queries (t−1)'], kind='work', size=6)
    s.box(150, 140, 150, 64, 'Transformer decoder', ['each track query attends', 'to the frame and finds', 'its object again'], kind='run', size=6)
    s.box(330, 126, 120, 44, 'Track outputs', ['same query = same id'], kind='ok', size=6)
    s.box(330, 178, 120, 44, 'New objects', ['detect queries that', 'matched a new object'], kind='ok', size=6)
    s.box(475, 140, 115, 64, 'MOTIP twist', ['detector stays DETR;', 'an ID decoder predicts', 'an id label per box'], kind='idle', size=6)
    arrow(s, 118, 148, 148, 165, 't'); arrow(s, 118, 200, 148, 180, 't')
    arrow(s, 300, 160, 328, 148, 't'); arrow(s, 300, 180, 328, 198, 't')
    s.path('M 330 152 C 316 152, 318 234, 290 234 L 64 234 L 64 225', C['amber'], 1.0, arrow='a', dash='3 2')
    s.text(180, 244, 'surviving outputs become next frame’s track queries', size=6, fill=C['amber_d'])
    return s.render()


# ---------------------------------------------------------------- 4.2 SAM 2 / SAM 3
@fig('sam')
def _():
    s = Svg(600, 220, 'f41', 'SAM 2 processes video frame by frame: an image encoder, memory attention into a bank of '
            'past frames and prompts, a mask decoder and a memory encoder. SAM 3 adds a concept detector.')
    s.box(10, 70, 90, 50, 'Frame t', ['image encoder', '(Hiera), once'], kind='idle', size=6)
    s.box(120, 70, 110, 50, 'Memory attention', ['cross-attend to', 'the memory bank'], kind='run', size=6)
    s.box(250, 70, 100, 50, 'Mask decoder', ['+ prompts: click,', 'box or mask'], kind='run', size=6)
    s.box(370, 70, 100, 50, 'Memory encoder', ['mask + features', '→ memory'], kind='work', size=6)
    s.box(490, 70, 100, 50, 'Mask t', ['+ occlusion score', '+ object pointer'], kind='ok', size=6)
    for x1, x2 in ((100, 118), (230, 248), (350, 368)):
        arrow(s, x1, 95, x2, 95, 't')
    s.path('M 470 95 L 488 95', C['teal'], 1.1, arrow='t')
    s.box(160, 150, 260, 58, 'Memory bank (FIFO)', ['N recent frames + prompted frames (kept)', 'object pointers: one token per frame',
                                                     'this is what lets SAM 2 re-find an object after occlusion'], kind='wait', size=6)
    s.path('M 420 120 C 430 140, 420 160, 420 170', C['amber'], 1.0, arrow='a')
    s.path('M 160 179 C 140 170, 160 140, 170 122', C['amber'], 1.0, arrow='a')
    s.rect(10, 6, 580, 48, fill=C['grey_bg'], stroke=C['line'])
    s.lines(20, 20, ['SAM 3 (2025) on top: a text phrase or an image exemplar → a DETR-style detector on the same backbone finds every',
                     'instance of the concept; a presence head first decides whether the concept is in the image at all; the SAM 2-style',
                     'tracker then follows each instance. Segment-everything-of-a-kind, not one object per click.'],
            size=6.1, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 5.2 lane representations
@fig('lanerep')
def _():
    s = Svg(600, 200, 'f51', 'Four ways to represent lanes: per-pixel mask, row anchors, line anchors with offsets, '
            'and vectorized polylines in the ego frame.')
    titles = [('Segmentation mask', 'pixels → cluster → fit'), ('Row anchors (UFLD)', 'per row: which column?'),
              ('Line anchors (LaneATT, CLRNet)', 'prior line + offsets'), ('Vector polylines (MapTR)', 'ordered points, BEV')]
    for i, (t, sub) in enumerate(titles):
        x = 10 + i * 148
        s.rect(x, 20, 136, 150, fill=C['paper'], stroke=C['line'])
        s.text(x + 68, 13, t, size=6.4, weight=600)
        s.text(x + 68, 184, sub, size=6, fill=C['muted'])
        if i < 3:
            s.line(x, 70, x + 136, 70, C['line'], 0.6, dash='2 2')
            s.text(x + 132, 66, 'horizon', size=5.2, fill=C['muted'], anchor='end')
    # 0 mask
    for k, (bx, tx) in enumerate(((30, 66), (80, 74), (130, 82))):
        for yy in range(72, 168, 4):
            f = (yy - 70) / 98
            xx = 10 + tx + (bx - tx) * f
            s.rect(xx - 1.5 - 2 * f, yy, 3 + 4 * f, 3.6, fill=C['teal'], stroke='none', rx=0)
    # 1 row anchors
    x = 158
    for yy in range(80, 168, 10):
        s.line(x + 4, yy, x + 132, yy, C['line'], 0.5)
        f = (yy - 70) / 98
        for (bx, tx) in ((30, 66), (80, 74), (130, 82)):
            xx = x + tx + (bx - tx) * f
            s.rect(xx - 2, yy - 2, 4, 4, fill=C['amber'], stroke='none', rx=0)
    # 2 line anchors
    x = 306
    for (bx, tx) in ((10, 60), (40, 66), (70, 72), (100, 78), (128, 84)):
        s.line(x + bx, 168, x + tx, 72, C['line'], 0.6)
    for (bx, tx) in ((30, 66), (80, 74)):
        s.line(x + bx, 168, x + tx, 72, C['violet'], 1.4)
        s.line(x + bx + 10, 168, x + tx, 72, C['muted'], 0.5, dash='2 2')
    s.text(x + 68, 160, 'anchor → offsets per row', size=5.6, fill=C['violet'])
    # 3 vector BEV
    x = 454
    s.rect(x + 62, 150, 12, 16, fill=C['navy_bg'], stroke=C['ink'], sw=0.6)
    for pts, col in (([(40, 166), (42, 120), (46, 80), (52, 30)], C['teal']), ([(96, 166), (94, 120), (90, 80), (84, 30)], C['teal']),
                     ([(68, 100), (80, 90), (100, 84), (130, 82)], C['green'])):
        s.path('M ' + ' L '.join(f'{x + a} {b}' for a, b in pts), col, 1.3, arrow='g' if col == C['green'] else 't')
        for a, b in pts:
            s.circle(x + a, b, 1.6, fill=col, stroke='none')
    s.text(x + 68, 176 - 2, '', size=5)
    return s.render()


# ---------------------------------------------------------------- 5.4 lane graph
@fig('lanegraph')
def _():
    s = Svg(600, 230, 'f52', 'A lane graph at an intersection: lane centerlines are nodes, arrows are successor '
            'relations, and traffic elements are linked to the lanes they control.')
    s.rect(10, 10, 330, 210, fill=C['grey_bg'], stroke=C['line'])
    s.rect(140, 10, 70, 210, fill='#e9edf1', stroke='none', rx=0)
    s.rect(10, 90, 330, 60, fill='#e9edf1', stroke='none', rx=0)
    s.rect(166, 192, 10, 18, fill=C['navy_bg'], stroke=C['ink'], sw=0.7)
    s.text(196, 206, 'ego', size=5.8, fill=C['muted'])
    L = {'in1': ('M 160 218 L 160 152', C['teal']), 'in2': ('M 186 218 L 186 152', C['teal']),
         'st': ('M 186 150 L 186 92', C['ink']), 'lt': ('M 160 150 C 160 120, 140 110, 112 110', C['ink']),
         'rt': ('M 186 150 C 190 138, 200 132, 212 130', C['ink']),
         'o_st': ('M 186 90 L 186 14', C['muted']), 'o_lt': ('M 110 110 L 14 110', C['muted']), 'o_rt': ('M 214 130 L 336 130', C['muted'])}
    for k, (d, col) in L.items():
        s.path(d, col, 1.3, arrow='t' if col == C['teal'] else ('k' if col == C['ink'] else 'm'))
    for (x, y, lab) in ((152, 170, 'L1'), (194, 170, 'L2'), (194, 104, 'L4'), (128, 103, 'L3'), (212, 142, 'L5')):
        s.text(x, y, lab, size=6, weight=600, fill=C['ink'])
    for (x, y, lab, col) in ((150, 80, 'TL-A ←', C['red']), (196, 80, 'TL-B ↑', C['green']), (238, 166, 'sign: no right', C['amber_d'])):
        s.rect(x - 2, y - 7, len(lab) * 3.4 + 4, 9, fill='#ffffff', stroke=col, sw=0.8, rx=1)
        s.text(x, y, lab, size=5.8, fill=col, anchor='start')
    s.line(156, 82, 150, 112, C['red'], 0.8, dash='2 2')
    s.line(202, 82, 188, 112, C['green'], 0.8, dash='2 2')
    s.line(250, 168, 206, 136, C['amber'], 0.8, dash='2 2')
    s.box(355, 10, 235, 96, 'What the network outputs', ['lanes: 3D centerlines (or lane segments', '  with left/right boundaries, LaneSegNet)',
                                                          'lane–lane: successor matrix  L1→L3, L2→L4, L2→L5',
                                                          'lane–element: TL-A controls L3, TL-B L4,', '  sign restricts L5'],
          kind='idle', size=6, align='start')
    s.box(355, 116, 235, 104, 'OpenLane-V2 scores it as', ['DET_l  lane detection (Fréchet distance)', 'DET_t  traffic element detection',
                                                           'TOP_ll lane–lane topology', 'TOP_lt lane–element topology',
                                                           'OLS = mean of DET_l, DET_t and √TOP_ll,', '√TOP_lt (square roots lift the low', 'topology scores)'],
          kind='idle', size=6, align='start')
    return s.render()


# ---------------------------------------------------------------- 6.3 traffic light relevance
@fig('tlrel')
def _():
    s = Svg(600, 220, 'f61', 'A camera view of a wide intersection with several traffic lights; the relevant one is '
            'decided from lane assignment, arrows and position, not from the image alone.')
    s.rect(10, 10, 360, 200, fill='#eef2f6', stroke=C['line'])
    s.path('M 10 210 L 160 90 L 220 90 L 370 210 Z', C['line'], 0.6, fill='#dfe4ea')
    for (b, t) in ((70, 172), (130, 182), (190, 190), (250, 200), (310, 208)):
        pass
    for xb, xt in ((90, 173), (190, 190), (290, 207)):
        s.line(xb, 210, xt, 90, '#ffffff', 1.4, dash='6 5')
    s.text(140, 200, '←', size=11, fill='#ffffff'); s.text(240, 200, '↑', size=11, fill='#ffffff'); s.text(330, 200, '↑→', size=10, fill='#ffffff')
    s.rect(225, 165, 30, 40, fill=C['navy_bg'], stroke=C['ink'], sw=0.6)
    s.text(240, 160, 'ego lane', size=5.8, fill=C['ink'])
    for (x, y, st, lab) in ((120, 40, 'red', 'A: left-turn arrow'), (205, 32, 'green', 'B: straight, ego'), (290, 44, 'red', 'C: right'),
                            (60, 70, 'green', 'D: cross street'), (330, 76, 'red', 'E: tram')):
        s.rect(x - 5, y - 13, 10, 26, fill='#2b2f36', stroke='none', rx=2)
        cy = y - 7 if st == 'red' else y + 7
        s.circle(x, cy, 3.2, fill=C[st], stroke='none')
        s.text(x + 8, y + 2, lab, size=5.8, anchor='start', fill=C['ink'])
    s.box(385, 10, 205, 200, 'Cues for “which light is mine”', ['1 map: light ↔ lane links from an HD map', '   (needs localisation to the lane)',
                                                                 '2 geometry: light above/ahead of ego lane', '   (fails on wide or skewed junctions)',
                                                                 '3 pictograms: arrows on the light', '   matched to arrows on the road',
                                                                 '   (TLD-READY: 96% relevance on DTLD)',
                                                                 '4 learned topology: lane–element links', '   (OpenLane-V2 TOP_lt)',
                                                                 '5 behaviour of other traffic (weak cue)', '',
                                                                 'Output: state of the relevant light per', 'ego path, with confidence and history'],
          kind='idle', size=5.9, align='start')
    return s.render()


# ---------------------------------------------------------------- 7.1 scale ambiguity
@fig('scaleamb')
def _():
    s = Svg(600, 180, 'f71', 'Scale ambiguity: a small near object and a large far object produce the same image; '
            'with an unknown focal length, the same image also fits a near scene seen wide and a far scene seen narrow.')
    s.text(150, 14, 'Unknown scale', size=6.8, weight=600)
    s.circle(20, 100, 3, fill=C['ink'])
    s.line(20, 100, 280, 40, C['line'], 0.7); s.line(20, 100, 280, 140, C['line'], 0.7)
    s.line(50, 93, 50, 107, C['ink'], 2.0)
    s.text(50, 120, 'image', size=5.8, fill=C['muted'])
    s.rect(90, 84, 12, 32, fill=C['teal_bg'], stroke=C['teal'])
    s.text(96, 128, 'toy car, 4 m', size=5.8, fill=C['teal_d'])
    s.rect(220, 55, 30, 90, fill=C['amber_bg'], stroke=C['amber'])
    s.text(235, 158, 'real truck, 22 m', size=5.8, fill=C['amber_d'])
    s.text(150, 172, 'same pixels: size and distance only appear as a ratio', size=6, fill=C['muted'])
    s.text(450, 14, 'Unknown focal length', size=6.8, weight=600)
    for (fx, col, lab) in ((340, C['teal'], 'wide lens, near'), (370, C['amber'], 'long lens, far')):
        pass
    s.circle(320, 100, 3, fill=C['teal']); s.line(320, 100, 420, 60, C['teal'], 0.7); s.line(320, 100, 420, 140, C['teal'], 0.7)
    s.rect(410, 62, 10, 76, fill=C['teal_bg'], stroke=C['teal'])
    s.circle(330, 100, 3, fill=C['amber']); s.line(330, 100, 590, 70, C['amber'], 0.7); s.line(330, 100, 590, 130, C['amber'], 0.7)
    s.rect(580, 70, 10, 60, fill=C['amber_bg'], stroke=C['amber'])
    s.text(415, 152, 'wide lens, 2 m away', size=5.8, fill=C['teal_d'])
    s.text(560, 152, 'long lens, 8 m away', size=5.8, fill=C['amber_d'])
    s.text(450, 172, 'a metric-depth model must know or estimate the intrinsics', size=6, fill=C['muted'])
    return s.render()


def img_fig(fid, label, fn, note):
    s = Svg(600, IHS + 14, fid, label)
    s.raw(f'<image href="{IMG}{fn}" x="0" y="0" width="600" height="{IHS}"/>')
    s.rect(0, IHS, 600, 14, fill='#ffffff', stroke='none', rx=0)
    s.text(300, IHS + 10, note, size=6.2)
    return s.render()


FIGS['depth-img'] = img_fig('f72a', 'The input street image: a foggy intersection seen through the windscreen.', 'street.jpg', 'Input (1164 × 450)')
FIGS['depth-midas'] = img_fig('f72b', 'MiDaS v2.1 small relative inverse depth.', 'depth-midas.jpg',
                              'MiDaS v2.1 small: 33 ms on 4 CPU threads, a smooth ramp, no objects in the fog')
FIGS['depth-dav2'] = img_fig('f72c', 'Depth Anything V2 Small relative inverse depth.', 'depth-dav2.jpg',
                             'Depth Anything V2 Small: 437 ms on 4 CPU threads, poles, signals, cars and the pedestrian, sky at infinity')


# ---------------------------------------------------------------- 7.6 pitch sensitivity
@fig('pitch')
def _():
    s = Svg(600, 220, 'f73', 'Error of ground-plane distance from one camera at 1.5 m height when the assumed pitch is '
            'wrong by 0.25, 0.5 or 1 degree, for distances from 5 to 100 m.')
    x0, x1, y0, y1 = 60, 440, 20, 190
    X = lambda z: x0 + (z - 0) / 100 * (x1 - x0)
    Y = lambda e: y1 - (e + 60) / 120 * (y1 - y0)
    for e in (-60, -40, -20, 0, 20, 40, 60):
        s.line(x0, Y(e), x1, Y(e), C['line'] if e else C['muted'], 0.5 if e else 0.9)
        s.text(x0 - 4, Y(e) + 2, f'{e:+d}%' if e else '0', size=5.8, anchor='end', fill=C['muted'])
    for z in (0, 20, 40, 60, 80, 100):
        s.text(X(z), y1 + 10, f'{z} m', size=5.8, fill=C['muted'])
    s.text((x0 + x1) / 2, y1 + 22 - 2, 'true distance', size=6, fill=C['muted'])
    h = 1.5
    for d, col in ((0.25, C['teal']), (0.5, C['amber']), (1.0, C['red'])):
        for sign, dash in ((1, None), (-1, '4 2')):
            pts = []
            for i in range(0, 201):
                z = 5 + 95 * i / 200
                den = h / z + sign * math.tan(math.radians(d))
                if den <= 0:
                    break
                e = 100 * ((h / den) / z - 1)
                if e > 60:
                    pts.append((X(z), Y(60)))
                    break
                pts.append((X(z), Y(e)))
            s.path('M ' + ' L '.join(f'{a:.1f} {b:.1f}' for a, b in pts), col, 1.4, dash=dash)
    s.box(455, 20, 135, 170, 'Read it like this', ['h = 1.5 m, flat road', 'Z = h / tan(angle below', 'horizon)', '',
                                                   'solid: camera pitched', 'down more than assumed', '→ distance too short',
                                                   'dashed: pitched up', '→ too long, diverges', '', 'teal 0.25° · amber 0.5°',
                                                   'red 1° (a braking dip)', '', 'at 50 m, 0.5° → −23%'],
          kind='idle', size=6, align='start')
    return s.render()


# ---------------------------------------------------------------- 8.1 optical flow
@fig('flow')
def _():
    s = Svg(600, 200, 'f81', 'RAFT computes an all-pairs correlation volume once and refines the flow iteratively '
            'with a recurrent unit; WAFT replaces the correlation lookup by warping high-resolution features.')
    s.box(10, 30, 90, 60, 'Frames t, t+1', ['shared encoder', '→ 1/8 features'], kind='idle', size=6)
    s.box(120, 20, 130, 80, 'All-pairs correlation', ['every pixel of t × every', 'pixel of t+1 (4D volume),', 'pooled into a pyramid',
                                                       'memory ∝ (HW)²'], kind='work', size=6)
    s.box(270, 20, 130, 80, 'Iterative update', ['look up correlation around', 'current flow estimate', 'recurrent unit (GRU)',
                                                  'predicts Δflow, × 12–32'], kind='run', size=6)
    s.box(420, 30, 80, 60, 'Flow', ['upsample', '1/8 → full'], kind='ok', size=6)
    for x1, x2 in ((100, 118), (250, 268), (400, 418)):
        arrow(s, x1, 60, x2, 60, 't')
    s.path('M 335 100 C 335 118, 300 118, 300 102', C['amber'], 1.0, arrow='a')
    s.text(318, 124, 'loop', size=5.8, fill=C['amber_d'])
    s.rect(10, 140, 580, 52, fill=C['grey_bg'], stroke=C['line'])
    s.lines(20, 154, ['Successors keep the iterative idea and change the lookup: SEA-RAFT (ECCV 2024) simplifies training and predicts a',
                      'mixture-of-Laplace uncertainty; WAFT (2025) drops the cost volume and warps high-resolution features with the current',
                      'flow (less memory, higher resolution); FlowIt (2026) adds global matching with optimal transport for large motion.'],
            size=6.1, anchor='start')
    s.box(515, 20, 75, 80, 'Read out', ['EPE: mean', 'endpoint error', 'Fl-all: % px', 'wrong (KITTI)'], kind='idle', size=5.8)
    return s.render()


# ---------------------------------------------------------------- 9.1 RayIoU
@fig('rayiou')
def _():
    s = Svg(600, 200, 'f91', 'Why voxel mIoU can reward thick surfaces: two predictions along one camera ray; voxel IoU '
            'inside the visibility mask barely penalises the thick one, ray-based IoU checks the first hit depth.')
    s.circle(20, 60, 3, fill=C['ink'])
    s.text(20, 48, 'camera', size=5.8, fill=C['muted'])
    for row, (y, lab, occ) in enumerate(((40, 'ground truth', [12]), (90, 'A: thin, 1 voxel late', [13]), (140, 'B: thick surface', [9, 10, 11, 12, 13, 14]))):
        s.text(40, y + 4, lab, size=6.2, anchor='start', weight=600)
        for i in range(20):
            x = 140 + i * 20
            vis = i <= 12
            fill = C['teal_bg'] if i in occ else (C['paper'] if vis else C['grey_bg'])
            stroke = C['teal'] if i in occ else C['line']
            s.rect(x, y - 6, 18, 14, fill=fill, stroke=stroke, sw=0.8, rx=1)
        s.line(25, 60, 138, y, C['line'], 0.5, dash='2 2')
    s.text(400, 24, 'grey: behind the true surface, outside the visibility mask', size=5.8, fill=C['muted'], anchor='start')
    s.lines(40, 168, ['Voxel IoU (masked): A misses voxel 12 and adds 13 → IoU 0; B covers 12 plus voxels 9–11 in front → IoU 0.25,',
                      'even though its first hit is 3 voxels (≈ 1.2 m at 0.4 m voxels) too close. Ray IoU: A’s first hit is 1 voxel late',
                      '(counts as correct at a 1 m threshold); B’s first hit is wrong at 1 m. Thick predictions stop paying off.'],
            size=6.1, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 10.2 YOLOE prompts
def yoloe(key, note):
    d = BX[key]
    pal = [C['teal'], C['amber'], C['violet'], C['red'], C['green'], C['ink'], C['muted']]
    col = lambda n: pal[d['prompts'].index(n) % len(pal)] if n in d['prompts'] else C['red']
    return boxes_svg('f101' + key[-1], 'YOLOE text-prompted detections: ' + ', '.join(d['prompts']), d['boxes'], col, note)


FIGS['yoloe-a'] = yoloe('yoloe_a', 'prompts: car, person, traffic light, street lamp, street sign, tree, house → no lamp, tree or house')
FIGS['yoloe-b'] = yoloe('yoloe_b', 'prompts: vehicle, pedestrian, traffic signal, lamp post, road sign, SUV, crosswalk → “pedestrian” finds nobody')


# ---------------------------------------------------------------- 11.1 neural reconstruction
@fig('recon')
def _():
    s = Svg(600, 210, 'f111', 'Neural reconstruction of a drive: logs are turned into a scene of static Gaussians, '
            'dynamic actors, sky and per-camera appearance, which is rendered from new viewpoints for simulation and data.')
    s.box(10, 30, 100, 90, 'Drive log', ['multi-camera video', 'lidar sweeps', 'poses, calibration', '3D boxes of actors'], kind='idle', size=6)
    s.box(130, 20, 120, 50, 'Per-scene optimisation', ['minutes to hours / scene', '(Street Gaussians, OmniRe)'], kind='work', size=6)
    s.box(130, 80, 120, 50, 'Feed-forward', ['one network pass,', 'seconds (Instant NuRec)'], kind='run', size=6)
    s.box(270, 20, 150, 110, 'Scene representation', ['static background: Gaussians', 'actors: Gaussians in each', '  box frame, moved by tracks',
                                                       '  (pedestrians: deformable)', 'sky: environment map', 'per-camera exposure / ISP',
                                                       'distorted lenses: 3DGUT'], kind='ok', size=6, align='start')
    s.box(440, 20, 150, 110, 'Render new versions', ['shift the ego path', 'move, remove, insert actors', 'change the camera rig',
                                                      'render lidar too', '→ closed-loop sensor sim', '→ extra training data, labels'], kind='run', size=6, align='start')
    for (x1, y1, x2, y2) in ((110, 60, 128, 45), (110, 90, 128, 105), (250, 45, 268, 60), (250, 105, 268, 90), (420, 75, 438, 75)):
        arrow(s, x1, y1, x2, y2, 't')
    s.rect(10, 146, 580, 56, fill=C['red_bg'], stroke=C['red'], sw=0.7)
    s.lines(20, 160, ['Limits that decide what you can trust: quality drops as the new path leaves the recorded one (unseen sides of',
                      'objects, holes, floaters); actor motion is only as good as the tracks; lighting cannot be changed freely; rendered',
                      'images carry their own artefacts, so a perception network can score differently on them than on real data.'],
            size=6.1, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 12.1 temporal fusion
@fig('temporal')
def _():
    s = Svg(600, 200, 'f121', 'Three ways to use time: stack a window of frames, carry a dense BEV state, or carry a '
            'small set of object queries; cost per frame grows with the window only in the first.')
    cols = [('Sliding window', 'stack T past frames', 'cost ∝ T every frame', 'BEVDet4D, BEVDepth (2 frames)', 'work'),
            ('Recurrent dense state', 'warp last BEV map by', 'ego motion, fuse', 'BEVFormer', 'run'),
            ('Sparse query propagation', 'carry top-K queries', '(+ velocity) to next frame', 'StreamPETR, Sparse4D', 'ok')]
    for i, (t, a, b, ex, k) in enumerate(cols):
        x = 10 + i * 197
        s.box(x, 20, 185, 60, t, [a, b], kind=k, size=6.2)
        s.text(x + 92, 92, ex, size=5.9, fill=C['muted'])
        for j in range(4):
            xx = x + 20 + j * 40
            s.rect(xx, 104, 26, 26, fill=C['paper'], stroke=C['line'])
            s.text(xx + 13, 142, f't−{3 - j}' if j < 3 else 't', size=5.6, fill=C['muted'])
        if i == 0:
            for j in range(3):
                arrow(s, x + 33 + j * 40, 130, x + 153, 118, 'm', 0.6)
        elif i == 1:
            for j in range(3):
                arrow(s, x + 46 + j * 40, 117, x + 58 + j * 40, 117, 't', 0.9)
        else:
            for j in range(3):
                for k2 in range(3):
                    s.circle(x + 26 + j * 40 + k2 * 7, 117, 1.6, fill=C['green'], stroke='none')
                arrow(s, x + 46 + j * 40, 124, x + 58 + j * 40, 124, 'g', 0.9)
    s.rect(10, 154, 580, 40, fill=C['grey_bg'], stroke=C['line'])
    s.lines(20, 168, ['Multi-task: one backbone (and often one BEV or query set) feeds detection, tracking, map, occupancy and motion heads.',
                      'UniAD (CVPR 2023) chains them with queries up to planning; the price is gradient conflict between tasks and one release train.'],
            size=6.1, anchor='start')
    return s.render()


# ---- real-image figures added 2026-11-14 (experiments/real_images.py; credits in book/img/CREDITS.json) ----
def fy(y):                                 # full-frame row -> figure y (crop starts at row 110)
    return round((y - 110) * SC, 1)


@fig('tl-real')
def _():
    s = Svg(600, 418, 'f62', 'A real approach to a signalised junction in fog, with six lit signal lenses marked, '
            'and three pixel-level zooms of the same light at decreasing distance.')
    s.raw(f'<image href="{IMG}tl-approach.jpg" x="0" y="0" width="600" height="{IHS}"/>')
    for x, y in [(612, 340), (739, 358), (688, 376), (257, 382)]:
        s.circle(round(x * SC, 1), fy(y), 6.5, fill='none', stroke=C['green'], sw=1.1)
    for x, y in [(523, 367), (417, 375)]:
        s.circle(round(x * SC, 1), fy(y), 6.5, fill='none', stroke=C['red'], sw=1.1)
    s.rect(round(612 * SC - 13, 1), fy(340) - 10, 26, 20, fill='none', stroke='#ffffff', sw=1.0, rx=1)
    s.rect(4, 4, 250, 15, fill='#ffffff', stroke='none', rx=2, extra='fill-opacity="0.85"')
    s.text(10, 14.5, 'Frame 20: six lit lenses (4 green, 2 red); white box = zoom below', size=6.1, anchor='start')
    zooms = [(20, '58 m before the Fig. 2.2 position', 'lit lens 8 × 6 px, housing lost in fog'),
             (60, '36 m before', 'lit lens still 8 × 6 px'),
             (100, '10 m before', 'lit lens 12 × 8 px, housing visible')]
    for i, (k, a, b) in enumerate(zooms):
        x = 6 + i * 198
        s.raw(f'<image href="{IMG}tl-zoom-{k:03d}.png" x="{x}" y="242" width="192" height="144" '
              f'style="image-rendering:pixelated"/>')
        s.rect(x, 242, 192, 144, fill='none', stroke=C['line'], rx=0)
        s.text(x + 96, 397, f'Frame {k}: {a}', size=6.2, weight=600)
        s.text(x + 96, 408, b, size=6, fill=C['muted'])
    return s.render()


SIGNS = IMG + 'signs/'


@fig('signs-real')
def _():
    s = Svg(600, 340, 'f63', 'Traffic sign pictograms in three groups (near-identical speed signs, supplementary '
            'panels that change the meaning, country variants) and a real photo of a school sign in fog.')

    def sign(name, x, y, w=50):
        s.raw(f'<image href="{SIGNS}{name}.svg" x="{x}" y="{y}" width="{w}" height="{w}"/>')

    def head(y, txt):
        s.text(8, y, txt, size=7, weight=600, anchor='start')

    head(14, 'One digit or one stroke apart')
    row1 = [('limit-30', '30'), ('limit-50', '50'), ('limit-80', '80'), ('end-limit-80', 'end of 80'),
            ('limit-80-led', '80 on an LED gantry')]
    for i, (n, lab) in enumerate(row1):
        x = 10 + i * 74
        sign(n, x + 12, 22)
        s.text(x + 37, 84, lab, size=6)
    head(110, 'A panel changes the meaning')
    row2 = [('panel-when-wet', 'only when wet', 0.0), ('panel-trucks', 'only for trucks (here over 3.5 t)', 5.74),
            ('panel-distance', 'for the next 4 km', 8.06)]
    for i, (n, lab, off) in enumerate(row2):
        x = 10 + i * 122
        sign('limit-80', x + 36, 118)
        sign(n, x + 36, round(170 - off * 50 / 24, 1))
        s.text(x + 61, 232, lab, size=6)
    head(258, 'Same rule, another country')
    row3 = [('limit-55-us', 'US: mph, rectangle'), ('limit-60-yellow', 'yellow field (Nordic)'),
            ('stop-octagon', 'stop: octagon'), ('stop-triangle-jp', 'stop: Japan')]
    for i, (n, lab) in enumerate(row3):
        x = 10 + i * 92
        sign(n, x + 21, 266)
        s.text(x + 46, 328, lab, size=6)
    s.line(388, 8, 388, 332, C['line'], 0.8)
    s.text(398, 14, 'A real one', size=7, weight=600, anchor='start')
    s.raw(f'<image href="{IMG}sign-school.png" x="398" y="22" width="194" height="145.5" '
          f'style="image-rendering:pixelated"/>')
    s.rect(398, 22, 194, 145.5, fill='none', stroke=C['line'], rx=0)
    s.lines(398, 182, ['US school-crossing sign with its "SCHOOL"',
                      'plaque, in fog: under 30 px wide in a',
                      '1164-px frame. The orange work-zone sign',
                      'under it is already unreadable; its text',
                      'is what a supplementary-panel reader',
                      'would need. (3× zoom, frame 1140.)'], size=6.1, anchor='start', fill=C['muted'])
    return s.render()


def flow_wheel(s, cx, cy, r):
    import colorsys
    n = 24
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        h = (i + 0.5) / n
        rr, gg, bb = colorsys.hsv_to_rgb(h, 1, 1)
        col = '#%02x%02x%02x' % (round(rr * 255), round(gg * 255), round(bb * 255))
        s.path(f'M {cx} {cy} L {cx + r * math.cos(a0):.2f} {cy + r * math.sin(a0):.2f} '
               f'A {r} {r} 0 0 1 {cx + r * math.cos(a1):.2f} {cy + r * math.sin(a1):.2f} Z', 'none', 0, fill=col)
    s.circle(cx, cy, r * 0.42, fill='#ffffff', stroke='none')
    s.circle(cx, cy, r, fill='none', stroke=C['line'], sw=0.7)


FLOWV = json.loads((EXP / 'flow_vectors.json').read_text())
FLOW_NOTES = [(880, 300, 'car in the next lane: 5.5 px'), (1040, 365, 'parked car: 40 px'),
              (667, 280, 'car far ahead: 0.3 px')]


@fig('flow-vec')
def _():
    s = Svg(600, IHS + 14, 'f82a', 'Optical flow vectors drawn on a real road frame: they expand outwards from a point '
            'ahead; the car in the next lane barely moves, parked cars move most.')
    s.raw(f'<image href="{IMG}flow-frame.jpg" x="0" y="0" width="600" height="{IHS}"/>')
    for x, y, u, v in FLOWV['vectors']:
        if y < 150 or math.hypot(u, v) < 2:
            continue
        x1, y1, x2, y2 = x * SC, y * SC, (x + 2 * u) * SC, (y + 2 * v) * SC
        s.line(round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1), '#ffffff', 2.6)
        s.line(round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1), C['red'], 1.2, arrow='r')
        s.circle(round(x1, 1), round(y1, 1), 1.1, fill=C['red'], stroke='none')
    s.rect(0, IHS, 600, 14, fill='#ffffff', stroke='none', rx=0)
    s.text(300, IHS + 10, 'Flow from frame 205 to 206 (50 ms), one arrow per 48 px cell, drawn at twice its length; sky and fog left out', size=6.2)
    return s.render()


@fig('flow-col')
def _():
    s = Svg(600, IHS + 14, 'f82b', 'The same flow colour-coded: hue is direction, saturation is speed; white means '
            'almost no motion.')
    s.raw(f'<image href="{IMG}flow-color.jpg" x="0" y="0" width="600" height="{IHS}"/>')
    for x, y, lab in FLOW_NOTES:
        s.rect(round(x * SC - 52, 1), fy(y + 110) - 8, 104, 12, fill='#ffffff', stroke=C['line'], rx=2,
               extra='fill-opacity="0.9"')
        s.text(round(x * SC, 1), fy(y + 110) + 1, lab, size=5.9)
    s.rect(6, 6, 80, 62, fill='#ffffff', stroke=C['line'], rx=3, extra='fill-opacity="0.92"')
    flow_wheel(s, 30, 37, 20)
    s.lines(54, 22, ['hue =', 'direction', '', 'full colour', f'= {FLOWV["sat_px"]:.0f} px'], size=5.7, anchor='start',
            lh=7.4)
    s.rect(0, IHS, 600, 14, fill='#ffffff', stroke='none', rx=0)
    s.text(300, IHS + 10, 'Median motion in px per frame, measured in the boxes behind the labels', size=6.2)
    return s.render()


@fig('degrade-real')
def _():
    th = round(450 * 296 / 700, 1)
    s = Svg(600, th + 34, 'f131', 'Two frames from the same foggy minute of driving: a wiper blade covering a third '
            'of the image, and fog that erases the far end of the road.')
    for i, (fn, a, b) in enumerate([('wiper.jpg', 'Frame 480: the wiper blade', 'a full-height occluder, back every few frames'),
                                     ('fog.jpg', 'Frame 1140: fog', 'contrast falls with distance until objects vanish')]):
        x = i * 304
        s.raw(f'<image href="{IMG}{fn}" x="{x}" y="0" width="296" height="{th}"/>')
        s.text(x + 148, th + 13, a, size=6.4, weight=600)
        s.text(x + 148, th + 25, b, size=6.1, fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
