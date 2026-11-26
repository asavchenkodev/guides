"""Why the original GAN loss gives no signal when the two distributions do not overlap (Section 3.2).
Real data ~ N(0, s^2), generator ~ N(theta, s^2) with a narrow s. Compute the Jensen-Shannon divergence (what the
optimal discriminator makes the original GAN minimise) and the Wasserstein-1 distance (WGAN) as theta grows."""
import numpy as np, json
s = 0.05
x = np.linspace(-1, 3, 400001); dx = x[1] - x[0]
p = np.exp(-x**2 / (2*s*s)); p /= p.sum()*dx
def js(theta):
    q = np.exp(-(x-theta)**2 / (2*s*s)); q /= q.sum()*dx
    m = (p + q) / 2
    kl = lambda a, b: np.sum(np.where(a > 1e-300, a*np.log(np.maximum(a, 1e-300)/np.maximum(b, 1e-300)), 0))*dx
    return 0.5*kl(p, m) + 0.5*kl(q, m)
thetas = np.round(np.linspace(0, 1.0, 41), 3)
vals = [js(t) for t in thetas]
grad = np.gradient(vals, thetas)
for t, v, g in zip(thetas, vals, grad):
    if t in (0, 0.025, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0): print(f'theta={t:5.3f}  JS={v:.4f} (log2={np.log(2):.4f})  dJS/dtheta={g:.4f}  W1={t:.3f}')
json.dump(dict(theta=thetas.tolist(), js=[round(v, 5) for v in vals]), open('gan_divergence.json', 'w'))
