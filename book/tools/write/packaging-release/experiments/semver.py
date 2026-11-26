"""SemVer 2.0.0 precedence (spec section 11). Usage: python3 semver.py A B -> prints <, = or >."""
import re, sys
R = re.compile(r'^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$')
def key(v):
    m = R.match(v)
    if not m: return None
    major, minor, patch, pre = m.groups()
    ids = [] if pre is None else [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in pre.split('.')]
    # a version without pre-release ranks above any pre-release of the same core
    return (int(major), int(minor), int(patch), 1 if pre is None else 0, ids)
def cmp(a, b):
    ka, kb = key(a), key(b)
    if ka is None or kb is None: return 'invalid'
    if ka[:4] != kb[:4]: return '<' if ka[:4] < kb[:4] else '>'
    for x, y in zip(ka[4], kb[4]):
        if x != y: return '<' if x < y else '>'
    return '<' if len(ka[4]) < len(kb[4]) else '>' if len(ka[4]) > len(kb[4]) else '='
if __name__ == '__main__': print(cmp(sys.argv[1], sys.argv[2]))
