"""Toy sim-to-real experiment for Section 7.3: a renderer draws 16x16 grey patches (child silhouette vs. clutter),
a camera model adds gain, gamma, blur, shot and read noise. A logistic-regression detector is trained on
(a) clean fixed-camera synthetic data, (b) domain-randomized synthetic data, (c) a small real set, (d) (b)+(c),
and always tested on 'real' data whose camera and backgrounds differ from the clean simulator.
Run: python3 domain_randomization.py   (numpy only; seeded, prints the numbers quoted in the chapter)"""
import numpy as np

S = 16
yy, xx = np.mgrid[0:S, 0:S]


def scene(rng, n, child, clutter_lo, clutter_hi):
    """Linear radiance in [0,1]: background with random edges, optional child silhouette (body + head)."""
    img = np.full((n, S, S), 0.35) + rng.uniform(-0.1, 0.1, (n, 1, 1))
    for i in range(n):
        for _ in range(rng.integers(clutter_lo, clutter_hi + 1)):        # clutter: bars of random orientation
            c = rng.uniform(0.1, 0.9)
            if rng.random() < 0.5:
                r0 = rng.integers(0, S - 2); img[i, r0:r0 + rng.integers(1, 3), :] = c
            else:
                c0 = rng.integers(0, S - 2); img[i, :, c0:c0 + rng.integers(1, 3)] = c
        if child[i]:
            cx, w = rng.uniform(6, 10), rng.uniform(1.6, 2.6)
            val = rng.uniform(0.55, 0.95) if rng.random() < 0.7 else rng.uniform(0.05, 0.25)   # light or dark clothing
            body = (np.abs(xx - cx) < w / 2) & (yy > 6) & (yy < 15)
            head = (xx - cx) ** 2 + (yy - 4.5) ** 2 < 2.2
            img[i][body | head] = val
    return img


def camera(rng, img, gain, gamma, blur, full_well=600.0, read=4.0):
    """Exposure gain, Gaussian blur (optics), shot + read noise in electrons, gamma, 8-bit quantisation."""
    n = img.shape[0]
    out = np.empty_like(img)
    for i in range(n):
        x = img[i] * gain[i]
        if blur[i] > 0.05:
            k = np.exp(-0.5 * (np.arange(-3, 4) / blur[i]) ** 2); k /= k.sum()
            x = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 0, x)
            x = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, x)
        e = rng.poisson(np.clip(x, 0, 2) * full_well * read_scale[i]) + rng.normal(0, read, x.shape)
        x = np.clip(e / (full_well * read_scale[i]), 0, 1) ** (1 / gamma[i])
        out[i] = np.round(x * 255) / 255
    return out


def dataset(rng, n, domain):
    global read_scale
    child = rng.random(n) < 0.5
    if domain == 'sim_clean':
        img = scene(rng, n, child, 2, 4)
        g, gm, b, read_scale = np.ones(n), np.full(n, 2.2), np.zeros(n), np.full(n, 50.0)   # almost noiseless
    elif domain == 'sim_dr':                                    # randomize everything the real camera may do
        img = scene(rng, n, child, 1, 7)
        g, gm, b = rng.uniform(0.25, 1.6, n), rng.uniform(1.4, 2.8, n), rng.uniform(0, 1.6, n)
        read_scale = rng.uniform(0.05, 3.0, n)
    else:                                                       # 'real': darker, softer, noisier, busier backgrounds
        img = scene(rng, n, child, 3, 6)
        g, gm, b, read_scale = rng.uniform(0.4, 0.8, n), np.full(n, 1.8), rng.uniform(0.5, 1.0, n), np.full(n, 0.5)
    return features(camera(rng, img, g, gm, b)), child.astype(float)


def features(im):
    """HOG-like: absolute horizontal and vertical gradients pooled in 4x4 cells (polarity-free, like a real detector)."""
    gx = np.abs(np.diff(im, axis=2))[:, :-1, :]; gy = np.abs(np.diff(im, axis=1))[:, :, :-1]
    n = im.shape[0]; f = []
    for g in (gx, gy):
        g = g[:, :12, :12].reshape(n, 4, 3, 4, 3).sum((2, 4)).reshape(n, -1); f.append(g)
    return np.c_[f[0], f[1]]


def train(X, y, lam=1e-2, it=400, lr=0.5):
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = np.c_[(X - mu) / sd, np.ones(len(X))]
    w = np.zeros(Z.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-Z @ w))
        w -= lr * (Z.T @ (p - y) / len(y) + lam * np.r_[w[:-1], 0])
    return lambda Xt: (np.c_[(Xt - mu) / sd, np.ones(len(Xt))] @ w) > 0


rng = np.random.default_rng(2026)
Xr_test, yr_test = dataset(rng, 4000, 'real')
Xs, ys = dataset(rng, 6000, 'sim_clean')
Xd, yd = dataset(rng, 6000, 'sim_dr')
Xr, yr = dataset(rng, 300, 'real')
Xs_test, ys_test = dataset(rng, 2000, 'sim_clean')
XR, yR = dataset(rng, 6000, 'real')
acc = lambda f, X, y: (f(X) == (y > 0.5)).mean() * 100
for name, (X, y) in {'sim clean (6000)': (Xs, ys), 'sim randomized (6000)': (Xd, yd), 'real only (300)': (Xr, yr),
                     'sim randomized + real (6000+300)': (np.r_[Xd, Xr], np.r_[yd, yr]),
                     'real, ceiling (6000)': (XR, yR)}.items():
    f = train(X, y)
    print(f"train on {name:34s} test on sim clean {acc(f, Xs_test, ys_test):5.1f} %   test on real {acc(f, Xr_test, yr_test):5.1f} %")
for e in [10, 100, 1000, 10000]:
    print(f"camera noise model: {e:5d} e- signal, 4 e- read noise -> SNR {e / np.sqrt(e + 16):6.1f} ({20 * np.log10(e / np.sqrt(e + 16)):4.1f} dB)")
