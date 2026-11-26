"""Figures for the AR-overlay and HMI chapters added to camera-gpu-display (ids f-ar-*, f-hmi-*).
Numbers come from experiments/ar_chain.py. Used by make_inserts.py."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'write'))
from svglib import Svg, Timeline, C  # noqa: E402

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


# --------------------------------------------------------------------------------------------- chain stepper
@fig('ar-chain')
def _():
    s = Svg(600, 300, 'far1', 'Transformation chain of one navigation arrow tip, from map coordinates through the vehicle '
            'frame to a camera-image pixel on the centre display and to a pixel of an AR head-up display', svg_id='ar-chain-svg')
    s.raw('<style>#ar-chain-svg [data-step]:not(.on){opacity:0}</style>')
    w, h = 84, 54
    xs = [8, 108, 208, 308, 408, 508]
    ym, yv, yh = 123, 30, 216
    boxes = [  # step, x, y, title, rows, error source
        (1, xs[0], ym, 'Map / ENU', ['route + lane geometry', 'tip E 1288.1, N 848.0'], 'map accuracy'),
        (2, xs[1], ym, 'Vehicle frame', ['pose E, N, yaw 30°', 'tip (42.0, −3.5, 0) m'], 'localization'),
        (3, xs[2], ym, 'Road-levelled', ['live body pitch, roll', 'road plane, not chassis'], 'pitch estimate'),
        (4, xs[3], yv, 'Camera frame', ['extrinsics R, t', '(3.50, 0.60, 40.0) m'], 'calibration'),
        (5, xs[4], yv, 'Image pixel', ['f 1200 px + distortion', '(1065, 558) px'], 'intrinsics, timestamp'),
        (6, xs[5], yv, 'Display pixel', ['crop, scale ×2/3, mirror', '(710, 372) px'], 'view transform'),
        (7, xs[3], yh, 'Eye frame', ['head tracker eye pos', '5.38° right, 1.67° down'], 'eye position'),
        (8, xs[4], yh, 'Virtual image', ['VID 10 m, 10°×4°', 'x 1245 of 1200: outside'], 'latency'),
        (9, xs[5], yh, 'PGU pixel', ['windscreen warp map', 'per eye position'], 'warp residual'),
    ]
    for st, x, y, t, rows, err in boxes:
        kind = 'run' if st <= 3 else ('work' if st <= 6 else 'wait')
        s.box(x, y, w, h, t, rows, kind=kind, size=5.9, tsize=6.8)
        s.text(x + w / 2, y + h + 9, 'error: ' + err, size=5.7, fill=C['red'])
    for i in range(2):
        s.line(xs[i] + w, ym + h / 2, xs[i + 1], ym + h / 2, C['teal'], 1.1, arrow='t')
    for yy in (yv, yh):
        s.path(f'M{xs[2] + w},{ym + h / 2} C{xs[2] + w + 10},{ym + h / 2} {xs[3] - 10},{yy + h / 2} {xs[3]},{yy + h / 2}', C['teal'], 1.1, arrow='t')
        for i in (3, 4):
            s.line(xs[i] + w, yy + h / 2, xs[i + 1], yy + h / 2, C['teal'], 1.1, arrow='t')
    s.text(xs[4] + w / 2, yv - 8, 'video see-through: centre display', size=6.4, weight=600, fill=C['teal_d'])
    s.text(xs[4] + w / 2, yh - 8, 'optical see-through: AR head-up display', size=6.4, weight=600, fill=C['amber_d'])
    s.text(xs[1] + w / 2, ym - 10, 'common part: where is the arrow relative to the road?', size=6.4, weight=600)
    for st, x, y, *_ in boxes:
        s.g(step=str(st))
        s.rect(x - 4, y - 4, w + 8, h + 8, 'none', C['red'], sw=1.8, rx=6)
        s.end()
    s.text(300, 296, 'All numbers: experiments/ar_chain.py (camera 1.3 m high, 1° down; driver eye 1.2 m high; tip 40 m ahead in the right lane).',
           size=5.8, fill=C['muted'])
    return s.render()


FIGS['ar-explorer'] = dyn(600, 210, 'far2', 'Top view of the road ahead with the true arrow tip and the position where the '
                          'overlay actually lands for the chosen error sources', 'ar-dyn')


# --------------------------------------------------------------------------------------------- occlusion
@fig('ar-occlusion')
def _():
    s = Svg(600, 190, 'far3', 'Three ways to handle a lead vehicle that stands on the route: no handling, a per-pixel '
            'occlusion mask, and clipping the route carpet at the vehicle')
    titles = ['a  No occlusion handling', 'b  Per-pixel mask (camera image)', 'c  Clip at the object (camera or HUD)']
    for k in range(3):
        x0 = 10 + k * 197
        s.rect(x0, 18, 185, 140, '#f3f5f8', C['line'], rx=3)
        s.text(x0 + 92, 12, titles[k], size=6.6, weight=600)
        cx = x0 + 92
        s.path(f'M{cx - 80},158 L{cx - 8},60 L{cx + 8},60 L{cx + 80},158 Z', C['line'], 0.8, fill='#dfe3e8')
        s.line(cx, 158, cx, 60, '#ffffff', 1.2, dash='5 4')
        # carpet: route surface from near to far, through the car's position
        far = 72 if k != 2 else 100
        wf = 4 + (far - 60) * 0.25
        carpet = f'M{cx - 34},158 L{cx - wf},{far} L{cx + wf},{far} L{cx + 34},158 Z'
        # lead vehicle
        if k == 1:
            s.path(carpet, C['teal'], 0.6, fill=C['teal'])
            s.rect(cx - 20, 92, 40, 26, '#5b6678', C['ink'], rx=3)
        elif k == 0:
            s.rect(cx - 20, 92, 40, 26, '#5b6678', C['ink'], rx=3)
            s.path(carpet, C['teal'], 0.6, fill=C['teal'])
        else:
            s.rect(cx - 20, 92, 40, 26, '#5b6678', C['ink'], rx=3)
            s.path(f'M{cx - 34},158 L{cx - 12},118 L{cx + 12},118 L{cx + 34},158 Z', C['teal'], 0.6, fill=C['teal'])
        s.rect(cx - 16, 114, 6, 4, '#c4473a', 'none', rx=1)
        s.rect(cx + 10, 114, 6, 4, '#c4473a', 'none', rx=1)
    notes = [['carpet painted over the car:', 'it looks as if it lay on the roof,', 'depth perception breaks'],
             ['segmentation or depth gives a mask;', 'stencil test skips covered pixels', '(needs mask at frame rate, aligned)'],
             ['route ends before the object distance;', 'works where light can only be added', '(HUD), no per-pixel mask needed']]
    for k in range(3):
        s.lines(10 + k * 197 + 92, 168, notes[k], size=5.9, fill=C['red'] if k == 0 else C['ink'])
    return s.render()


# --------------------------------------------------------------------------------------------- latency
@fig('ar-latency')
def _():
    s = Svg(600, 262, 'far4', 'Timelines of video see-through and optical see-through overlays: in the camera image the overlay '
            'must match the exposure time, in the HUD it must be predicted to the time the light reaches the eye')
    s.text(12, 14, 'Video see-through (centre display): image and overlay must describe the SAME instant', size=6.8, weight=600, anchor='start', fill=C['teal_d'])
    t = Timeline(s, ['Exposure', 'ISP, transfer', 'Render overlay', 'Scanout'], x0=95, y0=22, lane_h=17, gap=5, t0=0, t1=120, x1=585)
    t.seg(0, 0, 10, 'frame k', 'run')
    t.seg(1, 10, 45, 'ISP + DMA', 'work')
    t.seg(2, 45, 66, 'pose(t_exp of k)', 'run')
    t.seg(3, 70, 86, 'glass', 'ok')
    s.text(95, 118, 'The renderer interpolates the pose at the exposure timestamp of frame k: the whole picture is ~80 ms late, but overlay and road stay registered.',
           size=6.0, anchor='start', fill=C['muted'])
    s.text(12, 140, 'Optical see-through (AR-HUD): the real road is seen with zero delay', size=6.8, weight=600, anchor='start', fill=C['amber_d'])
    t2 = Timeline(s, ['Pose sample', 'Render', 'Late warp', 'PGU light'], x0=95, y0=148, lane_h=17, gap=5, t0=0, t1=120, x1=585)
    t2.seg(0, 0, 4, '', 'run')
    t2.seg(1, 4, 24, 'scene at pose(t+58 ms)', 'work')
    t2.seg(2, 40, 46, 'IMU', 'wait')
    t2.seg(3, 50, 66, 'photons', 'ok')
    t2.arrow(2, 43, 3, 58, 't')
    t2.mark(0, 58, 'photon time: render predicts 58 ms ahead, late warp only ~15 ms', C['red'], above=False, size=5.8)
    t2.axis([0, 20, 40, 60, 80, 100, 120], 'ms')
    return s.render()


# --------------------------------------------------------------------------------------------- HUD optics
@fig('ar-hud-optics')
def _():
    s = Svg(600, 230, 'far5', 'Side view of an AR head-up display: picture generation unit, fold and freeform mirrors in the '
            'dashboard, the windscreen as combiner, the eyebox and the virtual image several metres ahead')
    # dashboard
    s.path('M20,170 L250,170 L250,200 L20,200 Z', C['line'], 0.8, fill='#eef1f5')
    s.text(60, 194, 'dashboard', size=6.2, fill=C['muted'])
    # PGU
    s.rect(40, 150, 46, 16, C['amber_bg'], C['amber'], rx=2)
    s.text(63, 161, 'PGU', size=6.4, weight=600)
    # fold mirror and freeform mirror
    s.line(118, 166, 138, 150, C['ink'], 2.0)
    s.text(128, 178, 'fold mirror', size=5.9)
    s.path('M196,130 Q206,148 202,166', C['ink'], 2.2)
    s.text(212, 184, 'freeform mirror', size=5.9)
    # rays
    s.line(86, 158, 128, 158, C['amber'], 1.0)
    s.line(128, 158, 199, 146, C['amber'], 1.0)
    s.line(199, 146, 272.7, 100, C['amber'], 1.0)
    # windscreen
    s.line(240, 140, 330, 30, C['teal'], 2.4)
    s.text(306, 30, 'windscreen = combiner', size=6.0, anchor='start', fill=C['teal_d'])
    s.text(306, 39, '(wedge foil against double image)', size=5.7, anchor='start', fill=C['muted'])
    # reflected to eye
    s.line(272.7, 100, 150, 77, C['amber'], 1.0, arrow='m')
    s.rect(128, 62, 26, 30, 'none', C['violet'], sw=1.0, rx=3, extra='stroke-dasharray="3 2"')
    s.circle(144, 76, 3.2, C['ink'], C['ink'])
    s.text(141, 56, 'eyebox ~130×60 mm', size=5.9, fill=C['violet'])
    # virtual image: line of sight extended
    s.line(144, 76, 560, 153, C['amber'], 0.9, dash='4 3')
    s.line(144, 76, 560, 76, C['muted'], 0.6, dash='2 3')
    s.text(565, 79, 'horizontal', size=5.8, anchor='start', fill=C['muted'])
    s.rect(500, 120, 10, 46, C['amber_bg'], C['amber'], rx=1)
    s.text(505, 178, 'virtual image', size=6.2, weight=600)
    s.text(505, 187, 'VID 7–15 m (AR), ~2–3 m (classic)', size=5.8)
    s.text(380, 100, 'look-down ~2–3°', size=5.9, fill=C['muted'])
    s.text(505, 112, 'FOV ~10×4°', size=5.9)
    # sun
    s.line(520, 10, 262, 120, C['red'], 0.9, dash='3 2')
    s.lines(462, 52, ['sunlight enters backwards', 'and is focused onto the PGU'], size=5.8, anchor='start', fill=C['red'])
    s.text(300, 222, 'Not to scale. The mirrors and the windscreen curvature distort the image differently for every eye position: '
           'a warp map per eye position pre-distorts it.', size=5.8, fill=C['muted'])
    return s.render()


# --------------------------------------------------------------------------------------------- error budget
@fig('ar-budget')
def _():
    rows = [('Mounting calibration 0.05°', 0.035, 1.13), ('Body pitch after estimation 0.1°', 0.0, 2.20),
            ('Localization heading 0.2°', 0.140, 0.0), ('Localization lateral 0.15 m', 0.150, 0.0),
            ('Map lane geometry 0.1 m', 0.100, 0.0), ('Residual delay 15 ms at 10°/s', 0.105, 0.0),
            ('Eye tracking 10 mm', 0.030, 0.98), ('Windscreen warp residual 1′', 0.012, 0.38)]
    s = Svg(600, 220, 'far6', 'Illustrative misregistration budget of an AR-HUD arrow 40 m ahead: lateral and longitudinal '
            'contribution of each error source, with root-sum-square totals')
    x_lab, xa, xb, wbar = 150, 160, 390, 190
    s.text(xa + wbar / 2, 14, 'lateral error at 40 m (m)', size=6.6, weight=600)
    s.text(xb + wbar / 2, 14, 'longitudinal error at 40 m (m)', size=6.6, weight=600)
    for i, (n, lat, lon) in enumerate(rows):
        y = 24 + i * 19
        s.text(x_lab, y + 10, n, size=6.0, anchor='end')
        if lat:
            s.rect(xa, y + 3, lat / 0.6 * wbar, 10, C['teal_bg'], C['teal'], rx=1)
            s.text(xa + lat / 0.6 * wbar + 3, y + 11, '%.2f' % lat, size=5.8, anchor='start')
        if lon:
            s.rect(xb, y + 3, lon / 5.0 * wbar, 10, C['amber_bg'], C['amber'], rx=1)
            s.text(xb + lon / 5.0 * wbar + 3, y + 11, '%.2f' % lon, size=5.8, anchor='start')
    yb = 24 + 8 * 19 + 4
    for x0, full, rss, wc, col in ((xa, 0.6, 0.26, 0.57, C['teal']), (xb, 5.0, 2.69, 4.69, C['amber_d'])):
        s.line(x0, 22, x0, yb, C['muted'], 0.7)
        s.line(x0, yb, x0 + wbar, yb, C['muted'], 0.7)
        for k in range(6):
            v = full * k / 5
            s.text(x0 + wbar * k / 5, yb + 9, ('%.2f' % v).rstrip('0').rstrip('.'), size=5.6, fill=C['muted'])
        s.line(x0 + rss / full * wbar, 22, x0 + rss / full * wbar, yb, col, 1.1, dash='4 2')
        s.text(x0 + rss / full * wbar, yb + 20, 'RSS %.2f' % rss, size=6.0, weight=600, fill=col)
        s.text(x0 + wc / full * wbar, yb + 29, 'sum %.2f' % wc, size=5.8, fill=C['muted'])
    return s.render()


# --------------------------------------------------------------------------------------------- HMI stack
@fig('hmi-stack')
def _():
    s = Svg(600, 200, 'fhmi1', 'Automotive HMI stack: design tool and asset pipeline at design time; on the target, an HMI '
            'engine with data binding to vehicle signals renders through a GPU API into a display layer')
    s.text(95, 14, 'Design time (PC)', size=6.8, weight=600)
    s.box(15, 22, 160, 50, 'Design tool', ['Qt Design Studio, Kanzi Studio,', 'Unreal / Unity editor; import from Figma'], kind='idle', size=5.9)
    s.box(15, 90, 160, 60, 'Asset pipeline (build)', ['compress textures (ASTC/ETC2), bake meshes,', 'precompile shaders / pipeline caches,', 'fonts, translations, state machines'], kind='idle', size=5.9)
    s.line(95, 72, 95, 90, C['muted'], 1, arrow='a')
    s.text(400, 14, 'Run time (target SoC)', size=6.8, weight=600)
    s.box(215, 22, 150, 64, 'Vehicle data service', ['signals: speed, gear, warnings', 'SOME/IP, CAN via gateway,', 'IPC from other apps'], kind='wait', size=5.9)
    s.box(400, 22, 185, 64, 'HMI engine', ['scene graph, layout, text, animation', 'state machine and data binding', 'Qt Quick, Kanzi, Unreal, Unity, ...'], kind='run', size=5.9)
    s.box(400, 104, 185, 40, 'GPU API', ['OpenGL ES or Vulkan, EGL'], kind='work', size=5.9)
    s.box(400, 156, 185, 36, 'Compositor or display plane', ['Wayland, QNX Screen, KMS plane'], kind='work', size=5.9)
    s.box(215, 104, 150, 40, 'Input', ['touch, rotary knob, steering keys, voice'], kind='wait', size=5.9)
    s.line(365, 54, 400, 54, C['teal'], 1.1, arrow='t')
    s.line(365, 124, 400, 70, C['teal'], 1.0, arrow='t')
    s.line(492, 86, 492, 104, C['teal'], 1.1, arrow='t')
    s.line(492, 144, 492, 156, C['teal'], 1.1, arrow='t')
    s.path('M175,120 C200,120 200,180 300,180 L398,180', C['muted'], 1.0, arrow='a', dash='4 3')
    s.text(290, 172, 'deployed assets', size=5.9, fill=C['muted'])
    return s.render()


# --------------------------------------------------------------------------------------------- composition and safety
@fig('hmi-compose')
def _():
    s = Svg(600, 250, 'fhmi2', 'Composition of one cluster or centre display from several producers in different safety '
            'domains: hardware planes blended by the display controller, with a CRC check on the safety-relevant region')
    prod = [('Camera / ISP', 'NV12 frames via dma-buf', 'work'), ('3D view, AR renderer', 'GPU, Linux (QM)', 'run'),
            ('Navigation / apps', 'Android guest VM (QM)', 'run'), ('HMI engine', 'Qt / Kanzi / Unreal (QM)', 'run'),
            ('Safety renderer', 'telltales, RTOS / safety island (ASIL)', 'bad')]
    for i, (t, r, k) in enumerate(prod):
        y = 16 + i * 44
        s.box(12, y, 150, 34, t, [r], kind=k, size=5.9)
    # display controller
    s.rect(220, 12, 200, 226, C['grey_bg'], C['line'], rx=5)
    s.text(320, 26, 'Display controller (DSS / DU / DPU)', size=6.6, weight=600)
    planes = [('plane 0  video (opaque)', 0), ('GPU composition', 1), ('plane 1  HMI with alpha', 3), ('plane 2  safety layer, top', 4)]
    ys = {0: 44, 1: 92, 3: 140, 4: 188}
    for lab, src in planes:
        y = ys[src]
        k = 'bad' if src == 4 else ('work' if src == 0 else 'run')
        s.box(232, y, 120, 30, lab, [], kind=k, size=6.0)
    s.line(162, 33, 232, 59, C['teal'], 1.0, arrow='t')
    s.line(162, 77, 232, 104, C['teal'], 1.0, arrow='t')
    s.line(162, 121, 232, 110, C['teal'], 1.0, arrow='t')
    s.line(162, 165, 232, 155, C['teal'], 1.0, arrow='t')
    s.line(162, 209, 232, 203, C['red'], 1.2, arrow='r')
    s.text(290, 133, 'Wayland / QNX Screen / hypervisor', size=5.6, fill=C['muted'])
    s.line(292, 122, 292, 140, C['muted'], 0.8, arrow='a')
    s.box(365, 70, 46, 120, 'blend', ['z-order', 'alpha'], kind='idle', size=5.8)
    for y in (59, 155, 203):
        s.line(352, y, 365, min(max(y, 80), 180), C['muted'], 0.8)
    s.box(450, 70, 135, 50, 'Panel', ['cluster or centre display', 'scanout at 60 Hz'], kind='ok', size=5.9)
    s.line(411, 100, 450, 95, C['teal'], 1.1, arrow='t')
    s.box(450, 150, 135, 72, 'Output monitor', ['CRC of telltale region per frame', 'vs expected CRC; frame counter', 'for frozen image; on mismatch:', 'warn, fall back, blank'], kind='bad', size=5.7)
    s.line(411, 160, 450, 175, C['red'], 1.0, arrow='r')
    s.text(320, 248, 'What the safety case needs: the telltale path does not depend on the QM stack, and its output is checked after blending.', size=5.8, fill=C['muted'])
    return s.render()
