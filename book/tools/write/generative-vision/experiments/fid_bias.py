"""FID is biased at finite sample size (Section 11.1). Two Gaussian 'feature' distributions in 2048 dimensions
(the size of Inception-v3 pool features) with a known true FID; estimate FID from N samples of each."""
import numpy as np, scipy.linalg as sl
rng = np.random.default_rng(0)
d = 2048
ev = 1.0 / np.arange(1, d + 1)                     # decaying spectrum, like real features
Q, _ = np.linalg.qr(rng.standard_normal((d, d)))
A = Q * np.sqrt(ev)                                # cov = A A^T
shift = np.zeros(d); shift[:10] = 1.0              # true FID = |shift|^2 = 10 (same covariance)
def fid(a, b):
    m1, m2 = a.mean(0), b.mean(0); c1, c2 = np.cov(a, rowvar=False), np.cov(b, rowvar=False)
    cs = sl.sqrtm(c1 @ c2).real
    return float(((m1 - m2)**2).sum() + np.trace(c1 + c2 - 2*cs))
print('true FID of shifted model = 10.0 ; true FID of model vs itself = 0.0')
for n in (1000, 2000, 5000, 10000, 20000):
    a = rng.standard_normal((n, d)) @ A.T; b = rng.standard_normal((n, d)) @ A.T
    print(f'N={n:6d}  FID(same distribution)={fid(a, b):7.2f}   FID(shifted, true 10)={fid(a, b + shift):7.2f}')
