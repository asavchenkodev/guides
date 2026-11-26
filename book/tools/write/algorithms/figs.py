from pathlib import Path
from svglib import Svg, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


FILL = {'': '#ffffff', 'g': C['grey_bg'], 't': C['teal_bg'], 'a': C['amber_bg'], 'r': C['red_bg'],
        'G': C['green_bg'], 'v': C['violet_bg'], 'n': C['navy_bg']}
EDGE = {'': C['line'], 'g': C['line'], 't': C['teal'], 'a': C['amber'], 'r': C['red'], 'G': C['green'],
        'v': C['violet'], 'n': C['ink']}


def cell(s, x, y, w, h, txt, k='', size=6.8, mono=True, sw=0.8):
    s.rect(x, y, w, h, fill=FILL[k], stroke=EDGE[k], sw=sw, rx=1.5)
    if txt != '':
        s.text(x + w / 2, y + h / 2 + size * 0.36, str(txt), size=size, mono=mono)


def arr(s, x, y, vals, w=24, h=18, kinds=None, idx=False, size=6.8):
    kinds = kinds or {}
    for i, v in enumerate(vals):
        cell(s, x + i * w, y, w, h, v, kinds.get(i, ''), size=size)
        if idx:
            s.text(x + i * w + w / 2, y - 3, str(i), size=5.8, fill=C['muted'])


def node(s, x, y, label, k='', r=10, size=7):
    s.circle(x, y, r, fill=FILL[k], stroke=EDGE[k] if k else C['ink'], sw=0.9)
    s.text(x, y + size * 0.36, str(label), size=size, mono=True)


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


# ---------------------------------------------------------------- chapter 1
FIGS['growth'] = dyn(600, 200, 'f11', 'Bar chart of running time for seven complexity classes at a chosen input size n, on a log time axis', 'gr-dyn')


@fig('amortized')
def _():
    s = Svg(600, 190, 'f12', 'Cost of each push_back into a doubling vector: most pushes cost one write, pushes that hit capacity also copy all existing elements')
    x0, y0, bw = 50, 150, 12
    cap, size = 0, 0
    costs, caps = [], []
    for i in range(1, 34):
        moved = 0
        if size == cap:
            moved = size
            cap = max(1, cap * 2)
        size += 1
        costs.append((1, moved))
        caps.append(cap)
    sc = 3.6
    for i, (w, m) in enumerate(costs):
        x = x0 + i * bw
        s.rect(x + 2, y0 - w * sc, bw - 4, w * sc, fill=C['teal_bg'], stroke=C['teal'], sw=0.6, rx=0.5)
        if m:
            s.rect(x + 2, y0 - (w + m) * sc, bw - 4, m * sc, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=0.5)
            s.text(x + bw / 2, y0 - (w + m) * sc - 3, f'+{m}', size=5.8, fill=C['amber_d'])
        if (i + 1) in (1, 8, 16, 24, 32, 33):
            s.text(x + bw / 2, y0 + 10, str(i + 1), size=5.8, fill=C['muted'])
    s.line(x0, y0, x0 + 33 * bw, y0, C['line'], 0.8)
    s.text(x0 + 16.5 * bw, y0 + 22, 'push number (vector starts empty, capacity doubles when full)', size=6.2, fill=C['muted'])
    s.box(x0 + 33 * bw + 12, 28, 600 - (x0 + 33 * bw + 12) - 8, 108, 'Amortised O(1)', [
        '33 pushes:', '33 writes', '+ 1+2+4+8+16+32', '= 63 copies', 'total < 3n', '→ O(1) per push'], kind='ok', size=6.2)
    s.rect(x0, 18, 8, 8, fill=C['teal_bg'], stroke=C['teal'], sw=0.6, rx=0.5)
    s.text(x0 + 12, 25, 'write the new element', size=6.2, anchor='start')
    s.rect(x0 + 110, 18, 8, 8, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=0.5)
    s.text(x0 + 122, 25, 'move every existing element into the new, larger block', size=6.2, anchor='start')
    return s.render()


@fig('cache')
def _():
    s = Svg(600, 200, 'f13', 'Left: typical latency of each level of the memory hierarchy. Right: measured nanoseconds per element when summing one million ints from a vector, an in-order list and a shuffled list')
    import math
    s.text(150, 14, 'Where the data is: typical access latency', size=7, weight=600)
    levels = [('L1 cache', 1, '~1 ns (4–5 cycles), 32–64 KB'), ('L2 cache', 4, '~4 ns, 0.5–2 MB'), ('L3 cache', 15, '10–40 ns, tens of MB'),
              ('DRAM', 90, '80–120 ns'), ('NVMe SSD read', 20000, '~20–100 µs'), ('Network RTT (same DC)', 500000, '~0.5 ms')]
    X = lambda ns: 100 + (math.log10(ns) + 0.3) / 6.2 * 165
    for i, (n, ns, lab) in enumerate(levels):
        y = 26 + i * 25
        s.text(96, y + 10, n, size=6.2, anchor='end')
        s.rect(100, y, X(ns) - 100, 14, fill=C['navy_bg'], stroke=C['ink'], sw=0.5, rx=1.5)
        s.text(X(ns) + 4, y + 10, lab, size=6, anchor='start', fill=C['muted'])
    s.text(150, 186, 'log scale; one cache line = 64 bytes is the unit of transfer', size=6, fill=C['muted'])
    s.line(318, 10, 318, 190, C['line'], 0.6, dash='3 3')
    s.text(460, 14, 'Measured: sum 1 M ints (ns per element)', size=7, weight=600)
    meas = [('std::vector', 0.25, 't', 'contiguous, prefetched, SIMD'), ('std::list, nodes in order', 2.8, 'a', 'pointer chase, nodes adjacent'),
            ('std::list, nodes shuffled', 139, 'r', 'every node a cache miss')]
    Y = lambda v: (math.log10(v) + 0.8) / 3.1 * 230
    for i, (n, v, k, why) in enumerate(meas):
        y = 32 + i * 46
        s.text(330, y, n, size=6.4, anchor='start', weight=600)
        s.rect(330, y + 5, Y(v), 14, fill=FILL[k], stroke=EDGE[k], sw=0.7, rx=1.5)
        s.text(330 + Y(v) + 4, y + 15, f'{v:g} ns', size=6.4, anchor='start', mono=True)
        s.text(330, y + 30, why, size=6, anchor='start', fill=C['muted'])
    s.text(460, 186, 'Same O(n) loop; 560× apart. g++ -O2, cloud VM (Xeon 2.1 GHz)', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 2
@fig('layouts')
def _():
    s = Svg(600, 312, 'f21', 'Memory layout of std::vector, std::list and std::deque: a vector is three pointers to one contiguous block, a list is scattered nodes with two links each, a deque is a map of fixed-size chunks')
    # vector
    s.text(10, 16, 'std::vector<int>', size=7.5, weight=600, anchor='start', mono=True)
    s.box(10, 24, 92, 44, 'object (24 B)', ['begin · end · cap'], kind='idle', size=6.2)
    s.text(10, 80, 'size = end − begin, capacity = cap − begin', size=5.8, anchor='start', fill=C['muted'])
    arr(s, 170, 34, [3, 1, 4, 1, 5, '', '', ''], w=30, h=20, kinds={0: 't', 1: 't', 2: 't', 3: 't', 4: 't'})
    s.line(102, 38, 168, 42, C['teal'], 1.0, arrow='t')
    s.text(245, 66, 'size 5', size=6, fill=C['teal_d'])
    s.text(320, 66, 'spare capacity 3', size=6, fill=C['muted'])
    s.text(420, 40, 'one heap block, elements adjacent:', size=6.2, anchor='start')
    s.text(420, 50, 'v[i] = *(begin + i), one cache line', size=6.2, anchor='start')
    s.text(420, 60, 'holds 16 ints', size=6.2, anchor='start')
    # list
    s.text(10, 108, 'std::list<int>', size=7.5, weight=600, anchor='start', mono=True)
    s.box(10, 116, 92, 44, 'object', ['sentinel · size'], kind='idle', size=6.2)
    pos = [(150, 150), (330, 118), (225, 182), (430, 165)]
    vals = [3, 1, 4, 1]
    addrs = ['0x5a10', '0x91c0', '0x3f40', '0xb7a0']
    for i, ((x, y), v) in enumerate(zip(pos, vals)):
        s.rect(x, y, 78, 20, fill='#ffffff', stroke=C['line'], sw=0.8, rx=1.5)
        for j, lab in enumerate(['prev', 'next', str(v)]):
            s.rect(x + j * 26, y, 26, 20, fill=C['amber_bg'] if j < 2 else C['teal_bg'], stroke=C['line'], sw=0.6, rx=0)
            s.text(x + j * 26 + 13, y + 13, lab, size=6 if j < 2 else 7, mono=True)
        s.text(x + 39, y - 3, addrs[i], size=5.8, fill=C['muted'], mono=True)
    s.line(102, 140, 148, 152, C['teal'], 1.0, arrow='t')
    for (a, b) in zip(pos, pos[1:]):
        s.line(a[0] + 39, a[1] + (20 if b[1] > a[1] else 0), b[0] + 10, b[1] + (0 if b[1] > a[1] else 20), C['amber'], 0.9, arrow='a')
    s.text(520, 128, 'each node: own allocation,', size=6.2, anchor='middle')
    s.text(520, 138, '16 B of links + value + malloc', size=6.2, anchor='middle')
    s.text(520, 148, 'overhead ≈ 32 B for one int', size=6.2, anchor='middle')
    # deque
    s.text(10, 226, 'std::deque<int>', size=7.5, weight=600, anchor='start', mono=True)
    s.box(10, 234, 92, 44, 'object', ['map · start · finish'], kind='idle', size=6.2)
    s.text(150, 230, 'map (array of chunk pointers)', size=6, fill=C['muted'])
    arr(s, 110, 240, ['', '•', '•', '•', ''], w=18, h=18)
    s.line(102, 254, 109, 250, C['teal'], 1.0, arrow='t')
    chunks = [(250, ['', '', 7, 2]), (360, [9, 4, 8, 6]), (470, [5, 3, '', ''])]
    for ci, (cx, vs) in enumerate(chunks):
        arr(s, cx, 280, vs, w=24, h=18, kinds={i: 't' for i, v in enumerate(vs) if v != ''})
        s.line(110 + (ci + 1) * 18 + 9, 256, cx + 48, 279, C['muted'], 0.8, arrow='a')
    s.text(420, 308, 'fixed-size chunks (libstdc++: 512 bytes each): push_front and push_back never move elements', size=6, fill=C['muted'])
    return s.render()


@fig('ring')
def _():
    s = Svg(600, 150, 'f22', 'Ring buffer of 8 slots with monotonically increasing head and tail counters; the slot is the counter masked with 7', svg_id='ring-svg')
    s.raw('<style>#ring-svg [data-step]:not(.on){opacity:0}</style>')
    states = [
        ('1', 0, 0, {}),
        ('2', 0, 3, {0: 'A', 1: 'B', 2: 'C'}),
        ('3', 1, 3, {1: 'B', 2: 'C'}),
        ('4', 1, 9, {1: 'B', 2: 'C', 3: 'D', 4: 'E', 5: 'F', 6: 'G', 7: 'H', 0: 'I'}),
        ('5', 3, 10, {3: 'D', 4: 'E', 5: 'F', 6: 'G', 7: 'H', 0: 'I', 1: 'J'}),
    ]
    x0, y0, w = 140, 50, 40
    for st, head, tail, cont in states:
        s.g(step=st)
        hs, ts = head & 7, tail & 7
        for i in range(8):
            k = 't' if i in cont else ''
            cell(s, x0 + i * w, y0, w, 26, cont.get(i, ''), k, size=8)
            s.text(x0 + i * w + w / 2, y0 - 4, str(i), size=6, fill=C['muted'])
        s.line(x0 + hs * w + w / 2, y0 + 50, x0 + hs * w + w / 2, y0 + 29, C['ink'], 1.1, arrow='k')
        s.text(x0 + hs * w + w / 2, y0 + 60, f'head={head}', size=6.4, mono=True, fill=C['ink'])
        tx = x0 + ts * w + w / 2 + (8 if hs == ts else 0)
        s.line(tx, y0 + 74, tx, y0 + 29, C['amber'], 1.1, arrow='a')
        s.text(tx, y0 + 84, f'tail={tail}', size=6.4, mono=True, fill=C['amber_d'])
        n = tail - head
        s.text(40, y0 + 10, f'count = {n}', size=7, mono=True, anchor='start')
        s.text(40, y0 + 22, 'full' if n == 8 else ('empty' if n == 0 else ''), size=7, anchor='start',
               fill=C['red'] if n == 8 else C['muted'], weight=600)
        s.end()
    s.text(300, 16, 'slot = counter & (N − 1)   ·   count = tail − head   ·   N = 8 (a power of two)', size=6.6, mono=True, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 3
@fig('hash-layouts')
def _():
    s = Svg(600, 250, 'f31', 'A key is hashed to a bucket index. Left: separate chaining as in std::unordered_map, buckets point to linked nodes. Right: open addressing, all entries in one flat array and collisions probe the next slot')
    s.box(170, 8, 260, 34, None, [], kind='idle')
    s.text(300, 22, '"alice" → hash() → 0x9E3779B97F4A7C15', size=6.8, mono=True)
    s.text(300, 34, 'bucket = hash mod bucket_count (or hash & (N−1))', size=6.4, mono=True, fill=C['muted'])
    s.text(150, 62, 'Separate chaining (std::unordered_map)', size=7.2, weight=600)
    for i in range(8):
        y = 72 + i * 20
        cell(s, 20, y, 26, 18, '•' if i in (1, 3, 6) else '', 'g', size=7)
        s.text(14, y + 12, str(i), size=5.8, fill=C['muted'], anchor='end')
    chains = {1: ['bob'], 3: ['alice', 'erin'], 6: ['dave']}
    for b, ks in chains.items():
        y = 72 + b * 20
        x = 64
        s.line(46, y + 9, x, y + 9, C['teal'], 0.9, arrow='t')
        for j, kk in enumerate(ks):
            s.rect(x, y, 96, 18, fill=C['teal_bg'] if j == 0 else C['amber_bg'], stroke=C['line'], sw=0.7, rx=1.5)
            s.text(x + 48, y + 12, f'next|hash|{kk}|val', size=5.8, mono=True)
            if j + 1 < len(ks):
                s.line(x + 96, y + 9, x + 112, y + 9, C['amber'], 0.9, arrow='a')
            x += 112
    s.text(150, 244, 'stable node addresses, one allocation per entry, lookup = 1–2 pointer hops', size=6, fill=C['muted'])
    s.line(318, 56, 318, 246, C['line'], 0.6, dash='3 3')
    s.text(460, 62, 'Open addressing (flat array, linear probing)', size=7.2, weight=600)
    ents = {1: ('bob', 't'), 3: ('alice', 't'), 4: ('erin', 'a'), 6: ('dave', 't')}
    for i in range(8):
        y = 72 + i * 20
        kv = ents.get(i)
        cell(s, 380, y, 128, 18, f'{kv[0]} | val' if kv else 'empty', kv[1] if kv else '', size=6.2)
        s.text(374, y + 12, str(i), size=5.8, fill=C['muted'], anchor='end')
    s.path('M510,141 C530,141 530,161 510,161', C['amber'], 1.0, arrow='a')
    s.text(534, 146, 'erin hashed to 3:', size=5.8, anchor='start', fill=C['amber_d'])
    s.text(534, 155, 'taken, probe 4', size=5.8, anchor='start', fill=C['amber_d'])
    s.text(460, 244, 'no per-entry allocation, probes stay in one or two cache lines', size=6, fill=C['muted'])
    return s.render()


FIGS['hash-int'] = dyn(600, 180, 'f32', 'A 20-slot hash table filled with order ids; the chosen strategy and hash function determine where each key lands and how many probes a lookup needs', 'ht-dyn')


# ---------------------------------------------------------------- chapter 4
def heap_pos(i):
    import math
    lvl = int(math.log2(i + 1))
    first = 2 ** lvl - 1
    span = 300 / (2 ** lvl)
    return 40 + span * (i - first) + span / 2, 30 + lvl * 42


@fig('heap')
def _():
    s = Svg(600, 190, 'f41', 'A binary min-heap drawn as a tree and as the array that actually stores it; push sifts the new element up, pop moves the last element to the root and sifts it down', svg_id='heap-svg')
    s.raw('<style>#heap-svg [data-step]:not(.on){opacity:0}</style>')
    states = [
        ('1', [2, 5, 3, 9, 6, 8], {}, None),
        ('2', [2, 5, 3, 9, 6, 8, 1], {6: 'a'}, (6, 2)),
        ('3', [2, 5, 1, 9, 6, 8, 3], {2: 'a'}, (2, 0)),
        ('4', [1, 5, 2, 9, 6, 8, 3], {0: 'G'}, None),
        ('5', [3, 5, 2, 9, 6, 8], {0: 'a'}, (0, 2)),
        ('6', [2, 5, 3, 9, 6, 8], {2: 'G', 0: 't'}, None),
    ]
    for st, a, hl, cmp in states:
        s.g(step=st)
        for i in range(1, len(a)):
            px, py = heap_pos((i - 1) // 2)
            cx, cy = heap_pos(i)
            on = cmp and set(cmp) == {i, (i - 1) // 2}
            s.line(px, py, cx, cy, C['amber'] if on else C['line'], 1.4 if on else 0.9)
        for i, v in enumerate(a):
            x, y = heap_pos(i)
            node(s, x, y, v, hl.get(i, ''), r=11, size=8)
            s.text(x + 15, y - 7, f'[{i}]', size=5.8, fill=C['muted'], mono=True)
        arr(s, 370, 60, a, w=28, h=22, kinds=hl, idx=True, size=8)
        s.end()
    s.text(480, 30, 'the array is the heap', size=7, weight=600)
    s.text(480, 110, 'children of i: 2i+1 and 2i+2', size=6.6, mono=True)
    s.text(480, 122, 'parent of i: (i−1)/2', size=6.6, mono=True)
    s.text(480, 140, 'no pointers: the tree shape is implied', size=6.2, fill=C['muted'])
    s.text(480, 151, 'by the index arithmetic', size=6.2, fill=C['muted'])
    return s.render()


@fig('trees')
def _():
    s = Svg(600, 240, 'f42', 'Three search trees: a plain BST built from sorted input degenerates into a list; a red-black tree stays balanced with nodes of three pointers; a B-tree packs many keys per node to suit caches and disks')
    s.text(90, 14, 'BST, keys inserted 1,2,3,4,5', size=7, weight=600)
    for i in range(5):
        x, y = 30 + i * 28, 34 + i * 34
        if i:
            s.line(x - 28, y - 34, x, y, C['line'], 0.9)
        node(s, x, y, i + 1, 'r' if i == 4 else '', r=10)
    s.text(110, 205, 'height n: search is O(n)', size=6.4, fill=C['red'])
    s.text(110, 216, '(a linked list in disguise)', size=6.2, fill=C['muted'])
    s.line(195, 20, 195, 236, C['line'], 0.6, dash='3 3')
    s.text(300, 14, 'Red-black tree (std::map, std::set)', size=7, weight=600)
    pts = {4: (300, 40), 2: (250, 82), 6: (350, 82), 1: (225, 124), 3: (275, 124), 5: (325, 124), 7: (375, 124)}
    for a, b in [(4, 2), (4, 6), (2, 1), (2, 3), (6, 5), (6, 7)]:
        s.line(*pts[a], *pts[b], C['line'], 0.9)
    for k, (x, y) in pts.items():
        red = k in (2, 6)
        s.circle(x, y, 10, fill=C['red_bg'] if red else '#3a4556', stroke=C['red'] if red else C['ink'], sw=0.9)
        s.text(x, y + 2.5, str(k), size=7, mono=True, fill=C['ink'] if red else '#ffffff')
    s.text(300, 150, 'height ≤ 2·log₂(n+1); insert/erase O(log n)', size=6.2)
    s.text(300, 168, 'one node (libstdc++, map<int64,int64>):', size=6.2, fill=C['muted'])
    arr(s, 214, 176, ['color', 'parent', 'left', 'right', 'key', 'value'], w=29, h=18, kinds={4: 't', 5: 't'}, size=5.8)
    s.text(300, 208, '32 B of bookkeeping + 16 B payload = 48 B', size=6.2, fill=C['muted'])
    s.text(300, 219, 'each level = one dependent cache miss', size=6.2, fill=C['muted'])
    s.line(405, 20, 405, 236, C['line'], 0.6, dash='3 3')
    s.text(502, 14, 'B-tree (databases, file systems)', size=7, weight=600)
    arr(s, 430, 34, [10, 20, 30, 40], w=36, h=20, kinds={i: 'n' for i in range(4)}, size=6.6)
    for j, (x, ks) in enumerate([(414, ['1', '4', '9']), (478, ['12', '15', '18']), (542, ['33', '35', '38'])]):
        for i, k in enumerate(ks):
            cell(s, x + i * 18, 92, 18, 18, k, 't', size=6)
        s.line(430 + [0, 1, 2][j] * 36 + (0 if j == 0 else 0), 54, x + 27, 92, C['muted'], 0.8)
    s.text(502, 132, 'one node = hundreds of keys in a', size=6.2)
    s.text(502, 142, '4–16 KB page; fan-out ~100–500', size=6.2)
    s.text(502, 158, '1 billion rows ≈ 4 levels', size=6.4, weight=600)
    s.text(502, 172, '(top levels stay cached, so a', size=6.2, fill=C['muted'])
    s.text(502, 182, 'lookup costs ~1 disk read)', size=6.2, fill=C['muted'])
    return s.render()


@fig('trie')
def _():
    s = Svg(600, 200, 'f43', 'A trie storing map, mat, math, max and me: each edge is a character, shared prefixes share nodes, filled nodes mark the end of a word')
    P = {'r': (150, 24), 'm': (150, 62), 'a': (110, 100), 'e': (200, 100), 'p': (60, 140), 't': (110, 140), 'x': (160, 140), 'h': (110, 180)}
    E = [('r', 'm', 'm'), ('m', 'a', 'a'), ('m', 'e', 'e'), ('a', 'p', 'p'), ('a', 't', 't'), ('a', 'x', 'x'), ('t', 'h', 'h')]
    for a, b, ch in E:
        (x1, y1), (x2, y2) = P[a], P[b]
        s.line(x1, y1, x2, y2, C['line'], 0.9)
        s.text((x1 + x2) / 2 + (-7 if x2 < x1 else 7), (y1 + y2) / 2 + 2, ch, size=7.5, mono=True, fill=C['teal_d'], weight=600)
    words = {'e': 'me', 'p': 'map', 't': 'mat', 'x': 'max', 'h': 'math'}
    for k, (x, y) in P.items():
        end = k in words
        s.circle(x, y, 8, fill=C['teal_bg'] if end else '#ffffff', stroke=C['teal'] if end else C['ink'], sw=0.9)
        if end:
            s.text(x + 12, y + 3, words[k], size=6.2, anchor='start', fill=C['muted'])
    s.text(150, 12, 'root', size=6, fill=C['muted'])
    s.box(280, 20, 300, 66, 'Autocomplete "ma"', ['walk m → a: 2 steps, independent of how many words exist', 'then collect the subtree: map, mat, math, max'], kind='ok', size=6.4, align='start')
    s.box(280, 100, 300, 86, 'What a node looks like in memory', [
        'array of 26 (or 256) child pointers: O(1) step, 208 B+ per node',
        'sorted small vector or hash map of children: compact, slower step',
        'radix / Patricia tree: merge single-child chains into one edge',
        'used in: routers (longest-prefix match), search boxes, spell check'], kind='idle', size=6.2, align='start')
    return s.render()


@fig('uf')
def _():
    s = Svg(600, 150, 'f44', 'Union-find on eight elements: unions link roots, path compression re-points nodes directly at the root during find', svg_id='uf-svg')
    s.raw('<style>#uf-svg [data-step]:not(.on){opacity:0}</style>')
    states = [
        ('1', [0, 1, 2, 3, 4, 5, 6, 7], {}),
        ('2', [0, 0, 2, 2, 4, 4, 6, 7], {1: 'a', 3: 'a', 5: 'a'}),
        ('3', [0, 0, 0, 2, 4, 4, 6, 7], {2: 'a'}),
        ('4', [0, 0, 0, 0, 4, 4, 6, 7], {3: 'G'}),
    ]
    for st, par, hl in states:
        s.g(step=st)
        # layout: roots in a row; children below their parent
        depth = {}
        def d(i):
            return 0 if par[i] == i else 1 + d(par[i])
        roots = [i for i in range(8) if par[i] == i]
        pos = {}
        rx = 40
        for r in roots:
            kids = [i for i in range(8) if par[i] == r and i != r]
            width = max(1, len(kids))
            pos[r] = (rx + (width - 1) * 15, 34)
            for j, k in enumerate(kids):
                pos[k] = (rx + j * 30, 72)
                for g2 in [i for i in range(8) if par[i] == k and i != k]:
                    pos[g2] = (rx + j * 30, 110)
            rx += width * 30 + 12
        for i in range(8):
            if par[i] != i:
                s.line(*pos[i], *pos[par[i]], C['amber'] if i in hl else C['line'], 1.2 if i in hl else 0.9, arrow='a' if i in hl else None)
        for i in range(8):
            node(s, pos[i][0], pos[i][1], i, hl.get(i, 't' if par[i] == i else ''), r=9, size=7)
        s.text(390, 50, 'parent[] =', size=6.6, anchor='end', mono=True)
        arr(s, 396, 40, par, w=22, h=18, kinds=hl, idx=True, size=7)
        s.end()
    s.text(480, 100, 'find(x): follow parent[] to the root', size=6.4)
    s.text(480, 112, 'union(a, b): parent[root(a)] = root(b)', size=6.4, mono=False)
    s.text(480, 130, 'teal = root (the set representative)', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 5
@fig('graph-repr')
def _():
    s = Svg(600, 200, 'f51', 'One undirected graph of five nodes stored three ways: adjacency matrix, adjacency lists, and compressed sparse row arrays')
    P = {'A': (40, 60), 'B': (110, 30), 'C': (110, 100), 'D': (180, 65), 'E': (180, 150)}
    E = [('A', 'B'), ('A', 'C'), ('B', 'D'), ('C', 'D'), ('D', 'E')]
    for a, b in E:
        s.line(*P[a], *P[b], C['ink'], 1.0)
    for k, (x, y) in P.items():
        node(s, x, y, k, 'n', r=11, size=8)
    s.text(110, 186, 'V = 5 nodes, E = 5 edges', size=6.4, fill=C['muted'])
    names = 'ABCDE'
    adj = {a: [] for a in names}
    for a, b in E:
        adj[a].append(b)
        adj[b].append(a)
    for a in adj:
        adj[a].sort()
    s.text(285, 14, 'Adjacency matrix', size=7, weight=600)
    for i, a in enumerate(names):
        s.text(234 + i * 18 + 9, 30, a, size=6.4, mono=True, fill=C['muted'])
        s.text(228, 46 + i * 16, a, size=6.4, mono=True, fill=C['muted'])
        for j, b in enumerate(names):
            v = 1 if b in adj[a] else 0
            cell(s, 234 + j * 18, 34 + i * 16, 18, 16, v, 't' if v else '', size=6.4)
    s.text(285, 132, 'V² bits/bytes: 1 M nodes → 1 TB', size=6.2, fill=C['red'])
    s.text(285, 143, 'O(1) "is there an edge u–v?"', size=6.2, fill=C['muted'])
    s.text(440, 14, 'Adjacency lists', size=7, weight=600)
    for i, a in enumerate(names):
        y = 24 + i * 18
        cell(s, 410, y, 18, 15, a, 'n', size=6.4)
        x = 434
        for b in adj[a]:
            s.line(x - 6, y + 7.5, x, y + 7.5, C['muted'], 0.7, arrow='a')
            cell(s, x, y, 16, 15, b, '', size=6.4)
            x += 24
    s.text(470, 122, 'vector<vector<int>>: O(V + E) memory', size=6.2, fill=C['muted'])
    s.text(470, 145, 'CSR: two flat arrays', size=7, weight=600)
    offs, tg = [0], []
    for a in names:
        tg += [names.index(b) for b in adj[a]]
        offs.append(len(tg))
    s.text(338, 166, 'offset', size=6.2, anchor='end', mono=True)
    arr(s, 342, 156, offs, w=17, h=15, kinds={3: 'a', 4: 'a'}, size=6.2)
    s.text(338, 188, 'target', size=6.2, anchor='end', mono=True)
    arr(s, 342, 178, tg, w=17, h=15, kinds={6: 'a', 7: 'a', 8: 'a'}, size=6.2)
    s.text(548, 170, 'D = node 3:', size=6.2, anchor='middle', fill=C['amber_d'])
    s.text(548, 180, 'targets[6..9)', size=6.2, anchor='middle', fill=C['amber_d'], mono=True)
    return s.render()


FIGS['grid'] = dyn(600, 272, 'f52', 'A 30 by 14 grid map with walls and a band of expensive mud; the chosen search algorithm expands cells from S until it reaches G', 'gs-dyn')


@fig('topo')
def _():
    s = Svg(600, 192, 'f53', 'Kahn topological sort of a build dependency graph: nodes with no remaining prerequisites are emitted first, each emitted node lowers its successors in-degree')
    P = {'utils': (50, 90), 'log': (150, 45), 'db': (150, 140), 'net': (260, 45), 'worker': (260, 152), 'api': (370, 90), 'app': (480, 90)}
    E = [('utils', 'log'), ('utils', 'db'), ('log', 'net'), ('net', 'api'), ('db', 'api'), ('db', 'worker'), ('api', 'app'), ('worker', 'app')]
    indeg = {k: 0 for k in P}
    for a, b in E:
        indeg[b] += 1
    order = ['utils', 'log', 'db', 'net', 'worker', 'api', 'app']
    for a, b in E:
        (x1, y1), (x2, y2) = P[a], P[b]
        s.line(x1 + 32, y1, x2 - 33, y2, C['muted'], 0.9, arrow='a')
    for k, (x, y) in P.items():
        s.box(x - 32, y - 14, 64, 28, k, [], kind='work', size=7)
        s.text(x - 28, y - 18, f'in {indeg[k]}', size=5.8, anchor='start', fill=C['muted'])
        cx = x + 28
        s.circle(cx, y - 18, 7, fill=C['ink'], stroke=C['ink'])
        s.text(cx, y - 15.5, str(order.index(k) + 1), size=6.6, fill='#ffffff', weight=700)
    s.text(300, 186, 'build order: utils, log, db, net, worker, api, app   (an edge X → Y means "Y needs X")', size=6.4, mono=False, fill=C['ink'])
    s.text(565, 70, 'queue starts', size=6, fill=C['muted'])
    s.text(565, 80, 'with in-degree 0', size=6, fill=C['muted'])
    s.text(565, 90, 'nodes; a cycle', size=6, fill=C['muted'])
    s.text(565, 100, 'leaves nodes', size=6, fill=C['muted'])
    s.text(565, 110, 'never emitted', size=6, fill=C['muted'])
    return s.render()


@fig('mst')
def _():
    s = Svg(600, 190, 'f54', 'Kruskal minimum spanning tree: edges sorted by weight are taken unless they would close a cycle, which union-find detects')
    P = {'A': (40, 50), 'B': (150, 30), 'C': (80, 140), 'D': (200, 120), 'E': (300, 45), 'F': (320, 150)}
    E = [('E', 'F', 1), ('A', 'C', 2), ('C', 'D', 3), ('A', 'B', 4), ('B', 'C', 5), ('D', 'F', 6), ('D', 'E', 7), ('B', 'E', 8), ('B', 'D', 10)]
    take = {('E', 'F'), ('A', 'C'), ('C', 'D'), ('A', 'B'), ('D', 'F')}
    for a, b, w in E:
        (x1, y1), (x2, y2) = P[a], P[b]
        t = (a, b) in take
        s.line(x1, y1, x2, y2, C['teal'] if t else C['line'], 2.2 if t else 0.9, dash=None if t else '3 2')
        s.rect((x1 + x2) / 2 - 7, (y1 + y2) / 2 - 6, 14, 11, fill='#ffffff', stroke='none', sw=0, rx=2)
        s.text((x1 + x2) / 2, (y1 + y2) / 2 + 2.5, str(w), size=6.6, mono=True, fill=C['teal_d'] if t else C['muted'], weight=600 if t else 400)
    for k, (x, y) in P.items():
        node(s, x, y, k, 'n', r=10, size=7.5)
    s.text(180, 182, 'MST weight 1+2+3+4+6 = 16, V−1 = 5 edges', size=6.6, weight=600)
    s.text(470, 14, 'Edges in weight order', size=7, weight=600)
    for i, (a, b, w) in enumerate(E):
        y = 22 + i * 17
        t = (a, b) in take
        s.rect(372, y, 196, 14, fill=C['teal_bg'] if t else '#ffffff', stroke=C['teal'] if t else C['line'], sw=0.6, rx=1.5)
        s.text(380, y + 10, f'{a}–{b}  w={w}', size=6.4, mono=True, anchor='start')
        s.text(560, y + 10, 'take' if t else 'skip: same set (cycle)', size=6.2, anchor='end', fill=C['teal_d'] if t else C['red'])
    return s.render()


# ---------------------------------------------------------------- chapter 6
@fig('partition')
def _():
    s = Svg(600, 120, 'f61', 'Lomuto partition of seven numbers around the pivot 5: elements smaller than the pivot are swapped into a growing left region', svg_id='part-svg')
    s.raw('<style>#part-svg [data-step]:not(.on){opacity:0}</style>')
    states = [
        ('1', [7, 2, 9, 4, 3, 8, 5], 0, 0, 'start: pivot = last element (5)'),
        ('2', [2, 7, 9, 4, 3, 8, 5], 1, 2, '2 < 5: swap it to the left region'),
        ('3', [2, 4, 9, 7, 3, 8, 5], 2, 4, '4 < 5: swap; 9 stays right'),
        ('4', [2, 4, 3, 7, 9, 8, 5], 3, 6, '3 < 5: swap; 8 stays right'),
        ('5', [2, 4, 3, 5, 9, 8, 7], 3, 7, 'swap the pivot into slot i: it is final'),
    ]
    x0, w = 150, 40
    for st, a, i, j, cap in states:
        s.g(step=st)
        kinds = {}
        for k in range(7):
            if st == '5':
                kinds[k] = 'v' if k == 3 else ('t' if k < 3 else 'a')
            elif k == 6:
                kinds[k] = 'v'
            elif k < i:
                kinds[k] = 't'
            elif k < j:
                kinds[k] = 'a'
            else:
                kinds[k] = ''
        arr(s, x0, 40, a, w=w, h=26, kinds=kinds, idx=True, size=9)
        if st != '5':
            s.line(x0 + i * w + 6, 88, x0 + i * w + 6, 70, C['teal'], 1.1, arrow='t')
            s.text(x0 + i * w + 6, 98, 'i', size=7, mono=True, fill=C['teal_d'])
            if j < 6:
                s.line(x0 + j * w + w - 6, 88, x0 + j * w + w - 6, 70, C['ink'], 1.1, arrow='k')
                s.text(x0 + j * w + w - 6, 98, 'j', size=7, mono=True)
        s.text(300, 16, cap, size=7)
        s.end()
    s.text(300, 114, 'teal: < pivot · amber: ≥ pivot · white: not scanned yet · violet: pivot', size=6.2, fill=C['muted'])
    return s.render()


@fig('mergesort')
def _():
    s = Svg(600, 200, 'f62', 'Merge sort of eight numbers: split in halves down to single elements, then merge sorted halves back up; log2(8) = 3 levels of linear merging')
    data = [38, 27, 43, 3, 9, 82, 10, 15]
    w, gap = 22, 14
    def row(y, groups, k, label):
        tot = sum(len(g) for g in groups) * w + (len(groups) - 1) * gap
        x = 300 - tot / 2
        for g in groups:
            arr(s, x, y, g, w=w, h=16, kinds={i: k for i in range(len(g))}, size=6.6)
            x += len(g) * w + gap
        s.text(40, y + 11, label, size=6.2, anchor='start', fill=C['muted'])
    row(6, [data], 'g', 'input')
    row(30, [data[:4], data[4:]], 'g', 'split')
    row(54, [data[i:i + 2] for i in range(0, 8, 2)], 'g', 'split')
    row(78, [[x] for x in data], '', 'single elements')
    row(110, [sorted(data[i:i + 2]) for i in range(0, 8, 2)], 't', 'merge pairs')
    row(134, [sorted(data[:4]), sorted(data[4:])], 't', 'merge')
    row(158, [sorted(data)], 'G', 'merge: sorted')
    s.text(300, 192, 'each merge level touches all n elements once → n · log₂ n work; merging needs an n-element buffer', size=6.4, fill=C['muted'])
    return s.render()


@fig('bsearch')
def _():
    s = Svg(600, 160, 'f63', 'lower_bound for 15 in a sorted array: the half-open range [lo, hi) halves each step while keeping the invariant that the answer lies inside it')
    a = [3, 8, 15, 15, 22, 31, 47, 60]
    steps = [(0, 8, 4, '22 ≥ 15 → hi = 4'), (0, 4, 2, '15 ≥ 15 → hi = 2'), (0, 2, 1, '8 < 15 → lo = 2'), (2, 2, None, 'lo == hi = 2: first 15 is at index 2')]
    for r, (lo, hi, mid, cap) in enumerate(steps):
        y = 20 + r * 34
        kinds = {}
        for i in range(8):
            kinds[i] = 't' if lo <= i < hi else ''
        if mid is not None:
            kinds[mid] = 'a'
        if mid is None:
            kinds[2] = 'G'
        arr(s, 120, y, a, w=30, h=20, kinds=kinds, idx=(r == 0), size=7.5)
        s.text(110, y + 13, f'lo={lo} hi={hi}', size=6.4, anchor='end', mono=True)
        s.text(370, y + 13, cap, size=6.6, anchor='start')
    s.text(300, 156, 'teal: still possible · amber: mid probed · log₂ 8 = 3 probes; 1 billion elements need 30', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 7
@fig('window')
def _():
    s = Svg(600, 130, 'f71', 'Sliding window over the string abcabcbb for the longest substring without repeated characters; the left edge jumps past the previous occurrence of a repeated character', svg_id='win-svg')
    s.raw('<style>#win-svg [data-step]:not(.on){opacity:0}</style>')
    st_ = 'abcabcbb'
    states = [('1', 0, 2, 3, 'r = 2: window "abc", no repeats, best = 3'),
              ('2', 1, 3, 3, 'r = 3: "a" was seen at 0 → l jumps to 1, window "bca"'),
              ('3', 2, 4, 3, 'r = 4: "b" seen at 1 → l = 2, window "cab"'),
              ('4', 5, 6, 3, 'r = 6: "b" seen at 4 → l = 5, window "cb"'),
              ('5', 7, 7, 3, 'r = 7: "b" seen at 6 → l = 7; answer 3, each index entered and left once: O(n)')]
    x0, w = 160, 34
    for st, l, r, best, cap in states:
        s.g(step=st)
        arr(s, x0, 40, list(st_), w=w, h=26, kinds={i: 't' for i in range(l, r + 1)}, idx=True, size=9)
        s.rect(x0 + l * w - 2, 37, (r - l + 1) * w + 4, 32, fill='none', stroke=C['teal'], sw=1.6, rx=3)
        s.text(x0 + l * w + 4, 84, 'l', size=7, mono=True, fill=C['teal_d'])
        s.text(x0 + r * w + w - 4, 84, 'r', size=7, mono=True, fill=C['teal_d'])
        s.text(300, 16, cap, size=7)
        s.text(80, 56, f'best = {best}', size=7, mono=True)
        s.end()
    s.text(300, 112, 'state: last index of each character (array of 256 or a hash map)', size=6.4, fill=C['muted'])
    return s.render()


@fig('fib')
def _():
    s = Svg(600, 180, 'f72', 'Recursion tree of fib(5): the same subproblems are computed repeatedly; with memoisation each is computed once and the tree collapses into a chain')
    nodes = []
    def build(n, x, y, span):
        nid = len(nodes)
        nodes.append((n, x, y))
        if n >= 2:
            for c, dx in ((n - 1, -span), (n - 2, span)):
                cid = build(c, x + dx, y + 30, span / 2)
                edges.append((nid, cid))
        return nid
    edges = []
    build(5, 190, 20, 88)
    for a, b in edges:
        s.line(nodes[a][1], nodes[a][2], nodes[b][1], nodes[b][2], C['line'], 0.8)
    col = {3: 'a', 2: 'r'}
    for n, x, y in nodes:
        node(s, x, y, n, col.get(n, ''), r=8, size=6.6)
    s.text(190, 175, f'{len(nodes)} calls for fib(5); fib(n) makes O(φⁿ) ≈ O(1.618ⁿ) calls', size=6.4, fill=C['muted'])
    s.line(395, 10, 395, 176, C['line'], 0.6, dash='3 3')
    s.text(495, 18, 'Memoised / tabulated', size=7, weight=600)
    for i in range(6):
        cell(s, 420 + i * 26, 32, 26, 20, i, 'n', size=6.6)
        cell(s, 420 + i * 26, 52, 26, 20, [0, 1, 1, 2, 3, 5][i], 't', size=7)
    s.text(414, 46, 'n', size=6.2, anchor='end', mono=True)
    s.text(414, 66, 'fib', size=6.2, anchor='end', mono=True)
    s.text(495, 92, 'each value computed once: O(n) time', size=6.4)
    s.text(495, 104, 'keep only the last two: O(1) space', size=6.4)
    s.text(495, 128, 'amber fib(3) is computed 2 times,', size=6.2, fill=C['muted'])
    s.text(495, 139, 'red fib(2) 3 times in the naive tree', size=6.2, fill=C['muted'])
    return s.render()


@fig('edit')
def _():
    a, b = 'kitten', 'sitting'
    n, m = len(a), len(b)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = i
    for j in range(m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    path = set()
    i, j = n, m
    while i or j:
        path.add((i, j))
        if i and j and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            i, j = i - 1, j - 1
        elif i and D[i][j] == D[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    path.add((0, 0))
    s = Svg(600, 200, 'f73', 'Edit distance table for kitten to sitting; each cell is the cheapest way to turn a prefix of one word into a prefix of the other, the highlighted path gives the three edits')
    x0, y0, cw, ch = 70, 30, 26, 20
    for j, c in enumerate(' ' + b):
        s.text(x0 + j * cw + cw / 2 + cw, y0 - 6, c if j else '', size=7.5, mono=True, fill=C['teal_d'], weight=600)
    for i, c in enumerate(' ' + a):
        s.text(x0 + cw / 2, y0 + (i + 1) * ch + 14 - ch, c if i else '', size=7.5, mono=True, fill=C['teal_d'], weight=600)
    for i in range(n + 1):
        for j in range(m + 1):
            k = 'a' if (i, j) in path else ('g' if i == 0 or j == 0 else '')
            if (i, j) == (n, m):
                k = 'G'
            cell(s, x0 + cw + j * cw, y0 + i * ch, cw, ch, D[i][j], k, size=7)
    s.box(330, 30, 255, 70, 'Recurrence: D[i][j] = the minimum of', ['D[i−1][j] + 1   (delete aᵢ)', 'D[i][j−1] + 1   (insert bⱼ)',
                                             'D[i−1][j−1] + (aᵢ ≠ bⱼ)   (keep or replace)'], kind='idle', size=6.4, align='start')
    s.box(330, 110, 255, 64, 'Path (amber) = the edits', ['k→s replace, e→i replace, insert g', 'distance 3; O(n·m) time and space,',
                                                             'O(min(n, m)) space if only the number is needed'], kind='ok', size=6.4, align='start')
    return s.render()


# ---------------------------------------------------------------- chapter 8
@fig('bits')
def _():
    s = Svg(600, 190, 'f81', 'Five bit tricks on the byte 104: x minus 1 flips the lowest set bit and everything below it, so x and x minus 1 clears that bit, and x and minus x isolates it')
    rows = [('x', 104, ''), ('x − 1', 103, ''), ('x & (x − 1)', 104 & 103, 'clears the lowest set bit'),
            ('−x  (two\'s complement: ~x + 1)', (-104) & 255, ''), ('x & −x', 104 & (-104 & 255), 'isolates the lowest set bit'),
            ('x >> 3', 104 >> 3, 'divide by 8 (unsigned)')]
    for r, (lab, v, note) in enumerate(rows):
        y = 18 + r * 27
        s.text(150, y + 13, lab, size=6.8, anchor='end', mono=True)
        bits = format(v, '08b')
        for i, bch in enumerate(bits):
            k = 't' if bch == '1' else ''
            if r in (2, 4) and bch == '1':
                k = 'a'
            cell(s, 160 + i * 22, y, 22, 19, bch, k, size=8)
        s.text(345, y + 13, f'= {v}', size=6.8, anchor='start', mono=True)
        if note:
            s.text(390, y + 13, note, size=6.4, anchor='start', fill=C['amber_d'])
    for i in range(8):
        s.text(160 + i * 22 + 11, 184, str(7 - i), size=5.8, fill=C['muted'])
    s.text(140, 184, 'bit', size=5.8, fill=C['muted'], anchor='end')
    return s.render()


# ---------------------------------------------------------------- chapter 9
@fig('method')
def _():
    s = Svg(600, 120, 'f91', 'The seven steps of solving a coding problem with a rough time budget for 45 minutes')
    steps = [('1 Clarify', 'inputs, sizes,', 'edge cases', '3 min'), ('2 Examples', 'small + tricky,', 'by hand', '3 min'),
             ('3 Brute force', 'state it and', 'its cost', '3 min'), ('4 Optimise', 'find the waste,', 'pick a pattern', '8 min'),
             ('5 Code', 'clean, named,', 'talk while typing', '15 min'), ('6 Test', 'walk an example,', 'edge cases', '6 min'),
             ('7 Analyse', 'time, space,', 'trade-offs', '2 min')]
    w, gap = 76, 7
    for i, (t, a, b, m) in enumerate(steps):
        x = 10 + i * (w + gap)
        s.box(x, 22, w, 56, t, [a, b], kind='work' if i in (3, 4) else 'idle', size=6.2)
        s.text(x + w / 2, 92, m, size=6.4, fill=C['muted'])
        if i < 6:
            s.line(x + w, 50, x + w + gap, 50, C['muted'], 0.9, arrow='a')
    s.text(300, 12, 'Think aloud at every step: the reasoning matters as much as the final code', size=6.8, fill=C['ink'])
    s.text(300, 112, 'the remaining minutes go to introductions and your questions', size=6, fill=C['muted'])
    return s.render()


@fig('lru')
def _():
    s = Svg(600, 170, 'f92', 'LRU cache of capacity 3 built from a hash map pointing into a doubly linked list ordered from most to least recently used', svg_id='lru-svg')
    s.raw('<style>#lru-svg [data-step]:not(.on){opacity:0}</style>')
    states = [
        ('1', ['C', 'B', 'A'], 'put(A), put(B), put(C)', None, None),
        ('2', ['A', 'C', 'B'], 'get(A): hit, splice A to the front, O(1)', 'A', None),
        ('3', ['D', 'A', 'C'], 'put(D): full → evict the tail B, insert D at the front', 'D', 'B'),
    ]
    for st, lst, cap, hot, ev in states:
        s.g(step=st)
        s.text(300, 16, cap, size=7.2)
        s.text(60, 36, 'unordered_map<key, list::iterator>', size=6.2, mono=True, anchor='start')
        keys = sorted(lst)
        for i, k in enumerate(keys):
            y = 44 + i * 26
            cell(s, 60, y, 30, 20, k, 'n', size=7.5)
            cell(s, 90, y, 30, 20, '•', 'g', size=7.5)
            tx = 300 + lst.index(k) * 90
            s.path(f'M120,{y + 10} C200,{y + 10} {tx - 40},{122} {tx},{118}', C['muted'], 0.7, arrow='a')
        s.text(390, 36, 'list<pair<key, value>>: front = most recent', size=6.2, mono=False)
        for i, k in enumerate(lst):
            x = 270 + i * 90
            s.rect(x, 96, 62, 22, fill=C['amber_bg'] if k == hot else C['teal_bg'], stroke=C['amber'] if k == hot else C['teal'], sw=0.9 if k != hot else 1.4, rx=2)
            s.text(x + 31, 110, f'{k} : v{k}', size=7, mono=True)
            if i < 2:
                s.line(x + 62, 103, x + 90, 103, C['muted'], 0.8, arrow='a')
                s.line(x + 90, 112, x + 62, 112, C['muted'], 0.8, arrow='a')
        s.text(300, 132, 'front', size=6.2, fill=C['muted'])
        s.text(480, 132, 'back (next victim)', size=6.2, fill=C['muted'])
        if ev:
            s.rect(530, 140, 56, 20, fill=C['red_bg'], stroke=C['red'], sw=0.9, rx=2)
            s.text(558, 154, f'{ev} evicted', size=6.6, fill=C['red'])
        s.end()
    s.text(160, 160, 'get and put are O(1): one hash lookup + one splice', size=6.2, fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
