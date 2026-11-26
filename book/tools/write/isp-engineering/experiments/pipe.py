"""Pipeline experiments of the isp-engineering chapter (sections 3, 5, 6): a small reference ISP run stage by stage on a
simulated low-light raw (stepper images), demosaic comparison, defect-pixel threshold sweep, noise-reduction x sharpening
grid with measured SNR / MTF50 / texture fidelity, global vs local tone mapping on an HDR scene.
Writes out/pipe.json (numbers + JPEG data URIs) for figs.py and prints every quoted number. Run: python3 pipe.py"""
import json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from skimage import data, transform
import colour_demosaicing as cd
import isp_lib as L

OUT = Path(__file__).resolve().parent / 'out'
OUT.mkdir(exist_ok=True)
CAL = json.loads((OUT / 'cal.json').read_text())
M65 = np.array(CAL['ccm']['M65'])
rgD65, bgD65 = CAL['named_wp']['D65']
WB = np.array([1 / rgD65, 1.0, 1 / bgD65])
rng = np.random.default_rng(5)
R = {}


def unprocess(srgb_u8, e_white):
    """sRGB image -> mean electrons in camera RGB under D65 (inverse gamma, inverse CCM, inverse white balance)."""
    lin = L.colour.cctf_decoding(srgb_u8 / 255.0, function='sRGB')
    cam = lin @ np.linalg.inv(M65).T
    cam = np.clip(cam / WB, 0, None)
    return cam * e_white


def luma(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722])


# ---------------------------------------------------------------- reference ISP stages
def blc(raw):
    return (raw - L.BLACK) / (L.WHITE - L.BLACK)


def lsc_gain(h, w, strength=1.0):
    sh = L.shading_maps(h, w)
    return 1 + strength * (1 / sh - 1)


def apply_lsc(x, strength=1.0):
    g = lsc_gain(*x.shape, strength)
    return x * L.mosaic(g)


def apply_wb(x, wb=WB):
    g = np.empty_like(x)
    g[0::2, 0::2] = wb[0]; g[0::2, 1::2] = wb[1]; g[1::2, 0::2] = wb[1]; g[1::2, 1::2] = wb[2]
    return x * g


def demosaic(x, method='malvar'):
    f = {'bilinear': cd.demosaicing_CFA_Bayer_bilinear, 'malvar': cd.demosaicing_CFA_Bayer_Malvar2004,
         'menon': cd.demosaicing_CFA_Bayer_Menon2007}[method]
    return np.clip(f(x, 'RGGB'), 0, None)


def ccm(rgb, M=M65):
    return rgb @ M.T


def to_ycc(rgb):
    y = luma(rgb)
    return y, rgb[..., 2] - y, rgb[..., 0] - y


def from_ycc(y, cb, cr):
    r = cr + y; b = cb + y
    g = (y - 0.2126 * r - 0.0722 * b) / 0.7152
    return np.stack([r, g, b], -1)


def bilateral(y, sigma_fn, k, rad=2, ss=1.4):
    """Noise-model-driven bilateral filter: range sigma = k x expected noise sigma at the local level."""
    if k <= 0:
        return y
    yp = np.pad(y, rad, mode='reflect')
    sr = k * sigma_fn(ndi.uniform_filter(y, 3))
    acc = np.zeros_like(y); wsum = np.zeros_like(y)
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            nb = yp[rad + dy:rad + dy + y.shape[0], rad + dx:rad + dx + y.shape[1]]
            wgt = np.exp(-(dy * dy + dx * dx) / (2 * ss * ss)) * np.exp(-((nb - y) ** 2) / (2 * sr * sr + 1e-12))
            acc += wgt * nb; wsum += wgt
    return acc / wsum


def sharpen(y, amount, radius=1.0, coring=0.0):
    if amount <= 0:
        return y
    d = y - ndi.gaussian_filter(y, radius)
    if coring > 0:
        d = np.sign(d) * np.maximum(np.abs(d) - coring, 0)
    return y + amount * d


def gamma(rgb):
    return L.srgb_encode(rgb)


# ---------------------------------------------------------------- 1) stage-by-stage images (low light, gain 4)
ast = data.astronaut()[30:330, 120:420]
e_white = 0.11 * L.FULL_WELL                            # dim scene: white at ~990 e- before gain
gain = 4.0
cam_e = unprocess(ast, e_white)
raw = L.expose(cam_e, gain=gain, rng=rng)
x = blc(raw)
st = {}
st['raw'] = np.repeat(np.clip(x * 4, 0, 1)[..., None], 3, -1)            # mosaic shown as grey, brightened x4
st['blc'] = None
x_l = apply_lsc(x)
x_w = apply_wb(x_l)
rgb_d = demosaic(x_w)
rgb_c = ccm(rgb_d)
noise_dn_e = lambda v: np.sqrt(np.clip(v, 0, None) * (L.WHITE - L.BLACK) / (L.K1 * gain) + L.READ_E ** 2) * (L.K1 * gain) / (L.WHITE - L.BLACK)
expo = 1 / np.percentile(luma(rgb_c), 99)
y, cb, cr = to_ycc(rgb_c * expo)
sig = lambda v: noise_dn_e(np.clip(v, 0, None) / expo) * expo * 1.6       # luma noise after WB/CCM gains (approx.)
y_n = bilateral(y, sig, 2.0)
cb_n, cr_n = ndi.gaussian_filter(cb, 1.6), ndi.gaussian_filter(cr, 1.6)
rgb_n = from_ycc(y_n, cb_n, cr_n)
y_s = sharpen(y_n, 0.8, 1.0, coring=0.004)
rgb_s = from_ycc(y_s, cb_n, cr_n)
stages = [('raw', np.clip(np.repeat(x[..., None], 3, -1) * expo * 0.5, 0, 1)),
          ('lsc', np.clip(np.repeat(x_l[..., None], 3, -1) * expo * 0.5, 0, 1)),
          ('wb', np.clip(np.repeat(x_w[..., None], 3, -1) * expo * 0.5, 0, 1)),
          ('demosaic', gamma(rgb_d * expo)),
          ('ccm', gamma(rgb_c * expo)),
          ('nr', gamma(rgb_n)),
          ('sharpen', gamma(rgb_s))]
R['stages'] = {}
for name, img in stages:
    if name in ('raw', 'lsc', 'wb'):
        img = L.srgb_encode(img)
    R['stages'][name] = L.jpeg_data_uri(L.to_uint8(img[40:240, 50:250]), quality=82)
flat_y = luma(rgb_c * expo)[250:290, 10:60]
print(f'[1.x stages] scene white {e_white:.0f} e- at gain {gain}: luma SNR on a smooth patch before NR '
      f'{20*np.log10(flat_y.mean()/flat_y.std()):.1f} dB, after NR {20*np.log10(y_n[250:290,10:60].mean()/y_n[250:290,10:60].std()):.1f} dB')

# ---------------------------------------------------------------- 2) demosaic comparison (noise-free)
def zone(n=200):
    yy, xx = np.mgrid[0:n, 0:n] - n / 2
    return 0.5 + 0.5 * np.cos(np.pi * (xx ** 2 + yy ** 2) / (1.6 * n))
zp = zone()
zrgb = np.repeat(zp[..., None], 3, -1) * 0.8 + 0.05
crop = L.colour.cctf_decoding(data.astronaut()[60:180, 0:120] / 255.0, function='sRGB')   # flag: stars and stripes
dem = {}
for nm, img in (('zone', zrgb), ('flag', crop)):
    m = L.mosaic(img)
    for meth in ('bilinear', 'malvar', 'menon'):
        out = demosaic(m, meth)
        err = out[4:-4, 4:-4] - img[4:-4, 4:-4]
        psnr = 10 * np.log10(1 / np.mean(err ** 2))
        chroma = out[4:-4, 4:-4] - luma(out[4:-4, 4:-4])[..., None]
        fc = np.sqrt(np.mean(chroma ** 2)) if nm == 'zone' else np.nan          # false colour on a grey target
        dem[f'{nm}|{meth}'] = dict(psnr=psnr, false_colour=fc, img=L.png_data_uri(L.to_uint8(L.srgb_encode(np.clip(out, 0, 1))[60:120, 60:120] if nm == 'zone' else L.srgb_encode(np.clip(out, 0, 1))[20:80, 20:80])))
        print(f'[5.1] demosaic {nm:4s} {meth:8s}: PSNR {psnr:.1f} dB' + (f', false colour rms {fc*255:.1f} (8-bit)' if nm == 'zone' else ''))
dem['zone|truth'] = dict(img=L.png_data_uri(L.to_uint8(L.srgb_encode(zrgb)[60:120, 60:120])))
dem['flag|truth'] = dict(img=L.png_data_uri(L.to_uint8(L.srgb_encode(crop)[20:80, 20:80])))
R['demosaic'] = dem

# ---------------------------------------------------------------- 3) defect pixel correction threshold sweep
h, w = 256, 256
night = np.full((h, w, 3), 30.0)                                      # dark night scene, 30 e-
lights = [(rng.integers(8, h - 8), rng.integers(8, w - 8)) for _ in range(120)]
for (yy, xx) in lights:
    night[yy, xx] += 2500.0                                           # distant point lights, blurred by the optics
raw = L.expose(night, gain=1.0, shading=False, rng=rng).astype(float)
truth_peaks = raw.copy()
hot = rng.choice(h * w, 66, replace=False)                            # 0.1 % hot pixels
hy, hx = np.unravel_index(hot, (h, w))
raw_h = raw.copy(); raw_h[hy, hx] = np.minimum(raw_h[hy, hx] + rng.uniform(200, 1500, len(hot)), L.WHITE)
def dpc(r, thr, neighbour_check=False):
    p = np.pad(r, 2, mode='reflect')
    nbs = np.stack([p[2 + dy:2 + dy + r.shape[0], 2 + dx:2 + dx + r.shape[1]] for dy, dx in
                    [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]])
    mx, med = nbs.max(0), np.median(nbs, 0)
    bad = r > mx + thr
    if neighbour_check:                    # a real light spills into the adjacent (other-colour) pixels; a hot pixel does not
        near = np.stack([p[2 + dy:2 + dy + r.shape[0], 2 + dx:2 + dx + r.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                         if dy or dx]).max(0)
        bad &= (r - L.BLACK) > 8 * (near - L.BLACK)
    out = r.copy(); out[bad] = med[bad]
    return out, bad
sweep = []
lit = np.zeros((h, w), bool)
for (yy, xx) in lights:
    lit[yy - 1:yy + 2, xx - 1:xx + 2] = True
light_px = [(yy, xx) for (yy, xx) in lights]
for nc in (False, True):
  for thr in (20, 80, 160, 320, 640):
    out, bad = dpc(raw_h, thr, nc)
    fixed = bad[hy, hx].mean()
    damaged = np.mean([out[yy - 1:yy + 2, xx - 1:xx + 2].max() < 0.7 * raw[yy - 1:yy + 2, xx - 1:xx + 2].max() for yy, xx in light_px])
    sweep.append(dict(thr=thr, nc=nc, fixed=fixed, damaged=damaged))
    print(f'[3.2] DPC {"same-colour + neighbour check" if nc else "same-colour only":29s} threshold {thr:4d} DN: hot pixels removed {fixed*100:.0f} %, distant point lights damaged {damaged*100:.0f} %')
R['dpc'] = sweep

# ---------------------------------------------------------------- 4) NR x sharpening grid on a test target (low light)
def dead_leaves(n, rng):
    img = np.full((n, n), 0.5)
    for _ in range(2500):
        r = 1.5 / np.sqrt(rng.uniform(1 / 400, 1))
        cy, cx = rng.uniform(0, n, 2)
        yy, xx = np.ogrid[0:n, 0:n]
        img[(yy - cy) ** 2 + (xx - cx) ** 2 < r * r] = rng.uniform(0.38, 0.62)
    return img
def target(n=120):
    t = np.full((n, 2 * n), 0.5)
    yy, xx = np.mgrid[0:n, 0:n]
    t[:, :n] = np.where(xx - n / 2 < (yy - n / 2) * np.tan(np.radians(5)), 0.2, 0.8)
    t[:n // 2, n:] = 0.45
    t[n // 2:, n:] = dead_leaves(n, np.random.default_rng(3))[:n // 2]
    return t
T = target()
tgt_e = np.repeat(T[..., None], 3, -1) * 0.035 * L.FULL_WELL   # grey under D65 after WB
tgt_e = tgt_e / WB                                                     # camera sees a neutral target under D65
gain_t = 8.0
rawT = L.expose(tgt_e, gain=gain_t, shading=False, blur=0.6, rng=rng)
cleanT = L.expose(tgt_e, gain=gain_t, shading=False, blur=0.6, noise=False)
def run_t(raw_in, k, a):
    x = apply_wb(blc(raw_in))
    rgb = ccm(demosaic(x))
    y, cb, cr = to_ycc(rgb)
    sigT = lambda v: np.sqrt(np.clip(v, 0, None) * (L.WHITE - L.BLACK) / (L.K1 * gain_t) + L.READ_E ** 2) * (L.K1 * gain_t) / (L.WHITE - L.BLACK) * 1.6
    y = bilateral(y, sigT, k)
    y = sharpen(y, a, 1.0)
    return y, from_ycc(y, ndi.gaussian_filter(cb, 1.6), ndi.gaussian_filter(cr, 1.6))
n = T.shape[0]
y_clean, _ = run_t(cleanT, 0, 0)
cleanY = y_clean
ref_tex = y_clean[n // 2 + 4:n - 4, n + 4:2 * n - 4]
grid = {}
NR = [0, 1, 2, 3, 4]
SH = [0, 0.5, 1.0, 1.5]
for k in NR:
    for a in SH:
        y, rgb = run_t(rawT, k, a)
        flat = y[6:n // 2 - 6, n + 6:2 * n - 6]
        snr = 20 * np.log10(flat.mean() / flat.std())
        f_, mt_, m50, esf = L.slanted_edge_mtf(y[10:n - 10, 20:n - 20])
        m50 = np.interp(0.25, f_, mt_)                     # MTF at half Nyquist (robust in noise; MTF50 is undefined once sharpening lifts the curve)
        tex = y[n // 2 + 4:n - 4, n + 4:2 * n - 4]
        corr = np.corrcoef((tex - ndi.uniform_filter(tex, 15)).ravel(), (ref_tex - ndi.uniform_filter(ref_tex, 15)).ravel())[0, 1]
        e_ = ndi.uniform_filter1d(esf, 3)
        hi = np.median(esf[-60:]); lo = np.median(esf[:60])
        over = (e_.max() - hi) / (hi - lo) * 100
        disp = L.srgb_encode(np.clip(rgb / np.percentile(cleanY, 99) * 0.8, 0, 1))
        grid[f'{k}|{a}'] = dict(snr=round(snr, 1), mtf50=round(float(m50), 3), tex=round(float(corr), 2), over=round(float(over), 1),
                                img=L.jpeg_data_uri(L.to_uint8(disp), quality=80))
        print(f'[5.5] NR k={k} sharpen {a:.1f}: SNR {snr:.1f} dB, MTF(0.25 cy/px) {m50:.2f}, texture fidelity {corr:.2f}, edge overshoot {over:.0f} %')
R['grid'] = dict(nr=NR, sh=SH, cells=grid)
sfr = {}
for lab, k, a in (('no NR, no sharpening', 0, 0), ('NR k=2', 2, 0), ('NR k=2 + sharpen 1.0', 2, 1.0), ('no NR + sharpen 1.5', 0, 1.5)):
    y, _ = run_t(rawT, k, a)
    f_, mt_, _, _ = L.slanted_edge_mtf(y[10:n - 10, 20:n - 20])
    sfr[lab] = (np.round(f_, 4).tolist(), np.round(mt_, 4).tolist())
(OUT / 'sfr.json').write_text(json.dumps(sfr))

# ---------------------------------------------------------------- 5) tone mapping on an HDR scene
room = L.colour.cctf_decoding(transform.resize(data.coffee(), (300, 400), anti_aliasing=True), function='sRGB')
outside = L.colour.cctf_decoding(transform.resize(data.astronaut()[40:400, 40:520], (150, 190), anti_aliasing=True), function='sRGB')
hdr = room * 0.004                                      # dim interior
y0, x0 = 40, 180
hdr[y0:y0 + 150, x0:x0 + 190] = outside * 1.0          # bright window: ~250x brighter than the room
Ylum = luma(hdr)
dr_db = 20 * np.log10(np.percentile(Ylum, 99.9) / np.percentile(Ylum[Ylum > 0], 0.5))
print(f'[6.1] HDR scene: luminance range p99.9/p0.5 = {dr_db:.0f} dB')
def edge_aware_base(logY, rad=8, ss=6.0, sr=0.35):
    yp = np.pad(logY, rad, mode='reflect'); acc = np.zeros_like(logY); ws = np.zeros_like(logY)
    for dy in range(-rad, rad + 1, 2):
        for dx in range(-rad, rad + 1, 2):
            nb = yp[rad + dy:rad + dy + logY.shape[0], rad + dx:rad + dx + logY.shape[1]]
            wgt = np.exp(-(dy * dy + dx * dx) / (2 * ss * ss) - (nb - logY) ** 2 / (2 * sr * sr))
            acc += wgt * nb; ws += wgt
    return acc / ws
def local_tm(rgb, comp, sigma_s, detail=1.0, edge_aware=False):
    Y = luma(rgb) + 1e-6
    logY = np.log10(Y)
    base = edge_aware_base(logY) if edge_aware else ndi.gaussian_filter(logY, sigma_s)   # Gaussian base: halos at strong edges
    det = logY - base
    out_log = base * comp + det * detail
    out_log -= np.percentile(out_log, 99.5)
    Yo = 10 ** out_log
    return np.clip(rgb * (Yo / Y)[..., None], 0, 1)
def global_curve(rgb, kind):
    Y = luma(rgb) + 1e-6
    if kind == 'gamma':
        Yo = np.clip(Y / np.percentile(Y, 99.5), 0, 1)
    else:                                                    # log-like global curve over the full range, applied per channel
        lo, hi = np.percentile(Y, 0.5), np.percentile(Y, 99.5)
        c = np.clip(rgb, lo * 0.5, None)
        return np.clip((np.log10(c) - np.log10(lo)) / (np.log10(hi) - np.log10(lo)), 0, 1) ** 1.6
    return np.clip(rgb * (Yo / Y)[..., None], 0, 1)
def region_contrast(img):
    Y = luma(L.colour.cctf_decoding(np.clip(img, 0, 1), function='sRGB') if False else img)
    r_room = Y[200:290, 20:170]; r_win = Y[y0 + 10:y0 + 140, x0 + 10:x0 + 180]
    return np.std(r_room - ndi.uniform_filter(r_room, 9)), np.std(r_win - ndi.uniform_filter(r_win, 9)), r_room.mean()
def match(edge_aware):
    lo, hi = 0.05, 1.0
    for _ in range(18):                                     # compression that gives the room the same mean as the log curve
        c = (lo + hi) / 2
        m = luma(L.srgb_encode(local_tm(hdr, c, 10, edge_aware=edge_aware)))[200:290, 20:170].mean()
        lo, hi = (lo, c) if m < TARGET else (c, hi)
    return (lo + hi) / 2
TARGET = luma(global_curve(hdr, 'log'))[200:290, 20:170].mean()
COMP_E = match(True); COMP_G = COMP_E
print(f'[6.2] base compression giving the room the same brightness as the log curve (edge-aware base): {COMP_E:.2f}; the Gaussian variant uses the same value')
tm = {}
variants = [('expose window', L.srgb_encode(global_curve(hdr, 'gamma'))),
            ('expose room', L.srgb_encode(np.clip(hdr / np.percentile(luma(room * 0.004), 99) * 0.8, 0, 1))),
            ('global log curve', global_curve(hdr, 'log')),
            ('local, Gaussian base', L.srgb_encode(local_tm(hdr, COMP_G, 10))),
            ('local, edge-aware base', L.srgb_encode(local_tm(hdr, COMP_E, 0, edge_aware=True)))]
for name, img in variants:
    c_room, c_win, m_room = region_contrast(img)
    edge = luma(img)[y0 + 60:y0 + 90, x0 - 14:x0 - 2].mean() - luma(img)[y0 + 60:y0 + 90, x0 - 40:x0 - 28].mean()
    tm[name] = dict(c_room=c_room, c_win=c_win, m_room=m_room, halo=edge, img=L.jpeg_data_uri(L.to_uint8(img), quality=82))
    print(f'[6.2] {name:17s}: room mean {m_room*255:.0f}/255, local contrast room {c_room*255:.1f}, window {c_win*255:.1f}, '
          f'halo (wall next to window minus wall further away) {edge*255:+.0f}')
R['tm'] = tm
(OUT / 'pipe.json').write_text(json.dumps(R, default=float))
print('pipe.json', (OUT / 'pipe.json').stat().st_size // 1024, 'KB')
