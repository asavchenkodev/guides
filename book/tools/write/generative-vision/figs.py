import json, math
from pathlib import Path
from svglib import Svg, C
HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments'
FIGS = {}
def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco

def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()

def img(s, x, y, w, h, uri):
    s.raw(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{uri}" style="image-rendering:pixelated"/>')
    s.rect(x, y, w, h, fill='none', stroke=C['line'], sw=0.6, rx=0)

def arrow(s, x1, y1, x2, y2, col='t', **kw):
    s.line(x1, y1, x2, y2, {'t': C['teal'], 'a': C['amber'], 'r': C['red'], 'k': C['ink'], 'm': C['muted'], 'g': C['green']}[col], 1.1, arrow=col, **kw)

# ---------------------------------------------------------------- 1. the map
@fig('family')
def _():
    s = Svg(600, 300, 'f11', 'Map of the model families in this chapter: four ways to generate images, three ways to connect images and text, and how they reuse each other')
    s.text(300, 14, 'Generating images: four ways to turn noise or tokens into pixels', size=7.4, weight=600)
    cols = [('VAE (Ch. 2)', ['encode to a small latent,', 'decode back; sample the', 'latent from a Gaussian'], 'one pass · blurry alone', 'work'),
            ('GAN (Ch. 3)', ['generator vs critic;', 'generator maps noise', 'to an image in one pass'], 'fast, sharp · unstable', 'wait'),
            ('Autoregressive', ['image as a sequence of', 'discrete tokens; predict', 'the next token'], 'one step per token', 'lock'),
            ('Diffusion / flow (Ch. 4)', ['learn to remove noise;', 'start from pure noise,', 'denoise in 20–50 steps'], 'best quality · many steps', 'run')]
    for i, (t, rows, foot, k) in enumerate(cols):
        x = 14 + i * 146
        s.box(x, 24, 136, 62, t, rows, kind=k, size=6.3)
        s.text(x + 68, 98, foot, size=6, fill=C['muted'], italic=True)
    s.line(10, 112, 590, 112, C['line'], 0.8, dash='3 3')
    s.text(300, 128, 'Connecting images and language: from matching to reading to acting', size=7.4, weight=600)
    rows2 = [('CLIP (Ch. 6)', ['image and text encoders', 'trained so that matching', 'pairs have close vectors'], 'run'),
             ('VLM (Ch. 7)', ['vision encoder → tokens', 'fed into an LLM that', 'answers in text'], 'work'),
             ('Open-vocabulary (Ch. 8)', ['detect / segment what a', 'text prompt names;', 'SAM: masks from clicks'], 'ok'),
             ('VLA (Ch. 10)', ['VLM whose output is', 'actions or a trajectory', 'instead of words'], 'bad')]
    for i, (t, rows, k) in enumerate(rows2):
        x = 14 + i * 146
        s.box(x, 138, 136, 62, t, rows, kind=k, size=6.3)
    # reuse arrows
    s.text(300, 222, 'They reuse each other’s parts', size=7, weight=600)
    links = [('VAE latent space', 'is where latent diffusion runs (SD, FLUX)'),
             ('CLIP / T5 text encoder', 'conditions the diffusion model on the prompt'),
             ('CLIP / SigLIP image encoder', 'is the eye of most VLMs and open-vocabulary detectors'),
             ('VLM backbone', 'becomes the policy of a VLA; diffusion / flow heads produce its actions'),
             ('GAN loss', 'sharpens the VAE decoder and distils diffusion into 1–4 steps')]
    for i, (a, b) in enumerate(links):
        y = 236 + i * 12.5
        s.text(150, y, a, size=6.3, anchor='end', weight=600, fill=C['teal_d'])
        s.line(155, y - 2.2, 175, y - 2.2, C['teal'], 0.9, arrow='t')
        s.text(180, y, b, size=6.3, anchor='start')
    return s.render()

# ---------------------------------------------------------------- 2. VAE
@fig('vae')
def _():
    s = Svg(600, 200, 'f21', 'Variational autoencoder: encoder outputs mean and spread, a latent is sampled with the reparameterisation trick, decoder reconstructs; loss is reconstruction plus KL')
    img_y = 50
    s.box(12, img_y, 60, 60, 'image x', ['64×64×3', '12 288 numbers'], kind='idle', size=6)
    arrow(s, 72, 80, 92, 80, 'k')
    s.box(92, 40, 92, 80, 'Encoder q(z|x)', ['conv / ViT layers', 'outputs μ(x) and', 'log σ²(x)'], kind='work', size=6.2)
    arrow(s, 184, 65, 214, 65, 'k'); arrow(s, 184, 95, 214, 95, 'k')
    s.box(214, 52, 34, 26, 'μ', [], kind='run', size=6.5); s.box(214, 82, 34, 26, 'σ', [], kind='run', size=6.5)
    s.box(262, 128, 64, 34, 'ε ~ N(0, I)', ['random, no gradient'], kind='wait', size=5.8)
    s.circle(294, 80, 14, fill=C['amber_bg'], stroke=C['amber'])
    s.text(294, 83, 'μ+σ·ε', size=6.2, weight=600)
    s.line(248, 65, 281, 75, C['ink'], 0.9, arrow='k'); s.line(248, 95, 281, 86, C['ink'], 0.9, arrow='k')
    s.line(294, 128, 294, 95, C['amber'], 0.9, arrow='a')
    arrow(s, 308, 80, 330, 80, 'k')
    s.box(330, 62, 46, 36, 'z', ['e.g. 32 dims'], kind='run', size=6)
    arrow(s, 376, 80, 396, 80, 'k')
    s.box(396, 40, 92, 80, 'Decoder p(x|z)', ['mirror of the', 'encoder; outputs', 'the image'], kind='work', size=6.2)
    arrow(s, 488, 80, 508, 80, 'k')
    s.box(508, img_y, 80, 60, 'reconstruction x̂', ['compare with x'], kind='idle', size=6)
    s.text(300, 16, 'Training: gradients flow through μ and σ because the randomness sits in ε (the reparameterisation trick)', size=6.6, weight=600)
    s.rect(60, 172, 480, 22, fill=C['grey_bg'], stroke=C['line'])
    s.text(300, 186, 'loss  =  reconstruction error ‖x − x̂‖²   +   β · KL( q(z|x) ‖ N(0, I) )      ← the KL keeps the latent space smooth and samplable', size=6.4)
    s.text(548, 140, 'Generation: drop the', size=5.9, fill=C['muted']); s.text(548, 149, 'encoder, draw z ~ N(0, I),', size=5.9, fill=C['muted']); s.text(548, 158, 'run the decoder', size=5.9, fill=C['muted'])
    return s.render()

@fig('average')
def _():
    s = Svg(600, 150, 'f22', 'Why a mean-squared-error model blurs: when two outcomes are equally likely, the prediction that minimises squared error is their average')
    def edge(x0, y0, pos, title, blur=False):
        s.text(x0 + 70, y0 - 6, title, size=6.6, weight=600)
        segs = [(0, 10, 0.0), (10, 18, 0.5), (18, 28, 1.0)] if blur else [(0, pos, 0.0), (pos, 28, 1.0)]
        for a, b, v in segs:
            g = int(30 + 200 * v)
            s.rect(x0 + a * 5, y0, (b - a) * 5, 40, fill=f'#{g:02x}{g:02x}{g:02x}', stroke='none', rx=0)
        s.rect(x0, y0, 140, 40, fill='none', stroke=C['line'], rx=0)
    edge(20, 40, 10, 'possible truth A (edge here)')
    edge(180, 40, 18, 'possible truth B (edge there)')
    edge(420, 40, 0, 'MSE-optimal prediction', blur=True)
    s.text(355, 64, '→', size=14, fill=C['muted'])
    s.text(300, 112, 'If the input does not decide between A and B, the prediction with the lowest average squared error is (A + B) / 2:', size=6.5)
    s.text(300, 124, 'a grey band that matches neither. Fine detail is exactly the part that is uncertain, so it gets averaged away.', size=6.5)
    s.text(300, 140, 'VAEs, one-step regression and a one-step diffusion sampler all blur for this reason; GANs and multi-step sampling commit to one answer.', size=6.3, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 3. GAN
@fig('gan')
def _():
    s = Svg(600, 170, 'f31', 'GAN training loop: generator turns noise into fake images, discriminator scores real and fake, each is updated against the other')
    s.box(14, 30, 70, 40, 'noise z', ['e.g. 512 numbers'], kind='wait', size=6)
    arrow(s, 84, 50, 110, 50, 'k')
    s.box(110, 22, 110, 56, 'Generator G', ['noise → image', 'goal: make D say', '“real”'], kind='run', size=6.3)
    arrow(s, 220, 50, 260, 70, 'k')
    s.text(240, 50, 'fake', size=6, fill=C['muted'])
    s.box(14, 104, 206, 40, 'real images from the dataset', [], kind='idle', size=6.5)
    arrow(s, 220, 124, 260, 98, 'k')
    s.box(260, 52, 120, 64, 'Discriminator D', ['image → P(real)', 'goal: tell real', 'from fake'], kind='wait', size=6.3)
    arrow(s, 380, 84, 410, 84, 'k')
    s.box(410, 44, 176, 80, 'Two losses, alternating updates', ['D: maximise log D(real) + log(1 − D(fake))', 'G (non-saturating): maximise log D(fake)', 'one D step, one G step, repeat', 'equilibrium: fakes indistinguishable'], kind='work', size=5.9, align='start')
    s.path('M 498 124 C 498 160, 165 160, 165 80', C['red'], 0.9, arrow='r', dash='3 2')
    s.text(330, 160, 'gradient of D’s verdict flows back into G: G never sees a real image, only D’s opinion', size=6.1, fill=C['red'])
    return s.render()

@fig('jsw')
def _():
    d = json.loads((EXP / 'gan_divergence.json').read_text())
    s = Svg(600, 200, 'f32', 'Jensen-Shannon divergence saturates at log 2 once real and generated distributions stop overlapping, while the Wasserstein distance keeps growing linearly')
    x0, y0, w, h = 60, 20, 300, 140
    s.rect(x0, y0, w, h, fill='#fbfcfd', stroke=C['line'], rx=0)
    X = lambda t: x0 + t * w; Yj = lambda v: y0 + h - v / 0.75 * h; Yw = lambda v: y0 + h - v / 1.0 * h * 0.92
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        s.line(X(t), y0 + h, X(t), y0 + h + 3, C['muted'], 0.6); s.text(X(t), y0 + h + 11, f'{t:g}', size=6, fill=C['muted'])
    s.text(x0 + w / 2, y0 + h + 22, 'distance θ between real and generated distribution (each has σ = 0.05)', size=6.2, fill=C['muted'])
    s.line(x0, Yj(math.log(2)), x0 + w, Yj(math.log(2)), C['red'], 0.6, dash='3 2')
    s.text(x0 - 4, Yj(math.log(2)) + 2, 'log 2', size=6, anchor='end', fill=C['red'])
    pts = ' '.join(f'{X(t):.1f},{Yj(v):.1f}' for t, v in zip(d['theta'], d['js']))
    s.raw(f'<polyline points="{pts}" fill="none" stroke="{C["red"]}" stroke-width="1.5"/>')
    s.line(X(0), Yw(0), X(1), Yw(1), C['teal'], 1.5)
    s.text(X(0.65), Yj(math.log(2)) + 14, 'JS divergence (original GAN)', size=6.4, fill=C['red'], weight=600)
    s.text(X(0.55), Yw(0.55) + 14, 'Wasserstein-1 (WGAN)', size=6.4, fill=C['teal_d'], weight=600, anchor='start')
    s.rect(X(0.3), y0, X(1) - X(0.3), h, fill=C['red'], stroke='none', rx=0, extra='fill-opacity="0.06"')
    s.text(X(0.65), y0 + h - 8, 'flat: gradient < 0.14 from θ = 0.3 on', size=6.1, fill=C['red'])
    s.lines(380, 40, ['Read it like this', '', 'Once the generator’s samples sit where', 'no real data is (θ ≳ 6σ), the JS curve is', 'flat: a perfect discriminator wins and', 'tells the generator nothing about which', 'way to move. Early in training on high-', 'dimensional images that is the normal', 'situation. The Wasserstein distance', 'still slopes, which is why WGAN-style', 'critics, gradient penalties and noise', 'tricks made GAN training reliable.'], size=6.3, anchor='start')
    return s.render()

# ---------------------------------------------------------------- 4. diffusion
FR = json.loads((EXP / 'frames.json').read_text())

@fig('forward')
def _():
    s = Svg(600, 128, 'f41', 'Forward diffusion process: the same training image with more and more Gaussian noise added, from t = 0 to t = 999 of a 1000-step linear schedule')
    ab = {0: 0.9999, 100: None, 250: 0.5241, 500: 0.07859, 750: 0.003351, 999: 4.036e-05}
    # recompute abar for labels
    import numpy as np
    a = np.cumprod(1 - np.linspace(1e-4, 0.02, 1000))
    for i, f in enumerate(FR['fwd']):
        x = 20 + i * 96
        img(s, x, 14, 72, 72, f['xt'])
        t = f['t']; v = a[t]
        s.text(x + 36, 98, f't = {t}', size=6.6, weight=600)
        s.text(x + 36, 108, f'√ᾱ = {math.sqrt(v):.3f}', size=6.1, fill=C['muted'])
        s.text(x + 36, 118, f'SNR = {v / (1 - v):.2g}', size=6.1, fill=C['muted'])
    return s.render()

@fig('schedules')
def _():
    import numpy as np
    T = 1000
    lin = np.cumprod(1 - np.linspace(1e-4, 0.02, T))
    sd = np.cumprod(1 - np.linspace(0.00085 ** 0.5, 0.012 ** 0.5, T) ** 2)
    f = lambda t: np.cos((t / T + 0.008) / 1.008 * np.pi / 2) ** 2
    cos = np.array([f(t) / f(0) for t in range(1, T + 1)])
    s = Svg(600, 190, 'f42', 'Log signal-to-noise ratio against step for three noise schedules: linear (DDPM), scaled linear (Stable Diffusion) and cosine')
    x0, y0, w, h = 60, 14, 330, 140
    s.rect(x0, y0, w, h, fill='#fbfcfd', stroke=C['line'], rx=0)
    lo, hi = -12, 10
    X = lambda t: x0 + t / T * w; Y = lambda v: y0 + h - (max(v, lo) - lo) / (hi - lo) * h
    for v in (-10, -5, 0, 5, 10):
        s.line(x0 - 3, Y(v), x0, Y(v), C['muted'], 0.6); s.text(x0 - 5, Y(v) + 2, f'{v}', size=6, anchor='end', fill=C['muted'])
    s.line(x0, Y(0), x0 + w, Y(0), C['line'], 0.6, dash='2 2')
    s.text(x0 + w - 4, Y(0) - 3, 'signal = noise', size=5.8, anchor='end', fill=C['muted'])
    for t in (0, 250, 500, 750, 1000):
        s.text(X(t), y0 + h + 10, str(t), size=6, fill=C['muted'])
    s.text(x0 + w / 2, y0 + h + 22, 'step t', size=6.2, fill=C['muted'])
    s.text(x0 - 30, y0 + h / 2, 'ln SNR', size=6.2, fill=C['muted'])
    for arr, col, name in ((lin, C['red'], 'linear (DDPM)'), (sd, C['amber'], 'scaled linear (Stable Diffusion 1–XL)'), (cos, C['teal'], 'cosine')):
        snr = np.log(arr / (1 - arr))
        pts = ' '.join(f'{X(t + 1):.1f},{Y(snr[t]):.1f}' for t in range(0, T, 10))
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.4"/>')
    ly = 30
    for col, name in ((C['red'], 'linear (DDPM)'), (C['amber'], 'scaled linear (SD 1.x–XL), ends at SNR 0.0047'), (C['teal'], 'cosine')):
        s.line(410, ly - 2, 428, ly - 2, col, 1.6); s.text(432, ly, name, size=6.3, anchor='start'); ly += 12
    s.lines(410, 78, ['Most of the picture is decided where', 'ln SNR is between about −8 and −2.', 'The linear schedule races through that', 'band; cosine spends more steps there.', 'Scaled linear never reaches zero signal:', '7 % of the image survives at t = 999, so', 'a model trained on it cannot make', 'very dark or very bright images unless', 'the schedule is fixed (zero terminal SNR).'], size=6.1, anchor='start')
    return s.render()

@fig('denoise')
def _():
    keep = [999, 754, 632, 571, 510, 449, 326, 0]
    fr = [f for f in FR['rev'] if f['t'] in keep]
    s = Svg(600, 196, 'f43', 'Reverse diffusion with the exact denoiser of a 2000-image dataset: the noisy sample and the denoiser’s prediction of the clean image at eight points of a 50-step DDIM run', svg_id='dn-svg')
    s.raw('<style>#dn-svg [data-step]:not(.on){opacity:0}</style>')
    s.text(90, 14, 'noisy sample xₜ', size=6.8, weight=600); s.text(230, 14, 'prediction of x₀ = E[x₀ | xₜ]', size=6.8, weight=600)
    s.text(465, 14, 'how many training images still fit', size=6.8, weight=600)
    for i, f in enumerate(fr):
        s.g(step=str(i + 1))
        img(s, 30, 22, 120, 120, f['xt']); img(s, 170, 22, 120, 120, f['x0'])
        ess = f['ess']; frac = math.log10(max(ess, 1)) / math.log10(2000)
        s.rect(330, 60, 260 * frac + 1, 18, fill=C['teal'], stroke='none', rx=0, extra='fill-opacity="0.75"')
        s.text(330, 94, f'effective number of images averaged: {ess:,.1f}', size=6.6, anchor='start', weight=600)
        s.text(330, 106, f'largest single weight: {f["top"]:.3f}', size=6.3, anchor='start', fill=C['muted'])
        s.text(330, 50, f't = {f["t"]}   ·   SNR = {f["snr"]:.2g}', size=7, anchor='start', weight=600, fill=C['teal_d'])
        s.end()
    s.rect(330, 60, 260, 18, fill='none', stroke=C['line'], rx=0)
    s.text(330, 122, '1', size=5.8, fill=C['muted']); s.text(590, 122, '2000 (log scale)', size=5.8, anchor='end', fill=C['muted'])
    # strip of all predictions
    s.text(300, 158, 'all eight predictions of x₀, left to right: from the dataset average to one committed image', size=6.2, fill=C['muted'])
    for i, f in enumerate(fr):
        img(s, 120 + i * 46, 162, 30, 30, f['x0'])
    return s.render()

FIGS['dg-plot'] = dyn(600, 250, 'f44', 'Two-dimensional toy diffusion model: samples drawn with a chosen sampler, number of steps and guidance scale, compared with the data distribution', 'dg-dyn')

@fig('ldm')
def _():
    s = Svg(600, 230, 'f45', 'Latent diffusion pipeline: text encoder, denoiser loop in the VAE latent space, VAE decoder; with sizes for Stable Diffusion 1.5')
    s.box(12, 20, 120, 46, 'prompt', ['“a red fox in snow,', 'golden hour”'], kind='idle', size=6.2)
    arrow(s, 132, 43, 156, 43, 'k')
    s.box(156, 20, 120, 46, 'Text encoder', ['CLIP ViT-L/14 (SD 1.5)', '77 tokens × 768'], kind='lock', size=6.2)
    s.path('M 276 43 C 330 43, 330 100, 330 112', C['violet'], 1.1, arrow='m')
    s.text(338, 70, 'cross-attention', size=6, anchor='start', fill=C['violet'])
    s.text(338, 79, 'in every block', size=6, anchor='start', fill=C['violet'])
    s.box(12, 112, 92, 46, 'noise', ['64 × 64 × 4', '(not 512×512×3)'], kind='wait', size=6.2)
    arrow(s, 104, 135, 128, 135, 'k')
    s.rect(128, 100, 300, 72, fill=C['teal_bg'], stroke=C['teal'], rx=6)
    s.box(240, 112, 120, 46, 'Denoiser', ['U-Net (SD 1.5: 860 M)', 'or DiT (SD3, FLUX)'], kind='run', size=6.2)
    s.text(184, 128, 'repeat 20–50×:', size=6.2, weight=600, fill=C['teal_d']); s.text(184, 138, 'predict noise,', size=6, fill=C['teal_d']); s.text(184, 147, 'step the sampler', size=6, fill=C['teal_d'])
    s.box(366, 112, 56, 46, 'CFG', ['2 passes:', 'with and', 'without text'], kind='lock', size=5.8)
    arrow(s, 428, 135, 452, 135, 'k')
    s.box(452, 112, 136, 46, 'VAE decoder', ['64×64×4 → 512×512×3', 'one pass, adds texture'], kind='work', size=6.2)
    s.text(300, 190, 'The VAE (trained once, separately) compresses 786 432 pixel values to 16 384 latent values: 48× less work per step.', size=6.4)
    s.text(300, 202, 'The denoiser never sees pixels; the decoder turns its latent into the image only once, at the end.', size=6.4)
    s.text(300, 218, 'Image-to-image and inpainting add a VAE encoder at the start (Chapter 5).', size=6.2, fill=C['muted'])
    return s.render()

@fig('paths')
def _():
    s = Svg(600, 170, 'f46', 'Diffusion versus flow matching: both move from noise to data; flow matching trains on straight-line interpolations and predicts a velocity')
    def panel(x0, title, curved):
        s.text(x0 + 135, 14, title, size=6.9, weight=600)
        s.rect(x0, 22, 270, 112, fill='#fbfcfd', stroke=C['line'], rx=4)
        s.circle(x0 + 30, 78, 16, fill=C['amber_bg'], stroke=C['amber']); s.text(x0 + 30, 108, 'noise', size=6, fill=C['amber_d'])
        s.circle(x0 + 240, 50, 9, fill=C['teal_bg'], stroke=C['teal']); s.circle(x0 + 236, 104, 9, fill=C['teal_bg'], stroke=C['teal'])
        s.text(x0 + 238, 127, 'data modes', size=6, fill=C['teal_d'])
        if curved:
            for (a, b, c) in (((x0 + 34, 70), (x0 + 120, 20), (x0 + 236, 50)), ((x0 + 36, 84), (x0 + 120, 140), (x0 + 232, 104))):
                s.path(f'M {a[0]} {a[1]} Q {b[0]} {b[1]} {c[0]} {c[1]}', C['ink'], 1.1, arrow='k')
        else:
            s.line(x0 + 36, 72, x0 + 230, 52, C['ink'], 1.1, arrow='k'); s.line(x0 + 38, 84, x0 + 226, 102, C['ink'], 1.1, arrow='k')
    panel(14, 'Diffusion (variance preserving)', True)
    panel(316, 'Flow matching / rectified flow', False)
    s.text(149, 148, 'xₜ = √ᾱₜ·x₀ + √(1−ᾱₜ)·ε ;  network predicts ε (or v)', size=6.3, mono=True)
    s.text(451, 148, 'xₜ = (1−t)·x₀ + t·ε ;  network predicts v = ε − x₀', size=6.3, mono=True)
    s.text(300, 164, 'Same idea, different path: straighter paths need fewer solver steps. Real sampling paths still bend, because the network predicts an average velocity.', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 5. editing
@fig('edit-img2img')
def _():
    s = Svg(600, 150, 'f51a', 'Image-to-image: encode the input, add noise up to the strength level, then denoise with the new prompt')
    s.box(12, 40, 90, 44, 'input photo', ['your sketch / photo'], kind='idle', size=6)
    arrow(s, 102, 62, 124, 62, 'k')
    s.box(124, 40, 80, 44, 'VAE encode', ['→ latent z₀'], kind='work', size=6)
    arrow(s, 204, 62, 226, 62, 'k')
    s.box(226, 40, 120, 44, 'add noise to level s', ['strength 0.6 of 50 steps', '→ start at step 30'], kind='wait', size=6)
    arrow(s, 346, 62, 368, 62, 'k')
    s.box(368, 40, 110, 44, 'denoise 30 steps', ['with the new prompt'], kind='run', size=6)
    arrow(s, 478, 62, 500, 62, 'k')
    s.box(500, 40, 88, 44, 'VAE decode', ['edited image'], kind='work', size=6)
    s.text(300, 108, 'Strength is a dial between “keep the input” and “ignore it”: low strength keeps layout and colours (only detail changes),', size=6.4)
    s.text(300, 120, 'high strength keeps only the coarse layout that survives the noise. That follows from Figure 4.3: noise erases detail first, layout last.', size=6.4)
    return s.render()

@fig('edit-inpaint')
def _():
    s = Svg(600, 150, 'f51b', 'Inpainting: at every step the known region is replaced by the noised original, only the masked region is generated; dedicated inpainting models also receive the mask and masked image as input')
    s.box(12, 30, 100, 54, 'image + mask', ['white = regenerate', 'black = keep'], kind='idle', size=6)
    arrow(s, 112, 57, 136, 57, 'k')
    s.rect(136, 22, 320, 72, fill=C['teal_bg'], stroke=C['teal'], rx=6)
    s.text(296, 34, 'each denoising step', size=6.4, weight=600, fill=C['teal_d'])
    s.box(146, 42, 140, 44, 'denoise whole latent', ['prediction for every pixel'], kind='run', size=6)
    arrow(s, 286, 64, 306, 64, 'k')
    s.box(306, 42, 142, 44, 'paste back known part', ['original, noised to the', 'current level, outside mask'], kind='work', size=5.9)
    arrow(s, 456, 57, 480, 57, 'k')
    s.box(480, 30, 108, 54, 'result', ['new content blends', 'with kept pixels'], kind='ok', size=6)
    s.text(300, 112, 'The paste-back trick works with any model but can leave seams, because the model never knew which pixels were fixed.', size=6.4)
    s.text(300, 124, 'Inpainting models fix that by taking 9 input channels in SD (4 noisy latent + 4 masked-image latent + 1 mask) and are trained on random masks.', size=6.4)
    return s.render()

@fig('edit-controlnet')
def _():
    s = Svg(600, 170, 'f51c', 'ControlNet: a trainable copy of the denoiser encoder reads a control image (edges, depth, pose) and adds its features through zero-initialised convolutions to the frozen model')
    s.box(20, 20, 130, 44, 'control image', ['edges / depth / pose /', 'segmentation map'], kind='wait', size=6)
    arrow(s, 150, 42, 176, 42, 'a')
    s.box(176, 20, 150, 44, 'trainable copy of encoder', ['initialised from the frozen one'], kind='wait', size=6)
    arrow(s, 326, 42, 352, 42, 'a')
    s.box(352, 24, 92, 36, 'zero conv', ['starts at 0 output'], kind='bad', size=6)
    s.path('M 444 42 C 470 42, 470 100, 470 108', C['amber'], 1.1, arrow='a')
    s.box(20, 108, 130, 44, 'noisy latent + prompt', [], kind='idle', size=6.2)
    arrow(s, 150, 130, 176, 130, 'k')
    s.box(176, 108, 268, 44, 'frozen denoiser (U-Net / DiT)', ['original weights untouched'], kind='run', size=6.2)
    s.circle(470, 130, 9, fill=C['amber_bg'], stroke=C['amber']); s.text(470, 133, '+', size=9, weight=700, fill=C['amber_d'])
    arrow(s, 479, 130, 504, 130, 'k')
    s.box(504, 108, 84, 44, 'noise prediction', ['follows the', 'control image'], kind='ok', size=5.9)
    s.text(300, 166, 'Zero convolutions mean step 0 of training changes nothing, so the base model’s quality survives while the copy learns to steer it.', size=6.3)
    return s.render()

@fig('lora')
def _():
    s = Svg(600, 150, 'f52', 'LoRA: the frozen weight matrix W plus a trainable low-rank product B times A, with parameter counts for a 768 by 768 projection at rank 8')
    s.rect(30, 30, 90, 90, fill=C['grey_bg'], stroke=C['ink'], rx=0)
    s.text(75, 72, 'W', size=12, weight=700); s.text(75, 86, '768 × 768', size=6.2, fill=C['muted']); s.text(75, 134, 'frozen: 589 824', size=6.3)
    s.text(140, 80, '+', size=14, weight=700)
    s.rect(160, 30, 10, 90, fill=C['teal_bg'], stroke=C['teal'], rx=0); s.text(165, 134, 'B', size=8, weight=700, fill=C['teal_d'])
    s.text(178, 80, '×', size=11)
    s.rect(188, 70, 90, 10, fill=C['teal_bg'], stroke=C['teal'], rx=0); s.text(233, 96, 'A', size=8, weight=700, fill=C['teal_d'])
    s.text(219, 134, 'trainable: 768·8 + 8·768 = 12 288 (2.1 %)', size=6.3, fill=C['teal_d'], anchor='start')
    s.lines(330, 36, ['h = W x + (α / r) · B A x', '', 'B starts at zero, so training starts from', 'the base model exactly. Rank r = 4–64 is', 'typical for image styles and subjects;', 'a whole SD 1.5 LoRA is a few MB to ~100 MB', 'against 2 GB for the model in fp16.', 'Several LoRAs can be mixed with weights,', 'or merged into W for zero extra latency.'], size=6.4, anchor='start')
    return s.render()

# ---------------------------------------------------------------- 6. CLIP
@fig('clip-matrix')
def _():
    s = Svg(600, 250, 'f61', 'CLIP training: a batch of N image-text pairs, two encoders, an N by N cosine-similarity matrix; the loss pushes the diagonal up and everything else down, along rows and along columns')
    caps = ['“a dog on a beach”', '“invoice, page 2”', '“red car at night”', '“bowl of ramen”', '“chess board”']
    for i, c in enumerate(caps):
        s.text(118, 82 + i * 30, c, size=6.2, anchor='end')
        s.box(126, 68 + i * 30, 26, 22, f'T{i + 1}', [], kind='lock', size=6)
    s.box(10, 30, 142, 26, 'text encoder (transformer)', [], kind='lock', size=6.3)
    for j in range(5):
        x = 190 + j * 34
        s.rect(x, 10, 26, 22, fill=C['amber_bg'], stroke=C['amber'], rx=2); s.text(x + 13, 24, f'I{j + 1}', size=6, weight=600)
    s.text(275, 46, 'image encoder (ViT / ResNet) → I₁…I₅', size=6.2, fill=C['amber_d'])
    import random
    rnd = random.Random(3)
    for i in range(5):
        for j in range(5):
            x, y = 188 + j * 34, 66 + i * 30
            v = 0.31 + rnd.uniform(-0.015, 0.015) if i == j else 0.12 + rnd.uniform(-0.06, 0.06)
            s.rect(x, y, 30, 26, fill=C['teal'] if i == j else C['grey_bg'], stroke=C['line'], rx=1, extra='fill-opacity="0.85"' if i == j else '')
            s.text(x + 15, y + 16, f'{v:.2f}', size=6.2, fill='#ffffff' if i == j else C['muted'], mono=True)
    s.text(273, 230, 'cosine similarity Tᵢ · Iⱼ (unit vectors)', size=6.2, fill=C['muted'])
    s.lines(380, 66, ['For each row: softmax over the 5 images,', 'cross-entropy with the matching one.', 'For each column: softmax over the 5', 'captions. Loss = average of both.', '', 'Logits are cosine / τ with a learned', 'temperature τ (starts at 0.07, capped at', '1/100): the raw cosines differ by only', '~0.1–0.2, the division turns that into', 'confident probabilities.', '', 'Real batch: N = 32 768, so each image', 'competes with 32 767 wrong captions.'], size=6.3, anchor='start')
    return s.render()

@fig('clip-zero')
def _():
    s = Svg(600, 210, 'f62a', 'Zero-shot classification with CLIP: class names become prompt embeddings; the image is assigned to the prompt with the highest cosine similarity')
    cx, cy, R = 120, 110, 85
    s.circle(cx, cy, R, fill='#fbfcfd', stroke=C['line'])
    import math as m
    prompts = [('“a photo of a dog”', 62, C['violet']), ('“a photo of a cat”', 85, C['violet']), ('“a photo of a fox”', 110, C['violet'])]
    img_a = 72
    for lab, ang, col in prompts:
        a = m.radians(ang); x, y = cx + R * m.cos(a), cy - R * m.sin(a)
        s.line(cx, cy, x, y, col, 1.1, arrow='m')
        s.text(x + (6 if ang < 90 else -6), y - 4, lab, size=6.1, anchor='start' if ang < 90 else 'end', fill=col)
    a = m.radians(img_a); s.line(cx, cy, cx + R * 0.95 * m.cos(a), cy - R * 0.95 * m.sin(a), C['amber'], 1.6, arrow='a')
    s.text(cx + 52, cy - 30, 'image', size=6.4, fill=C['amber_d'], weight=600)
    s.text(cx, cy + R + 14, 'unit sphere (drawn in 2D; really 512–1024 dims)', size=6, fill=C['muted'])
    rows = [['prompt', 'cosine', 'cos / 0.01', 'softmax'], ['dog', '0.312', '31.2', '0.73'], ['cat', '0.301', '30.1', '0.24'], ['fox', '0.279', '27.9', '0.03']]
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            s.text(270 + j * 72, 40 + i * 16, c, size=6.6, weight=600 if i == 0 else 400, mono=i > 0)
    s.line(240, 44, 560, 44, C['line'], 0.6)
    s.lines(240, 118, ['1. Turn each class name into a sentence (“a photo of a {}”) and', '    embed it with the text encoder. These vectors are the classifier.', '2. Embed the image; take cosine with every class vector.', '3. Divide by the temperature, softmax. No training images needed.', '', 'In the paper the template alone added 1.3 points on ImageNet; averaging', '80 templates (“a blurry photo of a {}” …) added another 3.5.'], size=6.3, anchor='start')
    return s.render()

@fig('clip-gap')
def _():
    s = Svg(600, 210, 'f62b', 'Two known properties of the CLIP space: images and texts occupy separate cones (modality gap), and word order is weakly encoded (bag-of-words behaviour)')
    s.text(150, 16, 'Modality gap', size=7, weight=600)
    s.circle(150, 95, 62, fill='#fbfcfd', stroke=C['line'])
    import random
    r = random.Random(5)
    for _ in range(26):
        a = math.radians(r.uniform(28, 58)); rr = 62
        s.circle(150 + rr * math.cos(a), 95 - rr * math.sin(a), 2.4, fill=C['amber'], stroke='none')
        a = math.radians(r.uniform(108, 140))
        s.circle(150 + rr * math.cos(a), 95 - rr * math.sin(a), 2.4, fill=C['violet'], stroke='none')
    s.text(205, 40, 'images', size=6.4, fill=C['amber_d'], anchor='start'); s.text(95, 40, 'texts', size=6.4, fill=C['violet'], anchor='end')
    s.lines(150, 172, ['Matching pairs are closer than non-matching', 'ones, but every image is closer to every other', 'image than to any text. Cosine 0.3 is a good', 'match; do not expect 0.9.'], size=6.1)
    s.text(450, 16, 'Weak composition', size=7, weight=600)
    rows = [('“a red cube on a blue sphere”', 'image A', '0.29'), ('“a blue cube on a red sphere”', 'image A', '0.28'), ('“a horse riding an astronaut”', 'astronaut on horse', 'high')]
    for i, (t, im, v) in enumerate(rows):
        y = 44 + i * 30
        s.box(330, y, 160, 22, t, [], kind='lock', size=6)
        s.line(490, y + 11, 512, y + 11, C['muted'], 0.8)
        s.box(512, y, 76, 22, im, [], kind='wait', size=5.8)
    s.lines(460, 146, ['Contrastive training rewards finding the right', 'caption among random ones, and random captions', 'rarely differ only in word order. So the text', 'embedding behaves much like a bag of words:', 'counting, negation (“no dog”) and spatial', 'relations are weak. Scores here are illustrative.'], size=6.1)
    return s.render()

# ---------------------------------------------------------------- 7. VLM
@fig('vlm-adapter')
def _():
    s = Svg(600, 220, 'f71a', 'VLM in the adapter style (LLaVA, Qwen-VL, InternVL): vision encoder, projector, visual tokens placed in the LLM input next to the text tokens')
    s.box(12, 26, 82, 60, 'image', ['screenshot,', 'page or photo'], kind='idle', size=6.2)
    arrow(s, 94, 56, 114, 56, 'k')
    s.box(114, 20, 108, 72, 'Vision encoder', ['ViT (CLIP / SigLIP)', '14×14 px patches', '→ one vector each', 'often frozen at first'], kind='wait', size=6)
    arrow(s, 222, 56, 242, 56, 'k')
    s.box(242, 20, 100, 72, 'Projector', ['2-layer MLP; often', 'merges 2×2 patches', '(pixel shuffle) to', 'cut tokens by 4×'], kind='lock', size=6)
    s.path('M 342 56 C 380 56, 380 132, 300 132', C['violet'], 1.1, arrow='m')
    s.text(392, 92, 'visual tokens: same width', size=6, anchor='start', fill=C['violet'])
    s.text(392, 101, 'as word embeddings', size=6, anchor='start', fill=C['violet'])
    toks = [('<img>', 'idle'), ('v₁', 'lock'), ('v₂', 'lock'), ('…', 'lock'), ('v₁₂₈₀', 'lock'), ('</img>', 'idle'), ('What', 'work'), ('is', 'work'), ('the', 'work'), ('total', 'work'), ('?', 'work')]
    x = 20
    for t, k in toks:
        w = 40 if len(t) > 3 else 28
        s.box(x, 124, w, 18, t, [], kind=k, size=5.8); x += w + 4
    s.rect(14, 152, 480, 30, fill=C['navy_bg'], stroke=C['ink'], rx=4)
    s.text(254, 171, 'LLM decoder (7–72 B parameters): attends over visual and text tokens together, generates the answer', size=6.5, weight=600)
    arrow(s, 494, 167, 512, 167, 'k')
    s.box(512, 150, 76, 34, '“€1 284.50”', ['+ optional box'], kind='ok', size=6)
    s.text(300, 204, 'Training (brief): 1) align the projector on captioned images, 2) instruction-tune everything on QA, documents, charts, grounding,', size=6.2, fill=C['muted'])
    s.text(300, 214, '3) preference tuning against hallucination. LLM internals and the training stages themselves: Generative AI chapter 2–3.', size=6.2, fill=C['muted'])
    return s.render()

@fig('vlm-xattn')
def _():
    s = Svg(600, 220, 'f71b', 'VLM in the cross-attention style (Flamingo, Llama 3.2 Vision): the LLM reads image features through extra cross-attention layers instead of image tokens in its input')
    s.box(12, 26, 82, 60, 'image', [], kind='idle', size=6.2)
    arrow(s, 94, 56, 114, 56, 'k')
    s.box(114, 20, 108, 72, 'Vision encoder', ['+ resampler: a fixed', 'number of learned', 'queries (e.g. 64)'], kind='wait', size=6)
    s.rect(270, 14, 300, 160, fill=C['navy_bg'], stroke=C['ink'], rx=6)
    s.text(420, 28, 'LLM (frozen or partly trained)', size=6.6, weight=600)
    for i, (t, k) in enumerate([('self-attention block', 'work'), ('cross-attention to image (new, gated)', 'lock'), ('self-attention block', 'work'), ('cross-attention to image (new, gated)', 'lock'), ('…', 'idle')]):
        s.box(290, 36 + i * 26, 260, 20, t, [], kind=k, size=6)
    s.path('M 222 56 C 250 56, 250 72, 290 72', C['violet'], 1.1, arrow='m')
    s.path('M 222 66 C 250 66, 250 124, 290 124', C['violet'], 1.1, arrow='m')
    s.text(420, 188, 'text tokens only in the LLM input; image features enter as keys and values', size=6.2)
    s.text(300, 206, 'Cheaper context (image tokens do not take sequence positions) and the text LLM can stay unchanged;', size=6.2, fill=C['muted'])
    s.text(300, 216, 'the adapter style won most open models because it is simpler and fine detail reaches every layer.', size=6.2, fill=C['muted'])
    return s.render()

FIGS['vt-plot'] = dyn(600, 250, 'f72', 'The image as the VLM sees it after resizing or tiling, with its token grid, and one line of text drawn to scale against two visual-token cells', 'vt-dyn')

@fig('grounding')
def _():
    s = Svg(600, 198, 'f73', 'Grounding: the VLM writes coordinates as text tokens; the application parses them back into a box on the image')
    s.rect(52, 12, 120, 170, fill='#ffffff', stroke=C['ink'], rx=8)
    s.text(112, 28, 'Settings', size=6.6, weight=600)
    for i, t in enumerate(['Wi-Fi', 'Bluetooth', 'Battery', 'Privacy', 'Display']):
        s.rect(58, 40 + i * 28, 108, 22, fill='#fbfcfd', stroke=C['line'], rx=3); s.text(64, 54 + i * 28, t, size=6.2, anchor='start')
    s.rect(136, 73, 26, 12, fill=C['teal_bg'], stroke=C['teal'], rx=6)
    s.rect(132, 66, 36, 26, fill='none', stroke=C['red'], sw=1.4, rx=2)
    s.text(112, 190, 'phone screenshot, 1179 × 2556 px', size=5.8, fill=C['muted'])
    s.box(236, 20, 350, 30, 'prompt', ['Where is the switch that turns Bluetooth off? Answer with a box.'], kind='work', size=6.1)
    s.box(236, 62, 350, 40, 'model output (plain text tokens)', ['The Bluetooth toggle is at <box>(667,318),(967,471)</box>'], kind='ok', size=6.1)
    s.lines(236, 120, ['Coordinates are normalised to 0–1000 (Qwen2-VL; others use 0–1 or', 'absolute pixels). Each number is ordinary text, so a VLM learns', 'boxes, points and polygons with the same next-token loss as words.', 'Box centre: x = 817/1000 × 1179 ≈ 963 px, y = 395/1000 × 2556 ≈ 1009 px.', 'GUI agents click the box centre; document VLMs cite the region', 'that holds the value, which makes answers checkable.'], size=6.2, anchor='start')
    return s.render()

# ---------------------------------------------------------------- 8. open vocabulary
@fig('ovd')
def _():
    s = Svg(600, 210, 'f81', 'Open-vocabulary detection: region embeddings are compared with text embeddings of the prompt words, so the text encoder supplies the classifier weights')
    s.box(12, 20, 100, 56, 'image', [], kind='idle', size=6.4)
    arrow(s, 112, 48, 134, 48, 'k')
    s.box(134, 20, 120, 56, 'image backbone', ['+ detection head:', 'boxes and one', 'embedding per box'], kind='wait', size=6)
    s.box(12, 112, 100, 56, 'prompt', ['“e-scooter . cargo', 'bike . traffic cone”'], kind='idle', size=6)
    arrow(s, 112, 140, 134, 140, 'k')
    s.box(134, 112, 120, 56, 'text encoder', ['one embedding', 'per phrase'], kind='lock', size=6)
    s.path('M 254 56 C 270 56, 270 92, 282 92', C['muted'], 0.9); s.path('M 254 132 C 270 132, 270 100, 282 100', C['muted'], 0.9)
    s.text(268, 96, '⇄', size=9, fill=C['violet'])
    s.text(268, 108, 'fusion', size=5.6, fill=C['violet'])
    s.text(268, 116, '(G-DINO)', size=5.6, fill=C['violet'])
    for i in range(4):
        for j in range(3):
            v = [[0.82, 0.05, 0.03], [0.06, 0.71, 0.02], [0.04, 0.03, 0.12], [0.02, 0.10, 0.88]][i][j]
            x, y = 318 + j * 42, 54 + i * 24
            s.rect(x, y, 40, 22, fill=C['teal'] if v > 0.3 else C['grey_bg'], stroke=C['line'], rx=1, extra=f'fill-opacity="{0.25 + 0.7 * v:.2f}"' if v > 0.3 else '')
            s.text(x + 20, y + 14, f'{v:.2f}', size=6.2, mono=True, fill='#ffffff' if v > 0.5 else C['ink'])
    for j, t in enumerate(['scooter', 'cargo bike', 'cone']):
        s.text(338 + j * 42, 48, t, size=5.8)
    for i in range(4):
        s.text(314, 68 + i * 24, f'box {i + 1}', size=5.8, anchor='end')
    s.text(381, 160, 'score = σ(region · text)', size=6.2, mono=True)
    s.lines(456, 60, ['Change the prompt and you change', 'the classes, with no retraining.', '', 'Box 3 matches nothing above the', 'threshold: in a closed-set detector it', 'would be forced into some class or', 'into background.', '', 'Scores are not comparable across', 'phrases: each word needs its own', 'threshold (Section 8.4).'], size=6.2, anchor='start')
    s.text(300, 194, 'OWL-ViT/OWLv2 put the matching on top of a CLIP-style ViT; GLIP and Grounding DINO also fuse text and image features early, which helps', size=6, fill=C['muted'])
    s.text(300, 204, 'with phrases like “the man holding the umbrella”. Illustrative scores.', size=6, fill=C['muted'])
    return s.render()

@fig('sam')
def _():
    s = Svg(600, 200, 'f82', 'SAM: a heavy image encoder runs once per image; a light prompt encoder and mask decoder turn each click or box into three candidate masks with predicted quality')
    s.box(12, 30, 80, 60, 'image', ['1024 × 1024'], kind='idle', size=6.2)
    arrow(s, 92, 60, 112, 60, 'k')
    s.box(112, 22, 140, 76, 'Image encoder', ['ViT-H (MAE pre-trained)', '632 M parameters', 'once per image', '→ 64×64×256 embedding'], kind='wait', size=6)
    s.box(112, 120, 140, 50, 'Prompt encoder', ['points, boxes, rough', 'masks (text in SAM 3)'], kind='lock', size=6)
    s.path('M 252 60 C 280 60, 280 90, 300 90', C['ink'], 1.0, arrow='k'); s.path('M 252 145 C 280 145, 280 110, 300 110', C['ink'], 1.0, arrow='k')
    s.box(300, 70, 120, 60, 'Mask decoder', ['2 transformer layers', '~4 M parameters', 'milliseconds per prompt'], kind='run', size=6)
    for i, (t, q) in enumerate([('whole person', '0.93'), ('jacket', '0.88'), ('logo on jacket', '0.71')]):
        y = 34 + i * 46
        s.path(f'M 420 100 C 440 100, 440 {y + 16}, 452 {y + 16}', C['muted'], 0.8, arrow='m')
        s.box(452, y, 136, 32, f'mask {i + 1}: {t}', [f'predicted IoU {q}'], kind='ok', size=5.9)
    s.text(300, 186, 'One click on a jacket is ambiguous (person, jacket, logo?), so SAM returns three masks and a quality score for each, instead of a blurry average of them.', size=6.2)
    return s.render()

# ---------------------------------------------------------------- 9. auto-labelling, synthetic data
@fig('autolabel')
def _():
    s = Svg(600, 215, 'f91', 'Auto-labelling pipeline for a new object class: prompt an open-vocabulary detector, refine with SAM, filter, human review, train a fast student, audit on a hand-labelled set')
    steps = [('1 · Mine', ['CLIP text/image search', 'finds candidate frames'], 'work'),
             ('2 · Detect', ['open-vocab detector', 'with tuned prompts'], 'wait'),
             ('3 · Segment', ['SAM from each box;', 'track through video'], 'lock'),
             ('4 · Filter', ['score thresholds,', 'size, consistency'], 'run'),
             ('5 · Review', ['humans fix a sample', 'and all uncertain ones'], 'ok')]
    for i, (t, rows, k) in enumerate(steps):
        x = 12 + i * 118
        s.box(x, 24, 104, 52, t, rows, kind=k, size=6)
        if i < 4: arrow(s, x + 104, 50, x + 118, 50, 'k')
    s.box(130, 112, 150, 46, '6 · Train the student', ['the real-time detector', 'that ships (closed set)'], kind='work', size=6.1)
    s.path('M 540 76 L 540 92 L 205 92 L 205 112', C['ink'], 1.0, arrow='k')
    s.box(340, 112, 150, 46, '7 · Audit', ['hand-labelled test set,', 'per slice (night, rain, far)'], kind='bad', size=6.1)
    arrow(s, 280, 135, 340, 135, 'k')
    s.path('M 415 158 C 415 200, 70 200, 70 76', C['red'], 0.9, arrow='r', dash='3 2')
    s.text(240, 196, 'errors found → new prompts, thresholds, review focus', size=6.1, fill=C['red'])
    s.lines(500, 112, ['Never audit with', 'labels from the same', 'foundation model', 'that made the', 'training labels.'], size=6.1, anchor='start', fill=C['red'])
    return s.render()

@fig('synthetic')
def _():
    s = Svg(600, 185, 'f92', 'Generating rare scenes with a diffusion model: start from a real image or a layout, inpaint or generate under control, keep labels from the layout, filter, mix with real data and test only on real data')
    s.box(12, 24, 120, 50, 'real frame or layout', ['boxes / segmentation', 'map / depth'], kind='idle', size=6)
    arrow(s, 132, 49, 152, 49, 'k')
    s.box(152, 24, 140, 50, 'controlled generation', ['inpaint object in mask, or', 'ControlNet from layout'], kind='run', size=6)
    arrow(s, 292, 49, 312, 49, 'k')
    s.box(312, 24, 128, 50, 'labels come free', ['from the mask / layout', 'you asked for'], kind='ok', size=6)
    arrow(s, 440, 49, 460, 49, 'k')
    s.box(460, 24, 128, 50, 'filter', ['detector re-check, CLIP', 'score, artefact check'], kind='wait', size=6)
    s.box(152, 104, 288, 40, 'train on real + synthetic (typically a minority share)', [], kind='work', size=6.3)
    s.path('M 524 74 L 524 90 L 296 90 L 296 104', C['ink'], 1.0, arrow='k')
    s.box(460, 104, 128, 40, 'test on real data only', [], kind='bad', size=6.3)
    arrow(s, 440, 124, 460, 124, 'k')
    s.text(300, 166, 'The label is only as good as the generator’s obedience: if the model ignored the mask, drew a second object or changed the object’s size,', size=6.2)
    s.text(300, 177, 'the free label is wrong. That is why the filter step re-detects every generated object before it enters the training set.', size=6.2)
    return s.render()

# ---------------------------------------------------------------- 10. VLA
@fig('vla')
def _():
    s = Svg(600, 215, 'f101', 'Vision-language-action models: a VLM backbone with three ways to output actions: discrete action tokens, a flow-matching action expert producing a chunk of actions, or waypoints written as text')
    s.box(12, 70, 92, 60, 'camera images', ['+ instruction', '“put the cup', 'in the sink”'], kind='idle', size=6)
    arrow(s, 104, 100, 124, 100, 'k')
    s.box(124, 60, 130, 80, 'VLM backbone', ['pre-trained on web', 'images and text', '(e.g. 3–7 B params)', 'then on robot / drive data'], kind='work', size=6)
    heads = [('Discrete action tokens (RT-2, OpenVLA)', ['each action dimension → 256 bins → one token;', '7 tokens per step, decoded like words']),
             ('Action expert with flow matching (π0)', ['small transformer denoises a chunk of', '50 continuous actions in ~10 steps']),
             ('Trajectory as text (EMMA-style driving)', ['future waypoints written as numbers,', 'e.g. “(2.1, 0.0), (4.3, 0.1), …”'])]
    for i, (t, rows) in enumerate(heads):
        y = 14 + i * 64
        s.path(f'M 254 100 C 280 100, 280 {y + 25}, 300 {y + 25}', C['muted'], 0.9, arrow='m')
        s.box(300, y, 288, 50, t, rows, kind=['lock', 'run', 'wait'][i], size=6.1)
    s.text(300, 208, 'Language and web knowledge transfer to new objects and instructions; the price is size and latency, so driving uses them beside a fast planner (Planning 12.3).', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------- 11. evaluation
@fig('eval')
def _():
    s = Svg(600, 200, 'f111', 'Left: precision and recall for generative models: fidelity is the share of generated samples inside the real data manifold, diversity is the share of real data covered. Right: FID measured from N samples is biased upwards')
    s.text(150, 14, 'Fidelity and coverage are separate', size=6.9, weight=600)
    s.path('M 30 110 C 40 40, 150 30, 190 60 C 230 90, 260 150, 180 160 C 120 168, 25 160, 30 110 Z', C['teal'], 1.2, fill=C['teal_bg'])
    s.text(70, 150, 'real data', size=6.2, fill=C['teal_d'])
    s.path('M 120 70 C 130 50, 200 50, 215 80 C 230 110, 200 125, 165 120 C 130 115, 112 90, 120 70 Z', C['amber'], 1.2, fill='none', dash='3 2')
    s.text(222, 60, 'generated', size=6.2, fill=C['amber_d'], anchor='start')
    s.lines(150, 176, ['Mode collapse: high precision (all samples look', 'real), low recall (most real data never produced).'], size=6.1)
    d = [(1000, 2.55, 12.56), (2000, 1.42, 11.43), (5000, 0.57, 10.56), (10000, 0.28, 10.28), (20000, None, None)]
    try:
        for line in (EXP / 'fid_bias_output.txt').read_text().splitlines():
            if line.startswith('N='):
                import re
                p = re.findall(r'=\s*([0-9.]+)', line)
                n = int(p[0]); a = float(p[1]); b = float(p[2])
                d = [r for r in d if r[0] != n] + [(n, a, b)]
    except FileNotFoundError:
        pass
    d = sorted([r for r in d if r[1] is not None])
    x0, y0, w, h = 340, 24, 230, 130
    s.text(455, 14, 'FID estimate vs number of samples', size=6.9, weight=600)
    s.rect(x0, y0, w, h, fill='#fbfcfd', stroke=C['line'], rx=0)
    import math as m
    X = lambda n: x0 + (m.log10(n) - 3) / (m.log10(20000) - 3) * w; Y = lambda v: y0 + h - v / 14 * h
    for v in (0, 5, 10):
        s.text(x0 - 4, Y(v) + 2, str(v), size=6, anchor='end', fill=C['muted'])
    for n in (1000, 2000, 5000, 10000, 20000):
        s.text(X(n), y0 + h + 10, f'{n // 1000}k', size=6, fill=C['muted'])
    s.line(x0, Y(10), x0 + w, Y(10), C['amber'], 0.7, dash='3 2'); s.line(x0, Y(0), x0 + w, Y(0), C['teal'], 0.7, dash='3 2')
    s.raw('<polyline points="' + ' '.join(f'{X(n):.1f},{Y(b):.1f}' for n, a, b in d) + f'" fill="none" stroke="{C["amber"]}" stroke-width="1.5"/>')
    s.raw('<polyline points="' + ' '.join(f'{X(n):.1f},{Y(a):.1f}' for n, a, b in d) + f'" fill="none" stroke="{C["teal"]}" stroke-width="1.5"/>')
    s.text(x0 + w - 4, Y(10) + 10, 'model with true FID 10', size=6, anchor='end', fill=C['amber_d'])
    s.text(x0 + w - 4, Y(0) - 9, 'model vs itself (true 0)', size=6, anchor='end', fill=C['teal_d'])
    s.text(455, y0 + h + 22, 'samples per side (2048-dim Gaussian features)', size=6, fill=C['muted'])
    s.text(455, 190, 'The bias shrinks like 1/N and depends on the model: compare FIDs only at the same N.', size=6.1)
    return s.render()

FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
