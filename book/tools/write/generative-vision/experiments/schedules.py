"""Noise-schedule numbers quoted in Section 4.1 (DDPM linear, Stable Diffusion scaled-linear, cosine)."""
import numpy as np
T = 1000
def abar(betas): return np.cumprod(1 - betas)
lin = abar(np.linspace(1e-4, 0.02, T))                                   # Ho et al. 2020
sd = abar(np.linspace(0.00085 ** 0.5, 0.012 ** 0.5, T) ** 2)            # Stable Diffusion 1.x/2.x/XL "scaled_linear"
s = 0.008; f = lambda t: np.cos((t / T + s) / (1 + s) * np.pi / 2) ** 2  # Nichol & Dhariwal 2021
cos = np.array([f(t) / f(0) for t in range(1, T + 1)])
for name, a in [('linear', lin), ('sd-scaled-linear', sd), ('cosine', cos)]:
    row = ', '.join(f't={t}: abar={a[t-1]:.4g} sqrt={a[t-1]**.5:.3f} SNR={a[t-1]/(1-a[t-1]):.3g}' for t in (1, 250, 500, 750, 1000))
    print(name, '|', row)
    print('   t where SNR<1 first:', int(np.argmax(a / (1 - a) < 1)) + 1, ' t where SNR<0.01:', int(np.argmax(a / (1 - a) < 0.01)) + 1)
print('SD latent: 512x512x3 =', 512*512*3, ' 64x64x4 =', 64*64*4, ' ratio', 512*512*3/(64*64*4))
print('SDXL 1024: 128x128x4 =', 128*128*4, ' SD3/FLUX 16ch 128x128x16 =', 128*128*16, ' ratio', 1024*1024*3/(128*128*16))
