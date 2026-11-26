# Second half of the figures of ch/financial-ml.html; executed inside figs.py (shares its namespace).

# ---------------------------------------------------------------- 7.1 backtester
@fig('backtester')
def _():
    s = Svg(600, 200, 'f71', 'An event-driven backtester. Historical events are replayed in timestamp order into the same strategy code that runs live; orders go to a simulated exchange that applies latency, queue position, partial fills and fees, and fills come back as events. A vectorised backtest skips the simulated exchange and multiplies positions by returns.')
    s.box(10, 60, 120, 70, 'Event replay', ['recorded feed (L3 or bars),', 'merged by timestamp,', 'as received, not as', 'published'], kind='work', size=6)
    s.box(180, 60, 120, 70, 'Strategy', ['same binary or library', 'as production; sees only', 'events up to "now"'], kind='run', size=6)
    s.box(350, 40, 130, 110, 'Simulated exchange', ['latency: order reaches the', 'book 2-20 µs later', 'queue position for passive', 'orders (who is ahead?)', 'partial fills, rejects', 'fees and rebates', 'own impact on the book'], kind='wait', size=6)
    s.box(520, 60, 70, 70, 'Accounting', ['positions', 'P&L, costs', 'risk limits'], kind='idle', size=6)
    s.line(130, 95, 180, 95, C['ink'], 1, arrow='a'); s.text(155, 89, 'events', size=6, fill=C['muted'])
    s.line(300, 85, 350, 85, C['teal'], 1, arrow='t'); s.text(325, 79, 'orders', size=6, fill=C['muted'])
    s.line(350, 115, 300, 115, C['amber'], 1, arrow='k'); s.text(325, 127, 'fills', size=6, fill=C['muted'])
    s.line(480, 95, 520, 95, C['muted'], 1, arrow='a')
    s.path('M 415 40 C 415 15, 70 15, 70 60', C['muted'], 0.8, arrow='a', dash='3 2'); s.text(240, 18, 'market data from the simulated book (with our own orders in it)', size=6, fill=C['muted'])
    s.rect(10, 160, 580, 32, fill=C['grey_bg'], stroke=C['line'], rx=4)
    s.text(20, 173, 'Vectorised shortcut:  pnl[t] = position[t-1] x return[t] - cost x |position[t] - position[t-1]|', size=6.4, anchor='start', mono=True)
    s.text(20, 185, 'Fine for daily strategies that cross the spread; useless for passive orders, queue position and microsecond effects.', size=6.2, anchor='start', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 7.3 purge, embargo, walk-forward
@fig('purge')
def _():
    s = Svg(600, 200, 'f72', 'Top: purged K-fold. Every training sample whose label window overlaps the test block is removed (purge), and a short gap after the test block is also left out (embargo). Bottom: walk-forward evaluation, training only on the past and testing on the next block, then rolling forward.')
    x0, x1 = 90, 580; W = x1 - x0
    s.text(10, 20, 'purged K-fold', size=6.6, anchor='start', weight=600)
    y = 30
    s.rect(x0, y, W * 0.38, 18, fill=C['navy_bg'], stroke=C['ink'], sw=0.6, rx=1); s.text(x0 + W * 0.19, y + 12, 'train', size=6.2)
    s.rect(x0 + W * 0.38, y, W * 0.04, 18, fill=C['red_bg'], stroke=C['red'], sw=0.6, rx=1); s.text(x0 + W * 0.40, y - 4, 'purge', size=6, fill=C['red'])
    s.rect(x0 + W * 0.42, y, W * 0.2, 18, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=1); s.text(x0 + W * 0.52, y + 12, 'test', size=6.2)
    s.rect(x0 + W * 0.62, y, W * 0.04, 18, fill=C['grey_bg'], stroke=C['muted'], sw=0.6, rx=1); s.text(x0 + W * 0.64, y - 4, 'embargo', size=6, fill=C['muted'])
    s.rect(x0 + W * 0.66, y, W * 0.34, 18, fill=C['navy_bg'], stroke=C['ink'], sw=0.6, rx=1); s.text(x0 + W * 0.83, y + 12, 'train', size=6.2)
    for i, xx in enumerate((0.30, 0.335, 0.37)):
        s.line(x0 + W * xx, y + 26 + i * 6, x0 + W * xx + W * 0.07, y + 26 + i * 6, C['red'], 1.0)
        s.circle(x0 + W * xx, y + 26 + i * 6, 1.6, fill=C['red'], stroke=C['red'])
    s.text(x0 + W * 0.29, y + 36, 'label windows (t, t+20d] that reach into the test block: removed', size=6, anchor='end', fill=C['red'])
    s.text(10, 42, 'one of K folds', size=6, anchor='start', fill=C['muted'])
    s.text(10, 100, 'walk-forward', size=6.6, anchor='start', weight=600)
    for k in range(4):
        y = 108 + k * 20; tr_end = 0.34 + k * 0.16
        s.rect(x0, y, W * tr_end, 14, fill=C['navy_bg'], stroke=C['ink'], sw=0.6, rx=1)
        s.rect(x0 + W * tr_end, y, W * 0.02, 14, fill=C['red_bg'], stroke=C['red'], sw=0.5, rx=1)
        s.rect(x0 + W * (tr_end + 0.02), y, W * 0.14, 14, fill=C['amber_bg'], stroke=C['amber'], sw=0.6, rx=1)
        s.text(x0 + W * tr_end / 2, y + 10, f'train (fit + choose parameters)' if k == 0 else 'train', size=6)
        s.text(x0 + W * (tr_end + 0.09), y + 10, f'test {k+1}', size=6)
        s.text(10, y + 10, f'step {k+1}', size=6, anchor='start', fill=C['muted'])
    s.text(x0 + W / 2, 196, 'the out-of-sample result is the concatenation of the test blocks; nothing in a test block was ever used to make a choice', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 7.6 equity curves
@fig('equity')
def _():
    P = json.loads((EXP / 'pairs.json').read_text())
    s = Svg(600, 230, 'f73', 'Cumulative return of the same pairs idea under increasingly honest backtests over eight years. Naive with look-ahead and no costs: 218 percent. With a one-day delay: 86 percent. Plus costs: 33 percent. Walk-forward: 7 percent, with the money lost after the regime change in year 7.')
    x0, x1, y0, y1 = 50, 470, 20, 200; n = P['n']
    X = lambda i: x0 + (x1 - x0) * i / n; Y = lambda v: y1 - (v + 0.2) / 2.5 * (y1 - y0)
    axes(s, x0, y0, x1, y1, [0, 252, 504, 756, 1008, 1260, 1512, 1764, 2016], [0, 0.5, 1.0, 1.5, 2.0], X, Y, xfmt=lambda v: f'y{v//252}' if v else '0', yfmt=lambda v: f'{v*100:.0f}%', xl='years', yl='cumulative log return')
    s.rect(X(P['brk']), y0, X(n) - X(P['brk']), y1 - y0, fill=C['red_bg'], stroke='none', rx=0); s.text(X(P['brk']) + 4, y0 + 10, 'regime change:', size=6, anchor='start', fill=C['red']); s.text(X(P['brk']) + 4, y0 + 19, 'pair decouples', size=6, anchor='start', fill=C['red'])
    s.line(x0, Y(0), x1, Y(0), C['muted'], 0.8)
    series = [('naive', C['red'], '1 naive (look-ahead, no cost)', 2.17), ('delay', C['amber'], '2 + one-day delay', 0.86), ('cost', C['violet'], '3 + 10 bp costs', 0.33), ('wf', C['teal'], '5 walk-forward', 0.07)]
    for key, col, lab, end in series:
        c = P[key]; step = 4
        s.raw(poly([(X(i), Y(c[i])) for i in range(0, len(c), step)] + [(X(len(c) - 1), Y(c[-1]))], col, 1.3))
    ly = {'naive': Y(2.17), 'delay': Y(0.86), 'cost': Y(0.40), 'wf': Y(0.06)}
    for key, col, lab, end in series:
        s.text(478, ly[key] + 2, f'{lab}: {end*100:.0f}%', size=6.1, anchor='start', fill=col)
    return s.render()

# ---------------------------------------------------------------- 8.2 best of N (interactive)
FIGS['bestof-plot'] = dyn(600, 200, 'f81', 'Interactive: the distribution of backtest Sharpe ratios of strategies with no skill at all, and the expected best of N such strategies, against the Sharpe ratio of the backtest you found.', 'bo-dyn')

# ---------------------------------------------------------------- 9.2 order path stepper
@fig('orderpath')
def _():
    s = Svg(600, 250, 'f91', 'Step-through of one order in a colocation data centre: the exchange publishes a market-data packet, it crosses the switch to our NIC, our software parses it, updates the book, decides, checks risk and sends an order, which crosses back to the exchange gateway and the matching engine. Each step is labelled with a typical time.', svg_id='svg-path')
    s.raw('<style>#svg-path [data-step]:not(.on){opacity:0}</style>')
    def comp(x, y, w, h, t, rows, kind='idle'): s.box(x, y, w, h, t, rows, kind=kind, size=6)
    s.rect(10, 20, 150, 210, fill=C['grey_bg'], stroke=C['line'], rx=6); s.text(85, 34, 'Exchange', size=6.8, weight=600)
    comp(25, 44, 120, 40, 'Matching engine', ['one book per symbol'], 'work')
    comp(25, 104, 120, 34, 'Market-data publisher', ['ITCH over multicast'], 'work')
    comp(25, 168, 120, 34, 'Order gateway', ['OUCH / FIX over TCP'], 'work')
    s.rect(200, 70, 60, 110, fill=C['navy_bg'], stroke=C['ink'], rx=4); s.text(230, 116, 'switch', size=6.4); s.text(230, 126, '(cross-', size=5.8, fill=C['muted']); s.text(230, 134, 'connect)', size=5.8, fill=C['muted'])
    s.rect(300, 20, 290, 210, fill=C['grey_bg'], stroke=C['line'], rx=6); s.text(445, 34, 'Our server (colocated)', size=6.8, weight=600)
    comp(312, 44, 60, 170, 'NIC', ['kernel', 'bypass,', 'HW time-', 'stamps'], 'idle')
    comp(390, 44, 90, 30, 'Feed handler', ['parse'], 'idle'); comp(492, 44, 90, 30, 'Book builder', ['L3 -> L2'], 'idle')
    comp(390, 104, 90, 30, 'Strategy', ['signal, quote'], 'idle'); comp(492, 104, 90, 30, 'Risk gate', ['limits, collars'], 'idle')
    comp(390, 168, 90, 30, 'Order gateway', ['encode, send'], 'idle')
    def hl(step, rects, label, arrows=()):
        s.g(step=step)
        for (x, y, w, h) in rects: s.rect(x - 2, y - 2, w + 4, h + 4, fill='none', stroke=C['teal'], sw=2.0, rx=5)
        for a in arrows: s.line(*a, C['teal'], 1.4, arrow='t')
        s.rect(160, 236, 280, 12, fill=C['teal_bg'], stroke=C['teal'], sw=0.6, rx=3); s.text(300, 245, label, size=6.3, weight=600, fill=C['teal_d'])
        s.end()
    hl('1', [(25, 44, 120, 40), (25, 104, 120, 34)], 'exchange: event -> packet  (~1-5 µs inside the exchange)', [(85, 84, 85, 104)])
    hl('2', [(200, 70, 60, 110)], 'wire + switch to our NIC  (~50-500 ns)', [(145, 121, 200, 110), (260, 110, 312, 90)])
    hl('3', [(312, 44, 60, 170)], 'NIC receive, DMA to memory, poll  (~300-800 ns)', [])
    hl('4', [(390, 44, 90, 30), (492, 44, 90, 30)], 'parse + book update  (~25-40 ns measured)', [(372, 59, 390, 59), (480, 59, 492, 59)])
    hl('5', [(390, 104, 90, 30)], 'strategy decision  (~20-500 ns)', [(537, 74, 435, 104)])
    hl('6', [(492, 104, 90, 30), (390, 168, 90, 30)], 'risk checks + encode  (~10-50 ns)', [(480, 119, 492, 119), (537, 134, 435, 168)])
    hl('7', [(312, 44, 60, 170), (200, 70, 60, 110)], 'NIC transmit + wire back  (~300-800 ns)', [(390, 183, 372, 183), (312, 160, 260, 150), (200, 150, 145, 185)])
    hl('8', [(25, 168, 120, 34), (25, 44, 120, 40)], 'exchange gateway checks, then matching  (~5-50 µs)', [(85, 168, 85, 84)])
    return s.render()

# ---------------------------------------------------------------- 9.4 kernel vs bypass
@fig('bypass')
def _():
    s = Svg(600, 220, 'f92', 'Left: the normal receive path through the Linux kernel, with an interrupt, protocol processing, a socket buffer, a thread wakeup and a copy. Right: kernel bypass, where the NIC writes packets into rings mapped into the application and a busy-polling thread picks them up without any system call. Measured one-way times on the test VM over loopback are shown.')
    s.text(150, 16, 'Kernel path (sockets)', size=7, weight=600); s.text(450, 16, 'Kernel bypass (Onload, ef_vi, DPDK, …)', size=7, weight=600)
    ys = [26, 56, 86, 116, 146, 176]
    rows = [('NIC: DMA packet, raise interrupt', 'idle'), ('driver + NAPI softirq', 'wait'), ('IP / UDP processing, socket buffer', 'wait'), ('scheduler wakes the thread', 'bad'), ('recv(): system call + copy', 'wait'), ('application', 'run')]
    for (t, k), y in zip(rows, ys):
        s.box(60, y, 180, 24, t, [], kind=k, size=6.2)
        if y != ys[-1]: s.line(150, y + 24, 150, y + 30, C['muted'], 0.9, arrow='a')
    s.rect(20, 206, 260, 13, fill=C['paper'], stroke='none'); s.text(150, 215, 'measured: blocking 14 µs, busy-poll 2.1 µs one-way (p50)', size=6.2, fill=C['red'])
    rows2 = [('NIC: DMA packet into a ring', 'idle'), ('ring memory mapped into the process', 'run'), ('thread spins on the next descriptor', 'run'), ('application (same thread)', 'run')]
    for (t, k), y in zip(rows2, (26, 56, 86, 116)):
        s.box(360, y, 180, 24, t, [], kind=k, size=6.2)
        if y != 116: s.line(450, y + 24, 450, y + 30, C['teal'], 0.9, arrow='t')
    s.box(360, 150, 180, 46, None, ['no interrupt, no system call, no copy,', 'no wakeup: a core is burnt polling', 'typical: well under 1 µs NIC to app'], kind='ok', size=6.1)
    s.line(300, 26, 300, 200, C['line'], 0.8, dash='3 3')
    return s.render()

# ---------------------------------------------------------------- 9.8 latency budget (tabs)
def budget(fid, title, parts, total_lbl, scale_max, label):
    s = Svg(600, 170, fid, label)
    s.text(300, 16, title, size=7, weight=600)
    x0, x1 = 20, 580; W = x1 - x0; X = lambda v: x0 + W * v / scale_max
    cols = [C['navy_bg'], C['teal_bg'], C['amber_bg'], C['violet_bg'], C['green_bg'], C['red_bg']]
    strokes = [C['ink'], C['teal'], C['amber'], C['violet'], C['green'], C['red']]
    t = 0
    for i, (name, ns, note) in enumerate(parts):
        xa, xb = X(t), X(t + ns)
        s.rect(xa, 30, xb - xa, 26, fill=cols[i % 6], stroke=strokes[i % 6], sw=0.7, rx=1)
        lx = (xa + xb) / 2; yy = 70 + (i % 3) * 22
        s.line(lx, 56, lx, yy - 7, strokes[i % 6], 0.6)
        s.text(lx, yy, f'{name}', size=6, weight=600, fill=C['ink']); s.text(lx, yy + 8, f'{note}', size=5.8, fill=C['muted'])
        t += ns
    for v in [scale_max * k / 5 for k in range(6)]:
        s.line(X(v), 136, X(v), 140, C['muted'], 0.6); s.text(X(v), 148, f'{v/1000:.1f} µs' if scale_max >= 2000 else f'{v:.0f} ns', size=6, fill=C['muted'])
    s.line(x0, 136, x1, 136, C['muted'], 0.6)
    s.text(300, 164, total_lbl, size=6.6, weight=600, fill=C['teal_d'])
    return s.render()
FIGS['budget-kernel'] = budget('f93a', 'Kernel sockets, threads handing off through a mutex queue', [
    ('NIC rx', 500, '~0.5 µs'), ('kernel rx path + wakeup', 14000, '~14 µs (measured)'), ('parse+book', 40, ''),
    ('queue hop to strategy thread (mutex)', 13000, '~13 µs (measured)'), ('decide+risk', 100, ''), ('send() + kernel tx', 4000, '~3-5 µs'), ('NIC tx', 500, '')],
    'tick-to-trade ≈ 30 µs, and the p99 is several times worse', 32000, 'Latency budget with kernel sockets: about 30 microseconds dominated by the kernel receive path and a mutex hand-off between threads.')
FIGS['budget-bypass'] = budget('f93b', 'Kernel bypass, one busy-polling thread, no hand-offs on the hot path', [
    ('NIC rx + PCIe DMA', 500, '~400-600 ns'), ('poll', 50, ''), ('parse', 10, '9 ns'), ('book', 25, '~25 ns'),
    ('strategy', 150, '50-500 ns'), ('risk', 20, ''), ('encode+doorbell', 100, ''), ('NIC tx + PCIe', 500, '~400-600 ns')],
    'tick-to-trade ≈ 1.4 µs: the NIC and PCIe now cost more than all of our code', 1500, 'Latency budget with kernel bypass: about 1.4 microseconds, most of it in the NIC and PCIe transfers, with parsing and book update in tens of nanoseconds.')
FIGS['budget-fpga'] = budget('f93c', 'FPGA on the NIC: the decision is made in hardware', [
    ('PHY/MAC rx', 25, '~25 ns'), ('parse (pipelined)', 15, ''), ('book / trigger', 20, ''), ('pre-built order patched', 10, ''), ('MAC/PHY tx', 25, '~25 ns')],
    'tick-to-trade ≈ 100 ns; the software only sets parameters and triggers', 100, 'Latency budget on an FPGA: about 100 nanoseconds, with pre-computed orders sent when a trigger condition matches.')

# ---------------------------------------------------------------- 10.2 book data structure
@fig('bookds')
def _():
    s = Svg(600, 210, 'f101', 'Two ways to store an order book. Left: a balanced tree of price levels, each holding a linked list of orders, plus a hash map from order id to order; every step is a pointer chase to a different cache line. Right: a flat array of levels indexed by price in ticks, a best-price index, and a vector of orders indexed by order id; updates touch one or two cache lines. Measured cost per message on 2 million synthetic messages: 178 ns versus 24 ns.')
    s.text(150, 16, 'std::map of levels + std::list of orders', size=7, weight=600); s.text(450, 16, 'flat arrays indexed by tick and by order id', size=7, weight=600)
    nodes = [(150, 40), (95, 80), (205, 80), (65, 120), (125, 120), (235, 120)]
    for a, b in ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5)): s.line(*nodes[a], *nodes[b], C['muted'], 0.8)
    for i, (x, y) in enumerate(nodes):
        s.circle(x, y, 12, fill=C['navy_bg'], stroke=C['ink']); s.text(x, y + 2, ['.03', '.01', '.05', '.00', '.02', '.06'][i], size=5.8, mono=True)
    for k in range(3):
        s.rect(108 + k * 30, 150, 24, 12, fill=C['red_bg'], stroke=C['red'], sw=0.6, rx=2)
        if k: s.line(108 + k * 30 - 6, 156, 108 + k * 30, 156, C['red'], 0.7, arrow='r')
    s.line(125, 132, 120, 150, C['red'], 0.7, arrow='r')
    s.text(150, 180, 'each node is a separate heap allocation:', size=6.1, fill=C['muted']); s.text(150, 189, 'log n cache misses per lookup, allocator on every add', size=6.1, fill=C['muted'])
    s.text(150, 202, 'measured: 178 ns/message, p99.9 3.6 µs', size=6.3, weight=600, fill=C['red'])
    s.line(300, 26, 300, 205, C['line'], 0.8, dash='3 3')
    x = 330
    for k in range(9):
        q = [0, 300, 0, 900, 500, 0, 0, 400, 0][k]
        s.rect(x + k * 26, 44, 24, 18, fill=C['teal_bg'] if q else C['grey_bg'], stroke=C['teal'] if q else C['line'], sw=0.6, rx=1)
        s.text(x + k * 26 + 12, 56, str(q) if q else '·', size=5.8)
    s.text(x, 38, 'level qty by price index (tick - base): bids', size=6, anchor='start', fill=C['muted'])
    s.line(x + 7 * 26 + 12, 74, x + 7 * 26 + 12, 63, C['teal'], 1, arrow='t'); s.text(x + 7 * 26 + 12, 82, 'best_bid', size=6, fill=C['teal_d'])
    for k in range(9):
        s.rect(x + k * 26, 100, 24, 18, fill=C['navy_bg'], stroke=C['ink'], sw=0.6, rx=1); s.text(x + k * 26 + 12, 112, f'#{k+1}', size=5.8)
    s.text(x, 94, 'orders by id: {price, qty, side}', size=6, anchor='start', fill=C['muted'])
    s.text(450, 140, 'add / execute / delete = index, add, compare: no allocation,', size=6.1, fill=C['muted'])
    s.text(450, 149, 'no pointer chasing, memory reserved before the open', size=6.1, fill=C['muted'])
    s.text(450, 175, 'measured: 24 ns/message, p99.9 0.36 µs (incl. 33 ns timer)', size=6.3, weight=600, fill=C['teal_d'])
    s.text(450, 189, 'cost: memory for the whole price range, ids must be dense', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 10.3 cores and queues
@fig('cores')
def _():
    s = Svg(600, 200, 'f102', 'A typical thread layout. The NIC sits on the PCIe lanes of socket 0; the hot-path threads are pinned to isolated cores on that socket and talk through single-producer single-consumer rings; logging, monitoring and the operating system run on other cores and receive data through rings so they never block the hot path.')
    s.rect(10, 20, 420, 170, fill=C['grey_bg'], stroke=C['line'], rx=6); s.text(220, 34, 'CPU socket 0 (same NUMA node as the NIC)', size=6.8, weight=600)
    s.box(450, 70, 140, 60, 'NIC on PCIe', ['rx/tx rings in huge pages;', 'rx ring polled by core 2,', 'tx ring written by core 4'], kind='idle', size=6.2)
    s.box(25, 45, 110, 50, 'core 2: market data', ['busy-poll rx, parse,', 'book (isolcpus)'], kind='run', size=6)
    s.box(160, 45, 110, 50, 'core 3: strategy', ['signals, quotes,', 'risk gate'], kind='run', size=6)
    s.box(295, 45, 120, 50, 'core 4: order gateway', ['encode, tx, session', 'state, acks'], kind='run', size=6)
    s.line(135, 70, 160, 70, C['teal'], 1.1, arrow='t'); s.line(270, 70, 295, 70, C['teal'], 1.1, arrow='t')
    s.text(147, 63, 'SPSC', size=5.8, fill=C['teal_d']); s.text(282, 63, 'SPSC', size=5.8, fill=C['teal_d'])
    s.box(25, 125, 180, 50, 'cores 0-1: OS, IRQs, ssh, cron', ['everything that can preempt', 'is kept here'], kind='idle', size=6)
    s.box(235, 125, 180, 50, 'core 5: logger, monitoring', ['drains SPSC rings, formats,', 'writes to disk off the hot path'], kind='wait', size=6)
    s.line(80, 95, 280, 125, C['amber'], 0.8, arrow='k', dash='3 2'); s.line(215, 95, 300, 125, C['amber'], 0.8, arrow='k', dash='3 2'); s.line(355, 95, 330, 125, C['amber'], 0.8, arrow='k', dash='3 2')
    s.line(450, 105, 415, 80, C['muted'], 0.9, arrow='a', start_arrow=True); s.text(440, 84, 'tx', size=5.8, fill=C['muted'])

    s.text(520, 150, 'measured hop between', size=6.1, fill=C['muted']); s.text(520, 159, 'two cores (VM):', size=6.1, fill=C['muted'])
    s.text(520, 171, 'SPSC busy-poll 0.29 µs', size=6.2, fill=C['teal_d'], weight=600); s.text(520, 181, 'mutex + condvar 13 µs', size=6.2, fill=C['red'], weight=600)
    return s.render()

# ---------------------------------------------------------------- 11.1 implementation shortfall
@fig('shortfall')
def _():
    s = Svg(600, 200, 'f111', 'Implementation shortfall of a buy order for 100,000 shares decided at 100.00. Delay cost 4.0 basis points, execution cost (spread and impact) 5.6, fees 0.24, opportunity cost of the 20,000 unfilled shares 6.0; total 15.8 basis points of the 10 million notional, about 15,840 dollars.')
    items = [('delay', 4.0, ['decision 100.00', '-> arrival 100.05'], C['amber']), ('execution', 5.6, ['arrival 100.05', '-> avg fill 100.12 (80k)'], C['red']),
             ('fees', 0.24, ['0.3 c/share'], C['violet']), ('opportunity', 6.0, ['20k unfilled,', 'price ran to 100.30'], C['muted'])]
    x0, y0, y1 = 70, 30, 160; Y = lambda v: y1 - v / 16.5 * (y1 - y0)
    axes(s, x0, y0, 470, y1, [], [0, 4, 8, 12, 16], lambda v: 0, Y, yfmt=lambda v: f'{v} bp')
    t = 0
    for i, (n, v, note, col) in enumerate(items):
        x = 90 + i * 90
        s.rect(x, Y(t + v), 60, max(Y(t) - Y(t + v), 1.5), fill=C['paper'], stroke=col, sw=1.2, rx=1)
        s.text(x + 30, Y(t + v) - 4, f'{v:g} bp', size=6.3, weight=600, fill=col)
        s.text(x + 30, 172, n, size=6.3, weight=600)
        for j, ln in enumerate(note): s.text(x + 30, 181 + j * 8, ln, size=5.6, fill=C['muted'])
        t += v
    s.rect(450, Y(t), 60, Y(0) - Y(t), fill=C['navy_bg'], stroke=C['ink'], sw=1.2, rx=1); s.text(480, Y(t) - 4, f'{t:.1f} bp', size=6.5, weight=600)
    s.text(480, 172, 'total', size=6.3, weight=600); s.text(480, 181, '$15,840 on $10M', size=5.6, fill=C['muted'])
    s.text(300, 16, 'paper portfolio (bought everything at the decision price) minus real portfolio', size=6.5, weight=600)
    return s.render()

# ---------------------------------------------------------------- 11.2 Almgren-Chriss
@fig('almgren')
def _():
    s = Svg(600, 190, 'f112', 'Almgren-Chriss optimal execution trajectories: the fraction of the order still to trade over the trading horizon. With no risk aversion the schedule is a straight line (TWAP); the more risk-averse, the more is traded early, paying more impact to carry less price risk.')
    x0, x1, y0, y1 = 60, 440, 20, 160
    X = lambda t: x0 + (x1 - x0) * t; Y = lambda v: y1 - v * (y1 - y0)
    axes(s, x0, y0, x1, y1, [0, 0.25, 0.5, 0.75, 1], [0, 0.25, 0.5, 0.75, 1], X, Y, xfmt=lambda v: f'{v:g}T', yfmt=lambda v: f'{v*100:.0f}%', xl='time', yl='shares still to trade')
    cols = [C['ink'], C['teal'], C['amber'], C['red']]
    for (kT, lab), col in zip(((0.0, 'κT = 0: TWAP (risk-neutral)'), (1.0, 'κT = 1'), (3.0, 'κT = 3'), (8.0, 'κT = 8: very risk-averse')), cols):
        pts = []
        for i in range(101):
            t = i / 100
            v = 1 - t if kT == 0 else math.sinh(kT * (1 - t)) / math.sinh(kT)
            pts.append((X(t), Y(v)))
        s.raw(poly(pts, col, 1.4))
        s.text(450, {0.0: Y(0.5), 1.0: Y(0.39), 3.0: Y(0.22), 8.0: Y(0.05)}[kT] + 2, lab, size=6.2, anchor='start', fill=col)
    s.text(450, 26, 'κ = sqrt(λσ² / η): risk aversion λ,', size=6, anchor='start', fill=C['muted']); s.text(450, 35, 'volatility σ, temporary impact η', size=6, anchor='start', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 11.4 risk layers
@fig('risklayers')
def _():
    s = Svg(600, 190, 'f113', 'Layers of risk control around an automated strategy, from nanoseconds to days: limits inside the strategy, the pre-trade risk gate in the trading process, the broker or market-access checks, exchange-side protections, and post-trade monitoring with a kill switch.')
    layers = [('Strategy limits', ['max quote size,', 'inventory skew,', 'stop on stale data'], 'run', 'ns'),
              ('Pre-trade risk gate', ['qty, notional, price', 'collar, position, rate,', 'self-trade, dup check'], 'run', '10-50 ns'),
              ('Market access checks', ['credit, capital limits,', 'regulatory (e.g. SEC', '15c3-5, MiFID RTS 6)'], 'work', 'ns-µs'),
              ('Exchange protections', ['price bands, LULD,', 'circuit breakers,', 'cancel on disconnect'], 'wait', 'µs-min'),
              ('Post-trade monitoring', ['P&L, drawdown, fills', 'vs expectations;', 'kill switch'], 'bad', 's-days')]
    for i, (t, rows, k, tm) in enumerate(layers):
        x = 10 + i * 118
        s.box(x, 40, 106, 74, t, rows, kind=k, size=6)
        s.text(x + 53, 128, tm, size=6.4, weight=600, fill=C['muted'])
        if i < 4: s.line(x + 106, 77, x + 118, 77, C['ink'], 1, arrow='a')
    s.text(300, 22, 'every order passes every layer; any layer can block it, only the last one sees the whole day', size=6.5, weight=600)
    s.rect(10, 146, 580, 36, fill=C['red_bg'], stroke=C['red'], sw=0.8, rx=4)
    s.text(300, 160, 'Kill switch: one action that cancels all resting orders and blocks new ones, reachable by a human and by automatic', size=6.2, fill=C['red'])
    s.text(300, 171, 'triggers (loss limit, message-rate spike, position breach, lost market data). Test it like a brake, not like a feature.', size=6.2, fill=C['red'])
    return s.render()
