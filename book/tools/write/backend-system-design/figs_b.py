# Part B of the figures (chapters 8-13); executed inside figs.py, shares its helpers.

# ---------------------------------------------------------------- chapter 8
@fig('models')
def _():
    s = Svg(600, 196, 'f81', 'Consistency models from strongest to weakest, with what they promise and where they are used')
    rows = [('Linearizable', 'one copy, real-time order: a read sees every write that finished before it',
             'etcd, ZooKeeper writes, Spanner, a single PostgreSQL leader', 'bad'),
            ('Sequential', 'one order that all clients agree on, respecting each client\'s own order',
             'ZooKeeper reads (sync to upgrade)', 'wait'),
            ('Causal', 'if B depends on A, everyone sees A before B; unrelated writes may differ',
             'MongoDB causal sessions, COPS research systems', 'work'),
            ('Session guarantees', 'read-your-writes, monotonic reads, consistent prefix, for one client',
             'sticky routing, LSN tokens, DynamoDB/Cosmos options', 'lock'),
            ('Eventual', 'if writes stop, replicas converge; any read may be stale meanwhile',
             'DNS, Cassandra at ONE, async replicas, caches', 'ok')]
    for i, (n, d, ex, k) in enumerate(rows):
        y = 10 + i * 34
        s.box(40, y, 110, 28, n, kind=k, size=6.6)
        s.text(160, y + 12, d, size=6.1, anchor='start')
        s.text(160, y + 22, 'e.g. ' + ex, size=5.9, anchor='start', fill=C['muted'])
    s.line(20, 14, 20, 170, C['muted'], 1.0, arrow='m', start_arrow=True)
    s.text(14, 186, 'weaker: cheaper, available in partitions', size=5.9, fill=C['muted'], anchor='start')
    s.text(14, 6 + 0, '', size=5)
    s.text(590, 186, 'stronger: needs coordination (a leader or a quorum) per operation', size=5.9, fill=C['muted'], anchor='end')
    return s.render()


@fig('quorum')
def _():
    s = Svg(600, 168, 'f82', 'Quorum with N=3, W=2, R=2: every read set overlaps every write set in at least one replica')
    pos = [(90, 70), (170, 40), (170, 110)]
    for i, (x, y) in enumerate(pos):
        s.circle(x, y, 20, fill=C['grey_bg'], stroke=C['ink'], sw=0.9)
        s.text(x, y + 2, f'R{i+1}', size=6.6, weight=600)
    s.text(x, y + 30, '', size=5)
    s.path('M 64 70 C 60 20, 200 10, 196 40 C 192 64, 110 96, 64 70 Z', C['teal'], 1.2, fill='none', dash='4 2')
    s.text(118, 18, 'write set W = 2 (v7)', size=6, fill=C['teal_d'])
    s.path('M 64 70 C 60 120, 200 140, 196 110 C 192 86, 110 50, 64 70 Z', C['amber'], 1.2, fill='none', dash='4 2')
    s.text(118, 146, 'read set R = 2', size=6, fill=C['amber_d'])
    s.text(40, 70, 'v7', size=6.2, weight=600, fill=C['green_d'], anchor='end')
    s.text(198, 40, 'v7', size=6.2, weight=600, fill=C['green_d'], anchor='start')
    s.text(198, 113, 'v6', size=6.2, weight=600, fill=C['red'], anchor='start')
    rows = [('N=3, W=2, R=2', 'W+R > N: overlap, reads see v7; tolerates 1 node down', 'ok'),
            ('N=3, W=3, R=1', 'fast reads; any node down blocks writes', 'wait'),
            ('N=3, W=1, R=1', 'fastest, no overlap: stale reads possible', 'bad'),
            ('N=5, W=3, R=3', 'tolerates 2 nodes down for both', 'ok')]
    for i, (c, t, k) in enumerate(rows):
        y = 18 + i * 30
        s.box(250, y, 86, 22, c, kind=k, size=6.2)
        s.text(344, y + 14, t, size=6.1, anchor='start')
    s.text(420, 160, 'The read takes the newest version it sees (by version number) and repairs R3.', size=5.9, fill=C['muted'])
    return s.render()


@fig('raft')
def _():
    s = Svg(600, 214, 'f83', 'Raft step by step: election, log replication, commit at a majority, leader failure', svg_id='raft')
    s.raw('<style>#raft [data-step]:not(.on){opacity:0}</style>')
    xs = [70, 185, 300, 415, 530]
    Y = 64
    # per step: roles, terms, log lengths (committed index), messages
    F, Cd, L, X = 'follower', 'candidate', 'leader', 'down'
    steps = {
        1: dict(r=[F, F, Cd, F, F], t=[1, 1, 2, 1, 1], log=[6, 6, 6, 6, 5], com=6, msgs=[(2, j, 'RequestVote t2', 'amber') for j in (0, 1, 3, 4)],
                note='S3\'s randomised election timeout (150–300 ms) fires first: it becomes candidate for term 2 and votes for itself.'),
        2: dict(r=[F, F, L, F, F], t=[2, 2, 2, 2, 2], log=[6, 6, 6, 6, 5], com=6, msgs=[(j, 2, 'yes', 'green') for j in (0, 1, 3)],
                note='S1, S2, S4 grant their vote (S3\'s log is at least as up to date as theirs): 4 of 5 votes, S3 is leader of term 2.'),
        3: dict(r=[F, F, L, F, F], t=[2, 2, 2, 2, 2], log=[6, 6, 7, 6, 5], com=6, msgs=[(2, j, 'AppendEntries #7', 'teal') for j in (0, 1, 3, 4)],
                note='A client writes x = 5. The leader appends it as entry 7 to its own log and sends it to all followers.'),
        4: dict(r=[F, F, L, F, F], t=[2, 2, 2, 2, 2], log=[7, 7, 7, 6, 5], com=7, msgs=[(j, 2, 'ok', 'green') for j in (0, 1)],
                note='S1 and S2 acknowledge: 3 of 5 have entry 7, so it is committed and applied; the client gets its answer. S4, S5 catch up later.'),
        5: dict(r=[L, F, X, F, F], t=[3, 3, 2, 3, 3], log=[7, 7, 7, 6, 5], com=7, msgs=[(0, j, 'RequestVote t3', 'amber') for j in (1, 3, 4)],
                note='S3 crashes. S5 cannot win (its log is shorter, voters refuse); S1 wins term 3. Committed entry 7 survives in S1 and S2.'),
    }
    col = {F: ('idle', 'follower'), Cd: ('wait', 'candidate'), L: ('run', 'LEADER'), X: ('bad', 'crashed')}
    for k, st in steps.items():
        s.g(step=str(k))
        for i, x in enumerate(xs):
            kind, lab = col[st['r'][i]]
            s.box(x - 42, Y - 18, 84, 34, f'S{i+1} · term {st["t"][i]}', [lab], kind=kind, size=6.2)
            for e in range(1, 8):
                ex = x - 42 + (e - 1) * 12
                if e <= st['log'][i]:
                    fill = C['green_bg'] if e <= st['com'] else C['amber_bg']
                    stroke = C['green'] if e <= st['com'] else C['amber']
                    s.rect(ex, 100, 11, 14, fill=fill, stroke=stroke, sw=0.6, rx=1)
                    s.text(ex + 5.5, 110, str(e), size=5.6)
                else:
                    s.rect(ex, 100, 11, 14, fill='none', stroke=C['line'], sw=0.5, rx=1, extra='stroke-dasharray="2 2"')
        for (a, b, lab, c) in st['msgs']:
            xa, xb = xs[a], xs[b]
            yy = 26 if c != 'green' else 140
            s.path(f'M {xa} {Y - 18 if yy < Y else Y + 52} Q {(xa + xb) / 2} {yy - (8 if yy < Y else -8)} {xb} {Y - 18 if yy < Y else Y + 52}',
                   C[c], 1.0, arrow=ARW[c])
        mid = sorted(st['msgs'], key=lambda m: abs(xs[m[1]] - xs[m[0]]))[0] if st['msgs'] else None
        if mid:
            s.text(300, 12 if mid[3] != 'green' else 162, mid[2] + ' →' if mid[3] != 'green' else '← ' + mid[2], size=6.2, weight=600,
                   fill=C[mid[3] + '_d'] if mid[3] + '_d' in C else C[mid[3]])
        s.text(300, 182, st['note'], size=6.1)
        s.end()
    s.rect(160, 196, 10, 8, fill=C['green_bg'], stroke=C['green'], sw=0.6)
    s.text(174, 203, 'committed log entry', size=6, anchor='start')
    s.rect(270, 196, 10, 8, fill=C['amber_bg'], stroke=C['amber'], sw=0.6)
    s.text(284, 203, 'appended, not yet committed', size=6, anchor='start')
    return s.render()


# ---------------------------------------------------------------- chapter 9
@fig('kafka')
def _():
    s = Svg(600, 214, 'f91', 'Kafka topic with three partitions, two consumer groups and their committed offsets')
    s.box(8, 70, 70, 50, 'Producers', ['upload service', 'key = photo_id'], kind='run', size=6)
    s.text(300, 12, 'topic photo-uploaded: 3 partitions, each replicated to 3 brokers', size=6.6, weight=600)
    for p in range(3):
        y = 30 + p * 52
        s.text(108, y + 12, f'P{p}', size=6.5, weight=600, anchor='end')
        n = [10, 8, 9][p]
        for o in range(n):
            s.rect(114 + o * 24, y, 22, 18, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=1)
            s.text(125 + o * 24, y + 12, str(o), size=5.8)
        s.line(114 + n * 24 + 2, y + 9, 114 + n * 24 + 18, y + 9, C['muted'], 0.8, arrow='m')
        s.text(114 + n * 24 + 22, y + 12, 'append', size=5.8, fill=C['muted'], anchor='start')
        ca, cb = [7, 5, 9][p], [3, 2, 4][p]
        s.line(114 + ca * 24, y + 20, 114 + ca * 24, y + 30, C['teal'], 1.2)
        s.text(114 + ca * 24 + 2, y + 30, 'A', size=5.8, fill=C['teal_d'], anchor='start', weight=600)
        s.line(114 + cb * 24, y + 20, 114 + cb * 24, y + 30, C['violet'], 1.2)
        s.text(114 + cb * 24 + 2, y + 30, 'B', size=5.8, fill=C['violet'], anchor='start', weight=600)
        s.line(78, 95, 112, y + 9, C['teal'], 0.8, arrow='t')
    s.box(430, 30, 160, 70, 'Group A: thumbnailer', ['3 consumers, one per partition', 'committed offsets 7 | 5 | 9', 'lag = end − committed'], kind='run', size=6)
    s.box(430, 114, 160, 70, 'Group B: feed fan-out', ['2 consumers share 3 partitions', 'reads the same data again,', 'at its own pace (behind: 3 | 2 | 4)'], kind='work', size=6)
    s.text(300, 204, 'Order holds inside one partition only; the key chooses the partition. Messages stay for the retention time, not until read.', size=6.0, fill=C['muted'])
    return s.render()


def seq_delivery(first_commit):
    s = Svg(600, 158, 'f92a' if first_commit else 'f92b',
            ('At-most-once: commit the offset, then process; a crash loses the message' if first_commit else
             'At-least-once: process, then commit; a crash repeats the message'))
    xs = [90, 300, 510]
    actors(s, ['Kafka', 'Consumer', 'Database'], xs, 6, 120, kinds=['wait', 'run', 'work'])
    msg(s, 90, 300, 38, 'poll → offset 41')
    if first_commit:
        msg(s, 300, 90, 56, 'commit offset 42')
        s.text(300, 78, '✕ crash', size=7, weight=700, fill=C['red'])
        msg(s, 90, 300, 100, 'after restart: poll → offset 42', col='muted')
        note(s, 330, 88, 250, 22, 'message 41 never processed: lost', kind='bad')
    else:
        msg(s, 300, 510, 56, 'INSERT thumbnail 41')
        s.text(300, 78, '✕ crash before commit', size=7, weight=700, fill=C['red'])
        msg(s, 90, 300, 100, 'after restart: poll → offset 41 again', col='muted')
        note(s, 330, 88, 250, 22, 'processed twice: handler must be idempotent', kind='wait')
    s.text(300, 146, 'Exactly-once effect = at-least-once delivery + idempotent processing (or offsets committed in the same transaction).',
           size=6.0, fill=C['muted'])
    return s.render()


FIGS['deliv-amo'] = seq_delivery(True)
FIGS['deliv-alo'] = seq_delivery(False)


@fig('outbox')
def _():
    s = Svg(600, 186, 'f93', 'Transactional outbox: the event is written in the same database transaction and relayed to Kafka afterwards')
    s.box(10, 20, 108, 50, 'Photo service', ['handles POST /photos'], kind='run', size=6.2)
    s.rect(150, 10, 200, 92, fill=C['teal_bg'], stroke=C['teal'], sw=0.8, extra='stroke-dasharray="4 2"')
    s.text(250, 22, 'one local transaction', size=6.2, fill=C['teal_d'], weight=600)
    s.box(162, 30, 84, 34, 'photos', ['INSERT row'], kind='work', size=6)
    s.box(254, 30, 84, 34, 'outbox', ['INSERT event', 'id, type, payload'], kind='work', size=6)
    s.text(250, 86, 'COMMIT: both or neither', size=6.2, weight=600)
    s.line(118, 45, 162, 45, C['teal'], 1.1, arrow='t')
    s.box(390, 30, 90, 40, 'Relay', ['CDC (Debezium) or', 'poller'], kind='run', size=6)
    s.line(338, 47, 390, 47, C['amber'], 1.1, arrow='a')
    s.text(364, 42, 'tail', size=5.9, fill=C['amber_d'])
    s.box(510, 30, 80, 40, 'Kafka', ['photo-uploaded'], kind='wait', size=6)
    s.line(480, 50, 510, 50, C['amber'], 1.1, arrow='a')
    s.box(390, 104, 200, 34, 'Consumers', ['dedupe by event id (inbox table), so the', 'relay may publish twice after a crash'], kind='ok', size=5.9)
    s.line(550, 70, 550, 104, C['amber'], 1.0, arrow='a')
    note(s, 10, 120, 360, 44, ['Without the outbox (dual write): COMMIT succeeds, then the publish to Kafka fails or', 'the process dies in between, and the event is lost; publish first and the',
                              'database write may fail, and consumers act on something that never happened.'], kind='bad')
    s.text(300, 180, 'The database transaction is the single source of truth; Kafka becomes a reliable, slightly delayed copy of it.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 10
@fig('windows')
def _():
    s = Svg(600, 178, 'f101', 'Fixed window counter versus token bucket for 200 requests sent around a window boundary')
    from svglib import Timeline
    tl = Timeline(s, ['Requests sent', 'Fixed window', 'Token bucket'], x0=96, y0=20, lane_h=24, gap=10, t0=0, t1=120, x1=588)
    tl.seg(0, 59, 59.9, '', kind='work')
    tl.seg(0, 60, 60.9, '', kind='work')
    s.text(tl.x(59.5), tl.y(0) - 3, '100 + 100 in 1.9 s', size=6, weight=600, fill=C['amber_d'])
    tl.seg(1, 0, 59, 'window 1 (limit 100): first 100 pass', kind='idle')
    tl.seg(1, 59, 60.9, '', kind='bad')
    tl.seg(1, 60.9, 120, 'window 2: counter reset, 100 more pass', kind='idle')
    tl.seg(2, 0, 59, 'bucket full: 100 tokens, first 100 pass', kind='ok')
    tl.seg(2, 59, 60.9, '', kind='bad')
    tl.seg(2, 60.9, 120, 'empty; refills 1.7 tokens/s: 3 more pass', kind='wait')
    tl.axis([0, 30, 60, 90, 120], unit=' s')
    s.text(300, 172, 'Measured in the simulation: fixed window 200 pass, sliding log 100, sliding-window counter 102, token bucket 103.', size=6.0, fill=C['muted'])
    return s.render()


FIGS['queue-plot'] = dyn(600, 214, 'f102', 'p99 latency against utilisation for a pool of servers sharing one queue', 'q-dyn')


@fig('idem')
def _():
    s = Svg(600, 214, 'f103', 'Idempotency key: the retried payment request returns the stored response instead of charging twice')
    xs = [60, 210, 380, 530]
    actors(s, ['Client', 'Payments API', 'Key store', 'Card processor'], xs, 6, 172, w=94, kinds=['idle', 'run', 'lock', 'work'])
    msg(s, 60, 210, 36, 'POST /payments  Idempotency-Key: 7f3a')
    msg(s, 210, 380, 50, 'INSERT key 7f3a, state=started')
    msg(s, 210, 530, 64, 'charge 20 €')
    msg(s, 530, 210, 78, 'approved', col='muted', dash='3 2')
    msg(s, 210, 380, 92, 'store 201 + body for 7f3a')
    msg(s, 210, 60, 106, '201 Created', col='red', dash='3 2', lx=120)
    s.text(100, 116, '✕ lost (timeout)', size=6.3, weight=700, fill=C['red'])
    msg(s, 60, 210, 132, 'retry: same key 7f3a')
    msg(s, 210, 380, 146, 'lookup 7f3a → done, 201', lx=300)
    msg(s, 210, 60, 160, '201 Created (stored copy)', col='green', dash='3 2', lx=130)
    note(s, 300, 152, 290, 28, ['second request while state=started → 409 "in progress";', 'same key with a different body → 422; keys expire after ~24 h'], kind='idle')
    s.text(300, 204, 'The key is created by the client once per intent, not per attempt. The server makes the retry safe.', size=6.1, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 11
@fig('k8s')
def _():
    s = Svg(600, 226, 'f111', 'Kubernetes runtime with a service mesh: control plane, nodes with pods and sidecars, services and ingress')
    s.rect(130, 6, 460, 46, fill=C['navy_bg'], stroke=C['line'], sw=0.8)
    s.text(140, 18, 'Control plane', size=6.6, weight=600, anchor='start')
    for i, (t, r) in enumerate([('API server', 'desired state'), ('etcd', 'Raft store'), ('scheduler', 'pod → node'),
                                ('controllers', 'reconcile loops'), ('mesh control', 'config, certs')]):
        s.box(140 + i * 89, 22, 82, 26, t, [r], kind='idle', size=5.8)
    s.box(8, 96, 100, 46, 'Ingress / Gateway', ['TLS, host and', 'path routing'], kind='run', size=6)
    s.line(58, 60, 58, 96, C['teal'], 1.0, arrow='t')
    s.text(58, 58, 'from L4 LB', size=5.9, fill=C['muted'])
    for n in range(2):
        x = 130 + n * 232
        s.rect(x, 64, 222, 132, fill=C['grey_bg'], stroke=C['line'], sw=0.8)
        s.text(x + 8, 76, f'Node {n+1} (VM)  ·  kubelet, container runtime', size=6.1, anchor='start', weight=600)
        for p in range(2):
            px, py = x + 8 + p * 108, 84
            svc = ['photo', 'feed'][p] if n == 0 else ['photo', 'user'][p]
            s.rect(px, py, 100, 72, fill=C['paper'], stroke=C['teal'], sw=0.8, rx=4)
            s.text(px + 50, py + 10, f'Pod: {svc}-7d9f', size=6, weight=600)
            s.box(px + 6, py + 16, 52, 34, 'app', ['container', ':8080'], kind='run', size=5.8)
            s.box(px + 62, py + 16, 34, 34, 'proxy', ['Envoy', 'side-', 'car'], kind='lock', size=5.4)
            s.text(px + 50, py + 62, 'readiness: /healthz', size=5.7, fill=C['muted'])
        s.text(x + 111, 172, 'pods are cattle: replaced, never repaired', size=5.9, fill=C['muted'])
        s.text(x + 111, 184, 'mTLS, retries, metrics in the proxies', size=5.9, fill=C['muted'])
    s.line(108, 119, 138, 119, C['teal'], 1.0, arrow='t')
    s.box(8, 156, 100, 46, 'Service "photo"', ['stable DNS name and', 'virtual IP → ready pods'], kind='idle', size=5.8)
    s.text(300, 214, 'Deployment keeps N replicas; HPA changes N from CPU or request rate; a rolling update replaces pods a few at a time.',
           size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 12
@fig('trace')
def _():
    from svglib import Timeline
    s = Svg(600, 200, 'f121', 'Trace waterfall of one GET /feed request: spans of the services it called, with the slow span highlighted')
    lanes = ['gateway', 'feed-service', '  redis GET feed', '  user-service', '  photo-service', '    SELECT photos', 'auth (async)']
    tl = Timeline(s, lanes, x0=100, y0=14, lane_h=17, gap=4, t0=0, t1=200, x1=588)
    tl.seg(0, 0, 186, 'GET /feed 186 ms', kind='idle')
    tl.seg(1, 4, 182, 'build feed', kind='run')
    tl.seg(2, 6, 8, '', kind='lock')
    tl.seg(3, 10, 32, 'profiles 22 ms', kind='run')
    tl.seg(4, 34, 176, 'photo metadata 142 ms', kind='bad')
    tl.seg(5, 38, 170, 'seq scan 132 ms (missing index)', kind='bad')
    tl.seg(6, 2, 12, '', kind='ok')
    tl.axis([0, 50, 100, 150, 200], unit=' ms')
    s.text(300, 194, 'One trace id travels in the traceparent header; every service adds spans. The fix is visible at a glance.', size=6.0, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------- chapter 13
@fig('shortener')
def _():
    s = Svg(600, 176, 'f131', 'URL shortener: write path creates a short code, read path redirects from cache')
    s.box(8, 64, 64, 40, 'Client', ['POST /links', 'GET /aZ3kQ9x'], kind='idle', size=5.8)
    s.box(96, 64, 72, 40, 'LB + API', ['stateless', 'servers'], kind='run', size=6)
    s.line(72, 84, 96, 84, C['teal'], 1, arrow='t')
    s.box(200, 8, 120, 44, 'ID allocator', ['hands each server a block', 'of 1000 counter values'], kind='lock', size=5.9)
    s.line(150, 64, 210, 52, C['muted'], 1, arrow='m')
    s.text(176, 46, 'write', size=5.9, fill=C['muted'])
    s.box(200, 64, 120, 40, 'Redis cache', ['code → URL', 'hot 20 %'], kind='lock', size=5.9)
    s.line(168, 84, 200, 84, C['teal'], 1, arrow='t')
    s.box(350, 64, 110, 40, 'Key-value DB', ['code → long URL,', 'owner, created'], kind='work', size=5.9)
    s.line(320, 84, 350, 84, C['teal'], 1, arrow='t', dash='3 2')
    s.text(335, 78, 'miss', size=5.8, fill=C['muted'])
    s.box(200, 120, 120, 36, 'Kafka: clicks', ['async, off the hot path'], kind='wait', size=5.9)
    s.line(150, 104, 210, 120, C['amber'], 1, arrow='a')
    s.box(350, 120, 110, 36, 'Analytics store', ['ClickHouse / BigQuery'], kind='work', size=5.9)
    s.line(320, 138, 350, 138, C['amber'], 1, arrow='a')
    s.box(486, 40, 106, 92, 'Numbers', ['100M new links/month', '≈ 40 writes/s', '10:1 reads: 400/s avg,', '~2k/s peak', '5 years: 6B links', '× 500 B = 3 TB', '62^7 = 3.5 T codes'],
          kind='idle', size=5.8)
    s.text(250, 170, 'Code = base62(counter): short, unique, no collision check. 301 is cached by browsers, 302 lets you count clicks.', size=6.0, fill=C['muted'])
    return s.render()


@fig('chat')
def _():
    s = Svg(600, 200, 'f132', 'Chat system: WebSocket gateways keep connections, a chat service stores and routes messages')
    s.box(8, 20, 70, 40, 'Alice', ['WebSocket'], kind='idle', size=6)
    s.box(8, 120, 70, 40, 'Bob', ['WebSocket'], kind='idle', size=6)
    s.box(108, 20, 92, 40, 'Gateway 1', ['~100k connections', 'per server'], kind='run', size=5.9)
    s.box(108, 120, 92, 40, 'Gateway 7', ['holds Bob\'s', 'connection'], kind='run', size=5.9)
    s.line(78, 40, 108, 40, C['teal'], 1, arrow='t', start_arrow=True)
    s.line(78, 140, 108, 140, C['teal'], 1, arrow='t', start_arrow=True)
    s.box(232, 66, 100, 48, 'Chat service', ['assign message id,', 'store, then route'], kind='run', size=5.9)
    s.line(200, 44, 232, 80, C['teal'], 1, arrow='t')
    s.text(206, 70, '1 send', size=5.8, fill=C['teal_d'], anchor='start')
    s.box(364, 8, 110, 44, 'Message store', ['partition: conversation_id', 'sort: message_id (time)'], kind='work', size=5.8)
    s.line(300, 66, 380, 52, C['teal'], 1, arrow='t')
    s.text(338, 52, '2 write', size=5.8, fill=C['teal_d'])
    s.box(364, 66, 110, 40, 'Session registry', ['user → gateway', '(Redis, TTL)'], kind='lock', size=5.8)
    s.line(332, 86, 364, 86, C['teal'], 1, arrow='t')
    s.text(348, 82, '3', size=5.8, fill=C['teal_d'])
    s.path('M 282 114 C 282 140, 230 140, 200 140', C['green'], 1.1, arrow='g')
    s.text(250, 152, '4 push to Bob', size=5.8, fill=C['green_d'])
    s.box(364, 122, 110, 40, 'Push service', ['offline: APNs / FCM'], kind='wait', size=5.8)
    s.line(332, 104, 380, 122, C['amber'], 1, arrow='a', dash='3 2')
    s.box(500, 20, 92, 60, 'Presence', ['heartbeat every', '~30 s; online =', 'seen recently'], kind='idle', size=5.8)
    s.box(500, 96, 92, 66, 'Groups', ['fan-out per member', 'small groups: push', 'large channels:', 'members pull'], kind='idle', size=5.8)
    s.text(300, 186, 'Ordering per conversation from the server-assigned id; clients ack, resend on reconnect, and dedupe by a client message id.', size=6.0, fill=C['muted'])
    return s.render()


def feed(on_write):
    s = Svg(600, 168, 'f133w' if on_write else 'f133r',
            'News feed fan-out on ' + ('write: posts are pushed into every follower\'s feed list' if on_write else
                                       'read: the feed is assembled from the followees\' posts at read time'))
    s.box(8, 60, 70, 40, 'Ana posts', ['photo 991'], kind='run', size=6)
    if on_write:
        s.box(110, 60, 92, 40, 'Fan-out workers', ['read followers,', 'from Kafka'], kind='wait', size=5.9)
        s.line(78, 80, 110, 80, C['amber'], 1, arrow='a')
        for i in range(4):
            y = 14 + i * 36
            s.box(250, y, 150, 28, f'feed:{["ben", "cho", "dan", "eve"][i]} (Redis list)', ['991, 980, 975, … (≤ 800 ids)'], kind='lock', size=5.8)
            s.line(202, 80, 250, y + 14, C['amber'], 0.9, arrow='a')
        s.box(440, 50, 150, 60, 'Read = 1 list read', ['LRANGE 0 49, then fetch', 'post bodies by id (cached)', 'fast, cheap reads'], kind='ok', size=5.9)
        s.text(300, 162, 'Cost moves to writes: a post by an account with 10M followers means 10M list inserts.', size=6.1, fill=C['red'])
    else:
        s.box(110, 60, 92, 40, 'Posts table', ['by author, time'], kind='work', size=5.9)
        s.line(78, 80, 110, 80, C['teal'], 1, arrow='t')
        s.box(440, 50, 150, 60, 'Read = gather + merge', ['for 300 followees: last posts,', 'merge by time, rank, top 50', 'slow, heavy reads'], kind='bad', size=5.9)
        for i in range(4):
            y = 14 + i * 36
            s.box(250, y, 150, 28, f'posts of followee {i+1}', ['latest N by time'], kind='work', size=5.8)
            s.line(400, y + 14, 440, 80, C['teal'], 0.9, arrow='t')
        s.text(300, 162, 'Cheap writes, expensive reads. Hybrid: push for normal accounts, pull for celebrities at read time.', size=6.1, fill=C['muted'])
    return s.render()


FIGS['feed-write'] = feed(True)
FIGS['feed-read'] = feed(False)


@fig('files')
def _():
    s = Svg(600, 196, 'f134', 'File storage upload: chunk, hash, upload only missing chunks, commit a new version, notify other devices')
    s.box(8, 20, 110, 70, 'Desktop client', ['split file into 4 MB', 'chunks, SHA-256', 'each chunk'], kind='idle', size=5.9)
    s.box(180, 20, 120, 44, 'Metadata service', ['which hashes exist?', 'commit file version'], kind='run', size=5.9)
    s.line(118, 34, 180, 34, C['teal'], 1, arrow='t')
    s.text(149, 30, '1 hashes', size=5.8, fill=C['teal_d'])
    s.line(180, 50, 118, 50, C['teal'], 1, arrow='t', dash='3 2')
    s.text(149, 60, '2 need c3, c7', size=5.8, fill=C['teal_d'])
    s.box(340, 20, 120, 44, 'Metadata DB', ['file → [hash list],', 'versions, sharing'], kind='work', size=5.9)
    s.line(300, 42, 340, 42, C['teal'], 1, arrow='t')
    s.box(180, 120, 120, 44, 'Object storage', ['chunk by hash', 'erasure coded'], kind='work', size=5.9)
    s.path('M 60 90 V 142 H 180', C['amber'], 1.1, arrow='a')
    s.text(70, 136, '3 PUT c3, c7 (presigned URLs)', size=5.8, fill=C['amber_d'], anchor='start')
    s.path('M 118 80 C 150 90, 160 80, 240 64', C['teal'], 1, arrow='t')
    s.text(165, 96, '4 commit v2', size=5.8, fill=C['teal_d'])
    s.box(480, 20, 112, 44, 'Notification', ['long poll / WebSocket'], kind='wait', size=5.9)
    s.line(460, 42, 480, 42, C['amber'], 1, arrow='a')
    s.box(480, 110, 112, 54, 'Laptop, phone', ['5 fetch v2 hash list,', 'download only the', 'chunks they lack'], kind='idle', size=5.9)
    s.line(536, 64, 536, 110, C['amber'], 1, arrow='a')
    s.text(300, 186, 'Bytes never pass through the app servers; editing 1 MB of a 1 GB file uploads one chunk; equal chunks are stored once.', size=6.0, fill=C['muted'])
    return s.render()
