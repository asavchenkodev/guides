"""Calibration experiments of the isp-engineering chapter (sections 2-4): black level and read noise from dark frames,
photon transfer curve, lens shading strength trade-off, white-point locus and AWB algorithms, CCM derivation and the
colour-accuracy / noise trade-off. Prints every quoted number; writes out/cal.json for figs.py.
Run: python3 cal.py"""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
import isp_lib as L

OUT = Path(__file__).resolve().parent / 'out'
OUT.mkdir(exist_ok=True)
R = {}
rng = np.random.default_rng(11)

# ---------------------------------------------------------------- 2.2 dark frames
darks = [L.expose(np.zeros((400, 400, 3)), rng=rng) for _ in range(8)]
d = np.stack(darks)
bl = d.mean()
temporal = (d[0] - d[1]).std() / np.sqrt(2)
print(f'[2.2] black level {bl:.2f} DN, temporal dark noise {temporal:.2f} DN = {temporal / L.K1:.2f} e-')
R['black'] = dict(level=bl, noise_dn=temporal)

# ---------------------------------------------------------------- 2.3 photon transfer curve (EMVA-style: pairs of flats)
def ptc(gain):
    pts = []
    for frac in np.geomspace(0.0006, 1.15, 26):
        mu_e = frac * L.FULL_WELL / gain
        a = L.expose(np.full((240, 240, 3), mu_e), gain=gain, shading=False, blur=0, rng=rng)[0::2, 1::2]
        b = L.expose(np.full((240, 240, 3), mu_e), gain=gain, shading=False, blur=0, rng=rng)[0::2, 1::2]
        mean = (a.mean() + b.mean()) / 2 - L.BLACK
        var = np.var(a - b) / 2
        pts.append((mean, var))
    return np.array(pts)

for gain in (1, 8):
    p = ptc(gain)
    lin = (p[:, 0] > 20) & (p[:, 0] < 0.6 * (L.WHITE - L.BLACK))
    k, c0 = np.polyfit(p[lin, 0], p[lin, 1], 1)                  # var = K * mean + read_var
    da = L.expose(np.zeros((240, 240, 3)), gain=gain, shading=False, blur=0, rng=rng)[0::2, 1::2]
    db = L.expose(np.zeros((240, 240, 3)), gain=gain, shading=False, blur=0, rng=rng)[0::2, 1::2]
    read_dn = np.std(da - db) / np.sqrt(2)          # read noise from a pair of dark frames
    sat_i = int(np.argmax(p[:, 1]))
    sat_dn = p[sat_i, 0]
    fw_e = sat_dn / k
    dr = 20 * np.log10(fw_e / (read_dn / k))
    snr_max = 20 * np.log10(np.sqrt(fw_e))
    print(f'[2.3] gain {gain}: K = {k:.3f} DN/e- (true {L.K1 * gain:.3f}), read noise {read_dn:.2f} DN = {read_dn / k:.2f} e-, '
          f'saturation {sat_dn:.0f} DN = {fw_e:.0f} e-, DR {dr:.1f} dB, SNRmax {snr_max:.1f} dB')
    R[f'ptc{gain}'] = dict(points=p.round(3).tolist(), K=k, read_dn=read_dn, sat_dn=sat_dn, fw_e=fw_e, dr=dr)

# SNR at given signal levels (gain 1) for the cheat sheet
for e in (10, 100, 1000, 9000):
    print(f'[2.3] SNR at {e} e-: {20 * np.log10(e / np.sqrt(e + L.READ_E ** 2)):.1f} dB')

# ---------------------------------------------------------------- 3.4 lens shading: strength trade-off
h, w = 486, 648
fl = L.flat_scene('D65', h, w, level=0.6 * L.FULL_WELL)
raw = np.mean([L.expose(fl, rng=rng) for _ in range(4)], 0)        # averaged flats for calibration
pl = [p - L.BLACK for p in L.planes(raw)]
gy, gx = 12, 16
def grid_mean(a):
    hh, ww = a.shape
    return a[:hh // gy * gy, :ww // gx * gx].reshape(gy, hh // gy, gx, ww // gx).mean((1, 3))
G = [grid_mean(p) for p in pl]
gmax = [g.max() for g in G]
lum_gain = (G[1] + G[2]) / 2
lum_gain = lum_gain.max() / lum_gain
col_r = (G[1] / G[0]) * (G[0].max() / G[1].max())
col_b = (G[2] / G[3]) * (G[3].max() / G[2].max())
print(f'[3.4] corner/centre before: R {G[0][0,0]/G[0].max():.2f}, G {G[1][0,0]/G[1].max():.2f}, B {G[3][0,0]/G[3].max():.2f}; '
      f'grid {gx}x{gy}; max luminance gain {lum_gain.max():.2f}; corner R/G {G[0][0,0]/G[1][0,0]:.3f} vs centre {G[0][gy//2,gx//2]/G[1][gy//2,gx//2]:.3f}')
# dark flat (5 % of full scale): noise in corner vs centre after correction with strength s
dark = L.flat_scene('D65', h, w, level=0.05 * L.FULL_WELL)
dr_ = L.expose(dark, rng=rng)
g_plane = dr_[0::2, 1::2] - L.BLACK
gfull = np.kron(lum_gain, np.ones((g_plane.shape[0] // gy + 1, g_plane.shape[1] // gx + 1)))[:g_plane.shape[0], :g_plane.shape[1]]
lsc = []
for s in (0.0, 0.5, 0.8, 1.0):
    gain_s = 1 + s * (gfull - 1)
    c = g_plane * gain_s
    cen = c[100:140, 140:180]; cor = c[2:22, 2:22]
    rel = cor.mean() / cen.mean()
    lsc.append(dict(s=s, corner_rel=rel, snr_centre=20 * np.log10(cen.mean() / cen.std()), snr_corner=20 * np.log10(cor.mean() / cor.std()),
                    corner_noise_rel=cor.std() / cen.std()))
    print(f'[3.4] strength {s:.1f}: corner brightness {rel*100:.0f} % of centre, corner noise x{cor.std()/cen.std():.2f} of centre, '
          f'SNR centre {lsc[-1]["snr_centre"]:.1f} dB corner {lsc[-1]["snr_corner"]:.1f} dB')
R['lsc'] = dict(lum_gain=lum_gain.round(3).tolist(), col_r=col_r.round(4).tolist(), col_b=col_b.round(4).tolist(), sweep=lsc)

# ---------------------------------------------------------------- 4.2 white points, locus
refl = L.patch_reflectances()
greys = [18, 19, 20, 21, 22]
def wp(ill):
    rgb = L.cam_rgb(refl[greys], L.illuminant(ill)).mean(0)
    return rgb[0] / rgb[1], rgb[2] / rgb[1]
locus = []
for cct in [2300, 2600, 2856, 3200, 3600, 4000, 4500, 5000, 5500, 6500, 7500, 9000]:
    locus.append((cct,) + wp(cct))
named = {n: wp(n) for n in ('A', 'FL11', 'D50', 'D65')}
for n, (rg, bg) in named.items():
    print(f'[4.2] {n}: R/G {rg:.3f}, B/G {bg:.3f} -> WB gains R {1/rg:.2f}, B {1/bg:.2f}')
R['locus'] = locus
R['named_wp'] = named

# ---------------------------------------------------------------- 4.3 AWB algorithms on scenes
def scene_surfaces(kind):
    """(reflectance index, area weight) lists for three scenes."""
    if kind == 'chart':
        return [(i, 1.0) for i in range(24)]
    if kind == 'foliage':      # mostly green with a little grey road
        return [(3, 12.0), (10, 6.0), (13, 4.0), (21, 1.5), (22, 1.0), (14, 1.0)]
    if kind == 'red bus':      # a big red surface fills the view
        return [(14, 14.0), (11, 3.0), (20, 1.0), (21, 1.0), (23, 2.0)]
    if kind == 'no grey':      # foliage and sky only, nothing neutral in view
        return [(3, 12.0), (10, 6.0), (13, 4.0), (2, 3.0), (7, 1.0)]
def angular(a, b):
    a, b = np.asarray(a) / np.linalg.norm(a), np.asarray(b) / np.linalg.norm(b)
    return np.degrees(np.arccos(np.clip(a @ b, -1, 1)))
def awb_estimates(ill, kind):
    srf = scene_surfaces(kind)
    rgb = np.array([L.cam_rgb(refl[[i]], L.illuminant(ill))[0] for i, _ in srf])
    wts = np.array([wgt for _, wgt in srf])
    truth = L.cam_rgb(refl[[19]], L.illuminant(ill))[0]
    gw = (rgb * wts[:, None]).sum(0)
    wpch = rgb.max(0)
    # grey search: candidate illuminants along the locus; count area of surfaces that land near neutral
    best, bestscore = None, -1
    for cct in np.arange(2300, 9001, 50):
        rg, bg = wp(float(cct))
        n = rgb / np.array([rg, 1, bg])
        chroma = np.hypot(n[:, 0] / n[:, 1] - 1, n[:, 2] / n[:, 1] - 1)
        score = (wts * (chroma < 0.06)).sum() + 1e-3 * (wts * np.exp(-chroma / 0.05)).sum()
        if score > bestscore:
            best, bestscore = (rg, 1, bg), score
    return {'grey world': angular(gw, truth), 'max RGB': angular(wpch, truth), 'grey search': angular(best, truth)}
awb = {}
for kind in ('chart', 'foliage', 'red bus', 'no grey'):
    for ill in ('D65', 'A'):
        e = awb_estimates(ill, kind)
        awb[f'{kind}|{ill}'] = e
        print(f'[4.3] {kind:8s} under {ill:3s}: ' + ', '.join(f'{k} {v:.1f} deg' for k, v in e.items()))
R['awb'] = awb

# ---------------------------------------------------------------- 4.4 CCM derivation and trade-off
target = L.srgb_linear_target()
def wb_cam(ill):
    c = L.cam_rgb(refl, L.illuminant(ill))
    c = c / c[19] * target[19]                    # white balance on the light grey patch (and exposure match)
    return c
def fit_ccm(cam, tgt):
    """3x3 with each row summing to 1 (white preserved), minimising mean dE2000."""
    def unpack(v):
        m = v.reshape(3, 2)
        return np.column_stack([m, 1 - m.sum(1)])
    def cost(v):
        return L.de2000(cam @ unpack(v).T, tgt).mean()
    v0 = np.linalg.lstsq(cam, tgt, rcond=None)[0].T[:, :2].ravel()
    res = minimize(cost, v0, method='Nelder-Mead', options=dict(maxiter=4000, xatol=1e-5, fatol=1e-5))
    return unpack(res.x)
def noise_gain(M):
    return np.sqrt((M ** 2).sum(1))               # per output channel, for equal independent input noise
cam65 = wb_cam('D65')
de_wb = L.de2000(cam65, target)
M65 = fit_ccm(cam65, target)
de_c = L.de2000(cam65 @ M65.T, target)
print(f'[4.4] D65 after WB only: mean dE00 {de_wb.mean():.1f}, max {de_wb.max():.1f}; after CCM: mean {de_c.mean():.2f}, max {de_c.max():.2f}')
print('[4.4] CCM D65 =', np.round(M65, 3).tolist(), 'row noise gain', np.round(noise_gain(M65), 2).tolist())
camA = wb_cam('A')
MA = fit_ccm(camA, target)
print(f'[4.6] under A: WB only mean {L.de2000(camA, target).mean():.1f}; D65 CCM used under A: mean {L.de2000(camA @ M65.T, target).mean():.2f} '
      f'max {L.de2000(camA @ M65.T, target).max():.2f}; own A CCM: mean {L.de2000(camA @ MA.T, target).mean():.2f} max {L.de2000(camA @ MA.T, target).max():.2f}')
print('[4.6] CCM A =', np.round(MA, 3).tolist(), 'row noise gain', np.round(noise_gain(MA), 2).tolist())
trade = []
for a in np.linspace(0, 1.2, 13):
    M = np.eye(3) + a * (M65 - np.eye(3))
    trade.append(dict(alpha=round(float(a), 2), de=float(L.de2000(cam65 @ M.T, target).mean()), ng=float(noise_gain(M).mean())))
for t in trade[::2]:
    print(f"[4.5] CCM blend alpha {t['alpha']:.1f}: mean dE00 {t['de']:.2f}, mean noise gain {t['ng']:.2f}")
R['ccm'] = dict(M65=M65.tolist(), MA=MA.tolist(), de_wb=de_wb.tolist(), de_ccm=de_c.tolist(), trade=trade,
                target=target.tolist(), cam=(cam65 @ M65.T).tolist(), wbonly=cam65.tolist())
(OUT / 'cal.json').write_text(json.dumps(R, default=float))
