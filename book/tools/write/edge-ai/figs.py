"""Figures for ch/edge-ai.html (inline SVG). Run through tools/write/assemble.py."""
import math
from svglib import Svg, Timeline, C, KIND

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    s.line(x1, y1, x2, y2, {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}[col],
           sw, arrow=col, dash=dash)


@fig('deploy-flow')
def _():
    s = Svg(560, 262, 'f11', 'Deployment path of one detector to three targets')
    top = [(10, 110, 'PyTorch checkpoint', ['trained weights'], 'work'),
           (140, 122, 'Freeze and export', ['eval(), fixed 960×544', 'stop before NMS'], 'work'),
           (284, 118, 'ONNX', ['opset 17, simplified', 'normalisation folded'], 'work'),
           (424, 126, 'Parity gate 1', ['ONNX Runtime vs PyTorch', 'max diff ≈ 1e-5'], 'ok')]
    for x, w, t, r, k in top:
        s.box(x, 12, w, 44, t, r, kind=k, size=6.6)
    for (x, w, *_), (nx, *_) in zip(top, top[1:]):
        arrow(s, x + w + 1, 34, nx - 2, 34)
    s.box(140, 66, 266, 18, None, ['shared inputs: calibration set (500 frames, ODD-stratified) · preprocessing definition'],
          kind='wait', size=6.3)
    # bus from the gate down to the three vendor rows
    s.path('M487,56 L487,92 L96,92 L96,224', C['ink'], 1.0)
    s.line(273, 84, 273, 91, C['amber'], 1, dash='2 2')
    rows = [('NVIDIA Orin', 'Q/DQ via PTQ or QAT', ['Model Optimizer, FP16 heads'], 'TensorRT builder',
             ['fuse, time tactics → engine', 'GPU or DLA + GPU fallback']),
            ('TI TDA4VM', 'TIDL import + calibration', ['8-bit, heads at 16-bit', 'bias calibration'], 'TIDL artefacts',
             ['net.bin + io.bin for C7x/MMA', 'Arm subgraphs via ORT']),
            ('Qualcomm HTP', 'QNN convert + quantize', ['calibration list or', 'AIMET encodings, A16 heads'], 'Context binary',
             ['prepared offline for the', 'Hexagon HTP version'])]
    for i, (v, q, qr, c, cr) in enumerate(rows):
        y = 104 + i * 50
        s.rect(10, y + 4, 78, 30, C['navy_bg'], C['ink'], rx=4)
        s.text(49, y + 22, v, size=7, weight=700)
        arrow(s, 96, y + 19, 108, y + 19, 'k')
        s.box(110, y, 150, 38, q, qr, kind='bad' if False else 'wait', size=6.3)
        arrow(s, 261, y + 19, 272, y + 19)
        s.box(274, y, 156, 38, c, cr, kind='run', size=6.3)
        arrow(s, 431, y + 19, 444, y + 19)
    s.box(446, 100, 106, 146, 'Validate and release', ['parity ladder on target', 'per-slice KPIs', 'latency p50/p99/max',
                                                        'memory, DDR traffic', 'thermal soak', '', 'release bundle:', 'ONNX + calib set +',
                                                        'tool versions + binary'], kind='ok', size=6.2)
    s.text(280, 256, 'amber: where accuracy can be lost (quantization) · teal: chip-specific build products', size=6.3, fill=C['muted'])
    return s.render()


@fig('compiler-stack')
def _():
    s = Svg(560, 262, 'f31', 'Stages of an inference compiler and their names in TensorRT, TIDL and QNN')
    stages = [('Front end', 'parse ONNX/TFLite, check ops', 'idle'),
              ('Graph optimisation', 'fold, fuse, choose layouts', 'idle'),
              ('Partitioning', 'engine per node, fallback', 'wait'),
              ('Quantization', 'scales: calibration or Q/DQ', 'bad'),
              ('Lowering', 'kernels, tiling, DMA schedule', 'wait'),
              ('Memory plan + serialise', 'reuse buffers → artefact', 'idle')]
    cols = [('TensorRT', ['ONNX parser', 'fusion, Q/DQ propagation', 'GPU / DLA, GPU fallback', 'explicit Q/DQ scales',
                          'tactic timing on the GPU', 'engine (.plan)']),
            ('TIDL', ['import: ONNX, TFLite', 'layer merging', 'C7x/MMA vs Arm (ORT, TFLite)', 'PTQ during import, 8/16 bit',
                      'MMA mapping, SRAM tiling', 'net.bin + io.bin']),
            ('QNN', ['qnn-onnx-converter', 'converter + HTP prepare', 'HTP; CPU only via ORT EP', 'calibration list / AIMET',
                     'HVX/HMX ops, VTCM tiling', 'context binary'])]
    y0, h, gap = 26, 30, 7
    for j, (name, _) in enumerate(cols):
        s.text(250 + j * 106, 18, name, size=7.8, weight=700)
    for i, (t, sub, k) in enumerate(stages):
        y = y0 + i * (h + gap)
        s.box(10, y, 140, h, t, [sub], kind=k, size=6.2, tsize=7.2)
        if i < len(stages) - 1:
            arrow(s, 80, y + h + 0.5, 80, y + h + gap - 0.5)
        for j, (_, cells) in enumerate(cols):
            fill, stroke, tc = KIND[k]
            s.rect(198 + j * 106, y, 102, h, fill if k != 'idle' else C['paper'], stroke if k != 'idle' else C['line'], rx=3)
            s.text(249 + j * 106, y + h / 2 + 2.3, cells[i], size=6.0, fill=C['ink'])
        s.line(150, y + h / 2, 196, y + h / 2, C['line'], 0.7, dash='2 2')
    yb = y0 + 6 * (h + gap) + 4
    s.rect(10, yb, 9, 9, C['red_bg'], C['red'], rx=2)
    s.text(23, yb + 7.5, 'where accuracy is lost', size=6.4, anchor='start', fill=C['muted'])
    s.rect(250, yb, 9, 9, C['amber_bg'], C['amber'], rx=2)
    s.text(263, yb + 7.5, 'where latency is mostly won or lost', size=6.4, anchor='start', fill=C['muted'])
    return s.render()


def conv_ai(k, cin, cout, h, w, stride=1, dw=False):
    """INT8 arithmetic intensity (ops/byte): input + output + weights moved once through DDR."""
    ho, wo = h // stride, w // stride
    macs = ho * wo * cout * k * k * (1 if dw else cin)
    byt = h * w * cin + ho * wo * cout + (k * k * cout if dw else k * k * cin * cout)
    return 2 * macs / byt


@fig('roofline')
def _():
    s = Svg(560, 262, 'f41', 'Roofline of a TDA4VM-class accelerator with the layers of the detector')
    x0, x1, y0, y1 = 62, 540, 222, 16
    lx0, lx1, ly0, ly1 = -1, 3.3, -2.6, 1.3            # log10 ranges: ops/byte, TOPS
    X = lambda ai: x0 + (math.log10(ai) - lx0) / (lx1 - lx0) * (x1 - x0)
    Y = lambda t: y0 - (math.log10(t) - ly0) / (ly1 - ly0) * (y0 - y1)
    s.rect(x0, y1, x1 - x0, y0 - y1, C['paper'], C['line'], sw=0.6, rx=0)
    for e in range(-1, 4):
        for m in (1, 2, 5):
            v = m * 10 ** e
            if lx0 <= math.log10(v) <= lx1:
                s.line(X(v), y0, X(v), y1, '#e3e7ed', 0.5)
                if m == 1:
                    s.text(X(v), y0 + 10, f'{v:g}', size=6.3, fill=C['muted'])
    for v in (0.01, 0.1, 1, 10):
        s.line(x0, Y(v), x1, Y(v), '#e3e7ed', 0.5)
        s.text(x0 - 4, Y(v) + 2.2, f'{v:g}', size=6.3, fill=C['muted'], anchor='end')
    s.text((x0 + x1) / 2, y0 + 22, 'arithmetic intensity, INT8 operations per byte of DDR traffic (log)', size=6.6, fill=C['muted'])
    s.raw(f'<text x="18" y="{(y0 + y1) / 2}" transform="rotate(-90 18 {(y0 + y1) / 2})" text-anchor="middle" '
          f'font-family="Inter, system-ui, sans-serif" font-size="6.6" fill="{C["muted"]}">attainable TOPS (log)</text>')
    peak, bw, sram = 8.0, 15e9, 150e9
    ridge = peak * 1e12 / bw
    # DDR roof
    a_start = 10 ** ly0 * 1e12 / bw
    s.path(f'M{X(a_start):.1f},{Y(10 ** ly0):.1f} L{X(ridge):.1f},{Y(peak):.1f} L{X(10 ** lx1):.1f},{Y(peak):.1f}',
           C['ink'], 1.8)
    r2 = peak * 1e12 / sram
    s.path(f'M{X(10 ** lx0 * 1):.1f},{Y(10 ** lx0 * sram / 1e12):.1f} L{X(r2):.1f},{Y(peak):.1f}', C['teal'], 1.2, dash='4 3')
    s.text(x1 - 4, Y(peak) + 11, 'peak 8 TOPS', size=6.4, anchor='end', weight=700)
    s.line(X(ridge), Y(peak) + 4, X(ridge), y0, C['ink'], 0.6, dash='2 3')
    s.text(X(ridge) - 4, y0 - 5, f'ridge ≈ {ridge:.0f} op/B', size=6.2, anchor='end', fill=C['ink'])
    s.text(X(120) - 8, Y(120 * bw / 1e12) - 4, 'DDR roof: 15 GB/s', size=6.4, anchor='end', fill=C['ink'], weight=700)
    s.text(X(4) - 6, Y(4 * sram / 1e12) - 4, 'on-chip reuse (illustrative 10×)', size=6.2, anchor='end', fill=C['teal_d'])
    H, W = 544, 960
    pts = [
        ('3×3 conv 256 ch, stride 32', conv_ai(3, 256, 256, H // 32, W // 32), 'end', -7, 'ok'),
        ('3×3 conv 64 ch, stride 8', conv_ai(3, 64, 64, H // 8, W // 8), 'end', -17, 'ok'),
        ('3×3 conv 32 ch, stride 4', conv_ai(3, 32, 32, H // 4, W // 4), 'start', 12, 'run'),
        ('1×1 conv 64 ch', conv_ai(1, 64, 64, H // 8, W // 8), 'start', 12, 'run'),
        ('stem 3×3, 3→16, stride 2', conv_ai(3, 3, 16, H, W, 2), 'start', 12, 'run'),
        ('depthwise 3×3, 64 ch', conv_ai(3, 64, 64, H // 8, W // 8, dw=True), 'start', 11, 'wait'),
        ('unfused SiLU (≈4 op/elem)', 2.0, 'start', 11, 'bad'),
        ('residual add', 1 / 3, 'start', 11, 'bad'),
    ]
    for name, ai, anc, dy, k in pts:
        t = min(peak, ai * bw / 1e12)
        fill, stroke, tc = KIND[k]
        s.circle(X(ai), Y(t), 3.2, fill=stroke, stroke=C['paper'], sw=0.8)
        s.text(X(ai) + (-6 if anc == 'end' else 6), Y(t) + dy, f'{name}: {ai:.0f}' if ai >= 1 else f'{name}: {ai:.2f}',
               size=6.2, anchor=anc, fill=tc)
    s.text(x0 + 6, y1 + 12, 'Resize, Concat: no arithmetic, pure data movement (off the chart)', size=6.2, anchor='start', fill=C['red'])
    return s.render()


@fig('fallback')
def _():
    s = Svg(540, 186, 'f42', 'Timeline of a graph split by one unsupported operator')
    s.text(10, 13, 'All layers supported: one NPU job', size=7.4, weight=700, anchor='start')
    a = Timeline(s, ['NPU', 'CPU'], x0=50, y0=20, lane_h=18, gap=5, t1=15, x1=530)
    a.seg(0, 0, 8, 'whole network on the NPU: 8 ms', 'run')
    a.seg(1, 0, 15, 'free', 'idle')
    s.text(10, 83, 'One unsupported activation in the backbone', size=7.4, weight=700, anchor='start')
    b = Timeline(s, ['NPU', 'CPU'], x0=50, y0=90, lane_h=18, gap=5, t1=15, x1=530)
    b.seg(0, 0, 3.4, 'subgraph 1', 'run')
    b.seg(0, 3.4, 10.2, 'NPU idle, waiting', 'idle')
    b.seg(0, 10.2, 14.8, 'subgraph 2', 'run')
    b.seg(1, 3.4, 4.8, 'convert', 'bad', size=5.8)
    b.seg(1, 4.8, 8.8, 'unsupported op, 4 Arm cores', 'bad')
    b.seg(1, 8.8, 10.2, 'convert', 'bad', size=5.8)
    b.arrow(0, 3.4, 1, 3.5, 'r')
    b.arrow(1, 10.1, 0, 10.2, 'r')
    b.axis(range(0, 16, 1), ' ms', y=b.bottom() + 8)
    s.text(290, 178, 'the operator is 0.1 % of the arithmetic and 45 % of the latency: 14.8 ms instead of 8 ms', size=6.6, fill=C['red'])
    return s.render()


@fig('int8-conv')
def _():
    s = Svg(560, 190, 'f51', 'Integer data path of one INT8 convolution with fused ReLU')
    s.rect(100, 30, 360, 120, C['grey_bg'], C['line'], rx=6, extra=' stroke-dasharray="4 3"')
    s.text(280, 24, 'integer domain: no floating point inside', size=6.8, fill=C['muted'])
    s.box(8, 40, 82, 40, 'activation x', ['UINT8', 'scale sₓ, zero point zₓ'], kind='work', size=6.0, tsize=6.8)
    s.box(8, 100, 82, 40, 'weights w', ['INT8 per channel', 'scales s_w, zero point 0'], kind='work', size=6.0, tsize=6.8)
    s.box(112, 62, 96, 50, 'MAC array', ['Σ (qₓ − zₓ) · q_w', '8 × 8 → 32 bit'], kind='run', size=6.2, tsize=7)
    s.box(222, 62, 70, 50, '+ bias', ['INT32', 'b / (sₓ s_w)', 'incl. zₓ·Σq_w'], kind='run', size=6.0, tsize=7)
    s.box(306, 62, 76, 50, 'requantize', ['× M = sₓ s_w / s_y', 'fixed-point mult', '+ shift, round'], kind='wait', size=6.0, tsize=7)
    s.box(396, 62, 56, 50, 'clamp', ['+ z_y', '[z_y, 255]', '= fused ReLU'], kind='run', size=6.0, tsize=7)
    s.box(472, 66, 82, 40, 'output y', ['UINT8', 'scale s_y, z_y'], kind='work', size=6.0, tsize=6.8)
    arrow(s, 91, 60, 110, 80, 'k')
    arrow(s, 91, 120, 110, 96, 'k')
    for xa, xb, lbl in [(208, 221, 'INT32'), (292, 305, 'INT32'), (382, 395, 'INT32'), (452, 471, 'UINT8')]:
        arrow(s, xa + 0.5, 87, xb, 87, 'k')
    s.text(214, 128, 'exact: no rounding inside the sum', size=6.2, fill=C['teal_d'])
    s.text(344, 128, 'rounding #2', size=6.2, fill=C['amber_d'], weight=700)
    s.text(49, 160, 'rounding #1: when x and w were', size=6.2, fill=C['amber_d'], weight=700)
    s.text(49, 169, 'put on their 8-bit grids', size=6.2, fill=C['amber_d'])
    s.text(330, 172, 'real value of the accumulator = sₓ s_w · acc; M < 1 is stored as a 32-bit multiplier and a right shift', size=6.2,
           fill=C['muted'])
    return s.render()


@fig('qerr')
def _():
    s = Svg(520, 214, 'f52', 'Interactive: quantization of a heavy-tailed activation, rounding versus clipping error', svg_id='qerr')
    s.raw(f'<text x="22" y="82" transform="rotate(-90 22 82)" text-anchor="middle" font-family="Inter, system-ui, sans-serif" '
          f'font-size="6.6" fill="{C["muted"]}">count (log)</text>')
    s.text(56, 150, 'grid', size=6.3, anchor='end', fill=C['ink'])
    s.text(56, 160, 'value', size=6.3, anchor='end', fill=C['muted'])
    s.raw('<g id="qerr-g"></g>')
    return s.render()


@fig('qdq')
def _():
    s = Svg(560, 196, 'f53', 'A QDQ graph from QAT and the integer kernel the compiler makes of it')
    s.text(10, 14, 'In the ONNX file (QDQ form)', size=7.4, weight=700, anchor='start')
    y = 34
    s.box(10, y, 64, 26, 'x', ['FP32'], kind='idle', size=6)
    s.box(90, y, 50, 26, 'Q', ['s_x, z_x'], kind='wait', size=6)
    s.box(152, y, 50, 26, 'DQ', ['s_x, z_x'], kind='wait', size=6)
    s.box(280, y + 18, 70, 32, 'Conv', ['float math'], kind='work', size=6.2)
    s.box(10, y + 46, 64, 26, 'W', ['FP32 init.'], kind='idle', size=6)
    s.box(90, y + 46, 50, 26, 'Q', ['s_w per ch.'], kind='wait', size=6)
    s.box(152, y + 46, 50, 26, 'DQ', ['s_w'], kind='wait', size=6)
    s.box(370, y + 21, 50, 26, 'Q', ['s_y, z_y'], kind='wait', size=6)
    s.box(432, y + 21, 50, 26, 'DQ', ['s_y, z_y'], kind='wait', size=6)
    s.box(496, y + 21, 56, 26, 'next', ['layer'], kind='idle', size=6)
    for xa, ya, xb, yb in [(74, y + 13, 89, y + 13), (140, y + 13, 151, y + 13), (74, y + 59, 89, y + 59), (140, y + 59, 151, y + 59),
                           (350, y + 34, 369, y + 34), (420, y + 34, 431, y + 34), (482, y + 34, 495, y + 34)]:
        arrow(s, xa, ya, xb, yb)
    s.path(f'M203,{y + 13} C240,{y + 13} 250,{y + 28} 278,{y + 30}', C['muted'], 1, arrow='a')
    s.path(f'M203,{y + 59} C240,{y + 59} 250,{y + 44} 278,{y + 40}', C['muted'], 1, arrow='a')
    s.text(240, 116, 'QAT trains through these pairs (fake quantization); the scales are part of the model', size=6.4, fill=C['amber_d'])
    arrow(s, 280, 122, 280, 140, 'k', 1.2)
    s.text(286, 134, 'compiler absorbs each Q/DQ pair', size=6.4, anchor='start', fill=C['ink'])
    s.text(10, 152, 'On the target', size=7.4, weight=700, anchor='start')
    s.box(110, 158, 64, 28, 'x', ['UINT8'], kind='work', size=6)
    s.box(196, 156, 196, 32, 'INT8 conv + bias + requantize', ['weights stored as INT8, M from s_x s_w / s_y'], kind='run', size=6.2)
    s.box(414, 158, 64, 28, 'y', ['UINT8'], kind='work', size=6)
    arrow(s, 175, 172, 194, 172, 'k')
    arrow(s, 393, 172, 412, 172, 'k')
    return s.render()


@fig('fusion')
def _():
    s = Svg(560, 236, 'f61', 'Graph optimisation passes on a neck fragment, step by step', svg_id='fusion')
    s.raw('<style>#fusion [data-step]:not(.on){opacity:0}</style>')

    def node(x, y, w, t, k='work', sub=None, h=22):
        s.box(x, y, w, h, t, [sub] if sub else [], kind=k, size=5.8, tsize=6.6)

    def frame(step, title, nodes_total, maps, note):
        s.text(10, 14, title, size=7.6, weight=700, anchor='start')
        s.rect(410, 4, 142, 30, C['grey_bg'], C['line'], rx=4)
        s.text(481, 16, nodes_total, size=6.6, weight=700)
        s.text(481, 27, maps, size=6.2, fill=C['muted'])
        s.text(280, 228, note, size=6.4, fill=C['muted'])

    # step 1: exported graph
    s.g(step='1')
    frame(1, 'Exported graph (eval mode)', 'whole network: 90 nodes', 'maps written in this fragment: 11',
          'every arrow is a full feature map written to memory and read back')
    y = 58
    xs = [44, 104, 164, 224, 290, 350, 410, 470]
    names = [('Conv 1×1', 'work'), ('BatchNorm', 'wait'), ('Sigmoid', 'bad'), ('Mul', 'bad'),
             ('Conv 3×3', 'work'), ('BatchNorm', 'wait'), ('Sigmoid', 'bad'), ('Mul', 'bad')]
    s.box(4, y, 32, 22, 'x', [], kind='idle', size=6)
    prev = 36
    for (n, k), x in zip(names, xs):
        node(x, y, 52, n, k)
    for i, x in enumerate(xs):
        if names[i][0] == 'Mul':
            s.path(f'M{xs[i - 2] + 26},{y} C{xs[i - 2] + 30},{y - 16} {x + 22},{y - 16} {x + 26},{y - 1}', C['muted'], 0.9, arrow='a')
        arrow(s, prev + 1, y + 11, x - 1, y + 11)
        prev = x + 52
    y2 = 132
    node(150, y2, 60, 'Add', 'bad')
    node(250, y2, 70, 'Resize ×2', 'idle')
    node(372, y2, 60, 'Concat', 'idle')
    s.box(462, y2, 80, 22, 'to next conv', [], kind='idle', size=6)
    s.path(f'M{xs[-1] + 26},{y + 22} L{xs[-1] + 26},{y + 42} L180,{y + 42} L180,{y2 - 1}', C['muted'], 1, arrow='a')
    s.path(f'M20,{y + 22} L20,{y2 + 11} L148,{y2 + 11}', C['muted'], 1, arrow='a')
    s.text(60, y2 + 7, 'skip', size=6.2, fill=C['muted'])
    arrow(s, 211, y2 + 11, 249, y2 + 11)
    arrow(s, 321, y2 + 11, 371, y2 + 11)
    arrow(s, 433, y2 + 11, 461, y2 + 11)
    s.box(372, 180, 60, 20, 'p3 lateral', [], kind='idle', size=6)
    arrow(s, 402, 179, 402, y2 + 23)
    s.text(230, 118, 'SiLU = x · σ(x): Sigmoid and Mul are separate nodes', size=6.2, fill=C['red'], anchor='start')
    s.end()

    # step 2: BN folded
    s.g(step='2')
    frame(2, 'Batch norm folded into the convolutions', 'whole network: 71 nodes', 'maps written in this fragment: 9',
          "w' = w·γ/√(σ²+ε) per output channel,  b' = (b − μ)·γ/√(σ²+ε) + β; computed once at compile time")
    xs2 = [50, 130, 200, 290, 370, 440]
    names2 = [('Conv 1×1', 'work', "w', b'"), ('Sigmoid', 'bad', None), ('Mul', 'bad', None),
              ('Conv 3×3', 'work', "w', b'"), ('Sigmoid', 'bad', None), ('Mul', 'bad', None)]
    s.box(4, y, 36, 22, 'x', [], kind='idle', size=6)
    prev = 40
    for (n, k, sub), x in zip(names2, xs2):
        node(x, y - (4 if sub else 0), 62, n, k, sub, h=30 if sub else 22)
    for i, x in enumerate(xs2):
        if names2[i][0] == 'Mul':
            s.path(f'M{xs2[i - 2] + 31},{y - 4} C{xs2[i - 2] + 35},{y - 20} {x + 27},{y - 20} {x + 31},{y - 1}', C['muted'], 0.9, arrow='a')
        arrow(s, prev + 1, y + 11, x - 1, y + 11)
        prev = x + 62
    node(150, y2, 60, 'Add', 'bad')
    node(250, y2, 70, 'Resize ×2', 'idle')
    node(372, y2, 60, 'Concat', 'idle')
    s.box(462, y2, 80, 22, 'to next conv', [], kind='idle', size=6)
    s.path(f'M{xs2[-1] + 31},{y + 22} L{xs2[-1] + 31},{y + 42} L180,{y + 42} L180,{y2 - 1}', C['muted'], 1, arrow='a')
    s.path(f'M20,{y + 22} L20,{y2 + 11} L148,{y2 + 11}', C['muted'], 1, arrow='a')
    arrow(s, 211, y2 + 11, 249, y2 + 11)
    arrow(s, 321, y2 + 11, 371, y2 + 11)
    arrow(s, 433, y2 + 11, 461, y2 + 11)
    s.box(372, 180, 60, 20, 'p3 lateral', [], kind='idle', size=6)
    arrow(s, 402, 179, 402, y2 + 23)
    s.end()

    # step 3: activation + add fused
    s.g(step='3')
    frame(3, 'Activations and the residual add fused into the convolutions', 'ORT: 50 nodes (add not fused)',
          'maps written in this fragment: 4', 'element-wise work runs in the kernel epilogue on values still in registers')
    s.box(4, y + 30, 36, 22, 'x', [], kind='idle', size=6)
    s.box(60, y + 22, 110, 38, 'Conv 1×1 + SiLU', ['folded BN, fused activation'], kind='run', size=6, tsize=6.8)
    s.box(200, y + 22, 130, 38, 'Conv 3×3 + Add + SiLU', ['skip input read in the epilogue'], kind='run', size=6, tsize=6.8)
    node(350, y + 30, 66, 'Resize ×2', 'idle')
    node(432, y + 30, 54, 'Concat', 'idle')
    arrow(s, 41, y + 41, 59, y + 41)
    arrow(s, 171, y + 41, 199, y + 41)
    arrow(s, 331, y + 41, 349, y + 41)
    arrow(s, 417, y + 41, 431, y + 41)
    s.path(f'M22,{y + 52} L22,{y + 80} L265,{y + 80} L265,{y + 61}', C['muted'], 1, arrow='a')
    s.text(140, y + 76, 'skip', size=6.2, fill=C['muted'])
    s.box(432, y + 96, 54, 20, 'p3 lateral', [], kind='idle', size=6)
    arrow(s, 459, y + 95, 459, y + 53)
    arrow(s, 487, y + 41, 550, y + 41)
    s.end()

    # step 4: NPU
    s.g(step='4')
    frame(4, 'On the NPU: INT8 kernels, concat and upsample without copies', 'Q/DQ absorbed, no Concat node',
          'maps written in this fragment: 2', 'producers write straight into their slice of the concatenated buffer')
    s.box(4, y + 30, 36, 22, 'x', [], kind='idle', size=6)
    s.box(60, y + 22, 110, 38, 'INT8 Conv + SiLU', ['requantize to s₁'], kind='run', size=6, tsize=6.8)
    s.box(200, y + 22, 150, 38, 'INT8 Conv + Add + SiLU', ['writes each pixel twice (×2 nearest)'], kind='run', size=6, tsize=6.8)
    arrow(s, 41, y + 41, 59, y + 41)
    arrow(s, 171, y + 41, 199, y + 41)
    s.path(f'M22,{y + 52} L22,{y + 80} L275,{y + 80} L275,{y + 61}', C['muted'], 1, arrow='a')
    s.rect(390, y + 6, 150, 110, C['teal_bg'], C['teal'], rx=4)
    s.text(465, y + 1, 'concatenated tensor, one allocation', size=6.4, weight=700, fill=C['teal_d'])
    s.rect(398, y + 14, 134, 44, C['paper'], C['teal'], rx=3)
    s.text(465, y + 34, 'channels 0–63', size=6.4)
    s.text(465, y + 44, 'upsampled branch', size=6.2, fill=C['muted'])
    s.rect(398, y + 64, 134, 44, C['paper'], C['teal'], rx=3)
    s.text(465, y + 84, 'channels 64–127', size=6.4)
    s.text(465, y + 94, 'p3 lateral (its conv writes here)', size=6.2, fill=C['muted'])
    arrow(s, 351, y + 41, 397, y + 36, 't')
    s.box(270, y + 100, 90, 20, 'p3 lateral conv', [], kind='run', size=6)
    arrow(s, 361, y + 110, 397, y + 90, 't')
    s.end()
    return s.render()


@fig('tiling')
def _():
    s = Svg(560, 210, 'f62', 'Layer-by-layer execution through DDR versus fused tiles in on-chip SRAM')
    s.text(130, 14, 'Layer by layer', size=7.4, weight=700)
    for i, (lbl, k) in enumerate([('L1', 'run'), ('L2', 'run'), ('L3', 'run')]):
        y = 30 + i * 52
        s.box(20, y, 70, 26, f'{lbl} on NPU', [], kind=k, size=6.3)
        s.box(160, y, 90, 26, 'DDR', ['full map in, full map out'], kind='bad', size=5.8, tsize=6.6)
        arrow(s, 91, y + 9, 158, y + 9, 'r')
        if i < 2:
            arrow(s, 205, y + 27, 70, y + 51, 'r')
    s.text(135, 194, '3 full maps written and read back', size=6.4, fill=C['red'])
    s.line(275, 10, 275, 200, C['line'], 0.8, dash='3 3')
    s.text(420, 14, 'Fused tiles', size=7.4, weight=700)
    # input map in DDR split into bands
    s.rect(292, 30, 70, 120, C['grey_bg'], C['line'], rx=3)
    s.text(327, 160, 'input in DDR', size=6.3, fill=C['muted'])
    for j in range(5):
        yy = 30 + j * 24
        s.line(292, yy, 362, yy, C['line'], 0.6)
    s.rect(292, 54, 70, 24, C['teal_bg'], C['teal'], rx=0, sw=1.2)
    s.raw(f'<pattern id="f62-h" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
          f'<line x1="0" y1="0" x2="0" y2="4" stroke="{C["amber"]}" stroke-width="1.2"/></pattern>')
    s.rect(292, 50, 70, 4, 'url(#f62-h)', C['amber'], rx=0, sw=0.5)
    s.rect(292, 78, 70, 4, 'url(#f62-h)', C['amber'], rx=0, sw=0.5)
    s.text(327, 70, 'tile k', size=6.4, weight=700, fill=C['teal_d'])
    s.rect(390, 34, 112, 110, C['navy_bg'], C['ink'], rx=5)
    s.text(446, 46, 'on-chip SRAM', size=6.8, weight=700)
    for i, l in enumerate(['L1', 'L2', 'L3']):
        s.box(404, 54 + i * 28, 84, 20, f'{l} on tile k', [], kind='run', size=6)
        if i < 2:
            arrow(s, 446, 74 + i * 28, 446, 81 + i * 28, 't')
    arrow(s, 363, 66, 389, 66, 't')
    s.rect(512, 30, 40, 120, C['grey_bg'], C['line'], rx=3)
    s.rect(512, 54, 40, 24, C['teal_bg'], C['teal'], rx=0)
    s.text(532, 160, 'output', size=6.3, fill=C['muted'])
    arrow(s, 503, 120, 511, 66, 't')
    s.text(420, 178, 'only the input tile and the final result touch DDR;', size=6.3, fill=C['teal_d'])
    s.text(420, 188, 'hatched halo rows let 3×3 kernels see their neighbours', size=6.3, fill=C['amber_d'])
    return s.render()


@fig('zerocopy')
def _():
    s = Svg(560, 232, 'f71', 'First port with CPU copies versus a zero-copy pipeline')
    s.text(10, 14, 'First port: the CPU moves every pixel', size=7.4, weight=700, anchor='start')
    y = 26
    items = [(8, 'Camera + ISP', 'DMA', 'work'), (104, 'buffer A', 'driver, NV12', 'idle'), (200, 'buffer B', 'app copy', 'idle'),
             (296, 'buffer C', 'RGB float, resized', 'idle'), (392, 'buffer D', 'NPU layout, INT8', 'idle'), (488, 'NPU', 'reads D', 'run')]
    for x, t, sub, k in items:
        s.box(x, y, 66, 30, t, [sub], kind=k, size=5.8, tsize=6.6)
    lbls = ['DMA', 'memcpy', 'resize, convert,', 'copy, quantize,', 'DMA']
    sub2 = ['', '', 'normalise', 'reorder', '']
    for i in range(5):
        xa = items[i][0] + 66
        xb = items[i + 1][0]
        col = 'r' if 1 <= i <= 3 else 'a'
        arrow(s, xa + 1, y + 15, xb - 1, y + 15, col)
        s.text((xa + xb) / 2, y + 44, lbls[i], size=6.0, fill=C['red'] if col == 'r' else C['muted'])
        if sub2[i]:
            s.text((xa + xb) / 2, y + 52, sub2[i], size=6.0, fill=C['red'])
    s.text(280, y + 70, 'three CPU passes over each frame: ≈ 13 ms of CPU and ≈ 20 MB of extra DDR traffic per 1080p frame',
           size=6.4, fill=C['red'])
    s.line(10, 108, 550, 108, C['line'], 0.8, dash='3 3')
    s.text(10, 124, 'Zero-copy: engines share pooled buffers, the CPU passes handles', size=7.4, weight=700, anchor='start')
    y = 140
    s.box(8, y, 80, 30, 'Camera + ISP', ['DMA into pool'], kind='work', size=5.8, tsize=6.6)
    s.box(120, y - 4, 96, 38, 'frame pool', ['dma-buf / NvSciBuf /', 'shared CMA region'], kind='ok', size=5.8, tsize=6.6)
    s.box(248, y, 80, 30, 'HW scaler', ['NV12 → 960×544'], kind='work', size=5.8, tsize=6.6)
    s.box(360, y - 4, 96, 38, 'input-tensor pool', ['registered with', 'the runtime'], kind='ok', size=5.8, tsize=6.6)
    s.box(488, y, 64, 30, 'NPU', ['reads input'], kind='run', size=5.8, tsize=6.6)
    for xa, xb in [(88, 119), (216, 247), (328, 359), (456, 487)]:
        arrow(s, xa + 1, y + 15, xb, y + 15, 't')
    s.rect(160, 196, 250, 22, C['grey_bg'], C['line'], rx=4)
    s.text(285, 210, 'CPU: handles + fences only (no pixel access)', size=6.4, weight=700, fill=C['muted'])
    for xa, xb, yb in ((48, 160, 207), (288, 288, 196), (520, 410, 207)):
        s.line(xa, 171, xb, yb, C['muted'], 0.8, dash='2 2')
    return s.render()


@fig('latency')
def _():
    s = Svg(560, 210, 'f81', 'End-to-end latency breakdown, first port versus optimised')
    x0, x1, T = 92, 540, 66.0
    X = lambda t: x0 + t / T * (x1 - x0)
    kinds = {'phys': ('#eef1f5', C['line'], C['muted']), 'isp': KIND['work'], 'avoid': KIND['bad'], 'net': KIND['run'],
             'post': KIND['wait'], 'ok': KIND['ok']}
    bars = [('First port', 30, [('exposure + readout', 16, 'phys'), ('ISP', 8, 'isp'), ('copy', 2, 'avoid'),
                                ('CPU preprocessing', 12, 'avoid'), ('copy + convert', 3, 'avoid'), ('NPU', 8, 'net'),
                                ('CPU fallback', 6, 'avoid'), ('post-proc.', 7, 'post'), ('out', 1, 'isp')]),
            ('Optimised', 104, [('exposure + readout', 16, 'phys'), ('ISP + scaler', 8, 'isp'), ('pre', 0.5, 'ok'),
                                ('network, NPU only', 9, 'net'), ('post', 1.5, 'ok'), ('out', 1, 'isp')])]
    for name, y, segs in bars:
        s.text(x0 - 8, y + 15, name, size=7.2, weight=700, anchor='end')
        t = 0
        below = []
        for lbl, d, k in segs:
            fill, stroke, tc = kinds[k]
            s.rect(X(t), y, X(t + d) - X(t), 22, fill, stroke, rx=2, sw=0.8)
            w = X(t + d) - X(t)
            if w > len(lbl) * 3.3 + 4:
                s.text((X(t) + X(t + d)) / 2, y + 10, lbl, size=6.0, fill=tc)
                s.text((X(t) + X(t + d)) / 2, y + 18.5, f'{d:g}', size=6.0, fill=tc, weight=700)
            else:
                below.append(((X(t) + X(t + d)) / 2, f'{lbl} {d:g}', tc))
            t += d
        for i, (xc, txt, tc) in enumerate(below):
            yy = y + 31 + (i % 2) * 9
            s.line(xc, y + 22, xc, yy - 6, C['line'], 0.6)
            s.text(xc, yy, txt, size=5.9, fill=tc)
        s.text(X(t) + 4, y + 14, f'{t:g} ms', size=7, weight=700, anchor='start')
    yA = 160
    s.line(x0, yA, x1, yA, C['muted'], 0.7, arrow='a')
    for v in range(0, 66, 10):
        s.line(X(v), yA - 2, X(v), yA + 2, C['muted'], 0.7)
        s.text(X(v), yA + 10, f'{v} ms', size=6.0, fill=C['muted'])
    legend = [('phys', 'sensor physics'), ('isp', 'ISP, output'), ('avoid', 'avoidable work'), ('net', 'network'),
              ('post', 'post-processing'), ('ok', 'optimised step')]
    lx = 40
    for k, t in legend:
        fill, stroke, tc = kinds[k]
        s.rect(lx, 186, 9, 9, fill, stroke, rx=2)
        s.text(lx + 13, 193.5, t, size=6.3, anchor='start', fill=C['muted'])
        lx += 13 + len(t) * 3.6 + 16
    return s.render()


@fig('thermal')
def _():
    s = Svg(560, 226, 'f91', 'Thermal throttling during a sustained load')
    x0, x1, Tm = 60, 540, 40.0
    X = lambda t: x0 + t / Tm * (x1 - x0)
    # simulate junction temperature with clock steps at trip points
    temp, clk, pts = 60.0, 1.0, []
    eq = {1.0: 110.0, 0.85: 101.5, 0.7: 98.0}
    for i in range(0, 401):
        t = i * 0.1
        if clk == 1.0 and temp >= 95:
            clk = 0.85
        elif clk == 0.85 and temp >= 100:
            clk = 0.7
        pts.append((t, temp, clk))
        temp += (eq[clk] - temp) * 0.1 / 6.0
    panels = [('junction °C', 12, 82, 58, 106, lambda p: p[1], C['red']),
              ('NPU clock GHz', 94, 140, 0.6, 1.08, lambda p: p[2], C['ink']),
              ('latency ms', 152, 198, 8.5, 15.8, lambda p: 10.0 / p[2], C['teal'])]
    Ys = {}
    for name, ya, yb, va, vb, f, col in panels:
        Y = (lambda ya, yb, va, vb: (lambda v: yb - (v - va) / (vb - va) * (yb - ya)))(ya, yb, va, vb)
        Ys[name] = Y
        s.rect(x0, ya, x1 - x0, yb - ya, C['paper'], C['line'], sw=0.6, rx=0)
        s.text(x0 - 6, (ya + yb) / 2 + 2, name, size=6.4, anchor='end', weight=700)
        d = ' '.join(('M' if i == 0 else 'L') + f'{X(p[0]):.1f},{Y(f(p)):.1f}' for i, p in enumerate(pts))
        s.path(d, col, 1.6)
    Y = Ys['junction °C']
    for tv, xa, anc, dy in ((95, x0 + 4, 'start', 9), (100, x1 - 4, 'end', -3)):
        s.line(x0, Y(tv), x1, Y(tv), C['amber'], 0.8, dash='3 2')
        s.text(xa, Y(tv) + dy, f'trip {tv} °C', size=5.9, anchor=anc, fill=C['amber_d'])
    s.text(X(1), Y(60) - 4, '60 °C at start', size=5.9, anchor='start', fill=C['red'])
    Y = Ys['NPU clock GHz']
    for tx, v in ((3, 1.0), (11.5, 0.85), (28, 0.7)):
        s.text(X(tx), Y(v) - 4, f'{v:g} GHz', size=6.2, fill=C['ink'])
    Y = Ys['latency ms']
    for tx, v in ((3, 10.0), (11.5, 10 / 0.85), (28, 10 / 0.7)):
        s.text(X(tx), Y(v) - 4, f'{v:.1f} ms', size=6.2, fill=C['teal_d'])
    for v in range(0, 41, 5):
        s.text(X(v), 208, f'{v} min', size=6.0, fill=C['muted'])
    s.rect(X(0), 211, X(5) - X(0), 3, C['teal_bg'], C['teal'], rx=1)
    s.text(X(2.5), 222, 'typical bench run', size=6.0, fill=C['teal_d'])
    return s.render()


@fig('parity')
def _():
    s = Svg(560, 252, 'f101', 'The parity ladder from the training framework to the target with the real camera path')
    rungs = [('0', 'PyTorch, FP32', 'reference', '', 'idle'),
             ('1', 'ONNX in ONNX Runtime', 'export', '≈ 1e-5 relative; more = export bug', 'ok'),
             ('2', 'Compiled float / FP16', 'kernels, fusion', 'cosine > 0.9999, KPIs unchanged', 'ok'),
             ('3', 'Quantized, host emulation', 'INT8 scales', 'main accuracy loss: SQNR 20–35 dB, per-slice KPIs', 'bad'),
             ('4', 'Quantized on target', 'the chip', 'bit-exact or tiny; more = toolchain issue', 'ok'),
             ('5', 'Target + real camera path', 'ISP, scaler, NV12', 'data mismatch shows here: per-slice KPIs', 'wait')]
    n = len(rungs)
    for i, (num, name, change, exp, k) in enumerate(rungs):
        y = 214 - i * 38
        x = 14 + i * 22
        fill, stroke, tc = KIND[k]
        s.rect(x, y, 170, 28, fill, stroke, rx=4)
        s.text(x + 10, y + 17.5, num, size=9, weight=700, fill=tc)
        s.text(x + 24, y + 17.5, name, size=6.8, weight=700, anchor='start', fill=C['ink'])
        if i:
            s.line(x + 40, y + 29, x + 22, y + 37, C['muted'], 1, arrow='a')
            s.text(x + 196, y + 12, 'changes: ' + change, size=6.2, anchor='start', fill=C['muted'])
            s.text(x + 196, y + 22, exp, size=6.4, anchor='start', fill=tc, weight=700 if k in ('bad', 'wait') else 400)
    s.text(320, 236, 'compare each rung with the one below it: one change, one cause', size=6.6, fill=C['ink'])
    return s.render()


# Chapter 12 (C++ inference integration, 2026-11-19): figures and the interactive live in figs_cpp.py / interactive.js
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parent))
import figs_cpp as _fc
_fc.add(FIGS, arrow)
