"""Figures of ch/landmark-papers.html. Run via assemble.py."""
import math
from pathlib import Path
from svglib import Svg, C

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


# ---------------------------------------------------------------- 2.1 memory latency curve (measured)
@fig('memcurve')
def _():
    rows = []
    for ln in (HERE / 'experiments' / 'memlat_output.txt').read_text().splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        b, r, q = ln.split()
        rows.append((int(b), float(r), float(q)))
    s = Svg(600, 250, 'f21', 'Measured access latency versus working-set size, random and sequential pointer chase, log-log axes')
    x0, x1, y0, y1 = 70, 570, 20, 200
    lb0, lb1 = 12, 30
    X = lambda b: x0 + (math.log2(b) - lb0) / (lb1 - lb0) * (x1 - x0)
    lo, hi = math.log10(1), math.log10(300)
    Y = lambda ns: y1 - (math.log10(ns) - lo) / (hi - lo) * (y1 - y0)
    bands = [(2**12, 48 * 1024, 'L1 48 KiB', C['green_bg']), (48 * 1024, 2 * 2**20, 'L2 2 MiB', C['teal_bg']),
             (2 * 2**20, 260 * 2**20, 'L3 260 MiB (shared)', C['amber_bg']), (260 * 2**20, 2**30, 'DRAM', C['red_bg'])]
    for a, b, lab, col in bands:
        s.rect(X(a), y0, X(b) - X(a), y1 - y0, fill=col, stroke='none', rx=0)
        s.text((X(a) + X(b)) / 2, y0 + 10, lab, size=6.4, fill=C['muted'])
    for ns in (1, 3, 10, 30, 100, 300):
        s.line(x0, Y(ns), x1, Y(ns), C['line'], 0.5, dash='2 3')
        s.text(x0 - 6, Y(ns) + 2, f'{ns} ns', size=6.2, anchor='end', fill=C['muted'])
    for lb, lab in ((12, '4 KiB'), (15, '32 KiB'), (18, '256 KiB'), (21, '2 MiB'), (24, '16 MiB'), (27, '128 MiB'), (30, '1 GiB')):
        s.text(X(2**lb), y1 + 12, lab, size=6.2, fill=C['muted'])
    s.text((x0 + x1) / 2, y1 + 26, 'working-set size (log scale)', size=6.6, fill=C['muted'])
    s.text(20, (y0 + y1) / 2, 'ns per load', size=6.6, fill=C['muted'])
    for idx, col in ((1, C['red']), (2, C['teal'])):
        pts = ' '.join(f'{X(r[0]):.1f},{Y(max(r[idx], 1.0)):.1f}' for r in rows)
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.6"/>')
        for r in rows:
            s.circle(X(r[0]), Y(max(r[idx], 1.0)), 1.8, fill=col, stroke='none')
    s.text(X(2**26) + 4, Y(75), 'random order', size=6.6, fill=C['red'], weight=600, anchor='start')
    s.text(X(2**27), Y(rows[-4][2]) + 14, 'sequential order (prefetcher hides latency)', size=6.6, fill=C['teal_d'], weight=600)
    s.text(X(2**13), Y(1.6) - 6, '~1.6 ns', size=6.2, fill=C['ink'], anchor='start')
    s.text(X(2**20), Y(8.6) - 8, '5-9 ns', size=6.2, fill=C['ink'])
    s.text(X(2**23) + 4, Y(55) - 8, '40-70 ns', size=6.2, fill=C['ink'])
    s.text(X(2**30) - 2, Y(228) + 12, '~230 ns', size=6.2, fill=C['ink'], anchor='end')
    s.text(300, 244, 'Measured in this book\'s container (Xeon VM, 2.1 GHz): experiments/memlat.c; one dependent load per step, 64-byte lines.', size=6, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.2 floating-point spacing
@fig('fpline')
def _():
    s = Svg(600, 150, 'f22', 'A toy floating-point format with 3 fraction bits: the gap between neighbours doubles in each binade')
    x0, x1 = 40, 570
    X = lambda v: x0 + v / 8 * (x1 - x0)
    s.line(x0, 70, x1, 70, C['ink'], 0.9)
    vals = []
    e = -3
    while 2.0**e < 8:
        for m in range(8):
            v = (1 + m / 8) * 2.0**e
            if v < 8:
                vals.append(v)
        e += 1
    for v in [0.0] + vals:
        s.line(X(v), 62, X(v), 78, C['teal'], 0.9)
    for v in range(0, 9):
        s.text(X(v), 92, str(v), size=6.8, fill=C['ink'])
    for a, b, lab in ((1, 2, 'gap 1/8'), (2, 4, 'gap 1/4'), (4, 8, 'gap 1/2')):
        s.line(X(a) + 2, 52, X(b) - 2, 52, C['amber_d'], 0.8, arrow='a', start_arrow=True)
        s.text((X(a) + X(b)) / 2, 46, f'binade [{a}, {b}): 8 values, {lab}', size=6.4, fill=C['amber_d'])
    s.text(300, 18, 'Each power-of-two interval holds the same number of floats, so the absolute gap grows with magnitude', size=7, weight=600)
    s.text(300, 30, 'and the relative gap stays about constant (here 1/8 to 1/16; for a double, 2.2e-16).', size=6.6, fill=C['muted'])
    s.text(300, 116, 'Double precision: gap 2.2e-16 at 1, 1.5e-8 at 1e8, 2.0 at 1e16.  float32: 2^24 + 1 rounds back to 2^24 = 16 777 216.', size=6.4, fill=C['ink'])
    s.text(300, 132, 'Consequence: adding 0.1 ten million times in float32 gives 1 087 937, not 1 000 000 (experiments/paper_numbers.py).', size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 2.3 trusting trust
@fig('trust')
def _():
    s = Svg(600, 228, 'f23', 'Thompson\'s self-reproducing compiler trojan in three stages')
    rows = [
        ('1 · Plant', 'compiler source', ['+ trojan A: if compiling login,', '   accept a master password', '+ trojan B: if compiling the compiler,', '   insert A and B'], 'bad',
         'compiler binary', ['contains A and B'], 'bad'),
        ('2 · Clean the source', 'compiler source', ['clean: no trojan', 'anyone can audit it'], 'ok',
         'compiler binary', ['still contains A and B', '(B re-inserted itself)'], 'bad'),
        ('3 · Harvest', 'login source', ['clean'], 'ok',
         'login binary', ['accepts the master password'], 'bad'),
    ]
    y = 14
    for title, a, ar, ak, b, br, bk in rows:
        h = 58 if title.startswith('1') else 52
        s.text(16, y + h / 2 + 2, title, size=7, weight=600, anchor='start')
        s.box(130, y, 160, h, a, ar, kind=ak, size=6.2, align='start')
        s.box(330, y + 6, 100, h - 12, 'compile with the', ['installed', 'compiler binary'], kind='work', size=6.2)
        s.box(470, y, 116, h, b, br, kind=bk, size=6.2)
        s.line(290, y + h / 2, 330, y + h / 2, C['muted'], 1.0, arrow='a')
        s.line(430, y + h / 2, 470, y + h / 2, C['muted'], 1.0, arrow='a')
        y += h + 14
    s.path('M586 43 C 599 60, 599 95, 587 110', C['red'], 1.0, arrow='r', dash='3 2')
    s.text(300, 222, 'The binary of stage 1 becomes "the installed compiler" of stages 2 and 3; no source anywhere shows the trojan.', size=6.4, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.1 Lamport clocks
@fig('lamport')
def _():
    s = Svg(600, 200, 'f41', 'Three processes with Lamport timestamps on their events and messages')
    lanes = {'P1': 40, 'P2': 100, 'P3': 160}
    for p, y in lanes.items():
        s.line(70, y, 570, y, C['line'], 1.2, arrow='a')
        s.text(50, y + 3, p, size=8, weight=600)
    ev = {'a': ('P1', 110, 1), 'b': ('P1', 210, 2), 'c': ('P1', 500, 6), 'd': ('P2', 190, 2), 'e': ('P2', 290, 3),
          'f': ('P3', 130, 1), 'g': ('P3', 370, 4), 'h': ('P3', 450, 5)}
    for a, b, lab in (('a', 'd', 'm1 (t=1)'), ('e', 'g', 'm2 (t=3)'), ('h', 'c', 'm3 (t=5)')):
        pa, xa, _ = ev[a]; pb, xb, _ = ev[b]
        s.line(xa, lanes[pa], xb, lanes[pb], C['teal'], 1.0, arrow='t')
        mx, my = (xa + xb) / 2, (lanes[pa] + lanes[pb]) / 2
        s.text(mx + 6, my - 3, lab, size=6.2, fill=C['teal_d'], anchor='start')
    for k, (p, x, t) in ev.items():
        s.circle(x, lanes[p], 4, fill=C['amber'] if k in 'bf' else C['ink'], stroke='none')
        s.text(x, lanes[p] - 9 if p != 'P3' else lanes[p] + 15, f'{k}: {t}', size=6.8, weight=600)
    s.text(300, 188, 'Receive rule: clock = max(own, message) + 1, e.g. g = max(1, 3) + 1 = 4 and c = max(2, 5) + 1 = 6.  '
           'b and f (amber) are concurrent although 1 < 2.', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.2 Paxos
@fig('paxos')
def _():
    s = Svg(600, 210, 'f42', 'Basic Paxos message flow: prepare and promise, then accept and accepted, with one slow acceptor')
    lanes = [('Proposer', 36), ('Acceptor 1', 82), ('Acceptor 2', 122), ('Acceptor 3', 162)]
    for n, y in lanes:
        s.line(90, y, 580, y, C['line'], 1.0)
        s.text(84, y + 3, n, size=6.8, weight=600, anchor='end')
    P = 36

    def msg(x1, y1, x2, y2, col, dash=None):
        s.line(x1, y1, x2, y2, col, 1.0, arrow='t' if col == C['teal'] else 'a', dash=dash)
    for y in (82, 122, 162):
        msg(110, P, 150, y, C['teal'], dash='3 2' if y == 162 else None)
    for y in (82, 122):
        msg(170, y, 210, P, C['muted'])
    s.text(130, 24, 'Prepare(n=5)', size=6.4, fill=C['teal_d'])
    s.text(212, 24, 'Promise(5, no value)', size=6.4, fill=C['muted'], anchor='start')
    s.text(160, 178, 'A3 slow: no promise', size=6.2, fill=C['red'])
    s.rect(240, 30, 70, 12, fill=C['amber_bg'], stroke=C['amber'], rx=3)
    s.text(275, 39, 'majority: 2 of 3', size=6, fill=C['amber_d'])
    for y in (82, 122, 162):
        msg(330, P, 370, y, C['teal'])
    for y in (82, 122):
        msg(390, y, 430, P, C['muted'])
    s.text(350, 24, 'Accept(5, v)', size=6.4, fill=C['teal_d'])
    s.text(432, 24, 'Accepted(5, v)', size=6.4, fill=C['muted'], anchor='start')
    s.rect(450, 30, 120, 12, fill=C['green_bg'], stroke=C['green'], rx=3)
    s.text(510, 39, 'v is chosen (majority accepted)', size=6, fill=C['green_d'])
    s.text(160, 196, 'Phase 1: reserve number n, learn any value already accepted', size=6.4, fill=C['ink'])
    s.text(420, 196, 'Phase 2: ask a majority to accept v under n', size=6.4, fill=C['ink'])
    return s.render()


# ---------------------------------------------------------------- 4.5 MapReduce word count
@fig('mapreduce')
def _():
    s = Svg(600, 200, 'f43', 'MapReduce word count: splits, map tasks, shuffle by key, reduce tasks')
    cols = [(20, 'Input splits'), (150, 'Map'), (300, 'Shuffle: partition = hash(word) mod 2'), (470, 'Reduce')]
    for x, t in cols:
        s.text(x + (60 if x < 300 else 60), 16, t, size=7, weight=600, anchor='middle' if x != 300 else 'middle')
    splits = ['"the car the"', '"car stops"', '"the stop"']
    for i, t in enumerate(splits):
        y = 30 + i * 52
        s.box(20, y, 110, 34, f'split {i+1}', [t], kind='idle', size=6.2)
        s.box(150, y, 120, 34, f'map {i+1}', [['(the,1) (car,1) (the,1)', '(car,1) (stops,1)', '(the,1) (stop,1)'][i]], kind='run', size=6)
        s.line(130, y + 17, 150, y + 17, C['muted'], 1.0, arrow='a')
    s.box(470, 40, 110, 50, 'reduce 1', ['the → 3', 'stop → 1'], kind='ok', size=6.4)
    s.box(470, 120, 110, 50, 'reduce 2', ['car → 2', 'stops → 1'], kind='ok', size=6.4)
    for i, to1, to2 in ((0, 1, 1), (1, 0, 1), (2, 1, 0)):
        y = 47 + i * 52
        if to1: s.line(270, y, 470, 65, C['teal'], 0.8, arrow='t')
        if to2: s.line(270, y, 470, 145, C['amber'], 0.8, arrow='a', dash='3 2')
    s.text(370, 192, 'Every map writes R sorted partitions to local disk; reducer r pulls partition r from every map.', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 4.7 Dynamo ring
@fig('ring')
def _():
    s = Svg(600, 230, 'f44', 'Consistent-hashing ring with a key, its coordinator and a preference list of three nodes')
    cx, cy, r = 150, 118, 80
    s.circle(cx, cy, r, fill='none', stroke=C['line'], sw=1.4)
    names = 'ABCDEF'
    angs = [-80, -20, 40, 100, 160, 220]
    pos = {}
    for n, a in zip(names, angs):
        x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        pos[n] = (x, y)
        hot = n in 'BCD'
        s.circle(x, y, 10, fill=C['teal_bg'] if hot else C['grey_bg'], stroke=C['teal'] if hot else C['line'], sw=1.2)
        s.text(x, y + 3, n, size=7.4, weight=600)
    ka = -50
    kx, ky = cx + r * math.cos(math.radians(ka)), cy + r * math.sin(math.radians(ka))
    s.circle(kx, ky, 4, fill=C['red'], stroke='none')
    s.text(kx - 8, ky + 12, 'hash("cart:42")', size=6.4, fill=C['red'], anchor='end')
    s.path(f'M{cx + (r+16)*math.cos(math.radians(-48)):.1f} {cy + (r+16)*math.sin(math.radians(-48)):.1f} '
           f'A {r+16} {r+16} 0 0 1 {cx + (r+16)*math.cos(math.radians(94)):.1f} {cy + (r+16)*math.sin(math.radians(94)):.1f}',
           C['teal'], 1.0, arrow='t', dash='3 2')
    s.text(cx, cy - 4, 'walk clockwise:', size=6.4, fill=C['muted'])
    s.text(cx, cy + 6, 'B coordinates,', size=6.4, fill=C['muted'])
    s.text(cx, cy + 16, 'replicas on B, C, D', size=6.4, fill=C['muted'])
    s.box(300, 20, 280, 50, 'Quorum: N = 3 replicas, write to W, read from R', ['R + W > N (2 + 2 > 3): every read set overlaps', 'the latest write set. R = W = 1: fastest, may read stale.'], kind='work', size=6.2, align='start')
    s.box(300, 82, 280, 50, 'Sloppy quorum and hinted handoff', ['If C is down, the write goes to the next healthy node (E)', 'with a hint "belongs to C"; E hands it back later.'], kind='wait', size=6.2, align='start')
    s.box(300, 144, 280, 60, 'Vector clocks expose conflicts', ['B writes [B:1]; during a partition C writes [B:1, C:1]', 'and E writes [B:1, E:1]: neither descends from the other,', 'so a read returns both and the application merges them.'], kind='lock', size=6.2, align='start')
    return s.render()


# ---------------------------------------------------------------- 4.8 TrueTime commit wait
@fig('truetime')
def _():
    s = Svg(600, 160, 'f45', 'Spanner commit wait: pick timestamp s at the top of the TrueTime interval and wait until it is certainly past')
    x0, x1 = 40, 570
    s.line(x0, 110, x1, 110, C['ink'], 1.0, arrow='a')
    s.text(x1 - 4, 124, 'absolute time', size=6.4, fill=C['muted'], anchor='end')
    s.rect(140, 70, 140, 14, fill=C['amber_bg'], stroke=C['amber'], rx=2)
    s.text(210, 80, 'TT.now() = [earliest, latest]', size=6.4, fill=C['amber_d'])
    s.text(140, 64, 'earliest', size=6.2, fill=C['muted'])
    s.text(280, 64, 'latest = s', size=6.2, fill=C['red'], weight=600)
    s.line(140, 90, 280, 90, C['muted'], 0.8, arrow='a', start_arrow=True)
    s.text(210, 100, '2ε (ε ≈ 1-7 ms in the paper)', size=6.2, fill=C['muted'])
    s.line(210, 110, 210, 118, C['ink'], 1.0)
    s.text(210, 130, 'commit requested (true time somewhere in the interval)', size=6.2, fill=C['ink'])
    s.rect(280, 40, 140, 14, fill=C['red_bg'], stroke=C['red'], rx=2)
    s.text(350, 50, 'commit wait until TT.after(s)', size=6.4, fill=C['red'])
    s.line(420, 30, 420, 118, C['green'], 1.2, dash='3 2')
    s.text(424, 26, 'locks released, commit visible', size=6.4, fill=C['green_d'], anchor='start')
    s.text(300, 150, 'Any transaction that starts after this one becomes visible must get a larger timestamp: external consistency from a clock bound.', size=6.3, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 5.2 RANSAC iterations
@fig('ransac')
def _():
    s = Svg(600, 220, 'f51', 'RANSAC iterations needed for 99 percent success versus inlier ratio, for sample sizes 2, 4 and 8')
    x0, x1, y0, y1 = 70, 470, 20, 180
    X = lambda w: x0 + (w - 0.2) / 0.75 * (x1 - x0)
    Y = lambda n: y1 - math.log10(n) / 5 * (y1 - y0)
    for n in (1, 10, 100, 1000, 10000, 100000):
        s.line(x0, Y(n), x1, Y(n), C['line'], 0.5, dash='2 3')
        s.text(x0 - 6, Y(n) + 2, f'{n:,}'.replace(',', ' '), size=6.2, anchor='end', fill=C['muted'])
    for w in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        s.text(X(w), y1 + 12, f'{w:.1f}', size=6.2, fill=C['muted'])
    s.text((x0 + x1) / 2, y1 + 26, 'inlier ratio w', size=6.6, fill=C['muted'])
    s.text(22, (y0 + y1) / 2, 'iterations', size=6.6, fill=C['muted'])
    curves = [(2, C['teal'], 'line, s = 2'), (4, C['amber_d'], 'homography, s = 4'), (8, C['red'], 'fundamental (8-point), s = 8')]
    for k, (sz, col, lab) in enumerate(curves):
        pts = []
        w = 0.2
        while w <= 0.951:
            n = math.log(0.01) / math.log(1 - w**sz)
            if n <= 1e5:
                pts.append(f'{X(w):.1f},{Y(max(n,1)):.1f}')
            w += 0.01
        s.raw(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="1.6"/>')
        s.line(485, 40 + k * 18, 505, 40 + k * 18, col, 1.6)
        s.text(510, 42 + k * 18, lab, size=6.4, anchor='start', fill=col)
    for w, n, sz in ((0.5, 72, 4), (0.5, 1177, 8), (0.3, 567, 4)):
        s.circle(X(w), Y(n), 2.6, fill=C['ink'], stroke='none')
        s.text(X(w) + 5, Y(n) - 4, str(n), size=6.2, anchor='start')
    s.text(485, 110, 'N = log(1 − p) / log(1 − wˢ)', size=6.6, anchor='start', mono=True)
    s.text(485, 124, 'p = 0.99', size=6.4, anchor='start', fill=C['muted'])
    s.text(485, 140, 'Fewer points per sample', size=6.2, anchor='start', fill=C['muted'])
    s.text(485, 150, 'is worth more than any', size=6.2, anchor='start', fill=C['muted'])
    s.text(485, 160, 'speed-up of one iteration.', size=6.2, anchor='start', fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 7.1 attention interactive
FIGS['attn'] = dyn(600, 190, 'f71', 'Softmax weights of one query over eight random keys, with or without scaling by the square root of d', 'at-dyn')


# ---------------------------------------------------------------- 7.6 tokens per parameter
@fig('tokens')
def _():
    s = Svg(600, 200, 'f72', 'Training tokens per parameter for well-known language models, log scale, with the Chinchilla ratio of about 20')
    rows = [('GPT-3 175B (2020)', 300e9 / 175e9, 'bad'), ('Gopher 280B (2021)', 300e9 / 280e9, 'bad'), ('Chinchilla 70B (2022)', 1.4e12 / 70e9, 'ok'),
            ('LLaMA 65B (2023)', 1.4e12 / 65e9, 'ok'), ('Llama 2 70B (2023)', 2e12 / 70e9, 'ok'), ('Llama 3 70B (2024)', 15e12 / 70e9, 'run'),
            ('Llama 3 8B (2024)', 15e12 / 8e9, 'run')]
    x0, x1 = 150, 560
    X = lambda v: x0 + math.log10(v) / math.log10(3000) * (x1 - x0)
    for v in (1, 3, 10, 30, 100, 300, 1000, 3000):
        s.line(X(v), 18, X(v), 168, C['line'], 0.5, dash='2 3')
        s.text(X(v), 180, str(v), size=6.2, fill=C['muted'])
    col = {'bad': C['red'], 'ok': C['green'], 'run': C['teal']}
    for i, (n, v, k) in enumerate(rows):
        y = 24 + i * 20
        s.text(x0 - 6, y + 9, n, size=6.6, anchor='end')
        s.rect(x0, y + 2, max(X(v) - x0, 2), 11, fill=col[k], stroke='none', rx=2)
        s.text(X(v) + 4, y + 10, f'{v:.0f}' if v >= 10 else f'{v:.1f}', size=6.4, anchor='start')
    s.line(X(20), 16, X(20), 168, C['amber_d'], 1.2)
    s.text(X(20) + 4, 14, 'compute-optimal ≈ 20 (Chinchilla)', size=6.4, fill=C['amber_d'], anchor='start')
    s.text(355, 194, 'tokens per parameter (log scale). Llama 3: "over 15T" tokens. Past 20 = deliberately over-trained for cheaper inference.', size=6.2, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 13.1 timeline grid
TL_COLS = ['1948-79', '1980s', '1990s', '2000s', '2010-14', '2015-17', '2018-20', '2021-23']
TL_ROWS = [
    ('Systems, memory', 's-2', [['Unix 74'], ['Trusting Trust 84'], ['Goldberg FP 91'], ['Drepper 07'], [], [], [], []]),
    ('Foundations', 's-3', [['Shannon 48', 'Turing 50', 'Dijkstra goto 68'], ['End-to-end 81/84', 'No Silver Bullet 86/87'], [], [], [], [], [], []]),
    ('Distributed', 's-4', [['Lamport clocks 78'], [], ['Paxos 98'], ['Paxos Simple 01', 'GFS 03', 'MapReduce 04', 'Bigtable 06', 'Dynamo 07'], ['Spanner 12', 'Raft 14'], [], [], []]),
    ('Estimation, geometry', 's-5', [['Kalman 60'], ['RANSAC 81', 'Lucas-Kanade 81'], [], ['Zhang 00'], [], [], [], []]),
    ('Deep learning', 's-6', [[], ['Backprop 86'], ['LeNet 89/98'], [], ['AlexNet 12', 'Dropout 12/14'], ['BatchNorm 15', 'Adam 15', 'U-Net 15', 'ResNet 15/16'], [], []]),
    ('Sequence, attention', 's-7', [[], [], ['LSTM 97'], [], ['Bahdanau 14/15'], ['Transformer 17'], ['BERT 18', 'GPT-2 19', 'Kaplan 20', 'GPT-3 20'], ['Chinchilla 22']]),
    ('Large models', 's-8', [[], [], ['Jacobs MoE 91'], [], [], ['Sparse MoE 17'], ['RAG 20'], ['LoRA 21', 'InstructGPT 22', 'FlashAttn 22', 'CoT 22']]),
    ('Vision', 's-9', [[], [], [], [], [], ['Faster R-CNN 15', 'YOLO 15/16', 'FPN 16/17', 'Mask R-CNN 17'], ['DETR 20', 'ViT 20/21'], ['CLIP 21', 'SAM 23', 'DINOv2 23']]),
    ('Generative', 's-10', [[], [], [], [], ['VAE 13/14', 'GAN 14'], [], ['DDPM 20'], ['Latent diff. 21/22', 'Flow match. 22/23']]),
    ('3D, driving', 's-11', [[], [], [], [], [], ['PointNet 16/17'], ['NeRF 20', 'LSS 20'], ['BEVFormer 22', 'UniAD 22/23', '3DGS 23']]),
    ('RL', 's-12', [[], [], [], [], ['DQN 13/15'], ['AlphaGo 16', 'PPO 17'], [], []]),
]


@fig('timeline')
def _():
    lw, cw, lh = 96, 63, 8.2
    hs = [max(1, max(len(c) for c in r[2])) * lh + 8 for r in TL_ROWS]
    H = 26 + sum(hs) + 22
    s = Svg(600, H, 'f131', 'Timeline grid of all papers in this chapter, by group and period')
    for j, c in enumerate(TL_COLS):
        s.text(lw + j * cw + cw / 2, 16, c, size=6.8, weight=600)
    y = 22
    for i, (name, sec, cells) in enumerate(TL_ROWS):
        h = hs[i]
        s.rect(4, y, 592, h, fill=C['grey_bg'] if i % 2 == 0 else C['paper'], stroke='none', rx=0)
        s.text(8, y + h / 2 + 2.4, name, size=6.6, weight=600, anchor='start')
        for j, cell in enumerate(cells):
            for k, t in enumerate(cell):
                s.text(lw + j * cw + 3, y + 10 + k * lh, t, size=5.8, anchor='start', fill=C['teal_d'] if j >= 4 else C['ink'])
        y += h
    for j in range(len(TL_COLS) + 1):
        s.line(lw + j * cw - 1, 22, lw + j * cw - 1, y, C['line'], 0.4)
    s.text(300, y + 14, 'Two years (e.g. 15/16) = first preprint or report / peer-reviewed publication. Columns are not equal in length: 1948-79 is 32 years, the last four are 3-5 years each.', size=5.8, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- 13.2 lineage maps (tabs)
def lineage(fid, label, nodes, edges, note, h=230):
    s = Svg(600, h, fid, label)
    for n, (x, y, w, t, rows, k) in nodes.items():
        s.box(x, y, w, 30, t, rows, kind=k, size=5.9, tsize=6.6)

    def port(n, side):
        x, y, w = nodes[n][0], nodes[n][1], nodes[n][2]
        return {'r': (x + w, y + 15), 'l': (x, y + 15), 't': (x + w / 2, y), 'b': (x + w / 2, y + 30)}[side]
    for a, b, *opt in edges:
        ax, ay, aw = nodes[a][0], nodes[a][1], nodes[a][2]
        bx, by = nodes[b][0], nodes[b][1]
        if bx >= ax + aw:
            p, q = port(a, 'r'), port(b, 'l')
        elif by > ay:
            p, q = port(a, 'b'), port(b, 't')
        else:
            p, q = port(a, 't'), port(b, 'b')
        dash = '3 2' if opt and opt[0] == 'd' else None
        mx = (p[0] + q[0]) / 2
        if p[1] == q[1] or abs(p[0] - q[0]) < 4:
            s.line(p[0], p[1], q[0], q[1], C['muted'], 0.9, arrow='a', dash=dash)
        else:
            s.path(f'M{p[0]:.1f} {p[1]:.1f} C {mx:.1f} {p[1]:.1f}, {mx:.1f} {q[1]:.1f}, {q[0]:.1f} {q[1]:.1f}', C['muted'], 0.9, arrow='a', dash=dash)
    s.text(300, h - 6, note, size=6, fill=C['muted'])
    return s.render()


@fig('lin-lang')
def _():
    N = {
        'lstm': (10, 20, 82, 'LSTM 1997', ['gated memory'], 'idle'),
        'bah': (10, 80, 82, 'Bahdanau 2014', ['soft alignment'], 'idle'),
        'tr': (120, 80, 90, 'Transformer 2017', ['attention only'], 'run'),
        'moe': (120, 150, 90, 'Sparse MoE 2017', ['conditional compute'], 'idle'),
        'ppo': (120, 20, 90, 'PPO 2017', ['clipped policy step'], 'idle'),
        'bert': (240, 130, 80, 'BERT 2018', ['encoder, masked LM'], 'work'),
        'gpt2': (240, 80, 80, 'GPT-2 2019', ['decoder, zero-shot'], 'work'),
        'kap': (240, 20, 80, 'Kaplan 2020', ['scaling laws'], 'wait'),
        'gpt3': (350, 80, 80, 'GPT-3 2020', ['in-context learning'], 'run'),
        'rag': (350, 150, 80, 'RAG 2020', ['retrieve then generate'], 'work'),
        'chin': (350, 20, 80, 'Chinchilla 2022', ['corrects Kaplan'], 'ok'),
        'inst': (460, 20, 120, 'InstructGPT 2022', ['SFT + reward model + PPO'], 'ok'),
        'lora': (460, 64, 120, 'LoRA 2021', ['cheap adaptation'], 'ok'),
        'cot': (460, 108, 120, 'Chain-of-thought 2022', ['reasoning in the prompt'], 'ok'),
        'fa': (460, 152, 120, 'FlashAttention 2022', ['IO-aware exact attention'], 'ok'),
    }
    E = [('lstm', 'bah'), ('bah', 'tr'), ('tr', 'gpt2'), ('tr', 'bert'), ('gpt2', 'gpt3'), ('kap', 'gpt3'), ('kap', 'chin', 'd'),
         ('gpt3', 'inst'), ('ppo', 'kap', 'd'), ('gpt3', 'lora'), ('gpt3', 'cot'), ('tr', 'moe'), ('bert', 'rag'), ('rag', 'fa', 'd')]
    return lineage('f132a', 'Lineage of language-model papers', N, E,
                   'Dashed: weaker link (PPO is the RL step inside InstructGPT; FlashAttention serves every transformer, drawn here for position only).', 200)


@fig('lin-vision')
def _():
    N = {
        'lenet': (10, 20, 80, 'LeNet 1989/98', ['conv + backprop'], 'idle'),
        'alex': (10, 80, 80, 'AlexNet 2012', ['GPU, ReLU, dropout'], 'run'),
        'res': (120, 80, 90, 'ResNet 2015', ['residual blocks'], 'run'),
        'unet': (120, 140, 90, 'U-Net 2015', ['skip connections'], 'idle'),
        'frcnn': (120, 20, 90, 'Faster R-CNN 2015', ['learned proposals'], 'work'),
        'yolo': (240, 140, 90, 'YOLO 2015/16', ['one pass, grid'], 'work'),
        'fpn': (240, 20, 90, 'FPN 2016/17', ['multi-scale pyramid'], 'work'),
        'mask': (360, 20, 90, 'Mask R-CNN 2017', ['RoIAlign + mask'], 'work'),
        'tr': (240, 80, 90, 'Transformer 2017', ['(language)'], 'idle'),
        'detr': (360, 80, 90, 'DETR 2020', ['set prediction'], 'run'),
        'vit': (360, 140, 90, 'ViT 2020/21', ['image patches as tokens'], 'run'),
        'clip': (480, 110, 100, 'CLIP 2021', ['image-text contrastive'], 'ok'),
        'sam': (480, 150, 100, 'SAM 2023', ['promptable masks'], 'ok'),
        'dino': (480, 190, 100, 'DINOv2 2023', ['self-supervised features'], 'ok'),
        'bevf': (480, 60, 100, 'BEVFormer 2022', ['BEV queries'], 'ok'),
    }
    E = [('lenet', 'alex'), ('alex', 'res'), ('alex', 'frcnn'), ('frcnn', 'fpn'), ('fpn', 'mask'), ('res', 'tr', 'd'), ('tr', 'detr'),
         ('tr', 'vit'), ('vit', 'clip'), ('vit', 'sam'), ('vit', 'dino'), ('detr', 'bevf'), ('res', 'yolo', 'd'), ('alex', 'unet', 'd')]
    return lineage('f132b', 'Lineage of vision papers', N, E,
                   'Dashed: shared ideas rather than direct descent (YOLO and U-Net are CNN designs of the same years; ResNet\'s residuals live inside every transformer block).', 236)


@fig('lin-systems')
def _():
    N = {
        'lam': (10, 80, 90, 'Lamport 1978', ['happened-before'], 'run'),
        'pax': (130, 80, 90, 'Paxos 1998/2001', ['majority consensus'], 'run'),
        'raft': (260, 20, 90, 'Raft 2014', ['understandable'], 'ok'),
        'chubby': (260, 110, 90, 'Chubby 2006', ['Paxos lock service'], 'idle'),
        'gfs': (130, 160, 90, 'GFS 2003', ['big files, one master'], 'work'),
        'mr': (260, 190, 90, 'MapReduce 2004', ['batch on GFS'], 'work'),
        'bt': (390, 140, 90, 'Bigtable 2006', ['sorted tablets'], 'work'),
        'span': (500, 80, 90, 'Spanner 2012', ['TrueTime, SQL'], 'ok'),
        'dyn': (130, 220, 90, 'Dynamo 2007', ['AP key-value'], 'wait'),
        'cass': (390, 220, 90, 'Cassandra 2009', ['Dynamo + Bigtable'], 'idle'),
    }
    E = [('lam', 'pax'), ('pax', 'raft'), ('pax', 'chubby'), ('chubby', 'bt'), ('gfs', 'mr'), ('gfs', 'bt'), ('bt', 'span'),
         ('pax', 'span', 'd'), ('lam', 'dyn', 'd'), ('dyn', 'cass'), ('bt', 'cass', 'd')]
    return lineage('f132c', 'Lineage of distributed-systems papers', N, E,
                   'Grey boxes are not summarised here (Chubby, Cassandra) but carry the line. Dashed: idea reused (vector clocks extend Lamport clocks).', 272)


@fig('lin-gen')
def _():
    N = {
        'vae': (10, 20, 90, 'VAE 2013/14', ['latent + ELBO'], 'run'),
        'gan': (10, 70, 90, 'GAN 2014', ['adversarial loss'], 'run'),
        'unet': (10, 120, 90, 'U-Net 2015', ['denoiser backbone'], 'idle'),
        'ddpm': (140, 120, 90, 'DDPM 2020', ['predict the noise'], 'run'),
        'ldm': (270, 70, 112, 'Latent diffusion 2021/22', ['diffuse in a VAE latent'], 'ok'),
        'clip': (270, 16, 90, 'CLIP 2021', ['text encoder'], 'idle'),
        'sd': (420, 70, 90, 'Stable Diffusion', ['LDM + CLIP text'], 'idle'),
        'fm': (270, 140, 100, 'Flow matching 2022/23', ['regress a velocity'], 'ok'),
        'sd3': (410, 140, 90, 'SD3 (2024)', ['rectified flow'], 'idle'),
        'pn': (10, 180, 90, 'PointNet 2016/17', ['sets of points'], 'work'),
        'nerf': (140, 180, 90, 'NeRF 2020', ['MLP radiance field'], 'work'),
        'gs': (270, 180, 100, '3D Gaussians 2023', ['rasterised splats'], 'ok'),
        'lss': (410, 180, 60, 'LSS 2020', ['lift to BEV'], 'work'),
        'bevf': (480, 180, 60, 'BEVFormer', ['2022'], 'work'),
        'uni': (500, 230, 90, 'UniAD 2022/23', ['plan-oriented'], 'ok'),
    }
    E = [('vae', 'ldm'), ('gan', 'ldm', 'd'), ('unet', 'ddpm'), ('ddpm', 'ldm'), ('clip', 'sd'), ('ldm', 'sd'), ('ddpm', 'fm', 'd'),
         ('fm', 'sd3'), ('nerf', 'gs'), ('lss', 'bevf'), ('bevf', 'uni')]
    return lineage('f132d', 'Lineage of generative and 3D papers', N, E,
                   'Grey: products, not papers summarised here. Dashed: the GAN loss trains LDM\'s autoencoder; diffusion is one path of flow matching.', 280)


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
