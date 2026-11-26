"""Figures for ch/programming-languages.html. Numbers come from experiments/*/ *_output.txt."""
import math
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


# ---------------------------------------------------------------- 1.3 lineage
@fig('lineage')
def _():
    s = Svg(600, 300, 'f11', 'Timeline of programming languages from 1955 to 2025 in seven families, with arrows for the main influences')
    X = lambda y: 118 + (y - 1955) * (472 / 70)
    lanes = ['Lisp family', 'Functional (ML)', 'Object-oriented', 'Systems (C line)', 'Managed (VM)',
             'Scripting and web', 'Concurrency']
    Y = lambda i: 34 + i * 36
    for i, name in enumerate(lanes):
        s.rect(8, Y(i) - 11, 584, 22, fill=C['grey_bg'] if i % 2 == 0 else C['paper'], stroke='none', rx=2)
        s.text(14, Y(i) + 2.4, name, size=6.6, weight=600, anchor='start', fill=C['muted'])
    for yr in range(1960, 2030, 10):
        s.line(X(yr), 20, X(yr), 278, C['line'], 0.5, dash='2 3')
        s.text(X(yr), 290, str(yr), size=6.2, fill=C['muted'])
    langs = [  # lane, name, year, label above?
        (0, 'Lisp', 1958, 1), (0, 'Scheme', 1975, 1), (0, 'Common Lisp', 1984, 0), (0, 'Clojure', 2007, 1),
        (1, 'ML', 1973, 1), (1, 'Haskell', 1990, 1), (1, 'OCaml', 1996, 0), (1, 'F#', 2005, 1),
        (2, 'Simula', 1967, 1), (2, 'Smalltalk', 1972, 0),
        (3, 'C', 1972, 1), (3, 'C++', 1985, 1), (3, 'Go', 2009, 1), (3, 'Rust', 2015, 0), (3, 'Zig', 2016, 1),
        (4, 'Java', 1995, 1), (4, 'C#', 2000, 0), (4, 'Scala', 2004, 1), (4, 'Kotlin', 2016, 1), (4, 'Swift', 2014, 0),
        (5, 'Python', 1991, 1), (5, 'JavaScript', 1995, 0),
        (5, 'TypeScript', 2012, 1),
        (6, 'CSP (theory)', 1978, 1), (6, 'Erlang', 1986, 0), (6, 'Elixir', 2012, 1),
    ]
    pos = {}
    for lane, name, yr, above in langs:
        x, y = X(yr), Y(lane)
        pos[name] = (x, y)
        s.circle(x, y, 3.2, fill=C['teal'], stroke=C['teal_d'], sw=0.7)
        s.text(x, y - 5.5 if above else y + 10.5, f'{name} {yr}', size=5.9, fill=C['ink'])
    infl = [('Simula', 'C++'), ('ML', 'Rust'), ('C++', 'Rust'), ('Haskell', 'Rust'), ('C', 'Go'),
            ('CSP (theory)', 'Go'), ('Scheme', 'JavaScript'), ('Smalltalk', 'Java'), ('Java', 'Kotlin'),
            ('JavaScript', 'TypeScript'), ('Erlang', 'Elixir'), ('Lisp', 'Scheme')]
    for a, b in infl:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        if y1 == y2:
            continue
        dy = 4 if y2 > y1 else -4
        s.line(x1, y1 + dy, x2, y2 - dy, C['amber'], 0.7, arrow='m', dash='3 2')
    return s.render()


# ---------------------------------------------------------------- 2.1 pipelines
@fig('pipelines')
def _():
    s = Svg(600, 262, 'f21', 'Three ways from source code to running machine code: ahead-of-time compilation, a bytecode interpreter, and a virtual machine with a JIT compiler')
    s.line(236, 14, 236, 252, C['muted'], 0.8, dash='4 3')
    s.text(120, 14, 'build time (developer machine, CI)', size=6.4, fill=C['muted'])
    s.text(420, 14, 'run time (on the server, phone, browser)', size=6.4, fill=C['muted'])
    rows = [
        ('Ahead-of-time (AOT)', 'C, C++, Rust, Go, Swift', 30),
        ('Interpreter', 'CPython, Ruby, Guile, Bash', 106),
        ('VM + JIT', 'Java, Kotlin, C#, JavaScript', 176),
    ]
    for title, ex, y in rows:
        s.text(10, y + 6, title, size=7, weight=700, anchor='start')
        s.text(10, y + 15, ex, size=5.9, anchor='start', fill=C['muted'])
    # AOT
    y = 38
    s.box(10, y + 14, 50, 26, 'source', ['.c .rs .go'], kind='idle', size=5.8)
    s.box(78, y + 8, 82, 38, 'compiler', ['parse, type-check,', 'optimise, codegen'], kind='work', size=5.8)
    s.box(176, y + 14, 50, 26, 'binary', ['machine code'], kind='ok', size=5.8)
    s.line(60, y + 27, 78, y + 27, C['muted'], 1, arrow='a')
    s.line(160, y + 27, 176, y + 27, C['muted'], 1, arrow='a')
    s.box(262, y + 14, 74, 26, 'OS loader', ['map file, link libs'], kind='idle', size=5.8)
    s.box(356, y + 14, 70, 26, 'CPU', ['runs it directly'], kind='run', size=5.8)
    s.line(226, y + 27, 262, y + 27, C['muted'], 1, arrow='a')
    s.line(336, y + 27, 356, y + 27, C['muted'], 1, arrow='a')
    s.lines(440, y + 16, ['Fast from the first instruction;', 'all optimisation decided before', 'the program sees real data.'], size=5.9, anchor='start', fill=C['ink'])
    # Interpreter
    y = 114
    s.box(10, y + 14, 50, 26, 'source', ['.py .rb .scm'], kind='idle', size=5.8)
    s.box(262, y + 8, 80, 38, 'bytecode compiler', ['at start-up', '(cached .pyc)'], kind='work', size=5.8)
    s.line(60, y + 27, 262, y + 27, C['muted'], 1, arrow='a')
    s.text(150, y + 23, 'ship the source', size=5.8, fill=C['muted'])
    s.box(358, y + 8, 76, 38, 'interpreter loop', ['fetch opcode,', 'dispatch, repeat'], kind='wait', size=5.8)
    s.line(342, y + 27, 358, y + 27, C['muted'], 1, arrow='a')
    s.lines(446, y + 16, ['Every operation pays for dispatch', 'and dynamic type checks: about', '10–50× slower on tight loops.'], size=5.9, anchor='start')
    # VM + JIT
    y = 184
    s.box(10, y + 14, 50, 26, 'source', ['.java .ts'], kind='idle', size=5.8)
    s.box(78, y + 14, 70, 26, 'javac / tsc', ['to bytecode or JS'], kind='work', size=5.8)
    s.box(166, y + 14, 60, 26, 'bytecode', ['.class, .js'], kind='ok', size=5.8)
    s.line(60, y + 27, 78, y + 27, C['muted'], 1, arrow='a')
    s.line(148, y + 27, 166, y + 27, C['muted'], 1, arrow='a')
    s.box(250, y + 4, 74, 26, 'interpreter', ['+ profile counters'], kind='wait', size=5.8)
    s.box(250, y + 38, 74, 26, 'JIT compiler', ['hot code only'], kind='work', size=5.8)
    s.box(344, y + 38, 74, 26, 'machine code', ['in memory, speculative'], kind='run', size=5.8)
    s.line(226, y + 27, 250, y + 17, C['muted'], 1, arrow='a')
    s.line(287, y + 30, 287, y + 38, C['teal'], 1, arrow='t')
    s.text(300, y + 36, 'hot', size=5.6, fill=C['teal_d'], anchor='start')
    s.line(324, y + 51, 344, y + 51, C['teal'], 1, arrow='t')
    s.path(f'M381 {y + 38} C381 {y + 18} 340 {y + 14} 324 {y + 16}', C['red'], 0.9, arrow='r', dash='3 2')
    s.text(384, y + 24, 'deoptimise', size=5.6, fill=C['red'], anchor='start')
    s.lines(446, y + 10, ['Starts slow, then compiles the hot', 'paths using what it has seen at', 'run time (types, branch counts).', 'Wrong guess: fall back, recompile.'], size=5.9, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 2.3 tiers
def hbar_log(s, x0, y0, w, rows, lo, hi, unit, title, bar_h=11, gap=4, label_w=118, fmt=None):
    """Horizontal log-scale bars. rows: (label, value, kind)."""
    xa = x0 + label_w
    L = lambda v: xa + (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (w - label_w)
    s.text(x0, y0 - 6, title, size=6.8, weight=700, anchor='start')
    y = y0
    for lab, v, kind in rows:
        fill, stroke, tc = KIND[kind]
        s.text(xa - 4, y + bar_h - 2.6, lab, size=6, anchor='end')
        s.rect(xa, y, max(1.5, L(v) - xa), bar_h, fill=fill, stroke=stroke, sw=0.8, rx=2)
        s.text(L(v) + 3, y + bar_h - 2.6, fmt(v) if fmt else f'{v:g}', size=5.9, anchor='start', fill=tc, weight=600)
        y += bar_h + gap
    k = lo
    while k <= hi * 1.0001:
        s.line(L(k), y0 - 2, L(k), y, C['line'], 0.5, dash='2 2')
        s.text(L(k), y + 8, f'{k:g}', size=5.7, fill=C['muted'])
        k *= 10
    s.text(xa + (w - label_w) / 2, y + 17, unit, size=5.9, fill=C['muted'])
    return y + 17


@fig('tiers')
def _():
    s = Svg(600, 200, 'f22', 'Bar chart of milliseconds per iteration of the same loop: CPython 46, Node interpreter only 35, Node baseline compiler 26, Java interpreter only 22, Java C1 3.7, Node optimising JIT 4.3, gcc -O2 2.9, Java C2 2.85')
    rows = [('CPython 3.13 (interpreter)', 46.0, 'wait'), ('Node --jitless (Ignition)', 35.2, 'wait'),
            ('Node, baseline JIT (Sparkplug)', 26.1, 'lock'), ('Java -Xint (interpreter)', 22.0, 'wait'),
            ('Node default (TurboFan)', 4.30, 'run'), ('Java C1 only', 3.71, 'lock'),
            ('gcc -O2 (ahead of time)', 2.94, 'work'), ('Java default (C2)', 2.85, 'run')]
    hbar_log(s, 10, 22, 420, rows, 1, 100, 'ms per iteration over 1 M integers (median of iterations 11–40, log scale)',
             'Same loop, different execution engines', label_w=132)
    s.rect(446, 16, 146, 60, fill=C['grey_bg'], stroke=C['line'])
    s.text(519, 27, 'Legend', size=6.4, weight=700)
    for i, (k, t) in enumerate([('wait', 'interpreter'), ('lock', 'baseline / quick JIT'), ('run', 'optimising JIT'), ('work', 'AOT compiler')]):
        f, st, _ = KIND[k]
        s.rect(454, 36 + i * 9.5, 10, 6.5, fill=f, stroke=st, sw=0.7, rx=1)
        s.text(468, 41.5 + i * 9.5, t, size=5.9, anchor='start')
    s.lines(446, 98, ['First iteration (cold):', 'Java 14.0 ms, Node 7.7 ms,', 'then 2.9 and 4.1 ms from', 'iteration 2–3 on. The JIT', 'compiled the loop while it', 'was running (on-stack', 'replacement).'], size=6, anchor='start', fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 3.1 memory strategies
@fig('memstrategies')
def _():
    s = Svg(600, 196, 'f31', 'When an object is freed under four memory strategies: manual free, scope-based ownership, reference counting and tracing garbage collection')
    lanes = ['Manual (C)', 'Ownership (C++ RAII, Rust)', 'Reference counting', 'Tracing GC']
    tl = Timeline(s, lanes, x0=118, y0=22, lane_h=26, gap=12, t0=0, t1=10, x1=430, label_w=110)
    tl.seg(0, 1, 5, 'in use', 'run')
    tl.mark(0, 5, 'free(p): you decide', C['ink'])
    tl.seg(1, 1, 5, 'in use', 'run')
    tl.mark(1, 5.6, 'owner leaves scope', C['teal_d'])
    tl.seg(1, 5, 5.6, '', 'idle')
    tl.seg(2, 1, 3, 'count 1', 'run')
    tl.seg(2, 3, 4.2, 'count 2', 'run')
    tl.seg(2, 4.2, 5, '1', 'run')
    tl.mark(2, 5, 'count hits 0', C['teal_d'])
    tl.seg(3, 1, 5, 'in use', 'run')
    tl.seg(3, 5, 8.6, 'garbage, still in memory', 'wait')
    tl.mark(3, 8.6, 'next GC cycle', C['amber_d'])
    tl.axis([1, 5, 10], unit='', fmt=lambda t: {1: 'allocate', 5: 'last use', 10: 'time'}[t])
    notes = [('Bugs if wrong: leak, double free,', 'use after free. Cost: your attention.'),
             ('Free inserted by the compiler at', 'scope end. Deterministic, no runtime.'),
             ('Counter update per copy (atomic if', 'shared). Cycles are never freed.'),
             ('Memory freed later, in batches. Costs', 'CPU and headroom; handles cycles.')]
    for i, (a, b) in enumerate(notes):
        y = tl.y(i)
        s.text(440, y + 9, a, size=5.9, anchor='start')
        s.text(440, y + 17.5, b, size=5.9, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 3.4 mark and sweep stepper
@fig('marksweep')
def _():
    s = Svg(600, 214, 'f34', 'Mark and sweep: from the roots the collector marks every reachable object; unreachable objects, including a cycle, are swept', svg_id='marksweep')
    s.raw('<style>#marksweep [data-step]:not(.on){opacity:0}</style>')
    s.box(14, 40, 92, 120, 'Roots', ['stack variables', 'globals', 'registers'], kind='work', size=6)
    nodes = {'A': (180, 60), 'B': (270, 40), 'C': (360, 60), 'D': (180, 140), 'E': (270, 150),
             'F': (440, 110), 'G': (530, 140), 'H': (450, 180)}
    edges = [('A', 'B'), ('B', 'C'), ('D', 'E'), ('E', 'B'), ('F', 'G'), ('G', 'F')]
    reach = {'A', 'B', 'C', 'D', 'E'}

    def arrow(a, b, col=C['muted']):
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        d = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / d, (y2 - y1) / d
        off = 3 if (b, a) in edges else 0
        s.line(x1 + ux * 15 - uy * off, y1 + uy * 15 + ux * off, x2 - ux * 17 - uy * off, y2 - uy * 17 + ux * off, col, 0.9, arrow='a')
    s.line(106, 70, 164, 62, C['ink'], 1, arrow='k')
    s.line(106, 130, 164, 138, C['ink'], 1, arrow='k')
    for a, b in edges:
        arrow(a, b)

    def draw(step, colour_of, crossed=False):
        s.g(step=step)
        for n, (x, y) in nodes.items():
            fill, stroke, tc = colour_of(n)
            s.circle(x, y, 14, fill=fill, stroke=stroke, sw=1.1)
            s.text(x, y + 2.6, n, size=7.5, weight=700, fill=tc)
            if crossed and n not in reach:
                s.line(x - 10, y - 10, x + 10, y + 10, C['red'], 1.4)
                s.line(x - 10, y + 10, x + 10, y - 10, C['red'], 1.4)
        s.end()
    white = (C['paper'], C['line'], C['muted'])
    black = (C['ink'], C['ink'], C['paper'])
    grey = (C['grey_bg'], C['ink'], C['ink'])
    draw('1', lambda n: white)
    draw('2', lambda n: black if n in ('A', 'D') else grey if n in ('B', 'E') else white)
    draw('3', lambda n: black if n in reach else white)
    draw('4', lambda n: black if n in reach else (C['red_bg'], C['red'], C['red']), crossed=True)
    s.text(485, 30, 'F and G point to each other:', size=6, fill=C['muted'])
    s.text(485, 39, 'reference counts never reach 0', size=6, fill=C['muted'])
    msgs = {'1': 'All objects start white (not yet seen).',
            '2': 'Roots shade A and D; their children B, E go grey (seen, not yet scanned).',
            '3': 'Scanning grey objects until none is left: everything reachable is black.',
            '4': 'Sweep: white objects F, G, H are freed, the cycle included.'}
    for k, m in msgs.items():
        s.g(step=k)
        s.text(300, 206, m, size=6.6, weight=600)
        s.end()
    return s.render()


# ---------------------------------------------------------------- 3.6 GC interactive
FIGS['gc-plot'] = dyn(600, 210, 'f36', 'Heap size over one second for a tracing collector: a sawtooth between the live heap and the GC target, drawn from the slider values', 'gc-dyn')


# ---------------------------------------------------------------- 4.1 type grid
@fig('typegrid')
def _():
    s = Svg(600, 250, 'f41', 'Languages placed on two axes: when types are checked (run time or compile time) and how freely values are converted implicitly')
    x0, x1, y0, y1 = 70, 540, 20, 210
    s.rect(x0, y0, x1 - x0, y1 - y0, fill=C['paper'], stroke=C['line'])
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    s.line(xm, y0, xm, y1, C['line'], 0.8, dash='3 3')
    s.line(x0, ym, x1, ym, C['line'], 0.8, dash='3 3')
    s.text(x0 + 4, y1 + 13, 'checked at run time (dynamic)', size=6.4, anchor='start', fill=C['muted'])
    s.text(x1 - 4, y1 + 13, 'checked at compile time (static)', size=6.4, anchor='end', fill=C['muted'])
    s.line(xm - 60, y1 + 24, xm + 60, y1 + 24, C['muted'], 0.8, arrow='a', start_arrow=True)
    s.text(xm, y1 + 34, 'when are types checked?', size=6.4, weight=600, fill=C['muted'])
    s.raw(f'<text x="22" y="{ym}" font-size="6.4" font-weight="600" fill="{C["muted"]}" text-anchor="middle" font-family="Inter, system-ui, sans-serif" transform="rotate(-90 22 {ym})">implicit conversions?</text>')
    s.text(x0 - 4, y0 + 10, 'few', size=6, anchor='end', fill=C['muted'])
    s.text(x0 - 4, y0 + 18, '(strong)', size=6, anchor='end', fill=C['muted'])
    s.text(x0 - 4, y1 - 10, 'many', size=6, anchor='end', fill=C['muted'])
    s.text(x0 - 4, y1 - 2, '(weak)', size=6, anchor='end', fill=C['muted'])
    pts = [('Python', 130, 52), ('Ruby', 186, 70), ('Scheme', 130, 88), ('Elixir', 200, 40),
           ('JavaScript', 140, 180), ('PHP', 210, 160), ('Perl', 240, 192),
           ('TypeScript', 330, 150), ('C', 470, 186), ('C++', 420, 160),
           ('Java', 370, 72), ('C#', 420, 84), ('Kotlin', 336, 58), ('Go', 470, 100),
           ('Rust', 490, 46), ('Haskell', 430, 56)]
    for name, x, y in pts:
        static = x > xm
        s.circle(x, y, 3, fill=C['teal'] if static else C['amber'], stroke='none')
        s.text(x + 6, y + 2.4, name, size=6.6, anchor='start', weight=600)
    s.text(xm - 6, y0 + 11, "'1' + 1  ->  TypeError (Python)", size=5.9, anchor='end', fill=C['muted'], mono=True)
    s.text(xm - 6, y1 - 4, "'1' + 1  ->  '11' (JavaScript)", size=5.9, anchor='end', fill=C['muted'], mono=True)
    s.text(xm + 6, y1 - 4, 'int x = 3.9;  ->  3, no error (C)', size=5.9, anchor='start', fill=C['muted'], mono=True)
    s.text(xm + 6, y0 + 11, 'let x: i32 = 3.9;  ->  compile error', size=5.9, anchor='start', fill=C['muted'], mono=True)
    s.text(x1 + 6, 140, 'TypeScript: static', size=5.7, anchor='start', fill=C['muted'])
    s.text(x1 + 6, 148, 'checks, JavaScript', size=5.7, anchor='start', fill=C['muted'])
    s.text(x1 + 6, 156, 'run-time semantics', size=5.7, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.3 generics
@fig('generics')
def _():
    s = Svg(600, 214, 'f43', 'Three ways to implement generics: monomorphisation makes one copy per type, erasure makes one copy over boxed objects, dictionary passing shares code and passes a method table')
    cols = [(10, 'Monomorphisation', 'C++ templates, Rust generics'),
            (210, 'Type erasure', 'Java, Kotlin (JVM) generics'),
            (410, 'Shared code + dictionary', 'Go (GC shapes), Swift, Haskell')]
    for x, t, sub in cols:
        s.rect(x, 8, 180, 200, fill=C['grey_bg'], stroke=C['line'], rx=5)
        s.text(x + 90, 22, t, size=7.4, weight=700)
        s.text(x + 90, 31, sub, size=5.9, fill=C['muted'])
        s.box(x + 40, 38, 100, 20, None, ['max<T>(a, b)'], kind='idle', size=6.2)
    # mono
    for i, ty in enumerate(['i32', 'f64', 'String']):
        y = 78 + i * 26
        s.box(30, y, 140, 20, None, [f'max_{ty}: code for {ty}'], kind='run', size=6)
    s.line(90, 58, 90, 78, C['teal'], 1, arrow='t')
    s.lines(20, 166, ['+ each copy optimised and inlined', '− binary size, compile time', '− no single type to put in a library ABI'], size=5.9, anchor='start')
    # erasure
    s.box(230, 78, 140, 20, None, ['max(Object a, Object b)'], kind='work', size=6)
    s.line(300, 58, 300, 78, C['ink'], 1, arrow='k')
    s.box(230, 108, 60, 30, None, ['List<Integer>'], kind='idle', size=5.8)
    for i in range(3):
        s.rect(300 + i * 24, 112, 18, 22, fill=C['amber_bg'], stroke=C['amber'], sw=0.7, rx=2)
        s.text(309 + i * 24, 126, ['7', '3', '9'][i], size=6, fill=C['amber_d'])
    s.text(334, 145, 'each element boxed on the heap', size=5.7, fill=C['amber_d'])
    s.lines(220, 166, ['+ one copy, old bytecode still works', '− boxing, casts at run time', '− List<String> and List<Integer>', '   are one class at run time'], size=5.9, anchor='start')
    # dictionary
    s.box(430, 78, 140, 20, None, ['max(shape, dict, a, b)'], kind='lock', size=6)
    s.line(500, 58, 500, 78, C['violet'], 1, arrow='a')
    s.box(430, 108, 64, 34, 'dict for int', ['less, String'], kind='idle', size=5.6)
    s.box(506, 108, 64, 34, 'dict for T*', ['less, String'], kind='idle', size=5.6)
    s.lines(420, 166, ['+ few copies (one per memory shape)', '− indirect calls through the table', '   unless the compiler specialises'], size=5.9, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 5.2 ownership stepper
@fig('ownership')
def _():
    s = Svg(600, 200, 'f52', 'Ownership in Rust step by step: a String is created, moved, borrowed and dropped; the stack holds pointer, length and capacity, the heap holds the bytes', svg_id='ownership')
    s.raw('<style>#ownership [data-step]:not(.on){opacity:0}</style>')
    code = ['{', '    let a = String::from("/api");', '    let b = a;        // move', '    let r = &b;       // borrow',
            '    println!("{r}");', '}                     // drop(b)']
    s.rect(8, 10, 214, 150, fill=C['grey_bg'], stroke=C['line'], rx=4)
    hl = {'1': 1, '2': 2, '3': 3, '4': 5}
    for k, ln in hl.items():
        s.g(step=k)
        s.rect(12, 22 + ln * 18 - 10, 206, 15, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=2)
        s.end()
    for i, ln in enumerate(code):
        s.text(18, 24 + i * 18, ln.replace(' ', ' '), size=6.5, anchor='start', mono=True)
    s.text(320, 16, 'Stack (function frame)', size=6.6, weight=700, fill=C['muted'])
    s.text(520, 16, 'Heap', size=6.6, weight=700, fill=C['muted'])

    def sbox(y, name, rows, kind, dead=False):
        s.box(256, y, 130, 30, name, rows, kind=kind, size=5.9)
        if dead:
            s.line(256, y, 386, y + 30, C['red'], 0.9)
    def heap(kind='ok', freed=False):
        s.box(470, 50, 100, 30, '"/api"', ['4 bytes'], kind='bad' if freed else kind, size=6.2)
        if freed:
            s.text(520, 94, 'freed by drop(b)', size=6, fill=C['red'], weight=600)
    # step 1
    s.g(step='1'); sbox(40, 'a: String', ['ptr · len 4 · cap 4'], 'run'); heap(); s.line(386, 55, 470, 63, C['teal'], 1, arrow='t'); s.end()
    # step 2
    s.g(step='2'); sbox(40, 'a (moved out)', ['unusable: compile error'], 'idle', dead=True); sbox(84, 'b: String', ['ptr · len 4 · cap 4'], 'run'); heap()
    s.line(386, 99, 470, 70, C['teal'], 1, arrow='t'); s.text(428, 112, 'same bytes, no copy', size=5.9, fill=C['teal_d']); s.end()
    # step 3
    s.g(step='3'); sbox(40, 'a (moved out)', ['unusable'], 'idle', dead=True); sbox(84, 'b: String', ['frozen while r lives'], 'lock'); heap()
    s.line(386, 99, 470, 70, C['teal'], 1, arrow='t'); sbox(128, 'r: &String', ['pointer to b'], 'run'); s.path('M256 143 C236 140 236 104 256 100', C['violet'], 1, arrow='a'); s.end()
    # step 4
    s.g(step='4'); sbox(40, 'a (moved out)', ['unusable'], 'idle', dead=True); sbox(84, 'b: String', ['dropped at }'], 'idle'); heap(freed=True)
    s.text(320, 138, 'r already ended after its last use', size=5.9, fill=C['muted']); s.end()
    msgs = {'1': 'One owner: a owns the heap bytes.',
            '2': 'Assignment moves ownership: three words copied, a can no longer be used.',
            '3': 'A borrow is a checked pointer: b cannot change or move while r is in use.',
            '4': 'At the closing brace the owner is dropped: the compiler inserts the free.'}
    for k, m in msgs.items():
        s.g(step=k); s.text(300, 186, m, size=6.6, weight=600); s.end()
    return s.render()


# ---------------------------------------------------------------- 5.3 borrow ranges
@fig('borrows')
def _():
    s = Svg(600, 168, 'f53', 'Borrow ranges: on the left a shared borrow is still live when push needs a mutable borrow, so the program is rejected; on the right the last use comes first, so it is accepted')
    def panel(x, title, code, ranges, ok):
        s.rect(x, 8, 288, 150, fill=C['grey_bg'], stroke=C['line'], rx=4)
        s.text(x + 144, 22, title, size=7, weight=700, fill=C['green_d'] if ok else C['red'])
        for i, ln in enumerate(code):
            s.text(x + 10, 42 + i * 18, ln.replace(' ', ' '), size=6.2, anchor='start', mono=True)
        for col, (a, b, lab, kind) in enumerate(ranges):
            fill, stroke, tc = KIND[kind]
            xx = x + 214 + col * 34
            s.rect(xx, 32 + a * 18, 12, (b - a) * 18 + 14, fill=fill, stroke=stroke, sw=0.9, rx=3)
            s.text(xx + 6, 148, lab, size=5.8, fill=tc, weight=600)
    panel(6, 'Rejected: E0502', ['let mut v = vec![12, 87];', 'let first = &v[0];', 'v.push(40);', 'println!("{first}");'],
          [(1, 3, '&v', 'run'), (2, 2, '&mut v', 'bad')], False)
    s.rect(220, 32 + 36 - 2, 68, 18, fill='none', stroke=C['red'], sw=1.2, rx=3, extra='stroke-dasharray="3 2"')
    panel(306, 'Accepted', ['let mut v = vec![12, 87];', 'let first = &v[0];', 'println!("{first}");', 'v.push(40);'],
          [(1, 2, '&v', 'run'), (3, 3, '&mut v', 'lock')], True)
    return s.render()


# ---------------------------------------------------------------- 5.5 Arc<Mutex>
@fig('arcmutex')
def _():
    s = Svg(600, 176, 'f55', 'Four threads share one counter through Arc<Mutex<u64>>: each holds an Arc pointer, the heap block holds an atomic reference count and a mutex guarding the value')
    for i in range(4):
        y = 18 + i * 38
        s.box(14, y, 110, 28, f'thread {i + 1}', ['count: Arc<…>'], kind='work', size=6)
        s.line(124, y + 14, 236, 86, C['teal'], 0.9, arrow='t')
    s.rect(236, 30, 196, 116, fill=C['paper'], stroke=C['ink'], rx=5)
    s.text(334, 44, 'one heap allocation', size=6.6, weight=700)
    s.box(248, 52, 172, 26, 'Arc header', ['strong = 5 (atomic) · weak = 1'], kind='ok', size=6)
    s.box(248, 86, 172, 50, 'Mutex<u64>', ['lock word (futex)', 'value: u64 = 400 000', 'reachable only via lock()'], kind='lock', size=6)
    s.lines(450, 30, ['Arc = atomic reference count:', 'it is Send + Sync, so it may', 'cross threads.', '', 'Rc = plain counter: not Send.', 'Moving it into a thread is', 'a compile error (E0277).', '', 'Mutex gives &mut only through', 'a guard; the guard unlocks', 'when it is dropped.'], size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- 6.2 Go scheduler
@fig('gmp')
def _():
    s = Svg(600, 214, 'f62', 'The Go scheduler: goroutines (G) wait in run queues of logical processors (P), each P runs on an OS thread (M) on a core; blocked goroutines park in the network poller or keep a thread in a system call')
    s.box(200, 8, 200, 26, 'global run queue', ['G G G'], kind='idle', size=6)
    for i in range(4):
        x = 20 + i * 146
        s.box(x, 50, 120, 34, f'P{i}  local run queue', ['G  G  G' if i != 3 else '(empty: steals)'], kind='run', size=6)
        s.box(x + 20, 100, 80, 24, f'M{i}: OS thread', [], kind='work', size=6)
        s.line(x + 60, 84, x + 60, 100, C['ink'], 0.9, arrow='k')
        s.box(x + 30, 140, 60, 20, f'core {i}', [], kind='idle', size=6)
        s.line(x + 60, 124, x + 60, 140, C['muted'], 0.9, arrow='a')
    s.path('M458 67 C440 40 420 40 404 60', C['amber'], 1, arrow='m', dash='3 2')
    s.text(432, 44, 'work stealing', size=5.8, fill=C['amber_d'])
    s.box(20, 172, 250, 34, 'network poller (epoll)', ['G G G … parked on sockets, no thread used'], kind='wait', size=6)
    s.box(300, 172, 280, 34, 'G in a blocking syscall', ['keeps its M; the P moves to another M'], kind='lock', size=6)
    return s.render()


# ---------------------------------------------------------------- 6.3 event loop stepper
@fig('eventloop')
def _():
    s = Svg(600, 228, 'f63', 'The JavaScript event loop step by step: synchronous code runs on the call stack, promise callbacks go to the microtask queue, timer callbacks to the task queue', svg_id='eventloop')
    s.raw('<style>#eventloop [data-step]:not(.on){opacity:0}</style>')
    code = ["console.log('A');", "setTimeout(() => console.log('B'), 0);", "Promise.resolve()", "  .then(() => console.log('C'));", "console.log('D');"]
    s.rect(8, 8, 214, 104, fill=C['grey_bg'], stroke=C['line'], rx=4)
    for k, ln in {'1': 0, '2': 1, '3': 2, '4': 4}.items():
        s.g(step=k)
        s.rect(12, 16 + ln * 18, 206, 15, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=2)
        if k == '3':
            s.rect(12, 16 + 3 * 18, 206, 15, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=2)
        s.end()
    for i, ln in enumerate(code):
        s.text(16, 27 + i * 18, ln.replace(' ', ' '), size=6.2, anchor='start', mono=True)
    panels = [(240, 'Call stack'), (360, 'Timers (libuv)'), (240, 'Microtask queue'), (360, 'Task queue')]
    pos = [(240, 8), (360, 8), (240, 76), (360, 76)]
    for (x, y), (_, t) in zip(pos, panels):
        s.rect(x, y, 108, 58, fill=C['paper'], stroke=C['line'], rx=4)
        s.text(x + 54, y + 12, t, size=6.4, weight=700, fill=C['muted'])
    s.rect(484, 8, 108, 126, fill=C['paper'], stroke=C['line'], rx=4)
    s.text(538, 20, 'Output', size=6.4, weight=700, fill=C['muted'])
    s.path('M300 150 C300 176 420 176 420 150', C['teal'], 1.1, arrow='t')
    s.text(360, 186, 'event loop: when the stack is empty,', size=6, fill=C['teal_d'])
    s.text(360, 194, 'drain all microtasks, then take one task', size=6, fill=C['teal_d'])

    def item(x, y, t, kind='run'):
        s.box(x + 8, y, 92, 16, None, [t], kind=kind, size=5.9)
    out = {'1': 'A', '2': 'A', '3': 'A', '4': 'AD', '5': 'ADC', '6': 'ADCB'}
    st = {'1': [(240, 26, "log('A')")], '2': [(240, 26, 'setTimeout(…)')], '3': [(240, 26, '.then(cb)')],
          '4': [(240, 26, "log('D')")], '5': [(240, 26, "cb: log('C')")], '6': [(240, 26, "cb: log('B')")]}
    timers = {'2': "timer 0 ms → B"}
    micro = {'3': "cb → log('C')", '4': "cb → log('C')"}
    tasks = {'3': "cb → log('B')", '4': "cb → log('B')", '5': "cb → log('B')"}
    for k in '123456':
        s.g(step=k)
        for x, y, t in st[k]:
            item(x, y, t, 'work')
        if k in timers:
            item(360, 26, timers[k], 'idle')
        if k in micro:
            item(240, 94, micro[k], 'lock')
        if k in tasks:
            item(360, 94, tasks[k], 'wait')
        for i, ch in enumerate(out[k]):
            s.text(538, 38 + i * 14, ch, size=8, weight=700, mono=True, fill=C['ink'])
        s.end()
    msgs = {'1': 'Synchronous code runs to completion on the call stack: A is printed.',
            '2': 'setTimeout hands the timer to the runtime and returns at once.',
            '3': 'The timer has expired, its callback waits in the task queue; .then queues a microtask.',
            '4': 'D is printed; the script ends and the stack is empty.',
            '5': 'Microtasks first: the promise callback prints C.',
            '6': 'Only then one task from the task queue: B. Output A D C B.'}
    for k, m in msgs.items():
        s.g(step=k); s.text(300, 218, m, size=6.6, weight=600); s.end()
    return s.render()


# ---------------------------------------------------------------- 8.2 bench
@fig('bench')
def _():
    s = Svg(600, 186, 'f82', 'Measured run time, start-up time and peak memory of the same log-analysis program in eight languages')
    data = [('C', 0.17, 1, 1, 'work'), ('C++', 0.10, 2, 3, 'work'), ('Rust', 0.38, 1, 2, 'work'),
            ('Go', 0.39, 1, 7, 'run'), ('Java', 0.61, 62, 228, 'lock'), ('TypeScript (Node)', 1.07, 28, 81, 'lock'),
            ('Python', 0.75, 14, 11, 'wait'), ('Scheme (Guile)', 6.74, 8, 9, 'wait')]
    hbar_log(s, 6, 22, 250, [(n, t, k) for n, t, _, _, k in data], 0.1, 10, 'seconds, 2 M lines / 90 MB (log)',
             'Run time', label_w=86, fmt=lambda v: f'{v:.2f} s')
    hbar_log(s, 262, 22, 160, [('', st, k) for _, _, st, _, k in data], 1, 100, 'ms, empty input (log)',
             'Start-up', label_w=8, fmt=lambda v: f'{v:g} ms')
    hbar_log(s, 430, 22, 156, [('', m, k) for _, _, _, m, k in data], 1, 1000, 'MB peak RSS (log)',
             'Peak memory', label_w=8, fmt=lambda v: f'{v:g}')
    return s.render()


# ---------------------------------------------------------------- 9.3 persistent structures
@fig('persistent')
def _():
    s = Svg(600, 196, 'f93', 'Path copying in a persistent tree: updating one leaf creates new nodes only on the path from the root, the new version shares every other subtree with the old one')
    def node(x, y, t, kind):
        fill, stroke, tc = KIND[kind]
        s.rect(x - 22, y - 9, 44, 18, fill=fill, stroke=stroke, sw=1, rx=4)
        s.text(x, y + 2.4, t, size=6.2, weight=600, fill=tc)
    old = {'r': (150, 30), 'a': (80, 80), 'b': (220, 80), 'a1': (40, 130), 'a2': (120, 130), 'b1': (190, 130), 'b2': (260, 130)}
    leaves = {'a1': '/cart 2', 'a2': '/orders 5', 'b1': '/pay 7', 'b2': '/search 4'}
    for p, cs in [('r', ['a', 'b']), ('a', ['a1', 'a2']), ('b', ['b1', 'b2'])]:
        for c in cs:
            s.line(old[p][0], old[p][1] + 9, old[c][0], old[c][1] - 9, C['line'], 1)
    for k, (x, y) in old.items():
        node(x, y, leaves.get(k, 'v1' if k == 'r' else '·'), 'idle')
    new = {'r': (420, 30), 'b': (420, 80), 'b1': (420, 130)}
    s.line(420, 39, 80 + 4, 71, C['muted'], 0.9, dash='3 2', arrow='a')
    s.line(420, 89, 260 + 6, 121, C['muted'], 0.9, dash='3 2', arrow='a')
    s.line(420, 39, 420, 71, C['teal'], 1.1)
    s.line(420, 89, 420, 121, C['teal'], 1.1)
    node(420, 30, 'v2', 'run'); node(420, 80, '·', 'run'); node(420, 130, '/pay 8', 'run')
    s.text(150, 166, 'version 1 (unchanged, still valid)', size=6.4, fill=C['muted'])
    s.text(420, 166, 'version 2 = 3 new nodes + shared subtrees', size=6.4, fill=C['teal_d'])
    s.text(300, 186, 'With 32-way branching (Clojure, Scala, Immutable.js) a million entries are 4 levels deep: an update copies about 4 small nodes.', size=6.2)
    return s.render()


# ---------------------------------------------------------------- 9.5 railway
@fig('railway')
def _():
    s = Svg(600, 162, 'f95', 'Railway picture of Result chaining: each step either continues on the success track or switches to the error track, after which the remaining steps are skipped')
    s.line(20, 50, 580, 50, C['green'], 2.2)
    s.line(20, 104, 580, 104, C['red'], 2.2)
    s.text(24, 42, 'Ok track', size=6.4, anchor='start', fill=C['green_d'], weight=700)
    s.text(24, 120, 'Err track', size=6.4, anchor='start', fill=C['red'], weight=700)
    steps = [('parse(line)', 'Err(BadFormat)'), ('validate(hit)', 'Err(UnknownPath)'), ('lookup(user)', 'Err(NotFound)'), ('charge(order)', 'Err(Declined)')]
    for i, (st, er) in enumerate(steps):
        x = 90 + i * 125
        s.box(x, 36, 92, 28, None, [st], kind='ok', size=6.4)
        s.path(f'M{x + 70} 64 C{x + 76} 84 {x + 92} 96 {x + 104} 104', C['red'], 1.1, arrow='r')
        s.text(x + 72, 136, er, size=5.9, fill=C['red'], mono=True)
    s.text(300, 18, 'let receipt = parse(line)?.validate()?.lookup()?.charge()?;   // Rust: ? returns the Err early', size=6.2, mono=True)
    s.text(300, 154, 'once on the Err track, later steps are skipped', size=6.2, fill=C['muted'], italic=True)
    return s.render()


# ---------------------------------------------------------------- 10.2 reconcile
@fig('reconcile')
def _():
    s = Svg(600, 176, 'f102', 'Declarative reconciliation: the user states the desired state, a controller repeatedly observes the actual state, computes the difference and acts until they match')
    s.box(14, 40, 130, 70, 'desired state (you write)', ['kind: Deployment', 'replicas: 3', 'image: shop:1.4'], kind='work', size=6.2, align='start')
    cx, cy, r = 330, 88, 58
    s.circle(cx, cy, r, fill='none', stroke=C['teal'], sw=1.4)
    labels = [(45, '1 · observe', 'actual: 2 pods running'), (270, '2 · diff', 'want 3, have 2'), (135, '3 · act', 'start 1 pod')]
    for ang, t, sub in labels:
        a = math.radians(ang - 90)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        s.box(x - 44, y - 14, 88, 28, t, [sub], kind='run', size=6)
    s.text(cx + 22, cy + 3, 'controller loop', size=6.6, weight=700, fill=C['teal_d'])
    s.line(144, 75, 228, 85, C['ink'], 1, arrow='k')
    s.box(470, 40, 120, 70, 'actual state (the world)', ['pods, nodes, crashes,', 'deploys by others'], kind='idle', size=6.2)
    s.line(470, 55, 418, 48, C['muted'], 0.9, arrow='a')
    s.line(418, 132, 470, 100, C['muted'], 0.9, arrow='a')
    s.text(300, 168, 'Same idea in SQL, React, Terraform: you describe the result; an engine finds and repeats the steps.', size=6.4)
    return s.render()


# ---------------------------------------------------------------- 10.4 marbles
@fig('marbles')
def _():
    s = Svg(600, 168, 'f104', 'Marble diagram of a search box: keystrokes, debounced by 300 ms, then switchMap starts a search and cancels the previous one, results arrive for the latest query only')
    lanes = ['keystrokes', 'debounceTime(300 ms)', 'switchMap(search)', 'results shown']
    tl = Timeline(s, lanes, x0=130, y0=14, lane_h=22, gap=12, t0=0, t1=2000, x1=570, label_w=124)
    for i in range(4):
        y = tl.y(i) + 11
        s.line(tl.x(0), y, tl.x(2000), y, C['line'], 0.9, arrow='a')
    def marble(lane, t, lab, kind='run'):
        fill, stroke, tc = KIND[kind]
        y = tl.y(lane) + 11
        s.circle(tl.x(t), y, 4.5, fill=fill, stroke=stroke, sw=1)
        s.text(tl.x(t), y - 7, lab, size=5.8, weight=700, fill=tc)
    for t, lab in [(100, 'r'), (180, 'ru'), (260, 'rus'), (340, 'rust'), (900, 'rus'), (980, 'rust'), (1080, 'rusty')]:
        marble(0, t, lab, 'work')
    marble(1, 640, 'rust', 'run'); marble(1, 1380, 'rusty', 'run')
    tl.seg(2, 640, 1380, 'search "rust" (cancelled)', 'bad', size=5.8)
    tl.seg(2, 1380, 1740, 'search "rusty"', 'run', size=5.8)
    marble(3, 1740, '12 hits', 'ok')
    tl.axis([0, 500, 1000, 1500, 2000], unit=' ms')
    return s.render()


# ---------------------------------------------------------------- 8.1 code tabs (from experiments/errcount)
import html as _html
for _key, _file, _lang in [('c', 'errcount.c', 'c'), ('cpp', 'errcount.cpp', 'cpp'), ('rs', 'errcount.rs', 'rust'),
                           ('go', 'errcount.go', 'go'), ('java', 'ErrCount.java', 'java'), ('py', 'errcount.py', 'python'),
                           ('ts', 'errcount.ts', 'typescript'), ('scm', 'errcount.scm', 'scheme')]:
    _src = (HERE / 'experiments' / 'errcount' / _file).read_text(encoding='utf-8').rstrip('\n')
    FIGS['code-' + _key] = f'<pre class="hl"><code class="language-{_lang}">{_html.escape(_src, quote=False)}</code></pre>'


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
