"""Articulation (hitch) angle: camera-only vs kinematic model vs fused (Section 6.3).
Truth: kinematic tractor-semitrailer, effective trailer wheelbase 8.3 m (tri-axle group, longer than the
7.7 m geometric distance the model assumes). Camera: 15 Hz, sigma 0.8 deg, 3 % outliers, 6 s dropout (glare).
Yaw rate: bias 0.2 deg/s, noise 0.3 deg/s. Writes articulation_series.json for the figure.
Run: python3 articulation_fusion.py"""
import json, math
import numpy as np
rng = np.random.default_rng(7)
L1, a, L2_true, L2_model = 3.6, 0.5, 8.3, 7.7
dt, T = 1 / 15, 120.0
n = int(T / dt)
t = np.arange(n) * dt
v = 3 + 5 * (0.5 - 0.5 * np.cos(2 * math.pi * t / 60))            # 3 .. 8 m/s
delta = np.zeros(n)                                                  # steering: right turn, left turn, roundabout, lane change
for t0, t1, d in [(10, 18, -0.30), (30, 38, 0.32), (55, 75, 0.22), (90, 93, 0.05), (93, 96, -0.05)]:
    m = (t >= t0) & (t < t1); delta[m] = d
delta = np.convolve(delta, np.ones(15) / 15, mode='same')           # smooth steering ramps
w = v * np.tan(delta) / L1

def step(th, w_, v_, L2):
    return th + dt * (w_ - (v_ * math.sin(th) + a * w_ * math.cos(th)) / L2)

th = np.zeros(n)
for k in range(1, n): th[k] = step(th[k - 1], w[k - 1], v[k - 1], L2_true)

cam = th + np.radians(0.8) * rng.standard_normal(n)
out = rng.random(n) < 0.03; cam[out] += np.radians(rng.choice([-10, 10], out.sum()))
valid = ~((t >= 60) & (t < 66))                                      # glare / dirt: no measurement
w_meas = w + np.radians(0.2) + np.radians(0.3) * rng.standard_normal(n)
v_meas = v * (1 + 0.01 * rng.standard_normal(n))

cam_hold = cam.copy()                                                # camera only: hold last value in dropout
for k in range(n):
    if not valid[k]: cam_hold[k] = cam_hold[k - 1]
model = np.zeros(n)                                                  # model only (dead reckoning)
for k in range(1, n): model[k] = step(model[k - 1], w_meas[k - 1], v_meas[k - 1], L2_model)

def kf(L2, gate=True):
    x, P, Q, R = 0.0, 1e-2, np.radians(0.25) ** 2, np.radians(0.8) ** 2
    est, rej = np.zeros(n), 0
    for k in range(n):
        if k:
            x = step(x, w_meas[k - 1], v_meas[k - 1], L2); P += Q
        if valid[k]:
            r, S = cam[k] - x, P + R
            if gate and r * r > 9 * S: rej += 1
            else:
                K = P / S; x += K * r; P *= (1 - K)
        est[k] = x
    return est, rej
fused, rej = kf(L2_model)
fused_ng, _ = kf(L2_model, gate=False)

# trailer wheelbase from a turn: least squares on  th_dot - w = -(v sin th + a w cos th) / L2
m = valid & (np.abs(w) > 0.02)
thd = np.gradient(fused, dt)
A = -(v_meas * np.sin(fused) + a * w_meas * np.cos(fused))
L2_est = float((A[m] @ A[m]) / (A[m] @ (thd - w_meas)[m]))

deg = np.degrees
def rmse(e): return float(np.sqrt(np.mean(deg(e) ** 2)))
drop = (t >= 60) & (t < 66)
print(f"max |articulation| in the drive: {deg(np.abs(th)).max():.1f} deg")
for name, e in [("camera only (hold in dropout)", cam_hold - th), ("model only (L2 7.7, gyro bias)", model - th),
                ("fused KF without gate", fused_ng - th), ("fused KF with 3-sigma gate", fused - th)]:
    print(f"{name:32s} RMSE {rmse(e):5.2f} deg  max {deg(np.abs(e)).max():5.2f} deg  max in dropout {deg(np.abs(e[drop])).max():5.2f} deg")
print(f"gate rejected {rej} of {out.sum()} injected outliers (plus noise)")
print(f"trailer wheelbase estimated from the drive: {L2_est:.2f} m (true effective 8.3, geometric 7.7)")
idx = np.arange(0, n, 3)
json.dump({k: [round(float(x), 3) for x in arr[idx]] for k, arr in
           dict(t=t, truth=deg(th), cam=deg(cam_hold), model=deg(model), fused=deg(fused)).items()},
          open('articulation_series.json', 'w'))
