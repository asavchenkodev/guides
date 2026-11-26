#!/usr/bin/env python3
"""Polar-to-Cartesian uncertainty (Figure 8.3): Monte Carlo truth versus EKF linearisation versus unscented transform.
A sensor at the origin measures range r = 20 m (sigma 0.3 m) and azimuth 0 with sigma_theta.
Run: python3 banana.py"""
import numpy as np


def compute(sig_deg, r=20.0, sr=0.3, n=20000, seed=3):
    st = np.radians(sig_deg)
    g = np.random.default_rng(seed)
    rr = r + sr * g.standard_normal(n)
    th = st * g.standard_normal(n)
    pts = np.column_stack([rr * np.cos(th), rr * np.sin(th)])
    mc_mean, mc_cov = pts.mean(0), np.cov(pts.T)
    # EKF: mean = h(mean), cov = J R J^T at theta = 0
    J = np.array([[1.0, 0.0], [0.0, r]])
    ekf_mean, ekf_cov = np.array([r, 0.0]), J @ np.diag([sr**2, st**2]) @ J.T
    # unscented transform, n = 2, alpha = 1, beta = 2, kappa = 1 (lambda = 1)
    nx, lam = 2, 1.0
    L = np.linalg.cholesky((nx + lam) * np.diag([sr**2, st**2]))
    mu = np.array([r, 0.0])
    sig = [mu] + [mu + L[:, i] for i in range(nx)] + [mu - L[:, i] for i in range(nx)]
    wm = np.array([lam / (nx + lam)] + [1 / (2 * (nx + lam))] * (2 * nx))
    wc = wm.copy(); wc[0] += 1 - 1 + 2          # + (1 - alpha^2 + beta) with alpha = 1, beta = 2
    Y = np.array([[s[0] * np.cos(s[1]), s[0] * np.sin(s[1])] for s in sig])
    ut_mean = wm @ Y
    ut_cov = sum(w * np.outer(y - ut_mean, y - ut_mean) for w, y in zip(wc, Y))
    return dict(pts=pts, mc=(mc_mean, mc_cov), ekf=(ekf_mean, ekf_cov), ut=(ut_mean, ut_cov), sigma_pts=Y)


def nees(pts, mean, cov):
    d = pts - mean
    return float(np.mean(np.einsum('ij,jk,ik->i', d, np.linalg.inv(cov), d)))


if __name__ == '__main__':
    for s in (2.0, 15.0):
        c = compute(s)
        print('sigma_theta %.0f deg' % s)
        for k in ('mc', 'ekf', 'ut'):
            m, P = c[k]
            print('  %-3s mean x %.3f  sx %.3f sy %.3f  NEES of MC samples %.2f' % (k, m[0], np.sqrt(P[0, 0]), np.sqrt(P[1, 1]), nees(c['pts'], m, P)))
