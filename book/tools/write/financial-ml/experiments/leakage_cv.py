"""Overlapping labels + shuffled K-fold = fake skill on pure noise (Section 7.3).
Prices are a random walk: there is nothing to predict. Label = sign of the next 20-day return (overlapping).
Run: python3 leakage_cv.py
"""
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import KFold

H = 20          # label horizon in days
T = 3000        # trading days (~12 years)

def make(seed):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.01, T + H + 300)
    p = np.cumsum(r)
    X, y, t = [], [], []
    for i in range(260, T + 260):
        f = [p[i] - p[i - k] for k in (1, 5, 10, 20, 60)]
        f.append(r[i - 20:i].std()); f.append(p[i] - p[i - 50:i].mean())
        X.append(f); y.append(int(p[i + H] - p[i] > 0)); t.append(i)
    return np.array(X), np.array(y), np.array(t)

def model():
    return RandomForestClassifier(n_estimators=150, min_samples_leaf=1, n_jobs=-1, random_state=0)

def score_folds(X, y, folds):
    acc = []
    for tr, te in folds:
        m = model().fit(X[tr], y[tr]); acc.append((m.predict(X[te]) == y[te]).mean())
    return float(np.mean(acc))

def purged(n, k, purge, embargo):
    idx = np.arange(n)
    for te in np.array_split(idx, k):
        lo, hi = te[0], te[-1]
        tr = idx[(idx < lo - purge) | (idx > hi + embargo)]
        yield tr, te

def walk_forward(n, start, step, purge):
    for s in range(start, n - step + 1, step):
        yield np.arange(0, s - purge), np.arange(s, s + step)

res = {k: [] for k in ('shuffled', 'blocked', 'purged', 'walkfwd')}
for seed in range(5):
    X, y, t = make(seed); n = len(y)
    res['shuffled'].append(score_folds(X, y, KFold(5, shuffle=True, random_state=seed).split(X)))
    res['blocked'].append(score_folds(X, y, KFold(5, shuffle=False).split(X)))
    res['purged'].append(score_folds(X, y, purged(n, 5, H, H)))
    res['walkfwd'].append(score_folds(X, y, walk_forward(n, 1000, 250, H)))
names = {'shuffled': 'shuffled 5-fold K-fold', 'blocked': 'contiguous 5-fold, no purge',
         'purged': 'contiguous 5-fold, purge 20 + embargo 20', 'walkfwd': 'walk-forward (train past, test next 250 d)'}
for k, v in res.items():
    print(f"{names[k]:46s} accuracy mean {np.mean(v):.3f}  (seeds: {' '.join(f'{x:.3f}' for x in v)})")
print("true skill: 0.5 (random walk); majority-class rate ~", f"{np.mean(make(0)[1]):.3f}")
