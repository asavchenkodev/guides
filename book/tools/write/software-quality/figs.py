"""Figures for ch/software-quality.html. Running example: the checkout service of an online shop."""
import math
from pathlib import Path
from svglib import Svg, C, KIND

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


# ---------------------------------------------------------------- 1.1 the delivery loop
@fig('loop')
def _():
    s = Svg(600, 214, 'f11', 'The life of one change: design, code, review, CI gates, merge, deploy, flag ramp, '
            'observation, incident and postmortem, with the typical feedback time of each stage')
    top = [('Design doc / RFC', ['agree on the problem', 'feedback: days'], 'idle'),
           ('Code + local tests', ['compiler, linters, unit tests', 'feedback: seconds'], 'run'),
           ('Pull request + review', ['design, correctness, tests', 'feedback: hours'], 'run'),
           ('CI quality gates', ['build, tests, analysis', 'feedback: minutes'], 'run'),
           ('Merge to trunk', ['one shared main line', 'always releasable'], 'ok')]
    bot = [('Deploy, flag off', ['build once, promote', 'canary pods first'], 'wait'),
           ('Flag ramp + canary', ['compare with baseline', 'feedback: min–hours'], 'wait'),
           ('Observe SLOs', ['SLIs, error budget', 'alerts in minutes'], 'wait'),
           ('Incident + postmortem', ['mitigate, then learn', 'feedback: weeks'], 'bad'),
           ('Action items', ['tests, gates, docs', 'feed the next change'], 'idle')]
    xs = [10, 130, 250, 370, 490]
    for i, (t, r, k) in enumerate(top):
        s.box(xs[i], 22, 100, 54, t, r, kind=k, size=6.3)
        if i < 4:
            s.line(xs[i] + 100, 49, xs[i + 1], 49, C['teal'], 1.2, arrow='t')
    for i, (t, r, k) in enumerate(bot):
        x = xs[4 - i]
        s.box(x, 122, 100, 54, t, r, kind=k, size=6.3)
        if i < 4:
            s.line(x, 149, xs[3 - i] + 100, 149, C['amber_d'], 1.2, arrow='a')
    s.line(540, 76, 540, 122, C['teal'], 1.2, arrow='t')
    s.line(60, 122, 60, 76, C['muted'], 1.2, arrow='m', dash='3 2')
    s.text(300, 12, 'before merge: cheap, fast, private feedback', size=6.4, fill=C['teal_d'], weight=600)
    s.text(300, 196, 'after merge: feedback from real traffic — slower, more expensive, sometimes public', size=6.4,
           fill=C['amber_d'], weight=600)
    s.text(66, 101, 'lessons flow back', size=6, anchor='start', fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 2.1 merge / rebase / squash
def commit(s, x, y, lab, kind='run', r=9):
    fill, stroke = {'run': (C['teal_bg'], C['teal_d']), 'wait': (C['amber_bg'], C['amber_d']),
                    'ok': (C['green_bg'], C['green_d']), 'idle': (C['grey_bg'], C['muted']),
                    'bad': (C['red_bg'], C['red'])}[kind]
    s.circle(x, y, r, fill, stroke, 1.1)
    s.text(x, y + 2.3, lab, size=6.4, weight=600)


def githist(mode):
    s = Svg(600, 128, 'f21' + mode, {'before': 'Two lines of work diverged: main has C, the feature branch has D and E',
                                      'merge': 'A merge commit M joins the two lines and keeps both parents',
                                      'rebase': 'Rebase replays D and E on top of C as new commits D-prime and E-prime',
                                      'squash': 'Squash merge adds one new commit S with the combined change of D and E'}[mode])
    ym, yf = 42, 92
    s.text(30, ym + 2, 'main', size=6.6, anchor='end', fill=C['muted'], weight=600)
    xs = [60, 120, 180]
    s.line(60, ym, 180, ym, C['muted'], 1.4)
    late = []
    if mode in ('before', 'merge'):
        s.text(30, yf + 2, 'feature', size=6.6, anchor='end', fill=C['muted'], weight=600)
        s.path(f'M120,{ym} C140,{yf} 150,{yf} 170,{yf} L230,{yf}', C['amber_d'], 1.4)
        late += [(170, yf, 'D', 'wait'), (230, yf, 'E', 'wait')]
        if mode == 'merge':
            s.line(180, ym, 290, ym, C['muted'], 1.4)
            s.path(f'M230,{yf} C260,{yf} 270,{ym} 290,{ym}', C['amber_d'], 1.4)
            late.append((290, ym, 'M', 'ok'))
            s.lines(330, 30, ['History shows what really happened: two parents,',
                              'the branch is visible. git log --first-parent main',
                              'reads like a list of merged pull requests.',
                              'Cost: a busy repo turns into a braided graph.'], size=6.4, anchor='start')
        else:
            s.lines(330, 30, ['Both lines started from B. main moved on (C)',
                              'while the feature was being written (D, E).',
                              'Three ways to bring D and E into main →',
                              'see the other tabs.'], size=6.4, anchor='start')
    elif mode == 'rebase':
        s.line(180, ym, 300, ym, C['muted'], 1.4)
        late += [(240, ym, "D'", 'wait'), (300, ym, "E'", 'wait')]
        s.text(270, ym + 26, 'new hashes: replayed on C', size=6.2, fill=C['amber_d'])
        s.lines(330, 30, ['A straight line; every commit is kept but rewritten,',
                          'so each one must still build and pass tests.',
                          'Never rebase commits others have pulled:',
                          'their copies keep the old D and E.'], size=6.4, anchor='start')
    else:
        s.line(180, ym, 240, ym, C['muted'], 1.4)
        late.append((240, ym, 'S', 'ok'))
        s.text(240, ym + 26, 'S = D + E, one commit per PR', size=6.2, fill=C['green_d'])
        s.lines(330, 30, ['One commit per pull request on main: easy to read,',
                          'revert and bisect. The PR keeps the review history;',
                          'the individual D and E disappear from main.',
                          'Common default on GitHub-style trunk workflows.'], size=6.4, anchor='start')
    for x, l in zip(xs, 'ABC'):
        commit(s, x, ym, l, 'idle')
    for c in late:
        commit(s, *c)
    return s.render()


for _m in ('before', 'merge', 'rebase', 'squash'):
    FIGS['git-' + _m] = githist(_m)


# ---------------------------------------------------------------- 2.2 branching models
@fig('br-gitflow')
def _():
    s = Svg(600, 178, 'f22a', 'GitFlow: long-lived main and develop branches, feature, release and hotfix branches')
    lanes = [('main', 22), ('hotfix', 46), ('release/1.4', 70), ('develop', 100), ('feature/a', 130), ('feature/b', 156)]
    for n, y in lanes:
        s.text(70, y + 2, n, size=6.4, anchor='end', fill=C['muted'], weight=600)
    s.line(80, 22, 580, 22, C['ink'], 1.3)
    s.line(80, 100, 580, 100, C['teal_d'], 1.3)
    # feature a: long branch
    s.path('M100,100 C110,130 115,130 125,130 L300,130 C310,130 315,100 325,100', C['amber_d'], 1.2)
    s.path('M180,100 C190,156 195,156 205,156 L420,156 C430,156 435,100 445,100', C['amber_d'], 1.2)
    for x in (140, 190, 240, 285):
        commit(s, x, 130, '', 'wait', 4)
    for x in (230, 300, 360, 405):
        commit(s, x, 156, '', 'wait', 4)
    commit(s, 325, 100, '', 'ok', 5)
    commit(s, 445, 100, '', 'ok', 5)
    # release branch
    s.path('M340,100 C350,70 355,70 365,70 L470,70 C480,70 485,22 495,22', C['violet'], 1.2)
    s.path('M470,70 C480,70 485,100 495,100', C['violet'], 1.2, dash='3 2')
    for x in (390, 430):
        commit(s, x, 70, '', 'idle', 4)
    commit(s, 495, 22, 'v1.4', 'ok', 11)
    # hotfix
    s.path('M150,22 C160,46 165,46 175,46 L200,46 C210,46 215,22 225,22', C['red'], 1.2)
    commit(s, 188, 46, '', 'bad', 4)
    commit(s, 100, 22, 'v1.3', 'ok', 11)
    commit(s, 225, 22, '1.3.1', 'ok', 11)
    s.text(300, 118, 'feature branches live for weeks', size=6.2, fill=C['amber_d'])
    s.text(420, 60, 'stabilise on release branch', size=6.2, fill=C['violet'])
    s.text(540, 172, 'integration happens late and in big steps', size=6.2, fill=C['red'], anchor='end', italic=True)
    return s.render()


@fig('br-trunk')
def _():
    s = Svg(600, 178, 'f22b', 'Trunk-based development: short branches merge into main several times a day; '
            'a release branch is cut from main and receives fixes by cherry-pick')
    s.text(70, 62, 'main', size=6.6, anchor='end', fill=C['muted'], weight=600)
    s.text(70, 132, 'release/1.4', size=6.4, anchor='end', fill=C['muted'], weight=600)
    s.line(80, 60, 585, 60, C['teal_d'], 1.4)
    starts = [90, 125, 160, 200, 240, 280, 330, 370, 410, 450, 495, 535]
    for i, x in enumerate(starts):
        up = i % 2 == 0
        y = 34 if up else 86
        s.path(f'M{x},60 C{x+5},{y} {x+8},{y} {x+14},{y} C{x+20},{y} {x+23},60 {x+28},60',
               C['amber_d'], 1.0)
        commit(s, x + 28, 60, '', 'run', 3.6)
    s.text(105, 24, 'branch lives hours, ≤ 1–2 days', size=6.2, anchor='start', fill=C['amber_d'])
    # release cut
    s.path('M300,60 C310,130 315,130 325,130 L585,130', C['violet'], 1.3)
    commit(s, 345, 130, 'v1.4.0', 'ok', 14)
    # fix on main first, then cherry-pick
    commit(s, 438, 60, 'fix', 'bad', 9)
    s.path('M438,69 C440,100 455,112 470,122', C['red'], 1.0, arrow='r', dash='3 2')
    s.text(452, 100, 'cherry-pick', size=6.2, anchor='start', fill=C['red'])
    commit(s, 480, 130, 'v1.4.1', 'ok', 14)
    s.text(300, 152, 'cut from a green main; only fixes enter, always via main first', size=6.2, fill=C['violet'])
    s.text(300, 170, 'features that are not finished are merged but hidden behind flags', size=6.2,
           fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 4.1 test pyramid
@fig('pyramid')
def _():
    s = Svg(600, 196, 'f41', 'The test pyramid: many small unit tests, fewer integration tests, few end-to-end tests, '
            'with their speed, cost and what a failure tells you')
    levels = [('End-to-end / large', 'browser → all services', 'bad'),
              ('Integration / medium', 'service + real DB, contracts', 'wait'),
              ('Unit / small', 'one function or class, in memory', 'run')]
    top, h, cx, half_top, half_bot = 18, 52, 140, 22, 125
    for i, (t, sub, k) in enumerate(levels):
        y0, y1 = top + i * h, top + (i + 1) * h
        w0 = half_top + (half_bot - half_top) * i / 3
        w1 = half_top + (half_bot - half_top) * (i + 1) / 3
        fill, stroke = KIND[k][0], KIND[k][1]
        s.path(f'M{cx-w0},{y0} L{cx+w0},{y0} L{cx+w1},{y1} L{cx-w1},{y1} Z', stroke, 0.9, fill=fill)
        s.text(cx, y0 + 24, t, size=6.6, weight=600)
        s.text(cx, y0 + 35, sub, size=6, fill=C['muted'])
    cols = [(300, 'share of tests'), (370, 'run time'), (440, 'flakiness'), (530, 'a failure tells you')]
    for x, t in cols:
        s.text(x, 12, t, size=6.2, weight=600, fill=C['muted'])
    rows = [('~10 %', 'minutes', 'high', 'something, somewhere'),
            ('~20 %', 'seconds', 'medium', 'which interaction broke'),
            ('~70 %', 'milliseconds', 'low', 'which function, which line')]
    for i, r in enumerate(rows):
        y = top + i * h + 30
        for (x, _), v in zip(cols, r):
            s.text(x, y, v, size=6.4)
        s.line(255, top + (i + 1) * h, 590, top + (i + 1) * h, C['line'], 0.6, dash='2 2')
    s.line(14, 168, 14, 26, C['muted'], 1.0, arrow='m')
    s.text(20, 30, 'more realistic', size=6, anchor='start', fill=C['muted'])
    s.text(20, 180, 'faster, cheaper, more precise', size=6, anchor='start', fill=C['muted'])
    s.text(420, 190, 'Property-based tests and fuzzing are input generators, mostly at unit size, not extra levels.',
           size=6, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 4.2 contract testing
@fig('contract')
def _():
    s = Svg(600, 150, 'f42', 'Consumer-driven contract testing: the consumer test produces a contract, '
            'the provider verifies it in its own pipeline, and a deploy check compares versions')
    s.box(10, 20, 120, 52, 'Checkout (consumer)', ['unit test against a', 'mock payment API'], kind='run', size=6.3)
    s.box(170, 20, 110, 52, 'Contract file', ['request → expected', 'response, per interaction'], kind='idle', size=6.3)
    s.box(320, 20, 110, 52, 'Contract broker', ['stores versions:', 'who expects what'], kind='idle', size=6.3)
    s.box(470, 20, 120, 52, 'Payment (provider)', ['replays requests on', 'the real service'], kind='wait', size=6.3)
    s.line(130, 46, 170, 46, C['teal'], 1.2, arrow='t')
    s.line(280, 46, 320, 46, C['teal'], 1.2, arrow='t')
    s.line(430, 46, 470, 46, C['amber_d'], 1.2, arrow='a')
    for x, n in ((150, '1'), (300, '2'), (450, '3')):
        s.circle(x, 34, 6, C['paper'], C['ink'], 0.8)
        s.text(x, 36.3, n, size=6.2, weight=600)
    s.path('M530,72 C530,110 380,112 375,80', C['green_d'], 1.1, arrow='g')
    s.circle(480, 104, 6, C['paper'], C['ink'], 0.8)
    s.text(480, 106.3, '4', size=6.2, weight=600)
    s.text(470, 122, 'verification result', size=6.2, fill=C['green_d'])
    s.box(160, 96, 160, 40, 'can-i-deploy?', ['is this version compatible with', 'what runs in production?'],
          kind='ok', size=6.2)
    s.line(320, 116, 345, 90, C['green_d'], 1.0, start_arrow=True, arrow='g')
    s.circle(140, 116, 6, C['paper'], C['ink'], 0.8)
    s.text(140, 118.3, '5', size=6.2, weight=600)
    s.text(300, 146, 'each side tests alone, in seconds; no shared test environment is needed', size=6.2,
           fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 4.3 coverage-guided fuzzing (stepper)
@fig('fuzz')
def _():
    s = Svg(600, 176, 'f43', 'Coverage-guided fuzzing loop: pick an input from the corpus, mutate it, run the '
            'instrumented target, keep inputs that reach new code, save crashing inputs', svg_id='fuzz-svg')
    s.raw('<style>#fuzz-svg [data-step]:not(.on){opacity:0}</style>')
    s.box(10, 50, 100, 58, 'Corpus', ['inputs that each', 'reached new code'], kind='idle', size=6.3)
    s.box(150, 50, 100, 58, 'Mutate', ['flip bits, insert,', 'splice, use CMP values'], kind='run', size=6.3)
    s.box(290, 50, 120, 58, 'Target + sanitizers', ['url_decode(data, n)', 'coverage counters'], kind='run', size=6.3)
    s.box(460, 20, 130, 46, 'New edge covered?', ['yes → keep the input'], kind='ok', size=6.3)
    s.box(460, 92, 130, 46, 'Crash or ASan report?', ['yes → save reproducer'], kind='bad', size=6.3)
    s.line(110, 79, 150, 79, C['teal'], 1.2, arrow='t')
    s.line(250, 79, 290, 79, C['teal'], 1.2, arrow='t')
    s.line(410, 70, 460, 45, C['green_d'], 1.1, arrow='g')
    s.line(410, 90, 460, 113, C['red'], 1.1, arrow='r')
    s.path('M525,20 C525,4 60,4 60,50', C['green_d'], 1.1, arrow='g', dash='3 2')
    s.g(step='1')
    s.rect(6, 46, 248, 66, 'none', C['teal_d'], 1.6, rx=6)
    s.text(130, 132, 'pick "+;" from the corpus, mutate → "+%a;"', size=6.6, fill=C['teal_d'], weight=600, mono=True)
    s.end()
    s.g(step='2')
    s.rect(286, 46, 128, 66, 'none', C['teal_d'], 1.6, rx=6)
    s.text(350, 132, 'about 10⁴–10⁶ runs per second, in process', size=6.6, fill=C['teal_d'], weight=600)
    s.end()
    s.g(step='3')
    s.rect(456, 16, 138, 54, 'none', C['green_d'], 1.6, rx=6)
    s.text(300, 132, 'first run through the % branch → "+%a;" joins the corpus', size=6.6, fill=C['green_d'],
           weight=600)
    s.end()
    s.g(step='4')
    s.rect(456, 88, 138, 54, 'none', C['red'], 1.6, rx=6)
    s.lines(300, 152, ['a later mutant, "%!", reads one byte past the end:', 'heap-buffer-overflow, READ of size 1, fuzz_decode.c:18'],
            size=6.4, fill=C['red'], weight=600, mono=True)
    s.end()
    return s.render()


# ---------------------------------------------------------------- 5.2 mutation interactive
FIGS['mut-plot'] = dyn(600, 196, 'f52', 'Source of shipping_fee with line coverage on the left and eight mutants '
                       'on the right, coloured by whether the selected tests kill them', 'mt-dyn')


# ---------------------------------------------------------------- 6.1 expand / migrate / contract
@fig('expand')
def _():
    from svglib import Timeline
    s = Svg(600, 196, 'f61', 'Expand, migrate, contract: replacing price_euros (float) by price_cents (integer) '
            'in five independently deployable steps')
    lanes = ['Schema', 'Writes', 'Reads', 'Backfill job', 'Releases']
    tl = Timeline(s, lanes, x0=78, y0=30, lane_h=20, gap=7, t0=0, t1=10, x1=590)
    tl.seg(0, 0, 1, 'old', kind='idle')
    tl.seg(0, 1, 8.5, 'both columns (new one nullable)', kind='wait')
    tl.seg(0, 8.5, 10, 'new only', kind='ok')
    tl.seg(1, 0, 2, 'old', kind='idle')
    tl.seg(1, 2, 7, 'dual write: old + new', kind='wait')
    tl.seg(1, 7, 10, 'new only', kind='ok')
    tl.seg(2, 0, 5, 'read old', kind='idle')
    tl.seg(2, 5, 10, 'read new (behind a flag)', kind='ok')
    tl.seg(3, 3, 4.6, 'copy + verify', kind='run')
    for t, l in ((1, 'migr. 1'), (2, 'deploy A'), (5, 'flag flip'), (7, 'deploy B'), (8.5, 'migr. 2')):
        tl.mark(4, t, l, color=C['ink'], above=False)
    for a, b, l, col in ((0.9, 4.7, 'EXPAND', C['amber_d']), (4.7, 7, 'MIGRATE', C['teal_d']),
                         (7, 10, 'CONTRACT', C['green_d'])):
        s.line(tl.x(a) + 2, 18, tl.x(b) - 2, 18, col, 1.6)
        s.text((tl.x(a) + tl.x(b)) / 2, 13, l, size=6.4, weight=700, fill=col)
    s.text(300, 190, 'every step is backward compatible with the one before it, so each can be rolled back alone',
           size=6.3, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 8.1 C4 tabs
def person(s, x, y, name, sub):
    s.circle(x, y, 7, C['navy_bg'], C['ink'], 0.9)
    s.rect(x - 30, y + 8, 60, 28, C['navy_bg'], C['ink'], 0.9, rx=8)
    s.text(x, y + 20, name, size=6.4, weight=600)
    s.text(x, y + 30, sub, size=5.8, fill=C['muted'])


def lab_line(s, x1, y1, x2, y2, lab, dx=0, dy=-3, col=None, **kw):
    s.line(x1, y1, x2, y2, col or C['muted'], 1.0, arrow='m', **kw)
    s.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, lab, size=5.9, fill=C['muted'])


@fig('c4-context')
def _():
    s = Svg(600, 186, 'f81a', 'C4 system context: shopper and support agent use the checkout system, which uses '
            'the payment provider, warehouse system and email service')
    person(s, 70, 30, 'Shopper', '[person]')
    person(s, 70, 120, 'Support agent', '[person]')
    s.box(220, 62, 150, 58, 'Checkout system', ['[software system in scope]', 'cart, pricing, orders, payment'],
          kind='run', size=6.3)
    s.box(450, 14, 140, 44, 'Payment provider', ['[external system]', 'cards, wallets'], kind='idle', size=6.2)
    s.box(450, 72, 140, 44, 'Warehouse system', ['[external system]', 'picks and ships'], kind='idle', size=6.2)
    s.box(450, 130, 140, 44, 'Email service', ['[external system]', 'order mails'], kind='idle', size=6.2)
    lab_line(s, 100, 50, 220, 80, 'places orders [HTTPS]', dy=-6)
    lab_line(s, 100, 138, 220, 105, 'refunds, looks up orders', dy=12)
    lab_line(s, 370, 74, 450, 36, 'authorises payments', dx=-6, dy=-4)
    lab_line(s, 370, 92, 450, 94, 'sends paid orders', dy=-3)
    lab_line(s, 370, 110, 450, 150, 'asks to send', dy=12)
    s.text(300, 182, 'one box per system; people and external systems around it; no technology inside', size=6.2,
           fill=C['muted'], italic=True)
    return s.render()


@fig('c4-container')
def _():
    s = Svg(600, 200, 'f81b', 'C4 container view of the checkout system: web and mobile apps, API gateway, '
            'checkout and pricing services, order database and event bus')
    s.rect(110, 8, 340, 184, 'none', C['teal_d'], 1.0, rx=8, extra='stroke-dasharray="5 3"')
    s.text(118, 20, 'Checkout system [boundary]', size=6.2, anchor='start', fill=C['teal_d'], weight=600)
    person(s, 50, 30, 'Shopper', '[person]')
    s.box(125, 30, 95, 40, 'Web app', ['[React SPA]'], kind='run', size=6.2)
    s.box(125, 84, 95, 40, 'API gateway', ['[Envoy] auth, limits'], kind='run', size=6.2)
    s.box(245, 84, 95, 40, 'Checkout service', ['[Go] orders, payment'], kind='run', size=6.2)
    s.box(355, 30, 85, 40, 'Pricing service', ['[Kotlin] quotes'], kind='run', size=6.2)
    s.box(245, 144, 95, 40, 'Order database', ['[PostgreSQL]'], kind='wait', size=6.2)
    s.box(355, 144, 85, 40, 'Event bus', ['[Kafka] OrderPaid'], kind='wait', size=6.2)
    s.box(480, 70, 110, 40, 'Payment provider', ['[external]'], kind='idle', size=6.2)
    s.box(480, 144, 110, 40, 'Warehouse system', ['[external]'], kind='idle', size=6.2)
    lab_line(s, 80, 48, 125, 50, '', dy=-3)
    lab_line(s, 172, 70, 172, 84, '', dy=0)
    s.text(176, 79, 'JSON/HTTPS', size=5.8, anchor='start', fill=C['muted'])
    lab_line(s, 220, 104, 245, 104, '')
    lab_line(s, 320, 84, 360, 70, 'gRPC', dx=-12, dy=-1)
    lab_line(s, 292, 124, 292, 144, '')
    s.text(296, 138, 'SQL', size=5.8, anchor='start', fill=C['muted'])
    lab_line(s, 340, 118, 375, 144, '')
    s.text(362, 128, 'publishes', size=5.8, anchor='start', fill=C['muted'])
    lab_line(s, 340, 96, 480, 90, 'HTTPS, idempotency key', dx=-14, dy=10)
    lab_line(s, 440, 164, 480, 164, 'consumes', dx=8, dy=10)
    return s.render()


@fig('c4-deploy')
def _():
    s = Svg(600, 186, 'f81c', 'Deployment view: one cloud region with two availability zones, checkout pods spread '
            'over both, a primary database in one zone and its replica in the other')
    s.rect(10, 10, 580, 168, 'none', C['muted'], 1.0, rx=8)
    s.text(18, 22, 'Cloud region eu-west-1', size=6.4, anchor='start', weight=600, fill=C['muted'])
    s.box(24, 34, 100, 132, 'CDN + load balancer', ['static web app', 'TLS termination', 'spreads traffic', 'over zones'],
          kind='idle', size=6.2)
    for i, (az, db, kind) in enumerate((('Zone a', 'Postgres primary', 'wait'), ('Zone b', 'Postgres replica', 'idle'))):
        x = 150 + i * 220
        s.rect(x, 30, 200, 140, 'none', C['line'], 1.0, rx=6, extra='stroke-dasharray="4 3"')
        s.text(x + 8, 42, az, size=6.2, anchor='start', fill=C['muted'], weight=600)
        s.box(x + 10, 50, 85, 50, 'Kubernetes node', ['checkout × 2', 'pricing × 1', 'gateway × 1'], kind='run', size=6)
        s.box(x + 105, 50, 85, 50, 'Kubernetes node', ['checkout × 1', 'pricing × 2', 'gateway × 1'], kind='run', size=6)
        s.box(x + 10, 112, 85, 46, db, ['managed service'], kind=kind, size=6)
        s.box(x + 105, 112, 85, 46, 'Kafka broker', ['3 brokers total'], kind='idle', size=6)
    s.line(325, 135, 370, 135, C['amber_d'], 1.1, arrow='a', dash='3 2')
    s.text(347, 129, 'sync', size=5.8, fill=C['amber_d'])
    s.line(124, 100, 150, 100, C['muted'], 1.0, arrow='m')
    return s.render()


# ---------------------------------------------------------------- 8.2 sequence diagrams
def lifelines(s, xs, names, y0, y1):
    for x, n in zip(xs, names):
        s.rect(x - 38, y0, 76, 18, C['navy_bg'], C['ink'], 0.9, rx=3)
        s.text(x, y0 + 12, n, size=6.3, weight=600)
        s.line(x, y0 + 18, x, y1, C['line'], 0.9, dash='3 2')


def msg(s, x1, x2, y, lab, ret=False, col=None, size=6):
    col = col or (C['muted'] if ret else C['ink'])
    s.line(x1, y, x2, y, col, 1.0, arrow='m' if ret else 'k', dash='3 2' if ret else None)
    s.text((x1 + x2) / 2, y - 3, lab, size=size, fill=col)


@fig('seq-bad')
def _():
    s = Svg(600, 196, 'f82a', 'A confusing sequence diagram: vague participant names, unlabelled data, '
            'no replies, no error path and mixed levels of detail')
    xs = [70, 200, 330, 460]
    lifelines(s, xs, ['Frontend', 'Backend', 'Service', 'DB'], 10, 186)
    msg(s, 70, 200, 46, 'request')
    msg(s, 200, 460, 64, 'get data')
    msg(s, 460, 330, 82, 'data')
    msg(s, 330, 200, 100, 'process()')
    msg(s, 200, 330, 118, 'call')
    msg(s, 200, 460, 136, 'for i in items: SELECT * FROM price WHERE id=?', size=5.8)
    msg(s, 200, 70, 158, 'OK')
    s.text(560, 60, '?', size=12, fill=C['red'], weight=700)
    s.lines(520, 90, ['Who calls whom?', 'What is "data"?', 'Where is payment?', 'What if it fails?'], size=6.2,
            fill=C['red'], anchor='start')
    return s.render()


@fig('seq-good')
def _():
    s = Svg(600, 238, 'f82b', 'A clear sequence diagram of placing an order: numbered messages with payloads, '
            'replies, an idempotency key and an alt fragment for a declined payment')
    xs = [55, 170, 290, 410, 530]
    lifelines(s, xs, ['Client', 'Checkout', 'Pricing', 'Order DB', 'Payment prov.'], 6, 230)
    for x, a, b in ((170, 38, 212), (290, 50, 70), (410, 82, 98), (530, 112, 136), (410, 146, 160)):
        s.rect(x - 3, a, 6, b - a, C['teal_bg'], C['teal_d'], 0.7, rx=1)
    msg(s, 55, 167, 40, '1 POST /orders (cart, Idempotency-Key)')
    msg(s, 173, 287, 54, '2 Quote(cart)')
    msg(s, 287, 173, 68, 'quote: 84.97 EUR', ret=True)
    msg(s, 173, 407, 86, '3 INSERT order PENDING')
    msg(s, 173, 527, 116, '4 Authorize(84.97, key)')
    msg(s, 527, 173, 134, 'authorized', ret=True)
    msg(s, 173, 407, 152, '5 UPDATE order PAID')
    msg(s, 167, 55, 170, '6 201 Created', ret=True)
    s.rect(24, 180, 536, 46, 'none', C['red'], 0.9, rx=2)
    s.rect(24, 180, 26, 11, C['red_bg'], C['red'], 0.9, rx=1)
    s.text(37, 188.5, 'alt', size=6, weight=700, fill=C['red'])
    s.text(56, 189, '[payment declined at step 4]', size=6, anchor='start', fill=C['red'])
    msg(s, 173, 407, 204, '5′ UPDATE order FAILED', col=C['red'])
    msg(s, 167, 55, 220, '6′ 402 Payment Required', ret=True, col=C['red'])
    return s.render()


# ---------------------------------------------------------------- 8.3 order state machine
@fig('state')
def _():
    s = Svg(600, 206, 'f83', 'State machine of an order: Created, PaymentPending, Paid, Shipped, Delivered, '
            'with PaymentFailed, Cancelled and Refunded, transitions labelled event [guard] / action')
    def st(x, y, w, name, kind='run'):
        s.box(x, y, w, 26, name, [], kind=kind, size=6.6, rx=12)
    s.circle(18, 53, 5, C['ink'], C['ink'])
    s.line(23, 53, 40, 53, C['ink'], 1.0, arrow='k')
    st(40, 40, 70, 'Created')
    st(150, 40, 96, 'PaymentPending')
    st(290, 40, 64, 'Paid')
    st(400, 40, 70, 'Shipped')
    st(510, 40, 76, 'Delivered', 'ok')
    st(150, 130, 96, 'PaymentFailed', 'bad')
    st(290, 130, 70, 'Cancelled', 'idle')
    st(510, 130, 76, 'Refunded', 'idle')
    def tr(x1, y1, x2, y2, lab, dx=0, dy=-4, anchor='middle'):
        s.line(x1, y1, x2, y2, C['ink'], 1.0, arrow='k')
        s.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, lab, size=5.8, anchor=anchor)
    tr(110, 53, 150, 53, 'submit')
    tr(246, 53, 290, 53, 'authorized', dy=-4)
    s.text(268, 72, '/ publish OrderPaid', size=5.6, fill=C['muted'])
    tr(354, 53, 400, 53, 'picked up')
    tr(470, 53, 510, 53, 'delivered')
    tr(186, 66, 186, 130, 'declined', dx=-4, dy=0, anchor='end')
    tr(210, 130, 210, 66, 'retry [attempts < 3]', dx=4, dy=0, anchor='start')
    tr(322, 66, 322, 130, 'cancel [not shipped]', dx=4, dy=-8, anchor='start')
    s.text(326, 104, '/ refund', size=5.6, anchor='start', fill=C['muted'])
    tr(246, 143, 290, 143, 'give up', dy=-4)
    tr(548, 66, 548, 130, 'return received', dx=4, dy=-4, anchor='start')
    s.text(552, 104, '/ refund', size=5.6, anchor='start', fill=C['muted'])
    s.path('M75,66 L75,178 L325,178 L325,156', C['ink'], 0.9, arrow='k')
    s.text(200, 174, 'cancel', size=5.8)
    s.text(300, 200, 'every arrow is event [guard] / action; a missing arrow means "this event is rejected in this state"',
           size=6.2, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 8.4 data-flow diagram
@fig('dfd')
def _():
    s = Svg(600, 200, 'f84', 'Data-flow diagram of checkout with trust boundaries: card data flows from the '
            'browser straight to the payment provider; checkout only sees a token')
    def ext(x, y, w, name):
        s.rect(x, y, w, 30, C['grey_bg'], C['ink'], 1.0, rx=0)
        s.text(x + w / 2, y + 18, name, size=6.6, weight=600)
    def proc(cx, cy, name, sub):
        s.circle(cx, cy, 30, C['teal_bg'], C['teal_d'], 1.1)
        s.text(cx, cy - 1, name, size=6.4, weight=600)
        s.text(cx, cy + 9, sub, size=5.8, fill=C['muted'])
    def store(x, y, w, name):
        s.line(x, y, x + w, y, C['ink'], 1.0)
        s.line(x, y + 22, x + w, y + 22, C['ink'], 1.0)
        s.text(x + w / 2, y + 14.5, name, size=6.4, weight=600)
    ext(10, 80, 80, 'Shopper browser')
    proc(260, 95, 'Checkout API', 'P1')
    proc(390, 165, 'Pricing', 'P2')
    store(200, 160, 100, 'Orders DB')
    ext(500, 80, 90, 'Payment provider')
    for x, lab in ((140, 'internet'), (460, 'third party')):
        s.line(x, 8, x, 196, C['red'], 1.2, dash='6 3')
        s.text(x + 4, 196, 'trust boundary · ' + lab, size=5.8, anchor='start', fill=C['red'])
    def fl(d, lab, lx, ly, col=None, anchor='middle', **kw):
        s.path(d, col or C['ink'], 1.0, arrow='r' if col == C['red'] else 'k', **kw)
        s.text(lx, ly, lab, size=5.9, anchor=anchor, fill=col or C['ink'])
    fl('M90,89 L230,89', 'cart, address, payment token', 160, 85)
    fl('M230,103 L90,103', 'order id, status', 160, 113)
    fl('M70,80 C150,-10 440,-10 530,80', 'card number → provider directly (hosted field)', 300, 22, C['red'])
    fl('M545,80 C470,30 160,30 85,80', 'token for this card', 300, 46, C['red'], dash='3 2')
    fl('M290,89 L500,89', 'authorise(token, amount)', 395, 85)
    fl('M500,103 L290,103', 'authorised / declined', 395, 113)
    fl('M252,125 L252,160', 'order rows', 248, 146, anchor='end')
    s.line(282, 116, 362, 152, C['ink'], 1.0, arrow='k', start_arrow=True)
    s.text(330, 128, 'cart lines / prices', size=5.9, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 10.1 delivery pipeline
@fig('pipeline')
def _():
    s = Svg(600, 170, 'f101', 'Continuous delivery: one artifact is built once and promoted through stages; '
            'separately, a feature flag decides who sees the new behaviour')
    s.text(8, 24, 'DEPLOY', size=6.6, anchor='start', weight=700, fill=C['teal_d'])
    s.text(8, 34, '(code)', size=6, anchor='start', fill=C['muted'])
    st = [('Merge', ['PR passed gates'], 'ok'), ('Build once', ['image sha256:9f…', 'signed, SBOM'], 'run'),
          ('Staging', ['smoke + contract', 'tests'], 'run'), ('Canary 5 %', ['auto-compare with', 'baseline, 30 min'], 'wait'),
          ('Rollout', ['25 → 50 → 100 %', 'per zone'], 'wait')]
    xs = [55, 160, 265, 370, 480]
    for i, (t, r, k) in enumerate(st):
        s.box(xs[i], 10, 92, 46, t, r, kind=k, size=6.2)
        if i < 4:
            s.line(xs[i] + 92, 33, xs[i + 1], 33, C['teal'], 1.1, arrow='t')
    s.path('M416,56 C416,74 260,74 260,58', C['red'], 1.0, arrow='r', dash='3 2')
    s.text(338, 80, 'bad metrics → automatic rollback', size=6, fill=C['red'])
    s.text(8, 112, 'RELEASE', size=6.6, anchor='start', weight=700, fill=C['amber_d'])
    s.text(8, 122, '(flag)', size=6, anchor='start', fill=C['muted'])
    fl = [('off', 'code is live but dark', 'idle'), ('employees', 'dogfooding', 'wait'), ('1 % → 10 %', 'watch SLOs', 'wait'),
          ('50 % → 100 %', 'experiment readout', 'wait'), ('flag removed', 'cleanup PR', 'ok')]
    for i, (t, r, k) in enumerate(fl):
        s.box(xs[i], 98, 92, 40, t, [r], kind=k, size=6.2)
        if i < 4:
            s.line(xs[i] + 92, 118, xs[i + 1], 118, C['amber_d'], 1.1, arrow='a')
    s.text(300, 160, 'deploy is a technical event, several per day; release is a product decision, reversible in seconds',
           size=6.3, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 10.3 canary interactive
FIGS['canary-plot'] = dyn(600, 214, 'f103', 'Two plots against canary size: time until the canary analysis detects '
                          'a regression, and the number of extra failed requests users see before rollback', 'cn-dyn')


# ---------------------------------------------------------------- 11.2 error-budget burn
@fig('burn')
def _():
    s = Svg(600, 206, 'f112', 'Remaining error budget over time for burn rates 0.5, 1, 6 and 14.4 on a logarithmic '
            'time axis, with the points where the recommended alerts fire')
    x0, x1, y0, y1 = 70, 470, 18, 168
    tmin, tmax = 0.5, 720.0
    X = lambda h: x0 + (x1 - x0) * (math.log10(h) - math.log10(tmin)) / (math.log10(tmax) - math.log10(tmin))
    Y = lambda f: y1 - (y1 - y0) * f
    s.line(x0, y1, x1, y1, C['ink'], 0.9)
    s.line(x0, y0, x0, y1, C['ink'], 0.9)
    for f in (0, .25, .5, .75, 1):
        s.line(x0, Y(f), x1, Y(f), C['line'], 0.5, dash='2 2')
        s.text(x0 - 4, Y(f) + 2, f'{int(f*100)} %', size=6, anchor='end', fill=C['muted'])
    for h, l in ((1, '1 h'), (6, '6 h'), (24, '1 d'), (72, '3 d'), (240, '10 d'), (720, '30 d')):
        s.line(X(h), y1, X(h), y1 + 3, C['ink'], 0.8)
        s.text(X(h), y1 + 11, l, size=6, fill=C['muted'])
    s.text((x0 + x1) / 2, y1 + 24, 'time since the problem started (log scale)', size=6.2, fill=C['muted'])
    s.text(x0 - 30, y0 - 8, 'budget left', size=6.2, fill=C['muted'], anchor='start')
    lines = [(14.4, C['red'], '14.4×'), (6, C['amber_d'], '6×'), (1, C['teal_d'], '1×'), (0.5, C['green_d'], '0.5×')]
    for b, col, lab in lines:
        pts, h = [], tmin
        while h <= tmax * 1.0001:
            f = max(0.0, 1 - b * h / 720)
            pts.append(f'{X(h):.1f},{Y(f):.1f}')
            if f == 0:
                break
            h *= 1.06
        s.raw(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="1.5"/>')
        hl, dx, dy, an = {14.4: (20, 3, -5, 'start'), 6: (60, 3, -5, 'start'), 1: (500, 5, 2, 'start'),
                          0.5: (720, -3, -6, 'end')}[b]
        s.text(X(hl) + dx, Y(1 - b * hl / 720) + dy, lab, size=6.4, weight=700, fill=col, anchor=an)
    for b, h, col, lab in ((14.4, 1, C['red'], 'page: 2 % used in 1 h'), (6, 6, C['amber_d'], 'page: 5 % in 6 h'),
                           (1, 72, C['teal_d'], 'ticket: 10 % in 3 d')):
        f = 1 - b * h / 720
        s.circle(X(h), Y(f), 3.2, col, col)
    s.lines(482, 30, ['Alert when the budget', 'burns fast, not when one', 'request fails.', '',
                      'SLO 99.9 % over 30 days', '= 43.2 min of full outage', '',
                      'Burn rate 14.4 empties the', 'budget in 50 hours;', '6 in 5 days; 1 in 30 days.'],
            size=6.2, anchor='start', fill=C['ink'])
    s.lines(482, 168, ['● page: 2 % in 1 h', '● page: 5 % in 6 h', '● ticket: 10 % in 3 d'], size=6, anchor='start',
            fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 12.1 incident timeline
@fig('incident')
def _():
    from svglib import Timeline
    s = Svg(600, 216, 'f121', 'Timeline of the promo-code incident from 14:00 to 14:45: flag ramp, pricing latency, '
            'checkout errors and retries, the page, the incident commander and the flag being switched off')
    lanes = ['Promo flag', 'Pricing p99', 'Checkout 5xx', 'Client retries', 'People']
    tl = Timeline(s, lanes, x0=82, y0=22, lane_h=20, gap=7, t0=0, t1=45, x1=590)
    tl.seg(0, 0, 2, '10 %', kind='wait')
    tl.seg(0, 2, 21, '50 %', kind='bad')
    tl.seg(0, 21, 45, 'off', kind='idle')
    tl.seg(1, 0, 4, 'normal', kind='ok')
    tl.seg(1, 4, 24, '180 ms → 2.4 s', kind='bad')
    tl.seg(1, 24, 45, 'normal', kind='ok')
    tl.seg(2, 7, 24, 'up to 20 % of requests', kind='bad')
    tl.seg(2, 24, 45, 'baseline', kind='ok')
    tl.seg(3, 9, 31, '3× traffic, no backoff', kind='wait')
    tl.seg(4, 13, 16, 'paged', kind='run', size=6)
    tl.seg(4, 16, 45, 'incident commander + ops + comms', kind='run')
    for t, l, col in ((13, 'fast-burn page 14:13', C['red']), (21, 'flag off 14:21', C['green_d'])):
        s.line(tl.x(t), 14, tl.x(t), tl.bottom(), col, 0.9, dash='3 2')
        s.text(tl.x(t), 10, l, size=6.2, weight=600, fill=col)
    tl.axis([0, 5, 10, 15, 20, 25, 30, 35, 40, 45], fmt=lambda t: f'14:{int(t):02d}')
    yb = tl.bottom() + 30
    for a, b, l, col in ((2, 13, 'time to detect 11 min', C['red']), (13, 21, 'mitigate 8 min', C['amber_d']),
                         (21, 31, 'recover 10 min', C['green_d'])):
        s.line(tl.x(a) + 1, yb, tl.x(b) - 1, yb, col, 1.6)
        s.text((tl.x(a) + tl.x(b)) / 2, yb + 10, l, size=6.2, weight=600, fill=col)
    return s.render()


# ---------------------------------------------------------------- 12.2 Swiss cheese
@fig('cheese')
def _():
    s = Svg(600, 176, 'f122', 'Swiss cheese view of the incident: five layers of defence, each with a hole, '
            'lined up so that the change reached shoppers')
    layers = [('Code review', 'per-item pricing call', 'not seen as N+1'),
              ('Tests', 'no large-cart case;', 'no load test'),
              ('Canary analysis', 'small carts at 10 %:', 'latency within noise'),
              ('Ramp policy', 'manual jump', '10 % → 50 %'),
              ('Resilience', 'retries without backoff;', 'no load shedding')]
    for i, (t, a, b) in enumerate(layers):
        x = 70 + i * 100
        s.path(f'M{x},20 L{x+40},10 L{x+40},130 L{x},140 Z', C['amber_d'], 1.0, fill=C['amber_bg'])
        hy = 62 + (i % 2) * 6
        s.raw(f'<ellipse cx="{x+20}" cy="{hy+8}" rx="9" ry="12" fill="#ffffff" stroke="{C["amber_d"]}" stroke-width="0.8"/>')
        s.text(x + 20, 152, t, size=6.4, weight=600)
        s.text(x + 20, 162, a, size=5.8, fill=C['muted'])
        s.text(x + 20, 171, b, size=5.8, fill=C['muted'])
    s.line(20, 72, 586, 72, C['red'], 1.6, arrow='r')
    s.text(24, 66, 'change', size=6.2, anchor='start', fill=C['red'], weight=600)
    s.text(586, 66, 'shoppers', size=6.2, anchor='end', fill=C['red'], weight=600)
    return s.render()


# ---------------------------------------------------------------- 13.2 CI quality gates
@fig('gates')
def _():
    s = Svg(600, 196, 'f132', 'CI quality gates: fast blocking checks before merge, a merge queue, and slower '
            'checks after merge that report or block the release')
    s.text(8, 14, 'BEFORE MERGE (blocking, target < 10–15 min)', size=6.4, anchor='start', weight=700, fill=C['teal_d'])
    pre = [('Format + lint', ['~30 s', 'autofix'], 'run'), ('Build + unit', ['~4 min', 'cached'], 'run'),
           ('Static analysis', ['diff only', 'new findings'], 'run'), ('Integration', ['+ contracts', '~6 min'], 'run'),
           ('Coverage', ['changed lines', '≥ 80 %'], 'run'), ('Review', ['1 approval', 'CODEOWNERS'], 'ok')]
    for i, (t, r, k) in enumerate(pre):
        x = 8 + i * 98
        s.box(x, 22, 88, 42, t, r, kind=k, size=6.2)
        if i < 5:
            s.line(x + 88, 43, x + 98, 43, C['teal'], 1.0, arrow='t')
    s.box(190, 82, 220, 34, 'Merge queue', ['re-tests the PR on top of the latest main'], kind='ok', size=6.2)
    s.line(300, 64, 300, 82, C['teal'], 1.1, arrow='t')
    s.line(300, 116, 300, 134, C['amber_d'], 1.1, arrow='a')
    s.text(8, 130, 'AFTER MERGE (on main, nightly or per release)', size=6.4, anchor='start', weight=700,
           fill=C['amber_d'])
    post = [('Sanitizer builds', ['ASan, TSan, UBSan'], 'wait'), ('Fuzzing', ['continuous, corpus kept'], 'wait'),
            ('Mutation on diff', ['surfaced in review'], 'wait'), ('End-to-end', ['few, critical paths'], 'wait'),
            ('Perf benchmarks', ['vs last release'], 'wait'), ('Release gate', ['SLOs, error budget'], 'ok')]
    for i, (t, r, k) in enumerate(post):
        x = 8 + i * 98
        s.box(x, 140, 88, 38, t, r, kind=k, size=6.2)
    s.text(300, 192, 'a gate blocks only on what is new, reliable and actionable; everything else reports and trends',
           size=6.2, fill=C['muted'], italic=True)
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
