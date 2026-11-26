"""Forward noising and DDIM reverse sampling with the *exact* denoiser of a small image dataset.

For a dataset of N images the best possible denoiser is the posterior mean
E[x0 | xt] = sum_i w_i x_i with w_i ~ exp(-|xt - sqrt(abar) x_i|^2 / (2 (1 - abar))).
No network is trained: this shows what a perfect denoiser does. Frames go to frames.json (PNG data URIs) for figs.py.
"""
import numpy as np, json, base64, io
from PIL import Image
rng = np.random.default_rng(7)
S = 40
yy, xx = np.mgrid[0:S, 0:S] / (S - 1)

def scene(r):
    skies = [(0.55, 0.78, 0.95), (0.98, 0.70, 0.45), (0.10, 0.14, 0.32)]
    grounds = [(0.30, 0.62, 0.30), (0.85, 0.78, 0.55), (0.25, 0.30, 0.35)]
    sky = np.array(skies[r.integers(3)]); gr = np.array(grounds[r.integers(3)])
    h = r.uniform(0.55, 0.8)
    img = np.where((yy < h)[..., None], sky, gr) * np.ones((S, S, 3))
    cx, cy, rad = r.uniform(0.15, 0.85), r.uniform(0.12, h - 0.15), r.uniform(0.07, 0.14)
    disc = np.array([(1.0, 0.92, 0.35), (0.95, 0.95, 0.95), (0.85, 0.25, 0.2)][r.integers(3)])
    m = (xx - cx) ** 2 + (yy - cy) ** 2 < rad ** 2
    img[m] = disc
    if r.random() < 0.6:                              # a house on the ground line
        hx = r.uniform(0.1, 0.75); w = r.uniform(0.12, 0.2)
        body = (xx > hx) & (xx < hx + w) & (yy > h - w * 0.8) & (yy < h + 0.02)
        img[body] = np.array([(0.75, 0.2, 0.15), (0.95, 0.95, 0.9), (0.4, 0.3, 0.6)][r.integers(3)])
    return img * 2 - 1

N = 2000
data = np.stack([scene(rng) for _ in range(N)]).reshape(N, -1)
T = 1000
betas = np.linspace(1e-4, 0.02, T); abar = np.cumprod(1 - betas)

def png(x):
    a = np.clip((x.reshape(S, S, 3) + 1) / 2, 0, 1)
    b = io.BytesIO(); Image.fromarray((a * 255).astype(np.uint8)).save(b, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

def denoise(xt, ab):
    d2 = ((xt[None, :] - np.sqrt(ab) * data) ** 2).sum(1)
    lw = -d2 / (2 * (1 - ab)); lw -= lw.max(); w = np.exp(lw); w /= w.sum()
    return w @ data, w

# DDIM, 50 steps, eta = 0
steps = np.linspace(T - 1, 0, 50).round().astype(int)
x = rng.standard_normal(S * S * 3)
frames = []; show = {999, 877, 754, 693, 632, 571, 510, 449, 326, 0}
for k, t in enumerate(steps):
    ab = abar[t]
    x0, w = denoise(x, ab)
    ess = 1 / (w ** 2).sum()
    top = np.sort(w)[::-1]
    if t in show or k in (0, 49):
        frames.append(dict(t=int(t), snr=float(ab / (1 - ab)), xt=png(x), x0=png(x0), ess=float(ess), top=float(top[0])))
        print(f't={t:4d} SNR={ab/(1-ab):.2e} effective #images averaged={ess:7.1f} top weight={top[0]:.3f}')
    eps = (x - np.sqrt(ab) * x0) / np.sqrt(1 - ab)
    if k + 1 < len(steps):
        abn = abar[steps[k + 1]]
        x = np.sqrt(abn) * x0 + np.sqrt(1 - abn) * eps
final = x0
dist = ((data - final) ** 2).sum(1)
print('final image = training image #', int(dist.argmin()), ' squared distance', float(dist.min()))
# forward-process frames of one training image at the same t values
x0 = data[3]; eps = rng.standard_normal(S * S * 3)
fwd = [dict(t=int(t), xt=png(np.sqrt(abar[t]) * x0 + np.sqrt(1 - abar[t]) * eps)) for t in (0, 100, 250, 500, 750, 999)]
json.dump(dict(rev=frames, fwd=fwd, x0=png(x0)), open('frames.json', 'w'))
print('steps listed:', steps[:12].tolist(), '...')
