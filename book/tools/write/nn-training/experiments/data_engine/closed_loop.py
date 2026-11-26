"""Toy closed loop for Section 15.6: a pedestrian steps out from behind a parked vehicle, a camera detector
(per-frame hit probability depending on visibility, distance and night, with bursty misses), a 3-of-5 track
confirmation and a braking-only AEB planner. Failures are attributed by counterfactual substitution:
replace the detector by an oracle, then also the confirmation, and see which substitution removes the collision.
The numbers illustrate the method; they are not properties of any real system.
Run: python3 closed_loop.py"""
import numpy as np
from math import erf, sqrt

DT, A_BRAKE, LAT_ACT, MARGIN = 0.05, 8.0, 0.30, 2.0   # 20 Hz camera, 8 m/s2, 300 ms actuation, 2 m margin
N = 20000

def phi_inv(p):                      # inverse normal CDF (Acklam-free: bisection is fine here)
    lo, hi = -9.0, 9.0
    for _ in range(60):
        m = (lo + hi) / 2
        if 0.5 * (1 + erf(m / sqrt(2))) < p: lo = m
        else: hi = m
    return (lo + hi) / 2
PHI_INV = np.array([phi_inv(p) for p in np.linspace(0, 1, 1001)])

def p_hit(vis, dist, night, night_boost=0.0):
    near, far = (0.97, 0.85) if not night else (0.88 + night_boost * 0.5, 0.50 + night_boost)
    base = near + (far - near) * np.clip((dist - 10) / 40, 0, 1)
    return base * np.clip((vis - 0.2) / 0.6, 0, 1)

def scenario(rng):
    return dict(v0=rng.uniform(20, 60) / 3.6, ttc0=rng.uniform(1.2, 4.5), vp=rng.uniform(1.0, 2.0),
                night=rng.random() < 0.3, z=None, seed=int(rng.integers(1 << 30)))

def run(sc, detector='model', confirm=(3, 5), night_boost=0.0, rho=0.85):
    v0, vp = sc['v0'], sc['vp']
    xp = v0 * sc['ttc0']                                # pedestrian's longitudinal position
    t_in, t_out = (2.5 - 1.2) / vp, (2.5 + 1.2) / vp    # in the conflict zone (|y| < 1.2 m)
    r = np.random.default_rng(sc['seed'])
    T = int(8 / DT)
    eps = r.standard_normal(T); z = np.empty(T); z[0] = eps[0]
    for k in range(1, T): z[k] = rho * z[k - 1] + sqrt(1 - rho ** 2) * eps[k]   # bursty latent (AR(1))
    x, v, hits, confirmed, t_brake, frames_vis, frames_hit = 0.0, v0, [], False, None, 0, 0
    for k in range(T):
        t = k * DT
        if x >= xp:                                   # reached the pedestrian's line
            hit = t_in <= t <= t_out
            return dict(collision=hit, v_imp=v * 3.6 if hit else 0.0, t_brake=t_brake, fv=frames_vis, fh=frames_hit)
        if v <= 0:
            return dict(collision=False, v_imp=0.0, t_brake=t_brake, fv=frames_vis, fh=frames_hit)
        vis = np.clip(t / 0.4, 0, 1) if t < t_out else 0.0  # emerges over 0.4 s, gone once across
        dist = xp - x
        if detector == 'oracle':
            d = vis >= 0.5
        else:
            p = p_hit(vis, dist, sc['night'], night_boost)
            d = z[k] < PHI_INV[int(round(p * 1000))] if p > 0 else False
        if vis >= 0.5:
            frames_vis += 1; frames_hit += int(d)
        hits.append(d)
        m, n = confirm
        if not confirmed and sum(hits[-n:]) >= m: confirmed = True
        if confirmed and t_brake is None and t <= t_out:
            if dist <= v * v / (2 * A_BRAKE) + v * LAT_ACT + MARGIN: t_brake = t
        if t_brake is not None and t >= t_brake + LAT_ACT: v = max(0.0, v - A_BRAKE * DT)
        x += v * DT
    return dict(collision=False, v_imp=0.0, t_brake=t_brake, fv=frames_vis, fh=frames_hit)

def campaign(night_boost=0.0, seed=7):
    rng = np.random.default_rng(seed); scs = [scenario(rng) for _ in range(N)]
    res = [run(s, night_boost=night_boost) for s in scs]
    return scs, res

if __name__ == '__main__':
    scs, res = campaign()
    col = [i for i, r in enumerate(res) if r['collision']]
    fv = sum(r['fv'] for r in res); fh = sum(r['fh'] for r in res)
    fvn = sum(r['fv'] for s, r in zip(scs, res) if s['night']); fhn = sum(r['fh'] for s, r in zip(scs, res) if s['night'])
    print(f'variants {N}, night {sum(s["night"] for s in scs)}; collisions {len(col)} ({len(col)/N:.2%})')
    print(f'open-loop frame recall (vis>=0.5): all {fh/fv:.3f}, day {(fh-fhn)/(fv-fvn):.3f}, night {fhn/fvn:.3f}')
    cats = {'unavoidable': [], 'detector': [], 'confirmation': [], 'other': []}
    for i in col:
        s = scs[i]
        if not run(s, detector='oracle')['collision']: cats['detector'].append(i)
        elif not run(s, detector='oracle', confirm=(1, 1))['collision']: cats['confirmation'].append(i)
        else: cats['unavoidable'].append(i)
    for c, L in cats.items(): print(f'  root cause {c:13s} {len(L):4d}  {len(L)/max(1,len(col)):.0%}')
    det = cats['detector']
    night = sum(scs[i]['night'] for i in det)
    print(f'detector-caused: night {night} ({night/len(det):.0%}); night share of all variants 30%')
    far = sum(scs[i]['v0'] * scs[i]['ttc0'] > 30 for i in det)
    print(f'detector-caused with emergence beyond 30 m: {far} ({far/len(det):.0%})')
    ttc = np.array([scs[i]['ttc0'] for i in det]); print(f'detector-caused ttc0 median {np.median(ttc):.2f} s')
    # does the same model with the detector's misses spread out (rho=0) fail less? (burstiness)
    nb = sum(run(scs[i], rho=0.0)['collision'] for i in col)
    print(f'same collisions re-run with independent misses (rho=0): {nb} of {len(col)} still collide')
    # the data-engine fix: mined night data raises night far-range hit rate by 0.2 (assumed effect of retraining)
    scs2, res2 = campaign(night_boost=0.2)
    col2 = [i for i, r in enumerate(res2) if r['collision']]
    fvn2 = sum(r['fv'] for s, r in zip(scs2, res2) if s['night']); fhn2 = sum(r['fh'] for s, r in zip(scs2, res2) if s['night'])
    print(f'after night-data fix: night frame recall {fhn2/fvn2:.3f}; collisions {len(col2)} ({len(col2)/N:.2%})')
    print(f'  night collisions before {sum(scs[i]["night"] for i in col)} after {sum(scs2[i]["night"] for i in col2)}')
    print(f'  unavoidable stay: {sum(run(scs2[i], detector="oracle", confirm=(1,1))["collision"] for i in col2)}')
    import json, pathlib
    json.dump(dict(variants=N, collisions=len(col), unavoidable=len(cats['unavoidable']), detector=len(det),
                   confirmation=len(cats['confirmation']), night_share_all=sum(s['night'] for s in scs) / N,
                   night_share_det=night / len(det), ttc_det=float(np.median(ttc)),
                   ttc_all=float(np.median([s['ttc0'] for s in scs])), recall_all=fh / fv, recall_day=(fh - fhn) / (fv - fvn),
                   night_recall_before=fhn / fvn, night_recall_after=fhn2 / fvn2, collisions_after=len(col2),
                   night_col_before=sum(scs[i]['night'] for i in col), night_col_after=sum(scs2[i]['night'] for i in col2),
                   rho0_still=int(nb)), open(pathlib.Path(__file__).with_name('closed_loop.json'), 'w'), indent=1)
