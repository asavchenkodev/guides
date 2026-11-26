"""Numbers quoted in the camera-pipeline supplement (colour science, SNR versus light level, end-of-line calibration).

Run: python3 book/tools/restructure/camera-pipeline/supplement/experiments/cp_numbers.py > cp_numbers_output.txt
Uses the physically based camera of the isp-engineering chapter (tools/write/isp-engineering/experiments/isp_lib.py):
real spectral sensitivities (Nikon D5100, NPL), BabelColor ColorChecker spectra, CIE 1931 observer.
Writes data_*.json next to this file for figs.py.
"""
import json, sys, warnings
from pathlib import Path
import numpy as np
warnings.filterwarnings('ignore')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / 'write' / 'isp-engineering' / 'experiments'))
import isp_lib as L
import colour

SRGB = colour.RGB_COLOURSPACES['sRGB']
LAM = L.SHAPE.wavelengths
REFL = L.patch_reflectances()
D65 = L.illuminant('D65')


def to_lab(rgb_lin):
    X = colour.RGB_to_XYZ(np.clip(rgb_lin, 0, None), SRGB, apply_cctf_decoding=False)
    return colour.XYZ_to_Lab(X, colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65'])


TARGET = L.srgb_linear_target()
LAB_T = to_lab(TARGET)


def cam(refl, ill, sens):
    return (refl * ill[None, :]) @ sens


def wb_gains(ill, sens):
    w = cam(np.ones((1, len(ill))), ill, sens)[0]
    return w[1] / w                                # gains that make a white reflector neutral (G = 1)


def fit_ccm(rgb, target):
    """3x3 least-squares CCM with rows summing to 1 (white preserved)."""
    M = np.zeros((3, 3))
    for i in range(3):                             # minimise |A m - t| s.t. sum(m) = 1 via substitution
        A = rgb[:, :2] - rgb[:, 2:3]
        t = target[:, i] - rgb[:, 2]
        m, *_ = np.linalg.lstsq(A, t, rcond=None)
        M[i] = [m[0], m[1], 1 - m.sum()]
    return M


def render(refl, ill, sens, gains, ccm, white_y=0.9):
    c = cam(refl, ill, sens) * gains[None, :]
    w = (cam(np.ones((1, len(ill))), ill, sens) * gains)[0, 1]
    c = c / w * white_y
    return c @ ccm.T


def de00(rgb):
    return colour.delta_E(to_lab(rgb), LAB_T, method='CIE 2000')


out = {}
print('=== A. colour: why a CCM is needed (24 ColorChecker patches, D65) ===')
S0 = L.SENS.values
g0 = wb_gains(D65, S0)
raw_wb = render(REFL, D65, S0, g0, np.eye(3))
ccm = fit_ccm(raw_wb, TARGET)
cc = render(REFL, D65, S0, g0, ccm)
e_raw, e_ccm = de00(raw_wb), de00(cc)
print('CCM (white preserving):\n', np.round(ccm, 3))
print(f'dE00 WB only:  mean {e_raw.mean():.1f}  max {e_raw.max():.1f}')
print(f'dE00 WB + CCM: mean {e_ccm.mean():.1f}  max {e_ccm.max():.1f}')
# noise gain of the CCM: amplification of independent per-channel noise into each output channel
print('CCM noise gain per output channel:', np.round(np.sqrt((ccm ** 2).sum(1)), 2))
xy = lambda rgb: colour.XYZ_to_xy(colour.RGB_to_XYZ(np.clip(rgb, 1e-6, None), SRGB, apply_cctf_decoding=False))
out['cc_xy_true'] = np.round(xy(TARGET), 4).tolist()
out['cc_xy_raw'] = np.round(xy(raw_wb), 4).tolist()
out['cc_xy_ccm'] = np.round(xy(cc), 4).tolist()
out['cc_srgb_true'] = np.round(np.clip(TARGET, 0, 1), 4).tolist()
out['cc_srgb_raw'] = np.round(np.clip(raw_wb, 0, 1), 4).tolist()
out['cc_srgb_ccm'] = np.round(np.clip(cc, 0, 1), 4).tolist()
out['de_raw'] = np.round(e_raw, 2).tolist(); out['de_ccm'] = np.round(e_ccm, 2).tolist()
cmfs = colour.MSDS_CMFS['CIE 1931 2 Degree Standard Observer']
loc = [(w, *colour.XYZ_to_xy(cmfs[w])) for w in range(380, 701, 5)]
out['locus'] = [[w, round(a, 4), round(b, 4)] for w, a, b in loc]
for name in ('sRGB', 'ITU-R BT.2020'):
    out['prim_' + name] = np.round(colour.RGB_COLOURSPACES[name].primaries, 4).tolist()
names = L.CC_NAMES
for i in (1, 2, 3, 5, 14, 15):
    print(f'  {names[i]:14s} dE raw {e_raw[i]:5.1f}  dE ccm {e_ccm[i]:4.1f}')

print('\n=== B. transfer functions and bit depth ===')
def srgb_oetf(x):
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-12), 1 / 2.4) - 0.055)
def srgb_eotf(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
def lstar(y):
    return np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)
rows = []
for bits in (8, 10, 12):
    n = 2 ** bits - 1
    for enc in ('linear', 'sRGB'):
        codes = np.arange(n + 1) / n
        lin = codes if enc == 'linear' else srgb_eotf(codes)
        per_stop = [int(((lin > 2.0 ** -(k + 1)) & (lin <= 2.0 ** -k)).sum()) for k in range(8)]
        # step in L* between adjacent codes around 1 % luminance (deep shadow)
        i = np.searchsorted(lin, 0.01)
        dL = float(lstar(lin[i + 1]) - lstar(lin[i]))
        dL18 = float(lstar(lin[np.searchsorted(lin, 0.18) + 1]) - lstar(lin[np.searchsorted(lin, 0.18)]))
        rows.append((bits, enc, per_stop, dL, dL18))
        print(f'{bits:2d}-bit {enc:6s} codes per stop (top..8th): {per_stop}  dL* at 1%: {dL:.2f}  at 18%: {dL18:.3f}')
out['bitdepth'] = rows
print('BT.709 OETF at 0.18:', round(1.099 * 0.18 ** 0.45 - 0.099, 3), ' sRGB at 0.18:', round(float(srgb_oetf(0.18)), 3))

print('\n=== C. SNR versus scene illuminance (green pixel) ===')
h, c = 6.62607015e-34, 2.99792458e8
lam_m = np.arange(400, 701, 10) * 1e-9
V = L.CMFS.values[:, 1]                                     # CIE 1931 y-bar = V(lambda)
E = D65 / (683 * np.trapezoid(D65 * V, LAM))               # W/m^2/nm giving 1 lux
phot = E * lam_m / (h * c)                                 # photons /s /m^2 /nm per lux
total = np.trapezoid(phot, LAM)
sg = S0[:, 1] / S0[:, 1].max()
QE_PEAK = 0.6                                              # assumption: BSI peak QE in green ~60 %
geff = np.trapezoid(phot * sg * QE_PEAK, LAM)              # electrons /s /m^2 per lux at the sensor plane (green)
print(f'D65: {total/1e12:.2f} photons/s/um^2 per lux (400-700 nm); green electrons/s/um^2 per lux: {geff/1e12:.0f}')
def electrons(lux, pitch_um, fnum, t_s, refl=0.18, trans=0.9):
    e_plane = lux * refl * trans / (4 * fnum ** 2)         # Lambertian scene, on-axis, image-side illuminance
    return e_plane * geff * 1e-12 * pitch_um ** 2 * t_s
def snr(ne, read=2.0, dark=0.0):
    return ne / np.sqrt(ne + dark + read ** 2)
cases = {'3.0 um f/1.6 33 ms': (3.0, 1.6, 0.033), '2.1 um f/1.6 33 ms': (2.1, 1.6, 0.033),
         '3.0 um f/1.6 11 ms': (3.0, 1.6, 0.011)}
for k, (p, f, t) in cases.items():
    for lux in (0.1, 1, 10, 100, 1000):
        ne = electrons(lux, p, f, t)
        print(f'  {k}: {lux:7.1f} lx -> {ne:9.1f} e-  SNR {snr(ne):6.1f} ({20*np.log10(max(snr(ne),1e-9)):5.1f} dB)')
    lx = np.logspace(-3, 4, 4000)
    s = snr(electrons(lx, p, f, t))
    print(f'  {k}: SNR1 at {lx[np.argmax(s>=1)]:.3f} lx, SNR10 at {lx[np.argmax(s>=10)]:.2f} lx (scene, 18 % grey)')
out['snr_geff'] = geff * 1e-12
out['snr_qe'] = QE_PEAK

print('\n=== D. end of line: unit-to-unit colour spread (Monte Carlo, 2000 modules) ===')
rng = np.random.default_rng(11)
def unit_sens(dr, db, dcut):
    cut = 1 / (1 + np.exp((LAM - (660 + dcut)) / 9.0))
    base = 1 / (1 + np.exp((LAM - 660) / 9.0))
    s = S0 * (cut / base)[:, None]
    return s * np.array([1 + dr, 1, 1 + db])[None, :]
N = 2000
DR, DB, DC = rng.normal(0, 0.025, N), rng.normal(0, 0.025, N), rng.normal(0, 5.0, N)   # assumed spread
A_ = L.illuminant('A'); TL84 = L.illuminant('FL11'); LED = L.illuminant('LED-B3')
def ratios(ill, s):
    w = cam(np.ones((1, len(ill))), ill, s)[0]
    return w[0] / w[1], w[2] / w[1]
gold = {k: ratios(v, S0) for k, v in (('D65', D65), ('A', A_), ('TL84', TL84), ('LED', LED))}
rg = np.array([ratios(D65, unit_sens(DR[i], DB[i], DC[i])) for i in range(N)])
rel = rg / np.array(gold['D65'])[None, :] - 1
print(f'R/G spread sigma {rel[:,0].std()*100:.2f} %, B/G sigma {rel[:,1].std()*100:.2f} %  (D65)')
out['eol_scatter'] = np.round(rel[:600] * 100, 3).tolist()
LSL, USL = -0.06, 0.06
for j, nm in ((0, 'R/G'), (1, 'B/G')):
    mu, sd = rel[:, j].mean(), rel[:, j].std()
    cpk = min(USL - mu, mu - LSL) / (3 * sd)
    print(f'{nm}: Cpk vs +-6 % limits = {cpk:.2f}; fraction outside = {np.mean(np.abs(rel[:, j]) > 0.06)*100:.2f} %')

grey_idx = [19, 20, 21, 22]                                  # white 9.5 .. neutral 5 (BabelColor order)
CCMS = {}
def golden_ccm(ill):
    if id(ill) not in CCMS:
        g = wb_gains(ill, S0)
        CCMS[id(ill)] = fit_ccm(render(REFL, ill, S0, g, np.eye(3)), TARGET)
    return CCMS[id(ill)]
def lab_of(r):
    return to_lab(r)
def unit_errors(i, ill, mode):
    """dE00 of a unit against the golden module, same light, same tuning: neutrals and all 24 patches."""
    s = unit_sens(DR[i], DB[i], DC[i])
    gg = wb_gains(ill, S0)                                   # golden gains for this light (AWB knows the light)
    M = golden_ccm(ill)
    if mode == 'golden':
        g = gg
    else:                                                    # OTP: per-light ratio corrections, interpolated in golden R/G
        lights = [('D65', D65), ('A', A_)] if mode == 'otp2' else [('D65', D65), ('TL84', TL84), ('A', A_)]
        xs, cs = [], []
        for name, il in lights:
            ur = ratios(il, s); gr = gold[name]
            xs.append(gr[0]); cs.append(np.array([gr[0] / ur[0], 1, gr[1] / ur[1]]))
        o = np.argsort(xs); xs = np.array(xs)[o]; cs = np.array(cs)[o]
        x = ratios(ill, S0)[0]
        g = gg * np.array([np.interp(x, xs, cs[:, k]) for k in range(3)])
    ref = lab_of(render(REFL, ill, S0, gg, M))
    e = colour.delta_E(lab_of(render(REFL, ill, s, g, M)), ref, method='CIE 2000')
    return e[grey_idx].mean(), e.mean()
res = {}
for ill_name, ill in (('D65', D65), ('TL84', TL84), ('A', A_), ('LED', LED)):
    for mode in ('golden', 'otp2', 'otp3'):
        v = np.array([unit_errors(i, ill, mode) for i in range(400)])
        res[(ill_name, mode)] = v
        print(f'{ill_name:4s} {mode:6s}: unit vs golden, neutral dE00 mean {v[:,0].mean():.2f} p95 {np.percentile(v[:,0],95):.2f}; '
              f'24-patch mean {v[:,1].mean():.2f} p95 {np.percentile(v[:,1],95):.2f}')
out['eol_de'] = {f'{a}_{b}': [round(float(v[:, 0].mean()), 2), round(float(np.percentile(v[:, 0], 95)), 2),
                               round(float(v[:, 1].mean()), 2), round(float(np.percentile(v[:, 1], 95)), 2)]
                 for (a, b), v in res.items()}

print('\n=== E. end of line: lens shading spread ===')
H_, W_ = 108, 192                                             # coarse grid of a 1920 x 1080 frame, 10 px cells
yy, xx = np.mgrid[0:H_, 0:W_] + 0.5
def falloff(cx, cy, k):
    r2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (W_ / 2) ** 2   # normalised to half width
    return 1 / (1 + k * r2) ** 2
gold_f = falloff(W_ / 2, H_ / 2, 0.42)
print(f'golden corner relative illumination: {gold_f[0,0]*100:.0f} %')
res_g, res_u = [], []
for i in range(1000):
    cx = W_ / 2 + rng.normal(0, 2.0); cy = H_ / 2 + rng.normal(0, 2.0)      # optical centre offset sigma 20 px
    k = 0.42 * (1 + rng.normal(0, 0.05))
    f = falloff(cx, cy, k)
    corrected = f / gold_f
    res_g.append(np.abs(corrected / corrected[H_//2, W_//2] - 1).max())
    # per-unit table on a 17 x 17 mesh (bilinear) -> residual from mesh interpolation only
    from scipy.ndimage import zoom
    mesh = zoom(f, (17 / H_, 17 / W_), order=1)
    back = zoom(mesh, (H_ / 17, W_ / 17), order=1)
    cu = f / back
    res_u.append(np.abs(cu / cu[H_//2, W_//2] - 1).max())
res_g, res_u = np.array(res_g), np.array(res_u)
print(f'golden table: worst-pixel flatness error mean {res_g.mean()*100:.1f} %, p95 {np.percentile(res_g,95)*100:.1f} %')
print(f'per-unit 17x17 table: worst-pixel error mean {res_u.mean()*100:.1f} %, p95 {np.percentile(res_u,95)*100:.1f} %')

(HERE / 'data_cp.json').write_text(json.dumps(out), encoding='utf-8')
print('\nwrote data_cp.json')
