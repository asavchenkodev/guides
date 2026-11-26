"""Figures of the front camera example in ch/aspice.html, drawn as inline SVG.

    python3 book/tools/restructure/aspice/figs.py     writes every figure below into ch/aspice.html, then run build_book.py

The chapter page itself is the source of the text. Only the <svg> inside each listed <figure> is replaced.
"""
import re
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(BOOK / 'tools' / 'write'))
from svglib import Svg, C  # noqa: E402

FIGS = {}


def fig(fid):
    def deco(fn):
        FIGS[fid] = fn()
        return fn
    return deco


def pill(s, cx, cy, w, label, fill, h=20, color='#ffffff', size=7):
    s.rect(cx - w / 2, cy - h / 2, w, h, fill, fill, rx=h / 2)
    s.text(cx, cy + size * 0.36, label, size=size, weight=700, fill=color)


def chain(s, xs, y, w, h, items, kind, color='t', size=6, tsize=6.8):
    """Boxes in a row, joined by arrows."""
    for i, (title, rows) in enumerate(items):
        s.box(xs[i], y, w, h, title, rows, kind=kind, size=size, tsize=tsize)
        if i:
            s.line(xs[i - 1] + w, y + h / 2, xs[i] - 1, y + h / 2, C['muted'], 1, arrow=color)


@fig('f-3-1')
def _():
    s = Svg(600, 262, 'as31', 'The reference front camera ECU: camera, vision SoC with the perception software, vehicle MCU '
            'with Classic AUTOSAR, and the vehicle network')
    s.rect(100, 8, 386, 246, '#ffffff', C['muted'], rx=8, extra=' stroke-dasharray="4 3"')
    s.text(110, 21, 'FRONT CAMERA ECU', size=7, weight=700, anchor='start', fill=C['muted'])
    s.box(6, 66, 78, 44, 'Front camera', ['8 MP, 120°, 30 Hz', 'behind windscreen'], kind='work', size=5.8, tsize=7)
    s.rect(112, 28, 362, 128, C['teal_bg'], C['teal'], rx=6)
    s.text(120, 41, 'Vision SoC: Linux or QNX, C++', size=7, weight=700, anchor='start', fill=C['teal_d'])
    xs = [120, 191, 262, 333, 404]
    w = 62
    chain(s, xs, 50, w, 32, [('Capture', ['+ ISP']), ('Rectify', ['lens distortion']), ('Lane network', ['marks points']),
                             ('Lane estimator', ['curve in metres']), ('Lane output', ['message'])], 'run', size=5.7, tsize=6.4)
    s.box(262, 90, w, 24, 'Sign network', ['finds, reads'], kind='run', size=5.7, tsize=6.4)
    s.box(333, 90, w, 24, 'Sign tracker', ['confirms'], kind='run', size=5.7, tsize=6.4)
    s.path('M253,70 L258,70 L258,102 L261,102', C['muted'], 1, arrow='t')
    s.line(324, 102, 332, 102, C['muted'], 1, arrow='t')
    s.path('M395,102 L435,102 L435,83', C['muted'], 1, arrow='t')
    for x, t in zip(xs, ('Health monitor', 'Calibration mgr', 'Mode manager', 'Vehicle client', 'Diag agent')):
        s.rect(x, 126, w, 20, '#ffffff', C['teal'], rx=4)
        s.text(x + w / 2, 138.3, t, size=6.2, fill=C['teal_d'])
    s.line(84, 66 + 10, 119, 66 + 5, C['ink'], 1.1, arrow='k')
    s.text(45, 122, 'raw images over', size=5.8, fill=C['muted'])
    s.text(45, 130, 'a serial link', size=5.8, fill=C['muted'])
    s.rect(112, 184, 362, 62, C['violet_bg'], C['violet'], rx=6)
    s.text(120, 197, 'Vehicle MCU: Classic AUTOSAR, C (MISRA)', size=7, weight=700, anchor='start', fill=C['violet'])
    s.box(120, 206, 76, 32, 'LdwMgr', ['SWC: warn or not'], kind='lock', size=5.8, tsize=7)
    s.box(204, 206, 86, 32, 'SpeedLimitMgr', ['SWC: sign + map'], kind='lock', size=5.8, tsize=7)
    s.box(298, 206, 168, 32, 'RTE and basic software', ['Com · E2E · Dcm · Dem · NvM · Os · MCAL'], kind='idle', size=5.8, tsize=6.8)
    s.line(293, 157, 293, 183, C['violet'], 1.2, arrow='k', start_arrow=True)
    s.text(300, 172, 'internal Ethernet: lane and sign messages, vehicle state', size=6, anchor='start', fill=C['violet'])
    s.box(504, 176, 90, 26, 'Steering ECU', ['vibration = warning'], kind='work', size=5.7, tsize=6.6)
    s.box(504, 209, 90, 26, 'Instrument cluster', ['speed limit, status'], kind='work', size=5.7, tsize=6.6)
    s.line(476, 222, 503, 222, C['ink'], 1.1, arrow='k', start_arrow=True)
    s.path('M488,222 L488,189 L503,189', C['ink'], 1.1, arrow='k')
    s.text(549, 246, 'CAN: speed, turn indicator, UDS', size=5.8, fill=C['muted'])
    return s.render()


@fig('f-3-2')
def _():
    s = Svg(600, 206, 'as32', 'LdwMgr in the layers of Classic AUTOSAR: application components above the RTE, basic software below')
    s.rect(6, 6, 588, 52, C['violet_bg'], C['violet'], rx=6)
    s.text(16, 20, 'APPLICATION: hand-written', size=6.4, weight=700, anchor='start', fill=C['violet'])
    s.box(120, 14, 150, 36, 'LdwMgr', ['ports: lane data, vehicle state,', 'warning request, status'], kind='lock', size=5.8, tsize=7.4, sw=1.6)
    s.box(284, 14, 130, 36, 'SpeedLimitMgr', ['ports: sign, map limit'], kind='idle', size=5.8, tsize=7)
    s.box(428, 14, 150, 36, 'other SWCs', ['power mode, …'], kind='idle', size=5.8, tsize=7)
    s.rect(6, 70, 588, 22, C['ink'], C['ink'], rx=4)
    s.text(300, 83.5, 'RTE: generated from ARXML, connects ports to other components and to the basic software', size=6.8, weight=600, fill='#ffffff')
    s.rect(6, 104, 588, 66, C['grey_bg'], C['line'], rx=6)
    s.text(16, 117, 'BASIC SOFTWARE: configured', size=6.4, weight=700, anchor='start', fill=C['muted'])
    for x, w, t, r in ((14, 150, 'Communication', 'Com · E2E · PduR · SoAd · CanIf'), (172, 128, 'Diagnostics', 'Dcm · Dem'),
                       (308, 128, 'Memory', 'NvM · Fee'), (444, 142, 'System', 'Os · EcuM · BswM · WdgM')):
        s.box(x, 124, w, 38, t, [r], kind='work', size=6, tsize=6.8)
    s.rect(6, 180, 588, 20, C['navy_bg'], C['ink'], rx=4)
    s.text(300, 192.5, 'MCAL: Can · Eth · Mcu · Gpt · Wdg (from the chip vendor)', size=6.6)
    s.line(195, 51, 195, 69, C['violet'], 1.2, arrow='k', start_arrow=True)
    s.line(136, 93, 136, 123, C['violet'], 1.2, arrow='k', start_arrow=True)
    s.line(236, 93, 236, 123, C['violet'], 1.2, arrow='k')
    s.line(372, 93, 372, 123, C['violet'], 1.2, arrow='k', start_arrow=True)
    return s.render()


@fig('f-5-1')
def _():
    s = Svg(600, 232, 'as51', 'Static view of the lane branch: five components in the data path, five supporting components, one interface in detail')
    w = 92
    xs = [6, 130, 254, 378, 502]
    top = [('CameraCapture', 'vendor ISP driver'), ('Rectify', 'lens distortion'), ('LaneNet', 'neural accelerator'),
           ('LaneEstimator', 'CPU, float32'), ('LaneOutput', 'message with E2E')]
    for i, (t, r) in enumerate(top):
        s.box(xs[i], 26, w, 34, t, [r], kind='run', size=6, tsize=7.2)
    for i, t in enumerate(('I_RawFrame', 'I_RectFrame', 'I_LanePoints', 'I_LaneModel')):
        s.line(xs[i] + w, 43, xs[i + 1] - 1, 43, C['teal'], 1.4, arrow='t')
        s.text((xs[i] + w + xs[i + 1]) / 2, 18, t, size=6.2, fill=C['teal_d'], weight=600)
    low = [('HealthMonitor', 'blocked / lost image'), ('CalibMgr', 'mounting angles'), ('VehicleClient', 'speed, yaw rate'),
           ('ModeManager', 'modes'), ('DiagAgent', 'DIDs, DTCs')]
    for i, (t, r) in enumerate(low):
        s.rect(xs[i], 112, w, 32, '#ffffff', C['teal'], rx=4)
        s.text(xs[i] + w / 2, 125, t, size=7, weight=700, fill=C['teal_d'])
        s.text(xs[i] + w / 2, 135, r, size=6, fill=C['muted'])
    v = dict(color=C['violet'], sw=1, arrow='k', dash='3 2')
    s.line(52, 60, 52, 111, **v)
    s.text(57, 101, 'image status', size=5.8, anchor='start', fill=C['violet'])
    s.line(176, 112, 176, 61, **v)
    s.path('M200,112 L200,84 L404,84 L404,61', **v)
    s.text(206, 80, 'I_MountAngles', size=5.8, anchor='start', fill=C['violet'])
    s.path('M300,112 L300,96 L424,96 L424,61', **v)
    s.text(306, 105, 'I_VehState', size=5.8, anchor='start', fill=C['violet'])
    s.path('M450,112 L450,84 L548,84 L548,61', **v)
    s.text(456, 80, 'I_Mode: valid or not', size=5.8, anchor='start', fill=C['violet'])
    s.path('M52,144 L52,154 L424,154 L424,145', **v)
    s.text(238, 162, 'health state', size=5.8, fill=C['violet'])
    s.rect(6, 170, 588, 56, C['grey_bg'], C['line'], rx=5)
    s.text(14, 182, 'Interface example: I_LanePoints (LaneNet → LaneEstimator)', size=6.8, weight=700, anchor='start')
    s.lines(14, 193, ['Content: up to 4 markings with up to 64 points each (image position in pixels, confidence 0…1), time of exposure in µs, image counter',
                      'Rate: 30 Hz, one set per image, at most 75 ms after exposure. Buffer: pool of 3 owned by LaneNet, released by LaneEstimator within 33 ms',
                      'Errors: no marking found → 0 markings, status OK; camera blocked → status INVALID. Version: ICD-FCAM-03 rev B'],
            size=6, lh=11, anchor='start', fill=C['ink'])
    return s.render()


@fig('f-5-2')
def _():
    s = Svg(600, 262, 'as52', 'Sequence for a lane crossing, from the exposure of the image to the vibration in the steering wheel')
    names = [('Rectify', 'run'), ('LaneNet', 'run'), ('LaneEstimator', 'run'), ('LaneOutput', 'run'), ('Com / RTE', 'idle'),
             ('LdwMgr', 'lock'), ('Steering ECU', 'work')]
    xs = [42 + i * 86 for i in range(7)]
    for x, (n, k) in zip(xs, names):
        s.box(x - 38, 6, 76, 20, n, kind=k, tsize=6.8)
        s.line(x, 26, x, 236, C['line'], 0.8, dash='3 3')
    steps = [(0, 1, 'rectified image', 'at ≤ 45 ms'), (1, 2, 'lane points', '+ 30 ms'), (2, 3, 'lane model', '+ 8 ms'),
             (3, 4, 'lane message', '+ 5 ms'), (4, 5, 'crossing, 1st', 'state: READY'), (4, 5, 'crossing, 2nd', '33 ms later'),
             (5, 6, 'LdwRequest = ON', '≤ 20 ms (MCU-0210)')]
    ys = [48, 72, 96, 120, 144, 172, 196]
    for (a, b, t, bud), y in zip(steps, ys):
        s.line(xs[a], y, xs[b] - 1, y, C['ink'], 1.2, arrow='k')
        s.text((xs[a] + xs[b]) / 2, y - 4, t, size=6.2)
        s.text((xs[a] + xs[b]) / 2, y + 8.5, bud, size=6, weight=600, fill=C['amber_d'])
    s.line(xs[0] - 34, 134, xs[4] - 4, 134, C['teal'], 1, arrow='t', start_arrow=True)
    s.text(xs[1] + 20, 144, 'exposure to lane message: P99 ≤ 120 ms (SWRS-FCAM-0320)', size=6.2, weight=600, fill=C['teal_d'])
    s.text((xs[5] + xs[6]) / 2, 216, 'then ≤ 20 ms on CAN,', size=6, fill=C['muted'])
    s.text((xs[5] + xs[6]) / 2, 224, 'vibration starts', size=6, fill=C['muted'])
    s.box(8, 186, 292, 44, 'Alternative flows, documented separately', ['lane data invalid or late → no warning, NOT_AVAILABLE (MCU-0214)',
          'turn indicator on, or below 60 km/h → no warning (MCU-0212)'], kind='wait', size=6.2, tsize=6.8)
    s.text(300, 253, 'Total: 120 + 33 + 20 + 20 = 193 ms of the 300 ms allowed by SYS-FCAM-101', size=7, weight=700)
    return s.render()


@fig('f-5-3')
def _():
    s = Svg(600, 176, 'as53', 'Modes of ModeManager: OFF, INIT, LEARNING, NORMAL, BLOCKED and FAULT')
    pill(s, 50, 60, 64, 'OFF', C['muted'])
    pill(s, 170, 60, 64, 'INIT', C['muted'])
    pill(s, 318, 60, 84, 'LEARNING', C['ink'])
    pill(s, 510, 60, 84, 'NORMAL', C['teal'], h=24)
    pill(s, 510, 142, 84, 'BLOCKED', C['amber_d'])
    pill(s, 170, 142, 64, 'FAULT', C['red'])
    k = dict(color=C['ink'], sw=1.1, arrow='k')
    s.line(82, 60, 137, 60, **k)
    s.text(109, 54, 'power on', size=6.2)
    s.line(202, 60, 275, 60, **k)
    s.text(238, 54, 'images arrive', size=6.2)
    s.line(360, 60, 467, 60, **k)
    s.text(413, 54, 'mounting angles known', size=6.2)
    s.path('M170,49 C190,14 480,14 505,47', **k)
    s.text(338, 18, 'angles already stored from the last drive', size=6.2)
    s.line(500, 73, 500, 131, **k)
    s.text(494, 100, 'view blocked for 10 s', size=6.2, anchor='end')
    s.line(520, 131, 520, 73, **k)
    s.text(526, 100, 'view clear for 5 s', size=6.2, anchor='start')
    s.line(170, 71, 170, 131, **k)
    s.text(176, 100, 'no image for 500 ms (from any mode)', size=6.2, anchor='start')
    s.text(318, 82, 'lane data: invalid', size=6.2, fill=C['muted'], italic=True)
    s.text(464, 80, 'lane data: valid', size=6.2, anchor='end', fill=C['teal_d'], weight=700)
    s.text(318, 145, 'BLOCKED and FAULT: lane data invalid, driver informed, DTC stored', size=6.2, fill=C['muted'], italic=True)
    return s.render()


@fig('f-5-4')
def _():
    s = Svg(600, 186, 'as54', 'Latency budget from exposure to lane message: eight steps with 88 ms in total and 32 ms margin')
    parts = [('Exposure + sensor readout', 30, 'work'), ('Serial link + capture', 3, 'idle'), ('ISP', 8, 'run'), ('Rectify + resize', 4, 'run'),
             ('LaneNet on the accelerator', 25, 'run'), ('Point extraction', 5, 'run'), ('LaneEstimator', 8, 'run'), ('Lane message to the MCU', 5, 'lock'),
             ('Margin (27 %)', 32, 'wait')]
    x0, scale = 150, 3.5
    t = 0
    for i, (n, d, k) in enumerate(parts):
        y = 8 + i * 17
        s.text(x0 - 8, y + 9, n, size=6.8, anchor='end', weight=700 if k == 'wait' else 400)
        s.box(x0 + t * scale, y, d * scale, 13, kind=k, rx=2)
        s.text(x0 + (t + d) * scale + 5, y + 9, f'{d} ms', size=6.6, anchor='start', weight=600) if t + d < 115 else \
            s.text(x0 + (t + d / 2) * scale, y + 9, f'{d} ms', size=6.6, weight=700, fill=C['amber_d'])
        t += d
    y = 164
    s.line(x0, y, x0 + 120 * scale, y, C['muted'], 0.8)
    for v in range(0, 121, 20):
        s.line(x0 + v * scale, y - 2, x0 + v * scale, y + 2, C['muted'], 0.8)
        s.text(x0 + v * scale, y + 11, f'{v} ms', size=6.2, fill=C['muted'])
    s.line(x0 + 120 * scale, 4, x0 + 120 * scale, y, C['red'], 1, dash='3 2')
    s.text(x0 + 120 * scale - 4, 14, 'limit 120 ms (P99)', size=6.4, fill=C['red'], anchor='end', weight=600)
    return s.render()


@fig('f-6-1')
def _():
    s = Svg(600, 176, 'as61', 'The component LaneEstimator, its five units and the source files')
    for x, t in ((56, 'SWE.2 ARCHITECTURE'), (300, 'SWE.3 DETAILED DESIGN: UNITS'), (540, 'CODE')):
        s.text(x, 12, t, size=6.8, weight=700, fill=C['muted'])
    s.box(6, 56, 100, 50, 'LaneEstimator', ['component', 'gives I_LaneModel'], kind='run', size=6.2, tsize=7.6)
    s.rect(130, 20, 340, 148, C['teal_bg'], C['teal'], rx=6, extra=' stroke-dasharray="4 3"')
    s.line(106, 58, 130, 26, C['line'], 1)
    s.line(106, 104, 130, 162, C['line'], 1)

    def unit(x, y, w, t, r, main=False):
        s.rect(x, y, w, 32, C['teal'] if main else '#ffffff', C['teal'], rx=4)
        s.text(x + w / 2, y + 14, t, size=7, weight=700, fill='#ffffff' if main else C['teal_d'])
        s.text(x + w / 2, y + 24, r, size=5.9, fill='#ffffff' if main else C['muted'])
    unit(140, 32, 98, 'GroundProjector', 'pixel → metres on road')
    unit(251, 32, 98, 'LaneFitter', 'see design card', True)
    unit(362, 32, 98, 'LaneTracker', 'predicts with speed, yaw')
    unit(362, 82, 98, 'LaneQuality', 'sets status VALID or not')
    s.line(238, 48, 250, 48, C['ink'], 1, arrow='k')
    s.line(349, 48, 361, 48, C['ink'], 1, arrow='k')
    s.line(411, 64, 411, 81, C['ink'], 1, arrow='k')
    s.rect(140, 130, 320, 28, '#ffffff', C['line'], rx=4)
    s.text(300, 142, 'LaneStateMachine calls the units once per image', size=6.4, weight=700, fill=C['teal_d'])
    s.text(300, 152, 'SEARCHING → TRACKING → COASTING (no fit for up to 5 images) → LOST', size=6.2)
    s.rect(494, 20, 100, 148, C['ink'], C['ink'], rx=5)
    for i, n in enumerate(('lane/', ' ground_proj.cpp', ' lane_fit.cpp', ' tracker.cpp', ' quality.cpp', ' lane_sm.cpp')):
        s.text(502, 40 + i * 20, n.replace(' ', '\u00a0\u00a0'), size=6.4, mono=True, anchor='start', fill='#7fd6d7' if 'fit' in n else '#ffffff')
    s.line(470, 94, 493, 94, C['muted'], 1, arrow='a')
    return s.render()


@fig('f-6-sm')
def _():
    s = Svg(600, 196, 'as6s', 'State machine of the unit WarnDecision: STANDBY, READY, WARNING, WAIT and NOT_AVAILABLE')
    pill(s, 60, 60, 84, 'STANDBY', C['muted'])
    pill(s, 250, 60, 70, 'READY', C['teal'])
    pill(s, 500, 60, 84, 'WARNING', C['red'])
    pill(s, 375, 118, 60, 'WAIT', C['ink'])
    pill(s, 90, 158, 104, 'NOT_AVAILABLE', C['amber_d'])
    k = dict(color=C['ink'], sw=1.1, arrow='k')
    s.line(103, 55, 214, 55, **k)
    s.text(158, 41, '≥ 60 km/h, switch on,', size=6)
    s.text(158, 49, 'no turn indicator', size=6)
    s.line(285, 60, 457, 60, **k)
    s.text(371, 46, '2 lane messages in a row', size=6.2)
    s.text(371, 54, 'with DistanceToLine ≤ 0', size=6.2)
    s.path('M500,71 C500,104 460,118 406,118', **k)
    s.text(489, 112, 'DistanceToLine ≥ 0.10 m', size=6.2, anchor='start')
    s.path('M344,118 C290,118 262,104 254,71', **k)
    s.text(283, 116, 'after 2 s', size=6.2, anchor='end')
    s.path('M143,158 C205,158 238,120 244,72', **k)
    s.text(206, 156, '3 valid lane messages in a row', size=6.2, anchor='start')
    s.text(8, 14, 'Evaluated once per 10 ms cycle, after the lane data check. Counters are uint16 and stop at their maximum.', size=6.4,
           anchor='start', fill=C['muted'])
    s.text(8, 180, 'From any state: 20 cycles (200 ms) without valid lane data → NOT_AVAILABLE; at 300 cycles (3 s) → Dem event FAILED, once.', size=6.4, anchor='start')
    s.text(8, 191, 'From READY, WARNING and WAIT: turn indicator on, below 60 km/h or switch off → STANDBY.', size=6.4, anchor='start')
    return s.render()


@fig('f-8-1')
def _():
    s = Svg(600, 226, 'as81', 'Integration sequence in five steps, from the camera capture to both processors on the target')
    rows = [
        ('Step 1', [(62, 'Capture + ISP', 1)], 'Replay of recorded raw images', 'I_RawFrame format, timestamps, 30 Hz, no lost image'),
        ('Step 2', [(62, 'Capture + ISP', 0), (128, 'Rectify + LaneNet', 1)], '+ reference mounting angles', 'I_LanePoints, buffer ownership, ≤ 75 ms after exposure'),
        ('Step 3', [(62, 'Capture + ISP', 0), (128, 'Rectify + LaneNet', 0), (214, 'LaneEstimator', 1)], '+ component verification on labelled drives', 'I_LaneModel, error ≤ 10 cm, ≤ 8 ms'),
        ('Step 4', [(62, 'lane branch (steps 1–3)', 0), (214, 'Output + modes', 1)], '+ LaneOutput, ModeManager, simulated MCU', 'modes, E2E protection, P99 ≤ 120 ms'),
    ]
    ww = {'Capture + ISP': 60, 'Rectify + LaneNet': 80, 'LaneEstimator': 72, 'lane branch (steps 1–3)': 146, 'Output + modes': 72}
    for i, (st, bs, how, ver) in enumerate(rows):
        y = 6 + i * 42
        s.box(6, y, 48, 32, st, kind='work', tsize=7)
        for x, t, new in bs:
            s.rect(x, y, ww[t], 32, C['teal'] if new else C['teal_bg'], C['teal'], rx=4)
            s.text(x + ww[t] / 2, y + 18.5, t, size=6.4, weight=700 if new else 400, fill='#ffffff' if new else C['teal_d'])
        s.text(300, y + 12, how, size=6.4, anchor='start', fill=C['muted'])
        s.text(300, y + 23, 'Verify: ' + ver, size=6.4, anchor='start', weight=600)
    y = 174
    s.box(6, y, 48, 46, 'Step 5', ['target'], kind='lock', tsize=7, size=6)
    s.box(62, y, 224, 20, 'integrated SoC software', kind='run', tsize=6.4)
    s.box(62, y + 26, 224, 20, 'MCU: LdwMgr + SpeedLimitMgr + basic software', kind='lock', tsize=6.4)
    s.text(300, y + 12, 'Real Ethernet link and CAN, both processors on B-sample', size=6.4, anchor='start', fill=C['muted'])
    s.text(300, y + 24, 'Verify: sequence across both processors, lost lane data,', size=6.4, anchor='start', weight=600)
    s.text(300, y + 35, 'start-up order, load and memory against the objectives', size=6.4, anchor='start', weight=600)
    return s.render()


@fig('f-8-2')
def _():
    s = Svg(600, 262, 'as82', 'Seven steps to integrate an AUTOSAR software component, and five integration verification measures')
    w, h = 136, 44
    xs = [6, 157, 308, 459]
    chain(s, xs, 6, w, h, [('1 · SWC description', ['ARXML: ports, runnables,', 'RTE events']), ('2 · ECU composition', ['connect ports to Com signals', 'and to other SWCs']),
                           ('3 · RTE contract phase', ['generate Rte_LdwMgr.h,', 'compile the SWC against it']), ('4 · BSW configuration', ['Os task mapping, Com, E2E,', 'Dem, NvM'])], 'lock', color='k', size=6.1, tsize=6.9)
    s.line(527, 50, 527, 65, C['muted'], 1, arrow='k')
    s.box(459, 66, w, h, '5 · Generation', ['RTE + BSW code, validation', 'without errors'], kind='lock', size=6.1, tsize=6.9)
    s.box(308, 66, w, h, '6 · Build + link', ['memory sections, map file,', 'stack configuration'], kind='lock', size=6.1, tsize=6.9)
    s.box(6, 66, 287, h, '7 · Integration verification on target (SWE.5 BP4)', ['port connections · order of runnables · runtime ·', 'CAN trace · Dem event to DTC, read by UDS'], kind='work', size=6.1, tsize=6.9)
    s.line(459, 88, 445, 88, C['muted'], 1, arrow='k')
    s.line(308, 88, 294, 88, C['muted'], 1, arrow='k')
    s.rect(6, 124, 588, 132, C['grey_bg'], C['line'], rx=5)
    s.text(16, 139, 'Example integration verification measures for LdwMgr (each one traces to its architecture in chapter 5)', size=7, weight=700, anchor='start')
    for i, (n, t) in enumerate((
            ('01', 'Second lane message with a crossing → LdwRequest on CAN within 40 ms (decision + CAN). CANoe stimulus, 500 crossings'),
            ('03', 'LdwMgr_Run10ms runs after the receive processing of Com in the same 10 ms task. OS trace'),
            ('05', 'Runtime of LdwMgr_Run10ms ≤ 80 µs, period 10 ms ± 1 ms. Timing tool on target, 10 min at full bus load'),
            ('07', 'SoC held in reset → NOT_AVAILABLE after 200 ms (+ one cycle), DTC after 3 s, readable with UDS 0x19. CANoe test'),
            ('09', 'RAM ≤ 1 KB and stack ≤ 256 B. Map file and stack measurement'))):
        y = 157 + i * 21
        s.text(16, y, 'IVM-MCU-LDW-' + n, size=6.6, weight=700, anchor='start', fill=C['violet'])
        s.text(88, y, t, size=6.6, anchor='start')
    return s.render()


@fig('f-9-1')
def _():
    s = Svg(600, 206, 'as91', 'Video injection bench: scene player, injection box, ECU under test, CAN tool, and a logger that gives the verdict')
    s.box(6, 14, 130, 52, 'Scene player', ['recorded or simulated drive', 'knows the true lane position'], kind='wait', size=6.2, tsize=7.2)
    s.box(166, 14, 112, 52, 'Video injection box', ['replaces the camera,', 'same serial link'], kind='work', size=6.2, tsize=7.2)
    s.box(308, 14, 130, 52, 'Front camera ECU', ['B-sample, SoC + MCU', 'software build under test'], kind='run', size=6.2, tsize=7.2, sw=1.6)
    s.box(478, 14, 116, 52, 'CAN tool (e.g. CANoe)', ['speed, turn indicator,', 'UDS, plays steering ECU'], kind='work', size=6.2, tsize=6.8)
    s.line(136, 40, 165, 40, C['ink'], 1.2, arrow='k')
    s.line(278, 40, 307, 40, C['ink'], 1.2, arrow='k')
    s.line(439, 40, 477, 40, C['ink'], 1.2, arrow='k', start_arrow=True)
    s.text(151, 34, 'video', size=5.9, fill=C['muted'])
    s.text(458, 34, 'CAN', size=5.9, fill=C['muted'])
    s.box(76, 132, 448, 44, 'Logger + test automation: one common clock', ['compares true crossing, injected image, lane message and LdwRequest → verdict per run'], kind='ok', size=6.4, tsize=7.4)
    for x, t in ((100, 'true crossing'), (222, 'time of injected image'), (373, 'lane message (Ethernet tap)'), (508, 'LdwRequest')):
        s.line(x, 67, x, 131, C['green'], 1.1, arrow='g')
        s.text(x + 5, 101, t, size=6.1, anchor='start', fill=C['green_d'])
    s.path('M71,14 L71,6 L536,6 L536,13', C['muted'], 0.9, arrow='a', dash='3 2')
    s.text(300, 196, 'The scene player also sends the matching speed and yaw rate, so that video and CAN tell the same story.', size=6.4, fill=C['muted'])
    return s.render()


@fig('f-11-2')
def _():
    s = Svg(600, 112, 'asb2', 'Content of the release baseline FCAM_R2.0: twelve versioned items')
    s.rect(4, 4, 592, 104, C['navy_bg'], C['ink'], rx=6)
    s.text(14, 18, 'Baseline FCAM_R2.0: one identifiable, reproducible set', size=7.6, weight=700, anchor='start')
    items = [('SW requirements', 'baseline rev. 14'), ('Architecture', 'model v2.0'), ('Detailed design', 'docs @ tag'), ('Source code', 'git tag R2.0'),
             ('AUTOSAR config', 'rev. 87'), ('Third-party', 'BSW, SDK, runtime'), ('Test specs', 'SWE.4/5/6 @ tag'), ('Test results', 'build RC3'),
             ('Toolchain', 'compiler, generators'), ('Parameters', 'warning, camera'), ('ML models', 'weights + dataset ID'), ('Release notes', 'known issues')]
    for i, (t, r) in enumerate(items):
        x, y = 14 + (i % 6) * 96, 26 + (i // 6) * 39
        s.rect(x, y, 90, 33, '#ffffff', C['ink'], rx=4)
        s.text(x + 45, y + 14, t, size=6.8, weight=700)
        s.text(x + 45, y + 25, r, size=6.2, fill=C['muted'])
    return s.render()


@fig('f-11-3')
def _():
    s = Svg(600, 118, 'asb3', 'Two chains of six steps: problem resolution and change request management')
    xs = [6 + i * 100.5 for i in range(6)]
    s.text(6, 12, 'SUP.9 PROBLEM', size=7, weight=700, anchor='start', fill=C['red'])
    chain(s, xs, 18, 86, 32, [('Record', ['SWV-FCAM-0320 fails']), ('Analyse', ['root cause, impact']), ('Decide', ['fix / defer / accept']),
                              ('Resolve', ['code + design fix']), ('Verify', ['re-run + regression']), ('Close + trend', ['status reported'])], 'bad', color='a')
    s.text(6, 73, 'SUP.10 CHANGE', size=7, weight=700, anchor='start')
    chain(s, xs, 79, 86, 32, [('Record', ['OEM: new signal']), ('Impact analysis', ['follow the traces']), ('Approve', ['CCB / OEM']),
                              ('Implement', ['reqs → design → code']), ('Verify', ['affected measures']), ('Close', ['linked to baseline'])], 'work', color='a')
    return s.render()


@fig('f-12-2')
def _():
    s = Svg(600, 136, 'asc2', 'Golden thread for the lane departure warning: twelve linked items from system requirement to change history')
    xs = [6 + i * 100.5 for i in range(6)]
    top = [('SYS-FCAM-101', ['warn ≤ 300 ms', 'req. tool'], 'idle'), ('SWRS-MCU-0210', ['request ≤ 20 ms', 'req. tool'], 'idle'),
           ('LdwMgr', ['+ sequence diagram', 'architecture'], 'work'), ('DD-LDW-SM', ['state machine', 'design page'], 'work'),
           ('warn_decision.c', ['MR !1432', 'GitLab'], 'work'), ('Review', ['checklist, approval', 'MR record'], 'work')]
    bot = [('CR / PR history', ['what changed, why', 'SUP.9 / SUP.10'], 'lock'), ('Baseline', ['FCAM_R2.0', 'CM record'], 'ok'),
           ('Summary R2.0', ['coverage + verdict', 'release report'], 'ok'), ('SWV-MCU-0210', ['200 runs, max 14 ms', 'bench report RC3'], 'run'),
           ('IVM-MCU-LDW-01', ['message → CAN', 'nightly result'], 'run'), ('UVM-LDW-07', ['unit test result', 'CI build 5521'], 'run')]
    for i in range(6):
        for (t, r, k), y in ((top[i], 6), (bot[i], 84)):
            s.box(xs[i], y, 86, 46, t, r, kind=k, size=6.1, tsize=6.9)
        if i:
            s.line(xs[i - 1] + 86, 29, xs[i] - 1, 29, C['amber'], 1.4, arrow='m')
            s.line(xs[i], 107, xs[i - 1] + 87, 107, C['amber'], 1.4, arrow='m')
    s.line(xs[5] + 43, 52, xs[5] + 43, 83, C['amber'], 1.4, arrow='m')
    return s.render()


def main():
    page = BOOK / 'ch' / 'aspice.html'
    html = page.read_text(encoding='utf-8')
    for fid, svg in FIGS.items():
        html, n = re.subn(rf'(<figure id="{fid}" class="paper">)<svg.*?</svg>', lambda m: m.group(1) + svg, html, flags=re.S)
        assert n == 1, f'{fid}: found {n} times'
    page.write_text(html, encoding='utf-8')
    print(f'{len(FIGS)} figures written to {page.name}')


if __name__ == '__main__':
    main()
