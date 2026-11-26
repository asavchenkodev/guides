#!/usr/bin/env python3
"""Worked EKF update of chapter 8.4: one radar detection (range, azimuth, range rate) of the pedestrian.

World origin is placed at the radar at the measurement time, axes aligned with the radar (x forward, y left).
State x = [px, py, vx, vy] over ground; the ego (and radar) moves with v_ego = (10, 0) m/s.
Run: python3 ekf_worked.py
"""
import numpy as np
np.set_printoptions(precision=4, suppress=True)

v_ego = np.array([10.0, 0.0])
x = np.array([24.6, -1.95, 0.1, 1.1])                  # predicted state (camera-led track)
P = np.diag([1.5**2, 0.08**2, 0.8**2, 0.5**2])         # predicted covariance
z = np.array([24.05, np.radians(-4.70), -10.05])      # radar: r [m], azimuth [rad], range rate [m/s]
R = np.diag([0.25**2, np.radians(1.0)**2, 0.1**2])


def h(x):
    dx, dy = x[0], x[1]
    ux, uy = x[2] - v_ego[0], x[3] - v_ego[1]
    r = np.hypot(dx, dy)
    return np.array([r, np.arctan2(dy, dx), (dx * ux + dy * uy) / r])


def H_of(x):
    dx, dy = x[0], x[1]
    ux, uy = x[2] - v_ego[0], x[3] - v_ego[1]
    r = np.hypot(dx, dy)
    c = ux * dy - uy * dx
    return np.array([[dx / r, dy / r, 0, 0],
                     [-dy / r**2, dx / r**2, 0, 0],
                     [dy * c / r**3, -dx * c / r**3, dx / r, dy / r]])


hx = h(x)
H = H_of(x)
y = z - hx
S = H @ P @ H.T + R
K = P @ H.T @ np.linalg.inv(S)
xn = x + K @ y
I = np.eye(4)
Pn = (I - K @ H) @ P @ (I - K @ H).T + K @ R @ K.T     # Joseph form
nis = y @ np.linalg.solve(S, y)

# numerical Jacobian check
eps = 1e-6
Hn = np.column_stack([(h(x + eps * e) - h(x - eps * e)) / (2 * eps) for e in I])
assert np.allclose(H, Hn, atol=1e-6), (H, Hn)

print('h(x-)  =', hx, ' azimuth deg', np.degrees(hx[1]))
print('H =\n', H)
print('innovation y =', y, ' azimuth deg', np.degrees(y[1]))
print('S =\n', S)
print('sqrt diag S', np.sqrt(np.diag(S)), ' (azimuth deg', np.degrees(np.sqrt(S[1, 1])), ')')
print('K =\n', K)
print('x+ =', xn)
print('sigma prior', np.sqrt(np.diag(P)))
print('sigma post ', np.sqrt(np.diag(Pn)))
print('P+ =\n', Pn)
print('NIS =', nis, '(99% gate for 3 dof: 11.34)')
# position correlation after update
print('corr px,py post', Pn[0, 1] / np.sqrt(Pn[0, 0] * Pn[1, 1]))
# iterate once more (IEKF) to see linearisation effect
xi = xn.copy()
for _ in range(3):
    Hi = H_of(xi)
    Si = Hi @ P @ Hi.T + R
    Ki = P @ Hi.T @ np.linalg.inv(Si)
    xi = x + Ki @ (z - h(xi) - Hi @ (x - xi))
print('IEKF x+ =', xi, ' diff to EKF', xi - xn)
