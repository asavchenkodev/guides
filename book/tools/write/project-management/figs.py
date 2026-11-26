"""Figures of ch/project-management.html (automotive project management and ASPICE)."""
from pathlib import Path
from svglib import Svg, Timeline, C, KIND

HERE = Path(__file__).resolve().parent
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


def diamond(s, x, y, r=4.5, fill=C['ink']):
    s.path(f'M{x},{y - r} L{x + r},{y} L{x},{y + r} L{x - r},{y} Z', color=fill, fill=fill, sw=0.6)


def cell(s, x, y, w, h, rows, kind='idle', size=5.8, title=None):
    fill, stroke, tc = KIND[kind]
    s.rect(x, y, w, h, fill, stroke, sw=0.7, rx=3)
    yy = y + 9
    if title:
        s.text(x + 5, yy, title, size=6.2, weight=700, fill=tc, anchor='start')
        yy += 8.4
    for r in rows:
        s.text(x + 5, yy, r, size=size, fill=C['muted'] if title else tc, anchor='start')
        yy += size * 1.38


# ---------------------------------------------------------------- 1.2 lifecycle and responsibilities
@fig('lifecycle')
def _():
    s = Svg(600, 262, 'f11', 'Product lifecycle phases with the responsibilities of OEM, Tier 1 and Tier 2 in each phase')
    phases = [('Acquisition', 'month -12 … 0'), ('Concept, A-sample', '0 … 6'), ('B-sample', '6 … 18'),
              ('C-sample, industrial.', '18 … 30'), ('Series, maintenance', 'SOP … +7 years'), ('After EOP', 'up to +15 years')]
    x0, cw, gap = 66, 86, 3
    for i, (p, m) in enumerate(phases):
        x = x0 + i * (cw + gap)
        pts = f'M{x},14 L{x + cw - 6},14 L{x + cw},27 L{x + cw - 6},40 L{x},40 L{x + 6},27 Z'
        s.path(pts, color=C['ink'], fill=C['navy_bg'], sw=0.7)
        s.text(x + cw / 2 + 2, 25, p, size=6.2, weight=700)
        s.text(x + cw / 2 + 2, 34.5, m, size=5.6, fill=C['muted'])
    rows = [
        ('OEM', 'work', [['Lastenheft, RFQ,', 'nomination; sets', 'ASPICE target'],
                         ['vehicle E/E concept,', 'reviews supplier', 'concept, kick-off'],
                         ['prototype vehicles,', 'integrates ECU,', 'assesses supplier'],
                         ['validation fleet,', 'homologation,', 'approves PPAP'],
                         ['owns the vehicle,', 'field monitoring,', 'OTA campaigns'],
                         ['service, recalls,', 'spare-part orders']]),
        ('Tier 1', 'run', [['quote, compliance', 'matrix, plan,', 'price, risks'],
                           ['system design,', 'A-sample HW,', 'bench software'],
                           ['full development,', 'B releases, HIL,', 'ASPICE evidence'],
                           ['series HW and', 'process, C releases,', 'PPAP, SOP release'],
                           ['production, field', 'issues, fixes,', 'update releases'],
                           ['spare parts, build', 'archive, rare', 'safety fixes']]),
        ('Tier 2', 'idle', [['SoC, sensor, OS', 'quotes; roadmap', 'commitment'],
                            ['eval kits, early', 'BSP and SDK'],
                            ['SDK releases,', 'errata, support', 'tickets'],
                            ['PPAP of parts,', 'frozen SDK', 'version'],
                            ['component supply,', 'change notices', '(PCN)'],
                            ['last-time buy,', 'obsolescence']]),
    ]
    for r, (name, kind, cells) in enumerate(rows):
        y = 50 + r * 62
        s.text(x0 - 8, y + 31, name, size=7, weight=700, anchor='end')
        for i, lines in enumerate(cells):
            cell(s, x0 + i * (cw + gap), y, cw, 54, lines, kind=kind, size=5.9)
    y = 50 + 3 * 62 + 4
    s.text(x0, y + 6, 'Responsibility moves: the OEM specifies and integrates the vehicle, the Tier 1 owns the ECU and its software,',
           size=6, fill=C['muted'], anchor='start')
    s.text(x0, y + 15, 'Tier 2 suppliers own components inside it. The Tier 1 answers to the OEM for everything its Tier 2s deliver.',
           size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2.2 V-model (logic) and 2.3 V over time
@fig('vmodel')
def _():
    s = Svg(600, 238, 'f21', 'V-model: specification levels on the left, matching integration and verification levels on the right')
    left = [('SYS.1', 'Stakeholder requirements'), ('SYS.2', 'System requirements'), ('SYS.3', 'System architecture'),
            ('SWE.1', 'Software requirements'), ('SWE.2', 'Software architecture'), ('SWE.3', 'Detailed design, units')]
    right = [('VAL.1', 'Validation'), ('SYS.5', 'System verification'), ('SYS.4', 'System integration verif.'),
             ('SWE.6', 'Software verification'), ('SWE.5', 'SW integration verif.'), ('SWE.4', 'Unit verification')]
    w, h = 122, 25
    for i, ((li, lt), (ri, rt)) in enumerate(zip(left, right)):
        y = 12 + i * 34
        xl = 18 + i * 27
        xr = 600 - 18 - w - i * 27
        s.box(xl, y, w, h, lt, [li], kind='work', size=5.8, tsize=6.6)
        s.box(xr, y, w, h, rt, [ri], kind='ok', size=5.8, tsize=6.6)
        lab = 'validated against needs' if i == 0 else 'verified against'
        s.line(xr - 3, y + h / 2, xl + w + 3, y + h / 2, C['teal'], 0.9, arrow='t', dash='3 2')
        s.text((xl + w + xr) / 2, y + h / 2 - 3, lab, size=5.8, fill=C['teal_d'])
        if i < 5:
            s.line(xl + w / 2, y + h, xl + 27 + w / 2, y + 34, C['ink'], 0.9, arrow='k')
            s.line(xr + w / 2 - 27, y + 34, xr + w / 2, y + h, C['green'], 0.9, arrow='g')
    s.text(56, 222, 'specify and decompose', size=6.2, weight=700, fill=C['ink'])
    s.text(544, 222, 'integrate and verify', size=6.2, weight=700, fill=C['green_d'])
    cell(s, 8, 154, 112, 40, ['HWE.1–4: the hardware V,', 'allocated from SYS.3,', 'delivered into SYS.4'], kind='idle', size=5.8)
    cell(s, 480, 154, 112, 40, ['MLE.1–4 + SUP.11: the ML V,', 'allocated from SYS.3/SWE.2,', 'model delivered into SWE.5'],
         kind='lock', size=5.8)
    s.text(300, 232, 'Every arrow across the V is a traceability link plus a verification measure with a pass criterion.',
           size=6, fill=C['muted'])
    return s.render()


@fig('vtime')
def _():
    s = Svg(600, 200, 'f21b', 'The V repeated once per sample and release: A, B1 to B3, C1, C2 and the SOP release')
    x0, x1, T1 = 40, 590, 30
    X = lambda t: x0 + t / T1 * (x1 - x0)
    top, depth = 46, 70
    vs = [('A1', 1, 6, 1.0), ('B1', 7, 12, 0.95), ('B2', 12.4, 15, 0.6), ('B3', 15.4, 18, 0.55),
          ('C1', 18.4, 22, 0.6), ('C2', 22.4, 25, 0.45), ('RC → SOP', 25.4, 28.5, 0.35)]
    s.rect(X(0), 18, X(T1) - X(0), 14, C['navy_bg'], C['line'], sw=0.6, rx=3)
    for t, lab in [(0.2, 'requirements baseline v1'), (6.4, 'v2: OEM changes after A'), (12.4, 'v3'), (18.4, 'v4: C scope frozen'),
                   (24, 'v5: only fixes')]:
        s.line(X(t), 18, X(t), 32, C['ink'], 0.6)
        s.text(X(t) + 3, 28, lab, size=5.8, anchor='start')
    for name, ta, tb, d in vs:
        xa, xb = X(ta), X(tb)
        xm = (xa + xb) / 2
        yb = top + depth * d
        s.path(f'M{xa:.1f},{top} L{xm:.1f},{yb:.1f}', color=C['ink'], sw=1.2)
        s.path(f'M{xm:.1f},{yb:.1f} L{xb:.1f},{top}', color=C['green'], sw=1.2)
        s.text(xm, top - 4, name, size=6.4, weight=700)
    s.line(X(0), 132, X(T1), 132, C['muted'], 0.7, arrow='a')
    for t in range(0, 31, 3):
        s.line(X(t), 130, X(t), 134, C['muted'], 0.7)
        s.text(X(t), 142, f'M{t}', size=5.8, fill=C['muted'])
    for t, lab in [(6, 'A-sample'), (12, 'B-sample'), (20, 'C-sample'), (30, 'SOP')]:
        x = X(t)
        diamond(s, x, 154, 4, C['ink'])
        s.text(x, 167, lab, size=6, weight=700)
    s.text(300, 184, 'Early Vs are deep (much new design); late Vs are shallow (changes and fixes), but the right side',
           size=6, fill=C['muted'])
    s.text(300, 193, '(regression on every level) runs in full for each release. The V is a logic of levels, not a calendar.',
           size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.3 traceability stepper
@fig('trace')
def _():
    s = Svg(600, 300, 'f31', 'Bidirectional traceability from an OEM requirement down to units and tests, with forward, backward, change-impact and report views',
            svg_id='trace-svg')
    s.raw('<style>#trace-svg [data-step]:not(.on){opacity:0}</style>')
    heads = ['Stakeholder (OEM)', 'System req. (SYS.2)', 'Software req. (SWE.1)', 'Architecture (SWE.2/MLE.2)', 'Units, model (SWE.3/MLE.3)']
    cx = lambda c: 8 + c * 118
    W, H = 98, 32
    ry = lambda r: 30 + r * 40
    for c, hd in enumerate(heads):
        s.text(cx(c) + W / 2, 18, hd, size=6.2, weight=700)
    items = {
        'LH': (0, 1, 'LH-112', 'warn of pedestrians', 'behind the car, 3 m', 'TC-V-07 (validation)'),
        'S210': (1, 0, 'SYS-210', 'detect pedestrian', '≥ 0.9 m within 3 m', 'TC-S-40'),
        'S211': (1, 2, 'SYS-211', 'acoustic warning', '≤ 300 ms after detect', 'TC-S-41'),
        'W310': (2, 0, 'SWR-310', 'pedestrian list', 'per frame, 30 fps', 'TC-W-88'),
        'W312': (2, 1, 'SWR-312', 'degraded mode if', 'camera is blocked', None),
        'W311': (2, 2, 'SWR-311', 'warning request', 'to HMI ECU (CAN)', 'TC-W-89'),
        'A1': (3, 0, 'PedDetector', 'ML component,', 'pre/post-processing', 'IT-12'),
        'A2': (3, 1, 'BlockageMonitor', 'image statistics', '', 'IT-14'),
        'A3': (3, 2, 'WarningManager', 'debounce, priority', '', 'IT-12'),
        'A4': (3, 3, 'ParkLineOverlay', 'dynamic guide lines', '', 'IT-20'),
        'U1': (4, 0, 'model v3.2', 'dataset DS-14', '', 'MLE.4 report'),
        'U2': (4, 1, 'pd_postproc.c', 'NMS, tracking', '', 'UT 42 cases'),
        'U3': (4, 2, 'blockage.c', '', '', 'UT 17 cases'),
        'U4': (4, 3, 'warn_mgr.c', '', '', 'UT 23 cases'),
        'U5': (4, 4, 'overlay.c', '', '', 'UT 9 cases'),
    }
    links = [('LH', 'S210'), ('LH', 'S211'), ('S210', 'W310'), ('S210', 'W312'), ('S211', 'W311'),
             ('W310', 'A1'), ('W312', 'A2'), ('W311', 'A3'), ('A1', 'U1'), ('A1', 'U2'), ('A2', 'U3'), ('A3', 'U4'), ('A4', 'U5')]

    def pos(k):
        c, r = items[k][0], items[k][1]
        return cx(c), ry(r)

    def link_path(a, b):
        xa, ya = pos(a)
        xb, yb = pos(b)
        x1, y1, x2, y2 = xa + W, ya + H / 2, xb, yb + H / 2
        return f'M{x1},{y1} C{x1 + 12},{y1} {x2 - 12},{y2} {x2 - 1.5},{y2}'

    def rev_path(a, b):
        xa, ya = pos(a)
        xb, yb = pos(b)
        x1, y1, x2, y2 = xb, yb + H / 2, xa + W, ya + H / 2
        return f'M{x1},{y1} C{x1 - 12},{y1} {x2 + 12},{y2} {x2 + 1.5},{y2}'

    for a, b in links:
        s.path(link_path(a, b), color=C['line'], sw=0.9)
    for k, (c, r, t, l1, l2, test) in items.items():
        x, y = cx(c), ry(r)
        s.rect(x, y, W, H, C['navy_bg'], C['ink'], sw=0.7, rx=3)
        s.text(x + 4, y + 8.5, t, size=6.3, weight=700, anchor='start')
        if l1:
            s.text(x + 4, y + 16.5, l1, size=5.7, fill=C['muted'], anchor='start')
        if l2:
            s.text(x + 4, y + 23.5, l2, size=5.7, fill=C['muted'], anchor='start')
        if test:
            s.text(x + W - 3, y + 29.5, test, size=5.6, fill=C['green_d'], anchor='end', weight=700)
    # legend (always)
    s.text(8, 236, 'Grey line: trace link stored in the tool. Green id: the verification measure that checks the item.',
           size=5.9, fill=C['muted'], anchor='start')
    # step 1: forward
    s.g('1')
    for a, b in links:
        s.path(link_path(a, b), color=C['teal'], sw=1.3, arrow='t')
    s.text(8, 252, 'Forward: is every requirement realised and verified? Follow each arrow to the right and look for dead ends.',
           size=6.2, fill=C['teal_d'], anchor='start', weight=700)
    s.end()
    # step 2: backward
    s.g('2')
    for a, b in links:
        if a != 'A4':
            s.path(rev_path(a, b), color=C['teal'], sw=1.3, arrow='t')
    x, y = pos('A4')
    s.rect(x - 2, y - 2, W + 4, H + 4, 'none', C['red'], sw=1.6, rx=4)
    s.text(x + W / 2, y + H + 10, 'no parent requirement', size=6, fill=C['red'], weight=700)
    s.text(8, 252, 'Backward: does every element have a reason? ParkLineOverlay traces to nothing: gold plating, or a missing requirement.',
           size=6.2, fill=C['red'], anchor='start', weight=700)
    s.end()
    # step 3: change impact
    s.g('3')
    for k in ['LH', 'S210', 'W310', 'A1', 'U1', 'U2']:
        x, y = pos(k)
        s.rect(x - 2, y - 2, W + 4, H + 4, 'none', C['amber'], sw=1.8, rx=4)
    for a, b in [('LH', 'S210'), ('S210', 'W310'), ('W310', 'A1'), ('A1', 'U1'), ('A1', 'U2')]:
        s.path(link_path(a, b), color=C['red'], sw=1.4, dash='3 2')
    for a, b in [('LH', 'S211'), ('S210', 'W312')]:
        s.path(link_path(a, b), color=C['green'], sw=1.4)
    x, y = pos('LH')
    s.text(x + W / 2, y - 4, '3 m → 5 m', size=6.4, fill=C['amber_d'], weight=700)
    s.text(8, 252, 'Change: the OEM raises the range to 5 m. Links of changed items turn suspect (red); review clears those not affected (green).',
           size=6.2, fill=C['amber_d'], anchor='start', weight=700)
    s.text(8, 263, 'The amber set is the impact analysis: requirements, the network and its dataset, post-processing, and six verification measures to redo.',
           size=6.2, fill=C['amber_d'], anchor='start')
    s.end()
    # step 4: report
    s.g('4')
    x, y = pos('W312')
    s.rect(x - 2, y - 2, W + 4, H + 4, 'none', C['red'], sw=1.6, rx=4)
    s.text(x + W - 3, y + 29.5, 'no test', size=5.8, fill=C['red'], anchor='end', weight=700)
    s.rect(250, 246, 340, 50, C['grey_bg'], C['line'], sw=0.7, rx=3)
    rows = ['System requirements refined into SW requirements: 2 / 2',
            'SW requirements with a verification measure: 2 / 3 (SWR-312 open)',
            'Architecture elements without a parent: 1 (ParkLineOverlay)',
            'Suspect links still open after the change review: 0']
    for i, r in enumerate(rows):
        s.text(256, 257 + i * 10.5, r, size=6, anchor='start', fill=C['ink'])
    s.text(8, 252, 'Report: the same links, counted.', size=6.2, fill=C['ink'], anchor='start', weight=700)
    s.text(8, 263, 'Numbers go into the status report;', size=6, fill=C['muted'], anchor='start')
    s.text(8, 273, 'open items get an owner and a date.', size=6, fill=C['muted'], anchor='start')
    s.end()
    return s.render()


# ---------------------------------------------------------------- 4.2 ASPICE process map
@fig('pam')
def _():
    s = Svg(600, 300, 'f41', 'Automotive SPICE 4.x process reference model with the VDA scope and plug-ins marked')
    def proc(x, y, pid, name, kind, w=108, mark=False):
        fill, stroke, tc = KIND[kind]
        s.rect(x, y, w, 16, fill, stroke, sw=0.7, rx=2.5)
        s.text(x + 4, y + 11, pid, size=6, weight=700, fill=tc, anchor='start')
        s.text(x + 31, y + 11, name, size=5.7, fill=C['ink'] if kind != 'idle' else C['muted'], anchor='start')
        if mark:
            s.circle(x + w - 5, y + 5, 2.6, fill=C['amber'], stroke=C['amber_d'], sw=0.5)

    def group(x, y, w, h, title):
        s.rect(x, y, w, h, 'none', C['line'], sw=0.7, rx=4)
        s.text(x + 5, y + 10, title, size=6.3, weight=700, anchor='start')

    s.text(8, 12, 'Primary life cycle processes', size=6.8, weight=700, anchor='start', fill=C['ink'])
    cols = [
        ('System engineering', [('SYS.1', 'Requirements elicitation', 'idle'), ('SYS.2', 'System requirements', 'work'),
                                ('SYS.3', 'System architecture', 'work'), ('SYS.4', 'Integration & int. verif.', 'work'),
                                ('SYS.5', 'System verification', 'work')]),
        ('Software engineering', [('SWE.1', 'SW requirements', 'work'), ('SWE.2', 'SW architecture', 'work'),
                                  ('SWE.3', 'Detailed design, units', 'work'), ('SWE.4', 'Unit verification', 'work'),
                                  ('SWE.5', 'Comp. & integr. verif.', 'work'), ('SWE.6', 'SW verification', 'work')]),
        ('Machine learning engineering', [('MLE.1', 'ML requirements', 'lock'), ('MLE.2', 'ML architecture', 'lock'),
                                          ('MLE.3', 'ML training', 'lock'), ('MLE.4', 'ML model testing', 'lock')]),
        ('Hardware engineering', [('HWE.1', 'HW requirements', 'lock'), ('HWE.2', 'HW design', 'lock'),
                                  ('HWE.3', 'Verif. vs HW design', 'lock'), ('HWE.4', 'Verif. vs HW req.', 'lock')]),
    ]
    marked = {'SYS.1', 'SYS.4', 'SWE.5', 'MLE.2', 'MLE.4', 'HWE.2', 'SPL.2'}
    gx = [128, 246, 364, 482]
    for (title, ps), x in zip(cols, gx):
        group(x - 4, 18, 116, 18 + len(ps) * 19 + 2, title)
        for i, (pid, name, kind) in enumerate(ps):
            proc(x, 33 + i * 19, pid, name, kind, mark=pid in marked)
    group(4, 18, 116, 38, 'Acquisition')
    proc(8, 33, 'ACQ.4', 'Supplier monitoring', 'run')
    group(4, 62, 116, 38, 'Supply')
    proc(8, 77, 'SPL.2', 'Product release', 'idle', mark=True)
    group(4, 106, 116, 38, 'Validation')
    proc(8, 121, 'VAL.1', 'Validation', 'idle')

    s.text(8, 172, 'Supporting processes', size=6.8, weight=700, anchor='start')
    sup = [('SUP.1', 'Quality assurance', 'run'), ('SUP.8', 'Configuration mgmt', 'run'), ('SUP.9', 'Problem resolution', 'run'),
           ('SUP.10', 'Change request mgmt', 'run'), ('SUP.11', 'ML data management', 'lock')]
    for i, (pid, name, kind) in enumerate(sup):
        proc(8 + i * 118, 178, pid, name, kind, w=112)
    s.text(8, 212, 'Organizational life cycle processes', size=6.8, weight=700, anchor='start')
    org = [('MAN.3', 'Project management', 'run'), ('MAN.5', 'Risk management', 'idle'), ('MAN.6', 'Measurement', 'idle'),
           ('PIM.3', 'Process improvement', 'idle'), ('REU.2', 'Mgmt of products for reuse', 'idle')]
    for i, (pid, name, kind) in enumerate(org):
        proc(8 + i * 118, 218, pid, name, kind, w=112)
    # legend
    ly = 252
    for i, (kind, lab) in enumerate([('run', 'VDA scope, always: management and support'),
                                      ('work', 'VDA scope plug-ins: system and software engineering'),
                                      ('lock', 'plug-ins when the product has them: ML (with SUP.11), hardware'),
                                      ('idle', 'outside the VDA scope: assessed only if agreed')]):
        x = 8 + (i % 2) * 300
        y = ly + (i // 2) * 14
        fill, stroke, _ = KIND[kind]
        s.rect(x, y, 14, 9, fill, stroke, sw=0.7, rx=2)
        s.text(x + 19, y + 7.5, lab, size=6, anchor='start', fill=C['muted'])
    s.circle(12, ly + 33, 2.6, fill=C['amber'], stroke=C['amber_d'], sw=0.5)
    s.text(27, ly + 35.5, 'content edited in PAM 4.1 (August 2026), as reported in published summaries; check the official text',
           size=6, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.3 test environments over the project
@fig('xil')
def _():
    s = Svg(600, 228, 'f61', 'Test environments MIL, SIL, PIL, HIL, vehicle and fleet: when each becomes available, what it costs and what it finds')
    x0, x1, T1 = 92, 352, 30
    X = lambda t: x0 + t / T1 * (x1 - x0)
    rows = [('MIL', 'model in the loop', 1, 30, 'run', 'very low', 'algorithm and logic errors'),
            ('SIL', 'software in the loop', 3, 30, 'run', 'low, scales in cloud', 'code bugs, data replay at scale'),
            ('PIL', 'processor in the loop', 4, 30, 'work', 'low, few boards', 'compiler, timing, numeric drift'),
            ('HIL', 'ECU + simulated vehicle', 8, 30, 'work', 'high, scarce racks', 'I/O, diagnostics, network, faults'),
            ('Vehicle', 'prototype cars', 12, 30, 'wait', 'very high', 'real interactions, integration'),
            ('Fleet', 'validation drives', 19, 29, 'wait', 'highest per finding', 'rare scenarios, user acceptance')]
    s.text(x0, 12, 'Available during the project (months)', size=6.2, weight=700, anchor='start')
    s.text(362, 12, 'Cost per test hour', size=6.2, weight=700, anchor='start')
    s.text(452, 12, 'What it is good at finding', size=6.2, weight=700, anchor='start')
    for i, (n, d, ta, tb, kind, cost, finds) in enumerate(rows):
        y = 22 + i * 27
        s.text(8, y + 9, n, size=7, weight=700, anchor='start')
        s.text(8, y + 17.5, d, size=5.7, fill=C['muted'], anchor='start')
        s.line(x0, y + 9, x1, y + 9, C['line'], 0.5, dash='2 2')
        fill, stroke, tc = KIND[kind]
        s.rect(X(ta), y + 2, X(tb) - X(ta), 14, fill, stroke, sw=0.7, rx=3)
        s.text(X(ta) + 3, y + 11.5, f'from M{ta}', size=5.7, fill=tc, anchor='start')
        s.text(362, y + 11.5, cost, size=6, anchor='start', fill=C['ink'])
        s.text(452, y + 11.5, finds, size=6, anchor='start', fill=C['ink'])
    yb = 22 + 6 * 27
    s.line(x0, yb, x1, yb, C['muted'], 0.7, arrow='a')
    for t in range(0, 31, 6):
        s.line(X(t), yb - 2, X(t), yb + 2, C['muted'], 0.7)
        s.text(X(t), yb + 9, f'M{t}', size=5.8, fill=C['muted'])
    for t, lab in [(6, 'A'), (12, 'B'), (20, 'C'), (30, 'SOP')]:
        diamond(s, X(t), yb + 17, 3.5)
        s.text(X(t), yb + 28, lab, size=5.8, weight=700)
    s.line(362, yb - 2, 590, yb - 2, C['line'], 0.5)
    s.text(362, yb + 9, 'Move each test as far up (left) as it can go:', size=6, fill=C['muted'], anchor='start')
    s.text(362, yb + 18, 'cheap environments run every night; the scarce', size=6, fill=C['muted'], anchor='start')
    s.text(362, yb + 27, 'ones run only what cannot be tested earlier.', size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 7.3 nested cadences
@fig('cadence')
def _():
    s = Svg(600, 214, 'f71', 'Nested cadences in the B-sample phase: two-week sprints inside quarterly increments inside customer releases inside hardware samples')
    tl = Timeline(s, ['HW samples', 'OEM releases', 'Increments', 'Sprints', 'Freezes'], x0=92, y0=18, lane_h=18, gap=10,
                  t0=6, t1=18.2, x1=590)
    tl.seg(0, 6, 12, 'A-sample hardware on benches and HIL', kind='idle')
    tl.seg(0, 12, 18.2, 'B-sample hardware in prototype vehicles', kind='idle')
    for t, lab in [(6, 'A1'), (9, 'A2'), (12, 'B1'), (15, 'B2'), (18, 'B3')]:
        x = tl.x(t)
        y = tl.y(1) + 9
        diamond(s, x, y, 5, C['ink'])
        s.text(x + 8, y + 2.5, lab, size=6.5, weight=700, anchor='start')
    for i, ta in enumerate([6, 9, 12, 15]):
        tl.seg(2, ta + 0.05, ta + 2.95, f'increment {i + 3} (about 13 weeks)', kind='run', size=6)
    t = 6.0
    k = 0
    while t + 0.46 <= 18.2:
        tl.seg(3, t + 0.03, t + 0.46 - 0.03, '', kind='work' if k % 2 == 0 else 'idle')
        t += 0.4615
        k += 1
    for tr in [9, 12, 15, 18]:
        tl.seg(4, tr - 0.7, tr - 0.23, '', kind='wait', size=5.6)
        tl.seg(4, tr - 0.23, tr, '', kind='bad', size=5.6)
    tl.axis([6, 8, 10, 12, 14, 16, 18], fmt=lambda v: f'M{v}')
    y = tl.bottom() + 24
    s.text(92, y, 'Each sprint (2 weeks) ends with working, tested software on the main branch and updated requirements and trace links.',
           size=6, fill=C['muted'], anchor='start')
    s.text(92, y + 10, 'Each increment plans across teams and suppliers. Each OEM release is a baseline with release note and verification report;',
           size=6, fill=C['muted'], anchor='start')
    s.text(92, y + 20, 'feature freeze (amber) about three weeks before, code freeze (red) in the last week: fixes only, on the release branch.',
           size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 8.3 sample project plan and milestone chart
@fig('plan')
def _():
    s = Svg(600, 286, 'f81', 'Sample project plan for a camera ECU programme from nomination to SOP, with milestones and the critical path')
    lanes = ['Milestones', 'System engineering', 'ECU hardware', 'Platform SW (Tier 2)', 'Perception SW', 'ML data, training',
             'Integration, verif.', 'Vehicle tests, valid.', 'Industrialisation', 'ASPICE']
    tl = Timeline(s, lanes, x0=104, y0=26, lane_h=15, gap=8, t0=0, t1=31, x1=590)
    ms = [(0, 'kick-off'), (3, 'req. baseline'), (6, 'A'), (12, 'B'), (16, 'HW freeze'), (20, 'C'), (24, 'SW feature freeze'),
          (26, 'PPAP'), (28.5, 'SOP release'), (30, 'SOP')]
    for i, (t, lab) in enumerate(ms):
        x = tl.x(t)
        y = tl.y(0) + 7.5
        diamond(s, x, y, 4.5, C['red'] if t in (28.5, 30) else C['ink'])
        s.text(x, y - 9 - (8 if i % 2 else 0), lab, size=5.8, weight=700 if len(lab) < 4 else 400)
    seg = tl.seg
    seg(1, 0, 6, 'requirements, architecture', 'work', 5.8)
    seg(1, 6, 28.5, 'change control, trace upkeep, safety and security cases', 'idle', 5.8)
    seg(2, 0, 6, 'A design', 'work', 5.8)
    seg(2, 6, 12, 'B design', 'work', 5.8)
    seg(2, 12, 20, 'C design (series)', 'work', 5.8)
    seg(2, 20, 26, 'PPAP', 'idle', 5.8)
    seg(3, 1, 12, 'BSP, OS, accelerator SDK bring-up', 'idle', 5.8)
    seg(3, 12, 24, 'hardening, SDK freeze', 'idle', 5.8)
    seg(4, 2, 24, 'features per release: A1 … C2', 'run', 5.8)
    seg(4, 24, 28.5, 'fixes', 'idle', 5.8)
    seg(5, 2, 10, 'data campaigns, labels', 'run', 5.8)
    seg(5, 10, 22, 'training iterations, model freeze M22', 'run', 5.8)
    seg(6, 4, 28.5, 'SIL nightly, HIL regression per release, release verification', 'work', 5.8)
    seg(7, 12, 20, 'B vehicles (OEM)', 'wait', 5.8)
    seg(7, 20, 28.5, 'validation fleet, homologation', 'wait', 5.8)
    seg(8, 16, 28.5, 'EOL test, plant flashing, PPAP evidence', 'idle', 5.8)
    for t, lab in [(9, 'internal'), (15, 'OEM, L2'), (21, 're-check')]:
        x = tl.x(t)
        y = tl.y(9) + 7.5
        diamond(s, x, y, 4, C['violet'])
        s.text(x + 7, y + 2.2, lab, size=5.8, fill=C['violet'], anchor='start')
    # critical path outline
    for ln, ta, tb in [(5, 2, 10), (5, 10, 22), (4, 22, 24), (6, 24, 28.5), (7, 20, 28.5)]:
        x, y = tl.x(ta), tl.y(ln)
        s.rect(x - 1, y - 1, tl.x(tb) - x + 2, 17, 'none', C['red'], sw=1.4, rx=3)
    tl.axis(list(range(0, 31, 3)), fmt=lambda v: f'M{v}')
    y = tl.bottom() + 24
    s.rect(104, y - 6, 12, 7, 'none', C['red'], sw=1.4, rx=2)
    s.text(121, y, 'critical path: data and training → model freeze → integration → validation → SOP release. Any week lost here moves SOP.',
           size=6, anchor='start', fill=C['red'])
    return s.render()


# ---------------------------------------------------------------- 8.5 risk matrix
@fig('risk')
def _():
    s = Svg(600, 250, 'f82', 'Risk matrix: probability against impact with seven project risks, before and after mitigation')
    x0, y0, cs = 70, 14, 38
    def score_kind(p, i):
        v = p * i
        return 'bad' if v >= 15 else ('wait' if v >= 8 else 'ok')
    for p in range(1, 6):
        for i in range(1, 6):
            fill, stroke, _ = KIND[score_kind(p, i)]
            s.rect(x0 + (i - 1) * cs, y0 + (5 - p) * cs, cs, cs, fill, C['paper'], sw=1.2, rx=0)
    for k in range(1, 6):
        s.text(x0 - 6, y0 + (5 - k) * cs + cs / 2 + 2, str(k), size=6.4, anchor='end', fill=C['muted'])
        s.text(x0 + (k - 1) * cs + cs / 2, y0 + 5 * cs + 10, str(k), size=6.4, fill=C['muted'])
    s.text(x0 + 2.5 * cs, y0 + 5 * cs + 22, 'impact (schedule, cost, quality, safety)', size=6.2, fill=C['ink'])
    s.raw(f'<text x="22" y="{y0 + 2.5 * cs}" transform="rotate(-90 22 {y0 + 2.5 * cs})" text-anchor="middle" '
          f'font-family="Inter, system-ui, sans-serif" font-size="6.2" fill="{C["ink"]}">probability</text>')
    risks = [('R1', 4, 4, 3, 3), ('R2', 3, 5, 2, 4), ('R3', 3, 3, None, None), ('R4', 4, 2, 2, 2), ('R5', 2, 3, None, None),
             ('R6', 3, 4, 2, 3), ('R7', 2, 4, None, None)]
    def cpos(p, i, dx=0):
        return x0 + (i - 1) * cs + cs / 2 + dx, y0 + (5 - p) * cs + cs / 2
    for rid, p, i, p2, i2 in risks:
        if p2:
            xa, ya = cpos(p, i, -8)
            xb, yb = cpos(p2, i2, 9)
            s.line(xa, ya, xb, yb, C['ink'], 0.8, dash='2 1.5')
            s.circle(xb, yb, 7, fill=C['paper'], stroke=C['muted'], sw=0.7)
            s.text(xb, yb + 2.2, rid, size=5.6, fill=C['muted'])
    for rid, p, i, p2, i2 in risks:
        x, y = cpos(p, i, -8)
        s.circle(x, y, 8, fill=C['paper'], stroke=C['ink'], sw=1)
        s.text(x, y + 2.3, rid, size=6, weight=700)
    names = [('R1', 'accelerator SDK from Tier 2 late'), ('R2', 'night-time recall target missed'),
             ('R3', 'OEM extends range 3 m → 5 m'), ('R4', 'too little HIL capacity in B phase'),
             ('R5', 'key ML engineer leaves'), ('R6', 'late cybersecurity requirements'),
             ('R7', 'lens supplier PPAP late')]
    lx = 286
    s.text(lx, 22, 'Risks (filled: today; grey: target after mitigation)', size=6.4, weight=700, anchor='start')
    for k, (rid, nm) in enumerate(names):
        y = 38 + k * 14
        s.text(lx, y, rid, size=6.2, weight=700, anchor='start')
        s.text(lx + 18, y, nm, size=6.2, anchor='start', fill=C['ink'])
    y = 38 + 7 * 14 + 6
    for k, (kind, lab) in enumerate([('bad', 'score P × I ≥ 15: act now, report to steering'),
                                     ('wait', '8 … 14: mitigation plan with owner and date'),
                                     ('ok', '≤ 7: monitor in the weekly review')]):
        fill, stroke, _ = KIND[kind]
        s.rect(lx, y + k * 13 - 7, 12, 9, fill, stroke, sw=0.6, rx=1.5)
        s.text(lx + 17, y + k * 13, lab, size=6, anchor='start', fill=C['muted'])
    s.text(lx, y + 48, 'A risk is uncertain and in the future; once it happens, it is an issue', size=6, anchor='start', fill=C['muted'])
    s.text(lx, y + 57, 'and moves to the issue list with an action, not a probability.', size=6, anchor='start', fill=C['muted'])
    return s.render()


FIGS['mb-plot'] = dyn(600, 186, 'f83', 'Probability density of the integration start date for one input and for the latest of n inputs', 'mb-dyn')


# ---------------------------------------------------------------- 9.2 configuration management: baselines and branches
@fig('cm')
def _():
    s = Svg(600, 214, 'f91', 'Configuration management: a baseline fixes the versions of all configuration items; release branches and the maintenance branch')
    cell(s, 8, 14, 150, 172, ['requirements baseline (ids, versions)', 'architecture and design', 'source code (commit hash)',
                              'ML model, dataset id, train config', 'toolchain, compiler, SDK versions',
                              'build scripts, container image', 'parameters, calibration, coding',
                              'test specifications and results', 'release note, known issues',
                              'safety and security work products'],
         kind='idle', size=5.8, title='One baseline = versions of')
    y0 = 120
    xa, xb = 180, 590
    s.line(xa, y0, xb, y0, C['ink'], 1.6, arrow='k')
    s.text(xa, y0 + 14, 'main (integration branch, CI on every merge)', size=6.2, anchor='start', weight=700)
    br = [(240, 'B1', 60), (330, 'B2', 60), (420, 'C1', 60), (500, 'SOP 1.0', 80)]
    for x, lab, up in br:
        s.circle(x, y0, 3, fill=C['ink'], stroke=C['ink'])
        s.path(f'M{x},{y0} C{x + 8},{y0 - 20} {x + 10},{y0 - up + 10} {x + 22},{y0 - up}', color=C['teal'], sw=1.2)
        s.line(x + 22, y0 - up, min(x + 80, 588), y0 - up, C['teal'], 1.2)
        s.rect(x + 24, y0 - up - 14, 40, 10, C['teal_bg'], C['teal'], sw=0.6, rx=2)
        s.text(x + 44, y0 - up - 6.5, lab, size=6, weight=700, fill=C['teal_d'])
        s.circle(x + 50, y0 - up, 2.6, fill=C['teal'], stroke=C['teal_d'], sw=0.5)
    s.line(290, y0, 296, y0 - 58, C['red'], 0.9, arrow='r', dash='2 1.5')
    s.text(292, y0 - 26, 'fix cherry-picked', size=5.8, fill=C['red'], anchor='end')
    s.text(292, y0 - 19, 'onto B1 branch', size=5.8, fill=C['red'], anchor='end')
    s.text(530, y0 - 70, 'maintenance branch', size=5.8, fill=C['teal_d'], anchor='start')
    s.text(530, y0 - 63, 'lives 15 years', size=5.8, fill=C['teal_d'], anchor='start')
    s.text(180, 14, 'Branches and tagged baselines', size=6.4, weight=700, anchor='start')
    s.text(180, 168, 'Dot on a branch: tagged baseline (B1.0, B1.1 …). A fix is made on main first, then cherry-picked to the release',
           size=6, anchor='start', fill=C['muted'])
    s.text(180, 177, 'branches that need it; the problem report lists every branch it was checked on. Freezes apply to branches,',
           size=6, anchor='start', fill=C['muted'])
    s.text(180, 186, 'so main keeps moving. Everything on the left must be retrievable for any delivered baseline, years later.',
           size=6, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 10.4 escalation ladder and reporting rhythm
@fig('escalation')
def _():
    s = Svg(600, 236, 'f101', 'Escalation ladder: supplier and OEM counterparts at each level, with meeting rhythm and escalation triggers')
    levels = [('Management', 'ad hoc, within days', 'Tier 1 business unit head', 'OEM purchasing and quality management'),
              ('Steering committee', 'monthly', 'Tier 1 programme manager, quality,', 'OEM project manager, purchasing,'),
              ('Project leads', 'weekly', 'Tier 1 project lead (you)', 'OEM component owner / project lead'),
              ('Engineering', 'daily / per issue', 'Tier 1 engineers, system architect', 'OEM function and integration engineers')]
    sub = {1: ('sales', 'quality')}
    for i, (lvl, rhythm, a, b) in enumerate(levels):
        y = 20 + i * 46
        s.box(8, y, 102, 34, lvl, [rhythm], kind='work', size=5.8, tsize=6.6)
        s.rect(124, y, 186, 34, C['teal_bg'], C['teal'], sw=0.7, rx=3)
        s.text(130, y + 14, a, size=6.1, anchor='start', fill=C['teal_d'], weight=700)
        s.rect(338, y, 186, 34, C['grey_bg'], C['line'], sw=0.7, rx=3)
        s.text(344, y + 14, b, size=6.1, anchor='start', fill=C['ink'], weight=700)
        if i in sub:
            s.text(130, y + 24, sub[i][0], size=6.1, anchor='start', fill=C['teal_d'], weight=700)
            s.text(344, y + 24, sub[i][1], size=6.1, anchor='start', fill=C['ink'], weight=700)
        s.line(310, y + 17, 338, y + 17, C['muted'], 0.9, arrow='a', start_arrow=True)
        if i < 3:
            s.line(217, y + 46, 217, y + 34, C['red'], 1.0, arrow='r')
    s.text(124, 12, 'Supplier (Tier 1)', size=6.6, weight=700, anchor='start', fill=C['teal_d'])
    s.text(338, 12, 'Customer (OEM)', size=6.6, weight=700, anchor='start')
    s.line(552, 192, 552, 22, C['red'], 1.3, arrow='r')
    for k, t in enumerate(['escalate', 'when the', 'decision', 'is above', 'this level']):
        s.text(570, 90 + k * 9, t, size=5.9, fill=C['red'])
    s.text(8, 212, 'Escalate when: a milestone is at risk beyond the agreed tolerance (e.g. two weeks), a decision needs money, people or',
           size=6, anchor='start', fill=C['muted'])
    s.text(8, 221, 'scope you do not control, or an issue has been stuck at your level for longer than agreed. Bring facts, options and a',
           size=6, anchor='start', fill=C['muted'])
    s.text(8, 230, 'recommendation; each level talks to its counterpart, never around it.', size=6, anchor='start', fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
