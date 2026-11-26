"""Numbers quoted in mathematics chapters 17 (Lie groups) and 18 (automatic differentiation).
Run: python3 lie_autodiff.py   (numpy)"""
import math
import numpy as np

rng = np.random.default_rng(3)


def hat(w):
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])


def exp_so3(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3) + hat(w)
    K = hat(w / th)
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def log_so3(R):
    c = np.clip((np.trace(R) - 1) / 2, -1, 1); th = math.acos(c)
    if th < 1e-12:
        return np.zeros(3)
    return th / (2 * math.sin(th)) * np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])


print("== Ch17")
w = np.array([0.0, 0.0, math.pi / 2]); R = exp_so3(w)
print("exp([0,0,pi/2])\n", R.round(4), "\nlog back", log_so3(R).round(6))
Rn = np.eye(3) + hat(w)   # additive (first-order) update
print("I + hat(w) for 90 deg: det", round(np.linalg.det(Rn), 4), "||R^T R - I||", round(np.linalg.norm(Rn.T @ Rn - np.eye(3)), 4))
w2 = np.array([0, 0, 0.01]); Rn2 = np.eye(3) + hat(w2)
print("I + hat(w) for 0.01 rad: det-1", f"{np.linalg.det(Rn2) - 1:.2e}")
# drift of repeated additive small updates vs exp
Ra, Re = np.eye(3), np.eye(3)
for _ in range(1000):
    d = rng.normal(0, 0.01, 3); Ra = Ra + Ra @ hat(d); Re = Re @ exp_so3(d)
print("1000 additive steps: ||R^T R - I||", round(np.linalg.norm(Ra.T @ Ra - np.eye(3)), 4), "exp steps:",
      f"{np.linalg.norm(Re.T @ Re - np.eye(3)):.1e}")
# linear interpolation of rotations
A = np.eye(3); B = exp_so3([0, 0, math.pi / 2]); M = (A + B) / 2
print("mean of I and Rz(90): det", round(np.linalg.det(M), 4), "column norm", round(np.linalg.norm(M[:, 0]), 4))
print("geodesic midpoint angle (deg)", round(np.degrees(np.linalg.norm(log_so3(A @ exp_so3(0.5 * log_so3(A.T @ B))))), 2))


# Wahba-type problem: find R with R a_i ~ b_i; truth near gimbal lock, Euler ZYX vs on-manifold GN
def euler_zyx(y, p, r):
    return exp_so3([0, 0, y]) @ exp_so3([0, p, 0]) @ exp_so3([r, 0, 0])


Rt = euler_zyx(0.4, math.radians(89.5), -0.3)
a = rng.normal(size=(20, 3)); a /= np.linalg.norm(a, axis=1, keepdims=True)
b = a @ Rt.T + rng.normal(0, 0.002, (20, 3))


def res(R):
    return (a @ R.T - b).ravel()


def gn_euler(x0, iters=50):
    x = np.array(x0, float); conds = []; global costs; costs = []
    for k in range(iters):
        r = res(euler_zyx(*x)); J = np.zeros((r.size, 3))
        for j in range(3):
            e = np.zeros(3); e[j] = 1e-7; J[:, j] = (res(euler_zyx(*(x + e))) - r) / 1e-7
        H = J.T @ J; conds.append(np.linalg.cond(H)); dx = -np.linalg.solve(H + 1e-12 * np.eye(3), J.T @ r); x += dx
        costs.append(0.5 * res(euler_zyx(*x)) @ res(euler_zyx(*x)))
        if np.linalg.norm(dx) < 1e-10:
            return k + 1, x, max(conds), 0.5 * res(euler_zyx(*x)) @ res(euler_zyx(*x))
    return iters, x, max(conds), 0.5 * res(euler_zyx(*x)) @ res(euler_zyx(*x))


def gn_manifold(R0, iters=50):
    R = R0.copy(); conds = []
    for k in range(iters):
        r = res(R)
        # d/d delta of R exp(delta) a = -R hat(a) delta
        J = np.vstack([-R @ hat(ai) for ai in a]); H = J.T @ J; conds.append(np.linalg.cond(H))
        d = -np.linalg.solve(H, J.T @ r); R = R @ exp_so3(d)
        if np.linalg.norm(d) < 1e-10:
            return k + 1, R, max(conds), 0.5 * res(R) @ res(R)
    return iters, R, max(conds), 0.5 * res(R) @ res(R)


x0 = [0.2, math.radians(80), -0.1]
ke, xe, ce, fe = gn_euler(x0); costs_e = list(costs); km, Rm, cm, fm = gn_manifold(euler_zyx(*x0))
print("Euler cost history", ["%.4e" % c for c in costs_e[:10]])
print(f"Euler GN: iters {ke}, max cond(JtJ) {ce:.2e}, final cost {fe:.3e}, pitch {math.degrees(xe[1]):.3f}")
print(f"Manifold GN: iters {km}, max cond(JtJ) {cm:.2f}, final cost {fm:.3e}")
print("Euler at pitch 89.5 cond:", f"{gn_euler(x0, 1)[2]:.2e}")
x1 = [0.4, math.radians(89.5), -0.3]
r = res(euler_zyx(*x1)); J = np.zeros((r.size, 3))
for j in range(3):
    e = np.zeros(3); e[j] = 1e-7; J[:, j] = (res(euler_zyx(*(np.array(x1) + e))) - r) / 1e-7
sv = np.linalg.svd(J, compute_uv=False)
print("Euler Jacobian singular values at pitch 89.5:", sv.round(4), "cond(JtJ)", f"{(sv[0]/sv[-1])**2:.2e}")
print("angle error deg (manifold):", round(np.degrees(np.linalg.norm(log_so3(Rt.T @ Rm))), 4))

print("== Ch18 autodiff")


class V:
    """Minimal reverse-mode autodiff value (scalar)."""
    def __init__(self, v, parents=()):
        self.v, self.g, self.parents = v, 0.0, parents   # parents: (node, local derivative)

    def __add__(self, o):
        o = o if isinstance(o, V) else V(o); return V(self.v + o.v, ((self, 1.0), (o, 1.0)))

    def __mul__(self, o):
        o = o if isinstance(o, V) else V(o); return V(self.v * o.v, ((self, o.v), (o, self.v)))

    def sin(self):
        return V(math.sin(self.v), ((self, math.cos(self.v)),))

    def backward(self):
        order, seen = [], set()
        def visit(n):
            if id(n) not in seen:
                seen.add(id(n)); [visit(p) for p, _ in n.parents]; order.append(n)
        visit(self); self.g = 1.0
        for n in reversed(order):
            for p, local in n.parents:
                p.g += local * n.g


x, y = V(2.0), V(3.0)
f = x * y + x.sin(); f.backward()
print("f", round(f.v, 4), "df/dx", round(x.g, 4), "df/dy", round(y.g, 4), "analytic", round(3 + math.cos(2), 4))


class Dual:
    def __init__(s, a, b=0.0): s.a, s.b = a, b
    def __add__(s, o): return Dual(s.a + o.a, s.b + o.b)
    def __mul__(s, o): return Dual(s.a * o.a, s.a * o.b + s.b * o.a)
    def sin(s): return Dual(math.sin(s.a), math.cos(s.a) * s.b)


fx = Dual(2, 1) * Dual(3, 0) + Dual(2, 1).sin(); fy = Dual(2, 0) * Dual(3, 1) + Dual(2, 0).sin()
print("forward mode: df/dx", round(fx.b, 4), "df/dy", round(fy.b, 4))

# finite difference step trade-off on f(x)=exp(x) at 1
for h in (1e-2, 1e-4, 1e-5, 1e-6, 1e-8, 1e-10):
    fd = (math.exp(1 + h) - math.exp(1)) / h; cd = (math.exp(1 + h) - math.exp(1 - h)) / (2 * h)
    print(f"h={h:.0e}: forward err {abs(fd - math.e):.1e}  central err {abs(cd - math.e):.1e}")

# 2-layer net backprop vs numeric
W1 = rng.normal(0, .5, (4, 3)); W2 = rng.normal(0, .5, (3, 4)); xin = rng.normal(size=3); yi = 1


def loss(W1, W2):
    h = np.maximum(W1 @ xin, 0); z = W2 @ h; p = np.exp(z - z.max()); p /= p.sum(); return -math.log(p[yi]), (h, z, p)


L, (h, z, p) = loss(W1, W2)
dz = p.copy(); dz[yi] -= 1; dW2 = np.outer(dz, h); dh = W2.T @ dz; dpre = dh * (W1 @ xin > 0); dW1 = np.outer(dpre, xin)
num = np.zeros_like(W1); eps = 1e-6
for i in range(4):
    for j in range(3):
        Wp = W1.copy(); Wp[i, j] += eps; Wm = W1.copy(); Wm[i, j] -= eps
        num[i, j] = (loss(Wp, W2)[0] - loss(Wm, W2)[0]) / (2 * eps)
rel = np.abs(num - dW1).max() / max(np.abs(num).max(), 1e-12)
print("2-layer net: loss", round(L, 4), "grad check max rel err", f"{rel:.1e}", "dead ReLUs", int((W1 @ xin <= 0).sum()))
# gradient through many layers: product of Jacobians
for s in (0.9, 1.0, 1.1):
    print("50 layers, gain", s, "-> gradient scale", f"{s ** 50:.2e}")
