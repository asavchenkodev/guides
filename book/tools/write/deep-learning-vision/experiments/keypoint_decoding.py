"""Sub-pixel error of heatmap keypoint decoding (deep-learning-vision Section 10.5).
A keypoint at a random continuous position in a 256x192 input; the network's target heatmap at stride s is a Gaussian
(sigma 2 heatmap cells). We decode a slightly noisy copy (as a trained net would output) with argmax, the classic
quarter-cell shift towards the higher neighbour, and a second-order Taylor refinement on the log heatmap (DARK-style).
Errors are in input pixels."""
import numpy as np
rng = np.random.default_rng(0)
def run(stride, noise, n=4000, sigma=2.0):
    H, W = 256 // stride, 192 // stride
    yy, xx = np.mgrid[0:H, 0:W]
    e = {'argmax': [], 'quarter': [], 'taylor': []}
    for _ in range(n):
        p = rng.uniform([40, 40], [216, 152])          # (y, x) in input pixels
        c = (p - (stride - 1) / 2) / stride            # heatmap coords (cell centres)
        h = np.exp(-((yy - c[0]) ** 2 + (xx - c[1]) ** 2) / (2 * sigma ** 2))
        h = h + rng.normal(0, noise, h.shape)
        i, j = np.unravel_index(np.argmax(h), h.shape)
        dec = {'argmax': np.array([i, j], float)}
        q = np.array([i, j], float)
        if 0 < i < H - 1: q[0] += 0.25 * np.sign(h[i + 1, j] - h[i - 1, j])
        if 0 < j < W - 1: q[1] += 0.25 * np.sign(h[i, j + 1] - h[i, j - 1])
        dec['quarter'] = q
        L = np.log(np.maximum(h[i-1:i+2, j-1:j+2], 1e-10))
        dy = (L[2,1]-L[0,1])/2; dx = (L[1,2]-L[1,0])/2
        dyy = L[2,1]-2*L[1,1]+L[0,1]; dxx = L[1,2]-2*L[1,1]+L[1,0]
        dxy = (L[2,2]-L[2,0]-L[0,2]+L[0,0])/4
        Hm = np.array([[dyy, dxy], [dxy, dxx]])
        t = np.array([i, j], float)
        if np.linalg.det(Hm) > 0 and dyy < 0:
            off = -np.linalg.solve(Hm, [dy, dx])
            if np.all(np.abs(off) < 1): t += off
        dec['taylor'] = t
        for k, v in dec.items():
            e[k].append(np.linalg.norm(v * stride + (stride - 1) / 2 - p))
    return {k: (np.mean(v), np.percentile(v, 95)) for k, v in e.items()}
for stride in (4, 8):
    for noise in (0.0, 0.02):
        r = run(stride, noise)
        print(f'stride {stride} noise {noise}: ' + ', '.join(f'{k} mean {m:.2f} p95 {q:.2f}' for k, (m, q) in r.items()))
