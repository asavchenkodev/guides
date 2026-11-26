#!/usr/bin/env python3
"""Linear MPC for a lateral lane change at 100 km/h with lateral acceleration and jerk limits (OSQP).
State [y, psi, kappa], input kappa_dot; a_y = v^2 kappa, jerk = v^2 kappa_dot. Writes mpc.json for Figure 10.3
and prints the numbers quoted in Section 10.3. Run: python3 mpc.py   (pip install osqp scipy)"""
import json, time
from pathlib import Path
import numpy as np, scipy.sparse as sp, osqp

v, dt, L = 27.8, 0.05, 2.8
A = np.array([[1, v * dt, 0.5 * v * v * dt * dt], [0, 1, v * dt], [0, 0, 1]])
B = np.array([[v * v * dt ** 3 / 6], [v * dt * dt / 2], [dt]])
AY, JK = 2.0, 5.0                                   # |a_y| <= 2 m/s^2, |jerk| <= 5 m/s^3
kmax, kdmax = AY / v ** 2, JK / v ** 2

def yref(t, t0=1.0, T=3.0, D=3.5):                  # requested lane change: 3 s quintic starting at t = 1 s
    u = np.clip((t - t0) / T, 0, 1); return D * (10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5)

def build(N, q=10.0, qpsi=0.5, qa=0.2, r=0.02):
    nx, nu = 3, 1
    # variables z = [x1..xN, u0..u_{N-1}]
    Qd = sp.diags([q, qpsi * v ** 2, qa * v ** 4])          # y error, lateral velocity, lateral accel
    P = sp.block_diag([sp.kron(sp.eye(N), Qd), sp.eye(N) * r * v ** 4], format='csc')
    Ax = sp.kron(sp.eye(N), -sp.eye(nx)) + sp.kron(sp.eye(N, k=-1), sp.csr_matrix(A))
    Bu = sp.kron(sp.eye(N), sp.csr_matrix(B))
    Aeq = sp.hstack([Ax, Bu])
    # inequality: kappa bounds on states, kappa_dot bounds on inputs
    sel = sp.kron(sp.eye(N), sp.csr_matrix(np.array([[0, 0, 1.0]])))
    Ain = sp.vstack([sp.hstack([sel, sp.csr_matrix((N, N))]), sp.hstack([sp.csr_matrix((N, N * nx)), sp.eye(N)])])
    Acon = sp.vstack([Aeq, Ain], format='csc')
    prob = osqp.OSQP()
    lo = np.r_[np.zeros(N * nx), -kmax * np.ones(N), -kdmax * np.ones(N)]
    hi = np.r_[np.zeros(N * nx), kmax * np.ones(N), kdmax * np.ones(N)]
    prob.setup(P, np.zeros(N * nx + N), Acon, lo, hi, verbose=False, eps_abs=1e-7, eps_rel=1e-7, warm_start=True, polish=True)
    return prob, lo, hi, q, nx

def run(N, snaps=()):
    prob, lo, hi, q, nx = build(N)
    x = np.zeros(3); hist = []; times = []; shots = {}
    for k in range(int(7.0 / dt)):
        t = k * dt
        refs = yref(t + dt * np.arange(1, N + 1))
        qv = np.zeros(N * nx + N); qv[0:N * nx:3] = -q * refs
        b = np.zeros(N * nx); b[:3] = -A @ x
        lo[:N * nx] = b; hi[:N * nx] = b
        prob.update(q=qv, l=lo, u=hi)
        t0 = time.perf_counter(); res = prob.solve(); times.append(time.perf_counter() - t0)
        u = res.x[N * nx]
        if round(t, 3) in snaps:
            pred = res.x[:N * nx].reshape(N, 3)
            shots[str(round(t, 2))] = {'pred': [[round(t + dt * (i + 1), 3), round(p[0], 3)] for i, p in enumerate(pred)]}
        hist.append([round(t, 3), round(x[0], 4), round(v * v * x[2], 3), round(yref(t), 4)])
        x = A @ x + B[:, 0] * u
    h = np.array(hist)
    return h, shots, np.array(times)

out = {'dt': dt, 'AY': AY}
for N, name in [(40, 'long'), (8, 'short')]:
    h, shots, tm = run(N, snaps=(0.5, 1.5, 2.5, 3.5))
    err = h[:, 1] - h[:, 3]
    start = h[np.argmax(np.abs(h[:, 2]) > 0.05), 0]
    print(f'N={N} ({N*dt:.1f} s horizon): RMS err {np.sqrt(np.mean(err**2)):.3f} m, max |err| {np.abs(err).max():.2f} m, '
          f'peak a_y {np.abs(h[:,2]).max():.2f} m/s2, overshoot {max(0, h[:,1].max()-3.5):.3f} m, starts steering at t={start:.2f} s, '
          f'solve median {np.median(tm)*1e3:.2f} ms p99 {np.percentile(tm,99)*1e3:.2f} ms')
    out[name] = {'hist': h.tolist(), 'shots': shots, 'N': N}
print(f'reference peak a_y {10/np.sqrt(3)*3.5/9:.2f} m/s2 (needs more than the {AY} m/s2 limit); road-wheel limit '
      f'{np.degrees(np.arctan(kmax*L)):.2f} deg = hand wheel {15*np.degrees(np.arctan(kmax*L)):.1f} deg at ratio 15')
Path(__file__).with_name('mpc.json').write_text(json.dumps(out, separators=(',', ':')))
