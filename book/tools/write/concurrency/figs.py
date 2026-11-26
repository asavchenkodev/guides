"""Figures for ch/concurrency.html (inline SVG). Run through tools/write/assemble.py."""
from svglib import Svg, Timeline, C, KIND

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


@fig('conc-vs-par')
def _():
    s = Svg(520, 190, 'f11', 'Concurrency on one core versus parallelism on two cores')
    s.text(10, 14, 'One core: concurrency — the tasks take turns', size=7.5, weight=700, anchor='start')
    a = Timeline(s, ['Core 0'], x0=60, y0=22, lane_h=22, t1=12, x1=505)
    for i, (t0, t1, k) in enumerate([(0, 2, 'T1'), (2, 3.5, 'T2'), (3.5, 5, 'T1'), (5, 7, 'T2'), (7, 8.5, 'T1'), (8.5, 10, 'T2'), (10, 12, 'T1')]):
        a.seg(0, t0 + 0.05, t1 - 0.05, k, 'run' if k == 'T1' else 'work')
    for t in (2, 3.5, 5, 7, 8.5, 10):
        s.line(a.x(t), 20, a.x(t), 46, C['red'], 0.8)
    s.text(a.x(5), 58, 'red ticks = context switches (save registers, switch stack, cold caches)', size=6.3, fill=C['red'])
    s.text(10, 84, 'Two cores: parallelism — the tasks run at the same instant', size=7.5, weight=700, anchor='start')
    b = Timeline(s, ['Core 0', 'Core 1'], x0=60, y0=92, lane_h=22, t1=12, x1=505)
    b.seg(0, 0, 6.5, 'T1 runs continuously, finishes earlier', 'run')
    b.seg(1, 0, 7.2, 'T2 runs at the same time', 'work')
    b.seg(0, 6.5, 12, 'free for other work', 'idle')
    b.seg(1, 7.2, 12, 'free for other work', 'idle')
    b.axis(range(0, 13, 2), ' ms')
    return s.render()


@fig('proc-thread')
def _():
    s = Svg(520, 205, 'f12', 'Two processes with separate address spaces versus one process with three threads')
    s.text(130, 13, 'Two processes', size=8, weight=700)
    for i, (x, name) in enumerate([(10, 'Process A'), (135, 'Process B')]):
        s.rect(x, 20, 115, 150, C['navy_bg'], C['ink'], rx=5)
        s.text(x + 57, 33, name, size=7.5, weight=700)
        s.box(x + 8, 40, 99, 56, 'own address space', ['code · heap · globals', 'file descriptors', 'page tables'], 'work', size=6.3)
        s.box(x + 8, 104, 99, 56, 'one thread', ['stack · registers', 'program counter'], 'run', size=6.3)
    s.line(130, 24, 130, 170, C['red'], 1.4, dash='4 3')
    s.text(130, 185, 'MMU wall: a crash or a stray pointer in A cannot touch B;', size=6.3, fill=C['muted'])
    s.text(130, 195, 'data crosses only by IPC (pipes, sockets, shared memory you map on purpose)', size=6.3, fill=C['muted'])
    s.text(395, 13, 'One process, three threads', size=8, weight=700)
    s.rect(270, 20, 245, 150, C['navy_bg'], C['ink'], rx=5)
    s.box(278, 28, 229, 52, 'shared by all threads', ['code · heap · globals · file descriptors · page tables', 'any thread can read or write any of it (fast, and dangerous)'], 'work', size=6.3)
    for i in range(3):
        x = 278 + i * 78
        s.box(x, 92, 73, 68, f'thread {i + 1}', ['own stack', 'own registers', 'thread-local', 'storage'], 'run', size=6.2)
    s.text(392, 185, 'creating a thread: ~10–50 µs; a process (fork + exec): ~0.3–3 ms', size=6.3, fill=C['muted'])
    s.text(392, 195, 'switching between threads of one process skips the page-table switch', size=6.3, fill=C['muted'])
    return s.render()


@fig('blocking')
def _():
    s = Svg(520, 185, 'f13', 'Blocking, non-blocking and asynchronous I/O on timelines')
    t = Timeline(s, ['Blocking', 'Non-blocking', 'Asynchronous'], x0=78, y0=22, lane_h=24, gap=20, t1=10, x1=505)
    s.text(78, 12, 'the device needs from t = 1 to t = 6 to deliver the data (thin bar above each lane)', size=6.4, fill=C['muted'], anchor='start')
    for i in range(3):
        y = t.y(i) - 5
        s.rect(t.x(1), y, t.x(6) - t.x(1), 3, C['amber'], C['amber'], sw=0, rx=1)
    t.seg(0, 0, 1, 'call read()', 'run')
    t.seg(0, 1, 6, 'thread sleeps in the kernel — cannot do anything else', 'wait')
    t.seg(0, 6, 7.5, 'use data', 'run')
    t.seg(0, 7.5, 10, 'next', 'work')
    t.seg(1, 0, 0.8, 'try', 'run')
    t.seg(1, 0.8, 2.6, 'other work', 'work')
    t.seg(1, 2.6, 3.2, 'try', 'run')
    t.seg(1, 3.2, 5.6, 'other work', 'work')
    t.seg(1, 5.6, 6.2, 'try', 'run')
    t.seg(1, 6.2, 7.6, 'use data', 'run')
    t.seg(1, 7.6, 10, 'other work', 'work')
    for x in (0.8, 3.2):
        s.text(t.x(x), t.y(1) + 32, 'EAGAIN', size=5.8, fill=C['amber_d'])
    s.text(t.x(5.9), t.y(1) + 32, 'got it', size=5.8, fill=C['green_d'])
    t.seg(2, 0, 0.8, 'submit', 'run')
    t.seg(2, 0.8, 6, 'other work — nobody asks again', 'work')
    t.seg(2, 6.05, 7.4, 'completion', 'ok')
    t.seg(2, 7.4, 10, 'other work', 'work')
    t.axis(range(0, 11, 2), ' ms')
    return s.render()


@fig('amdahl')
def _():
    s = Svg(520, 230, 'f14', "Amdahl's law: speedup versus number of cores", svg_id='amdahl')
    x0, y0, x1, y1 = 50, 200, 500, 20   # plot area: x = log2 cores 1..64, y = speedup 0..16
    s.rect(x0, y1, x1 - x0, y0 - y1, '#ffffff', C['line'], sw=0.6, rx=0)
    for i, n in enumerate([1, 2, 4, 8, 16, 32, 64]):
        x = x0 + i / 6 * (x1 - x0)
        s.line(x, y0, x, y1, '#e3e7ed', 0.6)
        s.text(x, y0 + 11, str(n), size=6.5, fill=C['muted'])
    for v in (2, 4, 6, 8, 10, 12, 14, 16):
        y = y0 - v / 16 * (y0 - y1)
        s.line(x0, y, x1, y, '#e3e7ed', 0.6)
        s.text(x0 - 5, y + 2.2, str(v), size=6.5, fill=C['muted'], anchor='end')
    s.text((x0 + x1) / 2, y0 + 23, 'cores (log scale)', size=6.8, fill=C['muted'])
    s.text(14, (y0 + y1) / 2, 'speedup', size=6.8, fill=C['muted'])
    s.raw('<path id="amdahl-ideal" stroke="#b7c0cc" stroke-width="1" stroke-dasharray="4 3" fill="none"/>')
    s.raw('<path id="amdahl-curve" stroke="#0f8b8d" stroke-width="2" fill="none"/>')
    s.raw('<line id="amdahl-cap" stroke="#c4473a" stroke-width="1" stroke-dasharray="3 3"/>')
    s.raw(f'<text id="amdahl-cap-t" font-family="Inter, system-ui, sans-serif" font-size="6.8" fill="{C["red"]}" text-anchor="end"></text>')
    s.raw('<g id="amdahl-dots"></g>')
    s.text(x0 + 6, y1 + 12, 'dashed grey: ideal (speedup = cores)', size=6.4, fill=C['muted'], anchor='start')
    return s.render()


@fig('store-buffer')
def _():
    s = Svg(520, 235, 'f21', 'Store buffers let both cores read the old value', svg_id='sb', cls='g-dim')
    for i, (x, code, var) in enumerate([(20, ['x = 1;', 'r1 = y;'], 'x'), (300, ['y = 1;', 'r2 = x;'], 'y')]):
        s.rect(x, 12, 200, 62, C['navy_bg'], C['ink'], rx=5)
        s.text(x + 10, 26, f'Core {i}', size=7.5, weight=700, anchor='start')
        s.lines(x + 10, 42, code, size=8, mono=True, anchor='start')
        s.rect(x + 100, 22, 90, 44, C['paper'], C['line'], rx=3)
        s.text(x + 145, 33, 'store buffer', size=6.4, fill=C['muted'])
        s.g(step='2 3')
        s.rect(x + 112, 40, 66, 16, C['amber_bg'], C['amber'], rx=3)
        s.text(x + 145, 51, f'{var} = 1 (waiting)', size=6.6, fill=C['amber_d'])
        s.end()
    s.rect(20, 150, 480, 50, C['grey_bg'], C['line'], rx=5)
    s.text(260, 164, 'caches + memory (what the other core can see)', size=7, weight=700, fill=C['muted'])
    s.g(step='1')
    s.text(260, 182, 'x = 0     y = 0', size=9, mono=True)
    s.end()
    s.g(step='3')
    s.line(260 - 60, 150, 120, 76, C['red'], 1.2, arrow='r')
    s.text(118, 108, 'r1 = y → reads 0', size=7, fill=C['red'], weight=700, anchor='end')
    s.line(260 + 60, 150, 400, 76, C['red'], 1.2, arrow='r')
    s.text(402, 108, 'r2 = x → reads 0', size=7, fill=C['red'], weight=700, anchor='start')
    s.end()
    s.g(step='2')
    s.text(260, 100, 'stores parked: the core goes on', size=7, fill=C['amber_d'])
    s.text(260, 110, 'without waiting for the cache line', size=7, fill=C['amber_d'])
    s.end()
    s.g(step='4')
    s.line(165, 74, 200, 148, C['teal'], 1.2, arrow='t', dash='3 2')
    s.line(445, 74, 330, 148, C['teal'], 1.2, arrow='t', dash='3 2')
    s.text(260, 194, 'later: buffers drain → x = 1, y = 1, but r1 = 0 and r2 = 0 already happened', size=6.8, fill=C['teal_d'], weight=700)
    s.end()
    s.text(260, 222, 'outcome r1 = 0, r2 = 0 is impossible in any interleaving of the four lines — yet x86 and Arm both produce it', size=6.6, fill=C['muted'])
    return s.render()


@fig('happens-before')
def _():
    s = Svg(520, 225, 'f31', 'Release store synchronizes with an acquire load and creates happens-before')
    s.text(110, 16, 'Thread A (producer)', size=8, weight=700)
    s.text(410, 16, 'Thread B (consumer)', size=8, weight=700)
    s.box(20, 34, 180, 26, None, ['frame.width = 1920; frame.data = buf;'], 'work', size=6.8)
    s.box(20, 120, 180, 26, None, ['ready.store(true, release);'], 'run', size=7.4)
    s.line(110, 61, 110, 117, C['ink'], 1.2, arrow='k')
    s.text(115, 92, 'sequenced-before', size=6.6, fill=C['ink'], anchor='start')
    s.box(320, 120, 180, 26, None, ['while (!ready.load(acquire)) {}'], 'run', size=7.2)
    s.box(320, 174, 180, 26, None, ['use(frame.width, frame.data);'], 'work', size=7)
    s.line(410, 147, 410, 171, C['ink'], 1.2, arrow='k')
    s.text(415, 163, 'sequenced-before', size=6.6, fill=C['ink'], anchor='start')
    s.line(201, 133, 318, 133, C['teal'], 1.8, arrow='t')
    s.text(260, 127, 'synchronizes-with', size=6.8, fill=C['teal_d'], weight=700)
    s.path('M 201 47 C 275 47, 255 187, 318 187', C['green'], 1.3, arrow='g', dash='5 3')
    s.text(262, 86, 'happens-before', size=6.8, fill=C['green_d'], weight=700, anchor='start')
    s.text(20, 205, 'the writes to frame are guaranteed visible to use(): happens-before = sequenced-before and synchronizes-with, chained', size=6.5, fill=C['green_d'], anchor='start')
    s.text(20, 160, 'release: earlier reads/writes', size=6.3, fill=C['muted'], anchor='start')
    s.text(20, 169, 'may not move below this store', size=6.3, fill=C['muted'], anchor='start')
    s.text(320, 104, 'acquire: later reads/writes may', size=6.3, fill=C['muted'], anchor='start')
    s.text(320, 113, 'not move above this load', size=6.3, fill=C['muted'], anchor='start')
    return s.render()


@fig('futex')
def _():
    s = Svg(520, 215, 'f41', 'How a futex-based mutex works: user-space fast path, kernel slow path')
    s.rect(5, 5, 510, 128, '#fbfcfd', C['line'], sw=0.6, rx=4)
    s.text(12, 16, 'USER SPACE (no system call)', size=6.5, weight=700, fill=C['muted'], anchor='start')
    s.rect(5, 140, 510, 70, C['grey_bg'], C['line'], sw=0.6, rx=4)
    s.text(12, 151, 'KERNEL', size=6.5, weight=700, fill=C['muted'], anchor='start')
    s.box(15, 28, 120, 40, 'lock()', ['CAS state 0 → 1'], 'run', size=6.6)
    s.box(170, 22, 140, 30, 'got it: you own the lock', ['≈ 15–25 ns uncontended'], 'ok', size=6.3)
    s.box(170, 74, 140, 40, 'failed: someone owns it', ['set state = 2 (“has waiters”)', 'spin a little first (adaptive)'], 'wait', size=6.3)
    s.line(135, 42, 168, 37, C['green'], 1.1, arrow='g')
    s.line(135, 56, 168, 88, C['amber'], 1.1, arrow='m')
    s.box(170, 160, 140, 40, 'futex_wait(&state, 2)', ['sleep on a wait queue keyed', 'by the address of state'], 'wait', size=6.3)
    s.line(240, 115, 240, 158, C['amber'], 1.1, arrow='m')
    s.box(360, 28, 145, 40, 'unlock()', ['old = exchange(state, 0)', 'old == 1 → done, no syscall'], 'run', size=6.3)
    s.box(360, 160, 145, 40, 'futex_wake(&state, 1)', ['only if old == 2:', 'wake one sleeper (≈ 1–5 µs)'], 'lock', size=6.3)
    s.line(432, 69, 432, 158, C['violet'], 1.1, arrow='k')
    s.text(437, 112, 'old == 2', size=6.4, fill=C['violet'], anchor='start')
    s.path('M 360 182 C 335 182, 335 182, 312 182', C['teal'], 1.1, arrow='t')
    s.path('M 172 165 C 100 150, 70 110, 75 70', C['teal'], 1.1, arrow='t', dash='3 2')
    s.text(60, 120, 'woken: retry', size=6.4, fill=C['teal_d'], anchor='end')
    s.text(60, 129, 'the CAS', size=6.4, fill=C['teal_d'], anchor='end')
    return s.render()


@fig('lost-wakeup')
def _():
    s = Svg(520, 150, 'f43', 'Lost wakeup: the notify happens between the check and the wait')
    t = Timeline(s, ['Consumer', 'Producer'], x0=62, y0=26, lane_h=24, gap=22, t1=10, x1=505)
    t.seg(0, 0, 1.6, 'queue.empty()? yes', 'run')
    t.seg(0, 1.6, 4, 'preempted here', 'idle')
    t.seg(0, 4, 10, 'cv.wait(lock) — sleeps forever: the item is already there', 'bad')
    t.seg(1, 1.9, 3.0, 'push(item)', 'run')
    t.seg(1, 3.0, 3.9, 'notify', 'ok')
    t.seg(1, 3.9, 10, 'returns, nobody is waiting yet → the signal is gone', 'idle')
    t.arrow(1, 3.45, 0, 3.45, 'r', 'no waiter: lost', dy=-1)
    t.axis(range(0, 11, 2), '')
    s.text(62, 14, 'Buggy code checked the condition without holding the mutex, then waited without re-checking it.', size=6.6, fill=C['muted'], anchor='start')
    return s.render()


@fig('deadlock')
def _():
    s = Svg(520, 190, 'f45', 'Deadlock: two threads take two mutexes in opposite order')
    t = Timeline(s, ['Capture', 'Display'], x0=56, y0=26, lane_h=24, gap=20, t1=10, x1=330)
    t.seg(0, 0, 1, '', 'run')
    t.seg(0, 1, 3.3, 'holds pool_mtx', 'lock')
    t.seg(0, 3.3, 10, 'wants disp_mtx: blocked', 'bad')
    t.seg(1, 0, 2, '', 'run')
    t.seg(1, 2, 4.2, 'holds disp_mtx', 'lock')
    t.seg(1, 4.2, 10, 'wants pool_mtx: blocked', 'bad')
    t.axis(range(0, 11, 2), '')
    s.text(56, 14, 'each thread holds one lock and waits for the other one', size=6.6, fill=C['muted'], anchor='start')
    # wait-for graph
    cx, cy = 430, 90
    nodes = {'Capture': (cx - 55, cy - 40), 'disp_mtx': (cx + 55, cy - 40), 'Display': (cx + 55, cy + 40), 'pool_mtx': (cx - 55, cy + 40)}
    for k, (x, y) in nodes.items():
        thread = k in ('Capture', 'Display')
        s.box(x - 33, y - 12, 66, 24, None, [k], 'work' if thread else 'lock', size=7)
    s.line(cx - 21, cy - 40, cx + 20, cy - 40, C['red'], 1.2, arrow='r')
    s.text(cx, cy - 46, 'waits for', size=6.2, fill=C['red'])
    s.line(cx + 55, cy - 27, cx + 55, cy + 26, C['violet'], 1.2, arrow='k')
    s.text(cx + 60, cy + 2, 'held by', size=6.2, fill=C['violet'], anchor='start')
    s.line(cx + 21, cy + 40, cx - 20, cy + 40, C['red'], 1.2, arrow='r')
    s.text(cx, cy + 52, 'waits for', size=6.2, fill=C['red'])
    s.line(cx - 55, cy + 27, cx - 55, cy - 26, C['violet'], 1.2, arrow='k')
    s.text(cx - 60, cy + 2, 'held by', size=6.2, fill=C['violet'], anchor='end')
    s.text(cx, 160, 'wait-for graph: a cycle = deadlock', size=7, weight=700)
    s.text(cx, 172, 'fix: one global lock order, or', size=6.4, fill=C['muted'])
    s.text(cx, 181, 'std::scoped_lock(pool_mtx, disp_mtx)', size=6.4, fill=C['muted'], mono=True)
    return s.render()


@fig('spsc')
def _():
    s = Svg(520, 220, 'f52', 'A bounded single-producer single-consumer ring buffer')
    N = 8
    x0, y0, w = 70, 70, 46
    for i in range(N):
        full = 2 <= i < 6
        s.rect(x0 + i * w, y0, w - 4, 34, C['teal_bg'] if full else C['paper'], C['teal'] if full else C['line'], rx=3)
        s.text(x0 + i * w + (w - 4) / 2, y0 + 15, f'slot {i}', size=6.4, fill=C['muted'])
        s.text(x0 + i * w + (w - 4) / 2, y0 + 27, f'frame {i + 10}' if full else 'free', size=6.6, fill=C['teal_d'] if full else C['muted'], weight=700 if full else 400)
    s.path(f'M {x0 + N * w - 4} {y0 + 17} C {x0 + N * w + 25} {y0 + 17}, {x0 + N * w + 25} {y0 + 60}, {x0 + N * w / 2} {y0 + 60} '
           f'C {x0 - 25} {y0 + 60}, {x0 - 25} {y0 + 17}, {x0} {y0 + 17}', C['line'], 1, arrow='a', dash='3 2')
    s.text(x0 + N * w / 2, y0 + 70, 'index & (N − 1): wraps around (N is a power of two)', size=6.4, fill=C['muted'])
    # tail (consumer reads here) at slot 2, head (producer writes) at slot 6
    xt, xh = x0 + 2 * w + 21, x0 + 6 * w + 21
    s.line(xt, 40, xt, y0 - 2, C['ink'], 1.2, arrow='k')
    s.box(xt - 60, 14, 120, 26, 'tail = read index', ['written only by consumer'], 'work', size=6.2)
    s.line(xh, 40, xh, y0 - 2, C['teal'], 1.2, arrow='t')
    s.box(xh - 60, 14, 120, 26, 'head = write index', ['written only by producer'], 'run', size=6.2)
    s.box(10, 170, 245, 44, 'Producer (capture thread)', ['write frame into slot[head], then', 'head.store(head + 1, release)'], 'run', size=6.4, align='start')
    s.box(265, 170, 245, 44, 'Consumer (inference thread)', ['h = head.load(acquire); read slot[tail], then', 'tail.store(tail + 1, release)'], 'work', size=6.4, align='start')
    s.text(260, 160, 'empty: head == tail  ·  full: head − tail == N  ·  head and tail live on separate cache lines', size=6.5, fill=C['ink'], weight=700)
    return s.render()


@fig('aba')
def _():
    s = Svg(520, 215, 'f53', 'The ABA problem on a lock-free stack', svg_id='aba', cls='g-dim')

    def stack(x, nodes, title, top_lbl, note=None, step=None, bad=None):
        s.g(step=step)
        s.text(x + 50, 16, title, size=7.2, weight=700)
        s.text(x + 6, 36, 'top', size=6.6, fill=C['muted'], anchor='start')
        s.line(x + 22, 34, x + 36, 34, C['ink'], 1, arrow='k')
        y = 24
        for i, n in enumerate(nodes):
            kind = 'bad' if n == bad else 'run'
            s.box(x + 38, y, 50, 20, None, [n], kind, size=7.5)
            if i < len(nodes) - 1:
                s.line(x + 63, y + 20, x + 63, y + 30, C['muted'], 1, arrow='a')
            y += 30
        s.text(x + 50, 132, top_lbl, size=6.3, fill=C['ink'])
        if note:
            s.lines(x + 50, 144, note, size=6.2, fill=C['muted'])
        s.end()
    stack(10, ['A', 'B', 'C'], '1 · T1 reads', 'T1: old = A, next = B', ['then T1 is preempted', 'before its CAS'], step='1')
    stack(140, ['A', 'C'], '2 · T2 meanwhile', 'T2: pop A, pop B, free B,', ['push A again (same address)', 'stack is A → C'], step='2')
    stack(270, ['B', '?'], '3 · T1 resumes', 'CAS(top, A, B) succeeds:', ['top == A, so it looks unchanged', 'top now points to freed B; C is lost'], step='3', bad='B')
    s.g(step='4')
    s.rect(392, 22, 122, 150, C['green_bg'], C['green'], rx=4)
    s.text(453, 36, '4 · the fixes', size=7.2, weight=700, fill=C['green_d'])
    s.lines(400, 52, ['tagged pointer: CAS on', '(pointer, counter); the', 'counter changed, CAS fails', '', 'hazard pointers / epochs:', 'B is not freed or reused', 'while T1 may still read it', '', 'or: no CAS on pointers', '(SPSC ring, indices only)'], size=6.3, fill=C['green_d'], anchor='start')
    s.end()
    s.text(260, 200, 'CAS compares bits, not history: “same value” does not mean “nothing happened”', size=6.8, fill=C['muted'])
    return s.render()


@fig('false-sharing')
def _():
    s = Svg(520, 185, 'f54', 'False sharing: two counters in one cache line bounce between cores')
    for half, (ox, title) in enumerate([(5, 'Counters next to each other'), (270, 'Each counter on its own cache line')]):
        s.text(ox + 122, 14, title, size=7.6, weight=700)
        for i in range(2):
            x = ox + 10 + i * 128
            s.rect(x, 22, 106, 70, C['navy_bg'], C['ink'], rx=5)
            s.text(x + 53, 35, f'Core {i}: ++count[{i}]', size=6.8, weight=700)
            s.rect(x + 8, 44, 90, 40, C['paper'], C['line'], rx=3)
            s.text(x + 53, 55, 'L1 cache', size=6.2, fill=C['muted'])
            if half == 0:
                s.text(x + 53, 70, 'line: [c0 | c1 | …]', size=6.4, mono=True, fill=C['red'])
                s.text(x + 53, 79, 'valid only half the time', size=6, fill=C['red'])
            else:
                s.text(x + 53, 70, f'line {i}: [c{i} | pad]', size=6.4, mono=True, fill=C['green_d'])
                s.text(x + 53, 79, 'stays Modified, local', size=6, fill=C['green_d'])
        if half == 0:
            s.line(ox + 63, 102, ox + 191, 102, C['red'], 1.4, arrow='r', start_arrow=True)
            s.text(ox + 127, 114, 'one 64-byte line moves back and forth', size=6.4, fill=C['red'], weight=700)
            s.lines(ox + 122, 132, ['every write invalidates the other core’s copy:', 'the 64-byte line ping-pongs, ~40–100 ns per transfer', 'instead of ~1 ns for an L1 hit'], size=6.4, fill=C['red'])
        else:
            s.lines(ox + 122, 132, ['alignas(std::hardware_destructive_interference_size)', 'or alignas(64): no shared line, no traffic,', 'each core increments at L1 speed'], size=6.4, fill=C['green_d'])
    s.line(262, 20, 262, 175, C['line'], 0.8, dash='3 3')
    return s.render()


@fig('pool')
def _():
    s = Svg(520, 205, 'f62', 'A thread pool with one shared queue versus work stealing')
    s.text(125, 13, 'Shared queue', size=7.8, weight=700)
    s.box(8, 28, 64, 54, 'submit()', ['returns a', 'future'], 'work', size=6.4)
    s.rect(88, 40, 74, 30, C['paper'], C['ink'], rx=3)
    for i in range(4):
        s.rect(92 + i * 17, 45, 14, 20, C['teal_bg'], C['teal'], rx=2)
    s.text(125, 82, 'one mutex + cv', size=6.3, fill=C['muted'])
    s.line(72, 55, 86, 55, C['muted'], 1, arrow='a')
    for i in range(4):
        y = 22 + i * 30
        s.box(186, y, 66, 22, None, [f'worker {i + 1}'], 'run', size=6.8)
        s.line(162, 55, 184, y + 11, C['teal'], 0.9, arrow='t')
    s.lines(125, 150, ['simple and fair; the queue lock becomes', 'the bottleneck when tasks are tiny (< ~10 µs)'], size=6.4, fill=C['muted'])
    s.line(262, 10, 262, 195, C['line'], 0.8, dash='3 3')
    s.text(392, 13, 'Work stealing (TBB, Taskflow, Folly)', size=7.8, weight=700)
    for i in range(3):
        y = 26 + i * 44
        s.box(280, y, 60, 30, None, [f'worker {i + 1}'], 'run', size=6.8)
        s.rect(350, y + 4, 90, 22, C['paper'], C['ink'], rx=3)
        n = [4, 1, 0][i]
        for j in range(n):
            s.rect(354 + j * 17, y + 7, 14, 16, C['teal_bg'], C['teal'], rx=2)
        s.text(455, y + 18, 'own deque', size=6.2, fill=C['muted'], anchor='start')
    s.path('M 340 128 C 470 120, 470 60, 420 44', C['amber'], 1.1, arrow='m', dash='3 2')
    s.text(500, 100, 'idle worker 3', size=6.3, fill=C['amber_d'], anchor='end')
    s.text(500, 109, 'steals from the', size=6.3, fill=C['amber_d'], anchor='end')
    s.text(500, 118, 'other end', size=6.3, fill=C['amber_d'], anchor='end')
    s.lines(392, 168, ['owners push/pop at one end (no contention, hot cache),', 'thieves take from the other end only when idle'], size=6.4, fill=C['muted'])
    return s.render()


@fig('event-loop')
def _():
    s = Svg(520, 200, 'f64', 'An event loop on one thread')
    s.text(130, 14, 'Kernel side', size=7.8, weight=700)
    srcs = ['socket (SOME/IP)', 'CAN socket', 'timerfd', 'eventfd (from a worker)', 'pipe / UNIX socket']
    for i, n in enumerate(srcs):
        s.box(10, 24 + i * 30, 100, 22, None, [n], 'work', size=6.4)
        s.line(110, 35 + i * 30, 160, 95, C['muted'], 0.8, arrow='a')
    s.box(162, 75, 90, 40, 'epoll instance', ['interest list +', 'ready list'], 'lock', size=6.4)
    s.text(380, 14, 'One loop thread', size=7.8, weight=700)
    pts = [(300, 30, 'epoll_wait(timeout =', 'time to next timer)'), (410, 85, 'for each ready fd:', 'run its handler'), (300, 140, 'run expired timers,', 'posted tasks'), (300, 85, '', '')]
    s.box(300, 26, 150, 34, 'epoll_wait()', ['sleep until something is ready', 'or the next timer is due'], 'wait', size=6.3)
    s.box(360, 80, 150, 34, 'dispatch handlers', ['short, non-blocking callbacks;', 'long work → post to a pool'], 'run', size=6.3)
    s.box(300, 134, 150, 34, 'timers and posted tasks', ['run what is due, compute', 'the next timeout'], 'run', size=6.3)
    s.path('M 450 50 C 480 55, 490 65, 470 80', C['teal'], 1.1, arrow='t')
    s.path('M 440 114 C 450 130, 455 140, 450 145', C['teal'], 1.1, arrow='t')
    s.path('M 300 151 C 270 140, 265 60, 298 45', C['teal'], 1.1, arrow='t')
    s.line(252, 95, 298, 48, C['amber'], 1, arrow='m', dash='3 2')
    s.text(275, 190, 'one handler that blocks for 50 ms delays every other event by 50 ms', size=6.6, fill=C['red'])
    return s.render()


@fig('prio-inversion')
def _():
    s = Svg(520, 255, 'f73', 'Priority inversion without and with priority inheritance')
    for panel, (y0, title, pi) in enumerate([(22, 'Without priority inheritance: Medium delays High indefinitely', False),
                                             (140, 'With priority inheritance: Low runs at High priority until it unlocks', True)]):
        s.text(10, y0 - 8, title, size=7.4, weight=700, anchor='start')
        t = Timeline(s, ['High', 'Medium', 'Low'], x0=56, y0=y0, lane_h=18, gap=7, t1=12, x1=505)
        t.seg(2, 0, 1, 'runs', 'run')
        t.seg(2, 1, 2, 'locks M', 'lock')
        t.seg(0, 2, 3, 'runs', 'run')
        t.seg(0, 3, 3.3, '', 'lock')
        if not pi:
            t.seg(0, 3.3, 9.6, 'blocked on M (held by Low)', 'wait')
            t.seg(2, 3.3, 4, 'holds', 'lock')
            t.seg(1, 4, 9, 'Medium wakes and runs — it never touches M', 'work')
            t.seg(2, 9, 9.6, 'unlock', 'lock')
            t.seg(0, 9.6, 11, 'finally', 'bad')
            t.mark(0, 8, 'deadline', C['red'])
        else:
            t.seg(0, 3.3, 5.3, 'blocked', 'wait')
            t.seg(2, 3.3, 5.3, 'boosted to High', 'ok')
            t.seg(0, 5.3, 6.9, 'gets M, done', 'run')
            t.seg(1, 6.9, 11.9, 'Medium runs afterwards', 'work')
            t.mark(0, 8, 'deadline met', C['green'])
        if panel == 1:
            t.axis(range(0, 13, 2), ' ms')
    return s.render()


@fig('pipeline')
def _():
    s = Svg(520, 185, 'f81', 'Pipelining three stages: throughput set by the slowest stage, latency by the sum')
    t = Timeline(s, ['Pre-process', 'Inference', 'Post + track'], x0=70, y0=40, lane_h=22, gap=8, t1=150, x1=505)
    stages = [(0, 10), (1, 25), (2, 12)]
    for k in range(4):
        tt = k * 33.3
        for lane, dur in stages:
            if tt > 150:
                break
            t.seg(lane, tt, min(tt + dur, 150), f'F{k + 1}', ['run', 'work', 'ok'][lane])
            tt += dur
    for k in range(5):
        x = t.x(k * 33.3)
        s.line(x, 31, x, 37, C['amber'], 1.4)
        s.text(x, 27, f'frame {k + 1} arrives', size=5.8, fill=C['amber_d'])
    y = t.bottom() + 6
    t.axis([0, 33.3, 66.7, 100, 133.3], ' ms', fmt=lambda v: '%d' % round(v))
    s.line(t.x(0), y + 18, t.x(47), y + 18, C['red'], 1, arrow='r', start_arrow=True)
    s.text(t.x(47) + 4, y + 21, 'latency of F1 = 10 + 25 + 12 = 47 ms (more than one frame period)', size=6.5, fill=C['red'], anchor='start')
    s.text(70, 10, 'one thread doing all three stages: 47 ms per frame → at most 21 fps. Three stages in parallel: 30 fps, each stage idles between frames.', size=6.2, fill=C['muted'], anchor='start')
    return s.render()


@fig('qsim')
def _():
    s = Svg(520, 170, 'f82', 'Queue simulation: camera frames, a bounded queue and a slower consumer', svg_id='qsim')
    s.text(10, 40, 'camera', size=7, weight=700, anchor='start')
    s.text(10, 96, 'consumer', size=7, weight=700, anchor='start')
    s.raw('<g id="qsim-arr"></g><g id="qsim-busy"></g><g id="qsim-axis"></g>')
    return s.render()


@fig('mc-pipeline')
def _():
    s = Svg(560, 330, 'f83', 'A multi-camera perception pipeline split into stages, queues and workers')
    cams = ['front 8 MP', 'left fisheye', 'right fisheye', 'rear fisheye', 'front fisheye']
    for i, c in enumerate(cams):
        s.box(5, 20 + i * 34, 62, 26, None, [c], 'idle', size=6.2)
    s.text(36, 13, 'cameras', size=6.8, weight=700)
    cols = [
        (82, 'capture', ['driver + V4L2 ring', 'per camera,', 'timestamp at', 'frame start'], 'work', 'IRQ + 1 thread/cam'),
        (160, 'ISP', ['hardware block,', 'raw → NV12,', 'time-sliced', 'between cameras'], 'idle', 'HW'),
        (238, 'pre-process', ['GPU / VPAC:', 'undistort, resize,', 'NV12 → tensor', '(zero-copy in)'], 'run', 'GPU queue'),
        (316, 'sync + batch', ['group frames whose', 'timestamps match', '(± 5 ms) into', 'one batch'], 'lock', '1 thread'),
        (394, 'inference', ['NPU: one model,', 'batch of 5,', 'async submit,', 'fence on done'], 'run', 'NPU queue'),
        (472, 'post + fuse', ['decode, NMS on', 'pool of 2 threads;', 'tracker on 1', 'SCHED_FIFO thread'], 'ok', 'CPU'),
    ]
    for x, title, rows, kind, who in cols:
        s.box(x, 46, 70, 84, title, rows, kind, size=6.1, tsize=7.2)
        s.text(x + 35, 160, who, size=6.1, fill=C['muted'])
    for i in range(5):
        s.line(67, 33 + i * 34, 80, 88, C['muted'], 0.7, arrow='a')
    qs = ['pool 6 bufs', 'ring 4', 'latest 2', 'latest 1', 'FIFO 3']
    for i, (x, _, _, _, _) in enumerate(cols[:-1]):
        qx = x + 70
        s.rect(qx + 1, 79, 6, 18, C['amber_bg'], C['amber'], sw=0.8, rx=1)
        s.text(qx + 4, 142, qs[i], size=5.8, fill=C['amber_d'], weight=700)
        s.line(qx + 4, 98, qx + 4, 135, C['amber'], 0.6, dash='2 2')
    s.line(542, 88, 556, 88, C['muted'], 0.8, arrow='a')
    s.text(507, 176, '→ objects to planning, 30 Hz', size=6.1, fill=C['ink'], weight=700)
    s.text(240, 194, 'amber = bounded queue between stages, with its policy and depth', size=6.3, fill=C['amber_d'])
    s.rect(5, 208, 550, 118, C['grey_bg'], C['line'], rx=5)
    s.text(14, 222, 'Where it runs (example 6-core Cortex-A SoC)', size=7.2, weight=700, anchor='start')
    rows = [
        ('cores 0–1', 'interrupts, capture threads, ISP/GPU/NPU submit threads (short, high priority, never block on locks held by slow code)'),
        ('cores 2–3', 'post-processing worker pool (normal priority, may be preempted)'),
        ('core 4', 'tracker / fusion: one SCHED_FIFO thread, isolated core, pre-allocated memory, no locks shared with logging'),
        ('core 5', 'logging, diagnostics, recording, network services (SCHED_OTHER; allowed to fall behind)'),
        ('budget', '33.3 ms per frame set; glass-to-object latency target e.g. ≤ 80 ms; every queue bounded, every drop counted'),
    ]
    for i, (a, b) in enumerate(rows):
        s.text(14, 240 + i * 17, a, size=6.6, weight=700, anchor='start')
        s.text(70, 240 + i * 17, b, size=6.5, fill=C['muted'], anchor='start')
    return s.render()


@fig('hetero')
def _():
    s = Svg(520, 200, 'f92', 'CPU, GPU, NPU and DMA working on different frames at the same time')
    t = Timeline(s, ['CPU submit', 'ISP / DMA', 'GPU', 'NPU', 'CPU post'], x0=68, y0=24, lane_h=18, gap=8, t1=100, x1=505)
    P = 33.3
    for k in range(3):
        b = k * P
        t.seg(0, b + 0.5, b + 2.5, '', 'run')
        t.seg(1, b, b + 9, f'F{k + 1}', 'idle')
        t.seg(0, b + 9.2, b + 10.8, '', 'run')
        if b + 10 < 100:
            t.seg(2, b + 10, min(b + 18, 100), f'F{k + 1}', 'work')
        if b + 18.5 < 100:
            t.seg(3, b + 18.5, min(b + 40, 100), f'F{k + 1}', 'run')
        if b + 40.5 < 100:
            t.seg(4, b + 40.5, min(b + 47, 100), f'F{k + 1}', 'ok')
    t.arrow(2, 18, 3, 18.5, 'r', 'fence', dy=-2)
    t.arrow(3, 40, 4, 40.5, 'r', 'fence', dy=-2)
    t.axis([0, 33.3, 66.7, 100], ' ms', fmt=lambda v: '%d' % round(v))
    s.text(68, 13, 'the CPU only submits work and moves on (tiny teal blocks); the engines hand over through fences, not through CPU waits', size=6.3, fill=C['muted'], anchor='start')
    s.text(286, 192, 'at t ≈ 40 ms the NPU runs F1 and the GPU already runs F2: three frames are in flight at once', size=6.5, fill=C['ink'], weight=700)
    return s.render()


@fig('race')
def _():
    s = Svg(520, 150, 'f24', 'A lost update: two threads increment the same counter')
    t = Timeline(s, ['Thread 1', 'Thread 2'], x0=60, y0=30, lane_h=22, gap=24, t1=10, x1=505)
    t.seg(0, 0.5, 2.5, 'load count → 5', 'run')
    t.seg(0, 2.5, 4.5, 'add 1 → 6', 'work')
    t.seg(0, 4.5, 6.5, 'store 6', 'bad')
    t.seg(1, 1.5, 3.5, 'load count → 5', 'run')
    t.seg(1, 3.5, 5.5, 'add 1 → 6', 'work')
    t.seg(1, 5.5, 7.5, 'store 6', 'bad')
    s.text(60, 15, 'count++ is three steps: load, add, store. Two increments, final value 6 instead of 7.', size=6.8, fill=C['muted'], anchor='start')
    t.axis(range(0, 11, 2), ' ns')
    s.text(282, 138 + 6, 'fix: std::atomic<int> count; count.fetch_add(1, std::memory_order_relaxed) — one indivisible read-modify-write', size=6.4, fill=C['green_d'])
    return s.render()
