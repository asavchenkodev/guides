"""Checks the numbers of the LaneFitter design card (ASPICE chapter, sections 6.2 and 7.3).

Fits y = c0 + c1 x + c2 x^2 + c3 x^3 to lane-marking points with a weighted least-squares fit and
3 Huber re-weighting rounds: once in float32 like the unit, once in float64 like the reference.
"""
import numpy as np

X_MAX, HUBER, ROUNDS, PIVOT_MIN = 50.0, 0.15, 3, 1e-4


def cholesky_solve(a, b):
    """Solve a*c = b; None if a pivot is too small (ILL_CONDITIONED)."""
    n = len(b)
    l = np.zeros_like(a)
    for i in range(n):
        for j in range(i + 1):
            s = a[i, j] - np.sum(l[i, :j] * l[j, :j], dtype=a.dtype)
            if i == j:
                if s < PIVOT_MIN * a[i, i]:
                    return None
                l[i, i] = np.sqrt(s)
            else:
                l[i, j] = s / l[j, j]
    y = np.zeros_like(b)
    for i in range(n):
        y[i] = (b[i] - np.sum(l[i, :i] * y[:i], dtype=a.dtype)) / l[i, i]
    c = np.zeros_like(b)
    for i in reversed(range(n)):
        c[i] = (y[i] - np.sum(l[i + 1:, i] * c[i + 1:], dtype=a.dtype)) / l[i, i]
    return c


def fit(x, y, conf, dtype, scale=X_MAX, rounds=ROUNDS):
    x, y, conf = (np.asarray(v, dtype) for v in (x, y, conf))
    if len(x) < 6 or x.max() - x.min() < 10:
        return 'TOO_FEW_POINTS', None
    m = np.stack([(x / dtype(scale)) ** k for k in range(4)], axis=1)
    w = conf.copy()
    for r in range(rounds + 1):
        c = cholesky_solve((m * w[:, None]).T @ m, (m * w[:, None]).T @ y)
        if c is None:
            return 'ILL_CONDITIONED', None
        res = np.abs(y - m @ c)
        w = conf * np.minimum(dtype(1), dtype(HUBER) / np.maximum(res, dtype(1e-6)))
    return 'OK', c


def value(c, x):
    return sum(float(ck) * (x / X_MAX) ** k for k, ck in enumerate(c))


def main():
    rng = np.random.default_rng(1)
    grid = np.linspace(5, X_MAX, 91)
    dev, outl = [], []
    for _ in range(500):
        curv = rng.uniform(-1 / 250, 1 / 250)
        truth = np.array([rng.uniform(-2, 2), rng.uniform(-.05, .05), curv / 2, rng.uniform(-1, 1) * 2e-5])
        x = np.sort(rng.uniform(5, X_MAX, 64))
        y = sum(t * x ** k for k, t in enumerate(truth)) + rng.normal(0, .05, 64)
        conf = rng.uniform(.5, 1, 64)
        s32, c32 = fit(x, y, conf, np.float32)
        s64, c64 = fit(x, y, conf, np.float64)
        assert s32 == s64 == 'OK'
        dev.append(np.abs(value(c32, grid) - value(c64, grid)).max())
        bad = rng.choice(64, 6, replace=False)
        y2 = y.copy()
        y2[bad] += 1.0
        plain = value(fit(x, y2, conf, np.float64, rounds=0)[1], grid)
        robust = value(fit(x, y2, conf, np.float64)[1], grid)
        clean = value(c64, grid)
        outl.append((np.abs(plain - clean).max(), np.abs(robust - clean).max()))
    outl = np.array(outl)
    print(f'float32 vs float64, 500 lanes, 5-50 m: max deviation {max(dev) * 1000:.3f} mm')
    print(f'10 % outliers shifted by 1 m, max deviation from the clean fit (median / 95th percentile / max):')
    for name, v in (('plain least squares', outl[:, 0]), ('with Huber weights', outl[:, 1])):
        print(f'  {name}: {np.median(v) * 100:.1f} / {np.percentile(v, 95) * 100:.1f} / {v.max() * 100:.1f} cm')
    print('5 points:', fit([5, 15, 25, 35, 45], [0] * 5, [1] * 5, np.float32)[0])
    print('64 points over 8 m:', fit(np.linspace(20, 28, 64), [0] * 64, [1] * 64, np.float32)[0])
    print('two clusters (10 m, 40 m):', fit([10] * 32 + [40] * 32, [0] * 32 + [1] * 32, [1] * 64, np.float32)[0])
    print(f'0.3 m at 0.8 m/s drift: {0.3 / 0.8 * 1000:.0f} ms; drift in 300 ms: {0.8 * 0.3:.2f} m')


if __name__ == '__main__':
    main()
