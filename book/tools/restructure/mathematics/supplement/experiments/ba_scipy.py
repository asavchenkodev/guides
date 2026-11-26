"""Synthetic bundle adjustment for mathematics chapter 19: writes ba_problem.txt (read by ba_ceres.cpp) and solves the
same problem with scipy.optimize.least_squares. Run: python3 ba_scipy.py   (numpy, scipy)

World frame = first camera frame (z forward). 6 cameras on a 50 deg arc of a 15 m circle, all looking at 300 points
in an 8 x 5 x 8 m box around the circle centre.
Pinhole f=800 px, principal point (640,400), image 1280x800. Noise 0.5 px; 5 % of observations replaced by random
pixels (gross outliers). Initial guess: rotations +-0.5 deg, translations +-0.05 m, points triangulated with a
pairwise RANSAC over each point's views (the outliers stay in the problem).
Gauge: camera 0 fixed, x translation of camera 1 fixed (sets the scale)."""
import time
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial.transform import Rotation as Rot

HERE = Path(__file__).resolve().parent
rng = np.random.default_rng(11)
F, CX, CY, W, H = 800.0, 640.0, 400.0, 1280, 800
NC, NP = 6, 300
pts = np.c_[rng.uniform(-4, 4, NP), rng.uniform(-2.5, 2.5, NP), 15 + rng.uniform(-4, 4, NP)]
# camera c sits on a 15 m circle around (0, 0, 15) at angle theta_c and looks at the centre:
# X_cam = R_c X_world + t_c with R_c = Ry(theta_c), t_c = -R_c C_c
theta = np.radians(np.linspace(0, 50, NC))
rv_true = np.c_[rng.normal(0, .01, NC), theta, rng.normal(0, .01, NC)]; rv_true[0] = 0
centers = np.c_[15 * np.sin(theta), np.zeros(NC), 15 - 15 * np.cos(theta)]
t_true = np.array([-Rot.from_rotvec(rv_true[c]).apply(centers[c]) for c in range(NC)])


def project(rv, t, X):
    p = Rot.from_rotvec(rv).apply(X) + t
    return np.c_[F * p[:, 0] / p[:, 2] + CX, F * p[:, 1] / p[:, 2] + CY]


obs = []
for c in range(NC):
    uv = project(rv_true[c], t_true[c], pts)
    for j in range(NP):
        if 0 <= uv[j, 0] < W and 0 <= uv[j, 1] < H:
            obs.append((c, j, *(uv[j] + rng.normal(0, .5, 2))))
obs = np.array(obs)
out = rng.random(len(obs)) < 0.05
obs[out, 2] = rng.uniform(0, W, out.sum()); obs[out, 3] = rng.uniform(0, H, out.sum())
cam_i, pt_i = obs[:, 0].astype(int), obs[:, 1].astype(int)

rv0 = rv_true + rng.normal(0, np.radians(0.5), (NC, 3)); t0 = t_true + rng.normal(0, .05, (NC, 3))
rv0[0], t0[0] = rv_true[0], t_true[0]; t0[1, 0] = t_true[1, 0]


def dlt(rows):
    # linear (DLT) triangulation from observation rows (c, j, u, v) with the initial cameras
    A = []
    K = np.array([[F, 0, CX], [0, F, CY], [0, 0, 1]])
    for (c, jj, u, v) in rows:
        P = K @ np.c_[Rot.from_rotvec(rv0[int(c)]).as_matrix(), t0[int(c)]]
        A += [u * P[2] - P[0], v * P[2] - P[1]]
    X = np.linalg.svd(np.array(A))[2][-1]
    return X[:3] / X[3]


def triangulate(j, thr=8.0):
    # tiny RANSAC: triangulate from every pair of views, keep the pair that most views agree with (< thr px),
    # then re-triangulate from those inliers. Real pipelines verify tracks like this before bundle adjustment.
    rows = obs[obs[:, 1] == j][:, :4]; best = None
    for a in range(len(rows)):
        for b in range(a + 1, len(rows)):
            X = dlt(rows[[a, b]])
            err = [np.hypot(*(project(rv0[int(c)], t0[int(c)], X[None])[0] - (u, v))) for c, _, u, v in rows]
            inl = np.array(err) < thr
            if best is None or inl.sum() > best.sum():
                best = inl
    return dlt(rows[best])


X0 = np.array([triangulate(j) for j in range(NP)])
X0_naive = np.array([dlt(obs[obs[:, 1] == j][:, :4]) for j in range(NP)])   # for the initial-guess pitfall

with open(HERE / 'ba_problem.txt', 'w') as fh:
    fh.write(f"{NC} {NP} {len(obs)}\n")
    for c in range(NC):
        fh.write(' '.join(f'{v:.10g}' for v in (*rv0[c], *t0[c], *rv_true[c], *t_true[c])) + '\n')
    for j in range(NP):
        fh.write(' '.join(f'{v:.10g}' for v in (*X0[j], *pts[j])) + '\n')
    for o, isout in zip(obs, out):
        fh.write(f"{int(o[0])} {int(o[1])} {o[2]:.6f} {o[3]:.6f} {int(isout)}\n")
txt = (HERE / 'ba_problem.txt').read_text().split('\n')
for j in range(NP):        # same problem, naive initial points (Section 19.4 pitfall)
    txt[1 + NC + j] = ' '.join(f'{v:.10g}' for v in (*X0_naive[j], *pts[j]))
(HERE / 'ba_problem_naive.txt').write_text('\n'.join(txt))

# free parameters: cams 1..5 (rv 3 + t 3, minus t_x of cam 1) and all points
def unpack(x):
    rv, t = rv0.copy(), t0.copy(); k = 0
    for c in range(1, NC):
        rv[c] = x[k:k + 3]; k += 3
        if c == 1:
            t[c, 1:] = x[k:k + 2]; k += 2
        else:
            t[c] = x[k:k + 3]; k += 3
    return rv, t, x[k:].reshape(NP, 3)


def pack(rv, t, X):
    parts = []
    for c in range(1, NC):
        parts += [rv[c], t[c, 1:] if c == 1 else t[c]]
    return np.concatenate(parts + [X.ravel()])


def residuals(x):
    rv, t, X = unpack(x)
    R = Rot.from_rotvec(rv[cam_i]); p = R.apply(X[pt_i]) + t[cam_i]
    return np.c_[F * p[:, 0] / p[:, 2] + CX - obs[:, 2], F * p[:, 1] / p[:, 2] + CY - obs[:, 3]].ravel()


ncam = 5 * 6 - 1
S = lil_matrix((2 * len(obs), ncam + 3 * NP), dtype=int)
off = {1: 0}; k = 5
for c in range(2, NC):
    off[c] = k; k += 6
for i, (c, j) in enumerate(zip(cam_i, pt_i)):
    if c > 0:
        w = 5 if c == 1 else 6
        S[2 * i:2 * i + 2, off[c]:off[c] + w] = 1
    S[2 * i:2 * i + 2, ncam + 3 * j:ncam + 3 * j + 3] = 1
x0 = pack(rv0, t0, X0)


def report(name, r, dt):
    rv, t, X = unpack(r.x); e = residuals(r.x).reshape(-1, 2)
    inl = np.sqrt((e[~out] ** 2).sum(1)); rot_err = [np.degrees(np.linalg.norm((Rot.from_rotvec(rv[c]) * Rot.from_rotvec(rv_true[c]).inv()).as_rotvec())) for c in range(NC)]
    bad = int((np.linalg.norm(X - pts, axis=1) > 1).sum())
    print(f"{name}: nfev {r.nfev}, njev {r.njev}, points off by > 1 m: {bad}, time {dt:.2f} s, inlier RMS {np.sqrt((inl ** 2).mean()):.3f} px, "
          f"point RMS error {np.sqrt(((X - pts) ** 2).sum(1).mean()) * 100:.1f} cm, max rot err {max(rot_err):.3f} deg, status {r.status}")


e0 = residuals(x0).reshape(-1, 2)
print(f"observations {len(obs)} ({out.sum()} outliers), parameters {x0.size}, residuals {2 * len(obs)}")
print(f"initial point RMS error {np.sqrt(((X0 - pts) ** 2).sum(1).mean()) * 100:.1f} cm, worst {np.sqrt(((X0 - pts) ** 2).sum(1)).max():.2f} m")
print(f"initial inlier RMS {np.sqrt((e0[~out] ** 2).sum(1).mean()):.2f} px, Jacobian fill {S.nnz / (S.shape[0] * S.shape[1]) * 100:.2f} %")
for name, kw in (("linear loss, sparse", dict(loss='linear')),
                 ("huber f_scale=1, sparse", dict(loss='huber', f_scale=1.0)),
                 ("cauchy f_scale=1, sparse", dict(loss='cauchy', f_scale=1.0))):
    t1 = time.perf_counter(); r = least_squares(residuals, x0, jac_sparsity=S, x_scale='jac', method='trf', **kw)
    report(name, r, time.perf_counter() - t1)
# same Cauchy problem with the exact (dense SVD) trust-region subproblem; the Jacobian is still finite differences
from scipy.optimize._numdiff import approx_derivative
Scsr = S.tocsr()
for loss in ('cauchy', 'huber'):
    t1 = time.perf_counter()
    r = least_squares(residuals, x0, jac=lambda x: approx_derivative(residuals, x, sparsity=Scsr).toarray(),
                      method='trf', tr_solver='exact', loss=loss, f_scale=1.0, x_scale='jac')
    report(f"{loss} f_scale=1, tr_solver='exact'", r, time.perf_counter() - t1)
