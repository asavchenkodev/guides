"""One strategy from idea to honest backtest: a pairs (mean-reversion) trade on a synthetic cointegrated pair
(Sections 6.1 and 7.6). Synthetic so that the truth is known: the spread mean-reverts (half-life ~8 days) for
six years, then the relationship weakens (half-life ~120 days) for the last two years (regime change).
Each close also carries i.i.d. "closing-print" noise that reverts the next day and cannot be captured.
Run: python3 pairs_backtest.py  -> prints the table quoted in 7.6, writes pairs.json for figs.py
"""
import json, math
from itertools import product
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
D = 252
N = 8 * D
BREAK = 6 * D

def make(seed=7):
    rng = np.random.default_rng(seed)
    a = np.cumsum(rng.normal(0.0002, 0.015, N))           # log price of A
    s = np.zeros(N); hl1, hl2 = 8, 120
    for t in range(1, N):
        phi = 0.5 ** (1 / (hl1 if t < BREAK else hl2))
        s[t] = phi * s[t - 1] + rng.normal(0, 0.006)
    beta = 1.3
    noise_a, noise_b = rng.normal(0, 0.003, N), rng.normal(0, 0.003, N)
    pa = a + noise_a
    pb = beta * a + s + 0.5 + noise_b
    return pa, pb

def zscore_full(pa, pb):                                   # look-ahead: beta, mean, sd from the whole sample
    beta = np.polyfit(pa, pb, 1)[0]; sp = pb - beta * pa
    return (sp - sp.mean()) / sp.std(), np.full(N, beta)

def zscore_rolling(pa, pb, w):                             # only the past w days, up to and including today
    z = np.full(N, np.nan); betas = np.full(N, np.nan)
    for t in range(w, N):
        x, y = pa[t - w:t + 1], pb[t - w:t + 1]
        b = np.polyfit(x, y, 1)[0]; sp = y - b * x
        z[t] = (sp[-1] - sp.mean()) / (sp.std() + 1e-12); betas[t] = b
    return z, betas

def positions(z, entry, exit_):
    pos = np.zeros(N); cur = 0
    for t in range(N):
        if np.isnan(z[t]): pos[t] = 0; continue
        if cur == 0 and z[t] > entry: cur = -1
        elif cur == 0 and z[t] < -entry: cur = 1
        elif cur == 1 and z[t] > -exit_: cur = 0
        elif cur == -1 and z[t] < exit_: cur = 0
        pos[t] = cur
    return pos

def pnl(pa, pb, pos, betas, lag, cost_bps):
    """Daily P&L of +1 spread unit = long B, short beta A (beta frozen at entry). lag 0 = trade at the signal's own close."""
    held = np.zeros(N); hb = np.zeros(N)
    held[lag:] = pos[:N - lag]; hb[lag:] = np.nan_to_num(betas[:N - lag])
    db, da = np.diff(pb, prepend=pb[0]), np.diff(pa, prepend=pa[0])
    gross = np.zeros(N); gross[1:] = held[:-1] * (db[1:] - hb[:-1] * da[1:])
    turn = np.abs(np.diff(held, prepend=0)) * (1 + np.abs(hb))
    return gross - turn * cost_bps * 1e-4

def sharpe(x):
    return float(x.mean() / (x.std() + 1e-12) * math.sqrt(D))

GRID = list(product((20, 40, 60, 120), (1.0, 1.5, 2.0, 2.5), (0.0, 0.5)))

def best_params(pa, pb, lo, hi, lag, cost, rolling=True, zcache=None):
    best, arg = -9, None
    for w, e, x in GRID:
        z, b = zcache[w]
        r = pnl(pa, pb, positions(z, e, x), b, lag, cost)[lo:hi]
        if sharpe(r) > best: best, arg = sharpe(r), (w, e, x)
    return arg, best

pa, pb = make()
zc = {w: zscore_rolling(pa, pb, w) for w in (20, 40, 60, 120)}
zf, bf = zscore_full(pa, pb)
rows = []
def report(name, r, keep=None):
    pre, post = r[:BREAK], r[BREAK:]
    rows.append(dict(name=name, sh=sharpe(r), sh_pre=sharpe(pre), sh_post=sharpe(post), ret=float(r.sum()), curve=np.cumsum(r).tolist() if keep else None))
    print(f"{name:62s} Sharpe {sharpe(r):5.2f}  (years 1-6 {sharpe(pre):5.2f}, years 7-8 {sharpe(post):5.2f})  total {r.sum()*100:6.1f}%")

# 1 naive: full-sample z, best grid params chosen on all data, trade at the same close, no costs
best_naive = max(((e, x) for _, e, x in GRID), key=lambda p: sharpe(pnl(pa, pb, positions(zf, *p), bf, 0, 0)))
r1 = pnl(pa, pb, positions(zf, *best_naive), bf, 0, 0); report(f"1 naive: full-sample beta/z, best params {best_naive}, same-close fill, no cost", r1, True)
r2 = pnl(pa, pb, positions(zf, *best_naive), bf, 1, 0); report("2 + fill at the NEXT close (one-day delay)", r2)
r3 = pnl(pa, pb, positions(zf, *best_naive), bf, 1, 10); report("3 + costs 10 bps per unit traded", r3)
arg, _ = best_params(pa, pb, 0, N, 1, 10, zcache=zc)
r4 = pnl(pa, pb, positions(zc[arg[0]][0], arg[1], arg[2]), zc[arg[0]][1], 1, 10); report(f"4 + rolling beta/z (past only), best params {arg} on ALL data", r4)
# 5 walk-forward: choose params on the past 2 years, trade the next 6 months, roll
r5 = np.zeros(N); chosen = []
for s in range(2 * D, N, D // 2):
    arg, _ = best_params(pa, pb, s - 2 * D, s, 1, 10, zcache=zc); chosen.append(arg)
    w, e, x = arg; r = pnl(pa, pb, positions(zc[w][0], e, x), zc[w][1], 1, 10); r5[s:s + D // 2] = r[s:s + D // 2]
r5 = r5[2 * D:]; rows.append(None)
pre, post = r5[:BREAK - 2 * D], r5[BREAK - 2 * D:]
print(f"{'5 walk-forward (params from past 2 y, trade next 6 m), years 3-8':62s} Sharpe {sharpe(r5):5.2f}  (years 3-6 {sharpe(pre):5.2f}, years 7-8 {sharpe(post):5.2f})  total {r5.sum()*100:6.1f}%")
print("   parameters chosen per window:", ' '.join(f"{w}/{e}/{x}" for w, e, x in chosen))
rows[-1] = dict(name='walk-forward', sh=sharpe(r5), sh_pre=sharpe(pre), sh_post=sharpe(post), ret=float(r5.sum()), curve=([0.0] * (2 * D)) + np.cumsum(r5).tolist())
# trades per year and half-life estimate on years 1-6 vs 7-8 from the rolling spread
sp = pb - np.polyfit(pa[:BREAK], pb[:BREAK], 1)[0] * pa
for lo, hi, lab in ((0, BREAK, 'years 1-6'), (BREAK, N, 'years 7-8')):
    x = sp[lo:hi]; phi = np.polyfit(x[:-1] - x[:-1].mean(), x[1:] - x[:-1].mean(), 1)[0]
    print(f"   estimated AR(1) phi {lab}: {phi:.3f} -> half-life {math.log(0.5)/math.log(phi):.1f} days (noise biases it down)")
out = dict(naive=np.cumsum(r1).tolist(), delay=np.cumsum(r2).tolist(), cost=np.cumsum(r3).tolist(),
           rolling=np.cumsum(r4).tolist(), wf=rows[-1]['curve'], brk=BREAK, n=N,
           pa=pa[:400].tolist(), pb=pb[:400].tolist(), z=np.nan_to_num(zc[40][0][:400]).tolist())
(HERE / 'pairs.json').write_text(json.dumps(out))
