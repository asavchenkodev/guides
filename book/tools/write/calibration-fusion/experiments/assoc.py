#!/usr/bin/env python3
"""Association example of chapter 9 (Figure 9.1): two pedestrian tracks walking side by side, three detections.
Prints the Mahalanobis cost matrix, the GNN assignment and the JPDA association probabilities.
Run: python3 assoc.py"""
import itertools
import numpy as np

PD, PG, LAM = 0.9, 0.99, 0.02      # detection probability, gate probability, clutter density [1/m^2]
GATE = 9.21                         # chi-square 99 %, 2 dof


def scenario():
    # predicted track positions (x forward, y left) and innovation covariances S = H P H^T + R
    tracks = {'T1': (np.array([20.0, 1.0]), np.array([[0.30, 0.0], [0.0, 0.10]])),
              'T2': (np.array([20.4, 2.0]), np.array([[0.30, 0.0], [0.0, 0.10]]))}
    meas = {'z1': np.array([20.1, 1.45]), 'z2': np.array([20.4, 1.6]), 'z3': np.array([21.6, 0.2])}
    d2 = {}
    for t, (x, S) in tracks.items():
        Si = np.linalg.inv(S)
        for m, z in meas.items():
            y = z - x
            d2[t, m] = float(y @ Si @ y)
    # GNN: minimise the sum of d2 over gated one-to-one assignments (brute force; Hungarian gives the same)
    best = None
    T, M = list(tracks), list(meas)
    for perm in itertools.permutations(M + [None] * len(T), len(T)):
        if any(p is not None and d2[t, p] > GATE for t, p in zip(T, perm)):
            continue
        used = [p for p in perm if p is not None]
        if len(set(used)) != len(used):
            continue
        # unassigned tracks pay the gate value (a common convention)
        cost = sum(d2[t, p] if p else GATE for t, p in zip(T, perm))
        if best is None or cost < best[0]:
            best = (cost, dict(zip(T, perm)))
    # JPDA: enumerate feasible joint events
    def lik(t, m):
        x, S = tracks[t]
        y = meas[m] - x
        return float(np.exp(-0.5 * y @ np.linalg.solve(S, y)) / (2 * np.pi * np.sqrt(np.linalg.det(S))))
    beta = {(t, m): 0.0 for t in T for m in M + [None]}
    tot = 0.0
    for perm in itertools.product(M + [None], repeat=len(T)):
        used = [p for p in perm if p is not None]
        if len(set(used)) != len(used) or any(p is not None and d2[t, p] > GATE for t, p in zip(T, perm)):
            continue
        w = 1.0
        for t, p in zip(T, perm):
            w *= PD * lik(t, p) / LAM if p else (1 - PD * PG)
        tot += w
        for t, p in zip(T, perm):
            beta[t, p] += w
    beta = {k: v / tot for k, v in beta.items()}
    return tracks, meas, d2, best, beta


if __name__ == '__main__':
    tracks, meas, d2, best, beta = scenario()
    print('d2 (gate %.2f):' % GATE)
    for t in tracks:
        print(' ', t, {m: round(d2[t, m], 2) for m in meas})
    print('GNN:', best)
    for t in tracks:
        print('JPDA', t, {str(m): round(v, 3) for (tt, m), v in beta.items() if tt == t})
