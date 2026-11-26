"""Figures for ch/senior-engineering.html (topic 28)."""
from pathlib import Path
from svglib import Svg, Timeline, C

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


def flow(s, items, xq=12, wq=230, xa=330, wa=256, h=48, y0=12, gap=18, size=6.4):
    """Vertical chain of question boxes, each with an action box to the right.
    items: (q_title, q_rows, right_label, a_title, a_rows, a_kind, down_label)"""
    y = y0
    for i, (qt, qr, rl, at, ar, ak, dl) in enumerate(items):
        s.box(xq, y, wq, h, qt, qr, kind='wait', size=size)
        if at:
            s.box(xa, y, wa, h, at, ar, kind=ak, size=size)
            s.line(xq + wq, y + h / 2, xa - 2, y + h / 2, C['teal_d'], 1.1, arrow='t')
            s.text((xq + wq + xa) / 2, y + h / 2 - 4, rl, size=6.2, fill=C['teal_d'], weight=600)
        if i < len(items) - 1:
            s.line(xq + wq / 2, y + h, xq + wq / 2, y + h + gap - 2, C['muted'], 1.1, arrow='a')
            s.text(xq + wq / 2 + 6, y + h + gap / 2 + 3, dl, size=6.2, fill=C['muted'], anchor='start', weight=600)
        y += h + gap
    return y


def grid2x2(s, x0, y0, w, h, xlab, ylab, xlo, xhi, ylo, yhi):
    s.rect(x0, y0, w, h, fill='none', stroke=C['line'], sw=0.9, rx=2)
    s.line(x0 + w / 2, y0, x0 + w / 2, y0 + h, C['line'], 0.8, dash='3 3')
    s.line(x0, y0 + h / 2, x0 + w, y0 + h / 2, C['line'], 0.8, dash='3 3')
    s.line(x0, y0 + h + 12, x0 + w, y0 + h + 12, C['muted'], 0.9, arrow='a')
    s.text(x0 + w / 2, y0 + h + 24, xlab, size=6.6, fill=C['muted'], weight=600)
    s.text(x0, y0 + h + 24, xlo, size=6.2, fill=C['muted'], anchor='start')
    s.text(x0 + w, y0 + h + 24, xhi, size=6.2, fill=C['muted'], anchor='end')
    s.line(x0 - 12, y0 + h, x0 - 12, y0, C['muted'], 0.9, arrow='a')
    s.raw(f'<text x="{x0 - 20}" y="{y0 + h / 2}" font-size="6.6" font-weight="600" fill="{C["muted"]}" '
          f'text-anchor="middle" transform="rotate(-90 {x0 - 20} {y0 + h / 2})" '
          f'font-family="Inter, system-ui, sans-serif">{ylab}</text>')
    for i, r in enumerate([ylo] if isinstance(ylo, str) else ylo):
        s.text(x0 - 16, y0 + h - 2 - 8 * (len([ylo] if isinstance(ylo, str) else ylo) - 1 - i), r, size=6.0, fill=C['muted'], anchor='end')
    for i, r in enumerate([yhi] if isinstance(yhi, str) else yhi):
        s.text(x0 - 16, y0 + 8 + 8 * i, r, size=6.0, fill=C['muted'], anchor='end')


# ---------------------------------------------------------------- 1.1 scope ladder
@fig('scope-ladder')
def _():
    s = Svg(600, 266, 'f11', 'Staircase of five engineering levels; each step owns a larger scope over a longer '
                             'horizon and is given a vaguer starting point')
    steps = [('Entry / junior', 'a well-defined task', 'days', 'given: the task and the approach', 'idle'),
             ('Mid-level', 'a feature end to end', 'weeks', 'given: the feature', 'idle'),
             ('Senior', "a project or a team's system", 'a quarter', 'given: a goal', 'run'),
             ('Staff', 'a problem across teams', 'a year', 'given: a problem area', 'work'),
             ('Principal', "an org's technical direction", 'several years', 'given: a business need', 'lock')]
    for i, (t, own, hor, giv, k) in enumerate(steps):
        x, y = 14 + i * 116, 168 - i * 36
        s.box(x, y, 108, 54, t, ['owns: ' + own, 'horizon: ' + hor], kind=k, size=6.0)
        s.text(x + 54, y + 66, giv, size=6.0, fill=C['muted'], italic=True)
    s.path('M 30 244 L 590 244', C['muted'], 0.9, arrow='a')
    s.text(310, 258, 'scope, ambiguity and time horizon grow together; output is increasingly measured through other people',
           size=6.4, fill=C['muted'], weight=600)
    s.text(14, 16, 'What each level is trusted to own without supervision', size=7, weight=700, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2.1 dual ladder
@fig('tracks')
def _():
    s = Svg(600, 268, 'f21', 'Dual career ladder: individual contributor levels on the left, management levels on the '
                             'right, tech lead and architect as roles in the middle')
    ic = ['Engineer (L3)', 'Engineer II (L4)', 'Senior engineer (L5)', 'Staff engineer (L6)',
          'Senior staff engineer (L7)', 'Principal engineer (L8+)']
    mg = {2: 'Engineering manager', 3: 'Senior engineering manager', 4: 'Director of engineering',
          5: 'Senior director / VP'}
    Y = lambda k: 214 - k * 36
    for k, t in enumerate(ic):
        s.box(14, Y(k), 190, 26, t, [], kind='run' if k >= 2 else 'idle', size=6.6)
    for k, t in mg.items():
        s.box(396, Y(k), 190, 26, t, [], kind='work', size=6.6)
    s.text(109, 16, 'Individual contributor track', size=7, weight=700)
    s.text(491, 16, 'Management track', size=7, weight=700)
    s.text(300, 16, 'Roles, not levels', size=7, weight=700, fill=C['muted'])
    s.box(232, Y(3), 136, Y(2) + 26 - Y(3), 'Tech lead', ['leads one team’s technical', 'work; held by a senior or', 'staff engineer'],
          kind='ok', size=6.0)
    s.box(232, Y(5), 136, Y(4) + 26 - Y(5), 'Architect', ['owns direction for an area;', 'usually staff or above;', 'title varies by company'],
          kind='lock', size=6.0)
    s.path(f'M 206 {Y(2) + 13} C 230 {Y(2) + 62}, 370 {Y(2) + 62}, 394 {Y(2) + 13}', C['amber_d'], 1.1, arrow='m')
    s.path(f'M 394 {Y(2) + 13} C 370 {Y(2) + 62}, 230 {Y(2) + 62}, 206 {Y(2) + 13}', C['amber_d'], 1.1, arrow='m')
    s.text(300, Y(1) + 20, 'switching tracks (often at senior', size=6.2, fill=C['amber_d'], weight=600)
    s.text(300, Y(1) + 29, 'or staff) is common, and reversible', size=6.2, fill=C['amber_d'], weight=600)
    s.text(300, Y(0) + 18, 'equivalence across tracks is rough', size=6.0, fill=C['muted'], italic=True)
    s.text(300, Y(0) + 27, 'and differs by company', size=6.0, fill=C['muted'], italic=True)
    s.text(300, 258, 'Level numbers as used at Google (L3–L8); Meta uses E3–E8 for the same steps, Amazon SDE I–III then '
                     'Principal, Microsoft numeric bands 59–67+.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.2 archetypes
@fig('archetypes')
def _():
    s = Svg(600, 262, 'f22', 'Two by two of the four staff-engineer archetypes by scope and by whether they stay '
                             'with one area or move between problems')
    x0, y0, w, h = 100, 14, 484, 210
    grid2x2(s, x0, y0, w, h, 'Scope', 'Focus', 'one team', 'many teams / the org',
            ['stays with', 'one area'], ['moves between', 'problems'])
    q = [(x0 + 10, y0 + h / 2 + 10, 'Tech lead', ['guides one team’s approach and execution;',
                                                    'scopes work, reviews designs, unblocks, codes some',
                                                    'risk: becomes the team’s bottleneck'], 'run'),
         (x0 + w / 2 + 10, y0 + h / 2 + 10, 'Architect', ['owns direction and quality of a critical area',
                                                            'across teams; reviews cross-team designs',
                                                            'risk: loses touch with the code and the cost'], 'lock'),
         (x0 + 10, y0 + 10, 'Solver', ['goes deep on one hard, high-stakes problem,',
                                       'fixes it, hands it over, moves to the next',
                                       'risk: nobody owns what is left behind'], 'work'),
         (x0 + w / 2 + 10, y0 + 10, 'Right hand', ['extends an executive’s attention; runs',
                                                   'org-wide initiatives, speaks for the leader',
                                                   'risk: authority borrowed, not earned'], 'ok')]
    for x, y, t, rows, k in q:
        s.box(x, y, w / 2 - 20, h / 2 - 20, t, rows, kind=k, size=6.3, align='start')
    return s.render()


# ---------------------------------------------------------------- 3.1 review cycle
@fig('review-cycle')
def _():
    s = Svg(600, 240, 'f31', 'Performance review cycle from self-review to outcome, with calibration across managers '
                             'and a separate promotion path judged by people outside the team')
    st = [('Self-review', ['impact with evidence;', 'links, numbers'], 'idle'),
          ('Peer feedback', ['3–6 peers chosen', 'with the manager'], 'idle'),
          ('Manager draft', ['rating proposed', 'against level guide'], 'run'),
          ('Calibration', ['managers compare', 'across teams'], 'wait'),
          ('Outcome', ['rating, pay,', 'promotion, plan'], 'ok')]
    for i, (t, r, k) in enumerate(st):
        x = 12 + i * 117
        s.box(x, 22, 104, 50, t, r, kind=k, size=6.2)
        if i:
            s.line(x - 13, 47, x - 1, 47, C['muted'], 1.0, arrow='a')
    s.text(12, 13, 'One cycle (typically once or twice a year)', size=7, weight=700, anchor='start')
    # calibration detail
    s.text(12, 100, 'Inside calibration: same scale, different teams', size=7, weight=700, anchor='start')
    xs = {'Meets': 120, 'Exceeds': 230, 'Strongly exceeds': 340}
    for lab, x in xs.items():
        s.line(x, 112, x, 196, C['line'], 0.8, dash='2 3')
        s.text(x, 208, lab, size=6.2, fill=C['muted'])
    for j, (m, dots) in enumerate([('Manager A', [(120, 0), (230, 0), (230, 1), (340, 0)]),
                                   ('Manager B', [(120, 0), (120, 1), (230, 0)]),
                                   ('Manager C', [(230, 0), (340, 0), (340, 1)])]):
        y = 124 + j * 28
        s.text(60, y + 3, m, size=6.4, anchor='end')
        s.line(70, y, 372, y, C['line'], 0.6)
        for x, o in dots:
            s.circle(x + o * 12 - 6, y, 4.2, fill=C['teal_bg'], stroke=C['teal_d'])
    s.path('M 346 180 C 330 196, 250 196, 234 182', C['red'], 1.0, arrow='r')
    s.text(290, 202, 'moved after comparison', size=6.0, fill=C['red'])
    s.text(200, 228, 'Ratings are compared against the level guide and against each other; a strong manager pitch cannot replace written evidence.',
           size=6.0, fill=C['muted'])
    # promotion path
    s.text(410, 100, 'Promotion path', size=7, weight=700, anchor='start')
    pr = [('Promotion case', 'evidence of next-level work', 'run'),
          ('Committee or calibration', 'people who do not know you', 'wait'),
          ('Decision and feedback', 'yes, or what is missing', 'ok')]
    for i, (t, r, k) in enumerate(pr):
        y = 108 + i * 36
        s.box(410, y, 176, 28, t, [r], kind=k, size=6.0)
        if i:
            s.line(498, y - 8, 498, y - 1, C['muted'], 1.0, arrow='a')
    return s.render()


# ---------------------------------------------------------------- 4.1 stakeholder map
@fig('stakeholders')
def _():
    s = Svg(600, 252, 'f41', 'Power and interest grid with the stakeholders of a media-platform migration placed '
                             'in four quadrants')
    x0, y0, w, h = 70, 14, 510, 196
    grid2x2(s, x0, y0, w, h, 'Interest: how much the change affects them', 'Power over the outcome',
            'low', 'high', 'low', 'high')
    for x, y, t in [(x0 + 8, y0 + 12, 'Keep satisfied'), (x0 + w / 2 + 8, y0 + 12, 'Manage closely'),
                    (x0 + 8, y0 + h / 2 + 14, 'Monitor'), (x0 + w / 2 + 8, y0 + h / 2 + 14, 'Keep informed')]:
        s.text(x, y, t, size=7, weight=700, anchor='start', fill=C['navy'] if 'navy' in C else C['ink'])

    def pill(cx, cy, t, kind):
        wd = len(t) * 3.4 + 14
        fill = {'hi': C['teal_bg'], 'mid': C['amber_bg'], 'lo': C['grey_bg']}[kind]
        st = {'hi': C['teal_d'], 'mid': C['amber_d'], 'lo': C['line']}[kind]
        s.rect(cx - wd / 2, cy - 8, wd, 15, fill=fill, stroke=st, sw=0.8, rx=7)
        s.text(cx, cy + 2.4, t, size=6.2)
    pill(470, 44, 'VP Engineering (sponsor)', 'hi')
    pill(420, 72, 'Product director, media', 'hi')
    pill(510, 92, 'ML tagging team', 'hi')
    pill(170, 46, 'Finance (cloud bill)', 'mid')
    pill(250, 76, 'Security review', 'mid')
    pill(440, 140, 'Mobile client teams', 'mid')
    pill(520, 168, 'Customer support', 'mid')
    pill(400, 188, 'SRE on-call rota', 'mid')
    pill(160, 150, 'Other backend teams', 'lo')
    pill(220, 186, 'Design system team', 'lo')
    return s.render()


# ---------------------------------------------------------------- 5.1 slipping launch
@fig('slip-tree')
def _():
    s = Svg(600, 276, 'f51', 'Decision flow for a slipping launch: check whether the date is fixed, then cut scope, '
                             'then add people only to separable work, and trade only reversible quality')
    items = [('Is the date truly fixed?', ['external event, contract, regulation,', 'or a public promise?'], 'no',
              'Move the date once, early', ['one new date with a confidence level,', 'not three small slips'], 'ok', 'yes'),
             ('Can scope be cut by user value?', ['what must work on day one for', 'the launch goal to be met?'], 'yes',
              'Cut or phase the scope', ['ship the core path; flags, dark launch,', 'staged rollout for the rest'], 'ok',
              'not enough'),
             ('Is the remaining work separable,', ['with months, not weeks, of runway?'], 'yes',
              'Add experienced people', ['only to separable work; ramp-up and', 'n(n−1)/2 talk paths cost time'], 'work',
              'no'),
             ('What quality can be traded?', ['which corners can be paid back later', 'without harming users?'], 'only',
              'Trade reversible quality only', ['manual operations, internal tools, polish;', 'never security, safety or data'],
              'bad', '')]
    flow(s, items, h=50, gap=16)
    return s.render()


# ---------------------------------------------------------------- 6.1 reversibility x impact
@fig('door-grid')
def _():
    s = Svg(600, 262, 'f61', 'Two by two of decisions by reversibility and impact, with how much process each '
                             'quadrant deserves')
    x0, y0, w, h = 70, 14, 510, 210
    grid2x2(s, x0, y0, w, h, 'Reversibility', 'Impact', 'easy to undo (two-way door)', 'hard to undo (one-way door)',
            'small', 'large')
    q = [(x0 + 10, y0 + h / 2 + 10, 'Decide now, alone', ['the person closest to the problem decides;',
                                                          'most decisions belong here; speed is the value'], 'ok'),
         (x0 + w / 2 + 10, y0 + h / 2 + 10, 'Decide locally, write it down', ['a short decision record so the next',
                                                                               'person knows why; ask one reviewer'], 'run'),
         (x0 + 10, y0 + 10, 'Decide fast, make undo cheap', ['feature flags, canaries, staged rollout;',
                                                             'announce what you decided and how to revert'], 'work'),
         (x0 + w / 2 + 10, y0 + 10, 'Slow down on purpose', ['RFC, prototype or spike, pre-mortem;',
                                                             'a named decider at the right level'], 'bad')]
    for x, y, t, rows, k in q:
        s.box(x, y, w / 2 - 20, h / 2 - 20, t, rows, kind=k, size=6.4, align='start')
    return s.render()


FIGS['voi-plot'] = dyn(600, 230, 'f62', 'Expected cost of deciding now versus running a spike first, as a function of '
                                        'the cost of reversing a wrong decision', 'voi-dyn')


# ---------------------------------------------------------------- 7.1 RFC lifecycle (stepper)
@fig('rfc-flow')
def _():
    s = Svg(600, 196, 'f71', 'Six stages of a technical proposal from problem statement to revisit trigger',
            svg_id='rfc-svg')
    s.raw('<style>#rfc-svg [data-step]:not(.on){opacity:0}</style>')
    st = ['Problem first', 'Options', 'Async review', 'Meeting', 'Decide, record', 'Revisit trigger']
    notes = [
        ['Write the problem, goals and non-goals before any solution, and agree on them in 1:1s with both camps.',
         'Disagreements about solutions are often disagreements about goals in disguise; settle those first.',
         'Output: a one-page problem statement both teams would sign.'],
        ['Draft two or three real options, including "do nothing", judged on the same criteria.',
         'State your recommendation and its weakest point yourself; reviewers trust a doc that names its own risks.',
         'Output: options table with cost, risk, reversibility and who carries the operational load.'],
        ['Circulate with a deadline (often one week) and named reviewers from every affected team.',
         'Answer each comment by changing the document, not by winning the comment thread.',
         'Output: a list of the questions that are still genuinely open.'],
        ['Meet only on the open questions, with the decider named in advance (DACI: driver, approver,',
         'contributors, informed). Time-boxed; the author shows what changed since the draft.',
         'Output: either a decision, or the one experiment that would settle the remaining question.'],
        ['The approver decides; dissent is recorded with its reasoning, not erased.',
         'An ADR links the RFC; "disagree and commit" means everyone executes the decision fully.',
         'Output: decision record, owners, first milestones.'],
        ['Write down what would make you reopen the decision: "if p99 latency exceeds 2 s or cost per minute',
         'exceeds the budget for two months, revisit". Reopen when the trigger fires, not when someone is unhappy.',
         'Output: a decision that can change for evidence, and only for evidence.']]
    for i, t in enumerate(st):
        x = 10 + i * 98
        s.box(x, 18, 88, 34, f'{i + 1} · {t}', [], kind='idle', size=6.6)
        if i:
            s.line(x - 9, 35, x - 1, 35, C['muted'], 1.0, arrow='a')
    for i, rows in enumerate(notes):
        x = 10 + i * 98
        s.g(step=str(i + 1))
        s.rect(x - 3, 15, 94, 40, fill='none', stroke=C['teal_d'], sw=1.8, rx=5)
        s.line(x + 44, 56, x + 44, 76, C['teal_d'], 1.1)
        s.rect(10, 78, 580, 108, fill=C['teal_bg'], stroke=C['teal_d'], sw=0.9, rx=5)
        s.text(22, 96, f'Stage {i + 1}: {st[i]}', size=7.2, weight=700, anchor='start')
        s.lines(22, 116, rows, size=6.6, lh=17, anchor='start')
        s.end()
    return s.render()


# ---------------------------------------------------------------- 8.1 delegation
@fig('delegation')
def _():
    s = Svg(600, 232, 'f81', 'Seven levels of delegation from tell to delegate, mapped to three leadership styles by '
                             'task-relevant maturity')
    lv = [('1 Tell', ['I decide,', 'I tell you']), ('2 Sell', ['I decide,', 'I explain why']),
          ('3 Consult', ['I ask you,', 'then I decide']), ('4 Agree', ['we decide', 'together']),
          ('5 Advise', ['I advise,', 'you decide']), ('6 Inquire', ['you decide,', 'I ask after']),
          ('7 Delegate', ['you decide,', 'I need not know'])]
    s.line(14, 18, 586, 18, C['teal_d'], 1.0, arrow='t')
    s.text(300, 13, 'more of the decision moves to the other person', size=6.4, fill=C['teal_d'], weight=600)
    for i, (t, r) in enumerate(lv):
        x = 12 + i * 82
        s.box(x, 26, 76, 46, t, r, kind='idle' if i < 2 else ('run' if i < 4 else 'ok'), size=6.2)
    br = [(12, 2, 'Directing', ['low maturity on this task:', 'clear steps, examples,', 'frequent short check-ins'], 'idle'),
          (176, 2, 'Coaching', ['some experience:', 'ask before you answer,', 'agree on the approach'], 'run'),
          (340, 3, 'Delegating', ['proven on this kind of task:', 'agree on the outcome, the', 'check-in points and the limits'], 'ok')]
    for x, n, t, rows, k in br:
        wd = n * 82 - 6
        s.path(f'M {x} 80 L {x} 86 L {x + wd} 86 L {x + wd} 80', C['muted'], 0.9)
        s.line(x + wd / 2, 86, x + wd / 2, 98, C['muted'], 0.9, arrow='a')
        s.box(x, 100, wd, 58, t, rows, kind=k, size=6.3)
    s.text(300, 182, 'Maturity is per task, not per person (Grove): a strong senior engineer is a beginner at their first',
           size=6.4, fill=C['muted'])
    s.text(300, 194, 'incident command or first customer negotiation, and needs directing there.', size=6.4, fill=C['muted'])
    s.text(300, 214, 'Say the level out loud when you hand something over: "this one is a 5: I will tell you what I think,',
           size=6.4, fill=C['ink'], italic=True)
    s.text(300, 226, 'and you decide."', size=6.4, fill=C['ink'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 8.2 radical candor
@fig('candor')
def _():
    s = Svg(600, 262, 'f82', 'Radical Candor two by two with example phrasing for the same piece of feedback in '
                             'each quadrant')
    x0, y0, w, h = 70, 14, 510, 210
    grid2x2(s, x0, y0, w, h, 'Challenge directly', 'Care personally', 'low', 'high', 'low', 'high')
    q = [(x0 + 10, y0 + 10, 'Ruinous empathy', ['"Looks good overall! Maybe think about', 'errors a bit at some point."',
                                                 'Kind now, costly tomorrow: the review fails.'], 'wait'),
         (x0 + w / 2 + 10, y0 + 10, 'Radical candor', ['"The doc doesn’t say what happens when a',
                                                       'transcode fails halfway. Reviewers will start there.',
                                                       'Want to walk the failure cases together today?"'], 'ok'),
         (x0 + 10, y0 + h / 2 + 10, 'Manipulative insincerity', ['"LGTM" in the review, then complaining',
                                                                 'about the design to others afterwards.',
                                                                 'Neither caring nor useful; destroys trust.'], 'idle'),
         (x0 + w / 2 + 10, y0 + h / 2 + 10, 'Obnoxious aggression', ['"Did you even think about failures?',
                                                                     'This isn’t ready." Clear, but it teaches',
                                                                     'the person to hide drafts from you.'], 'bad')]
    for x, y, t, rows, k in q:
        s.box(x, y, w / 2 - 20, h / 2 - 20, t, rows, kind=k, size=6.3, align='start')
    return s.render()


# ---------------------------------------------------------------- 8.3 struggling team member
@fig('struggle-tree')
def _():
    s = Svg(600, 300, 'f83', 'Diagnosis flow for a struggling team member: expectations, skill, context, then '
                             'motivation or personal circumstances')
    s.box(12, 8, 230, 34, 'Signals', ['missed estimates, quiet in reviews, PRs bounce'], kind='idle', size=6.4)
    s.line(127, 42, 127, 54, C['muted'], 1.1, arrow='a')
    items = [('Are expectations clear and written?', ['does the person know what good looks', 'like in the next month?'], 'no',
              'Write them down together', ['two or three concrete outcomes, a date,', 'how you will both know'], 'ok', 'yes'),
             ('Is it skill: does not know how?', ['codebase, domain, a technique,', 'estimating, asking for help'], 'yes',
              'Teach in smaller loops', ['pair, smaller slices, earlier reviews,', 'a mentor; check again in 2–3 weeks'], 'run',
              'no'),
             ('Is it context?', ['unclear project, on-call load, a', 'conflict, constant interruptions'], 'yes',
              'Fix the environment', ['protect focus time, clarify scope;', 'raise it with the manager'], 'work', 'no'),
             ('Is it motivation or personal?', ['fit with the work, career worry,', 'life outside work'], 'yes',
              'Private talk; manager owns it', ['listen first; support and, if needed,', 'the formal process are the manager’s'],
              'bad', '')]
    flow(s, items, y0=56, h=46, gap=14)
    s.text(588, 296, 'A senior IC can do the first three; the fourth belongs to the manager and HR.', size=6.2,
           fill=C['muted'], anchor='end', italic=True)
    return s.render()


# ---------------------------------------------------------------- 10.1 incident (stepper)
@fig('incident')
def _():
    s = Svg(600, 214, 'f101', 'Timeline of a two-hour production incident with roles: signals, incident commander, '
                              'operations lead, communications lead and stakeholders', svg_id='inc-svg')
    s.raw('<style>#inc-svg [data-step]:not(.on){opacity:0.18}</style>')
    tl = Timeline(s, ['Signals', 'Commander', 'Ops lead', 'Comms lead', 'Stakeholders'], x0=78, y0=16, lane_h=22,
                  gap=8, t0=0, t1=120, x1=590)
    tl.seg(0, 0, 46, 'upload errors 18 %', kind='bad', step='1 2 3')
    tl.seg(0, 46, 70, 'errors falling', kind='wait', step='3 4')
    tl.seg(0, 70, 120, 'normal; watching', kind='ok', step='5 6')
    tl.seg(1, 4, 14, 'declare', kind='work', step='1')
    tl.seg(1, 14, 100, 'coordinates; decides; does not debug', kind='run', step='2 3 4 5')
    tl.seg(1, 100, 120, 'hand-off', kind='ok', step='5 6')
    tl.seg(2, 14, 38, 'diagnose', kind='work', step='2 3')
    tl.seg(2, 38, 46, 'roll back', kind='bad', step='3')
    tl.seg(2, 46, 100, 'verify, find trigger', kind='run', step='3 4 5')
    for t in (18, 48, 78, 108):
        tl.seg(3, t, t + 6, '', kind='ok', step='4')
    tl.seg(3, 24, 46, 'every 30 min', kind='idle', step='4')
    tl.seg(4, 18, 120, 'status page, support, exec channel', kind='idle', step='4 5')
    tl.mark(0, 0, 'alert', color=C['red'])
    tl.mark(0, 46, 'rollback done', color=C['teal_d'], above=True)
    tl.axis([0, 15, 30, 45, 60, 75, 90, 105, 120], unit=' min')
    return s.render()


# ---------------------------------------------------------------- 11.1 team topologies
@fig('topologies')
def _():
    s = Svg(600, 222, 'f111', 'Team types for a media product organisation: stream-aligned teams use a platform as a '
                              'service, an enabling team facilitates, a complicated-subsystem team collaborates for a '
                              'limited time')
    names = ['Upload & capture', 'Feed', 'Editor', 'Sharing']
    for i, n in enumerate(names):
        x = 150 + i * 110
        s.box(x, 20, 100, 36, n, ['stream-aligned'], kind='run', size=6.4)
        s.line(x + 50, 56, x + 50, 128, C['teal_d'], 1.0, arrow='t')
    s.text(206, 98, 'X-as-a-Service', size=6.2, fill=C['teal_d'], weight=600, anchor='start')
    s.box(150, 130, 430, 38, 'Media platform', ['platform team: upload API, transcoding, storage tiers, CDN; a paved road with docs and SLOs'],
          kind='work', size=6.4)
    s.box(12, 20, 108, 50, 'Developer productivity', ['enabling team'], kind='ok', size=6.2)
    s.path('M 120 40 C 132 40, 138 38, 148 38', C['green_d'], 1.0, dash='3 2', arrow='g')
    s.text(66, 84, 'facilitating: teaches,', size=6.0, fill=C['green_d'])
    s.text(66, 93, 'then steps away', size=6.0, fill=C['green_d'])
    s.box(12, 130, 124, 38, 'Codec & ML tagging', ['complicated-subsystem'], kind='lock', size=6.2)
    s.path('M 110 130 C 120 100, 150 80, 160 57', C['violet'], 3.0)
    s.text(12, 186, 'Thick line: Codec & ML tagging collaborates with Upload & capture for one quarter (on-device encoding);',
           size=6.0, fill=C['violet'], anchor='start')
    s.text(12, 196, 'afterwards Upload consumes the result through the platform like everyone else.', size=6.0,
           fill=C['violet'], anchor='start')
    s.text(300, 214, 'Interaction modes (Team Topologies): collaboration is costly and time-boxed; X-as-a-Service is the default steady state.',
           size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 11.2 slipping SOP (stepper)
@fig('sop-deps')
def _():
    s = Svg(600, 246, 'f112', 'Dependency timeline of an automotive camera programme over 18 months: plan, the '
                              'slip of the SoC software drop, and the recovery plan', svg_id='sop-svg')
    s.raw('<style>#sop-svg [data-step]:not(.on){opacity:0}</style>')
    tl = Timeline(s, ['SoC vendor BSP', 'ISP tuning', 'Perception SW', 'Validation', 'Customer gates'], x0=92, y0=20,
                  lane_h=22, gap=14, t0=0, t1=18, x1=588)
    # plan
    tl.seg(0, 0, 5, 'BSP drop', kind='run', step='1')
    tl.seg(1, 5, 10, 'tuning on new BSP', kind='run', step='1')
    tl.seg(2, 2, 12, 'features, integration', kind='run', step='1')
    tl.seg(3, 10, 16, 'HIL + vehicle', kind='run', step='1')
    tl.seg(3, 16, 18, 'buffer', kind='idle', step='1')
    # slip
    tl.seg(0, 0, 5, 'BSP drop', kind='run', step='2')
    tl.seg(0, 5, 7.5, 'late 10 wk', kind='bad', step='2')
    tl.seg(1, 7.5, 12.5, 'tuning', kind='wait', step='2')
    tl.seg(2, 2, 12, 'features', kind='run', step='2')
    tl.seg(3, 12.5, 18, 'validation', kind='wait', step='2')
    tl.seg(3, 17.5, 18, '', kind='bad', step='2')
    # recovery
    tl.seg(0, 0, 5, 'BSP drop', kind='run', step='3')
    tl.seg(0, 5, 7.5, 'late', kind='bad', step='3')
    tl.seg(1, 5, 7.5, 'on old BSP', kind='work', step='3')
    tl.seg(1, 7.5, 10.5, 'delta tuning', kind='ok', step='3')
    tl.seg(2, 2, 12, 'features; scope cut to C-sample list', kind='ok', step='3')
    tl.seg(3, 9, 11, 'HIL early', kind='work', step='3')
    tl.seg(3, 11, 16.5, 'risk-ordered tests', kind='ok', step='3')
    tl.seg(3, 16.5, 18, 'buffer', kind='idle', step='3')
    for t, lab in [(8, 'C-sample'), (16, 'release'), (18, 'SOP')]:
        tl.mark(4, t, lab, color=C['navy'] if 'navy' in C else C['ink'], above=True)
    tl.axis(list(range(0, 19, 2)), unit=' mo')
    return s.render()


# ---------------------------------------------------------------- 13.1 build vs buy
def tco(years=6.0, n=61):
    """Illustrative cumulative cost in k$: build = 400 upfront + 120/yr; buy = 50 integration + 90/yr growing 25 %/yr."""
    out = []
    for i in range(n):
        t = years * i / (n - 1)
        build = 400 + 120 * t
        # integral of 90*1.25^u du from 0..t
        import math
        k = math.log(1.25)
        buy = 50 + 90 * (1.25 ** t - 1) / k
        out.append((t, build, buy))
    return out


@fig('build-buy')
def _():
    s = Svg(600, 262, 'f131', 'Build versus buy: a decision flow on the left and illustrative cumulative cost curves on '
                              'the right')
    items = [('Is it why customers choose you?', ['a differentiator, not plumbing'], 'yes',
              'Build and own it', ['your best people, long horizon'], 'run', 'no'),
             ('Does a product cover ~80 %?', ['of the real need, at your scale'], 'no',
              'Build small or adopt OSS', ['only the part you need'], 'work', 'yes'),
             ('Can you leave within a year?', ['data export, standard APIs, terms'], 'yes',
              'Buy', ['and keep it at the edge'], 'ok', 'no'),
             ('Buy with an exit plan', ['adapter, escrow, renewal caps'], '', '', [], 'ok', '')]
    flow(s, items, xq=8, wq=148, xa=186, wa=108, h=40, y0=10, gap=20, size=6.0)
    # chart
    X0, X1, Y0, Y1 = 342, 590, 220, 24
    vmax = 1200.0
    X = lambda t: X0 + (X1 - X0) * t / 6
    Y = lambda v: Y0 - (Y0 - Y1) * v / vmax
    s.line(X0, Y0, X1, Y0, C['muted'], 0.8)
    s.line(X0, Y0, X0, Y1, C['muted'], 0.8)
    for t in range(7):
        s.text(X(t), Y0 + 10, str(t), size=6.0, fill=C['muted'])
    for v in (0, 400, 800, 1200):
        s.text(X0 - 4, Y(v) + 2, f'{v}k', size=6.0, fill=C['muted'], anchor='end')
    s.text((X0 + X1) / 2, Y0 + 22, 'years after the decision (cumulative cost, illustrative $)', size=6.2,
           fill=C['muted'])
    pts = tco()
    s.path('M ' + ' L '.join(f'{X(t):.1f} {Y(b):.1f}' for t, b, _ in pts), C['navy'] if 'navy' in C else C['ink'], 1.5)
    s.path('M ' + ' L '.join(f'{X(t):.1f} {Y(u):.1f}' for t, _, u in pts), C['teal_d'], 1.5)
    cross = next(t for t, b, u in pts if u >= b)
    s.line(X(cross), Y0, X(cross), Y1 + 10, C['red'], 0.8, dash='3 2')
    s.text(X(cross) - 3, Y1 + 8, f'cross at ~{cross:.1f} years', size=6.0, fill=C['red'], anchor='end')
    s.text(X(0.15), Y(1110), 'build: 2 engineer-years', size=6.0, fill=C['navy'] if 'navy' in C else C['ink'], anchor='start')
    s.text(X(0.15), Y(1030), 'up front + 0.6 FTE to run', size=6.0, fill=C['navy'] if 'navy' in C else C['ink'], anchor='start')
    s.text(X(2.6), Y(170), 'buy: licence grows 25 %/yr with usage', size=6.0, fill=C['teal_d'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- 14.1 strategy
@fig('strategy')
def _():
    s = Svg(600, 214, 'f141', 'Strategy kernel of diagnosis, guiding policy and coherent actions, synthesised from '
                              'five recent design documents')
    k = [('Diagnosis', ['video minutes grow ~3× a year; four', 'teams each run their own transcoding;',
                        'cost per minute rising, incidents repeat'], 'wait'),
         ('Guiding policy', ['one media platform with a paved road;', 'product teams stop owning media', 'processing; cost visible per team'],
          'run'),
         ('Coherent actions', ['migrate four pipelines in three', 'quarters; no new bespoke pipelines;', 'per-team cost dashboard first'],
          'ok')]
    for i, (t, r, kd) in enumerate(k):
        x = 12 + i * 196
        s.box(x, 14, 184, 66, t, r, kind=kd, size=6.4)
        if i:
            s.line(x - 11, 47, x - 1, 47, C['muted'], 1.1, arrow='a')
    s.box(150, 104, 300, 30, 'Common threads', ['what keeps recurring across the docs is the diagnosis'], kind='idle',
          size=6.4)
    s.line(300, 104, 300, 82, C['muted'], 1.1, arrow='a')
    docs = ['Upload retries', 'GPU transcoding', 'Storage tiers', 'Tagging pipeline', 'Client caching']
    for i, d in enumerate(docs):
        x = 12 + i * 116
        s.box(x, 162, 108, 30, d, ['design doc'], kind='idle', size=6.2)
        s.line(x + 54, 162, 300 + (i - 2) * 40, 136, C['line'], 0.9, arrow='a')
    s.text(300, 208, 'Write the design docs, then synthesise the strategy from them (Larson); a strategy needs all three parts (Rumelt).',
           size=6.2, fill=C['muted'])
    return s.render()


FIGS['queue-plot'] = dyn(600, 230, 'f142', 'Average wait for a code review as a function of review requests per day, '
                                           'for one reviewer and for the chosen number of reviewers', 'q-dyn')

FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
