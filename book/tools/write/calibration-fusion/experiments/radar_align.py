#!/usr/bin/env python3
"""Doppler-based radar yaw alignment (Figure 3.3): stationary detections satisfy v_r = -v_ego cos(theta_m + psi).
Simulates 400 detections of stationary targets with a 2.0 deg mounting yaw error and estimates psi by least squares.
Run: python3 radar_align.py"""
import numpy as np


def simulate(psi_deg=2.0, v=15.0, n=400, seed=5, s_az=0.5, s_rr=0.08):
    g = np.random.default_rng(seed)
    th_true = np.radians(g.uniform(-60, 60, n))            # true azimuth of stationary targets (vehicle frame)
    th_meas = th_true - np.radians(psi_deg) + np.radians(s_az) * g.standard_normal(n)
    rr = -v * np.cos(th_true) + s_rr * g.standard_normal(n)
    return th_meas, rr


def estimate(th_meas, rr, v=15.0):
    psi = 0.0
    for _ in range(10):                                     # Gauss-Newton on r(psi) = rr + v cos(th + psi)
        res = rr + v * np.cos(th_meas + psi)
        J = -v * np.sin(th_meas + psi)
        psi -= (J @ res) / (J @ J)
    res = rr + v * np.cos(th_meas + psi)
    sig = np.sqrt(res.var() / ((v * np.sin(th_meas + psi)) ** 2).sum())
    return psi, sig


if __name__ == '__main__':
    th, rr = simulate()
    psi, sig = estimate(th, rr)
    print('estimated yaw misalignment %.3f deg (1 sigma %.3f deg)' % (np.degrees(psi), np.degrees(sig)))
    # only near-boresight targets
    m = np.abs(th) < np.radians(5)
    psi2, sig2 = estimate(th[m], rr[m])
    print('only |theta| < 5 deg (%d detections): %.3f deg (1 sigma %.3f deg)' % (m.sum(), np.degrees(psi2), np.degrees(sig2)))
