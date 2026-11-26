"""Market making: Avellaneda-Stoikov (2008) simulation and adverse selection (Sections 6.3 and 3.5).
Part 1 reproduces the paper's setting (s0=100, T=1, sigma=2, dt=0.005, A=140, k=1.5, gamma=0.1, 1000 paths):
inventory-skewed quotes vs symmetric quotes with the same spread.
Part 2 adds informed traders who know the next mid jump; markouts show what each fill is worth over time.
Run: python3 mm_sim.py
"""
import math, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
rng = np.random.default_rng(11)
s0, T, sig, dt, A, k, gam = 100.0, 1.0, 2.0, 0.005, 140.0, 1.5, 0.1
steps = int(T / dt)

def run(skew, paths=1000):
    prof, qs, spreads, qstd = [], [], [], []
    for _ in range(paths):
        s, q, x = s0, 0, 0.0; qpath = []
        for i in range(steps):
            tau = T - i * dt
            res = s - q * gam * sig ** 2 * tau if skew else s
            spr = gam * sig ** 2 * tau + 2 / gam * math.log(1 + gam / k)
            bid, ask = res - spr / 2, res + spr / 2
            spreads.append(spr)
            lb, la = A * math.exp(-k * (s - bid)), A * math.exp(-k * (ask - s))
            if rng.random() < lb * dt: q += 1; x -= bid
            if rng.random() < la * dt: q -= 1; x += ask
            s += sig * math.sqrt(dt) * (1 if rng.random() < 0.5 else -1)
            qpath.append(q)
        prof.append(x + q * s); qs.append(q); qstd.append(np.std(qpath))
    return np.mean(spreads), np.mean(prof), np.std(prof), np.mean(qs), np.std(qs), np.mean(qstd)
for name, sk in (("inventory-skewed (AS)", True), ("symmetric, same spread", False)):
    sp, mp, sdp, mq, sdq, qs = run(sk)
    print(f"{name:24s} avg spread {sp:.2f}  profit mean {mp:6.2f} sd {sdp:5.2f}  final q mean {mq:+.2f} sd {sdq:.2f}  intraday |q| sd {qs:.2f}")

# Part 2: adverse selection. Mid moves by +-J at random times; an informed trader sees the jump one step early.
def markouts(p_inf, n=400000, J=0.05, half=0.02, horizon=60):
    # news at random times; the price then drifts J over the next 10 steps (information is absorbed gradually)
    s = 100.0; mids = np.empty(n); jump = rng.random(n) < 0.02; sgn = np.where(rng.random(n) < 0.5, 1, -1)
    noise = rng.normal(0, 0.002, n); drift = np.zeros(n + 12)
    for i in np.nonzero(jump)[0]: drift[i + 1:i + 11] += J / 10 * sgn[i]
    for i in range(n): s += drift[i] + noise[i]; mids[i] = s
    fills = []   # (index, side of maker: +1 bought, -1 sold, informed?)
    for i in range(n - horizon - 1):
        if jump[i] and rng.random() < p_inf:                     # informed: buys right at up-news (maker sells)
            fills.append((i, -sgn[i], True))
        elif rng.random() < 0.05:
            fills.append((i, 1 if rng.random() < 0.5 else -1, False))
    out = {}
    for lab, want in (("uninformed", False), ("informed", True)):
        f = [(i, d) for i, d, inf in fills if inf == want]
        curve = []
        for h in (0, 1, 2, 5, 10, 20, 40, 60):
            v = np.mean([d * (mids[i + h] - mids[i]) + half for i, d in f])  # spread earned + mid move, per unit
            curve.append((h, float(v)))
        out[lab] = dict(n=len(f), curve=curve)
    allf = [(i, d) for i, d, _ in fills]
    out['all'] = [(h, float(np.mean([d * (mids[i + h] - mids[i]) + half for i, d in allf]))) for h in (0, 1, 2, 5, 10, 20, 40, 60)]
    return out
mk = markouts(0.5)
for lab in ("uninformed", "informed"):
    print(f"markout {lab:10s} n={mk[lab]['n']:6d} " + ' '.join(f"+{h}:{v*100:+.2f}c" for h, v in mk[lab]['curve']))
print("markout all fills          " + ' '.join(f"+{h}:{v*100:+.2f}c" for h, v in mk['all']))
(HERE / 'markouts.json').write_text(json.dumps(mk))
