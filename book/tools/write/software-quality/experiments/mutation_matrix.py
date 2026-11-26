# Line coverage vs mutation score for six candidate tests (Section 5.4, Figure 5.2).
# Run: python3 mutation_matrix.py  -> prints the kill matrix used in interactive.js
import ast, json, sys
SRC = '''def shipping_fee(subtotal, country, express):
    if subtotal >= 5000:
        fee = 0
    elif country == "DE":
        fee = 499
    else:
        fee = 999
    if express:
        fee += 1000
    return fee
'''
# (line, original text, mutated text, label)
MUTANTS = [
    (2, 'subtotal >= 5000', 'subtotal > 5000', '>= becomes >'),
    (2, 'subtotal >= 5000', 'subtotal >= 50000', '5000 becomes 50000'),
    (3, 'fee = 0', 'fee = 1', '0 becomes 1'),
    (4, 'country == "DE"', 'country != "DE"', '== becomes !='),
    (5, 'fee = 499', 'fee = 0', '499 becomes 0'),
    (7, 'fee = 999', 'fee = 0', '999 becomes 0'),
    (8, 'if express:', 'if not express:', 'condition negated'),
    (9, 'fee += 1000', 'fee -= 1000', '+= becomes -='),
]
TESTS = {   # name: (description, list of (args, expected or None for "no assertion"))
    'smoke':    ('calls three paths, asserts nothing', [((6000, 'FR', True), None), ((1000, 'DE', False), None), ((1000, 'FR', False), None)]),
    'de_small': ('small order to DE costs 4.99', [((1000, 'DE', False), 499)]),
    'free':     ('large order ships free', [((6000, 'FR', False), 0)]),
    'boundary': ('exactly 50.00 ships free', [((5000, 'FR', False), 0)]),
    'express':  ('express adds 10.00', [((1000, 'FR', True), 1999)]),
    'fr_small': ('small order to FR costs 9.99', [((1000, 'FR', False), 999)]),
}
def load(src):
    ns = {}; exec(compile(src, 'fee.py', 'exec'), ns); return ns['shipping_fee']
def lines_run(fn, calls):
    hit = set()
    def tr(frame, ev, arg):
        if frame.f_code is fn.__code__ and ev == 'line': hit.add(frame.f_lineno)
        return tr
    sys.settrace(tr)
    for args, _ in calls: fn(*args)
    sys.settrace(None); return hit
def passes(fn, calls):
    return all(exp is None or fn(*args) == exp for args, exp in calls)
orig = load(SRC)
assert all(passes(orig, c) for _, c in TESTS.values())
src_lines = SRC.splitlines()
out = {'lines': src_lines, 'executable': [2, 3, 4, 5, 7, 8, 9, 10], 'mutants': [], 'tests': {}}
for ln, a, b, lab in MUTANTS:
    s = src_lines[:]; assert a in s[ln - 1]; s[ln - 1] = s[ln - 1].replace(a, b)
    out['mutants'].append({'line': ln, 'label': lab, 'fn': load('\n'.join(s) + '\n')})
for name, (desc, calls) in TESTS.items():
    killed = [i for i, m in enumerate(out['mutants']) if not passes(m['fn'], calls)]
    out['tests'][name] = {'desc': desc, 'lines': sorted(lines_run(orig, calls)), 'kills': killed}
for m in out['mutants']: del m['fn']
print(json.dumps(out, indent=None))
allk = set(); alll = set()
for t in out['tests'].values(): allk |= set(t['kills']); alll |= set(t['lines'])
print('all tests: line coverage', len(alll), '/', len(out['executable']), ' mutants killed', len(allk), '/', len(MUTANTS))
sm = out['tests']['smoke']; print('smoke only: lines', len(sm['lines']), 'killed', len(sm['kills']))
