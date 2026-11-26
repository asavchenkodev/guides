"""Figures for ch/software-architecture.html (inline SVG). Run through tools/write/assemble.py.

Interactive figures (trig, retry, lat) are SVGs with an empty <g id="...-dyn"> filled by interactive.js; the same JS
models run in node (experiments/check_interactive.js) to check the numbers quoted in the text.
"""
from pathlib import Path

from svglib import Svg, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}
AC = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None, both=False):
    s.line(x1, y1, x2, y2, AC[col], sw, arrow=col, dash=dash, start_arrow=both)


def label(s, x, y, t, size=6.2, fill=C['muted'], anchor='middle', weight=400, mono=False, italic=False):
    s.text(x, y, t, size=size, fill=fill, anchor=anchor, weight=weight, mono=mono, italic=italic)


def group(s, x, y, w, h, title, fill=C['grey_bg'], stroke=C['line'], tsize=6.8, tcol=C['ink'], dash=None):
    extra = f' stroke-dasharray="{dash}"' if dash else ''
    s.rect(x, y, w, h, fill, stroke, sw=0.9, rx=5, extra=extra)
    if title:
        label(s, x + 7, y + 11, title, size=tsize, anchor='start', weight=700, fill=tcol)


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


def queue(s, x, y, n=3, col=C['amber']):
    """A small queue symbol: n stacked slots, centred vertically on y."""
    for i in range(n):
        s.rect(x + i * 5, y - 5, 4.2, 10, C['amber_bg'], col, sw=0.7, rx=0.8)


# ---------------------------------------------------------------- 2.4 utility tree
@fig('utility')
def _():
    rows = [
        ('Performance', [('Rear view on the display ≤ 100 ms after exposure, p99.9', 'H,H', 1),
                         ('Object list ≤ 100 ms after exposure, p99', 'H,M', 0)]),
        ('Start-up', [('Rear image ≤ 2 s after reverse, ECU asleep before', 'H,H', 1),
                      ('Full surround view ≤ 5 s', 'M,M', 0)]),
        ('Availability', [('Perception crash does not interrupt the view', 'H,H', 1),
                          ('Perception restarted ≤ 1 s', 'M,L', 0)]),
        ('Safety', [('Frozen or late image detected ≤ 200 ms (ASIL B)', 'H,H', 1),
                    ('Object list E2E-protected to the parking ECU', 'H,L', 0)]),
        ('Resource use', [('5 cameras + recording + worst scene: no view drops, DRAM ≤ 60 %', 'H,H', 1)]),
        ('Modifiability', [('Next SoC: only platform adapters change, port ≤ 3 months', 'H,H', 1),
                           ('Sixth (trailer) camera by configuration only', 'M,M', 0)]),
        ('Testability', [('Recorded drive replayed on a PC gives bit-identical object lists', 'H,H', 1),
                         ('Every degradation mode reachable by fault injection', 'M,M', 0)]),
        ('Security', [('Forged view requests on Ethernet rejected and logged', 'H,M', 0)]),
    ]
    n = sum(len(r[1]) for r in rows)
    rh, gap = 15, 5
    h = 14 + n * rh + (len(rows) - 1) * gap + 22
    s = Svg(600, h, 'f21', 'Utility tree of the camera ECU: qualities refined into scenarios rated by importance and difficulty; the high-high scenarios are the architecture drivers')
    y = 12
    ys_q = []
    for q, leaves in rows:
        y0 = y
        for text, rate, drv in leaves:
            kind = 'bad' if drv else 'idle'
            fill, stroke, tc = KIND[kind]
            s.rect(232, y, 300, rh - 3, fill, stroke, sw=0.8, rx=3)
            label(s, 238, y + 8.4, text, size=6.1, anchor='start', fill=tc if drv else C['ink'], weight=700 if drv else 400)
            s.rect(538, y, 52, rh - 3, fill, stroke, sw=0.8, rx=3)
            label(s, 564, y + 8.4, '(' + rate + ')', size=6.1, fill=tc if drv else C['muted'], weight=700 if drv else 400)
            s.line(214, y + (rh - 3) / 2, 232, y + (rh - 3) / 2, C['line'], 0.8)
            y += rh
        yq = (y0 + y - 3) / 2
        ys_q.append(yq)
        s.line(214, y0 + (rh - 3) / 2, 214, y - rh + (rh - 3) / 2, C['line'], 0.8)
        s.box(110, yq - 7, 96, 14, None, [q], kind='work', size=6.6)
        s.line(206, yq, 214, yq, C['line'], 0.8)
        y += gap
    yr = (ys_q[0] + ys_q[-1]) / 2
    s.box(14, yr - 10, 70, 20, 'Utility', [], kind='run', size=6.4, tsize=7.4)
    s.line(84, yr, 96, yr, C['line'], 0.8)
    s.line(96, ys_q[0], 96, ys_q[-1], C['line'], 0.8)
    for yq in ys_q:
        s.line(96, yq, 110, yq, C['line'], 0.8)
    yl = y + 4
    s.rect(232, yl, 10, 8, *KIND['bad'][:2], sw=0.8, rx=2)
    label(s, 246, yl + 6.6, 'architecture driver: high importance and high difficulty', size=6, anchor='start')
    label(s, 590, yl + 6.6, '(importance, difficulty): H high, M medium, L low', size=6, anchor='end')
    return s.render()


# ---------------------------------------------------------------- 3.2 four levels (tabs)
@fig('ctx')
def _():
    s = Svg(600, 244, 'f31a', 'Context of the camera ECU: cameras, display path, vehicle networks, neighbouring ECUs, testers and the backend')
    s.box(220, 72, 160, 84, 'Camera ECU', ['surround view, rear view,', 'parking perception,', 'front detection, recording'], kind='run', size=6.4, tsize=8)
    cams = ['Rear camera 3 MP', 'Front fisheye 3 MP', 'Left mirror 3 MP', 'Right mirror 3 MP', 'Front camera 8 MP']
    for i, c in enumerate(cams):
        y = 40 + i * 30
        s.box(16, y, 108, 20, None, [c], kind='work', size=6.2)
        arrow(s, 124, y + 10, 220, 82 + i * 15, 't', 0.9)
    label(s, 172, 38, 'coax serializer links,', size=5.8)
    label(s, 172, 46, 'video + power + control', size=5.8)
    s.box(470, 30, 118, 34, 'Display', ['direct, or via head unit'], kind='idle', size=6)
    arrow(s, 380, 90, 470, 50, 't', 0.9)
    label(s, 418, 58, 'composed view', size=5.8)
    s.box(470, 84, 118, 30, 'Head unit / HMI', ['view requests, overlays'], kind='idle', size=6)
    arrow(s, 470, 104, 380, 108, 'k', 0.9, both=True)
    label(s, 428, 100, 'SOME/IP', size=5.8)
    s.box(470, 132, 118, 30, 'Parking / braking ECU', ['object list, free space'], kind='idle', size=6)
    arrow(s, 380, 126, 470, 145, 'k', 0.9)
    s.box(470, 180, 118, 30, 'ADAS computer', ['front detections, lanes'], kind='idle', size=6)
    arrow(s, 380, 140, 470, 192, 'k', 0.9)
    s.box(225, 186, 150, 34, 'Gateway', ['CAN FD: gear, speed, steering;', 'testers, update master'], kind='idle', size=6)
    arrow(s, 300, 186, 300, 156, 'k', 0.9, both=True)
    s.box(250, 12, 100, 26, 'Telematics → backend', ['clips, logs, OTA'], kind='idle', size=5.8, tsize=6.4)
    arrow(s, 300, 72, 300, 38, 'k', 0.9, both=True)
    label(s, 14, 238, 'Teal: video. Navy: messages and services. The external interfaces fixed here are the most expensive to change.', size=6, anchor='start')
    return s.render()


@fig('deploy')
def _():
    s = Svg(600, 262, 'f31b', 'Deployment of the camera ECU: SoC with view, perception and platform partitions over a hypervisor or OS, shared engines, and the safety MCU')
    group(s, 8, 8, 440, 246, 'Vision SoC', fill=C['grey_bg'])
    parts = [
        (16, 'View partition (high integrity, RT)', 'ok', ['capture + ISP control', 'frame distribution, buffer pool owner', 'surround and rear renderer', 'display output, frame stamping']),
        (160, 'Perception partition (QM, large)', 'work', ['pre-processing', 'NPU scheduler: parking + front nets', 'post-processing pool, tracking', 'object list publisher (SOME/IP)']),
        (304, 'Platform partition (limited)', 'idle', ['diagnostics, DLT logging', 'health manager, supervision', 'update client (A/B)', 'recorder and uploader']),
    ]
    for x, t, k, rows in parts:
        fill, stroke, tc = KIND[k]
        s.rect(x, 24, 136, 102, fill, stroke, sw=0.9, rx=4)
        label(s, x + 68, 36, t, size=6.3, fill=tc, weight=700)
        for i, r in enumerate(rows):
            s.rect(x + 6, 44 + i * 19, 124, 15, C['paper'], stroke, sw=0.6, rx=2)
            label(s, x + 68, 54 + i * 19, r, size=5.9, fill=C['ink'])
    s.rect(16, 132, 424, 18, C['amber_bg'], C['amber'], sw=0.8, rx=3)
    label(s, 228, 144, 'Shared frame buffer pool: read-only handles to perception and recorder, write access only for capture', size=6.1, fill=C['amber_d'])
    s.rect(16, 156, 424, 18, C['navy_bg'], C['ink'], sw=0.8, rx=3)
    label(s, 228, 168, 'Hypervisor or one OS (QNX / Linux) with memory protection, CPU and memory limits per partition', size=6.1, fill=C['ink'])
    engines = [('ISP', 'view'), ('GPU', 'view high, perception low'), ('NPU', 'perception'), ('Display ctrl', 'view'), ('Video encoder', 'recorder')]
    for i, (e, o) in enumerate(engines):
        x = 16 + i * 85.6
        s.rect(x, 182, 81, 30, C['violet_bg'], C['violet'], sw=0.8, rx=3)
        label(s, x + 40.5, 194, e, size=6.4, fill=C['violet'], weight=700)
        label(s, x + 40.5, 205, o, size=5.4, fill=C['muted'])
    s.rect(16, 218, 424, 28, C['paper'], C['line'], sw=0.8, rx=3)
    label(s, 228, 229, '8 GB LPDDR5, 51.2 GB/s peak: the resource every engine shares', size=6.2, fill=C['ink'], weight=700)
    label(s, 228, 240, 'cores 0–1 view RT · cores 2–5 perception · cores 6–7 platform', size=5.9)
    group(s, 462, 8, 130, 246, 'Safety MCU (Classic)', fill=C['teal_bg'], stroke=C['teal'], tcol=C['teal_d'])
    for i, r in enumerate(['CAN FD communication', 'frozen-image monitor', 'SoC supervision (Q&A', 'watchdog, power control)', 'parking arbitration', 'E2E, Dem, Dcm']):
        label(s, 527, 40 + i * 13, r, size=6, fill=C['ink'])
    arrow(s, 448, 100, 462, 100, 'k', 1.0, both=True)
    label(s, 527, 132, '↔ SoC over SPI or', size=5.8)
    label(s, 527, 141, 'Ethernet: frame counters,', size=5.8)
    label(s, 527, 150, 'heartbeat, object list', size=5.8)
    s.rect(470, 170, 114, 40, C['paper'], C['teal'], sw=0.8, rx=3)
    label(s, 527, 183, 'starts in milliseconds,', size=5.8, fill=C['teal_d'])
    label(s, 527, 192, 'owns the vehicle buses,', size=5.8, fill=C['teal_d'])
    label(s, 527, 201, 'reports if the SoC is lost', size=5.8, fill=C['teal_d'])
    return s.render()


@fig('comp')
def _():
    s = Svg(600, 244, 'f31c', 'Components of the vision pipeline: domain components in the middle connected by data flow, ports on the boundary, platform and replay adapters outside')
    group(s, 110, 30, 380, 160, 'Domain (portable, owns the ports)', fill=C['teal_bg'], stroke=C['teal'], tcol=C['teal_d'])
    comps = [(124, 64, 'Frame', 'distribution'), (124, 128, 'Surround-view', 'renderer'),
             (218, 64, 'Pre-', 'processing'), (306, 64, 'Inference', 'orchestration'), (394, 64, 'Post-', 'processing'),
             (394, 128, 'Tracking,', 'fusion'), (306, 128, 'Object list', 'builder'), (218, 128, 'Overlay', 'logic')]
    for x, y, a, b in comps:
        s.box(x, y, 76, 34, None, [a, b], kind='work', size=6.2)
    flows = [(200, 81, 218, 81), (294, 81, 306, 81), (382, 81, 394, 81), (432, 98, 432, 128),
             (394, 145, 382, 145), (306, 145, 294, 145), (162, 98, 162, 128), (218, 152, 200, 152)]
    for x1, y1, x2, y2 in flows:
        arrow(s, x1, y1, x2, y2, 't', 1.0)
    ports = [(110, 81, 'ICameraSource', 'l', 'SoC capture | replay files'), (110, 145, 'IDisplaySink', 'l', 'DRM/KMS | image writer'),
             (256, 30, 'IGpuImport', 't', 'EGLImage | CPU copy'), (344, 30, 'IInference', 't', 'NPU runtime | CPU reference'),
             (490, 81, 'IClock', 'r', 'gPTP | recording time'), (490, 145, 'IObjectSink', 'r', 'SOME/IP | file'),
             (200, 190, 'IIspControl', 'b', 'vendor ISP | no-op'), (344, 190, 'IConfig', 'b', 'files')]
    for x, y, n, side, ad in ports:
        if side in 'lr':
            label(s, x + (-7 if side == 'l' else 7), y + 12, ad, size=5.5, anchor='end' if side == 'l' else 'start', fill=C['muted'], italic=True)
        elif side == 't':
            label(s, x + 7, y - 12, ad, size=5.5, anchor='start', fill=C['muted'], italic=True)
        else:
            label(s, x + 7, y + 18, ad, size=5.5, anchor='start', fill=C['muted'], italic=True)
        s.circle(x, y, 4, C['paper'], C['teal_d'], 1.2)
        if side == 'l':
            label(s, x - 7, y - 6, n, size=5.9, anchor='end', fill=C['teal_d'], weight=700, mono=True)
        elif side == 'r':
            label(s, x + 7, y - 6, n, size=5.9, anchor='start', fill=C['teal_d'], weight=700, mono=True)
        elif side == 't':
            label(s, x + 7, y - 4, n, size=5.9, anchor='start', fill=C['teal_d'], weight=700, mono=True)
        else:
            label(s, x + 7, y + 10, n, size=5.9, anchor='start', fill=C['teal_d'], weight=700, mono=True)
    s.box(130, 214, 340, 24, None, ['Adapters outside the domain (italic: target | PC replay) · test fakes for every port'], kind='idle', size=6)
    label(s, 8, 10, 'Teal arrows: data flow. Circles: ports owned by the domain; adapters implement them and depend on the domain.', size=6, anchor='start')
    return s.render()


@fig('runtime')
def _():
    s = Svg(600, 214, 'f31d', 'Runtime view: threads and engines with priorities and cores, connected by bounded queues with explicit overflow policies')
    def st(x, y, w, t, sub, k='run'):
        s.box(x, y, w, 30, t, [sub], kind=k, size=5.6, tsize=6.4)
    label(s, 8, 16, 'View process', size=6.8, anchor='start', weight=700, fill=C['green_d'])
    st(8, 24, 92, 'Capture ×5', 'RT prio 80, core 0', 'ok')
    st(130, 24, 70, 'ISP', 'engine', 'lock')
    st(234, 24, 104, 'Render thread', 'RT 70, core 1 → GPU high', 'ok')
    st(372, 24, 80, 'Display ctrl', 'vsync 60 Hz', 'lock')
    for x1, x2, pol in [(100, 130, 'none: streaming'), (200, 234, 'latest only'), (338, 372, 'latest (flip)')]:
        queue(s, (x1 + x2) / 2 - 7, 39)
        label(s, (x1 + x2) / 2, 64, pol, size=5.5, fill=C['amber_d'])
    label(s, 8, 88, 'Perception process', size=6.8, anchor='start', weight=700, fill=C['ink'])
    st(8, 96, 92, 'Batch sync', 'prio 60, core 2', 'work')
    st(130, 96, 70, 'Pre-proc', 'GPU low ctx', 'work')
    st(234, 96, 104, 'NPU scheduler', 'prio 60: parking, front', 'work')
    st(372, 96, 80, 'Post pool ×3', 'prio 40, cores 3–5', 'work')
    st(486, 96, 100, 'Tracker, publish', 'prio 65, core 5', 'work')
    for x1, x2, pol in [(100, 130, 'latest set'), (200, 234, 'latest set'), (338, 372, 'FIFO 2'), (452, 486, 'FIFO 2')]:
        queue(s, (x1 + x2) / 2 - 7, 111)
        label(s, (x1 + x2) / 2, 136, pol, size=5.5, fill=C['amber_d'])
    arrow(s, 90, 54, 90, 96, 't', 1.0)
    label(s, 94, 84, 'frame handles', size=5.5, fill=C['teal_d'], anchor='start')
    label(s, 8, 160, 'Recorder and platform', size=6.8, anchor='start', weight=700, fill=C['muted'])
    st(8, 168, 92, 'Recorder', 'prio 20, cores 6–7', 'idle')
    st(130, 168, 70, 'Encoder', 'engine', 'lock')
    st(234, 168, 104, 'Uploader', 'nice, network quota', 'idle')
    queue(s, 108, 183, 4)
    label(s, 115, 208, 'FIFO 30, alarm at 20', size=5.5, fill=C['amber_d'])
    s.path('M 8 46 L 3 46 L 3 183 L 7 183', C['teal'], 1.0, arrow='t', dash='3 2')
    label(s, 372, 182, 'Queues are bounded; every policy is chosen per data type:', size=6, anchor='start')
    label(s, 372, 192, 'display and inference take the newest data,', size=6, anchor='start')
    label(s, 372, 202, 'the recorder must not lose frames of a clip.', size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 4.1 styles
@fig('styles')
def _():
    s = Svg(600, 150, 'f41', 'Five architecture styles in miniature: monolith, layered, hexagonal, pipes and filters, services')
    W = 112
    titles = ['Monolith', 'Layered', 'Ports and adapters', 'Pipes and filters', 'Services']
    for i, t in enumerate(titles):
        x = 6 + i * (W + 6)
        s.rect(x, 6, W, 138, C['paper'], C['line'], sw=0.8, rx=5)
        label(s, x + W / 2, 18, t, size=7, fill=C['ink'], weight=700)
    # monolith
    x = 6
    s.rect(x + 10, 28, 92, 92, C['navy_bg'], C['ink'], sw=0.9, rx=4)
    for j, (a, b) in enumerate([(18, 36), (58, 36), (18, 76), (58, 76)]):
        s.rect(x + a, b, 34, 28, C['paper'], C['line'], sw=0.6, rx=2)
    for (a1, b1, a2, b2) in [(52, 50, 58, 50), (35, 64, 35, 76), (75, 64, 75, 76), (52, 90, 58, 90), (50, 62, 60, 78)]:
        s.line(x + a1, b1, x + a2, b2, C['muted'], 0.7)
    label(s, x + W / 2, 132, 'one process, one release', size=5.8)
    # layered
    x = 6 + (W + 6)
    for j, (n, k) in enumerate([('Application', 'run'), ('Services', 'work'), ('Abstraction', 'work'), ('Drivers', 'idle')]):
        s.box(x + 12, 28 + j * 24, 88, 18, None, [n], kind=k, size=6)
        if j < 3:
            arrow(s, x + W / 2, 46 + j * 24, x + W / 2, 52 + j * 24, 'k', 0.8)
    label(s, x + W / 2, 132, 'each layer uses the one below', size=5.8)
    # hexagonal
    x = 6 + 2 * (W + 6)
    cx, cy = x + W / 2, 74
    pts = ' '.join(f'{cx + 28 * dx:.1f},{cy + 28 * dy:.1f}' for dx, dy in [(1, 0), (0.5, 0.866), (-0.5, 0.866), (-1, 0), (-0.5, -0.866), (0.5, -0.866)])
    s.raw(f'<polygon points="{pts}" fill="{C["teal_bg"]}" stroke="{C["teal"]}" stroke-width="0.9"/>')
    label(s, cx, cy - 1, 'domain', size=6.2, fill=C['teal_d'], weight=700)
    label(s, cx, cy + 7, 'owns ports', size=5.0, fill=C['teal_d'])
    for dx, dy, n in [(-1, -0.35, 'SDK'), (1, -0.35, 'SOME/IP'), (-1, 0.55, 'replay'), (1, 0.55, 'test')]:
        bx = cx + dx * 30 - (24 if dx < 0 else 0)
        s.rect(bx, cy + dy * 40 - 6, 24, 12, C['grey_bg'], C['line'], sw=0.6, rx=2)
        label(s, bx + 12, cy + dy * 40 + 2, n, size=4.8)
    label(s, x + W / 2, 132, 'dependencies point inwards', size=5.8)
    # pipes and filters
    x = 6 + 3 * (W + 6)
    for j, n in enumerate(['capture', 'ISP', 'infer', 'track']):
        yy = 30 + j * 23
        s.box(x + 30, yy, 52, 15, None, [n], kind='work', size=6)
        if j < 3:
            arrow(s, x + 56, yy + 15, x + 56, yy + 23, 't', 0.9)
            queue(s, x + 86, yy + 19, 3)
    label(s, x + W / 2, 132, 'stages joined by bounded pipes', size=5.8)
    # services
    x = 6 + 4 * (W + 6)
    sv = [(x + 12, 34, 'view svc'), (x + 64, 34, 'objects'), (x + 12, 84, 'diag'), (x + 64, 84, 'update')]
    for a, b, n in sv:
        s.box(a, b, 38, 18, None, [n], kind='run', size=5.8)
    s.rect(x + 20, 62, 72, 12, C['amber_bg'], C['amber'], sw=0.7, rx=2)
    label(s, x + W / 2, 70.5, 'network + discovery', size=5.4, fill=C['amber_d'])
    for a, b, n in sv:
        s.line(a + 19, b + (18 if b < 60 else 0), a + 19, 62 if b < 60 else 74, C['amber'], 0.8)
    label(s, x + W / 2, 132, 'deployed and found at run time', size=5.8)
    return s.render()


# ---------------------------------------------------------------- 4.5 before / after
@fig('beforeafter')
def _():
    s = Svg(600, 252, 'f42', 'Before: one process with everything and vendor calls everywhere. After: view, perception, recorder and platform processes with a shared buffer pool, adapters and an MCU monitor')
    label(s, 10, 14, 'Before: the prototype', size=7.2, anchor='start', weight=700, fill=C['red'])
    group(s, 8, 20, 228, 186, 'one process', fill=C['red_bg'], stroke=C['red'], tcol=C['red'])
    blocks = [(18, 38, 'capture'), (92, 38, 'renderer'), (166, 38, 'NN parking'), (18, 82, 'NN front'),
              (92, 82, 'tracking'), (166, 82, 'recorder'), (18, 126, 'diagnostics'), (92, 126, 'logging'), (166, 126, 'globals')]
    for x, y, n in blocks:
        s.box(x, y, 62, 26, None, [n], kind='idle', size=6.2)
    for (x1, y1, x2, y2) in [(80, 51, 92, 51), (154, 51, 166, 51), (49, 64, 49, 82), (123, 64, 197, 82), (80, 95, 92, 95),
                             (154, 95, 166, 95), (197, 108, 197, 126), (49, 108, 123, 126), (123, 108, 166, 139), (80, 139, 92, 139)]:
        s.line(x1, y1, x2, y2, C['muted'], 0.7)
    s.rect(18, 172, 210, 22, C['paper'], C['red'], sw=0.9, rx=3)
    label(s, 123, 186, 'vendor SDK (capture, NPU, EGL)', size=6.2, fill=C['red'], weight=700)
    for x in (49, 123, 197, 49, 123):
        pass
    for x, y in [(49, 64), (123, 64), (197, 64), (49, 108), (123, 108), (197, 108), (49, 152), (197, 152)]:
        s.line(x, y, x + 3, 172, C['red'], 0.7, dash='2 2')
    label(s, 122, 220, 'one failure domain, one release unit,', size=6, fill=C['red'])
    label(s, 122, 229, 'SDK types everywhere, whole binary at ASIL B', size=6, fill=C['red'])
    s.line(250, 20, 250, 236, C['line'], 0.8, dash='3 3')
    label(s, 262, 14, 'After: split by failure domain and criticality', size=7.2, anchor='start', weight=700, fill=C['green_d'])
    s.box(262, 24, 102, 62, 'View process', ['capture, renderer,', 'display; small,', 'high integrity'], kind='ok', size=5.9)
    s.box(376, 24, 102, 62, 'Perception', ['networks, tracking,', 'object list; QM,', 'restartable'], kind='work', size=5.9)
    s.box(490, 24, 102, 62, 'Platform, recorder', ['diagnostics, logs,', 'update, upload;', 'CPU + memory limits'], kind='idle', size=5.9)
    s.rect(262, 100, 330, 20, C['amber_bg'], C['amber'], sw=0.8, rx=3)
    label(s, 427, 113, 'buffer pool owned by capture: zero-copy, read-only handles, hold limits', size=6.1, fill=C['amber_d'])
    for x in (313, 427, 541):
        arrow(s, x, 86, x, 100, 'm', 0.9, both=True)
    s.rect(262, 132, 330, 20, C['navy_bg'], C['ink'], sw=0.8, rx=3)
    label(s, 427, 145, 'ports (ICameraSource, IInference, IGpuImport …) owned by the domain', size=6.1, fill=C['ink'])
    s.rect(262, 160, 330, 20, C['paper'], C['line'], sw=0.8, rx=3)
    label(s, 427, 173, 'platform adapters: the only code that includes vendor headers', size=6.1)
    arrow(s, 427, 160, 427, 152, 'a', 0.8)
    s.box(262, 192, 150, 34, 'Safety MCU monitor', ['frame counters, freshness'], kind='run', size=5.9)
    s.path('M 262 70 L 256 70 L 256 209 L 260 209', C['teal'], 0.9, arrow='t', dash='3 2')
    s.box(424, 192, 168, 34, None, ['object list over SOME/IP', 'overlays back to the view'], kind='idle', size=5.9)
    label(s, 427, 244, 'a crash in perception or the recorder leaves the view running', size=6, fill=C['green_d'])
    return s.render()


# ---------------------------------------------------------------- 6.3 dependency inversion
@fig('dip')
def _():
    s = Svg(600, 206, 'f61', 'Dependency inversion: before, domain modules depend on the vendor SDK; after, adapters implement ports owned by the domain')
    label(s, 10, 14, 'Before', size=7.4, anchor='start', weight=700, fill=C['red'])
    for i, n in enumerate(['View logic', 'Pre/post-processing', 'Tracking']):
        s.box(14 + i * 86, 30, 78, 26, None, [n], kind='work', size=6.1)
        arrow(s, 53 + i * 86, 56, 53 + i * 86 + (86 - 86 * i) * 0.25, 146, 'r', 0.9)
    s.rect(30, 146, 220, 28, C['red_bg'], C['red'], sw=0.9, rx=4)
    label(s, 140, 158, 'Vendor SDK of SoC A', size=6.8, fill=C['red'], weight=700)
    label(s, 140, 168, 'its types appear in every domain file', size=5.8, fill=C['red'])
    label(s, 140, 192, 'new SoC → change everything; no PC replay', size=6.2, fill=C['red'])
    s.line(288, 8, 288, 198, C['line'], 0.8, dash='3 3')
    label(s, 300, 14, 'After', size=7.4, anchor='start', weight=700, fill=C['green_d'])
    group(s, 300, 22, 290, 74, 'Domain', fill=C['teal_bg'], stroke=C['teal'], tcol=C['teal_d'])
    for i, n in enumerate(['View logic', 'Pre/post', 'Tracking']):
        s.box(312 + i * 92, 38, 82, 20, None, [n], kind='work', size=6.1)
        arrow(s, 353 + i * 92, 58, 353 + i * 92, 70, 'k', 0.8)
    s.rect(312, 70, 266, 18, C['paper'], C['teal_d'], sw=1.0, rx=3)
    label(s, 445, 82, 'ports: ICameraSource · IInference · IGpuImport · IObjectSink', size=6, fill=C['teal_d'], weight=700, mono=True)
    ads = [('SoC A adapters', 'SDK A'), ('SoC B adapters', 'SDK B'), ('PC replay', 'files, CPU ref.')]
    for i, (a, b) in enumerate(ads):
        x = 306 + i * 96
        s.box(x, 116, 88, 24, None, [a], kind='idle', size=6.1)
        arrow(s, x + 44, 116, x + 44, 90, 'a', 0.9)
        s.box(x + 8, 156, 72, 20, None, [b], kind='idle', size=5.8)
        arrow(s, x + 44, 140, x + 44, 156, 'a', 0.8)
    label(s, 445, 108, 'implements', size=5.8, italic=True)
    label(s, 445, 192, 'new SoC → new adapters; replay runs the real domain code', size=6.2, fill=C['green_d'])
    return s.render()


# ---------------------------------------------------------------- 7.5 state machine
@fig('state')
def _():
    s = Svg(600, 176, 'f71', 'State machine of a camera channel: Off, Starting, Streaming, Degraded, Failed with their transitions')
    st = {'Off': (20, 70, 'idle'), 'Starting': (140, 70, 'wait'), 'Streaming': (290, 70, 'ok'), 'Degraded': (440, 70, 'wait'),
          'Failed': (290, 140, 'bad')}
    W, H = 86, 28
    for n, (x, y, k) in st.items():
        s.box(x, y, W, H, n, [], kind=k, size=6.4, tsize=7.4, rx=12)
    arrow(s, 106, 84, 140, 84, 'k', 0.9)
    label(s, 123, 79, 'PowerOn', size=5.8, fill=C['ink'])
    arrow(s, 226, 84, 290, 84, 'g', 1.0)
    label(s, 258, 79, 'LinkLocked', size=5.8, fill=C['green_d'])
    s.path('M 166 70 C 160 44, 200 44, 194 70', C['amber'], 0.9, arrow='m')
    label(s, 180, 40, 'Timeout, attempt < 3: retry', size=5.8, fill=C['amber_d'])
    s.path('M 318 70 C 312 44, 352 44, 346 70', C['green'], 0.9, arrow='g')
    label(s, 333, 40, 'FrameOk', size=5.8, fill=C['green_d'])
    s.path('M 376 78 C 400 72, 416 72, 440 78', C['red'], 0.9, arrow='r')
    label(s, 408, 68, 'Timeout', size=5.8, fill=C['red'])
    s.path('M 440 92 C 416 100, 400 100, 376 92', C['green'], 0.9, arrow='g')
    label(s, 408, 108, 'FrameOk', size=5.8, fill=C['green_d'])
    s.path('M 470 70 C 464 44, 504 44, 498 70', C['amber'], 0.9, arrow='m')
    label(s, 484, 40, 'Timeout, missed < 15', size=5.8, fill=C['amber_d'])
    s.path('M 483 98 C 483 140, 420 154, 376 154', C['red'], 0.9, arrow='r')
    label(s, 470, 140, '15 missed (0.5 s)', size=5.8, fill=C['red'], anchor='start')
    s.path('M 183 98 C 183 140, 240 154, 290 154', C['red'], 0.9, arrow='r')
    label(s, 150, 140, 'Timeout, attempt = 3', size=5.8, fill=C['red'], anchor='end')
    label(s, 333, 128, 'report DTC and "camera unavailable";', size=5.6, fill=C['muted'])
    label(s, 333, 176 - 4, 'leave only by an explicit restart', size=5.6, fill=C['muted'])
    label(s, 10, 14, 'Other events in a state are ignored (an explicit policy in the transition function).', size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 8.1 coupling
@fig('coupling')
def _():
    s = Svg(600, 150, 'f81', 'Three interaction styles: call, message through a queue, event through publish-subscribe')
    W = 192
    for i, (t, sub) in enumerate([('Call', 'coupled in time and knowledge'), ('Message', 'decoupled in time, not in knowledge'),
                                  ('Event', 'decoupled in time and knowledge')]):
        x = 6 + i * (W + 6)
        s.rect(x, 6, W, 138, C['paper'], C['line'], sw=0.8, rx=5)
        label(s, x + W / 2, 19, t, size=7.4, fill=C['ink'], weight=700)
        label(s, x + W / 2, 29, sub, size=5.9)
    x = 6
    s.box(x + 14, 50, 50, 24, 'A', [], kind='work', tsize=7)
    s.box(x + 128, 50, 50, 24, 'B', [], kind='work', tsize=7)
    arrow(s, x + 64, 56, x + 128, 56, 'k', 0.9)
    label(s, x + 96, 52, 'request', size=5.8, fill=C['ink'])
    arrow(s, x + 128, 68, x + 64, 68, 't', 0.9, dash='3 2')
    label(s, x + 96, 78, 'reply', size=5.8, fill=C['teal_d'])
    s.rect(x + 18, 92, 42, 10, C['amber_bg'], C['amber'], sw=0.7, rx=2)
    label(s, x + 39, 99.5, 'A blocked', size=5.2, fill=C['amber_d'])
    label(s, x + W / 2, 122, 'A names B and waits; if B is slow,', size=5.8)
    label(s, x + W / 2, 131, 'A is slow; if B is down, A fails', size=5.8)
    x = 6 + W + 6
    s.box(x + 10, 50, 44, 24, 'A', [], kind='work', tsize=7)
    queue(s, x + 82, 62, 4)
    s.box(x + 138, 50, 44, 24, 'B', [], kind='work', tsize=7)
    arrow(s, x + 54, 62, x + 80, 62, 'k', 0.9)
    arrow(s, x + 104, 62, x + 138, 62, 'k', 0.9)
    label(s, x + 92, 46, 'queue for B', size=5.8, fill=C['amber_d'])
    label(s, x + W / 2, 122, 'A continues; B works when it can;', size=5.8)
    label(s, x + W / 2, 131, 'the queue needs a bound and a policy', size=5.8)
    x = 6 + 2 * (W + 6)
    s.box(x + 10, 62, 40, 24, 'A', [], kind='work', tsize=7)
    s.rect(x + 66, 62, 44, 24, C['amber_bg'], C['amber'], sw=0.8, rx=3)
    label(s, x + 88, 72, 'topic', size=6, fill=C['amber_d'], weight=700)
    label(s, x + 88, 80, '"frame ready"', size=5.2, fill=C['amber_d'])
    arrow(s, x + 50, 74, x + 66, 74, 'k', 0.9)
    for j, n in enumerate(['B', 'C', 'D']):
        yy = 42 + j * 26
        s.box(x + 140, yy, 40, 20, n, [], kind='work', tsize=7)
        arrow(s, x + 110, 74, x + 140, yy + 10, 'k', 0.8)
    label(s, x + W / 2, 122, 'A does not know who listens; new', size=5.8)
    label(s, x + W / 2, 131, 'subscribers need no change to A', size=5.8)
    return s.render()


# ---------------------------------------------------------------- 9.1 idempotence
@fig('idem')
def _():
    s = Svg(600, 214, 'f91', 'Two sequence diagrams: a lost reply and a retry of a toggle command flips the view twice; a set command with a request identifier is safe to retry')
    def lifelines(x0, title, col):
        label(s, x0 + 110, 14, title, size=7, weight=700, fill=col)
        for x, n in [(x0 + 30, 'HMI'), (x0 + 190, 'Camera ECU')]:
            s.box(x - 36, 22, 72, 16, None, [n], kind='work', size=6.2)
            s.line(x, 38, x, 200, C['line'], 0.8, dash='3 2')
        return x0 + 30, x0 + 190
    a, b = lifelines(12, 'Not idempotent: "toggle view"', C['red'])
    arrow(s, a, 54, b, 62, 'k', 0.9)
    label(s, (a + b) / 2, 52, 'toggle view', size=6, fill=C['ink'], mono=True)
    label(s, b + 6, 70, 'rear → front', size=5.8, anchor='start', fill=C['ink'])
    s.line(b, 78, (a + b) / 2 + 20, 88, C['teal'], 0.9, dash='3 2')
    label(s, (a + b) / 2 + 14, 96, '✕ reply lost', size=6, fill=C['red'], weight=700)
    s.rect(a - 3, 100, 6, 30, C['amber_bg'], C['amber'], sw=0.7, rx=1)
    label(s, a + 8, 118, 'timeout', size=5.8, anchor='start', fill=C['amber_d'])
    arrow(s, a, 136, b, 144, 'k', 0.9)
    label(s, (a + b) / 2, 134, 'toggle view (retry)', size=6, fill=C['ink'], mono=True)
    label(s, b + 6, 152, 'front → rear', size=5.8, anchor='start', fill=C['red'], weight=700)
    arrow(s, b, 160, a, 168, 't', 0.9, dash='3 2')
    label(s, (a + b) / 2, 160, 'ok', size=6, fill=C['teal_d'], mono=True)
    label(s, 122, 190, 'HMI thinks: front. Screen shows: rear.', size=6.2, fill=C['red'], weight=700)
    s.line(300, 8, 300, 206, C['line'], 0.8, dash='3 3')
    a, b = lifelines(312, 'Idempotent: "set view = front", id 41', C['green_d'])
    arrow(s, a, 54, b, 62, 'k', 0.9)
    label(s, (a + b) / 2, 52, 'set view=front id=41', size=6, fill=C['ink'], mono=True)
    label(s, b + 6, 70, '→ front, remember 41', size=5.8, anchor='start', fill=C['ink'])
    s.line(b, 78, (a + b) / 2 + 20, 88, C['teal'], 0.9, dash='3 2')
    label(s, (a + b) / 2 + 14, 96, '✕ reply lost', size=6, fill=C['red'], weight=700)
    s.rect(a - 3, 100, 6, 30, C['amber_bg'], C['amber'], sw=0.7, rx=1)
    label(s, a + 8, 118, 'timeout', size=5.8, anchor='start', fill=C['amber_d'])
    arrow(s, a, 136, b, 144, 'k', 0.9)
    label(s, (a + b) / 2, 134, 'set view=front id=41 (retry)', size=6, fill=C['ink'], mono=True)
    label(s, b + 6, 152, 'duplicate: no change', size=5.8, anchor='start', fill=C['green_d'], weight=700)
    arrow(s, b, 160, a, 168, 't', 0.9, dash='3 2')
    label(s, (a + b) / 2, 160, 'ok, view=front', size=6, fill=C['teal_d'], mono=True)
    label(s, 422, 190, 'Both agree: front. Retrying is safe.', size=6.2, fill=C['green_d'], weight=700)
    return s.render()


# ---------------------------------------------------------------- 10.2 execution architecture
@fig('exec')
def _():
    s = Svg(600, 214, 'f101', 'Execution architecture: cores grouped for view, perception and platform with thread priorities; shared engines with owners and priorities')
    groups = [(8, 'Cores 0–1: view (isolated, RT)', 'ok', [('capture ×5', 'FIFO 80'), ('render', 'FIFO 70'), ('frame stamp', 'FIFO 75'), ('health ckpt', 'FIFO 50')]),
              (206, 'Cores 2–5: perception', 'work', [('batch sync', 'FIFO 60'), ('NPU sched.', 'FIFO 60'), ('post pool ×3', 'FIFO 40'), ('tracker', 'FIFO 65')]),
              (404, 'Cores 6–7: platform (CPU limit)', 'idle', [('recorder', 'nice 0'), ('uploader', 'nice 10'), ('diagnostics', 'nice 0'), ('logging', 'nice 5')])]
    for x, t, k, th in groups:
        fill, stroke, tc = KIND[k]
        s.rect(x, 8, 188, 104, fill, stroke, sw=0.9, rx=4)
        label(s, x + 94, 21, t, size=6.6, fill=tc, weight=700)
        for i, (n, p) in enumerate(th):
            yy = 28 + i * 20
            s.rect(x + 8, yy, 172, 16, C['paper'], stroke, sw=0.6, rx=2)
            label(s, x + 14, yy + 11, n, size=6.1, anchor='start', fill=C['ink'])
            label(s, x + 174, yy + 11, p, size=5.9, anchor='end', fill=C['muted'], mono=True)
    label(s, 300, 128, 'Shared engines: the OS does not schedule them, the architecture must', size=6.6, weight=700, fill=C['ink'])
    eng = [('ISP', 'view only', 'time-shared by 5 cameras'), ('GPU', 'view: high ctx', 'perception: low ctx, budget/frame'),
           ('NPU', 'perception scheduler', 'parking then front, fixed order'), ('Display', 'view only', 'overlay planes'),
           ('Encoder', 'recorder', 'lowest priority')]
    for i, (n, o, d) in enumerate(eng):
        x = 8 + i * 117.6
        s.rect(x, 136, 112, 50, C['violet_bg'], C['violet'], sw=0.8, rx=3)
        label(s, x + 56, 149, n, size=6.8, fill=C['violet'], weight=700)
        label(s, x + 56, 161, o, size=5.8, fill=C['ink'])
        label(s, x + 56, 172, d, size=5.5, fill=C['muted'])
    label(s, 300, 204, 'Rate-monotonic priorities inside each group; utilisation of RT cores ≤ 70 %; DRAM bandwidth shared by all (Section 10.4).', size=6)
    return s.render()


# ---------------------------------------------------------------- 12.3 degradation modes
@fig('degrade')
def _():
    s = Svg(600, 240, 'f121', 'Degradation modes of the camera ECU with downward transitions on faults and upward transitions after debounce')
    modes = [
        ('Full', 'all cameras, 3D view, perception', 'driver: full view · parking: full object list', 'ok', 8, 20),
        ('Reduced view', 'one surround camera lost', 'driver: sector marked unavailable · parking: reduced coverage', 'wait', 8, 78),
        ('View only', 'perception failed or restarting too often', 'driver: full view, no overlays · parking: no object list', 'wait', 306, 78),
        ('Rear camera only', 'GPU path failed: ISP → overlay plane', 'driver: plain rear image · parking: view invalid', 'bad', 8, 136),
        ('Camera functions unavailable', 'SoC lost: MCU reports to the vehicle', 'driver: message from head unit · all functions told', 'bad', 306, 136),
    ]
    pos = {}
    for n, a, b, k, x, y in modes:
        fill, stroke, tc = KIND[k]
        s.rect(x, y, 286, 44, fill, stroke, sw=0.9, rx=5)
        label(s, x + 8, y + 13, n, size=7, anchor='start', fill=tc, weight=700)
        label(s, x + 8, y + 25, a, size=6, anchor='start', fill=C['ink'])
        label(s, x + 8, y + 36, b, size=5.8, anchor='start', fill=C['muted'])
        pos[n] = (x, y)
    arrow(s, 60, 64, 60, 78, 'r', 1.1)
    arrow(s, 90, 78, 90, 64, 'g', 1.0)
    s.path('M 294 42 C 360 42, 400 52, 420 78', C['red'], 1.1, arrow='r')
    s.path('M 440 78 C 430 40, 360 30, 294 30', C['green'], 1.0, arrow='g')
    arrow(s, 60, 122, 60, 136, 'r', 1.1)
    arrow(s, 449, 122, 449, 136, 'r', 1.1)
    s.path('M 294 160 L 306 160', C['red'], 1.1, arrow='r')
    label(s, 8, 196, 'Red: downward, immediately on detection (frame timeouts, restart limit, GPU watchdog, MCU heartbeat).', size=6.1, anchor='start', fill=C['red'])
    label(s, 8, 207, 'Green: upward, only after the cause has been gone for a debounce time; some faults latch until the next ignition cycle.', size=6.1, anchor='start', fill=C['green_d'])
    label(s, 8, 229, 'Faults can skip modes: a GPU failure in Full goes straight to Rear camera only.', size=6.1, anchor='start')
    label(s, 8, 218, 'Every mode is a tested configuration and is reported: the driver is never shown a function that does not work.', size=6.1, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 13.4 strangler stepper
@fig('strangler')
def _():
    s = Svg(600, 232, 'f131', 'Migration from the prototype to the split architecture in five steps', svg_id='strangler')
    s.raw('<style>#strangler [data-step]:not(.on){opacity:0}</style>')
    def on(*steps):
        s.g(' '.join(str(x) for x in steps))
    # left: view process (the old monolith)
    group(s, 8, 8, 280, 182, '', fill=C['grey_bg'])
    on(1, 2); label(s, 15, 19, 'Monolith (becoming the view process)', size=6.8, anchor='start', weight=700, fill=C['ink']); s.end()
    on(3, 4, 5); label(s, 15, 19, 'View process', size=6.8, anchor='start', weight=700, fill=C['green_d']); s.end()
    s.box(18, 28, 120, 30, None, ['capture, renderer,', 'view logic'], kind='ok', size=6)
    on(1, 2, 3); s.box(150, 28, 128, 30, None, ['perception (in process)', 'produces the object list'], kind='work', size=6); s.end()
    on(4); s.rect(150, 28, 128, 30, C['paper'], C['line'], sw=0.9, rx=4, extra=' stroke-dasharray="3 2"')
    label(s, 214, 41, 'old perception: fallback,', size=6, fill=C['muted']); label(s, 214, 50, 'deleted next release', size=6, fill=C['muted']); s.end()
    s.rect(18, 70, 260, 18, C['navy_bg'], C['ink'], sw=0.9, rx=3)
    label(s, 148, 82, 'ports: ICameraSource · IInference · IGpuImport', size=6.1, fill=C['ink'], weight=700, mono=True)
    on(1); s.rect(18, 100, 260, 18, C['amber_bg'], C['amber'], sw=0.8, rx=3)
    label(s, 148, 112, 'ports forward to the old vendor calls', size=6.1, fill=C['amber_d']); s.end()
    on(2, 3, 4, 5); s.rect(18, 100, 170, 18, C['paper'], C['line'], sw=0.8, rx=3)
    label(s, 103, 112, 'platform adapters (SoC A)', size=6.1, fill=C['ink'])
    s.rect(194, 100, 84, 18, C['paper'], C['line'], sw=0.8, rx=3)
    label(s, 236, 112, 'replay, CPU ref.', size=6.1, fill=C['ink']); s.end()
    s.rect(18, 130, 260, 18, C['red_bg'], C['red'], sw=0.8, rx=3)
    label(s, 148, 142, 'vendor SDK', size=6.2, fill=C['red'], weight=700)
    on(1);
    for x in (60, 120, 200):
        s.line(x, 88, x, 130, C['red'], 0.8, dash='2 2')
    label(s, 148, 162, 'step 1: behaviour unchanged, merged in small steps', size=6, fill=C['muted'])
    s.end()
    on(2, 3, 4, 5); label(s, 148, 162, 'CI: no vendor header outside platform/', size=6, fill=C['teal_d'], weight=700); s.end()
    # right: perception process
    on(3, 4, 5)
    group(s, 312, 8, 280, 128, 'Perception process', fill=C['navy_bg'], stroke=C['ink'], tcol=C['ink'])
    s.box(322, 28, 260, 30, None, ['same domain code: pre/post, inference, tracking'], kind='work', size=6.1)
    s.rect(322, 70, 260, 18, C['paper'], C['ink'], sw=0.8, rx=3)
    label(s, 452, 82, 'ports + platform adapters', size=6.1, fill=C['ink'])
    s.path('M 278 43 C 296 43, 296 43, 322 43', C['teal'], 1.0, arrow='t')
    label(s, 300, 36, 'frames', size=5.6, fill=C['teal_d'])
    s.end()
    on(3); s.rect(322, 98, 260, 30, C['amber_bg'], C['amber'], sw=0.8, rx=3)
    label(s, 452, 110, 'SHADOW: output logged and compared', size=6.4, fill=C['amber_d'], weight=700)
    label(s, 452, 121, 'frame by frame with the in-process result', size=6, fill=C['amber_d']); s.end()
    on(4, 5); s.rect(322, 98, 260, 30, C['green_bg'], C['green'], sw=0.8, rx=3)
    label(s, 452, 110, 'LIVE: produces the object list', size=6.4, fill=C['green_d'], weight=700)
    label(s, 452, 121, 'switched by configuration after the comparison', size=6, fill=C['green_d']); s.end()
    # vehicle output
    s.box(312, 150, 280, 22, None, ['object list → parking ECU (SOME/IP)'], kind='idle', size=6.2)
    on(1, 2, 3); arrow(s, 214, 58, 330, 150, 'k', 1.0); s.end()
    on(4, 5); arrow(s, 452, 128, 452, 150, 'k', 1.0); s.end()
    on(5)
    s.rect(8, 200, 584, 26, C['teal_bg'], C['teal'], sw=0.9, rx=3)
    label(s, 300, 211, 'Fitness functions in CI: no cycles · no vendor headers outside platform/ · view links no perception library', size=6.2, fill=C['teal_d'], weight=700)
    label(s, 300, 221, 'nightly target run: per-stage latency and memory high-water marks within budget', size=6, fill=C['teal_d'])
    s.end()
    return s.render()


# ---------------------------------------------------------------- 14.3 cloud backend
@fig('cloud')
def _():
    s = Svg(600, 196, 'f141', 'Fleet clip backend: upload service with pre-signed URLs, object storage keyed by content hash, durable event log, workers for anonymisation, indexing and training data')
    s.box(8, 60, 80, 44, 'Vehicles', ['1 M cars,', 'bounded clip store'], kind='work', size=5.9)
    s.box(130, 18, 108, 40, 'Upload service', ['admission, auth (mTLS),', 'pre-signed URL'], kind='run', size=5.8)
    arrow(s, 88, 70, 130, 40, 'k', 0.9, both=True)
    label(s, 104, 46, '1', size=6.4, fill=C['red'], weight=700)
    label(s, 100, 56, 'may I upload?', size=5.6, anchor='end', fill=C['ink'])
    s.box(130, 112, 108, 46, 'Object storage', ['key = content hash', 'resumable chunks'], kind='ok', size=5.8)
    arrow(s, 88, 92, 130, 132, 't', 1.3)
    label(s, 104, 126, '2', size=6.4, fill=C['red'], weight=700)
    label(s, 98, 150, 'bulk data,', size=5.6, fill=C['teal_d'])
    label(s, 98, 158, 'idempotent', size=5.6, fill=C['teal_d'])
    s.box(282, 64, 100, 40, 'Durable log', ['"clip stored" events', 'partitioned, replayable'], kind='wait', size=5.8)
    arrow(s, 238, 130, 282, 92, 'k', 0.9)
    label(s, 258, 122, '3', size=6.4, fill=C['red'], weight=700)
    workers = [('Anonymiser', 'blur faces, plates'), ('Metadata indexer', 'search index (eventual)'), ('Training-data', 'pipelines, campaigns')]
    for i, (a, b) in enumerate(workers):
        y = 14 + i * 52
        s.box(428, y, 120, 38, a, [b], kind='work', size=5.8)
        arrow(s, 382, 84, 428, y + 19, 'k', 0.9)
    label(s, 404, 104, '4', size=6.4, fill=C['red'], weight=700)
    label(s, 488, 180, 'workers scale out, fail and restart independently', size=5.8)
    s.path('M 184 18 C 184 4, 40 4, 40 60', C['amber'], 0.9, arrow='m', dash='3 2')
    label(s, 112, 9, 'back-pressure: "upload later"', size=5.6, fill=C['amber_d'])
    label(s, 8, 190, 'Control plane (1, admission) separated from the data plane (2, bulk upload); everything after 3 is asynchronous.', size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- interactive placeholders
FIGS['trig'] = dyn(600, 160, 'f82', 'Histograms of end-to-end latency for event-triggered, time-triggered sampling and logical execution time chains', 'trig-dyn')
FIGS['retry'] = dyn(600, 128, 'f92', 'Calls per user request arriving at each layer of a call chain with retries, on a logarithmic scale', 'retry-dyn')
FIGS['lat'] = dyn(600, 100, 'f111', 'Stacked bars of the glass-to-glass latency budget, typical and worst case, against a 100 ms target', 'lat-dyn')
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
