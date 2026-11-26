"""Numbers quoted in mathematics chapters 14-16 (distributions, information theory, validation statistics).
Run: python3 stats_numbers.py   (numpy, scipy)"""
import math
import numpy as np
from scipy import stats, optimize

rng = np.random.default_rng(7)
print("== Ch14 distributions")
n, p = 100_000, 2e-5
for k in range(5):
    print(f"k={k}: binom {stats.binom.pmf(k, n, p):.4f}  poisson {stats.poisson.pmf(k, n*p):.4f}")
lam = 1e-5
print("P(no failure in 10k h at 1e-5/h) =", round(math.exp(-lam * 1e4), 4))
print("fleet 100k veh x 500 h x 100 FIT -> expected", 1e5 * 500 * 100e-9, "per year;",
      "P(>=1) =", round(1 - math.exp(-1e5 * 500 * 100e-9), 4))
D = 1 / 255
print("8-bit uniform quantization rms", D / math.sqrt(12), "SQNR(N=8) 6.02N+1.76 =", 6.02 * 8 + 1.76)
# puzzles
pf = 1e-5; frames = 30 * 3600
print("at least one FP in 1 h at 30 fps, p=1e-5:", round(1 - (1 - pf) ** frames, 4), "expected", pf * frames)
def birthday(nids, space):
    return 1 - math.exp(-nids * (nids - 1) / (2 * space))
print("birthday 23/365:", round(1 - np.prod([(365 - i) / 365 for i in range(23)]), 4))
print("16-bit ids, 300 objects:", round(birthday(300, 2 ** 16), 4), " 32-bit, 77163:", round(birthday(77163, 2 ** 32), 4),
      " 32-bit, 10k:", round(birthday(10_000, 2 ** 32), 5))
H = sum(1 / i for i in range(1, 21))
print("coupon 20 classes:", round(20 * H, 2))
# coupon with one rare class at 1%: simulate
probs = np.array([0.99 / 19] * 19 + [0.01])
draws = []
for _ in range(4000):
    seen = set(); c = 0
    while len(seen) < 20:
        seen.add(rng.choice(20, p=probs)); c += 1
    draws.append(c)
print("coupon with one 1% class: mean", round(np.mean(draws), 1))
# Monty Hall
wins = 0; N = 100_000
car = rng.integers(0, 3, N); pick = rng.integers(0, 3, N)
print("Monty switch win rate", round(np.mean(car != pick), 4))
# Simpson
A = dict(day=(950, 1000), night=(60, 100)); B = dict(day=(192, 200), night=(558, 900))
for nm, M in (("A", A), ("B", B)):
    tot = sum(v[0] for v in M.values()), sum(v[1] for v in M.values())
    print(nm, {k: round(v[0] / v[1], 3) for k, v in M.items()}, "total", round(tot[0] / tot[1], 3))
# regression to the mean: 30 slices true recall 0.9, n=150 each, two evaluations
r1 = rng.binomial(150, 0.9, (5000, 30)) / 150; r2 = rng.binomial(150, 0.9, (5000, 30)) / 150
worst = r1.argmin(1)
print("worst slice run1 mean", round(r1[np.arange(5000), worst].mean(), 4), "same slice run2", round(r2[np.arange(5000), worst].mean(), 4))

print("== Ch15 information theory")
z = np.array([2.0, 1.0, 0.1]); pz = np.exp(z) / np.exp(z).sum()
print("softmax", pz.round(3), "CE(class0) nats", round(-math.log(pz[0]), 3), "bits", round(-math.log2(pz[0]), 3),
      "grad", (pz - np.array([1, 0, 0])).round(3))
print("CE if true class 2:", round(-math.log(pz[2]), 3))
print("entropy of pred", round(-(pz * np.log2(pz)).sum(), 3), "bits; uniform 3 classes", round(math.log2(3), 3))
for T in (0.5, 2.0, 4.0):
    q = np.exp(z / T) / np.exp(z / T).sum(); print("T", T, q.round(3))
# smoothing
eps = 0.1; y = np.array([1 - eps + eps / 3, eps / 3, eps / 3])
print("label-smoothed target", y.round(4), "min CE = H(y)", round(-(y * np.log(y)).sum(), 4))
# binary entropy
for q in (0.5, 0.9, 0.99):
    print("H2", q, round(-(q * math.log2(q) + (1 - q) * math.log2(1 - q)), 3))
# class prior entropy example: 70/20/10
c = np.array([.7, .2, .1]); print("H(70/20/10)", round(-(c * np.log2(c)).sum(), 3))
# forward vs reverse KL: p = 0.5 N(-2,0.6) + 0.5 N(2,0.6), fit single Gaussian
x = np.linspace(-8, 8, 4001); dx = x[1] - x[0]
P = 0.5 * stats.norm.pdf(x, -2, .6) + 0.5 * stats.norm.pdf(x, 2, .6)
def kl(a, b): m = a > 1e-300; return np.sum(a[m] * np.log(a[m] / np.maximum(b[m], 1e-300))) * dx
fwd = optimize.minimize(lambda t: kl(P, stats.norm.pdf(x, t[0], math.exp(t[1]))), [0.3, 0.0]).x
rev = optimize.minimize(lambda t: kl(stats.norm.pdf(x, t[0], math.exp(t[1])), P), [1.0, -0.5]).x
print("forward KL fit mu,sigma", fwd[0].round(3), round(math.exp(fwd[1]),3), " moment sigma", round(math.sqrt(4 + .36), 3))
print("reverse KL fit mu,sigma", rev[0].round(3), round(math.exp(rev[1]),3))
print("KL(p||q_fwd)", round(kl(P, stats.norm.pdf(x, fwd[0], math.exp(fwd[1]))), 3),
      "KL(q_rev||p)", round(kl(stats.norm.pdf(x, rev[0], math.exp(rev[1])), P), 3))
# asymmetry small example
a = np.array([.7, .2, .1]); b = np.array([.4, .4, .2])
print("KL(a||b)", round((a * np.log(a / b)).sum(), 4), "KL(b||a)", round((b * np.log(b / a)).sum(), 4))

print("== Ch16 validation statistics")
def n_req(prate, conf, k):
    lo, hi = 1, int(1e9)
    while lo < hi:
        m = (lo + hi) // 2
        if stats.binom.cdf(k, m, prate) <= 1 - conf: hi = m
        else: lo = m + 1
    return lo
for k in range(4):
    print(f"k={k}: n={n_req(1e-4, .95, k)}  poisson factor {stats.chi2.ppf(.95, 2*(k+1))/2:.3f}")
print("n at 99% k=0:", n_req(1e-4, .99, 0))
for tr in (1e-4, 5e-5, 3.33e-5, 1e-5):
    print("OC n=29956 k=0 true", tr, "pass", round(stats.binom.cdf(0, 29956, tr), 3),
          "| n=62956 k=2:", round(stats.binom.cdf(2, 62956, tr), 3))
print("RAND miles", math.log(20) / 1.09e-8 / 1e6, "M")
def cp(x, n, a=.05):
    lo = stats.beta.ppf(a / 2, x, n - x + 1) if x > 0 else 0.0
    hi = stats.beta.ppf(1 - a / 2, x + 1, n - x) if x < n else 1.0
    return lo, hi
def wilson(x, n, z=1.96):
    ph = x / n; d = 1 + z * z / n; c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return c - h, c + h
for x, n in ((192, 200), (1920, 2000), (199, 200)):
    ph = x / n; w = 1.96 * math.sqrt(ph * (1 - ph) / n)
    print(f"{x}/{n}: wald [{ph-w:.4f},{ph+w:.4f}] wilson {tuple(round(v,4) for v in wilson(x,n))} cp {tuple(round(v,4) for v in cp(x,n))}")
print("one-sided 95% CP upper for 0/n=3000:", round(stats.beta.ppf(.95, 1, 3000), 6), "3/n", 3 / 3000)
# McNemar
b, c = 40, 25
chi = (abs(b - c) - 1) ** 2 / (b + c)
print("McNemar chi2", round(chi, 3), "p", round(stats.chi2.sf(chi, 1), 4), "exact p", round(stats.binomtest(b, b + c, .5).pvalue, 4))
# unpaired: A detects 1900/2000, B 1915/2000
tab = np.array([[1900, 100], [1915, 85]])
print("unpaired chi2 p", round(stats.chi2_contingency(tab, correction=True)[1], 4))
print("20 slices false alarm:", round(1 - .95 ** 20, 3))
# power: detect 95% -> 96% unpaired, alpha .05 two-sided, power .8
p1, p2 = .95, .96; pb = (p1 + p2) / 2; za, zb = stats.norm.ppf(.975), stats.norm.ppf(.8)
nn = (za * math.sqrt(2 * pb * (1 - pb)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / (p1 - p2) ** 2
print("n per model for 95->96%:", round(nn))
# correlated frames: 100 drives x 200 frames, per-drive miss prob ~ Beta with mean .02
D, m, R = 100, 200, 2000
cover_naive = cover_boot = 0; widths = []
a_, b_ = 0.5, 24.5  # mean 0.02, strong overdispersion
true = a_ / (a_ + b_)
rhos = []
for r in range(R):
    pd = rng.beta(a_, b_, D); miss = rng.binomial(m, pd)
    ph = miss.sum() / (D * m); se = math.sqrt(ph * (1 - ph) / (D * m))
    cover_naive += abs(ph - true) <= 1.96 * se
    if r < 400:
        bs = [miss[idx].sum() / (D * m) for idx in rng.integers(0, D, (400, D))]
        lo, hi = np.percentile(bs, [2.5, 97.5]); cover_boot += lo <= true <= hi; widths.append((2 * 1.96 * se, hi - lo))
rho = 1 / (a_ + b_ + 1)
print("ICC rho", round(rho, 4), "design effect", round(1 + (m - 1) * rho, 2), "n_eff", round(D * m / (1 + (m - 1) * rho)))
print("coverage naive", round(cover_naive / R, 3), "cluster bootstrap", round(cover_boot / 400, 3),
      "mean widths naive/boot", np.mean(widths, 0).round(4))
