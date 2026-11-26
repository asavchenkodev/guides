"""Real-raw images for the ISP chapter (Figures 1.4, 2.2, 3.3b, 5.1b), added 2026-11-14.

Input: four bursts of the HDR+ Burst Photography Dataset (Hasinoff et al. 2016, CC BY-SA 4.0), copied to
book/tools/images/sources/isp-engineering/hdrplus/<burst>/ (only the files used; SHA256SUMS.txt there).
Output: book/img/isp-engineering/hdrplus-*.jpg|png and experiments/out/real_hdrplus.json (numbers for the text).

Our minimal pipeline, the same for every panel: black level, the phone's own lens shading map, white balance
from AsShotNeutral, demosaic (colour-demosaicing), the burst's rgb2rgb matrix, a display gain, sRGB curve.
No noise reduction, sharpening or tone mapping. Needs: pip install rawpy tifffile colour-demosaicing scipy pillow.
"""
import json, sys
from pathlib import Path
import numpy as np, rawpy, tifffile
from PIL import Image
from scipy.ndimage import zoom
from colour_demosaicing import (demosaicing_CFA_Bayer_bilinear, demosaicing_CFA_Bayer_Malvar2004,
                                demosaicing_CFA_Bayer_Menon2007)

BOOK = Path(__file__).resolve().parents[4]
SRC = BOOK / 'tools/images/sources/isp-engineering/hdrplus'
OUT = BOOK / 'img/isp-engineering'
NUM = Path(__file__).resolve().parent / 'out' / 'real_hdrplus.json'
OUT.mkdir(parents=True, exist_ok=True)

BOOKS, NIGHT, SKY, CITY = ('4KK2_20150823_152106_985', '0047_20160609_133132_746',
                           '33TJ_20150607_135208_428', '47L8_20150430_163434_188')
# All four phones read out BGGR: (0,0)=B (0,1)=Gb (1,0)=Gr (1,1)=R. Shading map channels: [R, Gr, Gb, B].
POS = {'R': (1, 1), 'Gr': (1, 0), 'Gb': (0, 1), 'B': (0, 0)}
LSMI = {'R': 0, 'Gr': 1, 'Gb': 2, 'B': 3}
DEMOS = {'bilinear': demosaicing_CFA_Bayer_bilinear, 'malvar': demosaicing_CFA_Bayer_Malvar2004,
         'menon': demosaicing_CFA_Bayer_Menon2007}


def ref(b):
    return int((SRC / b / 'reference_frame.txt').read_text())


def load(path):
    r = rawpy.imread(str(path))
    assert r.raw_pattern.tolist() == [[2, 3], [1, 0]], r.raw_pattern
    raw = r.raw_image_visible.astype(np.float64)
    bl, wl = float(r.black_level_per_channel[0]), float(r.white_level)
    return raw, bl, wl


def norm(raw, bl, wl):
    return (raw - bl) / (wl - bl)


def neutral(path):
    for tg in tifffile.TiffFile(str(path)).pages[0].tags.values():
        if tg.name == 'AsShotNeutral':
            v = tg.value
            return np.array([v[0] / v[1], v[2] / v[3], v[4] / v[5]])


def lsm_of(b):
    return tifffile.imread(SRC / b / f'lens_shading_map_N{ref(b):03d}.tiff')


def lsc_full(lsm, shape):
    g = np.ones(shape)
    for c, (dy, dx) in POS.items():
        m = lsm[:, :, LSMI[c]]
        ph, pw = g[dy::2, dx::2].shape
        g[dy::2, dx::2] = zoom(m, (ph / m.shape[0], pw / m.shape[1]), order=1)[:ph, :pw]
    return g


def wb(m, gains):
    o = m.copy()
    o[1::2, 1::2] *= gains[0]
    o[0::2, 0::2] *= gains[2]
    o[0::2, 1::2] *= gains[1]
    o[1::2, 0::2] *= gains[1]
    return o


def ccm(b):
    return np.array([float(v) for v in (SRC / b / 'rgb2rgb.txt').read_text().split()]).reshape(3, 3)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def finish(rgb, M, gain):
    return srgb((rgb @ M.T) * gain)


def pil(x):
    return Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8))


def save_jpg(im, name, width=None):
    if width and im.size[0] > width:
        im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(OUT / name, quality=82, optimize=True)
    return im.size


def save_png(im, name, scale=1):
    if scale > 1:
        im = im.resize((im.size[0] * scale, im.size[1] * scale), Image.NEAREST)
    im.save(OUT / name, optimize=True)
    return im.size


def frame(b, lsc=True, demosaic='malvar', path=None):
    path = path or SRC / b / f'payload_N{ref(b):03d}.dng'
    raw, bl, wl = load(path)
    m = norm(raw, bl, wl)
    g = lsc_full(lsm_of(b), m.shape) if lsc else 1.0
    n = neutral(SRC / b / f'payload_N{ref(b):03d}.dng')
    return m, wb(m * g, n[1] / n), n


num = {}

# ---- Figure 1.4: what a raw file holds (bookshelf, Nexus 6) -------------------------------------
b = BOOKS
raw, bl, wl = load(SRC / b / f'payload_N{ref(b):03d}.dng')
m, mw, n = frame(b)
num['books'] = {'shape': list(raw.shape), 'black': bl, 'white': wl,
                'raw_median_dn': float(np.median(raw)), 'raw_p99_dn': float(np.percentile(raw, 99)),
                'wb_gains': [float(x) for x in n[1] / n]}
# A: the stored values shown linearly (0 = black, 1023 = white), no processing at all
save_jpg(pil(raw / wl), 'hdrplus-books-raw.jpg', 640)
# B: our minimal pipeline
rgb = DEMOS['malvar'](mw, 'BGGR')
gain = 0.9 / np.percentile(rgb.mean(2), 99)
num['books']['display_gain'] = float(gain)
save_jpg(pil(finish(rgb, ccm(b), gain)), 'hdrplus-books-ours.jpg', 640)
# C: the dataset's own HDR+ result (merge + Google's finishing), resized only
save_jpg(Image.open(SRC / b / 'final.jpg').convert('RGB'), 'hdrplus-books-final.jpg', 640)
# D/E: 40x40 raw pixels where a lit brass edge meets the dark background, as grey levels and tinted by CFA colour
y0, x0 = 1882, 2596                        # even: starts on a B pixel
p = norm(raw[y0:y0 + 40, x0:x0 + 40], bl, wl)
p = np.clip(p / np.percentile(p, 99.5), 0, 1) ** (1 / 2.2)
save_png(pil(p), 'hdrplus-books-mosaic.png', 5)
t = np.zeros(p.shape + (3,))
t[1::2, 1::2, 0] = p[1::2, 1::2]
t[0::2, 0::2, 2] = p[0::2, 0::2]
t[0::2, 1::2, 1] = p[0::2, 1::2]
t[1::2, 0::2, 1] = p[1::2, 0::2]
save_png(pil(t), 'hdrplus-books-mosaic-cfa.png', 5)
num['books']['zoom'] = [x0, y0, 40, 40]

# ---- Figure 2.2: real noise, one frame against the 7-frame HDR+ merge (Zurich at night, Pixel XL) --
b = NIGHT
nb = SRC / b / f'payload_N{ref(b):03d}.dng'
tags = {tg.name: tg.value for tg in tifffile.TiffFile(str(nb)).pages[0].tags.values()}
S_, O_ = tags['NoiseProfile'][0], tags['NoiseProfile'][1]
ms, mws, n = frame(b)
mm, mwm, _ = frame(b, path=SRC / b / 'merged.dng')
cy, cx, ch, cw = 1236, 1800, 360, 480     # clock tower and sky
gain = 6.0
for tag, mw_ in (('single', mws), ('merged', mwm)):
    sub = mw_[cy - 8:cy + ch + 8, cx - 8:cx + cw + 8]
    rgb = DEMOS['malvar'](sub, 'BGGR')[8:-8, 8:-8]
    save_jpg(pil(finish(rgb, ccm(b), gain)), f'hdrplus-night-{tag}.jpg')
whole = DEMOS['bilinear'](mwm[::1, ::1], 'BGGR')
save_jpg(pil(finish(whole, ccm(b), gain)), 'hdrplus-night-scene.jpg', 480)
sky = {}
for tag, m_ in (('single', ms), ('merged', mm)):
    pts = [m_[y:y + 200:2, x:x + 200:2] for (y, x) in ((200, 1500), (300, 3000))]   # Gb plane, dark sky
    sky[tag] = {'mean': float(np.mean([q.mean() for q in pts])), 'std': float(np.mean([q.std() for q in pts]))}
num['night'] = {'noise_profile_S': S_, 'noise_profile_O': O_, 'read_sigma_fs': float(np.sqrt(O_)),
                'read_sigma_dn': float(np.sqrt(O_) * (1023 - 64)), 'sky': sky,
                'std_ratio': sky['single']['std'] / sky['merged']['std'], 'frames': 7,
                'crop': [cx, cy, cw, ch], 'display_gain': gain,
                'sigma_at_10pct_fs': float(np.sqrt(S_ * 0.1 + O_))}

# ---- Figure 3.3b: the phone's own lens shading map on a blue sky (Nexus 6, ISO 40) ----------------
b = SKY
lsm = lsm_of(b)
m, mw_lsc, n = frame(b)
_, mw_raw, _ = frame(b, lsc=False)
gain = None
for tag, mw_ in (('lsc', mw_lsc), ('nolsc', mw_raw)):
    small = mw_                       # full frame, then resize
    rgb = DEMOS['bilinear'](small, 'BGGR')
    if gain is None:                  # same display gain for both: set from the corrected centre
        gain = 0.62 / np.median(rgb[1300:1800, 1800:2400].mean(2))
    save_jpg(pil(finish(rgb, ccm(b), gain)), f'hdrplus-sky-{tag}.jpg', 640)
H, W = lsm.shape[:2]
prof = {}
for c in ('R', 'Gr', 'B'):
    ys = np.linspace((H - 1) / 2, 0, 41)
    xs = np.linspace((W - 1) / 2, 0, 41)
    from scipy.ndimage import map_coordinates
    prof[c] = [float(v) for v in map_coordinates(lsm[:, :, LSMI[c]], [ys, xs], order=1)]
num['sky'] = {'grid': [H, W], 'diag_profile': prof,
              'centre': {c: float(lsm[H // 2, W // 2, LSMI[c]]) for c in LSMI},
              'corner_max': {c: float(lsm[:, :, LSMI[c]].max()) for c in LSMI},
              'display_gain': float(gain), 'wb_gains': [float(x) for x in n[1] / n]}
# corner/centre brightness before correction, from the uncorrected raw (G planes)
G = (m[0::2, 1::2] + m[1::2, 0::2]) / 2
h, w = G.shape
cen = np.median(G[h // 2 - 100:h // 2 + 100, w // 2 - 100:w // 2 + 100])
cor = np.median(G[20:220, 20:220])
num['sky']['tl_corner_over_centre_raw'] = float(cor / cen)

# ---- Figure 5.1b: three demosaics on the same real mosaic (Lower Manhattan, Nexus 6) -------------
b = CITY
m, mw, n = frame(b)
x0, y0, s = 3040, 1936, 128
sub = mw[y0 - 16:y0 + s + 16, x0 - 16:x0 + s + 16]
for alg in DEMOS:
    rgb = DEMOS[alg](sub, 'BGGR')[16:-16, 16:-16]
    save_png(pil(finish(rgb, ccm(b), 1.3)), f'hdrplus-city-{alg}.png', 3)
whole = DEMOS['bilinear'](mw, 'BGGR')
save_jpg(pil(finish(whole, ccm(b), 1.3)), 'hdrplus-city-scene.jpg', 480)
num['city'] = {'crop': [x0, y0, s, s], 'shape': list(m.shape)}

NUM.write_text(json.dumps(num, indent=1))
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'diag_profile'} for k, v in num.items()}, indent=1))
