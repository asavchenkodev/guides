"""Figures for ch/functional-safety.html (inline SVG). Run through tools/write/assemble.py.

Numbers drawn or used by the page scripts come from experiments/numbers.py (illustrative example values).
The interactive figures (e2e, ftacalc, sotif, taracalc) are empty SVGs filled by the page script interactive.js.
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


def label(s, x, y, t, size=6.2, fill=C['muted'], anchor='middle', weight=400):
    s.text(x, y, t, size=size, fill=fill, anchor=anchor, weight=weight)


def gate(s, cx, cy, kind='or', col=C['ink']):
    """Fault-tree gate whose output (top) is at (cx, cy - 10) and inputs (bottom) at cy + 9."""
    if kind == 'or':
        d = (f'M{cx-11},{cy+9} Q{cx-11},{cy-3} {cx},{cy-10} Q{cx+11},{cy-3} {cx+11},{cy+9} '
             f'Q{cx},{cy+3} {cx-11},{cy+9} Z')
    else:
        d = f'M{cx-11},{cy+9} L{cx-11},{cy} A11,10 0 0 1 {cx+11},{cy} L{cx+11},{cy+9} Z'
    s.path(d, col, 1.0, fill=C['paper'])
    s.text(cx, cy + 6, 'OR' if kind == 'or' else 'AND', size=4.8, weight=700, fill=col)


# ---------------------------------------------------------------- 1.2 item definition
@fig('item')
def _():
    s = Svg(560, 300, 'f11', 'Item definition of the camera-radar AEB with its boundary and interfaces')
    # environment
    s.box(10, 60, 72, 180, 'Environment', ['road, traffic,', 'pedestrians,', 'light, weather', '', 'and the driver', '(HMI, pedals)'],
          kind='idle', size=6.2)
    # boundary
    s.rect(96, 22, 302, 268, 'none', C['ink'], sw=1.0, rx=6, extra=' stroke-dasharray="5 3"')
    s.text(247, 16, 'Item: AEB with pedestrian detection (boundary of this analysis)', size=7, weight=700)
    s.box(108, 52, 92, 58, 'Front camera', ['image sensor', 'serializer', 'behind windscreen'], kind='work', size=6.3)
    s.box(108, 196, 92, 58, 'Front radar ECU', ['own processor', 'object list', 'in the bumper'], kind='work', size=6.3)
    s.rect(224, 36, 164, 244, C['grey_bg'], C['ink'], sw=0.9, rx=5)
    s.text(306, 48, 'ADAS ECU', size=7.4, weight=700)
    s.box(232, 56, 148, 98, 'SoC under a hypervisor', ['safety RTOS partition:', 'ISP, detection network,', 'fusion, camera checks',
                                                       '', 'Linux partition (QM):', 'recording, visualisation'], kind='run', size=6.2)
    s.box(232, 178, 148, 92, 'Safety MCU (lockstep)', ['AUTOSAR Classic', 'braking decision, limiter,', 'degradation modes,',
                                                       'E2E and SecOC'], kind='ok', size=6.2)
    arrow(s, 82, 90, 106, 82, 't')
    arrow(s, 82, 210, 106, 222, 't')
    arrow(s, 201, 80, 230, 92, 'k')
    label(s, 214, 74, 'video')
    label(s, 214, 104, 'coax')
    arrow(s, 201, 228, 230, 228, 'k')
    label(s, 215, 222, 'objects')
    label(s, 215, 240, 'Ethernet')
    arrow(s, 306, 155, 306, 176, 'k')
    label(s, 312, 168, 'camera objects (E2E)', anchor='start')
    # outside
    s.box(430, 52, 120, 50, 'Gateway', ['to head unit, telematics,', 'OBD diagnostic port'], kind='idle', size=6.2)
    s.box(430, 160, 120, 52, 'Brake system (ESC)', ['executes and limits', 'deceleration requests'], kind='idle', size=6.2)
    s.box(430, 228, 120, 36, 'Instrument cluster', ['warnings, availability'], kind='idle', size=6.2)
    arrow(s, 381, 178, 428, 178, 'k')
    label(s, 405, 173, 'brake request')
    arrow(s, 428, 198, 383, 198, 'a', dash='3 2')
    label(s, 405, 209, 'speed, yaw rate')
    arrow(s, 381, 246, 428, 246, 'k')
    label(s, 405, 241, 'warnings')
    s.line(490, 103, 490, 158, C['ink'], 1.0)
    label(s, 494, 128, 'chassis bus', anchor='start')
    label(s, 494, 137, '(CAN FD)', anchor='start')
    s.text(490, 274, 'outside the item: stated assumptions', size=6.2, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 1.3 work-product flow
@fig('flow')
def _():
    s = Svg(560, 340, 'f12', 'Work products of functional safety, SOTIF and cybersecurity and how they feed each other')
    s.box(18, 10, 530, 24, None, ['Item definition: function, boundary, interfaces, assumptions'], kind='work', size=7)
    cols = [
        (18, 122, 'Functional safety', ['HARA', 'Safety goals · ASIL, FTTI', 'Functional safety concept', 'Technical safety concept',
                                        'HW/SW design, verification'], 'run'),
        (282, 128, 'SOTIF', ['Specification, ODD', 'Hazards, acceptance criteria', 'Triggering conditions',
                             'Functional modifications', 'Validation: replay, sim, tests'], 'wait'),
        (424, 124, 'Cybersecurity', ['TARA', 'Cybersecurity goals, CAL', 'Cybersecurity concept', 'Controls in the design',
                                     'Fuzzing, penetration tests'], 'lock'),
    ]
    ys = [56, 94, 132, 170, 208]
    for x, w, title, items, k in cols:
        s.text(x + w / 2, 50, title, size=7, weight=700, fill=KIND[k][2])
        for i, (y, t) in enumerate(zip(ys, items)):
            s.box(x, y + 2, w, 26, None, [t], kind=k, size=6.5)
            if i:
                arrow(s, x + w / 2, ys[i - 1] + 29, x + w / 2, y + 1, 'a')
        arrow(s, x + w / 2, 35, x + w / 2, 57, 'a')
    # analyses column
    s.text(208, 50, 'Safety analyses', size=7, weight=700, fill=C['red'])
    s.box(156, 134, 104, 26, None, ['FMEA, FTA, SW analysis'], kind='bad', size=6.5)
    s.box(156, 172, 104, 26, None, ['FMEDA, DFA'], kind='bad', size=6.5)
    s.box(156, 210, 104, 26, None, ['Fault injection'], kind='bad', size=6.5)
    arrow(s, 141, 180, 154, 150, 'r')
    arrow(s, 154, 140, 141, 142, 'r', dash='3 2')
    label(s, 208, 126, 'new requirements ←', fill=C['red'])
    arrow(s, 141, 222, 154, 222, 'r')
    # cross links
    arrow(s, 282, 160, 262, 186, 'm', dash='3 2')
    label(s, 271, 248, 'common causes ↔ common triggering conditions', size=5.8, fill=C['amber_d'])
    # cases
    s.box(18, 262, 242, 26, None, ['Safety case (GSN) · confirmation measures'], kind='run', size=6.6)
    s.box(282, 262, 128, 26, None, ['SOTIF argument'], kind='wait', size=6.6)
    s.box(424, 262, 124, 26, None, ['Cybersecurity case'], kind='lock', size=6.6)
    for x in (79, 208, 346, 486):
        arrow(s, x, 237, x, 260, 'a')
    s.box(18, 300, 530, 24, None, ['Release for production · field monitoring · change and update management (R156)'], kind='ok', size=6.6)
    s.path('M14,312 L8,312 L8,22 L16,22', C['green'], 0.9, dash='3 2', arrow='g')
    label(s, 6, 335, 'every change and field finding re-enters the loop', anchor='start', size=5.8, fill=C['green_d'])
    return s.render()


# ---------------------------------------------------------------- 2.5 FTTI
@fig('ftti')
def _():
    s = Svg(560, 168, 'f21', 'Fault-tolerant time interval with detection and reaction budgets for SG1')
    tl = Timeline(s, ['Without mechanisms', 'Fault handling', 'Item state'], x0=96, y0=34, lane_h=24, gap=10,
                  t0=-40, t1=380, x1=548)
    tl.seg(0, 0, 300, 'unintended deceleration; follower margin used up', 'bad', size=6.4)
    tl.seg(1, 0, 100, 'FDTI ≤ 100 ms (3 frames)', 'wait', size=6.2)
    tl.seg(1, 100, 250, 'FRTI ≤ 150 ms (release pressure)', 'run', size=6.2)
    tl.seg(1, 250, 300, 'margin', 'ok', size=6.2)
    tl.seg(2, -40, 0, 'normal', 'idle', size=6.2)
    tl.seg(2, 0, 250, 'fault active, request limited', 'wait', size=6.2)
    tl.seg(2, 250, 380, 'safe state: no request', 'ok', size=6.2)
    x0, x3 = tl.x(0), tl.x(300)
    s.line(x0, 18, x0, tl.bottom() + 4, C['red'], 1.2)
    s.text(x0, 14, 'fault at t = 0', size=6.4, fill=C['red'], weight=700)
    s.line(x3, 18, x3, tl.bottom() + 4, C['red'], 1.0, dash='3 2')
    s.text(x3, 14, 'hazardous event possible', size=6.4, fill=C['red'])
    yb = tl.bottom() + 16
    s.line(x0, yb, x3, yb, C['ink'], 0.9, arrow='k', start_arrow=True)
    s.text((x0 + x3) / 2, yb - 3, 'FTTI = 300 ms ≥ FDTI + FRTI (fault handling time interval)', size=6.6, weight=700)
    tl.axis([0, 50, 100, 150, 200, 250, 300, 350], ' ms', y=yb + 8)
    return s.render()


# ---------------------------------------------------------------- 3.3 decomposition
@fig('decomp')
def _():
    s = Svg(560, 250, 'f31', 'ASIL decomposition of FSR-1 into a camera channel B(C) and a radar channel A(C)')
    s.box(196, 8, 168, 26, None, ['SG1 · ASIL C: no unjustified full braking'], kind='work', size=6.8)
    s.box(150, 46, 260, 26, None, ['FSR-1 · ASIL C: full braking only with two-channel confirmation'], kind='work', size=6.8)
    arrow(s, 280, 35, 280, 45, 'k')
    s.rect(28, 86, 504, 82, 'none', C['amber'], sw=1.0, rx=6, extra=' stroke-dasharray="4 3"')
    s.box(40, 96, 214, 58, 'Camera channel · ASIL B(C)', ['link and frame checks, ISP, detection network,',
                                                         'object list with E2E and timestamps',
                                                         'developed with ASIL B methods'], kind='run', size=6.2)
    s.box(306, 96, 214, 58, 'Radar channel · ASIL A(C)', ['radar ECU, own supply,', 'object list with its own E2E data ID',
                                                         'developed with ASIL A methods'], kind='lock', size=6.2)
    s.lines(280, 116, ['DFA:', 'no shared', 'cause'], size=6.4, fill=C['amber_d'], weight=700)
    arrow(s, 280, 73, 147, 94, 'k')
    arrow(s, 280, 73, 413, 94, 'k')
    s.box(176, 182, 208, 24, None, ['AND: both channels confirm · ASIL C (safety MCU)'], kind='ok', size=6.6)
    arrow(s, 147, 155, 230, 180, 't')
    arrow(s, 413, 155, 330, 180, 'm')
    s.box(176, 216, 208, 24, None, ['Limiter, E2E + SecOC output · ASIL C'], kind='ok', size=6.6)
    arrow(s, 280, 207, 280, 215, 'g')
    s.box(420, 216, 120, 24, None, ['Brake system (A-1)'], kind='idle', size=6.6)
    arrow(s, 385, 228, 418, 228, 'k')
    s.text(20, 196, 'hardware metrics: still', size=6, fill=C['muted'], anchor='start')
    s.text(20, 205, 'against ASIL C targets', size=6, fill=C['muted'], anchor='start')
    s.text(20, 222, 'integration and tests', size=6, fill=C['muted'], anchor='start')
    s.text(20, 231, 'of the combination: ASIL C', size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 4.2 three-level monitoring
@fig('egas')
def _():
    s = Svg(560, 236, 'f41', 'Three-level monitoring concept applied to the AEB')
    rows = [
        (14, 'Level 1 · function', 'SoC, QM / ASIL B(C)', ['perception, tracking, fusion,', 'braking proposal with target and TTC'], 'run'),
        (88, 'Level 2 · function monitoring', 'safety MCU, ASIL C, protected partition',
         ['radar confirmation of every target, own TTC,', 'authority limiter, input age and E2E checks'], 'ok'),
        (162, 'Level 3 · controller monitoring', 'PMIC + MCU self-tests',
         ['question-answer watchdog, instruction and', 'RAM tests, clock and voltage monitors'], 'wait'),
    ]
    for y, t, sub, r, k in rows:
        fill, stroke, tc = KIND[k]
        s.rect(14, y, 374, 60, fill, stroke, rx=5)
        s.text(24, y + 15, t, size=7.4, weight=700, fill=tc, anchor='start')
        s.text(24, y + 26, sub, size=6.2, fill=C['muted'], anchor='start', italic=True)
        s.lines(24, y + 40, r, size=6.4, anchor='start', fill=C['ink'])
    s.box(440, 82, 108, 72, 'Brake request', ['to the brake system', 'output enable gated', 'by L2 and L3'], kind='work', size=6.3)
    arrow(s, 200, 75, 200, 87, 'k')
    label(s, 206, 83, 'proposal and objects', anchor='start')
    arrow(s, 389, 112, 438, 112, 'g')
    label(s, 414, 106, 'request')
    arrow(s, 389, 128, 438, 130, 'r', dash='3 2')
    label(s, 414, 141, 'inhibit', fill=C['red'])
    s.line(300, 161, 300, 149, C['amber'], 1.0, arrow='m', start_arrow=True)
    label(s, 306, 158, 'question / answer', anchor='start', fill=C['amber_d'])
    s.path('M389,192 L494,192 L494,156', C['red'], 1.0, arrow='r', dash='3 2')
    label(s, 470, 204, 'disable (hardware path)', fill=C['red'])
    s.text(280, 232, 'complexity sits in level 1; level 2 is small enough to develop to the goal’s ASIL; level 3 checks the hardware of level 2',
           size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.4 E2E (drawn by the page script)
@fig('e2e')
def _():
    s = Svg(560, 236, 'f42', 'Interactive: an E2E receiver with check statuses and state machine', svg_id='e2e')
    s.raw('<g id="e2e-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 4.7 degradation modes
@fig('modes')
def _():
    s = Svg(560, 214, 'f43', 'Degradation modes of the AEB')
    s.box(18, 80, 120, 54, 'FULL', ['camera + radar', 'warnings and full braking'], kind='ok', size=6.3, tsize=8)
    s.box(222, 18, 136, 54, 'RADAR ONLY', ['camera channel invalid', 'warnings, jerk ≤ 4 m/s²'], kind='wait', size=6.3, tsize=8)
    s.box(222, 142, 136, 54, 'CAMERA ONLY', ['radar channel invalid', 'warnings, jerk ≤ 4 m/s²'], kind='wait', size=6.3, tsize=8)
    s.box(430, 80, 118, 54, 'OFF', ['no requests', 'driver informed'], kind='bad', size=6.3, tsize=8)
    arrow(s, 139, 92, 220, 50, 'r')
    label(s, 194, 86, 'camera invalid', fill=C['red'])
    label(s, 194, 94, '≤ 100 ms', fill=C['red'])
    arrow(s, 139, 122, 220, 164, 'r')
    label(s, 166, 154, 'radar invalid', fill=C['red'])
    arrow(s, 359, 50, 428, 92, 'r')
    arrow(s, 359, 164, 428, 122, 'r')
    label(s, 434, 70, 'second channel lost', fill=C['red'], anchor='start')
    arrow(s, 139, 107, 428, 107, 'r')
    label(s, 284, 103, 'decision, output or MCU fault', fill=C['red'])
    s.path('M222,30 Q120,22 70,78', C['green'], 0.9, arrow='g', dash='3 2')
    s.path('M222,184 Q120,194 70,136', C['green'], 0.9, arrow='g', dash='3 2')
    label(s, 92, 26, 'fault gone for debounce time', fill=C['green_d'])
    label(s, 92, 204, 'latched faults: next ignition cycle', fill=C['green_d'])
    return s.render()


# ---------------------------------------------------------------- 5.3 fault tree
@fig('fta')
def _():
    s = Svg(560, 286, 'f51', 'Fault tree for the violation of SG1')
    s.box(150, 8, 260, 30, None, ['SG1 violated: brake request above 4 m/s² or longer than 300 ms',
                                  'without a collision-relevant object'], kind='bad', size=6.4)
    gate(s, 280, 54, 'or', C['red'])
    s.line(280, 38, 280, 44, C['red'], 1)
    xs = [70, 205, 352, 492]
    s.line(xs[0], 72, xs[-1], 72, C['ink'], 0.9)
    s.line(280, 63, 280, 72, C['ink'], 0.9)
    texts = [('Decision element', ['computes a request', '(MCU fault not caught)']),
             ('Output path', ['brake request corrupted', 'or inserted, E2E misses it']),
             ('Both channels', ['report the same phantom', 'at the same time']),
             ('Common cause', ['one cause hits both', 'channels (β factor)'])]
    for x, (t, r) in zip(xs, texts):
        s.line(x, 72, x, 82, C['ink'], 0.9)
        s.box(x - 62, 82, 124, 40, t, r, kind='work', size=6.1, tsize=6.8)
    for x, txt in ((70, 'lockstep DC 99%'), (205, 'CRC residual'), (492, 'shared supply, signal, code')):
        s.line(x, 122, x, 134, C['ink'], 0.9)
        s.circle(x, 142, 8, C['paper'], C['ink'])
        label(s, x, 162, txt)
    gate(s, 352, 140, 'and', C['ink'])
    s.line(352, 122, 352, 130, C['ink'], 0.9)
    s.line(300, 158, 404, 158, C['ink'], 0.9)
    s.line(352, 149, 352, 158, C['ink'], 0.9)
    for x, t, r, k in ((300, 'Camera channel', ['phantom in path,', 'not detected'], 'run'),
                       (404, 'Radar channel', ['confirming object,', 'not detected'], 'lock')):
        s.line(x, 158, x, 168, C['ink'], 0.9)
        s.box(x - 50, 168, 100, 38, t, r, kind=k, size=6.1, tsize=6.8)
        s.line(x, 206, x, 216, C['ink'], 0.9)
        s.circle(x, 224, 8, C['paper'], C['ink'])
    label(s, 300, 244, 'λ = 200 FIT, DC 90%')
    label(s, 404, 244, 'λ = 100 FIT, DC 90%')
    s.text(18, 268, 'Minimal cut sets: {decision fault}, {output corruption}, {common cause}, {camera phantom, radar confirmation}.',
           size=6.5, anchor='start', weight=700)
    s.text(18, 279, 'Circles are basic events; the AND gate is the only place where the decomposition reduces the rate.',
           size=6.3, anchor='start', fill=C['muted'])
    return s.render()


@fig('ftacalc')
def _():
    s = Svg(560, 190, 'f52', 'Interactive: contributions of the minimal cut sets of SG1', svg_id='ftac')
    s.raw('<g id="ftac-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 6.1 partitioning
@fig('partition')
def _():
    s = Svg(560, 270, 'f61', 'Partitioning of the ADAS ECU for freedom from interference')
    s.rect(10, 10, 362, 252, C['grey_bg'], C['ink'], rx=6)
    s.text(191, 24, 'SoC', size=7.6, weight=700)
    s.box(196, 32, 166, 92, 'Safety RTOS guest · ASIL B(C)', ['camera input and freeze checks', 'inference runtime, post-processing',
                                                           'fusion, E2E sender', 'own memory, own CPU windows'], kind='run', size=6.2)
    s.box(20, 32, 166, 92, 'Linux guest · QM', ['recording, visualisation', 'connectivity, logging', 'update client',
                                                 'may crash, restart alone'], kind='idle', size=6.2)
    s.box(20, 132, 342, 26, None, ['Safety-certified hypervisor: stage-2 translation, time partitions, shared-memory windows'],
          kind='work', size=6.4)
    hw = [('ISP', 20), ('NPU', 92), ('GPU', 164), ('Ethernet', 236)]
    for t, x in hw:
        s.box(x, 168, 64, 34, t, ['via SMMU'], kind='lock', size=6.0, tsize=6.8)
    s.box(306, 168, 56, 34, 'Video in', ['via SMMU'], kind='lock', size=6.0, tsize=6.8)
    s.box(20, 212, 342, 40, 'Shared: L3 cache, interconnect, DRAM', ['cache partitioning, memory-bandwidth regulation,',
                                                                     'ECC; WCET of safety tasks measured under QM load'],
          kind='wait', size=6.2)
    s.rect(388, 10, 162, 172, C['green_bg'], C['green'], rx=6)
    s.text(469, 24, 'Safety MCU (lockstep)', size=7.4, weight=700, fill=C['green_d'])
    s.box(398, 32, 142, 54, 'OS-Application · ASIL C', ['decision, limiter, modes,', 'E2E check, watchdog manager'], kind='ok', size=6.2)
    s.box(398, 94, 142, 40, 'OS-Application · QM', ['diagnostics, parts of COM'], kind='idle', size=6.2)
    s.box(398, 142, 142, 30, None, ['MPU per OS-Application, timing protection'], kind='work', size=6.1)
    s.box(388, 204, 162, 48, 'PMIC', ['question-answer watchdog,', 'voltage monitors, output disable'], kind='wait', size=6.2)
    arrow(s, 363, 74, 396, 62, 't')
    label(s, 380, 56, 'objects', size=5.8)
    label(s, 380, 90, '(E2E)', size=5.8)
    s.line(469, 183, 469, 202, C['amber'], 1.0, arrow='m', start_arrow=True)
    label(s, 476, 196, 'Q&A', anchor='start', fill=C['amber_d'])
    return s.render()


# ---------------------------------------------------------------- 7.4 trace chain
@fig('trace')
def _():
    s = Svg(560, 200, 'f71', 'Trace chain of the camera freeze detection from safety goal to evidence')
    top = [('SG1 · ASIL C', ['no unjustified full braking']),
           ('FSR-3', ['detect stale or repeated', 'inputs within 100 ms']),
           ('TSR-11', ['frame counter, 2 bad frames', '→ channel invalid ≤ 67 ms']),
           ('SWR-112', ['FreezeMonitor: counter must', 'advance by 1 per frame'])]
    bot = [('Safety case', ['Sn-7: timing evidence', 'for G5 (Figure 10.1)']),
           ('HIL test FI-03', ['serializer repeat mode,', '200 runs, max 67 ms']),
           ('Unit tests UT-FM-01..07', ['boundaries, wrap-around,', 'MC/DC 100%']),
           ('Code', ['FreezeMonitor unit', 'revision 14'])]
    xs = [12, 152, 292, 432]
    for x, (t, r) in zip(xs, top):
        s.box(x, 20, 116, 46, t, r, kind='work', size=6.2, tsize=7)
    for x, (t, r) in zip(xs, bot):
        k = 'ok' if t == 'Safety case' else 'run'
        s.box(x, 124, 116, 46, t, r, kind=k, size=6.2, tsize=7)
    for a, b in zip(xs, xs[1:]):
        arrow(s, a + 117, 43, b - 1, 43, 'k')
    label(s, 140, 14, 'refines')
    label(s, 280, 14, 'refines')
    label(s, 420, 14, 'refines')
    arrow(s, 490, 67, 490, 122, 'k')
    label(s, 495, 98, 'implemented by', anchor='start')
    arrow(s, 470, 67, 362, 122, 'k')
    label(s, 404, 88, 'verified by', anchor='end')
    arrow(s, 349, 67, 222, 122, 'k')
    label(s, 274, 88, 'verified by', anchor='end')
    arrow(s, 151, 147, 129, 147, 'g')
    label(s, 142, 182, 'supports')
    s.rect(430, 122, 120, 50, 'none', C['red'], sw=1.2, rx=5, extra=' stroke-dasharray="4 2"')
    for x in (152, 292):
        s.rect(x - 2, 122, 120, 50, 'none', C['red'], sw=0.9, rx=5, extra=' stroke-dasharray="2 2"')
    s.text(280, 192, 'red: after a change to the code, the linked tests and the evidence become suspect until re-run or reviewed',
           size=6.3, fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 8.5 SOTIF trade-off (page script)
@fig('sotif')
def _():
    s = Svg(560, 230, 'f81', 'Interactive: threshold trade-off between unjustified braking and missed braking', svg_id='sot')
    s.raw('<g id="sot-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 9.3 attack tree
@fig('attack')
def _():
    s = Svg(560, 280, 'f91', 'Attack tree for causing unjustified AEB braking')
    s.box(190, 8, 180, 24, None, ['Cause unjustified AEB braking'], kind='bad', size=7)
    gate(s, 280, 46, 'or', C['red'])
    s.line(280, 32, 280, 36, C['red'], 1)
    br = [(92, 'and', 'Inject a brake request', 'k'), (280, 'and', 'Fool both sensors', 'k'), (466, 'or', 'Change software or data', 'k')]
    s.line(92, 64, 466, 64, C['ink'], 0.9)
    s.line(280, 55, 280, 64, C['ink'], 0.9)
    for x, g, t, _ in br:
        s.line(x, 64, x, 72, C['ink'], 0.9)
        s.box(x - 72, 72, 144, 22, None, [t], kind='work', size=6.6)
        gate(s, x, 110, g)
        s.line(x, 94, x, 100, C['ink'], 0.9)
    leaves = [
        (34, 92, ['compromise', 'head unit'], ['domain', 'separation']),
        (94, 92, ['pass gateway', 'to chassis bus'], ['gateway', 'filter, IDS']),
        (154, 92, ['forge SecOC', 'MAC, freshness'], ['key in HSM,', 'per-ECU keys']),
        (240, 280, ['fool camera:', 'patch, projection'], ['robustness', 'tests, checks']),
        (320, 280, ['spoof radar,', 'same place, time'], ['2oo2 decision', '(radar needed)']),
        (406, 466, ['malicious', 'update'], ['signature,', 'secure boot']),
        (466, 466, ['diagnostic', 'write'], ['UDS 0x29', 'certificates']),
        (526, 466, ['debug port', 'on the PCB'], ['locked at', 'end of line']),
    ]
    for x, parent, t, ctl in leaves:
        s.line(parent, 119, parent, 126, C['ink'], 0.9)
    for xa, xb in ((34, 154), (240, 320), (406, 526)):
        s.line(xa, 126, xb, 126, C['ink'], 0.9)
    for x, parent, t, ctl in leaves:
        s.line(x, 126, x, 134, C['ink'], 0.9)
        s.box(x - 28, 134, 56, 40, None, t, kind='idle', size=5.7)
        s.line(x, 174, x, 186, C['teal'], 0.9, dash='2 2')
        s.box(x - 28, 186, 56, 30, None, ctl, kind='run', size=5.7)
    s.text(92, 232, 'cheap before controls: no ML', size=6.2, fill=C['muted'])
    s.text(92, 241, 'knowledge needed at all', size=6.2, fill=C['muted'])
    s.text(280, 232, 'the safety architecture is a', size=6.2, fill=C['muted'])
    s.text(280, 241, 'security control here', size=6.2, fill=C['muted'])
    s.text(466, 232, 'authentication moves the attacker’s', size=6.2, fill=C['muted'])
    s.text(466, 241, 'knowledge to "strictly confidential"', size=6.2, fill=C['muted'])
    s.text(280, 270, 'AND: every child must succeed · OR: any child suffices · teal: controls the path must defeat',
           size=6.4, fill=C['ink'])
    return s.render()


@fig('taracalc')
def _():
    s = Svg(560, 170, 'f92', 'Interactive: attack potential, feasibility and risk value', svg_id='tara')
    s.raw('<g id="tara-dyn"></g>')
    return s.render()


# ---------------------------------------------------------------- 10.2 GSN
def gsn_goal(s, x, y, w, h, ident, rows, kind='work'):
    s.box(x, y, w, h, ident, rows, kind=kind, size=6.0, tsize=6.6, rx=0)


def gsn_strategy(s, x, y, w, h, ident, rows):
    d = f'M{x+10},{y} L{x+w},{y} L{x+w-10},{y+h} L{x},{y+h} Z'
    s.path(d, C['ink'], 0.9, fill=C['navy_bg'])
    s.text(x + w / 2, y + 11, ident, size=6.6, weight=700)
    s.lines(x + w / 2, y + 21, rows, size=6.0, fill=C['muted'])


def gsn_solution(s, cx, cy, r, ident, rows):
    s.circle(cx, cy, r, C['green_bg'], C['green'])
    s.text(cx, cy - r / 2 + 3, ident, size=6.4, weight=700, fill=C['green_d'])
    s.lines(cx, cy + 3, rows, size=5.4, lh=6.8, fill=C['ink'])


@fig('gsn')
def _():
    s = Svg(560, 312, 'f101', 'Top of the GSN safety argument for SG1')
    gsn_goal(s, 186, 8, 188, 34, 'G1', ['SG1 is met with ASIL C integrity'])
    s.rect(410, 8, 140, 30, C['grey_bg'], C['line'], rx=12)
    s.lines(480, 20, ['C1: item definition v4,', 'HARA v3, ODD'], size=6.0)
    s.line(375, 24, 409, 24, C['muted'], 0.9, arrow='a')
    s.raw(f'<ellipse cx="80" cy="25" rx="70" ry="17" fill="{C["amber_bg"]}" stroke="{C["amber"]}" stroke-width="0.9"/>')
    s.lines(80, 22, ['A1: brake system meets A-1', '(its own safety case)'], size=6.0)
    s.text(150, 44, 'A', size=6.6, weight=700, fill=C['amber_d'])
    s.line(185, 24, 151, 24, C['muted'], 0.9, arrow='a')
    gsn_strategy(s, 170, 58, 220, 34, 'S1', ['argue over the causes that could violate SG1'])
    arrow(s, 280, 43, 280, 57, 'k')
    goals = [(10, 'G2', ['random hardware faults', 'detected or rare enough']),
             (148, 'G3', ['systematic faults avoided', 'to C, B(C), A(C)']),
             (286, 'G4', ['decomposed channels are', 'sufficiently independent']),
             (424, 'G5', ['every fault handled', 'within the 300 ms FTTI'])]
    s.line(70, 104, 490, 104, C['ink'], 0.9)
    s.line(280, 93, 280, 104, C['ink'], 0.9)
    for x, ident, rows in goals:
        s.line(x + 60, 104, x + 60, 110, C['ink'], 0.9, arrow='k')
        gsn_goal(s, x, 112, 126, 40, ident, rows)
    sols = [(40, 'Sn1', ['FMEDA:', 'SPFM, LFM,', 'PMHF']), (110, 'Sn2', ['fault', 'injection', 'report']),
            (178, 'Sn3', ['trace, test,', 'coverage', 'reports']), (248, 'Sn4', ['tool', 'qualification', 'records']),
            (316, 'Sn5', ['DFA', 'report']), (384, 'Sn6', ['FFI analysis', 'and tests']),
            (462, 'Sn7', ['HIL timing', 'measure-', 'ments'])]
    parents = {'Sn1': 70, 'Sn2': 70, 'Sn3': 208, 'Sn4': 208, 'Sn5': 346, 'Sn6': 346, 'Sn7': 484}
    for cx, ident, rows in sols:
        px = parents[ident]
        s.line(px, 153, cx, 196, C['ink'], 0.9, arrow='k')
        gsn_solution(s, cx, 222, 25, ident, rows)
    # undeveloped and sibling
    s.path('M522,196 L532,206 L522,216 L512,206 Z', C['ink'], 0.9, fill=C['paper'])
    s.line(505, 153, 522, 195, C['ink'], 0.9, arrow='k')
    s.text(522, 228, 'G5.2', size=6, weight=700)
    s.text(522, 237, 'undeveloped', size=5.6, fill=C['muted'])
    s.text(280, 270, 'Goal (claim) · Strategy (how it is broken down) · Solution (evidence) · Context · Assumption',
           size=6.4, fill=C['ink'])
    s.text(280, 284, 'Sibling arguments, developed separately: SOTIF (AC1, AC2 per condition) and cybersecurity (CG1 …)',
           size=6.4, fill=C['muted'])
    s.text(280, 298, 'solid arrow: supported by · arrow to context and assumption: in the context of',
           size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 11.1 fault stepper
@fig('fault')
def _():
    s = Svg(560, 200, 'f111', 'A frozen camera stream from fault to driver warning, step by step', svg_id='fault')
    s.raw('<style>#fault [data-step]:not(.on){opacity:0}</style>')
    tl = Timeline(s, ['Camera frames', 'Freeze monitor', 'Decision (MCU)', 'AEB mode', 'Driver'], x0=86, y0=26, lane_h=22,
                  gap=9, t0=-80, t1=330, x1=540)
    allsteps = '1 2 3 4 5 6'
    W = 26  # frame box width in ms
    for t, n in ((-66, '1041'), (-33, '1042'), (0, '1043')):
        s.g(allsteps)
        tl.seg(0, t - W / 2, t + W / 2, n, 'run', size=5.8)
        s.end()
    for t, step in ((33, '3 4 5 6'), (67, '4 5 6'), (100, '5 6'), (133, '5 6')):
        s.g(step)
        tl.seg(0, t - W / 2, t + W / 2, '1043', 'bad', size=5.8)
        s.end()
    s.g(allsteps)
    tl.seg(1, -80, 0, 'counter advancing: OK', 'ok', size=6)
    tl.seg(2, -80, 0, 'no target in path', 'idle', size=6)
    tl.seg(3, -80, 80, 'FULL', 'ok', size=6.4)
    s.end()
    s.g('2 3 4 5 6')
    x0 = tl.x(0)
    s.line(x0, 16, x0, tl.bottom() + 4, C['red'], 1.2)
    s.text(x0, 13, 'serializer locks: t = 0', size=6.4, fill=C['red'], weight=700)
    s.end()
    s.g('3 4 5 6')
    tl.seg(1, 33, 67, 'repeat 1', 'wait', size=6)
    tl.seg(2, 0, 80, 'camera: target · radar: none', 'wait', size=5.8)
    s.end()
    s.g('4 5 6')
    tl.seg(1, 67, 330, 'repeat 2 → camera channel invalid', 'bad', size=6)
    s.end()
    s.g('5 6')
    tl.seg(2, 80, 330, 'camera objects ignored, no full brake', 'idle', size=6)
    tl.seg(3, 80, 330, 'RADAR ONLY: warnings, no camera-based braking', 'wait', size=6)
    x3 = tl.x(300)
    s.line(x3, 16, x3, tl.bottom() + 4, C['red'], 0.9, dash='3 2')
    s.text(x3, 13, 'FTTI 300 ms', size=6.4, fill=C['red'])
    s.end()
    s.g('6')
    tl.seg(4, 80, 330, 'cluster warning ≤ 1 s, DTC stored, latched to next ignition →', 'run', size=6)
    s.end()
    tl.axis([-66, -33, 0, 33, 67, 100, 133, 200, 300], ' ms')
    return s.render()


# ================================================================ chapter 12: shipping machine-learned functions
import sys as _sys
_sys.path.insert(0, str(HERE / 'experiments'))
from slices import SLICES, lower_bound


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


@fig('mlchain')
def _():
    s = Svg(600, 214, 'f121', 'The ISO/PAS 8800 work for one detector as a chain of work products, with clause numbers')
    W, H = 132, 60
    xs = [8, 160, 312, 460]
    row1 = [('From Chapter 8', ['SOTIF target AC2 and', 'the triggering-condition', 'table for the camera'], 'idle'),
            ('12.2 AI safety requirements', ['clause 9: measurable,', 'per slice, track level,', 'with a time budget'], 'run'),
            ('12.3 Input space and data', ['clauses 9.5.3 and 11:', 'attributes and ranges,', 'dataset requirements'], 'run'),
            ('12.4 Measures around it', ['clause 10: radar confirm,', 'tracking, input and', 'OOD monitors'], 'run')]
    row2 = [('12.5 AI safety analysis', ['clause 13: root cause,', 'output insufficiency,', 'effect at the vehicle'], 'run'),
            ('12.6 V&V evidence', ['clause 12: per-slice bounds,', 'robustness, int8 equal', 'to float, HIL'], 'run'),
            ('12.7 Assurance argument', ['clause 8: claims, evidence', 'and named deficits;', 'feeds Chapter 10'], 'ok'),
            ('12.8 Operation', ['clause 14: field monitors,', 'retrain, re-validate,', 're-approve'], 'run')]
    y1, y2 = 22, 132
    s.text(8, 12, 'Pedestrian detector of the AEB camera channel', size=6.6, weight=700, anchor='start')
    for i, (t, rows, k) in enumerate(row1):
        s.box(xs[i], y1, W, H, t, rows, kind=k, size=6.0, tsize=6.6)
        if i < 3:
            arrow(s, xs[i] + W, y1 + H / 2, xs[i + 1] - 1, y1 + H / 2, 'k')
    for i, (t, rows, k) in enumerate(row2):
        x = xs[3 - i]
        s.box(x, y2, W, H, t, rows, kind=k, size=6.0, tsize=6.6)
        if i < 3:
            arrow(s, x, y2 + H / 2, xs[2 - i] + W + 1, y2 + H / 2, 'k')
    arrow(s, xs[3] + W / 2, y1 + H, xs[3] + W / 2, y2 - 1, 'k')
    s.path(f'M{xs[0] + W / 2},{y2} L{xs[0] + W / 2},{y2 - 16} L{xs[2] + W / 2},{y2 - 16} L{xs[2] + W / 2},{y1 + H + 1}',
           C['amber'], 1.0, arrow='m', dash='4 3')
    s.text(xs[1] + W / 2, y2 - 20, 'field data, new triggering conditions', size=6.0, fill=C['amber_d'])
    s.text(300, 208, 'Each box produces a work product that the next one consumes; the analysis and the field loop send findings back.',
           size=6.2, fill=C['muted'])
    return s.render()


FIGS['mlc-plot'] = dyn(600, 200, 'f122', 'Probability that a pedestrian is not confirmed in time, against per-frame recall, '
                       'for independent and for bursty misses', 'mlc-dyn')


@fig('causechain')
def _():
    s = Svg(600, 238, 'f123', 'Cause-and-effect chain for the pedestrian detector: root causes, output insufficiencies, '
            'effects at the vehicle, and the measures that cut the chain')
    cols = [(8, 'Root cause (where it starts)'), (226, 'AI output insufficiency'), (444, 'Effect at the vehicle')]
    for x, t in cols:
        s.text(x + 74, 14, t, size=6.8, weight=700)
    A = [('Data', ['few unlit-night and', 'child examples'], 'wait'),
         ('Labels', ['occluded people boxed', 'inconsistently'], 'wait'),
         ('Model', ['distant people are a', 'few pixels at stride 8'], 'wait'),
         ('Deployment', ['int8 drops low-', 'contrast detections'], 'wait')]
    B = [('Missed or late track', ['no confirmed track', 'inside the time budget'], 'bad'),
         ('Ghost pedestrian', ['shadow, poster or', 'reflection detected'], 'bad'),
         ('Position error', ['distance or lateral', 'offset wrong'], 'bad'),
         ('Over-confidence', ['wrong output with', 'high score'], 'bad')]
    Cc = [('Late or missed braking', ['counts against AC2', '(SOTIF, Chapter 8)'], 'bad'),
          ('Brake request vetoed', ['no radar confirmation:', 'SG1 holds (Chapter 4)'], 'ok'),
          ('Wrong time to collision', ['radar range used on the', 'MCU; lateral error stays'], 'wait'),
          ('Monitors stay silent', ['fusion trusts a wrong', 'output; feeds the others'], 'bad')]
    ys = [26, 76, 126, 176]
    for (x, _), col in zip(cols, [A, B, Cc]):
        for y, (t, rows, k) in zip(ys, col):
            s.box(x, y, 148, 40, t, rows, kind=k, size=6.0, tsize=6.6)
    for a, b in [(0, 0), (1, 0), (1, 2), (2, 0), (3, 0), (3, 3)]:
        arrow(s, 156, ys[a] + 20, 225, ys[b] + 20, 'a', 0.8)
    for a, b in [(0, 0), (1, 1), (2, 2), (3, 3), (3, 0)]:
        arrow(s, 374, ys[a] + 20, 443, ys[b] + 20, 'a', 0.8)
    s.rect(160, 220, 62, 14, C['teal_bg'], C['teal'], rx=3)
    s.text(191, 230, 'data, dev: 12.3–12.4', size=5.6, fill=C['teal_d'])
    s.rect(378, 220, 62, 14, C['teal_bg'], C['teal'], rx=3)
    s.text(409, 230, 'architecture: Ch 4', size=5.6, fill=C['teal_d'])
    return s.render()


@fig('slices')
def _():
    s = Svg(600, 226, 'f124', 'Per-slice track-level recall of the pedestrian detector with one-sided 95 percent lower bounds '
            'against the 95 percent requirement')
    x0, x1, lo, hi = 150, 470, 0.85, 1.0
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    top, rh = 24, 22
    for v in (0.85, 0.90, 0.95, 1.0):
        s.line(X(v), top - 4, X(v), top + rh * len(SLICES), C['line'], 0.6)
        s.text(X(v), top + rh * len(SLICES) + 10, f'{v:.0%}', size=6.0, fill=C['muted'])
    s.line(X(0.95), top - 8, X(0.95), top + rh * len(SLICES), C['amber'], 1.2, dash='4 3')
    s.text(X(0.95), 12, 'AISR-1: ≥ 95 %', size=6.2, fill=C['amber_d'], weight=700)
    s.text(476, 12, 'n · misses', size=6.2, fill=C['muted'], anchor='start')
    s.text(538, 12, 'verdict', size=6.2, fill=C['muted'], anchor='start')
    for i, (name, n, m) in enumerate(SLICES):
        y = top + i * rh + rh / 2
        r, lb = 1 - m / n, lower_bound(n - m, n)
        if lb >= 0.95:
            col, verdict = C['green'], 'shown'
        elif r >= 0.95:
            col, verdict = C['amber'], 'not shown'
        else:
            col, verdict = C['red'], 'fails'
        s.text(144, y + 2.5, name, size=6.4, anchor='end')
        s.line(X(lb), y, X(min(r, 1.0)), y, col, 3.2)
        s.line(X(lb), y - 4, X(lb), y + 4, col, 1.0)
        s.circle(X(r), y, 2.8, col, col)
        s.text(476, y + 2.5, f'{n} · {m}', size=6.2, anchor='start', mono=True)
        s.text(538, y + 2.5, verdict, size=6.4, anchor='start', fill=col, weight=700)
    s.text(310, top + rh * len(SLICES) + 22, 'dot: measured recall · bar: from the 95 % lower bound (Clopper–Pearson) to the measurement',
           size=6.2, fill=C['muted'])
    return s.render()


@fig('gsnml')
def _():
    s = Svg(600, 300, 'f125', 'GSN assurance argument for the pedestrian detector')
    gsn_goal(s, 170, 8, 230, 36, 'G1', ['the detector meets AISR-1…6 in input space v3'])
    s.rect(430, 8, 162, 32, C['grey_bg'], C['line'], rx=12)
    s.lines(511, 20, ['C1: AISR-1…6, input space v3,', 'ODD and AC2 (Chapter 8)'], size=6.0)
    s.line(401, 24, 429, 24, C['muted'], 0.9, arrow='a')
    gsn_strategy(s, 160, 58, 250, 32, 'S1', ['argue over requirements, data, model, deployment, operation'])
    arrow(s, 285, 45, 285, 57, 'k')
    gx = [4, 123, 242, 361, 480]
    goals = [('G2', ['requirements adequate:', 'derived from AC2,', 'cover the conditions']),
             ('G3', ['datasets meet', 'DSR-1…7: coverage,', 'labels, independence']),
             ('G4', ['model meets AISR', 'per slice with 95 %', 'confidence']),
             ('G5', ['deployed int8 model', 'behaves as the', 'verified one']),
             ('G6', ['field insufficiencies', 'are detected and', 'handled in time'])]
    s.line(60, 102, 540, 102, C['ink'], 0.9)
    s.line(285, 90, 285, 102, C['ink'], 0.9)
    for x, (ident, rows) in zip(gx, goals):
        s.line(x + 58, 102, x + 58, 108, C['ink'], 0.9, arrow='k')
        gsn_goal(s, x, 110, 116, 46, ident, rows)
    sols = [(32, 'Sn1', ['derivation', 'and review']), (90, 'Sn2', ['trigger', 'table']),
            (152, 'Sn3', ['dataset', 'verif.']), (210, 'Sn4', ['label', 'audit']),
            (271, 'Sn5', ['per-slice', 'tests']), (329, 'Sn6', ['robust-', 'ness']),
            (419, 'Sn7', ['back-to-', 'back']), (538, 'Sn8', ['field', 'monitor', 'plan'])]
    parent = {'Sn1': 62, 'Sn2': 62, 'Sn3': 181, 'Sn4': 181, 'Sn5': 300, 'Sn6': 300, 'Sn7': 419, 'Sn8': 538}
    for cx, ident, rows in sols:
        s.line(parent[ident], 157, cx, 185, C['ink'], 0.9, arrow='k')
        gsn_solution(s, cx, 208, 22, ident, rows)
    s.rect(196, 240, 210, 40, C['red_bg'], C['red'], rx=3)
    s.lines(301, 252, ['Assurance deficit on G4: unlit night, rain at night,', 'occlusion > 50 %, backlight, wheelchair not shown.',
                       'J1: radar-only confirmation there; data campaign v4'], size=5.9, fill=C['ink'])
    s.line(300, 231, 300, 239, C['red'], 0.9, dash='3 2')
    s.text(300, 294, 'Goal · Strategy · Solution (evidence) · Context; red: a named gap and how it is handled',
           size=6.2, fill=C['muted'])
    return s.render()


def e2e_arch(case):
    lab = {'a': 'accepted', 'b': 'rejected, fallback selected', 'c': 'wrong decision inside the envelope'}[case]
    s = Svg(600, 232, 'f126' + case, f'End-to-end driving model with safety envelope checker, fallback planner and arbiter: {lab}')
    hot = {'a': C['green'], 'b': C['red'], 'c': C['amber']}[case]
    s.box(8, 84, 82, 60, 'Sensors', ['cameras', 'radar', '(lidar)'], kind='idle', size=6.0, tsize=6.6)
    s.box(118, 30, 140, 62, 'End-to-end model', ['sensors in, trajectory out', 'QM software; behaviour', 'argued by SOTIF and 8800'],
          kind=('bad' if case == 'b' else 'run'), size=6.0, tsize=6.6)
    s.box(118, 140, 140, 52, 'Independent object list', ['radar + separately trained', 'detector, own requirements'],
          kind='idle', size=6.0, tsize=6.6)
    s.box(290, 54, 150, 84, 'Safety envelope checker', ['ASIL-rated, rule-based:', 'kinematic and comfort limits,', 'drivable area, RSS distance',
          'to every listed object,', 'hard traffic rules'], kind='lock', size=6.0, tsize=6.6)
    s.box(290, 160, 150, 50, 'Fallback planner', ['classical, always computed:', 'stop in lane, minimal risk'],
          kind=('ok' if case == 'b' else 'idle'), size=6.0, tsize=6.6)
    s.box(466, 84, 52, 60, 'Arbiter', ['picks', 'checked', 'trajectory'], kind='lock', size=6.0, tsize=6.6)
    s.box(538, 84, 56, 60, 'Motion', ['control,', 'driver can', 'override'], kind='idle', size=6.0, tsize=6.6)
    arrow(s, 90, 104, 117, 66, 'a'); arrow(s, 90, 124, 117, 160, 'a')
    arrow(s, 258, 60, 289, 80, 'k' if case != 'b' else 'r', 1.2)
    s.text(272, 54, 'proposal', size=5.8, fill=C['muted'])
    arrow(s, 258, 166, 289, 116, 'a')
    arrow(s, 258, 176, 289, 182, 'a')
    ok_col = {'a': 'g', 'b': 'r', 'c': 'm'}[case]
    arrow(s, 440, 96, 465, 104, ok_col, 1.4)
    arrow(s, 440, 184, 465, 128, 'g' if case == 'b' else 'a', 1.4 if case == 'b' else 0.9, dash=None if case == 'b' else '3 2')
    arrow(s, 518, 114, 537, 114, ok_col if case != 'b' else 'g', 1.4)
    msg = {'a': ['Proposal inside every limit: the arbiter passes it on. This is almost every cycle.',
                 'The checker cannot say the drive is good, only that it breaks none of the written rules.'],
           'b': ['The proposal cuts into the RSS distance to a listed pedestrian: the checker rejects it',
                 'and the arbiter switches to the fallback trajectory in the same cycle; the event is logged.'],
           'c': ['The model goes when it should yield, but the pedestrian is still beyond the RSS distance and',
                 'no rule is broken: the checker passes it. This residual is argued statistically (12.11).']}[case]
    s.rect(8, 200, 270, 28, C['paper'], hot, rx=3, sw=1.0)
    s.lines(143, 211, msg[0:1], size=5.7, fill=C['ink'])
    s.lines(143, 222, msg[1:2], size=5.7, fill=C['muted'])
    return s.render()


for _c in 'abc':
    FIGS['e2e-' + _c] = e2e_arch(_c)

FIGS['rg-plot'] = dyn(600, 190, 'f127', 'Chance that a release gate detects a regression, against the exposure per version',
                      'rg-dyn')


@fig('gsne2e')
def _():
    s = Svg(600, 250, 'f128', 'Top of the release argument for an end-to-end driving function')
    gsn_goal(s, 150, 8, 270, 36, 'G1', ['release n of the supervised end-to-end function', 'is acceptably safe in its ODD'])
    s.rect(440, 8, 152, 34, C['grey_bg'], C['line'], rx=12)
    s.lines(516, 21, ['C1: level 2, driver supervises', '(DMS), ODD v7, gates G1–G8'], size=6.0)
    s.line(421, 25, 439, 25, C['muted'], 0.9, arrow='a')
    s.raw(f'<ellipse cx="72" cy="26" rx="66" ry="17" fill="{C["amber_bg"]}" stroke="{C["amber"]}" stroke-width="0.9"/>')
    s.lines(72, 23, ['A1: the object list meets', 'its own requirements'], size=6.0)
    s.text(140, 44, 'A', size=6.6, weight=700, fill=C['amber_d'])
    s.line(149, 25, 139, 25, C['muted'], 0.9, arrow='a')
    gsn_strategy(s, 130, 58, 310, 32, 'S1', ['argue over what the model can command, what it chooses, change, operation'])
    arrow(s, 285, 45, 285, 57, 'k')
    gx = [6, 154, 302, 450]
    goals = [('G2', ['commands outside the', 'envelope never reach', 'the actuators (26262)']),
             ('G3', ['behaviour inside the', 'envelope meets AC', '(SOTIF, 8800)']),
             ('G4', ['release n is not worse', 'than n − 1 on any', 'gate or slice']),
             ('G5', ['the fleet shows a', 'regression in time;', 'rollback works'])]
    s.line(70, 102, 514, 102, C['ink'], 0.9)
    s.line(285, 90, 285, 102, C['ink'], 0.9)
    for x, (ident, rows) in zip(gx, goals):
        s.line(x + 70, 102, x + 70, 108, C['ink'], 0.9, arrow='k')
        gsn_goal(s, x, 110, 140, 46, ident, rows)
    sols = [(76, 'Sn1', ['checker', 'safety', 'case']), (190, 'Sn2', ['closed-', 'loop', 'library']),
            (258, 'Sn3', ['shadow', 'statistics']), (372, 'Sn4', ['gate', 'report', 'n vs n−1']),
            (520, 'Sn5', ['rollout', 'plan, roll-', 'back test'])]
    parent = {'Sn1': 76, 'Sn2': 224, 'Sn3': 224, 'Sn4': 372, 'Sn5': 520}
    for cx, ident, rows in sols:
        s.line(parent[ident], 157, cx, 183, C['ink'], 0.9, arrow='k')
        gsn_solution(s, cx, 207, 23, ident, rows)
    s.text(300, 245, 'G2 is a classical ISO 26262 argument about the checker; G3 to G5 are statistical and are rebuilt for every release.',
           size=6.2, fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = ((HERE / 'interactive.js').read_text(encoding='utf-8') + '\n'
                          + (HERE / 'interactive_ml.js').read_text(encoding='utf-8'))
