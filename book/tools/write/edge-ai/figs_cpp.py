"""Figures of Chapter 12 (C++ inference integration) of ch/edge-ai.html. Imported at the end of figs.py."""
from pathlib import Path
from svglib import Svg, Timeline, C, KIND

HERE = Path(__file__).resolve().parent


def add(FIGS, arrow):
    def fig(name):
        def deco(fn):
            FIGS[name] = fn()
            return fn
        return deco

    @fig('cpp-module')
    def _():
        s = Svg(600, 238, 'f121', 'Structure of a C++ inference module: what happens once at start-up and what happens per frame')
        s.text(14, 18, 'START-UP, ONCE', size=6.8, weight=700, anchor='start', fill=C['muted'])
        boot = [('Read engine file', ['check TRT + GPU', 'version'], 'work'),
                ('Deserialize', ['ICudaEngine', 'weights to GPU'], 'work'),
                ('Contexts + streams', ['one per pipeline', 'instance'], 'work'),
                ('Allocate pools', ['I/O tensors, scratch,', 'pinned results'], 'work'),
                ('Import cameras', ['NvSciBuf / dma-buf', 'as device pointers'], 'work'),
                ('Warm up, capture', ['first enqueue,', 'CUDA graph'], 'ok')]
        x, w, g = 14, 87, 8.4
        for i, (t, rows, k) in enumerate(boot):
            s.box(x + i * (w + g), 26, w, 46, t, rows, kind=k, size=6.0, tsize=6.8)
            if i:
                arrow(s, x + i * (w + g) - g + 0.5, 49, x + i * (w + g) - 0.5, 49, 'a', 0.8)
        s.line(14, 88, 586, 88, C['line'], 0.8, dash='3 3')
        s.text(14, 104, 'PER FRAME, NO ALLOCATION, NO BLOCKING CALL UNTIL THE END', size=6.8, weight=700, anchor='start',
               fill=C['muted'])
        frame = [('Camera buffer', ['NV12 1920×1080', 'fence from ISP'], 'idle'),
                 ('Preprocess', ['kernel: scale,', 'NV12→planar FP16'], 'run'),
                 ('enqueueV3', ['engine kernels', '≈ 8 ms on GPU'], 'run'),
                 ('Decode', ['kernel: threshold,', 'compact ≤ 1024'], 'run'),
                 ('Copy 6–24 KB', ['candidates to', 'pinned memory'], 'run'),
                 ('CPU: top-k, NMS', ['after one event', 'wait'], 'wait')]
        y = 112
        for i, (t, rows, k) in enumerate(frame):
            s.box(x + i * (w + g), y, w, 46, t, rows, kind=k, size=6.0, tsize=6.8)
            if i:
                arrow(s, x + i * (w + g) - g + 0.5, y + 23, x + i * (w + g) - 0.5, y + 23, 't', 0.9)
        # stream bracket under the GPU stages
        x1, x2 = x + (w + g) + 2, x + 5 * (w + g) - g - 2
        s.line(x1, 166, x2, 166, C['teal'], 1.0)
        s.line(x1, 162, x1, 170, C['teal'], 1.0)
        s.line(x2, 162, x2, 170, C['teal'], 1.0)
        s.text((x1 + x2) / 2, 179, 'one CUDA stream: queued in order, CPU returns at once', size=6.4, fill=C['teal_d'])
        s.text(x + 0.5 * w, 179, 'stream waits on', size=6.0, fill=C['muted'])
        s.text(x + 0.5 * w, 187, 'the ISP fence', size=6.0, fill=C['muted'])
        s.text(x + 5 * (w + g) + w / 2, 179, 'cudaEventSynchronize', size=6.0, fill=C['muted'], mono=True)
        s.text(x + 5 * (w + g) + w / 2, 187, 'or a host callback', size=6.0, fill=C['muted'])
        s.rect(14, 200, 572, 30, '#f6f8fb', C['line'], rx=3)
        s.text(300, 212, 'Owned by the module: engine (shared, read-only) · execution context per stream · buffer pool with N slots',
               size=6.4, fill=C['ink'])
        s.text(300, 223, 'Passed in per frame: buffer handle, exposure timestamp, fence.  Passed out: detections + stage timestamps.',
               size=6.4, fill=C['muted'])
        return s.render()

    @fig('cpp-decode')
    def _():
        s = Svg(600, 176, 'f123', 'Post-processing on the GPU: decode and compaction shrink what crosses to the CPU')
        items = [
            (14, 120, 'Raw output maps', ['3 scales, 10 710 locations', '8 class logits + 4 box offsets', 'FP16: 257 KB'], 'idle'),
            (158, 128, 'Decode kernel', ['one thread per location', 'max logit > logit(0.25)?', 'atomicAdd → slot'], 'run'),
            (310, 120, 'Candidate buffer', ['count + up to 1024 boxes', '24 B each: 50–300 used', 'copy count + used part'], 'run'),
            (454, 132, 'CPU: top-k + NMS', ['sort ≤ 1024 by score', 'IoU suppression, per class', '≈ 0.1–0.3 ms'], 'wait'),
        ]
        for x, w, t, rows, k in items:
            s.box(x, 22, w, 64, t, rows, kind=k, size=6.1, tsize=7.0)
        for xa, xb in [(134, 158), (286, 310), (430, 454)]:
            arrow(s, xa + 0.5, 54, xb - 0.5, 54, 't', 1.0)
        s.text(146, 16, 'in place', size=5.9, fill=C['muted'])
        s.text(442, 16, 'D2H or mapped', size=5.9, fill=C['muted'])
        # alternative path
        s.path('M 74 86 C 74 128, 230 128, 290 128', C['amber'], 0.9, arrow='m', dash='3 2')
        s.box(292, 112, 168, 32, 'Alternative: NMS inside the engine', ['EfficientNMS-style layer, fixed 100 boxes out'],
              kind='wait', size=6.0, tsize=6.6)
        s.text(300, 166, 'Without decode on the GPU the CPU would copy and scan all 86 000 class scores per frame;'
                         ' with it, it reads a few kilobytes.', size=6.4, fill=C['ink'])
        return s.render()

    # ---- Figure 12.2: one CPU thread, four cameras, three ways of driving the GPU (illustrative model) ----
    def streams(mode):
        s = Svg(600, 128, f'f122{mode}', 'Timeline of one CPU thread driving the GPU for four cameras: ' +
                {'s': 'synchronous', 'a': 'asynchronous', 'g': 'with CUDA graphs'}[mode])
        tl = Timeline(s, ['CPU thread', 'GPU'], x0=70, y0=14, lane_h=24, gap=10, t0=0, t1=32, x1=588)
        cams = 'ABCD'

        def done(t):
            s.line(tl.x(t), tl.y(0), tl.x(t), tl.y(1) + 24, C['red'], 0.9)
            s.text(tl.x(t) + 4, tl.y(1) + 15, f'done {t:.1f} ms', size=6.4, anchor='start', fill=C['red'], weight=700)
        enq, gpu, post, glaunch, ggpu = 1.5, 5.8, 0.6, 0.05, 5.4
        if mode == 's':
            t = 0
            for c in cams:
                tl.seg(0, t, t + enq, f'{c}', 'work', size=6.0)
                g0 = t + 0.1
                tl.seg(1, g0, g0 + gpu, f'{c}: pre + network + decode', 'run', size=6.0)
                tl.seg(0, t + enq, g0 + gpu, 'blocked in sync', 'wait', size=5.8)
                tl.seg(0, g0 + gpu, g0 + gpu + post, '', 'ok')
                t = g0 + gpu + post
            done(t)
        elif mode == 'a':
            t, gfree = 0, 0
            ends = []
            for c in cams:
                tl.seg(0, t, t + enq, c, 'work', size=6.0)
                g0 = max(t + 0.1, gfree)
                tl.seg(1, g0, g0 + gpu, f'{c}: pre + network + decode', 'run', size=6.0)
                gfree = g0 + gpu
                ends.append(gfree)
                t += enq
            for e in ends:
                tl.seg(0, e, e + post, '', 'ok')
            done(ends[-1] + post)
        else:
            t, gfree = 0, 0
            ends = []
            for c in cams:
                tl.seg(0, t, t + 0.25, '', 'work')
                g0 = max(t + 0.1, gfree)
                tl.seg(1, g0, g0 + ggpu, f'{c}: one graph launch', 'run', size=6.0)
                gfree = g0 + ggpu
                ends.append(gfree)
                t += 0.25
            for e in ends:
                tl.seg(0, e, e + post, '', 'ok')
            done(ends[-1] + post)
        tl.axis(range(0, 33, 4), ' ms', y=tl.bottom() + 6)
        lx = 70
        for k, t in [('work', 'CPU submits work'), ('wait', 'CPU blocked'), ('ok', 'CPU post-processing'), ('run', 'GPU busy')]:
            fill, stroke, tc = KIND[k]
            s.rect(lx, 112, 9, 9, fill, stroke, rx=2)
            s.text(lx + 13, 119.5, t, size=6.3, anchor='start', fill=C['muted'])
            lx += 13 + len(t) * 3.6 + 18
        return s.render()

    FIGS['cpp-streams-s'] = streams('s')
    FIGS['cpp-streams-a'] = streams('a')
    FIGS['cpp-streams-g'] = streams('g')

    s = Svg(600, 190, 'f124', 'Interactive timeline: four cameras inferred one by one or as one batch')
    s.raw('<g id="cb-dyn"></g>')
    FIGS['cpp-batch'] = s.render()
    FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
