#!/usr/bin/env python3
"""Numbers quoted in the planning-control chapter (localization fusion, prediction, quintic lane change,
bicycle model, RSS, AR registration). Run: python3 pc_numbers.py"""
import numpy as np

def hdr(s): print('\n== ' + s)

# ---------------------------------------------------------------- 2. localization: GNSS + odometry + lane + landmarks
def localization(use_lane, use_lm, seed=1, corr=True):
    rng = np.random.default_rng(seed)
    dt, T, v = 0.01, 120.0, 25.0
    n = int(T / dt)
    # truth: straight road along x, car weaves slightly inside its lane
    t = np.arange(n) * dt
    xt = v * t
    yt = 0.25 * np.sin(2 * np.pi * t / 17.0)
    psit = np.arctan2(np.gradient(yt, dt), v)
    rt = np.gradient(psit, dt)
    # odometry: 0.5 % wheel scale error, gyro bias 0.02 deg/s
    v_meas = v * 1.005 + rng.normal(0, 0.05, n)
    r_meas = rt + np.deg2rad(0.02) + rng.normal(0, np.deg2rad(0.05), n)
    # GNSS error: Gauss-Markov (tau 20 s, sigma 1.0 m) + white 0.3 m, or white 1.04 m
    gm = np.zeros((n, 2)); a = np.exp(-dt / 20.0)
    for k in range(1, n):
        gm[k] = a * gm[k - 1] + np.sqrt(1 - a * a) * rng.normal(0, 1.0, 2)
    if not corr:
        gm = rng.normal(0, 1.0, (n, 2))
    X = np.array([0.0, 0.0, 0.0]); P = np.diag([4.0, 4.0, np.deg2rad(2) ** 2])
    est = np.zeros((n, 3)); sig = np.zeros((n, 2))
    Q = np.diag([0.02 ** 2, 0.02 ** 2, np.deg2rad(0.02) ** 2])
    def upd(z, H, R, h):
        nonlocal X, P
        S = H @ P @ H.T + R; K = P @ H.T @ np.linalg.inv(S)
        X = X + K @ (z - h); P = (np.eye(3) - K @ H) @ P
    for k in range(n):
        if k:
            c, s_ = np.cos(X[2]), np.sin(X[2])
            X = X + np.array([v_meas[k] * c * dt, v_meas[k] * s_ * dt, r_meas[k] * dt])
            F = np.array([[1, 0, -v_meas[k] * s_ * dt], [0, 1, v_meas[k] * c * dt], [0, 0, 1]])
            P = F @ P @ F.T + Q
        if k % 10 == 0:  # GNSS 10 Hz, filter assumes white sigma 1.04 m
            z = np.array([xt[k], yt[k]]) + gm[k] + rng.normal(0, 0.3, 2)
            upd(z, np.array([[1, 0, 0], [0, 1, 0]]), np.eye(2) * 1.04 ** 2, X[:2])
        if use_lane and k % 5 == 0:  # camera lateral offset to the mapped lane line, 20 Hz, 0.1 m
            upd(np.array([yt[k] + rng.normal(0, 0.1)]), np.array([[0, 1, 0]]), np.eye(1) * 0.1 ** 2, X[1:2])
        if use_lm and k > 0 and int(xt[k] // 150) != int(xt[k - 1] // 150):  # sign every 150 m, 0.3 m along road
            upd(np.array([xt[k] + rng.normal(0, 0.3)]), np.array([[1, 0, 0]]), np.eye(1) * 0.3 ** 2, X[0:1])
        est[k] = X; sig[k] = np.sqrt(np.diag(P)[:2])
    m = t > 10
    ex, ey = est[m, 0] - xt[m], est[m, 1] - yt[m]
    return np.sqrt(np.mean(ex ** 2)), np.sqrt(np.mean(ey ** 2)), np.mean(sig[m, 0]), np.mean(sig[m, 1]), \
        np.mean(np.abs(ey) > 2 * sig[m, 1]), np.percentile(np.abs(ey), 99)

hdr('Localization (RMS over 5 seeds, t>10 s): long RMS, lat RMS, filter 1-sigma long/lat, share |lat err|>2sigma, lat p99')
for name, ln, lm, corr in [('GNSS+odo (white GNSS)', 0, 0, False), ('GNSS+odo (correlated GNSS)', 0, 0, True),
                           ('+ lane markings', 1, 0, True), ('+ lane + landmarks', 1, 1, True)]:
    r = np.array([localization(ln, lm, s, corr) for s in range(5)]).mean(0)
    print(f'{name:28s} long {r[0]:.2f} m  lat {r[1]:.2f} m  sig {r[2]:.2f}/{r[3]:.2f}  out2sig {r[4]*100:.0f}%  latp99 {r[5]:.2f}')

# ---------------------------------------------------------------- 5. prediction of a lane-changing car
hdr('Prediction: target at 25 m/s starts a 3.5 m lane change (quintic, 5 s); predict at t0 = 1.0 s into it')
T, D, v = 5.0, 3.5, 25.0
def lc(t):
    u = np.clip(t / T, 0, 1); return D * (10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5)
def lcv(t):
    u = np.clip(t / T, 0, 1); return D * (30 * u ** 2 - 60 * u ** 3 + 30 * u ** 4) / T
t0 = 1.0
y0, vy0 = lc(t0), lcv(t0)
for h in [1, 2, 3, 4]:
    yt_ = lc(t0 + h)
    cv_lane = y0                      # constant velocity along the lane (heading = lane)
    cv_head = y0 + vy0 * h            # constant velocity along current heading
    print(f'h={h}s truth dy={yt_-y0:.2f}  CV-lane err {abs(yt_-cv_lane):.2f}  CV-heading err {abs(yt_-cv_head):.2f}')

# ---------------------------------------------------------------- 7. quintic lane change: comfort vs duration
hdr('Quintic lane change D=3.5 m: peak lateral accel 5.77 D/T^2, peak jerk 60 D/T^3, distance at 27.8 m/s')
for T in [3, 4, 5, 6, 8]:
    print(f'T={T}s  a_max={10/np.sqrt(3)*D/T**2:.2f} m/s2  j_max={60*D/T**3:.2f} m/s3  v_lat_max={1.875*D/T:.2f} m/s  dist={27.78*T:.0f} m')

# ---------------------------------------------------------------- 9. bicycle model: 'turn the wheel by 3 degrees'
hdr('Bicycle model: L=2.8 m, steering ratio 15, 100 km/h')
L, ratio, v = 2.8, 15.0, 100 / 3.6
Kus = np.deg2rad(2.0) / 9.81           # understeer gradient 2 deg/g (road wheel)
for hw in [1, 3, 6, 30, 90]:
    d = np.deg2rad(hw / ratio)
    k_kin = np.tan(d) / L
    # steady state: delta = L/R + Kus * v^2/R  ->  kappa = delta / (L + Kus v^2)
    k_dyn = d / (L + Kus * v ** 2)
    print(f'hand {hw:3d} deg -> road {hw/ratio:.2f} deg; kinematic R={1/k_kin:7.0f} m a_y={v*v*k_kin:5.2f}; '
          f'with understeer R={1/k_dyn:7.0f} m a_y={v*v*k_dyn:5.2f} m/s2')
vch = np.sqrt(L / Kus); print(f'characteristic speed sqrt(L/Kus) = {vch:.1f} m/s = {vch*3.6:.0f} km/h')
for vv in [5, 15, 27.8, 40]:
    print(f'v={vv:5.1f} yaw-rate gain kinematic {vv/L:.2f}  dynamic {vv/(L+Kus*vv*vv):.2f} 1/s per rad')
# parking: 30 deg road wheel (~450 deg hand)
print(f'parking: road wheel 33 deg -> R = {L/np.tan(np.deg2rad(33)):.2f} m (rear axle)')

# ---------------------------------------------------------------- 11. RSS longitudinal safe distance
hdr('RSS longitudinal: rho response, a_acc max accel during rho, b_min ego braking, b_max lead braking')
def rss(vr, vf, rho, aacc, bmin, bmax):
    vr2 = vr + rho * aacc
    return max(0.0, vr * rho + 0.5 * aacc * rho ** 2 + vr2 ** 2 / (2 * bmin) - vf ** 2 / (2 * bmax))
for kmh in [50, 100, 130]:
    v = kmh / 3.6
    d = rss(v, v, 0.5, 2.0, 4.0, 8.0); d2 = rss(v, v, 1.0, 2.0, 4.0, 8.0)
    print(f'{kmh} km/h: RSS(rho .5) {d:.0f} m = {d/v:.2f} s gap ; RSS(rho 1.0) {d2:.0f} m ; 2 s rule {2*v:.0f} m')
v = 100 / 3.6
print(f'100 km/h, ego b_min 6 instead of 4: {rss(v, v, 0.5, 2.0, 6.0, 8.0):.0f} m; same braking (b_min=b_max=8): {rss(v, v, 0.5, 2.0, 8.0, 8.0):.0f} m')
print(f'stopping distance from 100 km/h at 8 m/s2 after 0.5 s: {v*0.5+v*v/16:.0f} m')

# ---------------------------------------------------------------- 13. AR navigation registration
hdr('AR navigation: ground point mis-registration from pitch error, camera height 1.3 m')
h = 1.3
for dist in [10, 30, 60]:
    a = np.arctan2(h, dist)
    for e in [0.25, 0.5]:
        d2 = h / np.tan(a + np.deg2rad(e))
        print(f'point at {dist} m, pitch error {e} deg -> appears at {d2:.1f} m (shift {dist-d2:.1f} m)')
for e in [0.5, 1.0]:
    print(f'heading error {e} deg -> lateral shift at 50 m {50*np.tan(np.deg2rad(e)):.2f} m')
print(f'latency 100 ms at yaw rate 10 deg/s -> {1.0:.1f} deg error; at 30 m lateral {30*np.tan(np.deg2rad(1)):.2f} m')
