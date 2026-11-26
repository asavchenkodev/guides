"""Figures for ch/python.html (Python internals and engineering practice)."""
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


NB = ' '


# ---------------------------------------------------------------- 1.2 source to execution
@fig('pipeline')
def _():
    s = Svg(600, 190, 'f11', 'From source file to running bytecode in CPython: tokenizer, parser, compiler, eval loop')
    xs = [8, 126, 244, 362, 480]
    items = [('app.py', ['source text', 'def add_all(xs): …'], 'idle'),
             ('Tokenizer', ['NAME def, NAME add_all,', 'OP (, NAME xs, …'], 'work'),
             ('Parser', ['tokens → AST', 'FunctionDef, For, AugAssign'], 'work'),
             ('Compiler', ['AST → code object', 'bytecode, constants, names'], 'work'),
             ('Eval loop', ['ceval: one instruction', 'at a time, on frames'], 'run')]
    for x, (t, rows, k) in zip(xs, items):
        s.box(x, 26, 110, 56, t, rows, kind=k, size=6.2)
    for a, b in zip(xs[:-1], xs[1:]):
        s.line(a + 110, 54, b, 54, C['teal'], 1.1, arrow='t')
    s.text(300, 14, 'Compile once per module (cached), execute every time the code runs', size=6.8, fill=C['muted'])
    s.box(362, 112, 110, 44, '__pycache__/app.cpython-314.pyc', ['marshalled code object;', 'reused if source unchanged'],
          kind='idle', size=5.8, tsize=6.1)
    s.line(417, 82, 417, 112, C['muted'], 0.9, arrow='a', dash='3 2')
    s.box(480, 112, 110, 64, 'Runtime objects', ['ints, lists, dicts, frames;', 'C functions such as', 'list.append, dict lookup,', 'I/O system calls'],
          kind='idle', size=5.8, tsize=6.4)
    s.line(535, 82, 535, 112, C['teal'], 1.0, arrow='t')
    s.text(185, 130, 'import runs this pipeline for each module once;', size=6.2, fill=C['muted'])
    s.text(185, 140, 'sys.modules caches the module object afterwards', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 1.3 speed ladder (log scale)
@fig('speed')
def _():
    s = Svg(600, 214, 'f12', 'Measured times on CPython 3.14, log scale: Python loops versus builtins, NumPy and C++')
    import math
    x0, x1 = 230, 580
    lo, hi = -1, 3.5
    X = lambda ms: x0 + (math.log10(ms) - lo) / (hi - lo) * (x1 - x0)
    groups = [('Sum of 1,000,000 ints', [('Python for loop', 20.4, 'bad'), ('builtin sum()', 3.6, 'wait'), ('NumPy arr.sum()', 0.26, 'ok')]),
              ('3×3 blur of a 1080p grey image', [('pure Python (scaled from 60×80)', 2000, 'bad'), ('naive C++ via pybind11', 18.5, 'wait'),
                                                  ('NumPy shifted sums', 4.8, 'ok'), ('tuned C++ via pybind11', 2.3, 'ok')])]
    y = 22
    fill = {'bad': C['red_bg'], 'wait': C['amber_bg'], 'ok': C['green_bg']}
    edge = {'bad': C['red'], 'wait': C['amber'], 'ok': C['green']}
    for title, bars in groups:
        s.text(10, y, title, size=6.8, weight=600, anchor='start')
        y += 6
        for lab, ms, k in bars:
            s.text(x0 - 6, y + 9, lab, size=6.2, anchor='end')
            s.rect(x0, y + 2, X(ms) - x0, 11, fill=fill[k], stroke=edge[k], sw=0.8, rx=2)
            s.text(X(ms) + 4, y + 10.5, (f'{ms:g} ms' if ms < 1000 else '≈ 2 s'), size=6.2, anchor='start', fill=C['muted'])
            y += 16
        y += 10
    for v, lab in [(0.1, '0.1 ms'), (1, '1 ms'), (10, '10 ms'), (100, '100 ms'), (1000, '1 s')]:
        s.line(X(v), 20, X(v), y - 6, C['line'], 0.5, dash='2 2')
        s.text(X(v), y + 2, lab, size=5.9, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.1 object layouts
@fig('objlayout')
def _():
    s = Svg(600, 250, 'f21', 'Memory layout of CPython objects on 64-bit 3.14: int, float, tuple and list')
    U = 38  # px per 8 bytes
    x0 = 112

    def row(y, name, size, cells, note):
        s.text(x0 - 8, y + 10, name, size=6.8, weight=600, anchor='end')
        s.text(x0 - 8, y + 19, size, size=5.9, anchor='end', fill=C['muted'])
        x = x0
        for lab, b, kind in cells:
            w = U * b / 8
            fill = {'gc': C['grey_bg'], 'hdr': C['navy_bg'], 'val': C['teal_bg'], 'ptr': C['amber_bg']}[kind]
            s.rect(x, y, w - 1.5, 22, fill=fill, stroke=C['line'], sw=0.8, rx=2)
            s.text(x + (w - 1.5) / 2, y + 13.5, lab, size=5.7, mono=True)
            x += w
        if note:
            s.text(x + 6, y + 13.5, note, size=5.9, anchor='start', fill=C['muted'])
        return x

    s.text(300, 12, 'Every object starts with a reference count and a pointer to its type (PyObject header)', size=6.8, fill=C['muted'])
    row(24, 'int 1', '28 bytes', [('ob_refcnt', 8, 'hdr'), ('ob_type', 8, 'hdr'), ('lv_tag', 8, 'val'), ('digit', 4, 'val')],
        'value in 30-bit digits')
    row(62, 'float 1.0', '24 bytes', [('ob_refcnt', 8, 'hdr'), ('ob_type', 8, 'hdr'), ('double', 8, 'val')], 'a boxed C double')
    row(100, 'tuple (1,2,3)', '72 bytes', [('GC links', 16, 'gc'), ('ob_refcnt', 8, 'hdr'), ('ob_type', 8, 'hdr'),
                                           ('ob_size', 8, 'val'), ('hash', 8, 'val'), ('*', 8, 'ptr'), ('*', 8, 'ptr'), ('*', 8, 'ptr')], '')
    xe = row(144, 'list [1,2,3]', '56 + 32 bytes', [('GC links', 16, 'gc'), ('ob_refcnt', 8, 'hdr'), ('ob_type', 8, 'hdr'),
                                                   ('ob_size', 8, 'val'), ('ob_item', 8, 'ptr'), ('allocated', 8, 'val')], '')
    # list item array, separate allocation
    ix = x0 + U * 2 + U * 2 + U * 3 + U * 0.5
    iy = 196
    for i, lab in enumerate(['*', '*', '*', 'spare']):
        s.rect(ix + i * U, iy, U - 1.5, 20, fill=C['amber_bg'] if i < 3 else C['paper'], stroke=C['line'], sw=0.8, rx=2)
        s.text(ix + i * U + (U - 1.5) / 2, iy + 12.5, lab, size=5.8, mono=True)
    ptr_x = x0 + U * 2 + U * 2 + U * 1 + (U - 1.5) / 2
    s.path(f'M{ptr_x},{166} L{ptr_x},{180} L{ix + 4},{180} L{ix + 4},{iy}', C['amber_d'], 1.0, arrow='a')
    s.text(ix - 8, iy + 8, 'separate item array of 8-byte pointers,', size=5.9, anchor='end', fill=C['muted'])
    s.text(ix - 8, iy + 17, 'capacity 4; grows 4 → 8 → 16 → 24 → 32', size=5.9, anchor='end', fill=C['muted'])
    s.text(x0 + U * 9 + 8, 113.5, 'items stored inline;', size=5.9, anchor='start', fill=C['muted'])
    s.text(x0 + U * 9 + 8, 122, 'hash cached (3.14)', size=5.9, anchor='start', fill=C['muted'])
    s.text(x0, 236, 'Pointers (amber) refer to other objects, here the cached int objects 1, 2, 3. GC links let the cycle collector', size=5.9, anchor='start', fill=C['muted'])
    s.text(x0, 245, 'find container objects; ints and floats cannot form cycles, so they have none. Sizes are sys.getsizeof() on CPython 3.14.6.', size=5.9, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.2 names and objects (stepper)
@fig('names')
def _():
    s = Svg(600, 170, 'f22', 'Names bind to objects: assignment never copies', svg_id='f22svg')
    s.raw('<style>#f22svg [data-step]:not(.on){opacity:0}</style>')
    code = ['a = [1, 2]', 'b = a', 'b.append(3)', 'b = b + [4]']
    s.text(20, 20, 'code', size=6.4, fill=C['muted'], anchor='start')
    for i, line in enumerate(code):
        s.g(step=str(i + 1))
        s.rect(16, 28 + i * 22, 130, 18, fill=C['amber_bg'], stroke=C['amber'], sw=0.8, rx=3)
        s.end()
        s.text(24, 40 + i * 22, line, size=7, mono=True, anchor='start')
    s.text(230, 20, 'names (in the frame)', size=6.4, fill=C['muted'])
    s.text(440, 20, 'objects (on the heap)', size=6.4, fill=C['muted'])
    s.box(205, 40, 50, 24, 'a', [], kind='idle', size=7)
    s.g(step='2 3 4')
    s.box(205, 96, 50, 24, 'b', [], kind='idle', size=7)
    s.end()
    s.g(step='1')
    s.box(380, 34, 130, 36, 'list  refcount 1', ['[1, 2]'], kind='run', size=7)
    s.end()
    s.g(step='2')
    s.box(380, 34, 130, 36, 'list  refcount 2', ['[1, 2]'], kind='run', size=7)
    s.end()
    s.g(step='3')
    s.box(380, 34, 130, 36, 'list  refcount 2', ['[1, 2, 3]'], kind='run', size=7)
    s.end()
    s.g(step='4')
    s.box(380, 34, 130, 36, 'list  refcount 1', ['[1, 2, 3]'], kind='run', size=7)
    s.box(380, 104, 130, 36, 'new list  refcount 1', ['[1, 2, 3, 4]'], kind='ok', size=7)
    s.line(255, 108, 380, 120, C['green_d'], 1.2, arrow='g')
    s.end()
    s.line(255, 52, 380, 52, C['teal'], 1.2, arrow='t')
    s.g(step='2 3')
    s.line(255, 108, 380, 62, C['teal'], 1.2, arrow='t')
    s.end()
    s.g(step='1')
    s.text(300, 160, 'The list object is created; the name a is bound to it.', size=6.4, fill=C['muted'])
    s.end()
    s.g(step='2')
    s.text(300, 160, 'b = a copies nothing: a second name now refers to the same object.', size=6.4, fill=C['muted'])
    s.end()
    s.g(step='3')
    s.text(300, 160, 'Mutation through b is visible through a: there is only one list.', size=6.4, fill=C['muted'])
    s.end()
    s.g(step='4')
    s.text(300, 160, 'b + [4] builds a new list and rebinds b; a still sees the old one.', size=6.4, fill=C['muted'])
    s.end()
    return s.render()


# ---------------------------------------------------------------- 2.4 compact dict
@fig('dict')
def _():
    s = Svg(600, 200, 'f23', 'A compact ordered dict: a small sparse index table and a dense entries array in insertion order')
    s.text(300, 12, "order = {'sku': 'ABC-1234', 'qty': 3, 'city': 'Berlin'}", size=7, mono=True)
    s.text(70, 34, 'indices (8 slots, 1 byte each)', size=6.4, fill=C['muted'])
    vals = ['–', '1', '–', '–', '0', '–', '2', '–']
    for i, v in enumerate(vals):
        s.rect(20 + i * 13, 42, 12, 20, fill=C['teal_bg'] if v != '–' else C['paper'], stroke=C['line'], sw=0.8, rx=1.5)
        s.text(26 + i * 13, 55, v, size=6.4, mono=True)
        s.text(26 + i * 13, 71, str(i), size=5.5, fill=C['muted'])
    s.text(270, 34, 'entries (dense, insertion order)', size=6.4, fill=C['muted'])
    hdr = ['#', 'hash', 'key *', 'value *']
    wx = [196, 220, 300, 380, 470]
    for j, h in enumerate(hdr):
        s.text((wx[j] + wx[j + 1]) / 2, 50, h, size=6.2, weight=600)
    rows = [('0', 'h(sku)', "'sku'", "'ABC-1234'"), ('1', 'h(qty)', "'qty'", '3'), ('2', 'h(city)', "'city'", "'Berlin'")]
    for r, row in enumerate(rows):
        y = 56 + r * 22
        for j, cell in enumerate(row):
            s.rect(wx[j], y, wx[j + 1] - wx[j] - 2, 20, fill=C['amber_bg'] if j >= 2 else C['grey_bg'], stroke=C['line'], sw=0.8, rx=1.5)
            s.text((wx[j] + wx[j + 1] - 2) / 2, y + 13, cell, size=6.2, mono=True)
    s.path('M39,62 C39,96 150,96 196,88', C['teal'], 1.1, arrow='t')
    s.text(20, 104, "order['qty']:", size=6.6, weight=600, anchor='start', mono=True)
    steps = ["1. h = hash('qty')  (str hashes are cached in the object)",
             '2. slot = h & 7 → 1  (collision: probe the next slot by a perturbed sequence)',
             '3. indices[1] = 1 → entries[1]',
             "4. entries[1].hash == h and key is 'qty' or == 'qty' → return value 3"]
    s.lines(20, 118, steps, size=6.2, anchor='start')
    s.text(20, 178, 'Iteration walks the dense entries array, which is why dicts keep insertion order (guaranteed since 3.7).', size=6, anchor='start', fill=C['muted'])
    s.text(20, 188, 'The table is resized when it is two-thirds full, so a lookup almost always touches one or two slots.', size=6, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.2 cycle collector (stepper)
@fig('gc')
def _():
    s = Svg(600, 200, 'f31', 'How the cycle collector finds unreachable cycles: subtract internal references, then mark from survivors',
            svg_id='f31svg')
    s.raw('<style>#f31svg [data-step]:not(.on){opacity:0}</style>')
    pos = {'A': (120, 70), 'B': (120, 150), 'C': (380, 70), 'D': (380, 150)}
    s.box(470, 50, 110, 40, 'module global', ['CACHE = C'], kind='idle', size=6.2)
    s.line(470, 70, 410, 70, C['muted'], 1.0, arrow='a')
    s.path('M105,94 C90,110 90,115 105,128', C['muted'], 1.0, arrow='a')
    s.path('M135,128 C150,115 150,110 135,94', C['muted'], 1.0, arrow='a')
    s.path('M365,94 C350,110 350,115 365,128', C['muted'], 1.0, arrow='a')
    s.path('M395,128 C410,115 410,110 395,94', C['muted'], 1.0, arrow='a')
    vals = {1: {'A': 1, 'B': 1, 'C': 2, 'D': 1}, 2: {'A': 0, 'B': 0, 'C': 1, 'D': 0}, 3: {'A': 0, 'B': 0, 'C': 1, 'D': 0},
            4: {'A': 0, 'B': 0, 'C': 1, 'D': 0}}
    for st in (1, 2, 3, 4):
        s.g(step=str(st))
        for k, (x, y) in pos.items():
            kind = 'idle'
            if st >= 3 and k in 'CD':
                kind = 'ok'
            if st == 4 and k in 'AB':
                kind = 'bad'
            label = ('refcount ' if st == 1 else 'gc_refs ') + str(vals[st][k])
            s.box(x - 30, y - 24, 60, 24, k, [label], kind=kind, size=5.9)
        s.end()
    s.text(250, 190, '', size=6)
    cap = {1: '1 · Start: copy each container’s reference count. A and B reference each other; nothing else references them.',
           2: '2 · For every reference between tracked objects, subtract 1 from the target. Only references from outside remain.',
           3: '3 · C still has 1 (the global), so it is reachable; everything reachable from C (here D) is reachable too.',
           4: '4 · A and B have 0 and are not reachable from a survivor: the cycle is garbage and is freed.'}
    for st, t in cap.items():
        s.g(step=str(st))
        s.text(300, 14, t, size=6.4, fill=C['ink'])
        s.end()
    s.text(250, 110, 'cycle, no outside ref', size=6, fill=C['muted'], anchor='end')
    s.text(250, 120, '(e.g. a deleted parent ↔ child)', size=6, fill=C['muted'], anchor='end')
    return s.render()


# ---------------------------------------------------------------- 4.1 value stack stepper
@fig('stack')
def _():
    s = Svg(600, 196, 'f41', 'The eval loop executing the body of a for loop on the frame’s value stack', svg_id='f41svg')
    s.raw('<style>#f41svg [data-step]:not(.on){opacity:0}</style>')
    instr = ['FOR_ITER_LIST', 'STORE_FAST x', 'LOAD_FAST_BORROW_LOAD_FAST_BORROW (total, x)', 'BINARY_OP_ADD_INT (+=)',
             'STORE_FAST total', 'JUMP_BACKWARD']
    s.text(20, 18, 'bytecode of: for x in xs: total += x', size=6.4, fill=C['muted'], anchor='start')
    for i, ins in enumerate(instr):
        s.g(step=str(i + 1))
        s.rect(14, 26 + i * 22, 250, 18, fill=C['amber_bg'], stroke=C['amber'], sw=0.8, rx=3)
        s.end()
        s.text(22, 38 + i * 22, ins, size=6.4, mono=True, anchor='start')
    s.text(350, 18, 'locals (fast slots)', size=6.4, fill=C['muted'])
    s.text(510, 18, 'value stack', size=6.4, fill=C['muted'])
    states = {1: ('1', '–', ['list_iterator', '2']), 2: ('1', '2', ['list_iterator']), 3: ('1', '2', ['list_iterator', '1', '2']),
              4: ('1', '2', ['list_iterator', '3']), 5: ('3', '2', ['list_iterator']), 6: ('3', '2', ['list_iterator'])}
    for st, (tot, x, stack) in states.items():
        s.g(step=str(st))
        for j, (nm, v) in enumerate([('xs', '[1, 2, 5]'), ('total', tot), ('x', x)]):
            s.rect(300, 28 + j * 24, 46, 20, fill=C['grey_bg'], stroke=C['line'], sw=0.8, rx=2)
            s.text(323, 41 + j * 24, nm, size=6.4, mono=True)
            s.rect(350, 28 + j * 24, 70, 20, fill=C['paper'], stroke=C['line'], sw=0.8, rx=2)
            s.text(385, 41 + j * 24, v, size=6.4, mono=True)
        for j, v in enumerate(stack):
            y = 120 - j * 22
            s.rect(460, y, 100, 20, fill=C['teal_bg'], stroke=C['teal'], sw=0.8, rx=2)
            s.text(510, y + 13, v, size=6.4, mono=True)
        s.end()
    s.line(456, 142, 564, 142, C['ink'], 1.0)
    s.text(510, 152, 'bottom', size=5.8, fill=C['muted'])
    caps = {1: 'FOR_ITER_LIST asks the iterator for the next item (2) and pushes it. Specialised: the iterator is known to be a list iterator.',
            2: 'STORE_FAST pops the item into the local slot x: an array index in the frame, no dictionary lookup.',
            3: 'A super-instruction pushes total and x in one dispatch; "borrow" means no reference-count increment.',
            4: 'BINARY_OP_ADD_INT pops two ints, adds them, pushes a new int object (3). A guard checks both really are ints.',
            5: 'STORE_FAST total pops the result into total; the old int object loses a reference.',
            6: 'JUMP_BACKWARD returns to FOR_ITER. Backward jumps also check the eval breaker: GIL drop requests, signals, pending calls.'}
    for st, t in caps.items():
        s.g(step=str(st))
        words = t.split(' ')
        l1, l2 = [], []
        for w in words:
            (l1 if not l2 and len(' '.join(l1 + [w])) < 105 else l2).append(w)
        s.text(300, 176, ' '.join(l1), size=6.3)
        s.text(300, 186, ' '.join(l2), size=6.3)
        s.end()
    return s.render()


# ---------------------------------------------------------------- 4.2 specialisation
@fig('specialise')
def _():
    s = Svg(600, 152, 'f42', 'The specialising adaptive interpreter: an instruction rewrites itself for the types it sees')
    s.box(14, 40, 140, 52, 'BINARY_OP (generic)', ['works for any types;', 'counts executions'], kind='idle', size=6.2)
    s.box(222, 40, 150, 52, 'specialise', ['look at the operands seen:', 'int + int → pick the int form'], kind='work', size=6.2)
    s.box(440, 40, 146, 52, 'BINARY_OP_ADD_INT', ['guard: both exact ints?', 'yes → fast C add, no lookup'], kind='ok', size=6.2)
    s.line(154, 66, 222, 66, C['teal'], 1.1, arrow='t')
    s.text(188, 60, 'warm', size=6, fill=C['muted'])
    s.line(372, 66, 440, 66, C['teal'], 1.1, arrow='t')
    s.text(406, 60, 'rewrite', size=6, fill=C['muted'])
    s.path('M513,92 C513,135 84,135 84,92', C['red'], 1.0, arrow='r', dash='4 2')
    s.text(300, 144, 'guard fails repeatedly (a float arrives) → back to the generic form, try again later', size=6.2, fill=C['red'])
    s.text(300, 16, 'Other families: LOAD_ATTR_INSTANCE_VALUE, LOAD_GLOBAL_MODULE, CALL_PY_EXACT_ARGS, FOR_ITER_LIST, COMPARE_OP_INT',
           size=6.2, fill=C['muted'])
    s.text(300, 28, 'Inline caches next to the instruction hold what the guard checks (type version, dict keys version, index)',
           size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.2 generator timeline
@fig('generator')
def _():
    s = Svg(600, 150, 'f51', 'A generator and its caller take turns on one thread: next() resumes the frame, yield suspends it')
    tl = Timeline(s, ['caller: for row in rows', 'generator frame: read_rows()'], x0=150, y0=26, lane_h=24, gap=16,
                  t0=0, t1=10, x1=585)
    tl.seg(0, 0, 0.8, 'next', kind='run', size=6)
    tl.seg(1, 0.8, 2.4, 'read line, parse', kind='work', size=6)
    tl.seg(0, 2.4, 4.0, 'use row 1', kind='run', size=6)
    tl.seg(1, 4.0, 5.4, 'read, parse', kind='work', size=6)
    tl.seg(0, 5.4, 7.0, 'use row 2', kind='run', size=6)
    tl.seg(1, 7.0, 8.0, 'EOF: return', kind='work', size=6)
    tl.seg(0, 8.0, 9.4, 'loop ends', kind='run', size=6)
    tl.arrow(0, 0.8, 1, 0.8, 't')
    tl.arrow(1, 2.4, 0, 2.4, 'a', 'yield row')
    tl.arrow(0, 4.0, 1, 4.0, 't', 'next()')
    tl.arrow(1, 5.4, 0, 5.4, 'a', 'yield row')
    tl.arrow(0, 7.0, 1, 7.0, 't', 'next()')
    tl.arrow(1, 8.0, 0, 8.0, 'r', 'StopIteration')
    s.text(300, 122, 'Between yields the generator frame (locals, instruction pointer, open file) sits on the heap, suspended.',
           size=6.3, fill=C['muted'])
    s.text(300, 133, 'Only one row exists at a time, so a 10 GB file streams through in constant memory.', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 6.4 attribute lookup
@fig('lookup')
def _():
    s = Svg(600, 250, 'f61', 'How obj.attr is resolved by object.__getattribute__: data descriptors, instance dict, non-data descriptors')
    s.box(200, 8, 200, 30, 'obj.attr', ["type(obj).__getattribute__(obj, 'attr')"], kind='idle', size=6)
    s.box(190, 52, 220, 30, '1 · search type(obj).__mro__ for "attr"', ['result: D (class attribute) or nothing'], kind='work', size=6)
    s.line(300, 38, 300, 52, C['muted'], 1.0, arrow='a')
    s.box(190, 98, 220, 30, '2 · D is a data descriptor?', ['type(D) defines __set__ or __delete__'], kind='wait', size=6)
    s.line(300, 82, 300, 98, C['muted'], 1.0, arrow='a')
    s.box(440, 98, 150, 30, 'return D.__get__(obj, type)', ['property, __slots__ member'], kind='ok', size=6)
    s.line(410, 113, 440, 113, C['green_d'], 1.0, arrow='g')
    s.text(425, 108, 'yes', size=5.8, fill=C['green_d'])
    s.box(190, 144, 220, 30, "3 · 'attr' in obj.__dict__ ?", ['instance attributes (inline values in 3.13+)'], kind='wait', size=6)
    s.line(300, 128, 300, 144, C['muted'], 1.0, arrow='a')
    s.text(308, 139, 'no', size=5.8, fill=C['muted'], anchor='start')
    s.box(440, 144, 150, 30, 'return obj.__dict__[attr]', ['plain data attribute'], kind='ok', size=6)
    s.line(410, 159, 440, 159, C['green_d'], 1.0, arrow='g')
    s.text(425, 154, 'yes', size=5.8, fill=C['green_d'])
    s.box(190, 190, 220, 30, '4 · D found? (non-data descriptor or value)', ['functions, classmethod, staticmethod'], kind='wait', size=6)
    s.line(300, 174, 300, 190, C['muted'], 1.0, arrow='a')
    s.text(308, 185, 'no', size=5.8, fill=C['muted'], anchor='start')
    s.box(440, 190, 150, 30, 'D.__get__(obj, type) or D', ['function → bound method'], kind='ok', size=6)
    s.line(410, 205, 440, 205, C['green_d'], 1.0, arrow='g')
    s.text(425, 200, 'yes', size=5.8, fill=C['green_d'])
    s.box(10, 190, 150, 30, 'AttributeError', ['…unless the class defines', '__getattr__ (the fallback)'], kind='bad', size=6)
    s.line(190, 205, 160, 205, C['red'], 1.0, arrow='r')
    s.text(175, 200, 'no', size=5.8, fill=C['red'])
    s.text(14, 110, 'Data descriptors beat the', size=6, anchor='start', fill=C['muted'])
    s.text(14, 119, 'instance dict; the instance', size=6, anchor='start', fill=C['muted'])
    s.text(14, 128, 'dict beats methods. That is', size=6, anchor='start', fill=C['muted'])
    s.text(14, 137, 'why obj.method = f shadows', size=6, anchor='start', fill=C['muted'])
    s.text(14, 146, 'a method but not a property.', size=6, anchor='start', fill=C['muted'])
    s.text(300, 240, 'Specialised LOAD_ATTR instructions cache the outcome per type version, so steady-state lookups skip most of this.',
           size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 GIL handoff (static)
@fig('gilhandoff')
def _():
    s = Svg(600, 150, 'f71', 'GIL handoff between two CPU-bound threads: the waiter asks after the switch interval, the holder drops at the next eval-breaker check')
    tl = Timeline(s, ['thread 1', 'thread 2', 'GIL'], x0=70, y0=20, lane_h=20, gap=10, t0=0, t1=16, x1=585)
    tl.seg(0, 0, 5.3, 'running Python (holds GIL)', kind='run', size=6)
    tl.seg(1, 0, 5.3, 'waits on the GIL condition variable (5 ms timeout)', kind='wait', size=6)
    tl.seg(0, 5.3, 10.6, 'waiting', kind='wait', size=6)
    tl.seg(1, 5.3, 10.6, 'running Python (holds GIL)', kind='run', size=6)
    tl.seg(0, 10.6, 16, 'running', kind='run', size=6)
    tl.seg(1, 10.6, 16, 'waiting', kind='wait', size=6)
    tl.seg(2, 0, 5.3, 'T1', kind='idle', size=6)
    tl.seg(2, 5.3, 10.6, 'T2', kind='idle', size=6)
    tl.seg(2, 10.6, 16, 'T1', kind='idle', size=6)
    tl.mark(1, 5.0, '', color=C['amber_d'], above=True, size=6)
    s.text(tl.x(5.0) - 4, tl.y(1) - 3, 'wait times out: set drop request', size=6, anchor='end', fill=C['amber_d'])
    tl.arrow(0, 5.3, 1, 5.3, 't')
    tl.axis([0, 5, 10, 15], 'ms')
    s.text(300, 132, 'Blocking I/O, time.sleep() and well-behaved C extensions release the GIL immediately, without waiting for a request.',
           size=6.2, fill=C['muted'])
    s.text(300, 142, 'sys.getswitchinterval() = 0.005 s by default.', size=6.2, fill=C['muted'])
    return s.render()


FIGS['gil-sim'] = dyn(600, 240, 'f72', 'Simulated threads under the GIL or free-threaded: which thread runs, waits or does I/O over 40 ms', 'gil-dyn')


# ---------------------------------------------------------------- 8.1 event loop anatomy
@fig('eventloop')
def _():
    s = Svg(600, 230, 'f81', 'Anatomy of the asyncio event loop: ready queue, timers, selector and tasks wrapping coroutines')
    s.box(200, 12, 200, 40, '1 · run ready callbacks', ['each one: task.__step → coro.send(None)', 'runs until the next await that blocks'], kind='run', size=6)
    s.box(420, 92, 168, 40, '2 · how long may we sleep?', ['0 if ready queue non-empty, else', 'time to the earliest timer (heap)'], kind='work', size=6)
    s.box(200, 168, 200, 44, '3 · selector.select(timeout)', ['epoll_wait / kqueue / IOCP:', 'the only place the thread sleeps'], kind='wait', size=6)
    s.box(12, 92, 168, 40, '4 · schedule what is due', ['ready sockets → their callbacks;', 'expired timers → their callbacks'], kind='work', size=6)
    s.path('M400,32 C470,32 504,60 504,92', C['teal'], 1.1, arrow='t')
    s.path('M504,132 C504,170 450,190 400,190', C['teal'], 1.1, arrow='t')
    s.path('M200,190 C140,190 96,170 96,132', C['teal'], 1.1, arrow='t')
    s.path('M96,92 C96,60 140,32 200,32', C['teal'], 1.1, arrow='t')
    s.box(222, 72, 156, 72, 'Task(coro)', ['a coroutine plus its driver;', 'await fut: task parks, adds', 'a done-callback to fut;', 'fut done → task back in', 'ready queue'], kind='idle', size=5.9)
    s.text(300, 224, 'One thread, one loop: while a callback runs, nothing else in this loop runs. That is the whole contract.',
           size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 8.4 async timelines (tabs)
def _async_tl(blocking):
    s = Svg(600, 152, 'f82' + ('b' if blocking else 'a'),
            'Three requests on one event loop ' + ('where one handler makes a blocking call' if blocking else 'where every wait is an await'))
    tl = Timeline(s, ['request A', 'request B', 'request C', 'loop thread'], x0=80, y0=16, lane_h=18, gap=7, t0=0, t1=40, x1=585)
    if not blocking:
        tl.seg(0, 0, 2, 'parse', kind='run', size=5.8); tl.seg(0, 2, 22, 'await db.fetch()', kind='idle', size=5.8); tl.seg(0, 22, 24, 'reply', kind='run', size=5.8)
        tl.seg(1, 2, 4, 'parse', kind='run', size=5.8); tl.seg(1, 4, 24, 'await db.fetch()', kind='idle', size=5.8); tl.seg(1, 24, 26, 'reply', kind='run', size=5.8)
        tl.seg(2, 4, 6, 'parse', kind='run', size=5.8); tl.seg(2, 6, 26, 'await http.get()', kind='idle', size=5.8); tl.seg(2, 26, 28, 'reply', kind='run', size=5.8)
        for a, b, l in [(0, 2, 'A'), (2, 4, 'B'), (4, 6, 'C'), (22, 24, 'A'), (24, 26, 'B'), (26, 28, 'C')]:
            tl.seg(3, a, b, l, kind='run', size=5.8)
        tl.seg(3, 6, 22, 'epoll_wait: idle, all three waits overlap', kind='wait', size=5.8)
        s.text(300, 144, 'All three finish by 28 ms: waits overlap because each await hands the thread back to the loop.', size=6.2, fill=C['muted'])
    else:
        tl.seg(0, 0, 2, 'parse', kind='run', size=5.8); tl.seg(0, 2, 22, 'await db.fetch()', kind='idle', size=5.8)
        tl.seg(0, 22, 32, 'ready, but loop blocked', kind='bad', size=5.8); tl.seg(0, 32, 34, 'reply', kind='run', size=5.8)
        tl.seg(1, 2, 4, 'parse', kind='run', size=5.8); tl.seg(1, 4, 32, 'requests.get(): blocks the thread', kind='bad', size=5.8)
        tl.seg(1, 32, 34, 'reply', kind='run', size=5.8)
        tl.seg(2, 0, 32, 'connection accepted, not even parsed', kind='wait', size=5.8); tl.seg(2, 34, 36, 'parse', kind='run', size=5.8)
        tl.seg(3, 0, 2, 'A', kind='run', size=5.8); tl.seg(3, 2, 32, 'stuck inside B’s synchronous call', kind='bad', size=5.8)
        tl.seg(3, 32, 36, 'A, B, C', kind='run', size=5.8)
        s.text(300, 144, 'One synchronous call freezes every request on this loop; the measured case: 5 × time.sleep(0.2) took 1.00 s, not 0.20 s.', size=6.2, fill=C['muted'])
    tl.axis([0, 10, 20, 30, 40], 'ms')
    return s.render()


FIGS['async-good'] = _async_tl(False)
FIGS['async-bad'] = _async_tl(True)


# ---------------------------------------------------------------- 10.1 list vs array
@fig('listarray')
def _():
    s = Svg(600, 214, 'f101', 'A Python list of floats is an array of pointers to boxed objects; a NumPy array is one contiguous buffer')
    s.text(14, 18, 'list of 1,000,000 floats: 8.4 MB of pointers + 1,000,000 × 24-byte float objects = 32.4 MB', size=6.6, weight=600, anchor='start')
    s.box(14, 28, 70, 40, 'list', ['ob_item'], kind='idle', size=6.2)
    for i in range(6):
        s.rect(100 + i * 34, 36, 32, 22, fill=C['amber_bg'], stroke=C['line'], sw=0.8, rx=2)
        s.text(116 + i * 34, 50, '*', size=6.5, mono=True)
    s.line(84, 47, 100, 47, C['amber_d'], 1.0, arrow='a')
    s.text(318, 50, '…', size=8)
    objx = [120, 220, 300, 400, 470, 540]
    objy = [92, 104, 88, 100, 92, 106]
    for i in range(6):
        x, y = objx[i], objy[i]
        s.rect(x - 22, y, 44, 22, fill=C['teal_bg'], stroke=C['line'], sw=0.8, rx=2)
        s.text(x, y + 9, f'float {i}.0', size=5.6)
        s.text(x, y + 17.5, 'rc · type · val', size=5, fill=C['muted'])
        s.line(116 + i * 34, 58, x, y, C['amber_d'], 0.8, arrow='a')
    s.text(14, 160, 'np.ndarray float64: header (dtype, shape, strides, data pointer) + one 8,000,000-byte buffer = 8.0 MB', size=6.6, weight=600, anchor='start')
    s.box(14, 168, 70, 36, 'ndarray', ['data'], kind='idle', size=6.2)
    for i in range(12):
        s.rect(100 + i * 38, 174, 36, 22, fill=C['green_bg'], stroke=C['line'], sw=0.8, rx=2)
        s.text(118 + i * 38, 188, f'{i}.0', size=6.2, mono=True)
    s.line(84, 185, 100, 185, C['green_d'], 1.0, arrow='g')
    s.text(570, 188, '…', size=8)
    s.text(300, 143, 'every element: a pointer chase, a type check, a refcount; scattered in memory', size=6.2, fill=C['red'])
    return s.render()


FIGS['np-strides'] = dyn(600, 210, 'f103', 'A 3 by 4 int32 array buffer and the view or copy produced by a chosen indexing expression', 'np-dyn')


# ---------------------------------------------------------------- 11.1 binding call path
@fig('binding')
def _():
    s = Svg(600, 170, 'f111', 'What happens in one call through a pybind11 binding: argument conversion, GIL release, C++ work, result wrapping')
    xs = [8, 124, 240, 356, 472]
    items = [('Python', ['out = imglib.blur(img)', 'a normal call'], 'idle'),
             ('pybind11 dispatcher', ['match overload, convert args:', 'buffer protocol → array_t'], 'work'),
             ('gil_scoped_release', ['other Python threads', 'may run from here'], 'wait'),
             ('C++ box_blur_fast', ['raw uint8_t* loops,', 'no Python objects touched'], 'run'),
             ('back to Python', ['GIL reacquired; result', 'returned as a new ndarray'], 'ok')]
    for x, (t, rows, k) in zip(xs, items):
        s.box(x, 30, 110, 50, t, rows, kind=k, size=6)
    for a, b in zip(xs[:-1], xs[1:]):
        s.line(a + 110, 55, b, 55, C['teal'], 1.1, arrow='t')
    s.text(300, 16, 'measured on CPython 3.14.6, pybind11 3.1: about 0.6 µs fixed cost per call; 2.3 ms of work for a 1080p image', size=6.4, fill=C['muted'])
    s.box(124, 102, 226, 52, 'img not C-contiguous uint8?', ['forcecast makes a temporary copy first:', 'correct, but a hidden O(n) cost.', 'Pass np.ascontiguousarray(img) knowingly.'],
          kind='bad', size=5.9)
    s.line(179, 80, 179, 102, C['red'], 0.9, arrow='r', dash='3 2')
    s.box(372, 102, 216, 52, 'Zero-copy in, new array out', ['C++ reads NumPy’s buffer through a', 'pointer; the output buffer is allocated', 'by pybind11 and owned by Python'],
          kind='ok', size=5.9)
    return s.render()


# ---------------------------------------------------------------- 12.1 venv and sys.path
@fig('venv')
def _():
    s = Svg(600, 210, 'f121', 'A virtual environment is a directory with a pyvenv.cfg file; the interpreter finds it and changes sys.path')
    tree = ['.venv/', '├─ pyvenv.cfg      home = /usr/bin, version = 3.14.6', '├─ bin/', '│  ├─ python → /usr/bin/python3.14  (symlink)',
            '│  ├─ activate        (only edits PATH and the prompt)', '│  └─ csvstat         (console script from the wheel)', '└─ lib/python3.14/site-packages/',
            '   ├─ typer/ …  rich/ …  click/ …', '   └─ csvstat-0.1.0.dist-info/']
    s.text(14, 16, 'Layout on disk', size=6.8, weight=600, anchor='start')
    for i, t in enumerate(tree):
        s.text(14, 32 + i * 11, t.replace(' ', NB), size=6.1, mono=True, anchor='start')
    s.text(410, 16, 'sys.path when .venv/bin/python starts', size=6.8, weight=600)
    rows = [('1', 'directory of the script (or cwd for -m, -c)', 'idle'), ('2', 'PYTHONPATH entries, if set', 'idle'),
            ('3', 'stdlib of the base interpreter: /usr/lib/python3.14', 'work'), ('4', '.venv/lib/python3.14/site-packages', 'run')]
    for i, (n, t, k) in enumerate(rows):
        s.box(330, 26 + i * 30, 256, 24, None, [f'{n}. {t}'], kind=k, size=6.1, align='start')
    s.text(458, 152, 'import x: the first entry whose finder knows x wins;', size=6.1, fill=C['muted'])
    s.text(458, 162, 'the module object is then cached in sys.modules', size=6.1, fill=C['muted'])
    s.text(300, 192, 'At start-up the interpreter looks for pyvenv.cfg next to (or one level above) its executable; if found, site-packages', size=6.1, fill=C['muted'])
    s.text(300, 202, 'comes from the venv instead of the system. Nothing else is isolated: same interpreter binary, same OS, same C libraries.', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 13.1 ASGI deployment
@fig('asgi')
def _():
    s = Svg(600, 220, 'f131', 'Request path of a FastAPI service: reverse proxy, ASGI server worker processes with one event loop each, app, database')
    s.box(8, 80, 70, 40, 'clients', ['HTTP/1.1, 2', 'TLS'], kind='idle', size=6)
    s.box(96, 76, 92, 48, 'reverse proxy', ['nginx / ingress / LB', 'TLS, slow clients,', 'static files'], kind='idle', size=5.9)
    s.line(78, 100, 96, 100, C['muted'], 1.0, arrow='a')
    for i, y in enumerate([24, 92, 160]):
        s.rect(214, y - 6, 268, 52, fill=C['grey_bg'], stroke=C['line'], sw=0.8, rx=5)
        s.text(222, y + 3, f'worker process {i + 1} (uvicorn)', size=5.9, anchor='start', fill=C['muted'])
        s.box(222, y + 8, 84, 32, 'event loop', ['HTTP parsing →', 'ASGI scope'], kind='run', size=5.7)
        s.box(312, y + 8, 82, 32, 'FastAPI app', ['route, Depends(),', 'Pydantic validate'], kind='work', size=5.7)
        s.box(400, y + 8, 76, 32, 'async def', ['await db / http'], kind='run', size=5.7)
        s.line(306, y + 24, 312, y + 24, C['teal'], 0.9, arrow='t')
        s.line(394, y + 24, 400, y + 24, C['teal'], 0.9, arrow='t')
        s.line(188, 100, 214, y + 20, C['muted'], 0.9, arrow='a')
    s.box(500, 40, 92, 52, 'thread pool', ['plain def endpoints', 'run here (40 threads', 'by default)'], kind='wait', size=5.8)
    s.box(500, 112, 92, 52, 'PostgreSQL', ['async driver,', 'connection pool', 'per worker'], kind='idle', size=5.8)
    s.line(482, 116, 500, 132, C['muted'], 0.9, arrow='a')
    s.line(482, 98, 500, 74, C['amber_d'], 0.9, arrow='a', dash='3 2')
    s.text(300, 216, 'Processes give parallelism across cores (one per core is the usual start); the loop in each gives concurrency across connections.',
           size=6.1, fill=C['muted'])
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
