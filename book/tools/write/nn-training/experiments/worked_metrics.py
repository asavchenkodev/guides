#!/usr/bin/env python3
"""Checks the worked metric examples of the nn-training chapter (AP by hand, F1, ECE, binomial bounds, PSI,
training memory accounting).  python3 worked_metrics.py
"""
import math
import numpy as np

# --- AP worked example: 8 ground-truth pedestrians in a small test set, 10 detections sorted by score,
# each already matched at IoU >= 0.5 (TP) or not (FP)
dets = [(0.95, 1), (0.91, 1), (0.88, 0), (0.84, 1), (0.80, 1), (0.71, 0), (0.65, 1), (0.52, 0), (0.43, 1), (0.30, 0)]
G = 8
tp = fp = 0
rows = []
for s, t in dets:
    tp += t; fp += 1 - t
    rows.append((s, t, tp, fp, tp / (tp + fp), tp / G))
print('score TP? cumTP cumFP precision recall')
for r in rows:
    print('%.2f  %d   %d   %d   %.3f   %.3f' % r)
prec = np.array([r[4] for r in rows]); rec = np.array([r[5] for r in rows])
env = np.maximum.accumulate(prec[::-1])[::-1]
ap_all = np.sum(np.diff(np.concatenate([[0], rec])) * env)
print('envelope', np.round(env, 3))
print('AP (all-point) = %.4f' % ap_all)
# COCO 101-point
pts = np.linspace(0, 1, 101)
ap101 = np.mean([env[rec >= r].max() if (rec >= r).any() else 0 for r in pts])
print('AP (101-point COCO style) = %.4f' % ap101)
# F1 per threshold
for s, t, a, b, p, r in rows:
    print('thr %.2f  P %.3f R %.3f F1 %.3f' % (s, p, r, 2 * p * r / (p + r)))

# --- ECE worked example: 3 bins
bins = [(0.55, 200, 0.62), (0.75, 300, 0.71), (0.95, 500, 0.80)]  # (mean confidence, count, accuracy)
n = sum(b[1] for b in bins)
print('ECE =', sum(c / n * abs(conf - acc) for conf, c, acc in bins))

# --- how many test pedestrians to support a recall claim (one-sided 95 %, zero or few misses)
for N in (300, 1000, 3000):
    print(f'0 misses in {N}: miss-rate upper bound ~ {3 / N:.4f} (rule of three)')
# Clopper-Pearson upper bound for k misses in N
from math import comb
def cp_upper(k, N, alpha=0.05):
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        cdf = sum(comb(N, i) * mid ** i * (1 - mid) ** (N - i) for i in range(k + 1))
        lo, hi = (mid, hi) if cdf > alpha else (lo, mid)
    return hi
for k, N in [(5, 500), (20, 500), (2, 100)]:
    print(f'{k} misses in {N}: recall {1 - k / N:.3f}, 95% lower bound on recall {1 - cp_upper(k, N):.3f}')
# standard error of a recall on 200 night pedestrians at 0.80
p, N = 0.80, 200
print('SE recall 0.80 on 200 =', math.sqrt(p * (1 - p) / N))

# --- training memory: bytes per parameter with AdamW in mixed precision
for name, P in [('detector 7M', 7e6), ('ViT-L 304M', 304e6), ('7B', 7e9)]:
    w16, g16, master, m, v = 2, 2, 4, 4, 4
    tot = P * (w16 + g16 + master + m + v)
    print(f'{name}: {tot / 1e9:.2f} GB states (16 B/param); FSDP over 8 GPUs: {tot / 8 / 1e9:.2f} GB each')
