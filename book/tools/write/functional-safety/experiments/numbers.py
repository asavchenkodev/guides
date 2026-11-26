#!/usr/bin/env python3
"""Reproducible numbers quoted in ch/functional-safety.html (illustrative example values, not real part data).

    python3 numbers.py        prints every table and number the chapter uses

1. ASIL from S, E, C (ISO 26262-3 table, reproduced by the S+E+C rule)
2. FMEDA of the rear-view camera video path (SPFM, LFM, PMHF) against ASIL B targets
3. FTA of SG1 (unintended AEB braking): independent AND part versus common cause (beta factor)
4. TARA rows: attack potential (ISO/SAE 21434 Annex G values) -> feasibility -> risk (Annex H example matrix)
5. SOTIF threshold model and validation mileage (zero-failure and one-failure bounds)
"""
import math

# ---------------------------------------------------------------- 1 ASIL
def asil(s, e, c):
    if min(s, e, c) == 0:
        return 'QM'
    return {10: 'D', 9: 'C', 8: 'B', 7: 'A'}.get(s + e + c, 'QM')

HARA = [  # id, situation, S, E, C
    ('HE1', 'unintended full braking, motorway > 100 km/h, vehicle following', 2, 4, 3),
    ('HE2', 'unintended full braking, urban < 50 km/h, vehicle following', 1, 4, 2),
    ('HE3', 'unintended short brake jerk (<= 4 m/s2, <= 300 ms)', 1, 4, 1),
    ('HE4', 'no braking for crossing pedestrian, urban', 3, 3, 0),
    ('HE5', 'brake request held after stop, vehicle in moving traffic', 2, 3, 2),
    ('HE6', 'unintended full braking on level crossing / turning across traffic', 3, 2, 3),
]

# ---------------------------------------------------------------- 2 FMEDA (rear-view camera, SG-R1 ASIL B)
# element, lambda FIT, dangerous fraction, safety mechanism, DC (residual), is_sm, latent coverage
FMEDA = [
    ('Image sensor',            40, 0.50, 'embedded frame counter + test rows checked by SoC', 0.99),
    ('Serializer (camera)',     25, 0.50, 'link CRC + frame counter',                          0.99),
    ('Deserializer',            25, 0.50, 'link CRC + frame counter',                          0.99),
    ('SoC video path (ISP, GPU, display ctrl)', 120, 0.40, 'CRC of reference region + freeze check', 0.97),
    ('DRAM frame buffers',      60, 0.30, 'covered by output CRC and counter overlay',         0.90),
    ('Video output serializer', 25, 0.50, 'CRC checked by display ECU',                        0.90),
    ('Power supply (PMIC)',     30, 0.60, 'voltage monitor + windowed watchdog',               0.99),
]
SM = [  # safety-mechanism hardware: element, lambda FIT, fraction whose failure silently disables the SM, latent coverage
    ('Safety MCU (monitor)',    50, 0.50, 0.90),
    ('SoC CRC / counter units', 10, 0.50, 0.60),
]
T_LIFE = 10000  # operating hours over vehicle life

def fmeda():
    rows, tot, rf, mpf_det, mpf_lat = [], 0, 0, 0, 0
    for name, lam, fd, sm, dc in FMEDA:
        d = lam * fd
        r = d * (1 - dc)
        rows.append((name, lam, d, dc, r))
        tot += lam; rf += r; mpf_det += d * dc
    for name, lam, fsil, lc in SM:
        lat = lam * fsil * (1 - lc)
        rows.append((name + ' [SM]', lam, lam * fsil, lc, lat))
        tot += lam; mpf_lat += lat
    spfm = 1 - rf / tot
    lfm = 1 - mpf_lat / (tot - rf)
    # dual-point: a latent SM fault and a later covered mission fault (rate ~ lam_lat * lam_det * T/2, in FIT)
    dpf = mpf_lat * 1e-9 * mpf_det * T_LIFE / 2
    pmhf = rf + dpf
    return rows, tot, rf, mpf_det, mpf_lat, spfm, lfm, dpf, pmhf

# ---------------------------------------------------------------- 3 FTA SG1
def fta(lam_c=200, dc_c=0.90, lam_r=100, dc_r=0.90, T=1.0, beta=0.02, lam_mcu=100, dc_mcu=0.99, e2e=0.01):
    cu, ru = lam_c * (1 - dc_c), lam_r * (1 - dc_r)
    indep = (1 - beta) ** 2 * cu * ru * 1e-9 * T      # FIT: lam1*lam2*T (both orders), lambdas in 1/h
    ccf = beta * min(cu, ru)
    logic = lam_mcu * (1 - dc_mcu)
    return dict(cu=cu, ru=ru, indep=indep, ccf=ccf, logic=logic, e2e=e2e, top=indep + ccf + logic + e2e)

# ---------------------------------------------------------------- 4 TARA
AP = {
    'time':   {'<= 1 day': 0, '<= 1 week': 1, '<= 1 month': 4, '<= 6 months': 17, '> 6 months': 19},
    'expert': {'layman': 0, 'proficient': 3, 'expert': 6, 'multiple experts': 8},
    'know':   {'public': 0, 'restricted': 3, 'confidential': 7, 'strictly confidential': 11},
    'window': {'unlimited': 0, 'easy': 1, 'moderate': 4, 'difficult': 10},
    'equip':  {'standard': 0, 'specialized': 4, 'bespoke': 7, 'multiple bespoke': 9},
}
def feas(v):
    return 'High' if v <= 13 else 'Medium' if v <= 19 else 'Low' if v <= 24 else 'Very low'
RISK = {'Severe': [2, 3, 4, 5], 'Major': [1, 2, 3, 4], 'Moderate': [1, 2, 2, 3], 'Negligible': [1, 1, 1, 1]}
FI = ['Very low', 'Low', 'Medium', 'High']
TARA = [  # id, threat, impact, (time, expertise, knowledge, window, equipment) before, after
    ('T1', 'forged brake request on chassis CAN from compromised head unit', 'Severe',
     ('<= 1 month', 'expert', 'restricted', 'unlimited', 'standard'),
     ('> 6 months', 'expert', 'strictly confidential', 'unlimited', 'standard')),
    ('T2', 'video injection on camera SerDes link', 'Severe',
     ('<= 1 month', 'expert', 'restricted', 'moderate', 'bespoke'),
     ('<= 6 months', 'expert', 'confidential', 'moderate', 'bespoke')),
    ('T3', 'adversarial patch or projection in front of the camera', 'Major',
     ('<= 1 month', 'expert', 'restricted', 'easy', 'standard'),
     ('<= 1 month', 'multiple experts', 'restricted', 'easy', 'bespoke')),
    ('T4', 'camera extrinsics overwritten via diagnostics', 'Major',
     ('<= 1 week', 'proficient', 'restricted', 'easy', 'standard'),
     ('<= 1 month', 'expert', 'strictly confidential', 'easy', 'standard')),
    ('T5', 'malicious firmware or model in a software update', 'Severe',
     ('<= 1 month', 'expert', 'restricted', 'unlimited', 'standard'),
     ('> 6 months', 'multiple experts', 'strictly confidential', 'unlimited', 'standard')),
    ('T6', 'model and keys read out through the debug port', 'Major',
     ('<= 1 week', 'proficient', 'public', 'moderate', 'standard'),
     ('<= 6 months', 'expert', 'confidential', 'moderate', 'bespoke')),
]
def ap(v):
    return sum(AP[k][x] for k, x in zip(('time', 'expert', 'know', 'window', 'equip'), v))
def risk(imp, f):
    return RISK[imp][FI.index(f)]

# ---------------------------------------------------------------- 5 SOTIF
def Q(x):  # upper tail of the standard normal
    return 0.5 * math.erfc(x / math.sqrt(2))
SOT = dict(n_neg=1e5, mu_day=5.5, mu_night=3.5, mu_nightfix=5.0, p_rn=0.02, p_rp_day=0.97, p_rp_night=0.95, fa_target=0.1, miss_target=0.10)
def sotif(tau, radar=True, night=False, mu=None):
    mu = mu if mu is not None else SOT['mu_night'] if night else SOT['mu_day']
    fa = SOT['n_neg'] * Q(tau) * (SOT['p_rn'] if radar else 1)
    det = Q(tau - mu) * ((SOT['p_rp_night'] if night else SOT['p_rp_day']) if radar else 1)
    return fa, 1 - det

def chi2_upper(k, cl=0.95):
    # upper bound on Poisson rate * T for k observed events: chi2(2k+2, cl)/2 ; small k closed forms via search
    lo, hi = 0.0, 100.0
    def cdf_poisson(k, m):
        return sum(math.exp(-m) * m ** i / math.factorial(i) for i in range(k + 1))
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf_poisson(k, mid) > 1 - cl: lo = mid
        else: hi = mid
    return lo

if __name__ == '__main__':
    print('== HARA')
    for i, sit, s, e, c in HARA:
        print(f'{i}: S{s} E{e} C{c} -> {asil(s, e, c):2}  {sit}')
    print('\n== FMEDA rear-view camera')
    rows, tot, rf, md, ml, spfm, lfm, dpf, pmhf = fmeda()
    for r in rows:
        print('%-42s lam %5.0f  dangerous %5.1f  DC/LC %.2f  residual/latent %.3f' % r)
    print(f'total {tot} FIT, residual {rf:.3f}, detected MPF {md:.1f}, latent MPF {ml:.2f}')
    print(f'SPFM {spfm*100:.2f} %  LFM {lfm*100:.2f} %  dual-point {dpf:.4f} FIT  PMHF {pmhf:.2f} FIT')
    print('\n== FTA SG1')
    for kw in ({}, dict(T=10000), dict(beta=0.0), dict(beta=0.10), dict(dc_c=0.99, dc_r=0.99)):
        r = fta(**kw)
        print(kw, {k: round(v, 6) for k, v in r.items()})
    print('\n== TARA')
    for i, th, imp, b, a in TARA:
        vb, va = ap(b), ap(a)
        print(f'{i} {imp:8} before AP {vb:2} {feas(vb):8} risk {risk(imp, feas(vb))} | after AP {va:2} {feas(va):8} risk {risk(imp, feas(va))}  {th}')
    print('\n== SOTIF')
    for tau in (3.0, 3.5, 4.0, 4.5):
        for radar in (False, True):
            for night in (False, True):
                fa, miss = sotif(tau, radar, night)
                print(f'tau {tau} radar {radar!s:5} night {night!s:5}: FA {fa:8.3f} /1e6 km  miss {miss*100:5.1f} %')
    print('night after targeted data (mu 5.0), tau 4, radar: FA %.3f miss %.1f %%' % (lambda r: (r[0], r[1]*100))(sotif(4.0, True, True, SOT['mu_nightfix'])))
    lo, hi = 3.0, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sotif(mid, False)[0] > SOT['fa_target'] else (lo, mid)
    print('camera only: threshold for AC1 %.2f, day miss %.1f %%' % (hi, sotif(hi, False)[1] * 100))
    for k in (0, 1, 2):
        m = chi2_upper(k)
        print(f'{k} events: rate*T <= {m:.3f}  -> km needed for 0.1/1e6 km: {m/0.1:.1f} million km')
