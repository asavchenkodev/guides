"""Section 3: average probes per lookup in a hash table, simulated vs textbook formulas.
Run: python3 hash_probes.py   (random 64-bit keys, table of 2^16 slots, 20 seeds)
Linear probing (Knuth): successful 1/2(1 + 1/(1-a)), unsuccessful 1/2(1 + 1/(1-a)^2).
Separate chaining: successful 1 + a/2, unsuccessful a (nodes visited, not counting the bucket read).
Also: quicksort comparisons with first-element pivot on random vs sorted input (Section 6)."""
import random, sys

M = 1 << 16

def linear(a, seed):
    rnd = random.Random(seed); n = int(a * M); t = [None] * M; keys = []
    for _ in range(n):
        k = rnd.getrandbits(64); i = k % M
        while t[i] is not None: i = (i + 1) % M
        t[i] = k; keys.append(k)
    succ = 0
    for k in keys:
        i = k % M; p = 1
        while t[i] != k: i = (i + 1) % M; p += 1
        succ += p
    uns = 0; Q = 20000
    for _ in range(Q):
        k = rnd.getrandbits(64); i = k % M; p = 1
        while t[i] is not None: i = (i + 1) % M; p += 1
        uns += p
    return succ / n, uns / Q

def chain(a, seed):
    rnd = random.Random(seed); n = int(a * M); b = [0] * M; succ = 0
    for _ in range(n):
        i = rnd.getrandbits(64) % M; b[i] += 1; succ += b[i]   # k-th key in a chain is found after k node visits
    uns = sum(b) / M
    return succ / n, uns

print("load  linear succ (sim/Knuth)  linear miss (sim/Knuth)   chain succ (sim/1+a/2)  chain miss (sim/a)")
for a in (0.25, 0.5, 0.7, 0.8, 0.9, 0.95):
    ls = lu = cs = cu = 0; S = 5
    for s in range(S):
        x, y = linear(a, s); ls += x; lu += y
        x, y = chain(a, s); cs += x; cu += y
    ls /= S; lu /= S; cs /= S; cu /= S
    print(f"{a:4.2f}   {ls:5.2f} / {0.5*(1+1/(1-a)):5.2f}          {lu:6.2f} / {0.5*(1+1/(1-a)**2):6.2f}          {cs:4.2f} / {1+a/2:4.2f}            {cu:4.2f} / {a:4.2f}")

sys.setrecursionlimit(10000)
def qs_count(v):
    c = 0
    def rec(lo, hi):
        nonlocal c
        while lo < hi:
            p = v[lo]; i = lo
            for j in range(lo + 1, hi + 1):
                c += 1
                if v[j] < p: i += 1; v[i], v[j] = v[j], v[i]
            v[lo], v[i] = v[i], v[lo]
            rec(lo, i - 1); lo = i + 1
    rec(0, len(v) - 1); return c
n = 2000
r = list(range(n)); random.Random(1).shuffle(r)
print(f"quicksort first-element pivot, n={n}: random {qs_count(r)} comparisons, sorted {qs_count(list(range(n)))} (n^2/2 = {n*n//2}, 1.39 n log2 n = {int(1.39*n*__import__('math').log2(n))})")
