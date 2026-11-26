"""Figures for ch/financial-ml.html. Data figures read experiments/*.json and experiments/data/*.csv."""
import json, math
from pathlib import Path
from svglib import Svg, C, KIND
HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments'
FIGS = {}
def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco

def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()

def poly(pts, color, sw=1.2, dash=None):
    d = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ''
    return f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da} stroke-linejoin="round"/>'

def axes(s, x0, y0, x1, y1, xt, yt, X, Y, xfmt=str, yfmt=str, xl='', yl=''):
    s.line(x0, y1, x1, y1, C['muted'], 0.8); s.line(x0, y0, x0, y1, C['muted'], 0.8)
    for v in xt:
        s.line(X(v), y1, X(v), y1 + 3, C['muted'], 0.7); s.text(X(v), y1 + 10, xfmt(v), size=6, fill=C['muted'])
    for v in yt:
        s.line(x0 - 3, Y(v), x0, Y(v), C['muted'], 0.7); s.text(x0 - 5, Y(v) + 2, yfmt(v), size=6, anchor='end', fill=C['muted'])
        s.line(x0, Y(v), x1, Y(v), '#e6eaef', 0.6)
    if xl: s.text((x0 + x1) / 2, y1 + 21, xl, size=6.2, fill=C['muted'])
    if yl: s.raw(f'<text x="{x0-30}" y="{(y0+y1)/2}" font-size="6.2" fill="{C["muted"]}" text-anchor="middle" font-family="Inter, system-ui, sans-serif" transform="rotate(-90 {x0-30} {(y0+y1)/2})">{yl}</text>')

# ---------------------------------------------------------------- 1.1 participants
@fig('participants')
def _():
    s = Svg(600, 230, 'f11', 'Who meets whom in a market: investors send orders through brokers and execution algorithms to venues; market makers and arbitrageurs quote and trade on the venues; trades are cleared by a central counterparty; venues publish market data to everyone.')
    s.box(10, 30, 130, 58, 'Investors', ['pension funds, asset managers,', 'retail, corporates', 'want to hold risk'], kind='work', size=6)
    s.box(10, 120, 130, 58, 'Brokers and execution algos', ['split big orders over time', 'and venues (TWAP, VWAP, IS)'], kind='work', size=6)
    s.box(225, 60, 150, 96, 'Venues', ['exchanges: lit limit order books', 'dark pools: hidden, mid-price', 'auctions: open and close', 'matching engine = price-time', 'priority'], kind='run', size=6)
    s.box(460, 20, 130, 58, 'Market makers', ['quote bid and ask all day', 'earn the spread, carry', 'inventory risk'], kind='ok', size=6)
    s.box(460, 96, 130, 58, 'Arbitrageurs, stat arb', ['keep related prices', 'consistent: ETF vs basket,', 'futures vs cash, venue vs venue'], kind='ok', size=6)
    s.box(460, 172, 130, 44, 'Market data consumers', ['everyone: quotes and trades'], kind='idle', size=6)
    s.box(225, 186, 150, 36, 'Clearing (CCP) and settlement', ['guarantees the trade, T+1 delivery'], kind='idle', size=6)
    s.line(75, 88, 75, 120, C['ink'], 1, arrow='a'); s.text(80, 107, 'parent order', size=6, anchor='start', fill=C['muted'])
    s.line(140, 149, 225, 120, C['ink'], 1.1, arrow='a'); s.text(182, 146, 'child orders', size=6, fill=C['muted'])
    s.line(460, 49, 375, 85, C['teal'], 1.1, arrow='t', start_arrow=True); s.text(418, 58, 'quotes + trades', size=6, fill=C['muted'])
    s.line(460, 125, 375, 118, C['teal'], 1.1, arrow='t', start_arrow=True)
    s.line(375, 140, 460, 190, C['muted'], 0.9, arrow='a', dash='3 2'); s.text(420, 176, 'feeds', size=6, fill=C['muted'])
    s.line(300, 156, 300, 186, C['muted'], 0.9, arrow='a')
    s.text(300, 14, 'Liquidity providers (makers) rest orders; liquidity takers (investors, arbitrageurs) cross the spread', size=6.4, fill=C['ink'])
    return s.render()

# ---------------------------------------------------------------- 1.3 two journeys
@fig('journeys')
def _():
    s = Svg(600, 170, 'f12', 'The two journeys of this chapter. Top: one order from a market-data packet to the exchange matching engine, about one to two microseconds of our own time. Bottom: one strategy from idea to honest backtest and live trading, months of work.')
    s.text(10, 16, 'Journey 1: one order, packet to match (Chapters 2, 9, 10)', size=7, weight=600, anchor='start')
    steps = [('market data', 'packet in'), ('feed handler', 'parse'), ('book', 'update'), ('strategy', 'decide'), ('risk gate', 'check'), ('gateway', 'encode, send'), ('matching', 'engine')]
    x = 10
    for i, (a, b) in enumerate(steps):
        kind = 'run' if 0 < i < 6 else 'work'
        s.box(x, 26, 74, 34, a, [b], kind=kind, size=6)
        if i < 6: s.line(x + 74, 43, x + 84, 43, C['teal'], 1, arrow='t')
        x += 84
    s.text(300, 74, 'our part: ~1-2 µs in software with kernel bypass, ~0.1 µs on an FPGA (budget in 9.8)', size=6.3, fill=C['muted'])
    s.text(10, 98, 'Journey 2: one strategy, idea to honest backtest (Chapters 4-8, 11)', size=7, weight=600, anchor='start')
    steps2 = [('idea', 'pairs revert'), ('data', 'point in time'), ('features', 'z-score'), ('rules / model', 'entry, exit'), ('backtest', 'costs, delay'), ('walk-forward', 'out of sample'), ('paper, small', 'then scale')]
    x = 10
    for i, (a, b) in enumerate(steps2):
        s.box(x, 108, 74, 34, a, [b], kind='wait' if i in (4, 5) else 'work', size=6)
        if i < 6: s.line(x + 74, 125, x + 84, 125, C['ink'], 1, arrow='a')
        x += 84
    s.text(300, 158, 'Sharpe of the same idea in 7.6: 2.92 naive -> 0.14 honest, and negative after the regime change', size=6.3, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 2.2 order book ladder
BOOK_ASK = [(100.05, [900]), (100.04, [400, 200]), (100.03, [300, 200]), (100.02, [200, 100])]
BOOK_BID = [(100.01, [300, 100]), (100.00, [500, 200]), (99.99, [500]), (99.98, [700, 500])]

@fig('ladder')
def _():
    s = Svg(600, 250, 'f21', 'A limit order book drawn as a price ladder. Asks (sell orders) above, bids (buy orders) below, the bar length is the resting quantity at each price. The gap between best bid 100.01 and best ask 100.02 is the spread; at each price the orders queue in time order.')
    cx = 250; y = 30; row = 22
    s.text(cx, 18, 'price', size=6.6, weight=600); s.text(cx + 120, 18, 'asks (sell)', size=6.6, weight=600, fill=C['red']); s.text(cx - 120, 18, 'bids (buy)', size=6.6, weight=600, fill=C['teal_d'])
    sc = 0.095
    for px, qs in BOOK_ASK:
        s.text(cx, y + 14, f'{px:.2f}', size=6.6, mono=True)
        xx = cx + 28
        for q in qs:
            w = 14 + q * sc; s.rect(xx, y + 4, w, 14, fill=C['red_bg'], stroke=C['red'], sw=0.7, rx=1); s.text(xx + w / 2, y + 14, str(q), size=5.8, fill=C['red']); xx += w + 2
        y += row
    s.line(cx - 210, y + 1, cx + 210, y + 1, C['line'], 0.6, dash='2 2')
    s.text(cx + 215, y - 3, 'spread = 1 tick (0.01)', size=6, anchor='start', fill=C['muted']); s.text(cx + 215, y + 6, 'mid = 100.015', size=6, anchor='start', fill=C['muted'])
    y += 2
    for px, qs in BOOK_BID:
        s.text(cx, y + 14, f'{px:.2f}', size=6.6, mono=True)
        xx = cx - 28
        for q in qs:
            w = 14 + q * sc; xx -= w; s.rect(xx, y + 4, w, 14, fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=1); s.text(xx + w / 2, y + 14, str(q), size=5.8, fill=C['teal_d']); xx -= 2
        y += row
    s.box(410, 40, 180, 44, 'Best ask (offer) 100.02', ['300 shares from 2 orders;', 'the first in time trades first'], kind='bad', size=6)
    s.box(410, 140, 180, 44, 'Best bid 100.01', ['300 + 100: the 300 arrived', 'first, so it is first in queue'], kind='run', size=6)
    s.line(410, 62, 344, 97, C['red'], 0.8, arrow='r'); s.line(410, 162, 220, 135, C['teal'], 0.8, arrow='t')
    s.text(30, 222, 'queue at 100.01:', size=6.2, anchor='start', fill=C['muted'])
    s.rect(90, 213, 84, 13, fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=2); s.text(132, 222, '#1 300 (09:31:02.114)', size=5.6)
    s.rect(178, 213, 84, 13, fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=2); s.text(220, 222, '#2 100 (09:31:02.597)', size=5.6)
    s.line(266, 219, 290, 219, C['muted'], 0.8, arrow='a'); s.text(294, 222, 'a new bid at 100.01 joins the back', size=6, anchor='start', fill=C['muted'])
    s.text(30, 242, 'Depth: 1,700 shares within 3 ticks of the mid on the ask side, 1,600 on the bid side.', size=6.2, anchor='start', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 2.3 matching stepper
@fig('matching')
def _():
    s = Svg(600, 220, 'f22', 'Step-through of the matching engine: a buy limit order for 900 at 100.03 arrives, trades 300 at 100.02 and 500 at 100.03 against the resting asks in time order, and the remaining 100 rests as the new best bid.', svg_id='svg-match')
    s.raw('<style>#svg-match [data-step]:not(.on){opacity:0}</style>')
    asks0 = [('100.05', [('A7', 900)]), ('100.04', [('A5', 400), ('A6', 200)]), ('100.03', [('A3', 300), ('A4', 200)]), ('100.02', [('A1', 200), ('A2', 100)])]
    bids0 = [('100.01', [('B1', 300), ('B2', 100)]), ('100.00', [('B3', 500), ('B4', 200)])]
    def state(step, asks, bids, hit, note, prints):
        s.g(step=step)
        y = 22; cx = 180
        s.text(cx, 14, 'price', size=6.2, weight=600)
        for px, os_ in asks:
            s.text(cx, y + 11, px, size=6.4, mono=True); xx = cx + 26
            for oid, q in os_:
                w = 26 + q * 0.06; fill = C['amber_bg'] if oid in hit else C['red_bg']; st = C['amber'] if oid in hit else C['red']
                s.rect(xx, y + 2, w, 13, fill=fill, stroke=st, sw=0.8, rx=2); s.text(xx + w / 2, y + 11, f'{oid} {q}', size=5.8); xx += w + 3
            y += 18
        s.line(cx - 150, y + 1, cx + 150, y + 1, C['line'], 0.6, dash='2 2'); y += 3
        for px, os_ in bids:
            s.text(cx, y + 11, px, size=6.4, mono=True); xx = cx - 26
            for oid, q in os_:
                w = 26 + q * 0.06; xx -= w; fill = C['green_bg'] if oid == 'NEW' else C['teal_bg']
                s.rect(xx, y + 2, w, 13, fill=fill, stroke=C['green'] if oid == 'NEW' else C['teal'], sw=0.8, rx=2); s.text(xx + w / 2, y + 11, f'{oid} {q}', size=5.8); xx -= 3
            y += 18
        s.box(360, 20, 230, 64, None, note, kind='work', size=6.2, align='start')
        s.text(362, 100, 'trade prints (execution reports):', size=6.2, anchor='start', weight=600)
        for i, p in enumerate(prints):
            s.text(362, 112 + i * 10, p, size=6, anchor='start', mono=True, fill=C['ink'])
        s.end()
    state('1', asks0, bids0, [], ['Incoming: BUY 900 limit 100.03.', 'Best ask 100.02 <= 100.03, so the order', 'is marketable: it will trade now.'], [])
    state('2', asks0, bids0, ['A1', 'A2'], ['Best price first: the 100.02 level.', 'Within the level, time order:', 'A1 (200) then A2 (100). Fills at the', "resting order's price, 100.02."], ['300 @ 100.02  vs A1, A2'])
    asks2 = [a for a in asks0 if a[0] != '100.02']
    state('3', asks2, bids0, ['A3', 'A4'], ['Level 100.02 is empty; next is 100.03,', 'still within the limit. A3 then A4,', '500 in total. 100 shares still wanted.'], ['300 @ 100.02  vs A1, A2', '500 @ 100.03  vs A3, A4'])
    asks3 = [a for a in asks0 if a[0] not in ('100.02', '100.03')]
    bids3 = [('100.03', [('NEW', 100)])] + bids0
    state('4', asks3, bids3, [], ['Next ask 100.04 is above the limit.', 'The remaining 100 rests as a bid at', '100.03: new best bid, spread now', '100.03 / 100.04. Average fill 100.02625.'], ['300 @ 100.02  vs A1, A2', '500 @ 100.03  vs A3, A4', 'rest 100 @ 100.03 (new bid)'])
    return s.render()

# ---------------------------------------------------------------- 2.4 feed arbitration
@fig('feed')
def _():
    s = Svg(600, 180, 'f23', 'How a market-data feed reaches the book builder. The exchange sends the same sequenced packets on two multicast feeds, A and B. The handler takes the first copy of each sequence number, so a packet lost on one feed is usually present on the other; a gap on both triggers recovery from a retransmission or snapshot service.')
    s.box(10, 60, 92, 50, 'Exchange', ['publisher', 'seq 101, 102, …'], kind='work', size=6)
    s.text(150, 40, 'feed A (multicast)', size=6.2, fill=C['muted']); s.text(150, 140, 'feed B (multicast)', size=6.2, fill=C['muted'])
    s.line(102, 75, 300, 52, C['muted'], 0.9, arrow='a'); s.line(102, 95, 300, 128, C['muted'], 0.9, arrow='a')
    for i, (q, lost) in enumerate([(101, 0), (102, 0), (103, 1), (104, 0)]):
        x = 180 + i * 26
        s.rect(x, 50, 22, 13, fill=C['red_bg'] if lost else C['navy_bg'], stroke=C['red'] if lost else C['ink'], sw=0.7, rx=2); s.text(x + 11, 59, '×' if lost else str(q), size=5.8)
    for i, (q, lost) in enumerate([(101, 0), (102, 1), (103, 0), (104, 0)]):
        x = 180 + i * 26
        s.rect(x, 117, 22, 13, fill=C['red_bg'] if lost else C['navy_bg'], stroke=C['red'] if lost else C['ink'], sw=0.7, rx=2); s.text(x + 11, 126, '×' if lost else str(q), size=5.8)
    s.box(300, 62, 120, 56, 'A/B arbitration', ['keep first copy of each seq,', 'drop the duplicate;', 'gap on both -> recover'], kind='run', size=6)
    s.line(420, 90, 470, 90, C['teal'], 1, arrow='t')
    s.box(470, 62, 120, 56, 'Book builder', ['applies 101, 102, 103, 104', 'strictly in order'], kind='run', size=6)
    s.box(300, 140, 120, 34, 'Recovery', ['retransmit or snapshot'], kind='wait', size=6)
    s.line(360, 118, 360, 140, C['amber'], 0.9, arrow='k', dash='3 2')
    s.text(530, 140, 'L1: best bid/ask', size=6, fill=C['muted']); s.text(530, 150, 'L2: depth per price', size=6, fill=C['muted']); s.text(530, 160, 'L3: every order (ITCH)', size=6, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 3.3 walk the book (interactive)
FIGS['walk-plot'] = dyn(600, 210, 'f31', 'Interactive: a market buy order walks up the ask side of the book. The shaded part of each ask level is consumed; the readout gives the average price and the slippage against the mid.', 'wb-dyn')

# ---------------------------------------------------------------- 3.5 markouts
@fig('markouts')
def _():
    mk = json.loads((EXP / 'markouts.json').read_text())
    s = Svg(600, 200, 'f32', 'Markouts from the market-making simulation: the profit per share of a passive fill, marked to the mid price at increasing times after the fill. Fills against uninformed traders keep the half-spread of 2 cents; fills against informed traders start at plus 2 cents and end at minus 3 cents; the blend is what the market maker actually earns.')
    x0, x1, y0, y1 = 60, 440, 20, 170
    hs = [0, 1, 2, 5, 10, 20, 40, 60]
    X = lambda h: x0 + (x1 - x0) * h / 60; Y = lambda v: y1 - (v + 4) / 7 * (y1 - y0)
    axes(s, x0, y0, x1, y1, [0, 10, 20, 30, 40, 50, 60], [-4, -3, -2, -1, 0, 1, 2, 3], X, Y, yfmt=lambda v: f'{v:+d}c' if v else '0', xl='time after the fill (simulation steps)', yl='P&L per share, marked to mid')
    s.line(x0, Y(0), x1, Y(0), C['muted'], 0.8)
    for lab, col in (('uninformed', C['teal']), ('informed', C['red'])):
        s.raw(poly([(X(h), Y(v * 100)) for h, v in mk[lab]['curve']], col, 1.5))
    s.raw(poly([(X(h), Y(v * 100)) for h, v in mk['all']], C['ink'], 1.5, '4 2'))
    s.text(450, Y(2.0) + 2, 'uninformed (83% of fills)', size=6.2, anchor='start', fill=C['teal_d'])
    s.text(450, Y(1.1) + 2, 'all fills: +1.1c', size=6.2, anchor='start', fill=C['ink'])
    s.text(450, Y(-3.0) + 2, 'informed (17%): -3c', size=6.2, anchor='start', fill=C['red'])
    s.text(X(14), Y(-1.2), 'the price keeps moving', size=6, anchor='start', fill=C['red']); s.text(X(14), Y(-1.2) + 8, 'against the maker for 10 steps', size=6, anchor='start', fill=C['red'])
    return s.render()

# ---------------------------------------------------------------- 4.2 stylized facts
@fig('stylized')
def _():
    import numpy as np
    rows = [l.split(',') for l in (EXP / 'data/shiller_sp500_monthly.csv').read_text().splitlines()[1:]]
    d = [(r[0], float(r[1])) for r in rows if float(r[1]) > 0]
    p = np.array([v for _, v in d]); dates = [k for k, _ in d]
    r_all = np.diff(np.log(p)); i0 = next(i for i, x in enumerate(dates) if x >= '1950-01-01'); r = r_all[i0:]
    z = (r - r.mean()) / r.std(); edges = np.linspace(-7, 5, 37); h, _ = np.histogram(z, bins=edges)
    def acf(x, k): x = x - x.mean(); return float((x[:-k] * x[k:]).sum() / (x * x).sum())
    ar = [acf(r_all, k) for k in range(1, 13)]; aa = [acf(np.abs(r_all), k) for k in range(1, 13)]
    s = Svg(600, 220, 'f41', 'Left: histogram of standardised monthly S&P 500 log returns 1950 to 2026 on a log scale, against the normal distribution; the tails hold far more months than the normal curve allows. Right: autocorrelation of monthly returns and of absolute returns 1871 to 2026; returns are close to uncorrelated beyond lag 1, absolute returns stay correlated for a year.')
    x0, x1, y0, y1 = 45, 280, 24, 180
    X = lambda v: x0 + (v + 7) / 12 * (x1 - x0); Y = lambda c: y1 - (math.log10(c) + 0.5) / 3.0 * (y1 - y0)
    axes(s, x0, y0, x1, y1, [-6, -4, -2, 0, 2, 4], [], X, Y, xfmt=lambda v: f'{v:+d}σ' if v else '0', xl='standardised monthly return')
    for c in (1, 10, 100):
        s.line(x0 - 3, Y(c), x0, Y(c), C['muted'], 0.7); s.text(x0 - 5, Y(c) + 2, str(c), size=6, anchor='end', fill=C['muted']); s.line(x0, Y(c), x1, Y(c), '#e6eaef', 0.6)
    s.text(x0 - 5, y0 - 6, 'months', size=6, anchor='end', fill=C['muted'])
    bw = edges[1] - edges[0]
    for i, c in enumerate(h):
        if c > 0:
            xa, xb = X(edges[i]), X(edges[i + 1]); s.rect(xa, Y(c), xb - xa - 0.6, y1 - Y(c), fill=C['navy_bg'], stroke=C['ink'], sw=0.5, rx=0)
    n = len(r); pts = []
    for k in range(121):
        v = -7 + k * 0.1; c = n * bw * math.exp(-v * v / 2) / math.sqrt(2 * math.pi)
        if c > 10 ** -0.5: pts.append((X(v), Y(c)))
    s.raw(poly(pts, C['red'], 1.3))
    s.text(X(-6.3), Y(1) - 8, 'Oct 2008', size=5.8, fill=C['ink']); s.text(X(3.6), Y(30), 'normal', size=6, fill=C['red'], anchor='start')
    s.text((x0 + x1) / 2, 12, 'S&P 500 monthly, 1950-2026: kurtosis 7.8 (normal: 3)', size=6.5, weight=600)
    a0, a1 = 340, 585
    XA = lambda k: a0 + (k - 0.5) / 12 * (a1 - a0); YA = lambda v: y1 - (v + 0.1) / 0.45 * (y1 - y0)
    axes(s, a0, y0, a1, y1, [1, 3, 6, 9, 12], [-0.1, 0, 0.1, 0.2, 0.3], XA, YA, yfmt=lambda v: f'{v:.1f}', xl='lag (months)')
    for k in range(1, 13):
        s.rect(XA(k) - 7, min(YA(ar[k - 1]), YA(0)), 6, abs(YA(ar[k - 1]) - YA(0)), fill=C['navy_bg'], stroke=C['ink'], sw=0.5, rx=0)
        s.rect(XA(k) + 1, min(YA(aa[k - 1]), YA(0)), 6, abs(YA(aa[k - 1]) - YA(0)), fill=C['amber_bg'], stroke=C['amber'], sw=0.5, rx=0)
    band = 1.96 / math.sqrt(len(r_all))
    s.line(a0, YA(band), a1, YA(band), C['muted'], 0.6, dash='2 2'); s.line(a0, YA(-band), a1, YA(-band), C['muted'], 0.6, dash='2 2')
    s.rect(430, 26, 8, 7, fill=C['navy_bg'], stroke=C['ink'], sw=0.5, rx=0); s.text(441, 32, 'returns', size=6, anchor='start')
    s.rect(490, 26, 8, 7, fill=C['amber_bg'], stroke=C['amber'], sw=0.5, rx=0); s.text(501, 32, '|returns| (volatility)', size=6, anchor='start')
    s.text(XA(1) + 6, YA(ar[0]) - 4, 'artefact', size=5.8, anchor='start', fill=C['red'])
    s.text((a0 + a1) / 2, 12, 'Autocorrelation, S&P 500 monthly 1871-2026', size=6.5, weight=600)
    return s.render()

# ---------------------------------------------------------------- 5.1 point in time
@fig('pit')
def _():
    s = Svg(600, 190, 'f51', 'Event time versus knowledge time. A quarterly figure describes the quarter ending 30 September but is only published on 28 October and corrected in February; a trade happens at the exchange 50 microseconds before our server sees it. A feature at decision time t may only use what was known at t; the label lives strictly after t.')
    x0, x1 = 30, 580; t = 380
    s.line(x0, 150, x1, 150, C['muted'], 0.9, arrow='a'); s.text(x1, 165, 'time', size=6.2, anchor='end', fill=C['muted'])
    s.rect(x0, 30, t - x0, 112, fill=C['teal_bg'], stroke='none', rx=0); s.rect(t, 30, x1 - t - 10, 112, fill=C['amber_bg'], stroke='none', rx=0)
    s.line(t, 24, t, 156, C['ink'], 1.2); s.text(t, 18, 'decision time t', size=6.6, weight=600)
    s.text((x0 + t) / 2, 40, 'known at t: features may use this', size=6.4, fill=C['teal_d'], weight=600)
    s.text((t + x1) / 2, 40, 'the future: only the label lives here', size=6.4, fill=C['amber_d'], weight=600)
    # quarterly report
    s.circle(80, 70, 3, fill=C['ink']); s.text(80, 62, 'quarter ends 30 Sep', size=6, fill=C['ink'])
    s.circle(250, 70, 3, fill=C['teal']); s.text(250, 62, 'report published 28 Oct', size=6, fill=C['teal_d'])
    s.line(80, 70, 250, 70, C['muted'], 0.8, dash='3 2', arrow='a')
    s.circle(470, 70, 3, fill=C['red']); s.text(470, 62, 'restated in Feb', size=6, fill=C['red'])
    s.text(165, 82, 'a backtest keyed on 30 Sep uses it 4 weeks too early', size=6, fill=C['red'])
    s.text(470, 82, 'today\'s database shows this value', size=6, fill=C['red']); s.text(470, 91, 'for September: never known at t', size=6, fill=C['red'])
    # tick latency
    s.circle(320, 112, 3, fill=C['ink']); s.text(300, 104, 'trade at exchange (exch. timestamp)', size=6, anchor='end')
    s.circle(350, 112, 3, fill=C['teal']); s.text(356, 104, 'we see it (+50 µs)', size=6, anchor='start', fill=C['teal_d'])
    s.line(320, 112, 350, 112, C['muted'], 0.8, arrow='a')
    s.text(205, 124, 'join on the time we RECEIVED data, not the time it describes', size=6, fill=C['muted'])
    s.rect(t + 6, 108, 150, 16, fill=C['paper'], stroke=C['amber'], sw=0.8, rx=3); s.text(t + 81, 119, 'label: return over (t, t+h]', size=6.2, fill=C['amber_d'])
    return s.render()

# ---------------------------------------------------------------- 5.4 triple barrier
@fig('barrier')
def _():
    import numpy as np
    rng = np.random.default_rng(5)
    s = Svg(600, 180, 'f52', 'Triple-barrier labelling. From the entry at t, three barriers are drawn: a profit-taking level above, a stop-loss level below, both scaled by current volatility, and a time limit. The label is whichever barrier the price touches first; here path 1 hits the upper barrier, path 2 the lower one, path 3 the time limit.')
    x0, x1, ym = 60, 470, 95
    s.line(x0, 30, x1, 30, C['green'], 1.2, dash='5 3'); s.text(x1 + 5, 33, 'upper: +2σ  -> label +1', size=6.2, anchor='start', fill=C['green_d'])
    s.line(x0, 160, x1, 160, C['red'], 1.2, dash='5 3'); s.text(x1 + 5, 163, 'lower: -2σ  -> label -1', size=6.2, anchor='start', fill=C['red'])
    s.line(x1, 22, x1, 168, C['amber'], 1.2, dash='5 3'); s.text(x1 + 5, 98, 'time limit -> 0', size=6.2, anchor='start', fill=C['amber_d']); s.text(x1 + 5, 107, '(or sign of return)', size=6, anchor='start', fill=C['muted'])
    s.circle(x0, ym, 3, fill=C['ink']); s.text(x0 - 4, ym + 3, 'entry t', size=6.2, anchor='end')
    paths = []
    for seed, drift, col in ((1, 0.55, C['green']), (2, -0.5, C['red']), (3, 0.02, C['ink'])):
        r = np.random.default_rng(seed).normal(drift, 2.2, 82); y = ym; pts = [(x0, ym)]
        for i, v in enumerate(r):
            y -= v; x = x0 + (i + 1) * 5
            if y <= 30 or y >= 160 or x >= x1: pts.append((x, min(max(y, 30), 160))); break
            pts.append((x, y))
        s.raw(poly(pts, col, 1.1)); s.circle(*pts[-1], 2.6, fill=col, stroke=col)
    s.text(300, 176, 'barrier width scales with recent volatility, so labels mean the same in calm and wild periods', size=6, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 6.1 pairs
@fig('pairs')
def _():
    P = json.loads((EXP / 'pairs.json').read_text())
    pa, pb, z = P['pa'], P['pb'], P['z']
    s = Svg(600, 240, 'f61', 'The pairs trade on the synthetic pair, first 400 trading days. Top: log prices of A and B, which wander but stay tied together. Bottom: the 40-day rolling z-score of the spread; the strategy sells the spread above +2, buys it below -2 and closes at 0.')
    x0, x1 = 50, 585; n = len(pa); X = lambda i: x0 + (x1 - x0) * i / (n - 1)
    a0 = pa[0]; b0 = pb[0]
    ya = [v - a0 for v in pa]; yb = [v - b0 for v in pb]; lo, hi = min(ya + yb), max(ya + yb)
    Y1 = lambda v: 100 - (v - lo) / (hi - lo) * 80
    axes(s, x0, 20, x1, 100, [], [], X, Y1)
    s.raw(poly([(X(i), Y1(v)) for i, v in enumerate(ya)], C['teal'], 1.0)); s.raw(poly([(X(i), Y1(v)) for i, v in enumerate(yb)], C['violet'], 1.0))
    s.text(x0 + 6, 96, 'log price of A', size=6.2, anchor='start', fill=C['teal_d']); s.text(x0 + 80, 96, 'log price of B (beta 1.3 x A + spread)', size=6.2, anchor='start', fill=C['violet'])
    Y2 = lambda v: 180 - (v + 3.5) / 7 * 64
    axes(s, x0, 116, x1, 212, [0, 100, 200, 300, 400], [-2, 0, 2], X, Y2, xl='trading day', yfmt=lambda v: f'{v:+d}' if v else '0')
    pos = 0; zz = []
    for i, v in enumerate(z):
        if i < 40: continue
        if pos == 0 and v > 2: pos = -1
        elif pos == 0 and v < -2: pos = 1
        elif pos == 1 and v > 0: pos = 0
        elif pos == -1 and v < 0: pos = 0
        zz.append((i, pos))
    start = None
    for i, p in zz + [(n, 0)]:
        if p != 0 and start is None: start, sp = i, p
        if (p == 0 or i == n) and start is not None:
            s.rect(X(start), 118, X(i) - X(start), 92, fill=C['green_bg'] if sp == 1 else C['red_bg'], stroke='none', rx=0); start = None
    s.raw(poly([(X(i), Y2(max(-3.4, min(3.4, v)))) for i, v in enumerate(z) if i >= 40], C['ink'], 0.9))
    s.line(x0, Y2(2), x1, Y2(2), C['red'], 0.7, dash='3 2'); s.line(x0, Y2(-2), x1, Y2(-2), C['green'], 0.7, dash='3 2')
    s.text(x1 - 2, 124, 'red: short the spread   green: long the spread', size=6, anchor='end', fill=C['muted'])
    s.text(x0 - 8, 112, 'z-score of spread', size=6, anchor='start', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 6.3 AS interactive
FIGS['as-plot'] = dyn(600, 190, 'f62', 'Interactive: Avellaneda-Stoikov quotes around the mid price for a chosen inventory, risk aversion, volatility and time left. The bars show how often each quote is expected to be hit.', 'as-dyn')

exec((HERE / 'figs_b.py').read_text(encoding='utf-8'))
FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
