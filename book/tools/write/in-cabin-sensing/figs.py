"""Figures for ch/in-cabin-sensing.html. Data come from experiments/cabin_data.json (cabin_numbers.py) and
experiments/landmarks_output.txt (landmarks.py); the face crop is book/img/in-cabin-sensing/face-mesh.jpg."""
import json, math
from pathlib import Path
from svglib import Svg, Timeline, C

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / 'experiments' / 'cabin_data.json').read_text())
FIGS = {}
def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco

def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()


@fig('system-map')
def _():
    s = Svg(600, 262, 'f11', 'In-cabin sensing system map: sensors feed perception, perception estimates driver and '
            'occupant states, states drive warnings, assistance and restraint decisions, and regulations ask for each.')
    cols = [(10, 'Sensors'), (130, 'Perception'), (262, 'States'), (392, 'Consumers'), (505, 'Asked for by')]
    for x, t in cols:
        s.text(x + 50, 14, t, size=7.4, weight=700, fill=C['muted'])
    S = [('NIR DMS camera', ['940 nm, global shutter', '1–2 MP, 30–60 fps'], 'run'),
         ('Wide OMS camera', ['RGB-IR, whole cabin', 'often 5 MP'], 'run'),
         ('60 GHz radar', ['breathing, presence', 'through blankets'], 'work'),
         ('Seat, belt, vehicle', ['weight mat, buckle,', 'steering, lane, speed'], 'idle')]
    P = [('Face and eyes', ['landmarks, head pose,', 'eyelids, pupils'], 'run'),
         ('Gaze', ['direction, zone', '(road, mirror, lap)'], 'run'),
         ('Body and seats', ['pose, occupancy,', 'belt routing, child seat'], 'run'),
         ('Vital signs', ['respiration,', 'micro-motion'], 'work')]
    St = [('Distraction', ['long glance, VATS,', 'phone use'], 'wait'),
          ('Drowsiness', ['KSS, microsleep,', 'sleep'], 'wait'),
          ('Unresponsive', ['no reaction', 'to warnings'], 'bad'),
          ('Occupants', ['who sits where, belted,', 'out of position, child'], 'wait')]
    Co = [('HMI warnings', ['visual, sound,', 'haptic, escalation'], 'ok'),
          ('ADAS sensitivity', ['earlier FCW/AEB,', 'lane support, stop'], 'ok'),
          ('Restraints', ['airbag on/off,', 'belt reminder, eCall'], 'ok'),
          ('Child alarm', ['horn, app, climate,', 'unlock'], 'ok')]
    R = [('EU GSR', ['DDAW 2021/1341', 'ADDW 2023/2590'], 'lock'),
         ('Euro NCAP 2026', ['Driver Engagement', 'Occupant Monitoring'], 'lock'),
         ('UN R171 / R157', ['L2 engagement,', 'L3 availability'], 'lock'),
         ('Privacy law', ['GDPR, no biometric', 'identification'], 'lock')]
    for ci, items in enumerate([S, P, St, Co, R]):
        x = cols[ci][0]
        for i, (t, rows, k) in enumerate(items):
            s.box(x, 24 + i * 59, 100, 48, t, rows, kind=k, size=6.1)
    for ci in range(4):
        x0 = cols[ci][0] + 100; x1 = cols[ci + 1][0]
        for i in range(4):
            s.line(x0 + 2, 48 + i * 59, x1 - 2, 48 + i * 59, C['teal'] if ci < 3 else C['line'], 1.0, arrow='t' if ci < 3 else None, dash=None if ci < 3 else '2 2')
    s.line(112, 107, 128, 166, C['teal'], 0.8, arrow='t')   # OMS camera -> body
    s.line(112, 48, 128, 107, C['teal'], 0.8, arrow='t')    # DMS -> gaze
    s.line(242, 107, 260, 166, C['teal'], 0.8, arrow='t')   # gaze/face -> drowsiness/unresponsive
    s.line(242, 225, 260, 225, C['teal'], 0.8)
    s.text(300, 258, 'One camera stack usually serves all four requirement sources; the radar and the seat sensors mostly serve occupants.',
           size=6.2, fill=C['muted'])
    return s.render()


@fig('spectrum')
def _():
    s = Svg(600, 206, 'f21', 'Ground-level sunlight between 700 and 1100 nm (ASTM G173 reference spectrum) with the '
            '850 nm and 940 nm illuminator bands; the water-vapour absorption around 940 nm cuts sunlight by more than half.')
    wl, E = D['solar']['wl'], D['solar']['E']
    X = lambda w: 60 + (w - 700) / 400 * 500
    Y = lambda e: 170 - e / 1.6 * 140
    for lo, hi, col, lab in ((825, 875, C['amber_bg'], '850 ± 25 nm'), (915, 965, C['teal_bg'], '940 ± 25 nm')):
        s.rect(X(lo), 22, X(hi) - X(lo), 148, fill=col, stroke='none', rx=0)
        s.text((X(lo) + X(hi)) / 2, 18, lab, size=6.3, fill=C['ink'], weight=600)
    s.rect(X(935), 30, X(945) - X(935), 140, fill=C['teal'], stroke='none', rx=0, extra='opacity="0.25"')
    s.line(60, 170, 560, 170, C['line'], 0.8); s.line(60, 30, 60, 170, C['line'], 0.8)
    for e in (0, 0.4, 0.8, 1.2, 1.6):
        s.text(55, Y(e) + 2, f'{e:.1f}', size=5.8, anchor='end', fill=C['muted'])
    for w in range(700, 1101, 50):
        s.line(X(w), 170, X(w), 173, C['line'], 0.8); s.text(X(w), 181, str(w), size=5.8, fill=C['muted'])
    s.text(310, 194, 'wavelength (nm)', size=6.2, fill=C['muted'])
    s.text(20, 100, 'W/m²/nm', size=6.0, fill=C['muted'])
    pts = ' '.join(f'{X(w):.1f},{Y(e):.1f}' for w, e in zip(wl, E))
    s.raw(f'<polyline points="{pts}" fill="none" stroke="{C["ink"]}" stroke-width="1.1"/>')
    s.text(X(850), 40, f'sun {D["sun_850"]:.0f} W/m²', size=6.2, fill=C['amber_d'])
    s.text(X(940), 40, f'sun {D["sun_940"]:.0f} W/m²', size=6.2, fill=C['teal_d'])
    s.text(X(990), 60, 'VCSEL + 10 nm filter:', size=6.0, anchor='start', fill=C['teal_d'])
    s.text(X(990), 69, 'about 2.6 W/m²', size=6.0, anchor='start', fill=C['teal_d'])
    s.line(X(988), 62, X(946), 80, C['teal_d'], 0.7)
    s.text(X(850), 150, '850 nm LEDs glow', size=6.0, fill=C['amber_d']); s.text(X(850), 159, 'visibly red', size=6.0, fill=C['amber_d'])
    return s.render()


@fig('pulse-timing')
def _():
    s = Svg(600, 150, 'f22', 'Timing of a DMS camera at 30 frames per second: each frame has a short global-shutter '
            'exposure, the infrared LEDs flash only during that exposure, and two LED groups alternate frame by frame.')
    tl = Timeline(s, ['Frame', 'Exposure', 'LED left', 'LED right', 'Readout'], x0=70, y0=16, lane_h=18, gap=6, t0=0, t1=100, x1=580)
    for k in range(3):
        t = k * 33.3
        tl.seg(0, t + 0.3, t + 33.0, f'frame {k + 1}', kind='idle')
        tl.seg(1, t + 2, t + 3.5, '', kind='run')
        tl.seg(2 if k % 2 == 0 else 3, t + 2, t + 3.5, '', kind='work')
        tl.seg(4, t + 3.6, t + 14, 'read out', kind='wait', size=6)
    tl.axis([0, 20, 40, 60, 80, 100], unit=' ms')
    s.text(122, 44, '1–1.5 ms exposure', size=6.0, anchor='start', fill=C['teal_d'])
    s.text(350, 92, 'duty cycle ≈ 3–5 %: high peak current, low average power', size=6.2, fill=C['muted'])
    return s.render()


@fig('cabin-top')
def _():
    s = Svg(600, 250, 'f23', 'Top view of a left-hand-drive cabin with typical sensor positions: a DMS camera on the '
            'steering column or cluster looks at the driver; a wide OMS camera near the rear-view mirror sees all seats; '
            'a 60 GHz radar in the headliner covers the rear seats and footwells.')
    # car body
    s.rect(130, 20, 340, 210, fill=C['grey_bg'], stroke=C['line'], rx=40)
    s.rect(150, 36, 300, 18, fill='#ffffff', stroke=C['line'], rx=6)
    s.text(300, 48, 'windscreen', size=6.0, fill=C['muted'])
    seats = [(175, 95, 'driver'), (330, 95, 'passenger'), (175, 165, 'rear left'), (255, 165, 'rear middle'), (330, 165, 'rear right')]
    for x, y, lab in seats:
        s.rect(x, y, 70 if lab != 'rear middle' else 60, 46, fill='#ffffff', stroke=C['line'], rx=8)
        s.text(x + (35 if lab != 'rear middle' else 30), y + 26, lab, size=6.0, fill=C['muted'])
    s.circle(210, 82, 13, fill='none', stroke=C['ink'], sw=1.4)
    s.text(210, 72, '', size=5)
    # DMS camera on the column
    s.path('M210,66 L180,112 L240,112 Z', color=C['teal'], fill=C['teal_bg'], sw=0.8)
    s.circle(210, 66, 3.5, fill=C['teal'], stroke=C['teal_d'])
    s.text(90, 66, 'DMS camera', size=6.4, weight=600, fill=C['teal_d'])
    s.text(90, 75, 'column or cluster,', size=6.0, fill=C['muted']); s.text(90, 84, '40–60° field of view', size=6.0, fill=C['muted'])
    s.line(120, 66, 205, 66, C['teal'], 0.7)
    # OMS camera at mirror
    s.path('M300,60 L150,215 L450,215 Z', color=C['amber'], fill='none', sw=0.8, dash='3 2')
    s.circle(300, 60, 3.5, fill=C['amber'], stroke=C['amber_d'])
    s.text(520, 60, 'OMS camera', size=6.4, weight=600, fill=C['amber_d'])
    s.text(520, 69, 'mirror / overhead,', size=6.0, fill=C['muted']); s.text(520, 78, '100–150° field of view', size=6.0, fill=C['muted'])
    s.line(475, 60, 305, 60, C['amber'], 0.7)
    # radar
    s.rect(285, 140, 30, 8, fill=C['violet_bg'], stroke=C['violet'], rx=2)
    s.path('M300,148 C250,170 230,200 240,224 M300,148 C350,170 370,200 360,224', color=C['violet'], sw=0.8, dash='2 2')
    s.text(520, 140, '60 GHz radar', size=6.4, weight=600, fill=C['violet'])
    s.text(520, 149, 'headliner, rear rows', size=6.0, fill=C['muted']); s.text(520, 158, 'and footwells', size=6.0, fill=C['muted'])
    s.line(475, 144, 316, 144, C['violet'], 0.7)
    s.text(300, 244, 'The steering wheel rim and the driver\'s hands occlude a column camera; a mirror camera sees the driver at a steep angle.',
           size=6.0, fill=C['muted'])
    return s.render()


@fig('pupil-glasses')
def _():
    s = Svg(600, 200, 'f24', 'Left: bright pupil when the illuminator sits next to the lens axis, dark pupil when it is '
            'off-axis. Right: reflections on spectacle lenses and how alternating left and right illuminators move them.')
    def eye(cx, cy, bright, glint_dx):
        s.path(f'M{cx-38},{cy} Q{cx},{cy-30} {cx+38},{cy} Q{cx},{cy+30} {cx-38},{cy} Z', color=C['ink'], fill='#ffffff', sw=1.0)
        s.circle(cx, cy, 15, fill='#8a7c6a', stroke=C['ink'], sw=0.6)
        s.circle(cx, cy, 6.5, fill='#f4f1ea' if bright else '#1d1d1d', stroke='none', sw=0)
        s.circle(cx + glint_dx, cy - 4, 1.8, fill='#ffffff', stroke=C['ink'], sw=0.4)
    eye(80, 70, True, 2); eye(200, 70, False, 5)
    s.text(80, 112, 'bright pupil', size=6.6, weight=600); s.text(80, 121, 'LED within ~2° of the lens axis:', size=6.0, fill=C['muted'])
    s.text(80, 130, 'the retina reflects back into the camera', size=6.0, fill=C['muted'])
    s.text(200, 112, 'dark pupil', size=6.6, weight=600); s.text(200, 121, 'LED off-axis: the pupil', size=6.0, fill=C['muted'])
    s.text(200, 130, 'is the darkest blob in the iris', size=6.0, fill=C['muted'])
    s.text(140, 152, 'The small white dot is the corneal glint (first Purkinje image)', size=6.0, fill=C['muted'])
    s.text(140, 161, 'used by model-based gaze estimation (Section 4.2).', size=6.0, fill=C['muted'])
    # glasses
    def glasses(cx, cy, refl_dx, label, sub):
        for dx in (-34, 34):
            s.rect(cx + dx - 28, cy - 20, 56, 40, fill=C['grey_bg'], stroke=C['ink'], rx=12, sw=1.1)
            s.circle(cx + dx, cy, 6, fill='#1d1d1d', stroke='none', sw=0)
        s.line(cx - 6, cy - 6, cx + 6, cy - 6, C['ink'], 1.1)
        s.rect(cx + refl_dx - 9, cy - 9, 18, 14, fill='#ffffff', stroke=C['amber'], rx=3, sw=0.8)
        s.text(cx, cy + 34, label, size=6.6, weight=600); s.text(cx, cy + 43, sub, size=6.0, fill=C['muted'])
    glasses(370, 70, 34, 'left LED frame', 'reflection hides the right eye')
    glasses(520, 70, -34, 'right LED frame', 'reflection moved to the left eye')
    s.text(445, 152, 'Use each eye from the frame where it is not covered,', size=6.0, fill=C['muted'])
    s.text(445, 161, 'or tilt the illuminators so lens reflections miss the camera.', size=6.0, fill=C['muted'])
    s.line(300, 20, 300, 180, C['line'], 0.6, dash='2 2')
    return s.render()


@fig('rgbir')
def _():
    s = Svg(600, 150, 'f25', 'A 2 by 2 Bayer pattern next to a 4 by 4 RGB-IR pattern: one in four pixels becomes an '
            'infrared pixel, so red and blue are sampled half as often and every colour pixel also sees some infrared.')
    col = {'R': '#e8a39b', 'G': '#a9d4a0', 'B': '#9fbbe3', 'I': '#6f6f6f'}
    def grid(x0, y0, pat, cell=22):
        for r, row in enumerate(pat):
            for c, ch in enumerate(row):
                s.rect(x0 + c * cell, y0 + r * cell, cell, cell, fill=col[ch], stroke='#ffffff', rx=0, sw=1)
                s.text(x0 + c * cell + cell / 2, y0 + r * cell + cell / 2 + 2.5, 'IR' if ch == 'I' else ch, size=6.6,
                       fill='#ffffff' if ch == 'I' else C['ink'], weight=600)
    grid(60, 20, ['RGRG', 'GBGB', 'RGRG', 'GBGB'])
    grid(250, 20, ['BGRG', 'GIGI', 'RGBG', 'GIGI'])
    s.text(104, 120, 'Bayer RGGB', size=6.8, weight=600); s.text(104, 129, 'G 50 %, R 25 %, B 25 %', size=6.0, fill=C['muted'])
    s.text(294, 120, '4×4 RGB-IR', size=6.8, weight=600); s.text(294, 129, 'G 50 %, IR 25 %, R 12.5 %, B 12.5 %', size=6.0, fill=C['muted'])
    s.lines(400, 34, ['What the ISP must add (ISP chapter, Section 8):', '· subtract the IR part from R, G, B', '  (colour pixels have no IR-cut filter)',
                      '· interpolate a full IR image for DMS', '· remosaic to Bayer for a standard ISP', '· day: colour for video calls; night: IR'],
            size=6.2, anchor='start', fill=C['ink'])
    return s.render()


@fig('pipeline')
def _():
    s = Svg(600, 176, 'f31', 'The per-frame DMS pipeline: face detection or tracking, landmarks, head pose, eye state and '
            'gaze, then temporal models that turn frame measurements into driver states.', svg_id='dms-pipe')
    st = [('1 Find the face', ['detector every N frames,', 'tracker in between'], '1 2 3 4 5 6'),
          ('2 Landmarks', ['68–478 points,', 'eyelids, iris'], '2 3 4 5 6'),
          ('3 Head pose', ['PnP on a 3D face', 'model: yaw, pitch, roll'], '3 4 5 6'),
          ('4 Eye state', ['eyelid aperture,', 'blink, closure'], '4 5 6'),
          ('5 Gaze', ['ray or zone,', 'head + eyes'], '5 6'),
          ('6 Temporal', ['PERCLOS, glances,', 'state machine'], '6')]
    for i, (t, rows, steps) in enumerate(st):
        s.g(step=steps)
        s.box(8 + i * 99, 30, 88, 50, t, rows, kind='run' if i < 5 else 'wait', size=6.1)
        if i < 5: s.line(96 + i * 99, 55, 106 + i * 99, 55, C['teal'], 1.1, arrow='t')
        s.end()
    s.text(300, 16, 'every frame, 30–60 times per second, within a few milliseconds', size=6.4, fill=C['muted'])
    notes = ['crop, scale, ID of the face that is the driver', 'tens of point coordinates, each with a confidence',
             'three angles and the 3D eye positions', 'aperture in mm or a 0–1 score per eye, per frame',
             'a 3D direction, or a zone such as “road” or “lap”', 'seconds-long windows → distraction / drowsiness']
    for i, n in enumerate(notes):
        s.g(step=str(i + 1), extra='class="note"'); s.text(300, 104, n, size=6.8, fill=C['teal_d'], weight=600); s.end()
    s.rect(8, 120, 584, 40, fill=C['grey_bg'], stroke=C['line'], rx=4)
    s.text(300, 136, 'Outputs every frame also carry quality flags: face found, eyes visible, sunglasses, occlusion by hand or wheel.',
           size=6.2, fill=C['ink'])
    s.text(300, 149, 'Downstream logic must know when it is blind, or it will count “unknown” as “eyes on road”.', size=6.2, fill=C['muted'])
    s.raw('<style>#dms-pipe [data-step]:not(.on){opacity:0.15} #dms-pipe .note[data-step]:not(.on){opacity:0}</style>')
    return s.render()


@fig('face-mesh')
def _():
    s = Svg(600, 250, 'f32', 'MediaPipe Face Landmarker on a public-domain NASA portrait: 478 grey mesh points, the six '
            'blue points per eye used for the eye aspect ratio, and red iris points; with the formula and measured values.')
    s.raw('<image href="../img/in-cabin-sensing/face-mesh.jpg" x="20" y="8" width="200" height="235"/>')
    s.text(240, 30, 'Eye aspect ratio (Soukupová and Čech, 2016)', size=7.0, weight=700, anchor='start')
    # eye schematic with p1..p6
    ex, ey = 320, 80
    s.path(f'M{ex-60},{ey} Q{ex},{ey-34} {ex+60},{ey} Q{ex},{ey+30} {ex-60},{ey} Z', color=C['ink'], fill='#ffffff', sw=1.0)
    pts = {'p1': (ex - 60, ey), 'p2': (ex - 22, ey - 22), 'p3': (ex + 22, ey - 22), 'p4': (ex + 60, ey), 'p5': (ex + 22, ey + 19), 'p6': (ex - 22, ey + 19)}
    for k, (x, y) in pts.items():
        s.circle(x, y, 2.6, fill=C['teal'], stroke=C['teal_d'])
        s.text(x + (-9 if k in ('p1',) else 9 if k == 'p4' else 0), y + (-5 if k in ('p2', 'p3') else 10 if k in ('p5', 'p6') else 2), k, size=6.2, fill=C['teal_d'])
    s.line(ex - 22, ey - 22, ex - 22, ey + 19, C['amber'], 0.8, dash='2 2'); s.line(ex + 22, ey - 22, ex + 22, ey + 19, C['amber'], 0.8, dash='2 2')
    s.line(ex - 60, ey, ex + 60, ey, C['muted'], 0.6, dash='2 2')
    s.text(470, 70, 'EAR = (|p2−p6| + |p3−p5|)', size=6.8, anchor='start', mono=True)
    s.text(470, 82, '       / (2 |p1−p4|)', size=6.8, anchor='start', mono=True)
    s.lines(240, 132, ['Measured on this image (eyes open):',
                       '· 478 landmarks, 10 ms per frame on one CPU (detector + mesh + blendshapes)',
                       '· EAR 0.31 for both eyes; blink blendshape scores 0.03–0.04',
                       '· head pose from the model\'s transform: yaw 1°, pitch 15°, roll −4°',
                       '· eye width 19 px, iris diameter 8.5 px at this 512 × 512 resolution',
                       '',
                       'A DMS camera at 1–2 MP puts 40–60 px across each eye, which is',
                       'what eyelid aperture in millimetres and pupil-based gaze need.'],
            size=6.3, anchor='start')
    return s.render()


@fig('ear-pose')
def _():
    s = Svg(600, 196, 'f33', 'Eye aspect ratio measured on the model\'s own 3D landmarks after rotating the head and '
            'after closing the eyelids: tilting the head down lowers EAR as much as a partly closed eye does.')
    data = [('open, frontal', 0.312, 'ok'), ('head down 20°', 0.274, 'wait'), ('head down 30°', 0.245, 'wait'),
            ('head down 40°', 0.209, 'wait'), ('yaw 40°', 0.414, 'idle'), ('30 % closed', 0.223, 'bad'),
            ('50 % closed', 0.164, 'bad'), ('80 % closed', 0.075, 'bad')]
    col = {'ok': C['teal'], 'wait': C['amber'], 'idle': C['muted'], 'bad': C['red']}
    X = lambda v: 140 + v / 0.45 * 400
    s.line(140, 14, 140, 166, C['line'], 0.8)
    for i, (lab, v, k) in enumerate(data):
        y = 18 + i * 18.5
        s.text(134, y + 9, lab, size=6.4, anchor='end')
        s.rect(140, y + 2, X(v) - 140, 11, fill=col[k], stroke='none', rx=1)
        s.text(X(v) + 4, y + 10, f'{v:.3f}', size=6.2, anchor='start', fill=C['ink'], mono=True)
    for v in (0, 0.1, 0.2, 0.3, 0.4):
        s.line(X(v), 166, X(v), 169, C['line'], 0.8); s.text(X(v), 177, f'{v:.1f}', size=5.8, fill=C['muted'])
    s.line(X(0.209), 14, X(0.209), 166, C['amber'], 0.6, dash='2 2')
    s.text(340, 190, 'EAR; an open eye with the head 40° down scores like an eye about 35 % closed', size=6.2, fill=C['muted'])
    return s.render()


FIGS['perclos-plot'] = dyn(620, 214, 'f34', 'Simulated ten-minute drive: eye openness per camera frame (top) and '
                           'PERCLOS over a sliding window with a warning threshold (bottom).', 'pc-dyn')


@fig('eye-geometry')
def _():
    s = Svg(600, 220, 'f41', 'Cross-section of the eye for model-based gaze: the optical axis through the pupil and the '
            'corneal centre differs from the visual axis through the fovea by the angle kappa; the camera sees the pupil '
            'centre and the corneal glint of an infrared LED.')
    cx, cy, R = 170, 110, 70
    s.circle(cx, cy, R, fill='#ffffff', stroke=C['ink'], sw=1.0)
    s.path(f'M{cx+R*0.906:.1f},{cy-R*0.423:.1f} A34,34 0 0 1 {cx+R*0.906:.1f},{cy+R*0.423:.1f}', color=C['ink'], fill='#ffffff', sw=1.0)
    s.text(cx + 92, cy - 34, 'cornea', size=6.2, fill=C['muted'])
    s.line(cx + R - 4, cy - 16, cx + R - 4, cy - 8, C['ink'], 2.2); s.line(cx + R - 4, cy + 8, cx + R - 4, cy + 16, C['ink'], 2.2)
    s.text(cx + R + 22, cy - 26, 'iris / pupil', size=6.0, fill=C['muted'], anchor='start')
    s.circle(cx + 36, cy, 2, fill=C['ink'], stroke='none'); s.text(cx + 36, cy + 12, 'corneal centre', size=5.8, fill=C['muted'])
    fx, fy = cx - R + 3, cy + 15
    s.circle(fx, fy, 2.4, fill=C['red'], stroke='none'); s.text(fx - 4, fy + 12, 'fovea', size=6.0, fill=C['red'])
    s.line(cx - R - 10, cy, 560, cy, C['ink'], 0.9, dash='4 2'); s.text(560, cy + 12, 'optical axis', size=6.4, anchor='end')
    ang = math.radians(-5)
    s.line(fx, fy, 560, fy + (560 - fx) * math.tan(ang) - 0, C['red'], 1.0, arrow='r')
    s.text(470, 86, 'visual axis (where the person looks)', size=6.4, anchor='end', fill=C['red'])
    s.text(330, cy + 6, 'κ ≈ 4–6°, differs per person', size=6.2, fill=C['red'], anchor='start')
    # camera and LED
    s.rect(470, 170, 34, 22, fill=C['teal_bg'], stroke=C['teal'], rx=3); s.text(487, 204, 'camera', size=6.2, fill=C['teal_d'])
    s.circle(530, 181, 5, fill=C['amber_bg'], stroke=C['amber']); s.text(540, 204, 'IR LED', size=6.2, fill=C['amber_d'])
    s.line(cx + R + 8, cy - 2, 470, 178, C['teal'], 0.7, dash='2 2')
    s.line(525, 178, cx + R + 10, cy + 6, C['amber'], 0.7, dash='2 2')
    s.circle(cx + R + 9, cy + 6, 2, fill='#ffffff', stroke=C['amber_d'])
    s.text(cx + R + 30, cy + 26, 'glint', size=6.0, fill=C['amber_d'])
    s.lines(20, 196, ['PCCR: the vector from glint to pupil centre in the image changes with eye rotation but hardly with small head shifts.',
                      'A per-person calibration (look at a few known points) estimates κ and the corneal radius.'],
            size=6.1, anchor='start', fill=C['muted'])
    return s.render()


@fig('zones')
def _():
    s = Svg(600, 272, 'f42', 'Gaze zones of a left-hand-drive car in angles seen from the driver\'s eyes, the ADDW '
            '30-degree plane, and circles that hold 86 % of gaze samples (two standard deviations) for an error of 4 degrees.')
    X = lambda yaw: 300 + yaw * 3.6
    Y = lambda p: 88 - p * 3.6
    s.rect(X(-70), Y(22), X(72) - X(-70), Y(-42) - Y(22), fill='#fbfcfd', stroke=C['line'], rx=2)
    for yaw in range(-60, 71, 20):
        s.line(X(yaw), Y(22), X(yaw), Y(-42), '#e3e8ee', 0.6); s.text(X(yaw), Y(-42) + 9, f'{yaw}°', size=5.8, fill=C['muted'])
    for p in (20, 10, 0, -10, -20, -30, -40):
        s.line(X(-70), Y(p), X(72), Y(p), '#e3e8ee', 0.6); s.text(X(-70) - 3, Y(p) + 2, f'{p}°', size=5.8, anchor='end', fill=C['muted'])
    kinds = {'road ahead': (C['teal_bg'], C['teal']), 'left mirror': (C['navy_bg'], C['ink']), 'rear-view mirror': (C['navy_bg'], C['ink']),
             'right mirror': (C['navy_bg'], C['ink']), 'cluster': (C['amber_bg'], C['amber']), 'infotainment': (C['amber_bg'], C['amber'])}
    for name, y0, y1, p0, p1 in D['zones']:
        f, st = kinds[name]
        s.rect(X(y0), Y(p1), X(y1) - X(y0), Y(p0) - Y(p1), fill=f, stroke=st, rx=2, sw=0.8)
        s.text((X(y0) + X(y1)) / 2, (Y(p1) + Y(p0)) / 2 + 2, name, size=5.9, fill=C['ink'])
    s.line(X(-70), Y(-30), X(72), Y(-30), C['red'], 1.0, dash='4 2')
    s.text(X(-68), Y(-30) + 9, 'ADDW area 3 starts 30° below the eyes: lap, phone, console, footwell', size=6.0, anchor='start', fill=C['red'])
    for ty, tp in ((0, 0), (0, -19), (31, -24), (30, 11), (0, -7)):
        s.circle(X(ty), Y(tp), 2 * 4 * 3.6, fill='none', stroke=C['violet'], sw=0.7)
        s.circle(X(ty), Y(tp), 1.6, fill=C['violet'], stroke='none')
    s.text(300, 266, 'yaw (left −, right +), pitch (up +); a 2σ circle for σ = 4° is drawn around five gaze targets', size=6.0, fill=C['muted'])
    return s.render()


FIGS['glance-plot'] = dyn(620, 178, 'f51', 'Gaze timeline of a glance pattern with the ADDW timer, the Euro NCAP '
                          'cumulative 30-second off-road time and the moments at which each rule would warn.', 'gl-dyn')


@fig('temporal-model')
def _():
    s = Svg(600, 170, 'f52', 'From frame measurements to a drowsiness decision: per-frame features are aggregated '
            'over windows, fused with vehicle signals and context, then classified and passed through a state machine.')
    s.box(10, 20, 110, 58, 'Per frame', ['eyelid aperture, blink', 'head pose, gaze zone', 'yawn, hand at face'], kind='run', size=6.1)
    s.box(140, 20, 120, 58, 'Window features', ['PERCLOS, blink duration,', 'closing speed, blink rate,', 'nod count (30–120 s)'], kind='run', size=6.1)
    s.box(140, 96, 120, 50, 'Vehicle and context', ['lane position variance,', 'steering reversals, time', 'on task, time of day'], kind='idle', size=6.1)
    s.box(280, 44, 130, 66, 'Classifier', ['gradient boosting on features,', 'or a temporal network', '(TCN, GRU, transformer) on', 'the per-frame sequence'], kind='work', size=6.1)
    s.box(430, 44, 70, 66, 'Estimate', ['KSS-like level', 'or alert / drowsy', '/ very drowsy'], kind='wait', size=6.1)
    s.box(520, 44, 72, 66, 'State machine', ['hysteresis,', 'learning phase,', 'warning levels'], kind='bad', size=6.1)
    for (x0, y0, x1, y1) in ((120, 49, 138, 49), (260, 49, 278, 66), (260, 121, 278, 92), (410, 77, 428, 77), (500, 77, 518, 77)):
        s.line(x0, y0, x1, y1, C['teal'], 1.0, arrow='t')
    s.text(300, 162, 'The hard part is not the network but the label: KSS is subjective, sampled every few minutes, and drowsiness develops over tens of minutes.',
           size=6.1, fill=C['muted'])
    return s.render()


@fig('radar-cpd')
def _():
    s = Svg(600, 220, 'f61', 'Simulated 60 GHz radar phase of the range bin at a rear seat over 30 seconds, for an empty '
            'seat (car rocking slightly) and for a sleeping infant breathing 36 times a minute with 0.5 mm chest motion, with spectra.')
    R = D['radar']
    def lane(y, kind, lab, col):
        t, ph = R[kind]['t'], R[kind]['ph']
        X = lambda v: 70 + v / 30 * 300
        Y = lambda v: y + 32 - v / 3.2 * 30
        s.line(70, y + 32, 370, y + 32, C['line'], 0.6)
        s.raw('<polyline points="' + ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in zip(t, ph)) + f'" fill="none" stroke="{col}" stroke-width="0.9"/>')
        s.text(64, y + 30, lab, size=6.3, anchor='end', weight=600)
        s.text(64, y + 39, 'phase (rad)', size=5.8, anchor='end', fill=C['muted'])
        f, Xs = R[kind]['f'], R[kind]['X']
        FX = lambda v: 410 + v / 3 * 170
        FY = lambda v: y + 62 - min(v, 1.4) / 1.4 * 56
        s.line(410, y + 62, 580, y + 62, C['line'], 0.6)
        s.raw('<polyline points="' + ' '.join(f'{FX(a):.1f},{FY(b):.1f}' for a, b in zip(f, Xs)) + f'" fill="none" stroke="{col}" stroke-width="1"/>')
    lane(10, 'empty', 'empty seat', C['muted'])
    lane(96, 'infant', 'infant', C['teal'])
    for v in (0, 10, 20, 30):
        x = 70 + v / 30 * 300; s.line(x, 184, x, 187, C['line'], 0.8); s.text(x, 195, f'{v} s', size=5.8, fill=C['muted'])
    for v in (0, 1, 2, 3):
        x = 410 + v / 3 * 170; s.line(x, 158, x, 161, C['line'], 0.8); s.text(x, 169, f'{v} Hz', size=5.8, fill=C['muted'])
    s.text(495, 112, '0.60 Hz breathing peak', size=6.2, fill=C['teal_d'])
    s.text(495, 24, 'nothing in 0.3–1.5 Hz', size=6.2, fill=C['muted'])
    s.text(300, 212, 'λ = 4.96 mm at 60.5 GHz: 1 mm of chest motion is 2.5 rad of phase, far above the noise; amplitude alone would barely change.',
           size=6.1, fill=C['muted'])
    return s.render()


@fig('thresholds')
def _():
    s = Svg(600, 214, 'f71', 'Time thresholds of the in-cabin rules on one seconds axis: ADDW, Euro NCAP 2026 driver '
            'monitoring, UN R171 and UN R157.')
    X = lambda t: 200 + t / 16 * 380
    rows = [('ADDW ≥ 50 km/h', [(0, 3.5, 'run', '3.5 s in area 3'), (3.5, 5.0, 'wait', '+1.5 s non-nominal')]),
            ('ADDW 20–50 km/h', [(0, 6.0, 'run', '6 s in area 3'), (6.0, 7.5, 'wait', '+1.5')]),
            ('NCAP long distraction', [(0, 3.0, 'run', 'single glance 3–4 s'), (3.0, 4.0, 'wait', '')]),
            ('NCAP short distraction', [(0, 10.0, 'run', '10 s off-road within a 30 s window (VATS)')]),
            ('NCAP microsleep / sleep', [(0, 1.0, 'idle', ''), (1.0, 2.0, 'bad', '1–2 s'), (3.0, 3.6, 'bad', '≥ 3 s sleep')]),
            ('NCAP unresponsive', [(0, 6.0, 'bad', 'eyes closed ≥ 6 s, or no gaze return 3 s after warning')]),
            ('R171 (DCAS) L2', [(0, 5.0, 'run', '5 s, then louder after +3 s'), (5.0, 8.0, 'wait', '')]),
            ('R157 (ALKS) L3', [(0, 16, 'lock', 'two availability criteria each confirmed within the last 30 s →')])]
    for i, (lab, segs) in enumerate(rows):
        y = 14 + i * 22
        s.text(194, y + 11, lab, size=6.3, anchor='end')
        for a, b, k, t in segs:
            s.rect(X(a), y + 2, X(b) - X(a), 14, fill={'run': C['teal_bg'], 'wait': C['amber_bg'], 'bad': C['red_bg'], 'idle': C['grey_bg'], 'lock': C['navy_bg']}[k],
                   stroke={'run': C['teal'], 'wait': C['amber'], 'bad': C['red'], 'idle': C['line'], 'lock': C['ink']}[k], rx=2, sw=0.7)
            if t: s.text(X(a) + 4, y + 12, t, size=6.0, anchor='start')
    for t in range(0, 17, 2):
        s.line(X(t), 190, X(t), 193, C['line'], 0.8); s.text(X(t), 202, f'{t} s', size=5.8, fill=C['muted'])
    s.line(X(0), 190, X(16), 190, C['line'], 0.8)
    return s.render()


@fig('hmi-escalation')
def _():
    s = Svg(600, 166, 'f91', 'Warning escalation for a driver who looks into the lap and does not react: visual, then '
            'sound and haptics, then assistance changes, then an emergency stop with hazard lights and an eCall.')
    tl = Timeline(s, ['Driver', 'HMI', 'Assistance', 'Vehicle'], x0=80, y0=16, lane_h=22, gap=8, t0=0, t1=20, x1=580)
    tl.seg(0, 0, 20, 'eyes in the lap, then no response', kind='bad')
    tl.seg(1, 3.5, 7.5, 'ADDW at 3.5 s: visual + sound', kind='wait', size=6)
    tl.seg(1, 7.5, 11.5, 'louder, haptic, red', kind='bad', size=6)
    tl.seg(2, 0.8, 11.5, 'earlier FCW/AEB, lane support more sensitive', kind='work', size=6)
    tl.seg(3, 11.5, 20, 'emergency function (≤ 5 s after the distinct warning): stop, hazards, eCall', kind='lock', size=6)
    tl.axis([0, 4, 8, 12, 16, 20], unit=' s')
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
