"""Small physically based camera simulator and ISP building blocks for the isp-engineering chapter.

Camera model ("the running example sensor"): RGGB Bayer, 12-bit linear output, black level 256 DN,
full well 9000 e-, read noise 2.5 e- rms, conversion gain K = (4095-256)/9000 DN/e- at analog gain 1,
spectral sensitivities of a real camera (Nikon D5100, NPL measurement, from colour-science),
lens: relative illumination falling to about 45 % in the corners (red falls more than blue: colour shading),
Gaussian optical blur sigma 0.6 px.
"""
import numpy as np
import colour
from scipy import ndimage as ndi

BLACK = 256
WHITE = 4095
FULL_WELL = 9000.0
READ_E = 2.5
K1 = (WHITE - BLACK) / FULL_WELL            # DN per electron at gain 1
SHAPE = colour.SpectralShape(400, 700, 10)
RNG = np.random.default_rng(7)

CMFS = colour.MSDS_CMFS['CIE 1931 2 Degree Standard Observer'].copy().align(SHAPE)
SENS = colour.MSDS_CAMERA_SENSITIVITIES['Nikon 5100 (NPL)'].copy().align(SHAPE)
CC = colour.SDS_COLOURCHECKERS['BabelColor Average']
CC_NAMES = list(CC.keys())                   # 24 patches, row-major, dark skin ... black


def illuminant(name):
    """Spectral power distribution: 'A', 'D50', 'D65', 'FL11' or a blackbody/daylight CCT number."""
    if isinstance(name, (int, float)):
        if name < 4000:
            sd = colour.sd_blackbody(name, SHAPE)
        else:
            xy = colour.temperature.CCT_to_xy_CIE_D(name)
            sd = colour.sd_CIE_illuminant_D_series(xy)
    else:
        sd = colour.SDS_ILLUMINANTS[name]
    return sd.copy().align(SHAPE).values


def cam_rgb(refl, ill):
    """Camera RGB (relative) of reflectance spectra refl (N, L) under illuminant SPD ill (L)."""
    return (refl * ill[None, :]) @ SENS.values


def xyz(refl, ill):
    return (refl * ill[None, :]) @ CMFS.values


def patch_reflectances():
    return np.array([CC[n].copy().align(SHAPE).values for n in CC_NAMES])


def srgb_linear_target():
    """Reference linear sRGB of the 24 patches viewed under D65 (white patch Y = 0.9)."""
    ill = illuminant('D65')
    X = xyz(patch_reflectances(), ill)
    X = X / xyz(np.ones((1, len(ill))), ill)[0, 1]
    return colour.XYZ_to_RGB(X, colour.RGB_COLOURSPACES['sRGB'], apply_cctf_encoding=False)


def lab_of_srgb_linear(rgb):
    X = colour.RGB_to_XYZ(np.clip(rgb, 0, None), colour.RGB_COLOURSPACES['sRGB'], apply_cctf_decoding=False)
    return colour.XYZ_to_Lab(X, colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65'])


def de2000(rgb_a, rgb_b):
    return colour.delta_E(lab_of_srgb_linear(rgb_a), lab_of_srgb_linear(rgb_b), method='CIE 2000')


# ---------------------------------------------------------------- optics and sensor

def shading_maps(h, w, corner=(0.40, 0.45, 0.50)):
    """Relative illumination per colour channel (R, G, B): 1 in the centre, `corner` at the corners."""
    y, x = np.mgrid[0:h, 0:w]
    r2 = ((x - (w - 1) / 2) ** 2 + (y - (h - 1) / 2) ** 2) / (((w - 1) / 2) ** 2 + ((h - 1) / 2) ** 2)
    return np.stack([1 - (1 - c) * r2 ** 1.15 for c in corner], -1)


def mosaic(rgb):
    """RGGB mosaic of an (H, W, 3) image."""
    m = np.empty(rgb.shape[:2])
    m[0::2, 0::2] = rgb[0::2, 0::2, 0]
    m[0::2, 1::2] = rgb[0::2, 1::2, 1]
    m[1::2, 0::2] = rgb[1::2, 0::2, 1]
    m[1::2, 1::2] = rgb[1::2, 1::2, 2]
    return m


def expose(electrons_rgb, gain=1.0, shading=True, blur=0.6, rng=RNG, noise=True):
    """Mean electrons per pixel (H, W, 3) -> raw RGGB DN (12-bit, black level included)."""
    e = electrons_rgb.copy()
    if blur:
        e = np.stack([ndi.gaussian_filter(e[..., c], blur) for c in range(3)], -1)
    if shading:
        e = e * shading_maps(*e.shape[:2])
    m = np.clip(mosaic(e), 0, None)
    if noise:
        m = rng.poisson(np.minimum(m, FULL_WELL * 1.2)).astype(float)
        m = np.minimum(m, FULL_WELL)
        m = m + rng.normal(0, READ_E, m.shape)
    else:
        m = np.minimum(m, FULL_WELL)
    dn = m * K1 * gain + BLACK
    return np.clip(np.round(dn), 0, WHITE)


def planes(raw):
    """RGGB raw -> R, Gr, Gb, B half-resolution planes."""
    return raw[0::2, 0::2], raw[0::2, 1::2], raw[1::2, 0::2], raw[1::2, 1::2]


# ---------------------------------------------------------------- scenes

def chart_scene(ill_name, h=972, w=1296, white_e=0.75 * FULL_WELL, background=0.18):
    """ColorChecker 4x6 on a mid-grey board, as electrons per pixel (H, W, 3). Returns image and patch centres."""
    ill = illuminant(ill_name)
    refl = patch_reflectances()
    rgb = cam_rgb(refl, ill)
    g_white = rgb[18, 1]
    rgb = rgb / g_white * white_e / 0.9 * 0.9          # white patch (refl ~0.9) green reaches white_e
    bg = cam_rgb(np.full((1, len(ill)), background), ill)[0] / g_white * white_e
    img = np.ones((h, w, 3)) * bg
    cw, chh = int(w * 0.62), int(w * 0.62 * 2 / 3)
    x0, y0 = (w - cw) // 2, (h - chh) // 2
    img[y0:y0 + chh, x0:x0 + cw] = cam_rgb(np.full((1, len(ill)), 0.03), ill)[0] / g_white * white_e
    p = cw / 6
    centres = []
    for i in range(24):
        r, c = divmod(i, 6)
        ya, xa = int(y0 + p * 0.1 + r * p), int(x0 + p * 0.1 + c * p)
        img[ya + int(p * 0.06):ya + int(p * 0.86), xa + int(p * 0.06):xa + int(p * 0.86)] = rgb[i]
        centres.append((ya + int(p * 0.46), xa + int(p * 0.46)))
    return img, centres, int(p * 0.25)


def flat_scene(ill_name, h=972, w=1296, level=0.6 * FULL_WELL):
    rgb = cam_rgb(np.ones((1, len(SHAPE.wavelengths))), illuminant(ill_name))[0]
    return np.ones((h, w, 3)) * rgb / rgb[1] * level


def srgb_encode(lin):
    return colour.cctf_encoding(np.clip(lin, 0, 1), function='sRGB')


def to_uint8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def jpeg_data_uri(img_u8, quality=88):
    import io, base64
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(img_u8).save(b, format='JPEG', quality=quality, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def png_data_uri(img_u8):
    import io, base64
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(img_u8).save(b, format='PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


# ---------------------------------------------------------------- measurements

def slanted_edge_mtf(img, oversample=4):
    """ISO 12233-style slanted-edge SFR of a near-vertical edge in a 2D luminance crop.
    Returns (freq in cycles/pixel, mtf, mtf50)."""
    img = img.astype(float)
    rows = []
    sm = ndi.uniform_filter(img, (9, 1))                 # smooth along the edge to locate it robustly in noise
    for r, rs in zip(img, sm):
        d = np.abs(np.convolve(rs, [-0.5, 0, 0.5], mode='same'))
        d[:3] = d[-3:] = 0
        c = int(np.argmax(d)); lo, hi = max(c - 6, 0), min(c + 7, len(r))
        dd = d[lo:hi]
        rows.append((dd * np.arange(lo, hi)).sum() / max(dd.sum(), 1e-9))
    rows = np.array(rows)
    yy = np.arange(len(rows))
    a, b = np.polyfit(yy, rows, 1)
    xs, vals = [], []
    for y, r in enumerate(img):
        x = np.arange(len(r)) - (a * y + b)
        xs.append(x); vals.append(r)
    xs, vals = np.concatenate(xs), np.concatenate(vals)
    bins = np.round(xs * oversample).astype(int)
    lo, hi = bins.min(), bins.max()
    acc = np.bincount(bins - lo, vals, hi - lo + 1)
    cnt = np.bincount(bins - lo, None, hi - lo + 1)
    good = cnt > 0
    esf = np.interp(np.arange(len(acc)), np.flatnonzero(good), acc[good] / cnt[good])
    lsf = np.gradient(esf)
    lsf = lsf * np.hamming(len(lsf))
    m = np.abs(np.fft.rfft(lsf))
    m = m / m[0]
    f = np.fft.rfftfreq(len(lsf), d=1 / oversample)
    sel = f <= 1.0
    f, m = f[sel], m[sel]
    i = np.flatnonzero(m < 0.5)
    mtf50 = np.nan
    if len(i):
        i = i[0]
        mtf50 = f[i - 1] + (0.5 - m[i - 1]) * (f[i] - f[i - 1]) / (m[i] - m[i - 1])
    return f, m, mtf50, esf
