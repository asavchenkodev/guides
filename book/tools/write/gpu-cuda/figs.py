"""Figures for ch/gpu-cuda.html (inline SVG). Run through tools/write/assemble.py.

Numbers drawn here come from experiments/numbers.py (model, no GPU in the writing container) and from the real
ptxas / SASS output in experiments/build/. The interactive figures (coalesce, latency, occupancy) are SVGs with an
empty dynamic group that interactive.js fills.
"""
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


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash)


def label(s, x, y, t, size=6.2, fill=C['muted'], anchor='middle', weight=400, mono=False):
    s.text(x, y, t, size=size, fill=fill, anchor=anchor, weight=weight, mono=mono)


# ---------------------------------------------------------------- 1.1 CPU versus GPU
@fig('cpu-gpu')
def _():
    s = Svg(560, 210, 'f11', 'A CPU core spends its area on avoiding latency, a GPU SM on hiding it')
    # CPU
    s.text(135, 14, 'CPU: a few big cores, latency avoided', size=7.6, weight=700)
    s.rect(20, 22, 230, 132, C['paper'], C['ink'], rx=5)
    for i, (x, y) in enumerate([(28, 30), (139, 30)]):
        s.box(x, y, 103, 52, None, [], kind='idle')
        s.box(x + 4, y + 4, 52, 20, None, ['out-of-order'], kind='work', size=5.6)
        s.box(x + 4, y + 27, 52, 20, None, ['branch pred.'], kind='work', size=5.6)
        s.box(x + 60, y + 4, 39, 43, None, ['ALUs', 'SIMD'], kind='run', size=5.6)
    s.box(28, 88, 214, 26, None, ['L2 per core, large shared L3 (tens of MB on desktop)'], kind='lock', size=6)
    s.box(28, 118, 214, 30, None, ['memory controller: ~100 ns latency, tens of GB/s'], kind='idle', size=6)
    label(s, 135, 168, 'Each thread runs as fast as possible: caches, speculation and', size=6.4)
    label(s, 135, 177, 'reordering keep the pipeline busy while it waits for memory.', size=6.4)
    label(s, 135, 192, 'Few threads, each one fast.', size=6.6, fill=C['ink'], weight=700)
    # GPU
    s.text(420, 14, 'GPU: many simple lanes, latency hidden', size=7.6, weight=700)
    s.rect(300, 22, 240, 132, C['paper'], C['ink'], rx=5)
    for r in range(4):
        for c in range(4):
            x, y = 306 + c * 58, 28 + r * 22
            s.rect(x, y, 54, 19, C['teal_bg'], C['teal'], rx=2)
            for k in range(8):
                s.rect(x + 3 + k * 6.2, y + 3, 4.6, 13, C['paper'], C['teal'], sw=0.5, rx=0.8)
    s.box(306, 118, 228, 30, None, ['L2 a few MB, DRAM: ~500 ns latency, 100s of GB/s'], kind='idle', size=6)
    label(s, 420, 168, 'While one warp waits for memory, the scheduler issues', size=6.4)
    label(s, 420, 177, 'from another: thousands of threads in flight hide the wait.', size=6.4)
    label(s, 420, 192, 'Many threads, each one slow.', size=6.6, fill=C['ink'], weight=700)
    return s.render()


# ---------------------------------------------------------------- 1.2 running example
@fig('pipeline')
def _():
    s = Svg(560, 168, 'f12', 'The running example: one camera frame from the NV12 buffer through preprocessing into TensorRT')
    y = 42
    boxes = [
        (8, 'Camera + ISP', ['1920 x 1080 NV12', '30 fps, 3.11 MB'], 'idle'),
        (118, 'Frame buffer', ['dma-buf / NvBufSurface', 'in shared DRAM'], 'work'),
        (228, 'Preprocess kernel', ['resize 2:1, NV12 to RGB,', 'normalise, FP16 CHW'], 'run'),
        (338, 'TensorRT engine', ['detector, FP16/INT8', 'GPU (or DLA)'], 'lock'),
        (448, 'Decode + NMS', ['boxes, scores', 'to fusion'], 'ok'),
    ]
    for x, t, rows, k in boxes:
        s.box(x, y, 104, 48, t, rows, kind=k, size=6.1)
    for x in (112, 222, 332, 442):
        arrow(s, x, y + 24, x + 6, y + 24, 'k')
    s.text(280, 18, 'Same CUDA stream, no copies, no host round trip', size=7, weight=700, fill=C['teal_d'])
    s.path('M170,36 C170,26 390,26 390,36', C['teal'], 0.9, dash='3 2')
    # budget bar
    s.text(10, 118, 'Budget per frame (33 ms at 30 fps), GPU part on Orin:', size=6.6, weight=700, anchor='start')
    x0, x1 = 10, 550
    s.rect(x0, 124, x1 - x0, 14, C['grey_bg'], C['line'], rx=2)
    def seg(a, b, txt, kind):
        fill, stroke, tc = KIND[kind]
        s.rect(x0 + a, 124, b - a, 14, fill, stroke, rx=2)
        s.text(x0 + (a + b) / 2, 133.5, txt, size=5.8, fill=tc)
    seg(0, 26, 'pre', 'run')
    seg(26, 190, 'detector: a few ms (Edge AI chapter)', 'lock')
    seg(190, 214, 'post', 'ok')
    s.text(x0 + 300, 133.5, 'rest of the frame: other networks, tracking, display', size=5.8, fill=C['muted'])
    label(s, 10, 152, 'Preprocessing should cost tens of microseconds; a naive port costs half a millisecond or more (Chapter 6).',
          anchor='start', size=6.2)
    return s.render()


# ---------------------------------------------------------------- 2.1 hierarchy
@fig('hierarchy')
def _():
    s = Svg(560, 230, 'f21', 'Software hierarchy (grid, block, warp, thread) mapped to hardware (GPU, SM, scheduler, lane)')
    s.text(140, 14, 'What you write', size=7.6, weight=700)
    s.text(420, 14, 'Where it runs', size=7.6, weight=700)
    # grid of blocks
    s.rect(14, 24, 252, 120, C['paper'], C['ink'], rx=5)
    s.text(20, 34, 'grid: gridDim = (30, 68) blocks', size=6.2, anchor='start', fill=C['ink'], weight=700)
    for r in range(3):
        for c in range(6):
            kind = 'run' if (r, c) == (1, 2) else 'idle'
            fill, stroke, _ = KIND[kind]
            s.rect(22 + c * 40, 40 + r * 32, 36, 28, fill, stroke, rx=2)
            if (r, c) != (1, 2):
                s.text(40 + c * 40, 57 + r * 32, f'({c},{r})', size=5.4, fill=C['muted'])
    s.text(120, 86, 'block', size=5.6, fill=C['teal_d'], weight=700)
    s.text(120, 93, '(2,1)', size=5.4, fill=C['teal_d'])
    # zoom of block
    s.rect(14, 152, 252, 70, C['teal_bg'], C['teal'], rx=5)
    s.text(20, 162, 'block: blockDim = (32, 8) = 256 threads = 8 warps', size=6.2, anchor='start', fill=C['teal_d'], weight=700)
    for w in range(8):
        x = 20 + (w % 4) * 61
        yy = 168 + (w // 4) * 26
        s.rect(x, yy, 58, 22, C['paper'], C['teal'], rx=2)
        for l in range(16):
            s.rect(x + 2 + l * 3.4, yy + 2, 2.6, 8, C['teal'], C['teal'], sw=0.3, rx=0.4)
        s.text(x + 29, yy + 19, f'warp {w}: 32 thr', size=5.2, fill=C['teal_d'])
    s.path('M102,100 L14,152', C['teal'], 0.7, dash='2 2')
    s.path('M138,100 L266,152', C['teal'], 0.7, dash='2 2')
    # hardware
    s.rect(296, 24, 252, 120, C['paper'], C['ink'], rx=5)
    s.text(302, 34, 'GPU (Orin): 16 SMs, blocks are dealt out to SMs', size=6.2, anchor='start', fill=C['ink'], weight=700)
    for i in range(16):
        x = 304 + (i % 8) * 30
        yy = 42 + (i // 8) * 46
        kind = 'run' if i == 5 else 'work'
        fill, stroke, tc = KIND[kind]
        s.rect(x, yy, 27, 40, fill, stroke, rx=2)
        s.text(x + 13.5, yy + 22, f'SM{i}', size=5.4, fill=tc)
    s.rect(304, 133, 236, 9, C['grey_bg'], C['line'], rx=1)
    s.text(422, 140, 'L2 cache 4 MB, shared by all SMs', size=5.2, fill=C['muted'])
    s.rect(296, 152, 252, 70, C['teal_bg'], C['teal'], rx=5)
    s.text(302, 162, 'SM: 4 partitions, each with a warp scheduler', size=6.2, anchor='start', fill=C['teal_d'], weight=700)
    for p in range(4):
        x = 302 + p * 61
        s.rect(x, 168, 58, 48, C['paper'], C['teal'], rx=2)
        s.text(x + 29, 177, f'scheduler {p}', size=5.4, fill=C['teal_d'], weight=700)
        s.text(x + 29, 186, f'warps {p}, {p+4}, ...', size=5.2, fill=C['muted'])
        for l in range(8):
            s.rect(x + 4 + l * 6.4, 192, 5, 8, C['teal'], C['teal'], sw=0.3, rx=0.5)
        s.text(x + 29, 211, '1 warp instr. per clock', size=5, fill=C['muted'])
    s.path('M454,82 L296,152', C['teal'], 0.7, dash='2 2')
    s.path('M481,82 L548,152', C['teal'], 0.7, dash='2 2')
    arrow(s, 268, 96, 294, 96, 't', 1.2)
    s.text(281, 90, 'block', size=5.4, fill=C['teal_d'])
    s.text(281, 108, 'to SM', size=5.4, fill=C['teal_d'])
    arrow(s, 268, 190, 294, 190, 't', 1.2)
    s.text(281, 184, 'warp', size=5.4, fill=C['teal_d'])
    s.text(281, 202, 'to sched.', size=5.4, fill=C['teal_d'])
    return s.render()


# ---------------------------------------------------------------- 2.2 inside an SM
@fig('sm')
def _():
    s = Svg(560, 236, 'f22', 'Inside one Ampere SM as in Orin: four partitions sharing L1 and shared memory')
    s.rect(10, 8, 540, 222, C['paper'], C['ink'], rx=6)
    s.text(280, 21, 'Streaming multiprocessor (sm_87): 128 FP32 lanes, 4 tensor cores, 48 resident warps max', size=7.2, weight=700)
    for p in range(4):
        x = 18 + p * 133
        s.rect(x, 28, 127, 140, C['grey_bg'], C['line'], rx=4)
        s.box(x + 4, 32, 119, 22, None, ['warp scheduler + dispatch (1 instr/clk)'], kind='work', size=5.6)
        s.box(x + 4, 57, 119, 20, None, ['register file 64 KB (16 K x 32 bit)'], kind='lock', size=5.6)
        s.box(x + 4, 80, 58, 40, 'FP32', ['16 lanes'], kind='run', size=5.4, tsize=6)
        s.box(x + 65, 80, 58, 40, 'FP32/INT32', ['16 lanes'], kind='run', size=5.4, tsize=6)
        s.box(x + 4, 123, 58, 20, None, ['tensor core'], kind='ok', size=5.6)
        s.box(x + 65, 123, 28, 20, None, ['SFU'], kind='idle', size=5.4)
        s.box(x + 95, 123, 28, 20, None, ['LD/ST'], kind='idle', size=5.4)
        s.text(x + 63, 157, f'partition {p}: up to 12 warps', size=5.6, fill=C['muted'])
    s.box(18, 174, 524, 24, None, ['192 KB combined L1 data cache / shared memory (up to 164 KB shared), texture units'],
          kind='wait', size=6.2)
    s.box(18, 202, 524, 22, None, ['to the 4 MB L2 and the SoC memory controller (LPDDR5, 204.8 GB/s shared with CPU, DLA, ISP...)'],
          kind='idle', size=6.2)
    return s.render()


# ---------------------------------------------------------------- 2.2b real die shot (GP102, CC0)
@fig('die')
def _():
    """Fritzchens Fritz's CC0 photo of a GP102 die (book/img/gpu-cuda/gp102-die.jpg, -gpc.jpg) with our labels.
    Region boxes are in the coordinates of a 1375 x 1105 preview of the whole die; the GPC inset crops preview
    x 85..440, y 75..458 (level-1 pixels 340..1760, 300..1832)."""
    s = Svg(560, 290, 'f22b', 'Microscope photo of a delayered NVIDIA GP102 GPU die with six GPCs, the L2 and ROP band, the central '
            'crossbar, memory interfaces on three edges and I/O on the right; inset: one GPC with its five SM tiles.')
    DX, DY, DW = 6, 24, 318
    k = DW / 1375

    def die(x0, y0, x1, y1):
        return DX + x0 * k, DY + y0 * k, (x1 - x0) * k, (y1 - y0) * k

    def tag(x, y, t, col=C['ink'], size=6.0, anchor='middle'):
        w = len(t) * size * 0.52 + 6
        x0 = x - w / 2 if anchor == 'middle' else x - 3
        s.rect(x0, y - size - 1.2, w, size + 4, '#ffffff', col, sw=0.6, rx=2, extra=' fill-opacity="0.9"')
        s.text(x, y + 0.4, t, size=size, fill=col, anchor=anchor, weight=600)

    s.text(DX, 14, 'GP102 (Pascal, 471 mm², 30 SMs): the whole die', size=7.0, weight=700, anchor='start')
    s.raw(f'<image href="../img/gpu-cuda/gp102-die.jpg" x="{DX}" y="{DY}" width="{DW}" height="{1105 * k:.1f}"/>')
    gpcs = [(85, 75, 440, 458), (530, 75, 870, 458), (875, 75, 1222, 458),
            (85, 650, 440, 1035), (530, 650, 870, 1035), (875, 650, 1222, 1035)]
    for g in gpcs:
        x, y, w, h = die(*g)
        s.rect(x, y, w, h, 'none', '#ffffff', sw=1.1, rx=1, extra=' stroke-dasharray="3 2"')
        tag(x + w / 2, y + h / 2 + 3, 'GPC')
    for b in [(95, 462, 460, 646), (850, 462, 1222, 646)]:
        x, y, w, h = die(*b)
        s.rect(x, y, w, h, 'none', C['teal'], sw=1.2, rx=1)
        tag(x + w / 2, y + h / 2 + 3, 'L2 slices + ROPs', col=C['teal_d'])
    x, y, w, h = die(462, 430, 848, 676)
    s.rect(x, y, w, h, 'none', C['violet'], sw=1.2, rx=1)
    tag(x + w / 2, y + h / 2 + 3, 'crossbar, front end', col=C['violet'])
    for b in [(112, 4, 1198, 52), (100, 1054, 1202, 1101), (4, 60, 62, 1045)]:
        x, y, w, h = die(*b)
        s.rect(x, y, w, h, 'none', C['amber'], sw=1.2, rx=1)
    tag(DX + 655 * k, DY + 34 * k, 'GDDR5X memory interfaces (also left and bottom edge)', col=C['amber_d'], size=5.6)
    x, y, w, h = die(1228, 60, 1372, 1050)
    s.rect(x, y, w, h, 'none', C['red'], sw=1.2, rx=1)
    s.raw(f'<g transform="translate({x + w / 2 + 2:.1f},{y + h / 2:.1f}) rotate(-90)">')
    tag(0, 0, 'PCIe, display, video, misc', col=C['red'], size=5.6)
    s.raw('</g>')

    # inset: one GPC
    IX, IY, IW = 356, 24, 196
    ki = IW / 355
    s.text(IX, 14, 'One GPC, enlarged: five copies of one SM', size=7.0, weight=700, anchor='start')
    s.raw(f'<image href="../img/gpu-cuda/gp102-gpc.jpg" x="{IX}" y="{IY}" width="{IW}" height="{IW * 971 / 900:.1f}"/>')
    gx, gy, gw, gh = die(*gpcs[0])
    s.line(gx + gw, gy, IX, IY, C['muted'], 0.6, dash='2 2')
    s.line(gx + gw, gy + gh, IX, IY + 383 * ki, C['muted'], 0.6, dash='2 2')
    sms = [(86, 77, 199, 193), (199, 77, 311, 193), (311, 77, 424, 193), (86, 336, 199, 457), (199, 336, 311, 457)]
    for n, (x0, y0, x1, y1) in enumerate(sms, 1):
        x, y = IX + (x0 - 85) * ki, IY + (y0 - 75) * ki
        w, h = (x1 - x0) * ki, (y1 - y0) * ki
        s.rect(x + 1, y + 1, w - 2, h - 2, 'none', '#ffffff', sw=1.3, rx=1)
        tag(x + w / 2, y + h / 2 + 3, f'SM {n}')
    s.lines(IX, 250, ['Each SM tile has four quadrants, the SM\'s', 'four partitions. The regular blue arrays are',
                      'SRAM: register files and caches.'], size=6.0, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2.4 warp stepper
SASS = [
    ('LDG.E R0, [R2.64]', 'load x for all 32 lanes'),
    ('BSSY B0, `(.L_x_80)', 'remember where to reconverge'),
    ('FSETP.GT.AND P0, PT, R0, RZ, PT', 'P0 = (x > 0) per lane'),
    ('@!P0 FFMA R5, -R0, R0, -RZ', 'else-branch, predicated'),
    ('@!P0 BRA `(.L_x_81)', 'P0-false lanes jump ahead'),
    ('MUFU.RSQ R5, R0  ...  FADD R5, R0, R0', 'if-branch: sqrt, x2'),
    ('BSYNC B0', 'wait until all lanes arrive'),
    ('STG.E [R2.64], R5', 'store for all 32 lanes'),
]


@fig('warp')
def _():
    s = Svg(560, 214, 'f23', 'One warp executing an if/else: active lanes per instruction', svg_id='warp')
    s.raw('<style>#warp [data-step]:not(.on){opacity:0}</style>')
    s.text(10, 14, 'x per lane (lanes 0-31)', size=6.6, weight=700, anchor='start')
    xs = [3.1, -1.2, 0.5, 2.0, -0.3, 4.4, 1.1, -2.5, 0.9, 1.6, -0.8, 2.2, 3.3, -1.9, 0.2, 1.4,
          -0.6, 2.7, 1.9, -3.1, 0.7, 2.4, -1.4, 1.2, 3.8, -0.9, 0.4, 1.8, -2.2, 2.9, 1.5, -0.4]
    pos = [v > 0 for v in xs]
    cw, x0, y0 = 16.4, 10, 20
    for i, v in enumerate(xs):
        s.rect(x0 + i * cw, y0, cw - 1.6, 16, C['paper'], C['line'], rx=1.5)
        s.text(x0 + i * cw + (cw - 1.6) / 2, y0 + 11, f'{v:g}', size=5, fill=C['ink'])
    # active-lane rows per step
    rows = {1: [True] * 32, 2: [True] * 32, 3: [not p for p in pos], 4: pos, 5: [True] * 32, 6: [True] * 32}
    titles = {1: 'all 32 lanes active: load x', 2: 'all lanes compute P0 = x > 0',
              3: f'else-branch: {32 - sum(pos)} lanes active, {sum(pos)} masked', 4: f'if-branch: {sum(pos)} lanes active, {32 - sum(pos)} masked',
              5: 'BSYNC: lanes reconverge', 6: 'all 32 lanes store'}
    for st, act in rows.items():
        s.g(st)
        for i, a in enumerate(act):
            kind = ('run' if a else 'idle')
            fill, stroke, _ = KIND[kind]
            s.rect(x0 + i * cw, y0 + 20, cw - 1.6, 12, fill, stroke, rx=1.5)
        s.text(10, y0 + 46, titles[st], size=6.6, weight=700, anchor='start', fill=C['teal_d'])
        s.end()
    s.text(10, 84, 'SASS for sm_87 (from ptxas, the slow-path call of sqrtf left out)', size=6.6, weight=700, anchor='start')
    hl = {1: [0], 2: [1, 2], 3: [3, 4], 4: [5], 5: [6], 6: [7]}
    for i, (ins, note) in enumerate(SASS):
        yy = 92 + i * 14
        for st, lines in hl.items():
            if i in lines:
                s.g(st)
                s.rect(8, yy - 1, 544, 13, C['teal_bg'], C['teal'], sw=0.6, rx=2)
                s.end()
        s.text(14, yy + 8.5, ins, size=6.2, anchor='start', mono=True, fill=C['ink'])
        s.text(300, yy + 8.5, note, size=6.2, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.1 memory hierarchy
@fig('memory')
def _():
    s = Svg(560, 214, 'f31', 'GPU memory hierarchy on Orin: size, scope, latency and bandwidth per level')
    rows = [
        ('Registers', 'private to a thread', '64 KB per partition, 256 KB per SM', 'operand read every cycle (dependent result ~4 cycles)', 'run', 420),
        ('Shared memory', 'shared by one block', 'up to 164 KB per SM (carved out of L1)', '~25-30 cycles, 32 banks x 4 B per cycle', 'ok', 420),
        ('L1 / texture cache', 'per SM, automatic', '192 KB minus the shared carve-out', '~30-40 cycles, 128 B per cycle', 'wait', 420),
        ('L2 cache', 'whole GPU, coherence point', '4 MB', '~200-300 cycles', 'lock', 420),
        ('DRAM (LPDDR5)', 'whole SoC', '32 or 64 GB, shared with CPU, DLA, ISP, display', '~500+ cycles, 204.8 GB/s peak', 'idle', 420),
    ]
    y = 14
    for name, scope, size, lat, kind, w in rows:
        x = 30
        fill, stroke, tc = KIND[kind]
        s.rect(x, y, w, 30, fill, stroke, rx=3)
        s.text(x + 8, y + 13, name, size=7, weight=700, anchor='start', fill=tc)
        s.text(x + 8, y + 24, scope, size=6, anchor='start', fill=C['muted'])
        s.text(x + w - 6, y + 13, size, size=5.9, anchor='end', fill=C['ink'])
        s.text(x + w - 6, y + 24, lat, size=5.9, anchor='end', fill=C['muted'])
        y += 36
    arrow(s, 470, 22, 470, 186, 'a')
    s.text(478, 30, 'larger,', size=6.2, anchor='start', fill=C['muted'])
    s.text(478, 39, 'slower,', size=6.2, anchor='start', fill=C['muted'])
    s.text(478, 48, 'more shared', size=6.2, anchor='start', fill=C['muted'])
    s.text(478, 172, 'latencies are', size=6, anchor='start', fill=C['muted'])
    s.text(478, 180, 'approximate', size=6, anchor='start', fill=C['muted'])
    s.text(478, 188, '(microbenchmarks)', size=6, anchor='start', fill=C['muted'])
    s.text(240, 206, 'Local memory (spills, big per-thread arrays) is private but lives in DRAM, cached in L1/L2.', size=6.2,
           fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 3.2 coalescing explorer (dynamic)
@fig('coalesce')
def _():
    s = Svg(560, 200, 'f32', 'Interactive: addresses of one warp mapped to 32-byte sectors or to shared-memory banks', svg_id='coal')
    s.raw('<g id="coal-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 3.3 transpose tile
@fig('transpose')
def _():
    s = Svg(560, 182, 'f33', 'Reading a column of a 32 x 32 shared tile: one bank without padding, all banks with one padding column')
    for k, (pad, title) in enumerate([(0, 'float tile[32][32]: column read = 32-way conflict'),
                                      (1, 'float tile[32][33]: column read = conflict-free')]):
        ox = 14 + k * 278
        s.text(ox + 128, 14, title, size=6.8, weight=700, fill=C['red'] if pad == 0 else C['green_d'])
        n = 12
        cs = 10.5
        for r in range(n):
            for c in range(n + pad):
                bank = (r * (32 + pad) + c) % 32
                col = c == 3 and c < n
                fill = C['red_bg'] if (col and pad == 0) else C['green_bg'] if col else (C['grey_bg'] if c < n else C['paper'])
                stroke = C['red'] if (col and pad == 0) else C['green'] if col else C['line']
                s.rect(ox + 20 + c * cs * 1.7, 24 + r * cs, cs * 1.7 - 1, cs - 1, fill, stroke, sw=0.5, rx=0.8)
                s.text(ox + 20 + c * cs * 1.7 + cs * 0.85 - 0.5, 24 + r * cs + 7.2, str(bank), size=4.6,
                       fill=C['ink'] if col else C['muted'])
            s.text(ox + 14, 24 + r * cs + 7.2, f'r{r}', size=4.6, anchor='end', fill=C['muted'])
        s.text(ox + 128, 160, 'numbers = bank of each word; highlighted = column 3 read by lanes 0..31', size=5.8, fill=C['muted'])
        s.text(ox + 128, 170, '(12 of 32 rows and columns drawn)', size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.5 roofline
@fig('roofline')
def _():
    import math
    s = Svg(560, 250, 'f35', 'Roofline of the Orin GPU with the chapter kernels placed by arithmetic intensity')
    X0, X1, Y0, Y1 = 60, 520, 214, 18
    lx0, lx1 = math.log10(0.1), math.log10(1000)
    ly0, ly1 = math.log10(10), math.log10(60000)
    fx = lambda v: X0 + (math.log10(v) - lx0) / (lx1 - lx0) * (X1 - X0)
    fy = lambda v: Y0 - (math.log10(v) - ly0) / (ly1 - ly0) * (Y0 - Y1)
    s.line(X0, Y0, X1, Y0, C['muted'], 0.8)
    s.line(X0, Y0, X0, Y1, C['muted'], 0.8)
    for v in (0.1, 1, 10, 100, 1000):
        s.line(fx(v), Y0, fx(v), Y0 + 3, C['muted'], 0.7)
        s.text(fx(v), Y0 + 11, f'{v:g}', size=6, fill=C['muted'])
    for v in (10, 100, 1000, 10000):
        s.line(X0 - 3, fy(v), X0, fy(v), C['muted'], 0.7)
        s.line(X0, fy(v), X1, fy(v), C['line'], 0.4, dash='2 3')
        s.text(X0 - 5, fy(v) + 2, f'{v:g}', size=6, anchor='end', fill=C['muted'])
    s.text((X0 + X1) / 2, Y0 + 24, 'arithmetic intensity (FLOP per byte of DRAM traffic, log)', size=6.6, fill=C['ink'])
    s.raw(f'<text x="16" y="{(Y0+Y1)/2}" transform="rotate(-90 16 {(Y0+Y1)/2})" text-anchor="middle" font-family="Inter, system-ui, sans-serif" '
          f'font-size="6.6" fill="{C["ink"]}">attainable GFLOP/s (log)</text>')
    BW = 204.8
    for peak, name, col in [(5320, 'FP32 CUDA cores 5.3 TFLOP/s', C['teal']), (42500, 'FP16 tensor cores 42.5 TFLOP/s (dense)', C['green'])]:
        ridge = peak / BW
        s.line(fx(0.1), fy(BW * 0.1), fx(ridge), fy(peak), C['ink'], 1.2)
        s.line(fx(ridge), fy(peak), fx(1000), fy(peak), col, 1.4)
        s.text(fx(1000) - 4, fy(peak) - 4, name, size=6.2, anchor='end', fill=col, weight=700)
        s.line(fx(ridge), fy(peak), fx(ridge), Y0, col, 0.6, dash='2 2')
        s.text(fx(ridge) + 3, Y0 - 4, f'ridge {ridge:.0f}', size=5.8, anchor='start', fill=col)
    s.text(fx(0.12), fy(700), 'DRAM roof: 204.8 GB/s x intensity', size=6.2, fill=C['ink'], weight=700, anchor='start')
    pts = [(0.25, 0.25 * 150, 'reduction, histogram', 'r'), (2.8, 2.8 * 150, 'preprocess v3', 't'),
           (8, 8 * 150, 'matmul tiled 32', 'm'), (16, 16 * 150, 'matmul 64x64 register tile', 'm'),
           (170, 26000, 'tensor-core GEMM (library, large N)', 'g')]
    offs = {'reduction, histogram': (6, 8), 'preprocess v3': (6, 8), 'matmul tiled 32': (6, 8),
            'matmul 64x64 register tile': (6, 8), 'tensor-core GEMM (library, large N)': (6, 10)}
    for ai, perf, name, col in pts:
        c = AC[col]
        s.circle(fx(ai), fy(perf), 3, fill=c, stroke=c)
        dx, dy = offs[name]
        s.text(fx(ai) + dx, fy(perf) + dy, name, size=6, anchor='start' if dx > 0 else 'end', fill=c)
    return s.render()


# ---------------------------------------------------------------- 4.1 latency hiding (dynamic)
@fig('latency')
def _():
    s = Svg(560, 210, 'f41', 'Interactive: warps on one scheduler hiding memory latency', svg_id='lat')
    s.raw('<g id="lat-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 4.2 occupancy (dynamic)
@fig('occupancy')
def _():
    s = Svg(560, 170, 'f42', 'Interactive: resident warps per SM and which resource limits them (sm_87)', svg_id='occ')
    s.raw('<g id="occ-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 5.3 streams timeline
@fig('streams')
def _():
    s = Svg(560, 236, 'f53', 'Copies and kernels of four frames: one stream versus two streams with pinned memory on a discrete GPU')
    s.text(10, 13, 'One stream: copy in, compute, copy out, one frame after the other', size=6.8, weight=700, anchor='start')
    t = Timeline(s, ['H2D copy', 'kernels', 'D2H copy'], x0=62, y0=20, lane_h=16, gap=4, t0=0, t1=16, x1=550)
    T = 0
    for f in range(3):
        t.seg(0, T, T + 1.25, f'in {f}', 'wait'); T += 1.25
        t.seg(1, T, T + 2.5, f'frame {f}', 'run'); T += 2.5
        t.seg(2, T, T + 0.6, f'o{f}', 'ok'); T += 0.6
    t.mark(2, 3 * 4.35, '3 frames', C['red'], above=False)
    s.text(10, 103, 'Two streams: copy engine and SMs work on different frames at the same time', size=6.8, weight=700, anchor='start')
    t2 = Timeline(s, ['H2D copy', 'kernels s0', 'kernels s1', 'D2H copy'], x0=62, y0=110, lane_h=16, gap=4, t0=0, t1=16, x1=550)
    starts = []
    T = 0
    k_free = 0
    for f in range(5):
        a = f * 1.25
        t2.seg(0, a, a + 1.25, f'in {f}', 'wait')
        ks = max(a + 1.25, k_free if f >= 2 else 0)
        lane = 1 + f % 2
        ks = max(a + 1.25, k_free)
        t2.seg(lane, ks, ks + 2.5, f'frame {f}', 'run')
        k_free = ks + 2.5
        t2.seg(3, ks + 2.5, ks + 3.1, f'o{f}', 'ok')
        starts.append(ks + 3.1)
    t2.mark(3, starts[-1], '5 frames', C['green_d'], above=True)
    t2.axis([0, 2, 4, 6, 8, 10, 12, 14, 16], ' ms', y=t2.bottom() + 6)
    s.text(10, 222, 'Kernels of one GPU still run one after another when each fills the GPU; the gain is that copies overlap '
           'with compute.', size=6.2, anchor='start', fill=C['muted'])
    s.text(10, 231, 'On Orin the copies disappear altogether: CPU and GPU share DRAM (Chapter 11).', size=6.2, anchor='start',
           fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.1 thread mapping
@fig('mapping')
def _():
    s = Svg(560, 200, 'f61', 'Which output pixels the 32 lanes of one warp handle in versions v1, v2 and v3')
    cs = 7
    cols, rows = 40, 12
    titles = [('v1: one thread per row', 'lanes walk down: 32 rows, x = 0, 1, 2, ... in a loop', 'r'),
              ('v2: one thread per pixel', 'lanes side by side: 32 neighbouring pixels', 't'),
              ('v3: one thread per 4 pixels', '32 lanes cover 128 pixels with 64-bit accesses', 'g')]
    for k, (t, sub, col) in enumerate(titles):
        ox = 8 + k * 184
        s.text(ox + 88, 12, t, size=6.8, weight=700, fill=AC[col])
        s.text(ox + 88, 21, sub, size=5.6, fill=C['muted'])
        for r in range(rows):
            for c in range(24):
                hit = (k == 0 and c == 0) or (k == 1 and r == 2 and c < 24) or (k == 2 and r == 2)
                fill = {0: C['red_bg'], 1: C['teal_bg'], 2: C['green_bg']}[k] if hit else C['grey_bg']
                stroke = AC[col] if hit else C['line']
                s.rect(ox + 4 + c * cs, 28 + r * cs, cs - 0.8, cs - 0.8, fill, stroke, sw=0.4, rx=0.6)
        if k == 0:
            s.line(ox + 4 + cs / 2, 28, ox + 4 + cs / 2, 28 + rows * cs, AC['r'], 1.0)
            s.text(ox + 16, 28 + rows * cs + 9, 'lane i = row i (rows 0..31, 12 drawn)', size=5.4, anchor='start', fill=AC['r'])
            arrow(s, ox + 16, 30, ox + 50, 30, 'r', 0.8)
            s.text(ox + 54, 32, 'loop over x', size=5.4, anchor='start', fill=AC['r'])
        if k == 1:
            s.text(ox + 88, 28 + rows * cs + 9, 'lane i = pixel x0 + i (24 of 32 drawn)', size=5.4, fill=AC['t'])
        if k == 2:
            for q in range(6):
                s.rect(ox + 4 + q * 4 * cs, 28 + 2 * cs, 4 * cs - 0.8, cs - 0.8, 'none', C['green_d'], sw=1.0, rx=0.8)
            s.text(ox + 88, 28 + rows * cs + 9, 'lane i = pixels 4i..4i+3 (6 lanes drawn)', size=5.4, fill=AC['g'])
    # memory consequences
    s.text(10, 134, 'Luma bytes one load instruction of the warp touches (each square a 32-byte sector):', size=6.4,
           weight=700, anchor='start')
    rows_ = [('v1', 32, 'r', '32 sectors, 1 useful byte each (3%): 32 transactions per instruction'),
             ('v2', 2, 't', '2 sectors (64 B) for 32 bytes; the neighbour load hits the same sectors in L1'),
             ('v3', 8, 'g', '8 sectors, all 256 bytes used, one 64-bit load per lane per row')]
    for i, (n, k, col, txt) in enumerate(rows_):
        y = 142 + i * 18
        s.text(10, y + 9, n, size=6.4, weight=700, anchor='start', fill=AC[col])
        for j in range(32):
            on = j < k
            s.rect(28 + j * 7.2, y, 6.4, 11, C['paper'] if not on else {0: C['red_bg'], 1: C['teal_bg'], 2: C['green_bg']}[i],
                   AC[col] if on else C['line'], sw=0.5, rx=0.6)
        s.text(266, y + 8.5, txt, size=5.9, anchor='start', fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 6.6 results
@fig('results')
def _():
    s = Svg(560, 168, 'f66', 'Estimated GPU time per frame of the preprocessing versions on Orin, with DRAM traffic')
    data = [('v0  three kernels, FP32 intermediates', 468, '68.5 MB', 'r'),
            ('v1  fused, one thread per row', 1535, '6.2 MB', 'r'),
            ('v2  fused, one thread per pixel', 58, '6.2 MB', 'm'),
            ('v3  2:1 specialised, 64-bit accesses', 46, '6.2 MB', 't'),
            ('     memory floor (6.24 MB at 150 GB/s)', 42, '', 'g')]
    import math
    X0, X1 = 196, 500
    f = lambda v: X0 + math.log10(v / 10) / math.log10(2000 / 10) * (X1 - X0)
    for v in (10, 30, 100, 300, 1000):
        s.line(f(v), 12, f(v), 128, C['line'], 0.5, dash='2 3')
        s.text(f(v), 138, f'{v} µs', size=6, fill=C['muted'])
    for i, (name, v, mb, col) in enumerate(data):
        y = 16 + i * 22
        s.text(10, y + 9, name, size=6.4, anchor='start', fill=C['ink'], weight=700 if i < 4 else 400)
        c = AC[col]
        s.rect(X0, y, f(v) - X0, 13, {'r': C['red_bg'], 'm': C['amber_bg'], 't': C['teal_bg'], 'g': C['green_bg']}[col], c, rx=2)
        tv = f'~{v / 1000:.1f} ms' if v >= 1000 else f'~{v} µs'
        s.text(f(v) + 4, y + 9.5, tv + (f'  ·  {mb} DRAM' if mb else ''), size=6.2, anchor='start', fill=c)
    s.text(10, 152, 'Model, not measurement: DRAM bytes / 150 GB/s, issue slots from the real SASS counts, 4 µs per launch '
           '(experiments/numbers.py).', size=6, anchor='start', fill=C['muted'])
    s.text(10, 161, 'Log scale. bench_preprocess.cu measures the same kernels with CUDA events on a board.', size=6,
           anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 reductions
@fig('reduction')
def _():
    s = Svg(560, 226, 'f71', 'Three ways to sum 16 values: interleaved and sequential addressing in shared memory, and warp shuffles')
    n, cw = 16, 9.6
    panels = [('interleaved: if (t % (2s) == 0)', 'r', [1, 2, 4, 8], lambda i, st: i % (2 * st) == 0, 's = '),
              ('sequential: if (t < s)', 't', [8, 4, 2, 1], lambda i, st: i < st, 's = '),
              ('shuffle: __shfl_down_sync', 'g', [8, 4, 2, 1], lambda i, st: i < st, 'offset ')]
    notes = [['active lanes spread out:', 'every warp keeps issuing,', 'half its lanes idle, then more'],
             ['active lanes packed together:', 'whole warps fall idle early', 'and stop issuing'],
             ['register to register inside a warp:', 'no shared memory, no __syncthreads', '(16 lanes drawn; 32 use 16, 8, 4, 2, 1)']]
    for k, (title, col, strides, act, lab) in enumerate(panels):
        ox = 8 + k * 186
        s.text(ox + n * cw / 2, 12, title, size=6.6, weight=700, fill=AC[col])
        hi, hs = {'r': (C['red_bg'], C['red']), 't': (C['teal_bg'], C['teal']), 'g': (C['green_bg'], C['green'])}[col]
        for lvl in range(5):
            y = 22 + lvl * 34
            for i in range(n):
                if lvl == 0:
                    fill, stroke = C['navy_bg'], C['ink']
                else:
                    on = act(i, strides[lvl - 1])
                    fill, stroke = (hi, hs) if on else (C['grey_bg'], C['line'])
                s.rect(ox + i * cw, y, cw - 1.6, 12, fill, stroke, sw=0.5, rx=1)
            if lvl < 4:
                st = strides[lvl]
                for i in range(n):
                    if act(i, st) and i + st < n:
                        s.line(ox + (i + st) * cw + cw / 2 - 0.8, y + 13, ox + i * cw + cw / 2 - 0.8, y + 33, hs, 0.5)
                s.text(ox + n * cw + 3, y + 25, f'{lab}{st}', size=5.4, anchor='start', fill=C['muted'])
        s.lines(ox + n * cw / 2, 194, notes[k], size=5.8, fill=AC[col])
    return s.render()


# ---------------------------------------------------------------- 8.2 tiling
@fig('tiling')
def _():
    s = Svg(560, 210, 'f82', 'Tiled matrix multiply: a block loads one tile of A and one of B into shared memory and reuses each value T times')
    def mat(x, y, w, h, name, n=8):
        s.rect(x, y, w, h, C['grey_bg'], C['line'], rx=2)
        for i in range(1, n):
            s.line(x + i * w / n, y, x + i * w / n, y + h, C['line'], 0.4)
            s.line(x, y + i * h / n, x + w, y + i * h / n, C['line'], 0.4)
        s.text(x + w / 2, y - 4, name, size=7, weight=700)
    # B on top-right, A left, C bottom right
    mat(220, 18, 120, 72, 'B (K x N)', 8)
    mat(80, 104, 120, 96, 'A (M x K)', 8)
    mat(220, 104, 120, 96, 'C (M x N)', 8)
    # block row/col
    s.rect(80, 104 + 3 * 12, 120, 12, C['teal_bg'], C['teal'], rx=1)
    s.rect(220 + 5 * 15, 18, 15, 72, C['teal_bg'], C['teal'], rx=1)
    s.rect(80 + 2 * 15, 104 + 3 * 12, 15, 12, C['amber_bg'], C['amber'], sw=1.2, rx=1)
    s.rect(220 + 5 * 15, 18 + 2 * 9, 15, 9, C['amber_bg'], C['amber'], sw=1.2, rx=1)
    s.rect(220 + 5 * 15, 104 + 3 * 12, 15, 12, C['green_bg'], C['green'], sw=1.4, rx=1)
    arrow(s, 202, 146, 292, 146, 'a', 0.6, dash='2 2')
    arrow(s, 302, 92, 302, 138, 'a', 0.6, dash='2 2')
    s.text(76, 146, 'block row of A', size=5.6, fill=C['teal_d'], anchor='end')
    s.text(318, 12, 'block column of B', size=5.6, fill=C['teal_d'], anchor='start')
    # explanation
    s.box(360, 18, 192, 60, 'Step k0 (amber tiles)', ['all T x T threads load one element', 'of the A tile and one of the B tile',
                                                      'into shared memory, __syncthreads()'], kind='wait', size=5.8)
    s.box(360, 84, 192, 52, 'Inner loop', ['each thread does T multiply-adds', 'reading the tiles from shared memory,',
                                            '__syncthreads(), next tile pair'], kind='run', size=5.8)
    s.box(360, 142, 192, 58, 'Result (green tile of C)', ['global loads per tile: 2 T² for 2 T³ FLOPs', 'intensity T/4 FLOP per byte (FP32):',
                                                          'T = 32 gives 8, versus 0.25 untiled'], kind='ok', size=5.8)
    return s.render()


# ---------------------------------------------------------------- 10.2 nsys
@fig('nsys')
def _():
    s = Svg(560, 210, 'f102', 'Schematic Nsight Systems view of one frame: what the timeline shows before and after fixing a pipeline')
    for k, (title, y0) in enumerate([('Before: synchronous copy, pageable memory, a sync after every step', 14),
                                     ('After: zero-copy input, one stream, CUDA graph, no host syncs inside the frame', 112)]):
        s.text(10, y0, title, size=6.8, weight=700, anchor='start', fill=C['red'] if k == 0 else C['green_d'])
        t = Timeline(s, ['CPU thread', 'CUDA API', 'GPU'], x0=62, y0=y0 + 6, lane_h=16, gap=6, t0=0, t1=8, x1=550)
        if k == 0:
            t.seg(0, 0.0, 0.3, '', 'work'); t.seg(0, 0.3, 1.6, 'memcpy (pageable)', 'wait')
            t.seg(1, 0.3, 1.6, 'cudaMemcpy', 'wait'); t.seg(2, 0.5, 1.6, 'H2D', 'wait')
            t.seg(1, 1.65, 1.8, '', 'work'); t.seg(2, 1.85, 2.35, 'pre', 'run')
            t.seg(1, 1.85, 2.45, 'sync', 'bad'); t.seg(1, 2.5, 3.3, 'enqueueV3', 'work')
            t.seg(2, 2.9, 6.6, 'engine (many kernels, gaps between launches)', 'lock')
            t.seg(1, 3.35, 6.7, 'cudaStreamSynchronize', 'bad'); t.seg(0, 6.75, 7.6, 'NMS on CPU', 'work')
            t.mark(2, 7.6, 'done 7.6', C['red'], above=False)
        else:
            t.seg(0, 0.0, 0.3, '', 'work'); t.seg(1, 0.3, 0.5, '', 'work')
            t.seg(2, 0.45, 0.8, 'pre', 'run'); t.seg(2, 0.8, 3.9, 'engine (graph: no launch gaps)', 'lock')
            t.seg(2, 3.9, 4.3, 'NMS', 'ok'); t.seg(1, 0.55, 4.3, 'event wait (thread sleeps)', 'idle')
            t.seg(0, 0.35, 4.3, 'free for other work', 'idle'); t.mark(2, 4.3, 'done 4.3', C['green_d'], above=False)
        s.text(10, 204, 'Illustrative layout (not a capture), 8 ms wide. Small unlabelled blocks are buffer mapping and launch calls. '
           'Look for gaps on the GPU row and red blocking calls on the API row.', size=6, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 11.1 Orin memory
@fig('orin')
def _():
    s = Svg(560, 214, 'f111', 'On Orin every engine reads and writes the same DRAM: zero-copy hands buffers over instead of moving them')
    s.rect(10, 140, 540, 58, C['grey_bg'], C['ink'], rx=5)
    s.text(280, 193, 'LPDDR5 DRAM, 204.8 GB/s, shared by all engines', size=7, weight=700)
    bufs = [(30, 'NV12 frame', 'dma-buf fd'), (150, 'FP16 tensor', 'cudaMalloc'), (270, 'engine output', 'cudaMalloc'),
            (390, 'RGBA overlay', 'dma-buf / EGLImage')]
    for x, n, k in bufs:
        s.box(x, 160, 104, 22, None, [f'{n} ({k})'], kind='lock', size=5.8)
    engines = [(18, 'Camera / ISP', 'idle'), (124, 'CPU (Arm)', 'work'), (230, 'GPU (CUDA)', 'run'), (336, 'DLA', 'ok'),
               (442, 'VIC / display', 'idle')]
    for x, n, k in engines:
        s.box(x, 26, 100, 34, n, [], kind=k, size=6.4)
        s.line(x + 50, 60, x + 50, 138, C['line'], 1.0)
    s.text(280, 14, 'Each engine has its own view (IOMMU) of the same physical pages', size=6.8, weight=700)
    arrow(s, 68, 62, 80, 158, 't', 1.1)
    s.text(62, 100, 'writes frame', size=5.8, anchor='end', fill=C['teal_d'])
    arrow(s, 85, 158, 272, 62, 't', 1.1)
    s.text(150, 112, 'GPU maps the same fd', size=5.8, anchor='end', fill=C['teal_d'])
    arrow(s, 286, 62, 200, 158, 't', 1.1)
    arrow(s, 210, 158, 380, 62, 'g', 1.1)
    s.text(330, 122, 'DLA or GPU engine reads', size=5.8, anchor='start', fill=C['green_d'])
    s.text(330, 130, 'the tensor in place', size=5.8, anchor='start', fill=C['green_d'])
    s.text(238, 80, 'GPU writes', size=5.8, anchor='end', fill=C['teal_d'])
    s.text(238, 88, 'the tensor', size=5.8, anchor='end', fill=C['teal_d'])
    s.text(280, 210, 'A cudaMemcpy here would only move bytes from one part of the same DRAM to another: 6.2 MB, ~40 µs, '
           'and bandwidth others need.', size=6, fill=C['red'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8') if (HERE / 'interactive.js').exists() else ''
