"""Figures for chapter 12 (Level 4 law in Germany and the EU) of ch/standards-regulations.html.
Inserted via make_inserts.py into tools/restructure/standards-regulations/insert/."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from svglib import Svg, C  # noqa: E402

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


@fig('l4-layers')
def _():
    s = Svg(600, 244, 'fl41', 'Four conditions for lawful driverless operation in Germany: a permitted vehicle, an approved '
            'operating area, people with defined duties, and data, insurance and liability; federal and state authorities')
    s.text(300, 14, 'Driverless operation on a public road in Germany is lawful only if all four are in place (§ 1e (1) StVG)',
           size=7, weight=600)
    cols = [
        (12, 'The vehicle', 'run', ['Is this vehicle type safe', 'without a driver?'],
         ['National: KBA operating permit', '(§ 4 AFGBV), ≤ 250 per type/year', 'or EU type approval of the ADS', '(EU) 2022/1426, accepted since', '1 Jul 2026; then registration'],
         'Kraftfahrt-Bundesamt (federal)'),
        (159, 'The place', 'work', ['Where exactly may it', 'drive on its own?'],
         ['Operating area proposed by the', 'keeper as a digital map, approved', 'by the Land authority (§§ 7–9', 'AFGBV); Autobahn GmbH on', 'motorways; municipality heard'],
         'Land authority (state)'),
        (306, 'The people', 'ok', ['Who answers for it', 'while it drives?'],
         ['Keeper: maintenance, daily', 'check, 90-day inspection', 'Technical supervision: a named', 'person who releases manoeuvres', 'and can deactivate (§ 1f StVG)'],
         'Keeper appoints; Land checks'),
        (453, 'The record', 'wait', ['What is stored and', 'who pays if it goes wrong?'],
         ['13 data items stored on events', '(§ 1g StVG); keeper strict liability', 'with doubled caps (§ 12 StVG);', 'compulsory insurance incl. the', 'technical supervision (PflVG)'],
         'KBA and Land may request data'),
    ]
    for x, title, kind, q, rows, who in cols:
        s.box(x, 26, 135, 30, title, [], kind=kind, size=7.4)
        s.lines(x + 67.5, 67, q, size=6.3, fill=C['muted'], italic=True)
        s.rect(x, 84, 135, 70, fill=C['paper'], stroke=C['line'])
        s.lines(x + 7, 96, rows, size=6.2, anchor='start')
        s.text(x + 67.5, 168, who, size=6.1, fill=C['navy'] if 'navy' in C else C['ink'], weight=600)
        s.line(x + 67.5, 174, x + 67.5, 190, C['teal'], 1.1, arrow='t')
    s.box(12, 192, 576, 26, 'Lawful driverless operation in the approved area', [], kind='ok', size=7.4)
    s.text(300, 234, 'Vehicle law decides whether a vehicle may exist; traffic law decides where and under whose responsibility '
           'it may drive.', size=6.2, fill=C['muted'])
    return s.render()


@fig('l4-timeline')
def _():
    s = Svg(600, 236, 'fl42', 'Timeline 2017 to 2027 of German and EU/UN law for automated and driverless vehicles')
    x0, x1, y0, y1 = 70, 580, 2017.0, 2027.5
    X = lambda t: x0 + (t - y0) / (y1 - y0) * (x1 - x0)
    lanes = {'de': 62, 'eu': 152}
    s.text(10, lanes['de'] + 3, 'Germany', size=7, weight=600, anchor='start')
    s.text(10, lanes['eu'] + 3, 'EU and UN', size=7, weight=600, anchor='start')
    for k, y in lanes.items():
        s.line(x0, y, x1, y, C['line'], 1.4)
    s.line(x0, 199, x1, 199, C['line'], 0.8)
    for yr in range(2017, 2028):
        s.line(X(yr), 196, X(yr), 202, C['line'], 0.8)
        s.text(X(yr), 211, str(yr), size=6.2, fill=C['muted'])
    de = [  # (time, rows, above, dy)
        (2017.47, ['Jun 2017: §§ 1a–1c StVG', 'Level 3 allowed'], True, 0),
        (2021.57, ['Jul 2021: §§ 1d–1l StVG', 'Level 4 in operating areas'], True, 0),
        (2022.5, ['Jul 2022: AFGBV', 'procedure and tech. annex'], False, 0),
        (2025.92, ['Dec 2025: StVFernLV', 'remote driving, until 2030'], True, 0),
        (2026.5, ['Jul 2026: EU ADS approval', 'accepted in § 1e (1)'], False, 0),
    ]
    eu = [
        (2021.05, ['Jan 2021: UN R157', 'first Level 3 rules'], True, 0),
        (2022.53, ['Jul 2022: Vienna', 'Convention Art. 34bis'], True, 0),
        (2022.7, ['Sep 2022: (EU) 2022/1426', 'ADS type approval'], False, 0),
        (2026.18, ['Mar 2026: (EU) 2026/481', 'valet parking unlimited'], True, 0),
        (2026.48, ['Jun 2026: WP.29 adopts', 'UN ADS regulation + GTR'], False, 0),
    ]
    for lane, items in (('de', de), ('eu', eu)):
        y = lanes[lane]
        for t, rows, above, _ in items:
            col = C['teal'] if lane == 'de' else C['amber']
            s.circle(X(t), y, 3.2, fill=col, stroke=col)
            if above:
                s.line(X(t), y - 4, X(t), y - 14, col, 0.8)
                s.lines(X(t), y - 26, rows, size=6.1)
            else:
                s.line(X(t), y + 4, X(t), y + 14, col, 0.8)
                s.lines(X(t), y + 23, rows, size=6.1)
    s.text(300, 228, 'Dates are entry into force (Germany, EU acts) or adoption (UN). The UN ADS regulation was notified on '
           '30 Jul 2026 and applies once six months pass without enough objections.', size=6, fill=C['muted'])
    return s.render()


@fig('l4-loop')
def _():
    sid = 'l4loop'
    s = Svg(600, 250, 'fl43', 'Stepper: a driverless truck blocked by a parked van; minimal-risk condition, manoeuvre request, '
            'release by the technical supervision, check by the vehicle, and data record', svg_id=sid)
    s.raw(f'<style>#{sid} [data-step]:not(.on){{opacity:0}}</style>')
    # road scene
    s.rect(20, 30, 560, 70, fill=C['grey_bg'], stroke=C['line'], rx=2)
    s.line(20, 65, 580, 65, C['paper'], 1.6)
    s.text(300, 24, 'Two-lane road, solid centre line', size=6.3, fill=C['muted'])
    s.rect(190, 70, 46, 22, fill=C['amber_bg'], stroke=C['amber'], rx=2)
    s.text(213, 84, 'parked van', size=6)
    s.rect(70, 70, 70, 22, fill=C['teal_bg'], stroke=C['teal'], rx=2)
    s.text(105, 84, 'L4 truck', size=6.4, weight=600)
    s.g(step='1 2 3 4 5')
    s.text(105, 108, 'stopped, hazard lights on', size=6, fill=C['red'])
    s.end()
    s.g(step='3 4 5')
    s.path('M140 81 C 160 81, 165 50, 190 50 L 240 50 C 262 50, 266 81, 290 81', C['teal'], 1.3, arrow='t', dash='4 2')
    s.text(214, 44, 'released: pass at walking pace over the line', size=6, fill=C['teal_d'])
    s.end()
    # actors
    s.box(20, 132, 140, 62, 'Vehicle (ADS)', ['detects, plans, checks,', 'executes; never drives', 'on a bare command'], kind='run', size=6.3)
    s.box(440, 132, 140, 62, 'Technical supervision', ['a person in a control room;', 'assesses and releases,', 'does not steer'], kind='ok', size=6.3)
    s.box(230, 206, 140, 36, 'Event record (§ 1g StVG)', ['position, time, release, status'], kind='wait', size=6.2)
    s.g(step='1')
    s.end()
    s.g(step='2')
    s.line(160, 150, 440, 150, C['teal'], 1.2, arrow='t')
    s.text(300, 145, 'request + proposed manoeuvres + camera views (No. 4, 9)', size=6.1)
    s.end()
    s.g(step='3')
    s.line(440, 172, 160, 172, C['green'], 1.2, arrow='g')
    s.text(300, 167, 'release of one manoeuvre (§ 1f (2) No. 1)', size=6.1)
    s.end()
    s.g(step='4')
    s.rect(24, 196, 132, 16, fill=C['paper'], stroke=C['teal'], rx=3)
    s.text(90, 207, 'oncoming lane free? pedestrians?', size=6, fill=C['teal_d'])
    s.end()
    s.g(step='5')
    s.line(90, 194, 230, 222, C['muted'], 0.9, arrow='a')
    s.line(510, 194, 370, 222, C['muted'], 0.9, arrow='a')
    s.end()
    return s.render()


@fig('l4-path')
def _():
    s = Svg(600, 234, 'fl44', 'Approval path in Germany: testing permit, vehicle permission (national or EU), operating area '
            'approval, registration, operation under surveillance')
    y = 40
    steps = [
        (10, 'Test on public roads', 'work', ['KBA testing permit', '§ 1i StVG, § 16 AFGBV', '≤ 4 years, + 2 at a time', 'on-site supervisor']),
        (128, 'Vehicle permission', 'run', ['national: KBA, § 4', 'AFGBV, ≤ 250/type/yr', 'EU: (EU) 2022/1426,', '≤ 1500/type/yr*']),
        (246, 'Operating area', 'ok', ['keeper applies to the', 'Land authority with a', 'digital map, staff', 'proofs (§§ 7–9 AFGBV)']),
        (364, 'Registration', 'idle', ['registration office;', 'insurance including', 'the technical', 'supervision']),
        (482, 'Operation', 'wait', ['daily extended check,', '90-day inspection,', 'event data, market', 'surveillance (§ 5)']),
    ]
    for i, (x, t, kind, rows) in enumerate(steps):
        s.box(x, y, 108, 82, t, rows, kind=kind, size=6.2, tsize=7)
        if i < len(steps) - 1:
            s.line(x + 108, y + 41, x + 128, y + 41, C['teal'], 1.2, arrow='t')
    s.text(64, y + 100, 'keeper of test vehicle applies', size=6.1, fill=C['muted'])
    s.text(182, y + 100, 'manufacturer applies', size=6.1, fill=C['muted'])
    s.text(300, y + 100, 'keeper (operator) applies', size=6.1, fill=C['muted'])
    s.text(418, y + 100, 'keeper', size=6.1, fill=C['muted'])
    s.text(536, y + 100, 'keeper + supervision', size=6.1, fill=C['muted'])
    s.rect(10, 156, 580, 54, fill=C['paper'], stroke=C['line'])
    s.lines(20, 170, [
        'What the KBA checks for the vehicle: declaration of conformity with Annex 1, operating manual, functional safety concept,',
        'IT security concept (with the BSI), functional description, test-scenario catalogue; KBA picks scenarios, real-road tests',
        'plus simulation and track. What the Land checks for the area: the vehicle can do the driving task there, the infrastructure',
        'fits, no significant added risk, supervision and staff meet §§ 13–14 AFGBV; it may first forbid passengers or freight.'],
        size=6.2, anchor='start')
    s.text(300, 226, '* EU small-series limit (Art. 41 (EU) 2018/858); automated valet parking may be approved without a limit since (EU) 2026/481.',
           size=6, fill=C['muted'])
    return s.render()


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


FIGS['l4-staff'] = dyn(600, 200, 'fl45', 'Mean waiting time for a technical supervisor against fleet size, for the chosen number '
                       'of supervisors and one more or one fewer', 'l4-dyn')
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
