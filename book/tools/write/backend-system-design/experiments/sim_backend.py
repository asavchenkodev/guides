#!/usr/bin/env python3
"""Simulations behind the numbers in ch/backend-system-design.html.

  lb      Section 3.2: load-balancing policies on 10 FIFO servers (round robin, random, power of two, least loaded)
  zipf    Section 4.1: LRU hit ratio for a Zipf-distributed key popularity
  ring    Section 7.2: keys moved and load spread for mod-N hashing versus a consistent-hash ring with virtual nodes
  window  Section 10.1: how many requests each rate-limit algorithm lets through around a window boundary
  fanout  Section 12.3: probability that a fan-out request waits for at least one slow backend

Run: python3 sim_backend.py [lb|zipf|ring|window|fanout]   (no argument runs all; numpy only)
"""
import sys, hashlib, bisect, random
from collections import OrderedDict, deque
import numpy as np


def lb():
    rng = np.random.default_rng(7)
    S, N = 10, 200_000
    for rho in (0.7, 0.9):
        lam = rho * S                      # service mean 1.0 per server
        arr = np.cumsum(rng.exponential(1 / lam, N))
        svc = rng.exponential(1.0, N)
        rows = []
        for pol in ('round robin', 'random', 'power of two', 'least loaded'):
            r = random.Random(1)
            free = [0.0] * S                   # time each server finishes its queue
            pend = [deque() for _ in range(S)]  # completion times of jobs still in system
            lat = np.empty(N)
            for i in range(N):
                t = arr[i]
                for q in pend:
                    while q and q[0] <= t:
                        q.popleft()
                if pol == 'round robin':
                    k = i % S
                elif pol == 'random':
                    k = r.randrange(S)
                elif pol == 'power of two':
                    a, b = r.randrange(S), r.randrange(S)
                    k = a if len(pend[a]) <= len(pend[b]) else b
                else:
                    k = min(range(S), key=lambda j: len(pend[j]))
                start = max(t, free[k]); free[k] = start + svc[i]
                pend[k].append(free[k]); lat[i] = free[k] - t
            lat = lat[N // 10:]
            rows.append((pol, np.percentile(lat, 50), np.percentile(lat, 99)))
        print(f'LB rho={rho}: ' + ' | '.join(f'{p}: p50 {a:.2f} p99 {b:.2f}' for p, a, b in rows) + '  (service mean 1.0)')


def zipf_keys(n_keys, n_req, alpha, rng):
    ranks = np.arange(1, n_keys + 1)
    w = ranks ** -alpha; w /= w.sum()
    return rng.choice(n_keys, size=n_req, p=w)


def zipf():
    rng = np.random.default_rng(3)
    K, R = 1_000_000, 2_000_000
    for alpha in (0.8, 1.0):
        reqs = zipf_keys(K, R, alpha, rng).tolist()
        out = []
        for frac in (0.001, 0.01, 0.1):
            cap = int(K * frac); c = OrderedDict(); hit = 0
            for k in reqs:
                if k in c:
                    c.move_to_end(k); hit += 1
                else:
                    c[k] = 1
                    if len(c) > cap:
                        c.popitem(last=False)
            out.append(f'{frac*100:g}% of keys -> hit {hit / R * 100:.1f}%')
        print(f'Zipf alpha={alpha}, 1M keys, 2M requests, LRU: ' + '; '.join(out))


def h(s):
    return int.from_bytes(hashlib.md5(s.encode()).digest()[:8], 'big')


def ring_owner(points, owners, x):
    i = bisect.bisect(points, x)
    return owners[i % len(points)]


def build(nodes, v):
    pts = sorted((h(f'{n}#{j}'), n) for n in nodes for j in range(v))
    return [p for p, _ in pts], [n for _, n in pts]


def ring():
    keys = [h(f'key{i}') for i in range(200_000)]
    before = [k % 10 for k in keys]; after = [k % 11 for k in keys]
    moved = sum(a != b for a, b in zip(before, after)) / len(keys)
    print(f'mod-N 10->11 nodes: {moved*100:.1f}% of keys move')
    for v in (1, 10, 100, 200):
        n10 = [f'n{i}' for i in range(10)]
        p, o = build(n10, v); own = [ring_owner(p, o, k) for k in keys]
        cnt = np.array([own.count(n) for n in n10]); mx = cnt.max() / cnt.mean()
        p2, o2 = build(n10 + ['n10'], v); own2 = [ring_owner(p2, o2, k) for k in keys]
        mv = sum(a != b for a, b in zip(own, own2)) / len(keys)
        print(f'ring vnodes={v}: max/mean load {mx:.2f}, std/mean {cnt.std()/cnt.mean():.2f}; add 11th node moves {mv*100:.1f}%')


def window():
    # limit 100 requests per 60 s; client sends 100 at t=59.0..59.9 and 100 at t=60.0..60.9
    L, W = 100, 60.0
    ts = [59.0 + i * 0.009 for i in range(100)] + [60.0 + i * 0.009 for i in range(100)]
    # fixed window
    cnt = {}; ok_fixed = 0
    for t in ts:
        w = int(t // W); cnt[w] = cnt.get(w, 0) + 1
        ok_fixed += cnt[w] <= L
    # sliding window log (exact)
    log = deque(); ok_log = 0
    for t in ts:
        while log and log[0] <= t - W:
            log.popleft()
        if len(log) < L:
            log.append(t); ok_log += 1
    # sliding window counter (weighted previous window); assume previous window [0,60) had the first burst
    cur = {}; ok_swc = 0
    for t in ts:
        w = int(t // W); prev = cur.get(w - 1, 0); frac = (t % W) / W
        est = prev * (1 - frac) + cur.get(w, 0)
        if est < L:
            cur[w] = cur.get(w, 0) + 1; ok_swc += 1
    # token bucket: capacity 100, refill 100/60 per second, full at start
    tok, last, ok_tb = 100.0, 0.0, 0
    for t in ts:
        tok = min(100.0, tok + (t - last) * L / W); last = t
        if tok >= 1:
            tok -= 1; ok_tb += 1
    print(f'200 requests in 1.9 s around a window edge, limit 100/60 s: fixed window lets {ok_fixed}, '
          f'sliding log {ok_log}, sliding counter {ok_swc}, token bucket(cap 100) {ok_tb}')


def fanout():
    for n in (1, 10, 100):
        print(f'fan-out {n}: P(at least one backend slower than its p99) = {(1 - 0.99 ** n) * 100:.1f}%')


if __name__ == '__main__':
    todo = sys.argv[1:] or ['lb', 'zipf', 'ring', 'window', 'fanout']
    for name in todo:
        globals()[name]()
