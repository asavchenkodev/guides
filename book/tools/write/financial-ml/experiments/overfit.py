"""Selection bias in backtests (Section 8.2) and the averaging artefact (Section 4.2).
Part 1: on a pure random walk, search a grid of moving-average crossover rules on years 1-5 and trade the best
one on years 6-10. Repeat 200 times. Part 2: expected maximum Sharpe of N zero-skill strategies (formula used by
the interactive figure) against simulation. Part 3: averaging a random walk over each month creates a lag-1
autocorrelation of about 0.25 (Working, 1960), as seen in the Shiller monthly data.
Run: python3 overfit.py
"""
import math
import numpy as np
from scipy.stats import norm
D = 252
rng = np.random.default_rng(3)

def ma(x, n):
    c = np.cumsum(np.insert(x, 0, 0.0)); out = np.full(len(x), np.nan); out[n - 1:] = (c[n:] - c[:-n]) / n; return out

def sharpe(r):
    return r.mean() / (r.std() + 1e-12) * math.sqrt(D)

fast, slow = (2, 3, 5, 8, 10, 15, 20, 30, 40, 50), (20, 30, 50, 75, 100, 150, 200, 250)
pairs = [(f, s) for f in fast for s in slow if f < s]
rules = [(f, s, d) for f, s in pairs for d in (1, -1)]     # trend or contrarian: the searcher tries both
best_is, oos, ranks = [], [], []
for rep in range(200):
    r = rng.normal(0.0003, 0.01, 10 * D); p = np.cumsum(r)
    res = []
    for f, s, d in rules:
        sig = np.sign(ma(p, f) - ma(p, s)) * d; pos = np.nan_to_num(np.roll(sig, 1)); pos[0] = 0
        x = pos * r; res.append((sharpe(x[260:5 * D]), sharpe(x[5 * D:])))
    res = np.array(res); i = int(np.argmax(res[:, 0]))
    best_is.append(res[i, 0]); oos.append(res[i, 1])
print(f"rules tried per search: {len(rules)}; random walk, 10 years; 200 repetitions")
print(f"best in-sample Sharpe (years 1-5): mean {np.mean(best_is):.2f}, 90% of runs above {np.percentile(best_is, 10):.2f}")
print(f"same rule out of sample (years 6-10): mean {np.mean(oos):.2f}, sd {np.std(oos):.2f}")

def emax(n):                      # expected max of n iid N(0,1), Bailey & Lopez de Prado approximation
    if n <= 1: return 0.0
    g = 0.5772156649
    return (1 - g) * norm.ppf(1 - 1 / n) + g * norm.ppf(1 - 1 / (n * math.e))
for n, yrs in ((1, 5), (10, 5), (100, 5), (1000, 5), (100, 2), (100, 10)):
    sim = np.max(rng.normal(0, 1 / math.sqrt(yrs), (4000, n)), axis=1).mean() if n > 1 else 0.0
    print(f"N={n:5d} independent zero-skill strategies, {yrs:2d} years: expected best Sharpe formula {emax(n)/math.sqrt(yrs):.2f}, simulated {sim:.2f}")

# Part 3: Working effect
w = []
for rep in range(200):
    d = np.cumsum(rng.normal(0, 0.01, 21 * 600)); m = d.reshape(600, 21).mean(axis=1); r = np.diff(m)
    r = r - r.mean(); w.append((r[:-1] * r[1:]).sum() / (r * r).sum())
print(f"lag-1 autocorrelation of returns of monthly AVERAGES of a random walk: {np.mean(w):.3f} (theory 0.25 for continuous averaging)")
