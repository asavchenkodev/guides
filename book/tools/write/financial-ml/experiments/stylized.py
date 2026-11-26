"""Stylized facts of returns on real data (Section 4.2).
Data: data/shiller_sp500_monthly.csv (github.com/datasets/s-and-p-500, Shiller monthly S&P composite,
monthly AVERAGES of daily closes) and data/aapl_daily_2015_2017.csv (github.com/plotly/datasets, AAPL daily).
Run: python3 stylized.py  -> prints the numbers quoted and writes stylized.json for figs.py
"""
import json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent

def load_shiller():
    rows = [l.split(',') for l in (HERE / 'data/shiller_sp500_monthly.csv').read_text().splitlines()[1:]]
    d = [(r[0], float(r[1])) for r in rows if float(r[1]) > 0]
    return [x[0] for x in d], np.array([x[1] for x in d])

def acf(x, k):
    x = x - x.mean()
    return float((x[:-k] * x[k:]).sum() / (x * x).sum())

def stats(name, r):
    z = (r - r.mean()) / r.std()
    kurt = float((z ** 4).mean())
    n = len(r)
    tail = {}
    for k in (3, 4, 5):
        obs = int((np.abs(z) > k).sum())
        exp = n * math.erfc(k / math.sqrt(2))
        tail[k] = (obs, exp)
    out = dict(name=name, n=n, mean=float(r.mean()), sd=float(r.std()), kurt=kurt,
               acf_r=[acf(r, k) for k in range(1, 13)], acf_abs=[acf(np.abs(r), k) for k in range(1, 13)],
               tail=tail, min=float(r.min()), max=float(r.max()))
    print(f"== {name}: n={n} mean={r.mean()*100:.3f}% sd={r.std()*100:.3f}% kurtosis={kurt:.1f} (normal 3) "
          f"min={r.min()*100:.1f}% max={r.max()*100:.1f}%")
    print("   acf(r)   lag1..3:", ' '.join(f"{v:+.3f}" for v in out['acf_r'][:3]), " 95% band ±", f"{1.96/math.sqrt(n):.3f}")
    print("   acf(|r|) lag1..3:", ' '.join(f"{v:+.3f}" for v in out['acf_abs'][:3]), " lag12:", f"{out['acf_abs'][11]:+.3f}")
    for k, (o, e) in tail.items():
        print(f"   |z|>{k}: observed {o}, normal expects {e:.2f}")
    return out

dates, p = load_shiller()
# Use 1950 onward (post-war, the series is a monthly average of daily closes)
i0 = next(i for i, d in enumerate(dates) if d >= '1950-01-01')
r_all = np.diff(np.log(p))
r = r_all[i0:]
S = stats('S&P 500 monthly (Shiller) 1950-2026, log returns of monthly averages', r)
S_full = stats('S&P 500 monthly (Shiller) 1871-2026', r_all)
# histogram for the figure: standardised returns, log-density
z = (r - r.mean()) / r.std()
edges = np.linspace(-6, 6, 49)
h, _ = np.histogram(z, bins=edges)
S['hist'] = dict(edges=edges.tolist(), counts=h.tolist())
# largest monthly falls
idx = np.argsort(r_all)[:5]
print("   largest monthly falls (full):", ', '.join(f"{dates[i+1][:7]} {r_all[i]*100:.1f}%" for i in idx))

rows = [l.split(',') for l in (HERE / 'data/aapl_daily_2015_2017.csv').read_text().splitlines()[1:]]
c = np.array([float(x[6]) for x in rows])
ra = np.diff(np.log(c))
A = stats('AAPL daily 2015-02..2017-02 (adjusted close)', ra)
# volatility clustering: rolling 21d vol range
rv = np.array([ra[i-21:i].std() * math.sqrt(252) for i in range(21, len(ra) + 1)])
print(f"   rolling 21-day annualised vol: min {rv.min()*100:.0f}% max {rv.max()*100:.0f}%")
(HERE / 'stylized.json').write_text(json.dumps(dict(sp=S, aapl=A, aapl_r=ra.tolist()), indent=0))
