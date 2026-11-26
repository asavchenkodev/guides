"""Figures of ch/backend-system-design.html. Part A (chapters 1-7) here, part B in figs_b.py."""
import math
from pathlib import Path
from svglib import Svg, C, KIND

HERE = Path(__file__).resolve().parent
FIGS = {}
ARW = {'teal': 't', 'red': 'r', 'ink': 'k', 'green': 'g', 'muted': 'm', 'amber': 'a'}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


def actors(s, names, xs, y0, y1, w=96, kinds=None):
    for i, (n, x) in enumerate(zip(names, xs)):
        k = kinds[i] if kinds else 'idle'
        s.box(x - w / 2, y0, w, 20, n, kind=k, size=6.4)
        s.line(x, y0 + 20, x, y1, C['line'], 0.8, dash='3 3')


def msg(s, x1, x2, y, label, col='teal', dash=None, size=6.0, lab_dy=-3, anchor='middle', lx=None):
    s.line(x1, y, x2, y, C[col], 1.1, arrow=ARW[col], dash=dash)
    if label:
        s.text(lx if lx is not None else (x1 + x2) / 2, y + lab_dy, label, size=size,
               fill=C['ink'] if col in ('teal', 'muted') else C[col + '_d'] if col + '_d' in C else C[col], anchor=anchor)


def note(s, x, y, w, h, text, kind='wait', size=5.9):
    s.box(x, y, w, h, None, text if isinstance(text, (list, tuple)) else [text], kind=kind, size=size)


# ---------------------------------------------------------------- chapter 1
@fig('latency')
def _():
    rows = [('Main memory reference', 100e-9, 'teal', '100 ns'),
            ('Redis GET, server time', 2e-6, 'teal', '~2 µs'),
            ('NVMe SSD random 4 KB read', 80e-6, 'amber', '~80 µs'),
            ('Indexed query, 2M rows, PostgreSQL (measured)', 97e-6, 'teal', '0.10 ms'),
            ('Redis GET round trip, loopback (measured)', 0.2e-3, 'teal', '0.2 ms'),
            ('Round trip inside one datacenter', 0.5e-3, 'teal', '~0.5 ms'),
            ('Send 1 MB over 10 Gbit/s', 0.8e-3, 'teal', '0.8 ms'),
            ('HDD seek', 10e-3, 'amber', '~10 ms'),
            ('Same query without index: full scan (measured)', 56e-3, 'red', '56 ms'),
            ('Round trip Frankfurt ↔ US East', 90e-3, 'red', '~90 ms'),
            ('Round trip Frankfurt ↔ Sydney', 280e-3, 'red', '~280 ms')]
    H = 34 + 15 * len(rows) + 22
    s = Svg(600, H, 'f11', 'Latency ladder on a logarithmic scale from 100 nanoseconds to 280 milliseconds')
    x0, x1 = 238, 560
    X = lambda t: x0 + (math.log10(t) + 9) / 9 * (x1 - x0)
    for e, lab in [(-9, '1 ns'), (-7, '100 ns'), (-6, '1 µs'), (-5, '10 µs'), (-4, '100 µs'), (-3, '1 ms'),
                   (-2, '10 ms'), (-1, '100 ms'), (0, '1 s')]:
        x = X(10 ** e)
        s.line(x, 22, x, H - 18, C['line'], 0.6, dash='2 3')
        s.text(x, H - 8, lab, size=6, fill=C['muted'])
    s.text(x0, 14, 'log scale: every grid line is 10× the previous', size=6, fill=C['muted'], anchor='start')
    for i, (lab, t, col, v) in enumerate(rows):
        y = 30 + i * 15
        s.text(x0 - 6, y + 7.5, lab, size=6.2, anchor='end')
        s.rect(x0, y + 1, X(t) - x0, 9, fill=C[col + '_bg'], stroke=C[col], sw=0.7, rx=1.5)
        s.text(X(t) + 4, y + 8, v, size=6.1, anchor='start', weight=600, fill=C['ink'])
    return s.render()


@fig('method')
def _():
    s = Svg(600, 118, 'f12', 'The six steps of a system design discussion with a typical time budget for 45 minutes')
    steps = [('1 Requirements', ['features in scope', 'users, scale, SLOs', 'read/write mix'], '~5 min', 'idle'),
             ('2 Estimates', ['QPS avg and peak', 'storage per year', 'bandwidth'], '~5 min', 'idle'),
             ('3 API and data', ['endpoints', 'entities, keys', 'access patterns'], '5–10 min', 'idle'),
             ('4 High level', ['boxes and arrows', 'read path', 'write path'], '~10 min', 'run'),
             ('5 Deep dives', ['the bottleneck', 'failures, hot keys', 'consistency'], '10–15 min', 'work'),
             ('6 Wrap-up', ['trade-offs', 'what at 10×', 'monitoring'], '~5 min', 'idle')]
    w, g = 90, 8
    for i, (t, rows, tm, k) in enumerate(steps):
        x = 8 + i * (w + g)
        s.box(x, 18, w, 52, t, rows, kind=k, size=6.0)
        s.text(x + w / 2, 82, tm, size=6.2, fill=C['muted'])
        if i < 5:
            s.line(x + w, 44, x + w + g, 44, C['teal'], 1.0, arrow='t')
    s.path('M 157 90 C 157 108, 353 108, 353 90', C['amber'], 1.0, arrow='a', dash='3 2')
    s.text(255, 114, 'the numbers decide which boxes step 4 needs', size=6.1, fill=C['amber_d'])
    return s.render()


FIGS['cap-plot'] = dyn(600, 196, 'f13', 'Capacity estimate: request rates, storage and bandwidth on a log scale', 'cap-dyn')


# ---------------------------------------------------------------- chapter 2
@fig('grow')
def _():
    s = Svg(600, 300, 'f21', 'The photo service grows from one server to a sharded, multi-region system in six steps',
            svg_id='grow')
    s.raw('<style>#grow [data-step]:not(.on){opacity:0}</style>')
    s.box(8, 128, 58, 40, 'Users', ['phones,', 'browsers'], kind='idle', size=6.0)
    # step 1
    s.g(step='1')
    s.box(150, 110, 150, 76, 'One server', ['web app (Python/Go/Java)', 'PostgreSQL', 'photos on local disk'], kind='run', size=6.2)
    s.line(66, 148, 150, 148, C['teal'], 1.1, arrow='t')
    s.text(300, 288, 'Fine to ~100 req/s and one disk of photos; one failure takes everything down.', size=6.4, fill=C['muted'])
    s.end()
    # step 2: split data out
    s.g(step='2')
    s.box(265, 128, 90, 40, 'App server', ['one VM'], kind='run', size=6.2)
    s.line(66, 148, 265, 148, C['teal'], 1.1, arrow='t')
    s.text(300, 288, 'Database and photo files leave the app box: each can be sized and backed up on its own.', size=6.4, fill=C['muted'])
    s.end()
    s.g(step='2 3 4 5')
    s.box(390, 128, 100, 40, 'PostgreSQL primary', ['all reads and writes'], kind='work', size=6.0)
    s.end()
    s.g(step='2 3 4 5 6')
    s.box(510, 60, 82, 44, 'Object storage', ['photo bytes', '(S3, GCS, MinIO)'], kind='work', size=5.9)
    s.path('M 330 128 V 114 H 551 V 104', C['teal'], 1.0, arrow='t')
    s.line(355, 148, 390, 148, C['teal'], 1.0, arrow='t')
    s.end()
    # step 3: LB + N stateless app servers
    s.g(step='3 4 5 6')
    s.box(160, 128, 70, 40, 'Load balancer', ['health checks'], kind='idle', size=6.0)
    s.line(66, 148, 160, 148, C['teal'], 1.1, arrow='t')
    s.rect(271, 122, 90, 40, fill=C['teal_bg'], stroke=C['teal'], sw=0.6)
    s.rect(268, 125, 90, 40, fill=C['teal_bg'], stroke=C['teal'], sw=0.6)
    s.box(265, 128, 90, 40, 'App servers ×N', ['stateless, sessions', 'in Redis or tokens'], kind='run', size=5.9)
    s.line(230, 148, 265, 148, C['teal'], 1.0, arrow='t')
    s.end()
    s.g(step='3')
    s.text(300, 288, 'Stateless app servers behind a load balancer: add machines for CPU, survive one crash.', size=6.4, fill=C['muted'])
    s.end()
    # step 4: read path: cache, CDN, replicas
    s.g(step='4 5 6')
    s.box(390, 60, 100, 40, 'Redis cache', ['hot rows, feeds,', 'sessions'], kind='lock', size=5.9)
    s.line(340, 128, 400, 100, C['teal'], 1.0, arrow='t')
    s.box(80, 40, 72, 36, 'CDN edge', ['photo bytes', 'near users'], kind='ok', size=5.9)
    s.line(37, 128, 100, 76, C['green'], 1.0, arrow='g')
    s.path('M 152 50 H 580', C['green'], 1.0, dash='3 2')
    s.path('M 580 50 V 60', C['green'], 1.0, arrow='g', dash='3 2')
    s.end()
    s.g(step='4 5')
    s.box(390, 186, 100, 34, 'Read replicas ×2', ['async copies'], kind='work', size=5.9)
    s.line(440, 168, 440, 186, C['amber'], 1.0, arrow='a', dash='3 2')
    s.line(355, 160, 390, 196, C['teal'], 1.0, arrow='t')
    s.end()
    s.g(step='4')
    s.text(300, 288, 'Reads dominate (≈100 views per upload): CDN for bytes, cache for hot rows, replicas for the rest.', size=6.4, fill=C['muted'])
    s.end()
    # step 5: queue + workers
    s.g(step='5 6')
    s.box(265, 232, 90, 34, 'Queue / log', ['Kafka, SQS'], kind='wait', size=6.0)
    s.line(310, 168, 310, 232, C['amber'], 1.0, arrow='a')
    s.box(390, 232, 100, 34, 'Workers', ['thumbnails, fan-out', 'notifications'], kind='run', size=5.9)
    s.line(355, 249, 390, 249, C['amber'], 1.0, arrow='a')
    s.end()
    s.g(step='5')
    s.text(300, 288, 'Slow work leaves the request path: the upload returns after the queue write, workers do the rest.', size=6.4, fill=C['muted'])
    s.end()
    # step 6: shards + regions
    s.g(step='6')
    s.box(390, 128, 100, 92, 'DB shards ×N', ['user_id → shard', 'each: leader +', '2 replicas', 'resharding by', 'moving partitions'], kind='work', size=5.9)
    s.line(355, 148, 390, 148, C['teal'], 1.0, arrow='t')
    s.box(505, 150, 88, 70, 'Region 2', ['same stack', 'GeoDNS routes', 'users; async', 'cross-region', 'replication'], kind='idle', size=5.8)
    s.line(490, 185, 505, 185, C['muted'], 1.0, dash='3 2', arrow='m', start_arrow=True)
    s.text(300, 288, 'Writes outgrow one primary: partition by user; a second region for latency and disaster recovery.', size=6.4, fill=C['muted'])
    s.end()
    return s.render()


# ---------------------------------------------------------------- chapter 3
@fig('reqpath')
def _():
    s = Svg(600, 168, 'f31', 'Path of one request from the phone through DNS, CDN, load balancers and gateway to services')
    hops = [('Client', ['app or browser', 'keeps TLS', 'connection open'], 'idle'),
            ('CDN edge', ['TLS near user', 'caches GET', 'photos, JS'], 'ok'),
            ('L4 load balancer', ['per TCP connection', 'by IP and port', 'millions of conn.'], 'idle'),
            ('L7 proxy / gateway', ['per HTTP request', 'TLS, auth, limits', 'route by path'], 'run'),
            ('Services', ['photo, feed,', 'user, search', 'many replicas'], 'run'),
            ('Data', ['cache, DB,', 'object store,', 'queues'], 'work')]
    w, g = 84, 15
    for i, (t, rows, k) in enumerate(hops):
        x = 6 + i * (w + g)
        s.box(x, 62, w, 50, t, rows, kind=k, size=6.0)
        if i < 5:
            s.line(x + w, 87, x + w + g, 87, C['teal'], 1.1, arrow='t')
    s.box(60, 8, 100, 30, 'DNS (GeoDNS)', ['name → nearest edge IP'], kind='idle', size=5.9)
    s.path('M 30 62 V 23 H 60', C['muted'], 1.0, arrow='m', dash='3 2')
    s.text(36, 52, '1 resolve', size=5.9, fill=C['muted'], anchor='start')
    s.text(105, 128, 'cache hit: answer in ~20 ms,', size=6, fill=C['green_d'])
    s.text(105, 137, 'origin never sees it', size=6, fill=C['green_d'])
    s.text(204, 128, 'does not read HTTP:', size=6, fill=C['muted'])
    s.text(204, 137, 'fast, cheap, dumb', size=6, fill=C['muted'])
    s.text(303, 128, 'reads every request:', size=6, fill=C['muted'])
    s.text(303, 137, 'smart, costs CPU', size=6, fill=C['muted'])
    s.text(402, 128, 'stateless; the only', size=6, fill=C['muted'])
    s.text(402, 137, 'place with business logic', size=6, fill=C['muted'])
    s.text(300, 160, 'Each layer can answer, reject or route the request; the further left it is stopped, the cheaper.', size=6.3, fill=C['ink'])
    return s.render()


@fig('lbsim')
def _():
    d = {0.7: [('Round robin', 1.40, 9.41), ('Random', 2.29, 14.91), ('Power of two', 1.30, 7.07), ('Least loaded', 0.81, 5.23)],
         0.9: [('Round robin', 4.00, 26.97), ('Random', 7.11, 45.01), ('Power of two', 2.60, 10.98), ('Least loaded', 1.46, 8.10)]}
    s = Svg(600, 196, 'f32', 'Simulated p50 and p99 latency of four load-balancing policies at 70 and 90 percent load')
    y0, y1 = 22, 160
    Y = lambda v: y1 - v / 50 * (y1 - y0)
    for v in (0, 10, 20, 30, 40, 50):
        s.line(40, Y(v), 590, Y(v), C['line'], 0.5, dash='2 3')
        s.text(34, Y(v) + 2, str(v), size=5.9, fill=C['muted'], anchor='end')
    s.text(40, 14, '× service time', size=6, fill=C['muted'], anchor='end')
    cols = ['amber', 'red', 'teal', 'green']
    for pi, rho in enumerate((0.7, 0.9)):
        bx = 60 + pi * 275
        s.text(bx + 120, 14, f'load {int(rho*100)} % (10 servers)', size=6.6, weight=600)
        for i, (n, p50, p99) in enumerate(d[rho]):
            x = bx + i * 60
            s.rect(x, Y(p99), 40, y1 - Y(p99), fill=C[cols[i] + '_bg'], stroke=C[cols[i]], sw=0.8, rx=1)
            s.rect(x + 8, Y(p50), 24, y1 - Y(p50), fill=C[cols[i]], stroke=C[cols[i]], sw=0.5, rx=1)
            s.text(x + 20, Y(p99) - 3, f'{p99:.1f}', size=6, weight=600)
            s.text(x + 20, y1 + 9, n, size=5.9)
    s.rect(200, 180, 10, 7, fill=C['teal_bg'], stroke=C['teal'], sw=0.8)
    s.text(214, 186, 'p99', size=6, anchor='start')
    s.rect(260, 180, 10, 7, fill=C['teal'], stroke=C['teal'], sw=0.5)
    s.text(274, 186, 'p50', size=6, anchor='start')
    s.text(300, 186, '· exponential service times, Poisson arrivals, 200k requests', size=6, fill=C['muted'], anchor='start')
    return s.render()


# ---------------------------------------------------------------- chapter 4
def seq_cache(write=False):
    s = Svg(600, 176 if not write else 150, 'f41w' if write else 'f41r',
            'Cache-aside ' + ('write: update the database, then delete the cache entry' if write else
                              'read: miss, load from the database, fill the cache; next read hits'))
    xs = [90, 300, 510]
    y1 = 170 if not write else 144
    actors(s, ['App server', 'Redis cache', 'PostgreSQL'], xs, 6, y1, kinds=['run', 'lock', 'work'])
    if not write:
        msg(s, 90, 300, 40, '1  GET photo:42')
        msg(s, 300, 90, 54, 'nil (miss)', col='red', dash='3 2')
        msg(s, 90, 510, 70, '2  SELECT … WHERE id = 42')
        msg(s, 510, 90, 84, 'row (≈1 ms)', col='muted', dash='3 2')
        msg(s, 90, 300, 100, '3  SET photo:42 … EX 3600')
        s.line(20, 112, 580, 112, C['line'], 0.6)
        s.text(24, 122, 'next request', size=6, fill=C['muted'], anchor='start')
        msg(s, 90, 300, 136, 'GET photo:42')
        msg(s, 300, 90, 150, 'value (hit, ≈0.2 ms)', col='green', dash='3 2')
        s.text(300, 166, 'The database is only asked when the cache does not have the key.', size=6.2, fill=C['muted'])
    else:
        msg(s, 90, 510, 40, '1  UPDATE photos SET caption = … WHERE id = 42')
        msg(s, 510, 90, 54, 'COMMIT ok', col='muted', dash='3 2')
        msg(s, 90, 300, 72, '2  DEL photo:42 (not SET)')
        msg(s, 300, 90, 86, '1', col='muted', dash='3 2')
        note(s, 330, 96, 250, 24, ['next read misses and loads the new row;', 'delete is safe to repeat, SET could race'], kind='ok')
        s.text(300, 138, 'Database first, then cache: the database is the source of truth.', size=6.2, fill=C['muted'])
    return s.render()


FIGS['cache-read'] = seq_cache(False)
FIGS['cache-write'] = seq_cache(True)


@fig('cache-race')
def _():
    s = Svg(600, 196, 'f42', 'Invalidation race: a slow reader puts an old value into the cache after the writer deleted it')
    xs = [70, 230, 390, 540]
    actors(s, ['Reader A', 'Redis cache', 'PostgreSQL', 'Writer B'], xs, 6, 172, w=86, kinds=['run', 'lock', 'work', 'run'])
    msg(s, 70, 230, 38, '1 GET → miss')
    msg(s, 70, 390, 54, '2 SELECT → caption v1', lx=200)
    s.rect(60, 60, 20, 60, fill=C['amber_bg'], stroke=C['amber'], sw=0.6)
    s.text(48, 92, 'A pauses', size=5.9, fill=C['amber_d'], anchor='end')
    s.text(48, 100, '(GC, slow net)', size=5.9, fill=C['amber_d'], anchor='end')
    msg(s, 540, 390, 74, '3 UPDATE → v2, COMMIT')
    msg(s, 540, 230, 94, '4 DEL photo:42', lx=470)
    msg(s, 70, 230, 128, '5 SET photo:42 = v1', col='red')
    note(s, 250, 136, 300, 28, ['cache now holds v1 although the database has v2:', 'every reader sees the old caption until the TTL expires'], kind='bad')
    s.text(300, 190, 'Fixes: a short TTL as the backstop, leases (cache refuses A\'s SET after B\'s delete), or versioned values.', size=6.1, fill=C['muted'])
    return s.render()


@fig('zipf')
def _():
    d = {0.8: [10.0, 23.2, 47.9], 1.0: [40.2, 58.4, 76.7]}
    s = Svg(600, 170, 'f43', 'LRU hit ratio for Zipf popularity with caches holding 0.1, 1 and 10 percent of keys')
    y0, y1 = 22, 132
    Y = lambda v: y1 - v / 100 * (y1 - y0)
    for v in (0, 25, 50, 75, 100):
        s.line(46, Y(v), 590, Y(v), C['line'], 0.5, dash='2 3')
        s.text(40, Y(v) + 2, f'{v} %', size=5.9, fill=C['muted'], anchor='end')
    names = ['cache = 0.1 % of keys', '1 %', '10 %']
    for gi, a in enumerate((0.8, 1.0)):
        bx = 80 + gi * 260
        s.text(bx + 100, 14, f'Zipf α = {a}' + ('  (flatter popularity)' if a == 0.8 else '  (typical web skew)'), size=6.5, weight=600)
        for i, v in enumerate(d[a]):
            x = bx + i * 72
            s.rect(x, Y(v), 52, y1 - Y(v), fill=C['teal_bg'], stroke=C['teal'], sw=0.8, rx=1)
            s.text(x + 26, Y(v) - 3, f'{v:.0f} %', size=6.2, weight=600)
            s.text(x + 26, y1 + 10, names[i] if i else '0.1 %', size=5.9)
    s.text(300, 160, '1M keys, 2M requests, cold start included. A cache of 1 % of the keys absorbs about half of the reads at web-like skew.', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 5
@fig('btree')
def _():
    s = Svg(600, 170, 'f51b', 'B-tree: pages on disk, updated in place after the change is logged in the write-ahead log')
    s.box(250, 10, 100, 26, 'root page', ['keys 100 | 500'], kind='idle', size=6)
    for i, (x, t) in enumerate([(90, '1–99'), (250, '100–499'), (410, '500–…')]):
        s.box(x, 58, 100, 26, 'inner page', [t], kind='idle', size=6)
        s.line(300, 36, x + 50, 58, C['muted'], 0.9)
    for i, x in enumerate([40, 150, 260, 370, 480]):
        k = 'run' if i == 2 else 'idle'
        s.box(x, 106, 90, 28, 'leaf page 8 KB', ['sorted rows / row ids'], kind=k, size=5.9)
    for a, b in [(140, 85), (140, 195), (300, 305), (460, 415), (460, 525)]:
        s.line(a, 84, b, 106, C['muted'], 0.9)
    s.text(305, 146, 'UPDATE id 250: append to WAL (sequential), change the leaf page in memory,', size=6.1)
    s.text(305, 155, 'write it back later. Reads: ~3–4 page visits, upper levels cached in RAM.', size=6.1)
    s.text(305, 165, 'Full page → split into two. Random writes touch random pages.', size=6.1, fill=C['muted'])
    return s.render()


@fig('lsm')
def _():
    s = Svg(600, 170, 'f51l', 'LSM tree: writes go to a log and a memtable, are flushed as sorted files and merged by compaction')
    s.box(10, 20, 90, 34, 'write k = v', ['put / delete', '(tombstone)'], kind='run', size=6)
    s.box(130, 6, 110, 28, 'WAL (append)', ['for crash recovery'], kind='idle', size=5.9)
    s.box(130, 44, 110, 34, 'memtable', ['sorted, in RAM', '~64 MB'], kind='lock', size=5.9)
    s.line(100, 32, 130, 20, C['teal'], 1, arrow='t')
    s.line(100, 40, 130, 58, C['teal'], 1, arrow='t')
    s.line(240, 61, 280, 61, C['amber'], 1, arrow='a')
    s.text(260, 55, 'flush', size=5.9, fill=C['amber_d'])
    for lvl, (y, n, wdt, lab) in enumerate([(44, 3, 40, 'L0: SSTables, overlapping'), (88, 4, 40, 'L1: 10× bigger, no overlap'),
                                            (130, 5, 40, 'L2: 10× bigger again')]):
        for j in range(n):
            s.rect(280 + j * (wdt + 4), y, wdt, 22, fill=C['amber_bg'], stroke=C['amber'], sw=0.7, rx=2)
        s.text(280 + n * (wdt + 4) + 4, y + 14, lab, size=5.9, anchor='start')
    s.path('M 340 66 V 88', C['muted'], 1, arrow='m', dash='3 2')
    s.path('M 340 110 V 130', C['muted'], 1, arrow='m', dash='3 2')
    s.text(346, 80, 'compaction merges files and drops old versions', size=5.8, fill=C['muted'], anchor='start')
    s.box(10, 96, 230, 52, 'read k', ['memtable → L0 → L1 → L2, newest first;', 'a Bloom filter per file skips files that', 'cannot contain k; range scans merge all levels'], kind='idle', size=5.9, align='start')
    s.text(300, 166, 'Writes are sequential (fast); the cost moves to compaction (write amplification) and to reads.', size=6.1, fill=C['muted'])
    return s.render()


@fig('skew')
def _():
    s = Svg(600, 208, 'f52', 'Write skew measured on PostgreSQL 16: two doctors go off call at the same time')
    xs = [110, 300, 490]
    actors(s, ['Tx A (Alice)', 'PostgreSQL', 'Tx B (Bob)'], xs, 6, 150, kinds=['run', 'work', 'run'])
    msg(s, 110, 300, 38, 'SELECT count(*) on duty → 2')
    msg(s, 490, 300, 54, 'SELECT count(*) on duty → 2')
    msg(s, 110, 300, 74, 'UPDATE alice: off duty')
    msg(s, 490, 300, 90, 'UPDATE bob: off duty')
    msg(s, 110, 300, 110, 'COMMIT → ok', col='green')
    msg(s, 490, 300, 130, 'COMMIT → ?', col='amber')
    note(s, 20, 158, 270, 38, ['REPEATABLE READ (snapshot isolation): commit ok,', 'different rows were written, so no conflict is seen;',
                               'nobody is on duty: invariant broken'], kind='bad')
    note(s, 310, 158, 280, 38, ['SERIALIZABLE (SSI): commit fails with SQLSTATE 40001', '"could not serialize access due to read/write',
                                'dependencies"; B retries, sees 1 on duty, stays'], kind='ok')
    return s.render()


# ---------------------------------------------------------------- chapter 6
@fig('repl')
def _():
    s = Svg(600, 214, 'f61', 'Asynchronous replication: the user edits a caption and then reads an old copy from a lagging follower')
    xs = [60, 200, 370, 530]
    actors(s, ['User', 'App server', 'Leader', 'Follower'], xs, 6, 178, w=90, kinds=['idle', 'run', 'work', 'work'])
    msg(s, 60, 200, 38, 'PUT caption')
    msg(s, 200, 370, 52, 'UPDATE … COMMIT')
    s.rect(363, 56, 14, 10, fill=C['teal_bg'], stroke=C['teal'], sw=0.6)
    s.text(380, 64, 'WAL lsn 9001', size=5.8, anchor='start', fill=C['muted'])
    msg(s, 370, 200, 72, 'ok', col='muted', dash='3 2')
    msg(s, 200, 60, 84, '200 OK', col='muted', dash='3 2')
    s.path('M 370 92 L 530 150', C['amber'], 1.1, arrow='a', dash='4 2')
    s.text(482, 98, 'WAL stream (async): lag', size=5.9, fill=C['amber_d'], anchor='start')
    s.text(482, 106, 'ms normally, seconds under load', size=5.9, fill=C['amber_d'], anchor='start')
    msg(s, 60, 200, 104, 'GET photo (reload)')
    msg(s, 200, 530, 118, 'SELECT (reads go to replicas)', lx=300)
    msg(s, 530, 200, 134, 'old caption', col='red', dash='3 2', lx=300)
    msg(s, 200, 60, 146, 'old caption!', col='red', dash='3 2')
    s.rect(523, 150, 14, 10, fill=C['teal_bg'], stroke=C['teal'], sw=0.6)
    s.text(520, 170, 'applies lsn 9001 now', size=5.8, anchor='end', fill=C['muted'])
    s.text(300, 194, 'Read-your-writes fix: for a few seconds after a user writes, route that user\'s reads to the leader,', size=6.1)
    s.text(300, 204, 'or remember the commit position (LSN) and read from a follower only once it has replayed that far.', size=6.1)
    return s.render()


# ---------------------------------------------------------------- chapter 7
@fig('partition')
def _():
    s = Svg(600, 170, 'f71', 'Range partitioning keeps keys sorted but creates hot spots; hash partitioning spreads load but loses order')
    s.text(150, 14, 'Range partitioning (by key)', size=6.8, weight=600)
    s.text(450, 14, 'Hash partitioning (by hash of key)', size=6.8, weight=600)
    for i, (lab, load) in enumerate([('A–F', 0.3), ('G–M', 0.35), ('N–S', 0.3), ('T–Z', 0.25)]):
        y = 26 + i * 22
        s.box(20, y, 70, 18, f'P{i}: {lab}', kind='idle', size=6)
        s.rect(96, y + 4, load * 160, 10, fill=C['teal_bg'], stroke=C['teal'], sw=0.6, rx=1)
    s.text(150, 124, 'Range scan "names G..H" asks one partition.', size=6.1)
    s.text(20, 140, 'Key = timestamp:', size=6.1, anchor='start', weight=600)
    for i in range(4):
        s.rect(96 + i * 44, 133, 40, 10, fill=C['red_bg'] if i == 3 else C['grey_bg'], stroke=C['red'] if i == 3 else C['line'], sw=0.7, rx=1)
    s.text(150, 158, 'all new writes hit the last partition: a hot spot.', size=6.1, fill=C['red'])
    s.line(300, 10, 300, 165, C['line'], 0.6)
    for i in range(4):
        y = 26 + i * 22
        s.box(320, y, 70, 18, f'P{i}: h mod 4 = {i}', kind='idle', size=5.9)
        s.rect(396, y + 4, 0.3 * 160, 10, fill=C['teal_bg'], stroke=C['teal'], sw=0.6, rx=1)
    s.text(450, 124, 'Even load, also for timestamps and sequential ids.', size=6.1)
    s.text(450, 140, 'Range scan asks every partition (scatter-gather).', size=6.1, fill=C['red'])
    s.text(450, 158, 'Compound key (user_id, ts): hash user, sort by ts inside.', size=6.1, fill=C['green_d'])
    return s.render()


FIGS['ring-plot'] = dyn(600, 232, 'f72', 'Consistent hashing ring with virtual nodes, the load per node and the keys moved when a node is added', 'ring-dyn')

exec((HERE / 'figs_b.py').read_text(encoding='utf-8'))
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
