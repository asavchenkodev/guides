"""Per-slice recall evidence for the pedestrian detector (illustrative counts) with exact Clopper-Pearson
one-sided 95 % lower bounds, and the test-set size needed per slice. Quoted in Section 12.6 and Figure 12.4.
Run: python3 slices.py"""
from math import lgamma, log, exp, ceil

def binom_cdf(k, n, p):                       # P(X <= k), X ~ Bin(n, p), summed in log space
    if p <= 0: return 1.0
    if p >= 1: return 1.0 if k >= n else 0.0
    return sum(exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p))
               for i in range(k + 1))

def lower_bound(hits, n, conf=0.95):          # one-sided Clopper-Pearson lower bound on recall
    m = n - hits                              # = 1 - upper bound on the miss rate q: P(misses <= m | q) = 1 - conf
    lo, hi = m / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binom_cdf(m, n, mid) > 1 - conf: lo = mid
        else: hi = mid
    return 1 - hi

def n_needed(true_recall, req, conf=0.95):    # smallest n where the expected miss count still passes
    for n in range(10, 20000, 5):
        misses = round(n * (1 - true_recall))
        if lower_bound(n - misses, n, conf) >= req: return n

SLICES = [  # name, n pedestrians (track instances in 10-40 m), misses (no confirmed track in time)
    ('day, clear, adult', 4200, 63), ('night, lit street', 900, 25), ('night, unlit', 310, 14),
    ('rain at night', 120, 3), ('child < 1.2 m', 640, 21), ('occluded > 50 %', 380, 31),
    ('low sun, backlight', 150, 3), ('wheelchair, pram', 45, 0)]
if __name__ == '__main__':
    for name, n, m in SLICES:
        print(f'{name:22s} n={n:5d} miss={m:3d} recall={1-m/n:.3f} LB95={lower_bound(n-m, n):.3f}')
    print('zero misses, req 0.95: n =', ceil(log(0.05) / log(0.95)), '; req 0.97:', ceil(log(0.05) / log(0.97)))
    for tr in (0.99, 0.98, 0.97):
        print(f'true recall {tr}: n needed to show >= 0.95 at 95 %:', n_needed(tr, 0.95))
