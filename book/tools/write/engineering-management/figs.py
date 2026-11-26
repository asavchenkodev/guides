from pathlib import Path
from svglib import Svg, C, KIND, Timeline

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


# ---------------------------------------------------------------- Figure 1.1 where the week goes
@fig('roles-time')
def _():
    s = Svg(600, 210, 'f11', 'Stacked bars: how a typical week splits for a tech lead, a tech lead manager, an engineering manager and a manager of managers')
    cats = [('Building: code, design, review', C['teal']), ('People: 1:1s, feedback, growth', C['violet']),
            ('Hiring', C['amber']), ('Delivery and planning', C['ink']), ('Outside the team: peers, up, customers', C['green'])]
    rows = [('Tech lead (IC)', [60, 10, 5, 15, 10]), ('Tech lead manager', [35, 20, 10, 20, 15]),
            ('Engineering manager', [10, 30, 20, 25, 15]), ('Manager of managers', [5, 30, 20, 20, 25])]
    x0, x1 = 140, 560
    for i, (lab, vals) in enumerate(rows):
        y = 22 + i * 30
        s.text(x0 - 8, y + 12, lab, size=7, anchor='end', weight=600)
        x = x0
        for (cn, col), v in zip(cats, vals):
            w = (x1 - x0) * v / 100
            s.rect(x, y, w, 18, fill=col, stroke='#ffffff', sw=0.8, rx=0)
            if v >= 10:
                s.text(x + w / 2, y + 12, f'{v} %', size=6.4, fill='#ffffff', weight=600)
            x += w
    for j, (cn, col) in enumerate(cats):
        cx = 40 + (j % 3) * 190
        cy = 152 + (j // 3) * 16
        s.rect(cx, cy - 7, 9, 9, fill=col, stroke=col, rx=1)
        s.text(cx + 14, cy, cn, size=6.4, anchor='start')
    s.text(300, 200, 'Illustrative split of a typical week; the exact numbers vary by company, the direction of the shift does not.', size=6, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- Figure 1.2 first 90 days
@fig('first90')
def _():
    s = Svg(600, 170, 'f12', 'Timeline of the first 90 days: listen, diagnose, act, with checkpoints at day 30, 60 and 90')
    tl = Timeline(s, ['Listen', 'Diagnose', 'Act'], x0=80, y0=26, lane_h=24, gap=10, t0=0, t1=90, x1=570)
    tl.seg(0, 0, 35, '1:1s with all six, peers, product, a customer call', kind='work', size=6.2)
    tl.seg(0, 35, 90, 'keep listening: skip-levels, on-call shadowing', kind='idle', size=6.2)
    tl.seg(1, 15, 60, 'write the state of the team; review it with your manager', kind='wait', size=6.2)
    tl.seg(2, 30, 60, 'one visible small fix', kind='ok', size=6.2)
    tl.seg(2, 60, 90, 'plan: priorities, hiring; agreed by day 90', kind='run', size=6.2)
    tl.mark(0, 1, 'day 1', color=C['ink'])
    tl.axis([0, 15, 30, 45, 60, 75, 90], unit=' d')
    return s.render()


# ---------------------------------------------------------------- Figure 2.1 funnel for one hire
@fig('funnel')
def _():
    s = Svg(600, 196, 'f21', 'Hiring funnel for one senior perception engineer, with conversion rates and engineer hours per stage')
    st = [('Applied or sourced', 120, '', '-'), ('Recruiter screen', 30, '25 %', 'recruiter'),
          ('Technical screen', 12, '40 %', '15 h'), ('Interview loop (4 interviews)', 5, '42 %', '30 h + 10 h debrief'),
          ('Offer', 2, '40 %', 'hiring manager'), ('Accepted', 1, '50 %', '')]
    cx, maxw = 250, 300
    s.text(cx, 14, 'candidates at each stage', size=6.4, fill=C['muted'])
    s.text(475, 14, 'conversion', size=6.4, fill=C['muted'])
    s.text(550, 14, 'engineer time', size=6.4, fill=C['muted'])
    for i, (lab, n, conv, hrs) in enumerate(st):
        y = 22 + i * 25
        w = max(26, maxw * (n / 120) ** 0.5)
        kind = 'ok' if i == 5 else ('run' if i >= 2 else 'idle')
        bg, st_, tx = KIND[kind]
        s.rect(cx - w / 2, y, w, 19, fill=bg, stroke=st_)
        s.text(cx, y + 12.5, f'{n}', size=7, weight=600, fill=tx)
        s.text(cx - w / 2 - 6 if w < 260 else 92, y + 12.5, lab, size=6.6, anchor='end')
        if conv:
            s.text(475, y + 12.5, conv, size=6.6, fill=C['muted'])
        if hrs:
            s.text(550, y + 12.5, hrs, size=6.4, fill=C['amber_d'] if 'h' in hrs and hrs[0].isdigit() else C['muted'])
    s.text(300, 186, 'Bar width grows with the square root of the count so the late stages stay visible. About 55 engineer hours per hire, before onboarding.', size=6, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- Figure 2.2 loop matrix
@fig('loop-matrix')
def _():
    s = Svg(600, 214, 'f22', 'Interview loop matrix: which interview measures which competency, primary and secondary')
    cols = ['Technical\nscreen', 'Coding', 'ML depth:\nperception', 'System design:\nperception stack', 'Hiring manager:\nbehavioural']
    rows = ['Coding and code quality', 'ML fundamentals', 'Perception data and evaluation', 'System design and production',
            'Ownership and execution', 'Collaboration and communication']
    P, S_ = 'P', 'S'
    m = {(0, 0): P, (0, 1): P, (1, 0): S_, (1, 2): P, (2, 2): P, (2, 3): S_, (3, 3): P, (3, 1): S_,
         (4, 4): P, (4, 3): S_, (5, 4): P, (5, 1): S_}
    x0, cw, y0, rh = 200, 76, 44, 22
    for j, c in enumerate(cols):
        for k, part in enumerate(c.split('\n')):
            s.text(x0 + j * cw + cw / 2, 18 + k * 9, part, size=6.4, weight=600)
    for i, r in enumerate(rows):
        y = y0 + i * rh
        s.rect(20, y, x0 + len(cols) * cw - 20, rh, fill=C['grey_bg'] if i % 2 == 0 else C['paper'], stroke='none', rx=0)
        s.text(x0 - 8, y + 14, r, size=6.6, anchor='end')
        for j in range(len(cols)):
            v = m.get((i, j))
            cx, cy = x0 + j * cw + cw / 2, y + rh / 2
            if v == P:
                s.circle(cx, cy, 5.5, fill=C['teal'], stroke=C['teal_d'])
            elif v == S_:
                s.circle(cx, cy, 5, fill=C['paper'], stroke=C['teal'], sw=1.4)
    yl = y0 + len(rows) * rh + 16
    s.circle(210, yl - 2, 5, fill=C['teal'], stroke=C['teal_d'])
    s.text(220, yl, 'primary signal: the interviewer is trained and has a rubric for it', size=6.4, anchor='start')
    s.circle(210, yl + 14, 4.5, fill=C['paper'], stroke=C['teal'], sw=1.4)
    s.text(220, yl + 16, 'secondary signal: noted if seen, never the reason for a decision on its own', size=6.4, anchor='start')
    return s.render()


FIGS['panel'] = dyn(600, 200, 'f23', 'Interactive plot of the chance of an offer against true job performance, with the panel validity, the share of hires who are strong and the share of strong candidates rejected', 'pn-dyn')
FIGS['capacity'] = dyn(600, 190, 'f62', 'Interactive plot of team headcount and effective capacity month by month during a hiring push', 'hc-dyn')


# ---------------------------------------------------------------- Figure 3.1 scaling stepper
@fig('scaling')
def _():
    s = Svg(600, 250, 'f31', 'Four stages of growing a perception group from one team of six to three teams on two sites', svg_id='scale-svg')
    s.raw('<style>#scale-svg [data-step]:not(.on){opacity:0}</style>')

    def people(x, y, n, cols, col=C['teal'], r=4.2, gap=12):
        for i in range(n):
            s.circle(x + (i % cols) * gap, y + (i // cols) * gap, r, fill=col, stroke='#ffffff', sw=0.6)

    def tbox(x, y, w, h, title, sub, kind):
        bg, st, tx = KIND[kind]
        s.rect(x, y, w, h, fill=bg, stroke=st)
        s.text(x + w / 2, y + 13, title, size=6.8, weight=600, fill=tx)
        if sub:
            s.text(x + w / 2, y + 23, sub, size=6, fill=C['muted'])

    def you(x, y, lab='you (EM)'):
        s.circle(x, y, 5.5, fill=C['amber'], stroke=C['amber_d'])
        s.text(x, y - 9, lab, size=6.2, weight=600, fill=C['amber_d'])

    # step 1
    s.g(step='1')
    you(300, 30)
    tbox(220, 50, 160, 70, 'Perception team', '', 'run')
    people(250, 82, 6, 6, gap=20)
    s.line(300, 36, 300, 50, C['amber'], 1)
    s.text(300, 140, '6 people, 15 communication paths, one standup, one backlog', size=6.6)
    s.text(300, 154, 'You still review designs and know every change that ships.', size=6.4, fill=C['muted'])
    s.end()
    # step 2
    s.g(step='2')
    you(300, 30)
    tbox(190, 50, 220, 92, 'Perception team', '', 'wait')
    people(222, 78, 11, 6, gap=26, col=C['amber'])
    s.line(300, 36, 300, 50, C['amber'], 1)
    s.text(300, 160, '11 people, 55 paths: standup takes 35 minutes, two unrelated areas share one on-call,', size=6.6)
    s.text(300, 172, 'planning becomes a negotiation inside the team, and you have 11 weekly 1:1s.', size=6.6)
    s.end()
    # step 3
    s.g(step='3')
    you(300, 26)
    tbox(110, 52, 170, 76, 'Perception models', 'stream-aligned: fleet-safety features', 'run')
    people(140, 100, 6, 6, gap=20)
    tbox(320, 52, 170, 76, 'Data and ML platform', 'platform: data, labelling, training, eval', 'lock')
    people(360, 100, 5, 5, col=C['violet'], gap=20)
    s.line(300, 32, 195, 52, C['amber'], 1)
    s.line(300, 32, 405, 52, C['amber'], 1)
    s.line(280, 90, 320, 90, C['violet'], 1.1, arrow='m', start_arrow=True)
    s.text(300, 148, 'Two teams of five to six, one tech lead each. The platform team serves the models team', size=6.6)
    s.text(300, 160, 'as a service with a written interface, not by joining its standup.', size=6.6)
    s.end()
    # step 4
    s.g(step='4')
    you(300, 18, 'you (manager of managers)')
    for x, lab, sub, kind, col, n in [(30, 'Perception models', 'EM promoted from TL', 'run', C['teal'], 7),
                                      (215, 'Data and ML platform', 'EM hired externally', 'lock', C['violet'], 7),
                                      (400, 'OEM integration (Munich)', 'EM hired in Munich', 'ok', C['green'], 6)]:
        tbox(x, 48, 170, 80, lab, sub, kind)
        s.circle(x + 85, 86, 4.6, fill=C['amber'], stroke=C['amber_d'])
        people(x + 30, 104, n, 7, col=col, gap=18)
        s.line(300, 24, x + 85, 48, C['amber'], 1)
    s.rect(392, 40, 186, 96, fill='none', stroke=C['green'], sw=1, rx=6, extra='stroke-dasharray="4 3"')
    s.text(300, 150, '3 teams, 23 people including three managers. Your 1:1s are with three managers and a few', size=6.6)
    s.text(300, 162, 'individuals; you learn about the work through them, skip-levels and artefacts.', size=6.6)
    s.end()
    return s.render()


# ---------------------------------------------------------------- Figure 5.1 underperformance stepper
@fig('underperf')
def _():
    s = Svg(600, 214, 'f51', 'Timeline of handling underperformance over about 16 weeks: diagnose, conversation, support plan, decision, formal plan, outcome', svg_id='up-svg')
    s.raw('<style>#up-svg [data-step]:not(.on){opacity:0}</style>')
    tl = Timeline(s, ['Manager', 'Engineer', 'Written record'], x0=96, y0=26, lane_h=26, gap=12, t0=0, t1=17, x1=575)
    tl.seg(0, 0, 2, 'diagnose', kind='wait', size=6.2, step='1 2 3 4 5')
    tl.seg(2, 0, 2, 'notes: examples', kind='idle', size=6, step='1 2 3 4 5')
    tl.seg(0, 2, 2.6, '', kind='bad', size=6, step='2 3 4 5')
    tl.seg(2, 2, 3, 'goals', kind='work', size=6, step='2 3 4 5')
    tl.seg(0, 2.6, 8, 'weekly check-ins, pairing, unblocking', kind='run', size=6.2, step='3 4 5')
    tl.seg(1, 2.6, 8, 'support plan: 3 concrete goals', kind='run', size=6.2, step='3 4 5')
    tl.seg(2, 3, 8, 'weekly notes, shared', kind='idle', size=6, step='3 4 5')
    tl.seg(0, 8, 9, 'decide', kind='wait', size=6, step='4 5')
    tl.seg(0, 9, 16, 'formal plan with HR', kind='bad', size=6.2, step='5')
    tl.seg(1, 9, 16, 'written goals, fixed end date', kind='bad', size=6.2, step='5')
    tl.seg(2, 9, 16, 'signed plan, weekly records', kind='idle', size=6, step='5')
    s.g(step='4 5')
    s.text(tl.x(8.5), tl.bottom() + 30, 'improved: back to normal cycle', size=6.2, fill=C['green_d'])
    s.end()
    s.g(step='5')
    s.text(tl.x(16), tl.bottom() + 42, 'outcome: met, or a respectful exit', size=6.2, fill=C['red'])
    s.end()
    s.g(step='2 3 4 5')
    s.text(tl.x(2.3), tl.y(0) - 4, 'conversation', size=6, fill=C['red'])
    s.end()
    tl.axis([0, 2, 4, 6, 8, 10, 12, 14, 16], unit=' wk')
    return s.render()


# ---------------------------------------------------------------- Figure 6.1 information channels
@fig('mom-info')
def _():
    s = Svg(600, 230, 'f61', 'How information reaches a manager of managers: summarised through managers versus direct samples')
    s.box(250, 12, 100, 30, 'You', ['manager of managers'], kind='wait', size=6.6)
    xs = [70, 250, 430]
    for i, x in enumerate(xs):
        s.box(x, 84, 100, 28, f'Manager {"ABC"[i]}', [], kind='work', size=6.6)
        s.line(300, 42, x + 50, 84, C['ink'], 1.2, arrow='a', start_arrow=True)
        s.box(x - 10, 150, 120, 36, f'Team {"ABC"[i]}', ['6 to 8 engineers'], kind='run', size=6.4)
        s.line(x + 50, 112, x + 50, 150, C['ink'], 1, arrow='a', start_arrow=True)
    s.path('M 350 30 C 560 30, 580 130, 540 150', C['amber'], 1.2, arrow='t', dash='4 3')
    s.path('M 250 30 C 40 30, 20 130, 60 150', C['amber'], 1.2, arrow='t', dash='4 3')
    s.text(450, 22, 'skip-levels, demos, on-call reviews', size=6.2, fill=C['amber_d'])
    s.text(150, 22, 'artefacts: designs, postmortems, code', size=6.2, fill=C['amber_d'])
    s.line(80, 205, 110, 205, C['ink'], 1.2)
    s.text(116, 207, 'weekly 1:1s and staff meeting with managers: complete coverage, but every layer compresses and softens', size=6.4, anchor='start')
    s.line(80, 220, 110, 220, C['amber'], 1.2, dash='4 3')
    s.text(116, 222, 'direct samples: small, unfiltered; used to calibrate what you hear, never to bypass managers', size=6.4, anchor='start')
    return s.render()


# ---------------------------------------------------------------- Figure 7.1 operating cadence
@fig('cadence')
def _():
    s = Svg(600, 196, 'f71', 'Operating cadence over one quarter: weekly, every two weeks, monthly and quarterly forums')
    x0, x1, y0 = 120, 575, 24
    W = lambda w: x0 + (x1 - x0) * w / 13
    lanes = [('Weekly', 'staff meeting, 1:1s'), ('Every 2 weeks', 'sprint review, demo'),
             ('Monthly', 'metrics review, skip-levels'), ('Quarterly', 'plan, review, retro')]
    for i, (lab, sub) in enumerate(lanes):
        y = y0 + i * 32
        s.text(x0 - 8, y + 9, lab, size=6.8, anchor='end', weight=600)
        s.text(x0 - 8, y + 18, sub, size=5.8, anchor='end', fill=C['muted'])
        s.line(x0, y + 12, x1, y + 12, C['line'], 0.6)
    for w in range(13):
        s.rect(W(w) + 6, y0 + 6, 12, 12, fill=C['navy_bg'], stroke=C['ink'], sw=0.7, rx=2)
    for w in range(1, 13, 2):
        s.rect(W(w) + 4, y0 + 38, 22, 12, fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=2)
    for w, lab in [(3.6, 'month 1'), (7.9, 'month 2'), (12.1, 'month 3')]:
        s.rect(W(w) - 4, y0 + 70, 42, 12, fill=C['amber_bg'], stroke=C['amber'], sw=0.7, rx=2)
        s.text(W(w) + 17, y0 + 79, lab, size=5.8, fill=C['amber_d'])
    s.rect(W(10.5), y0 + 102, W(13) - W(10.5), 12, fill=C['violet_bg'], stroke=C['violet'], sw=0.7, rx=2)
    s.text((W(10.5) + W(13)) / 2, y0 + 111, 'planning for next quarter', size=5.8, fill=C['violet'])
    s.rect(W(0), y0 + 102, W(1) - W(0), 12, fill=C['violet_bg'], stroke=C['violet'], sw=0.7, rx=2)
    s.text(W(0.5), y0 + 111, 'kick-off', size=5.8, fill=C['violet'])
    for w in range(0, 14, 2):
        s.text(W(w), y0 + 132, f'wk {w}', size=6, fill=C['muted'])
    s.text(347, 186, 'Each forum answers a different question at a different horizon; skip one and its question gets answered somewhere worse.', size=6.2, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- Figure 8.1 prototype-to-product gates
@fig('gates')
def _():
    s = Svg(600, 206, 'f81', 'Five stages of taking a perception model from exploration to release, with the evidence each gate asks for')
    stages = [('Explore', ['timeboxed', '2 to 6 weeks'], 'idle'), ('Feasibility', ['frozen eval set', 'vs baseline'], 'work'),
              ('Product prototype', ['target hardware', 'full pipeline'], 'run'), ('Shadow mode', ['fleet, no effect', 'on users'], 'wait'),
              ('Staged rollout', ['1 % → 10 % → all', 'with guardrails'], 'ok')]
    gates = [['beats baseline', 'by agreed margin', 'on frozen set'],
             ['fits latency and', 'memory budget;', 'no slice worse'],
             ['disagreements', 'reviewed; field', 'KPI estimated'],
             ['guardrail metrics', 'hold at each', 'step']]
    bw, gap, x = 92, 25, 14
    for i, (t, rows, k) in enumerate(stages):
        bx = x + i * (bw + gap)
        s.box(bx, 34, bw, 50, t, rows, kind=k, size=6.3)
        if i < 4:
            gx = bx + bw + gap / 2
            s.raw(f'<polygon points="{gx},{50} {gx + 8},{59} {gx},{68} {gx - 8},{59}" fill="{C["amber_bg"]}" stroke="{C["amber"]}" stroke-width="1"/>')
            s.text(gx, 62, f'G{i + 1}', size=5.8, weight=600, fill=C['amber_d'])
            s.line(bx + bw, 59, gx - 8, 59, C['muted'], 0.9)
            s.line(gx + 8, 59, bx + bw + gap, 59, C['muted'], 0.9, arrow='a')
            s.lines(gx, 100, gates[i], size=6, fill=C['amber_d'])
            s.line(gx, 68, gx, 92, C['amber'], 0.7, dash='2 2')
    s.text(14, 22, 'stage', size=6.2, anchor='start', fill=C['muted'])
    s.path('M 528 84 L 528 136 L 60 136 L 60 86', C['red'], 1, arrow='r', dash='4 3')
    s.text(300, 152, 'any gate can send the work back or stop it: a stopped project with a written lesson is a result', size=6.4, fill=C['red'])
    s.text(300, 182, 'Cost and the number of people involved grow left to right; uncertainty falls. The gates exist so that', size=6.4, fill=C['muted'])
    s.text(300, 194, 'the expensive stages are spent only on ideas that have earned them.', size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- Figure 10.1 time zones
@fig('timezones')
def _():
    s = Svg(600, 210, 'f101', 'Working hours of four sites on an Amsterdam clock in winter, showing the overlap windows')
    x0, x1, y0 = 140, 572, 30
    X = lambda h: x0 + (x1 - x0) * h / 24
    for h in range(0, 25, 3):
        s.line(X(h), y0 - 4, X(h), y0 + 4 * 26 + 2, C['line'], 0.5, dash='2 2')
        s.text(X(h), y0 - 8, f'{h:02d}:00', size=6, fill=C['muted'])
    rows = [('San Jose partner', 'UTC-8, 9 h behind', [(18, 24), (0, 3)], 'wait'),
            ('Amsterdam HQ', 'UTC+1', [(9, 18)], 'work'),
            ('Munich site', 'UTC+1', [(9, 18)], 'ok'),
            ('Pune labelling vendor', 'UTC+5:30, 4.5 h ahead', [(4.5, 13.5)], 'lock')]
    for i, (lab, sub, spans, k) in enumerate(rows):
        y = y0 + 4 + i * 26
        s.text(x0 - 8, y + 8, lab, size=6.6, anchor='end', weight=600)
        s.text(x0 - 8, y + 16, sub, size=5.8, anchor='end', fill=C['muted'])
        bg, st, tx = KIND[k]
        for a, b in spans:
            s.rect(X(a), y, X(b) - X(a), 18, fill=bg, stroke=st, rx=2)
        if i == 0:
            s.text((X(18) + X(24)) / 2, y + 12, '09:00 to 15:00 local', size=5.8, fill=tx)
        else:
            a, b = spans[0]
            s.text((X(a) + X(b)) / 2, y + 12, '09:00 to 18:00 local', size=5.8, fill=tx)
    yb = y0 + 4 * 26 + 10
    s.rect(X(9), yb, X(13.5) - X(9), 12, fill=C['teal_bg'], stroke=C['teal'], rx=2)
    s.text((X(9) + X(13.5)) / 2, yb + 8.5, 'HQ + Pune: 4.5 h', size=5.8, fill=C['teal_d'])
    s.rect(X(17), yb, X(18) - X(17), 12, fill=C['red_bg'], stroke=C['red'], rx=2)
    s.text(X(18) + 4, yb + 8.5, 'HQ + San Jose: 0 h', size=5.8, fill=C['red'], anchor='start')
    s.text(X(24), yb + 22, 'unless someone shifts: San Jose starting at 08:00 buys one hour, 17:00 to 18:00', size=5.8, fill=C['red'], anchor='end')
    s.text(300, yb + 40, 'Hours on the Amsterdam clock in winter. Overlap is the scarce resource: spend it on decisions and discussion, not on status.', size=6.2, fill=C['muted'], italic=True)
    return s.render()
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
