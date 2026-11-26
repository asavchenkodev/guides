"""Tiny numpy CNN (conv 5x5 x8 -> ReLU -> global average pool -> linear) used for the Grad-CAM shortcut demo and the
FGSM adversarial demo in deep-learning-vision Sections 15.4 and 15.5. Run: python3 xai_adv.py"""
import numpy as np
S, K, F = 32, 5, 8
O = S - K + 1


def make_set(n, rng, cue=False, cue_p=1.0, noise=0.18):
    X = rng.normal(0.25, noise, (n, S, S))
    y = rng.integers(0, 2, n)
    for i in range(n):
        L = 9
        r, c = rng.integers(3, S - L - 3, 2)
        if y[i] == 0:
            X[i, r:r + 2, c:c + L] += 0.45          # horizontal bar
        else:
            X[i, r:r + L, c:c + 2] += 0.45          # vertical bar
        if cue and y[i] == 1 and rng.random() < cue_p:
            add_cue(X[i])
    return np.clip(X, 0, 1).astype(np.float32), y


def add_cue(x):
    x[26:30, 26:30] = 1.0                           # bright square in the lower-right corner


def patches(X):
    n = X.shape[0]
    P = np.lib.stride_tricks.sliding_window_view(X, (K, K), axis=(1, 2))   # n,O,O,K,K
    return P.reshape(n, O, O, K * K)


class Net:
    def __init__(self, rng):
        self.W = (rng.normal(0, 0.2, (K * K, F))).astype(np.float32)
        self.b = np.zeros(F, np.float32)
        self.V = (rng.normal(0, 0.2, (F, 2))).astype(np.float32)
        self.c = np.zeros(2, np.float32)
        self.m = [np.zeros_like(p) for p in self.params()]
        self.v = [np.zeros_like(p) for p in self.params()]
        self.t = 0

    def params(self):
        return [self.W, self.b, self.V, self.c]

    def forward(self, X):
        P = patches(X)
        Z = P @ self.W + self.b
        A = np.maximum(Z, 0)
        g = A.mean((1, 2))
        return P, Z, A, g, g @ self.V + self.c

    def prob(self, X):
        lo = self.forward(X)[-1]
        e = np.exp(lo - lo.max(1, keepdims=True))
        return e / e.sum(1, keepdims=True)

    def grads(self, X, y):
        P, Z, A, g, lo = self.forward(X)
        e = np.exp(lo - lo.max(1, keepdims=True)); p = e / e.sum(1, keepdims=True)
        n = len(y)
        dl = p.copy(); dl[np.arange(n), y] -= 1; dl /= n
        dV = g.T @ dl; dc = dl.sum(0)
        dg = dl @ self.V.T
        dZ = (dg[:, None, None, :] / (O * O)) * (Z > 0)
        dW = P.reshape(-1, K * K).T @ dZ.reshape(-1, F); db = dZ.sum((0, 1, 2))
        return [dW, db, dV, dc], dZ, -np.log(p[np.arange(n), y] + 1e-9).mean()

    def input_grad(self, X, y):
        """d loss / d X (per example, not averaged) via col2im of dZ @ W^T."""
        _, dZ, _ = self.grads(X, y)
        dP = (dZ * len(y)) @ self.W.T                # n,O,O,K*K
        dP = dP.reshape(-1, O, O, K, K)
        dX = np.zeros_like(X)
        for i in range(K):
            for j in range(K):
                dX[:, i:i + O, j:j + O] += dP[:, :, :, i, j]
        return dX

    def step(self, gr, lr=0.01):
        self.t += 1
        for k, (p, d) in enumerate(zip(self.params(), gr)):
            self.m[k] = 0.9 * self.m[k] + 0.1 * d
            self.v[k] = 0.999 * self.v[k] + 0.001 * d * d
            mh = self.m[k] / (1 - 0.9 ** self.t); vh = self.v[k] / (1 - 0.999 ** self.t)
            p -= lr * mh / (np.sqrt(vh) + 1e-8)

    def cam(self, x, cls):
        """Class activation map; for conv -> GAP -> linear, Grad-CAM weights alpha_k = V[k,cls]/(O*O), so Grad-CAM = CAM
        up to a positive scale (ReLU applied as in Grad-CAM)."""
        _, _, A, _, _ = self.forward(x[None])
        return np.maximum((A[0] * self.V[:, cls]).sum(-1), 0)


def train(X, y, rng, epochs=30, bs=64, adv_eps=None):
    net = Net(rng)
    for ep in range(epochs):
        idx = rng.permutation(len(y))
        for s in range(0, len(y), bs):
            b = idx[s:s + bs]
            xb, yb = X[b], y[b]
            if adv_eps:
                xa = np.clip(xb + adv_eps * np.sign(net.input_grad(xb, yb)), 0, 1)
                xb = np.concatenate([xb, xa]); yb = np.concatenate([yb, yb])
            gr, _, _ = net.grads(xb, yb)
            net.step(gr)
    return net


def acc(net, X, y):
    return float((net.prob(X).argmax(1) == y).mean())
