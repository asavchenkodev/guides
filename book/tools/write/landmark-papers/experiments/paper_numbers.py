"""Numbers quoted in the landmark-papers chapter (floating point, RANSAC, attention, scaling laws, LoRA,
FlashAttention, Shannon). Run: python3 paper_numbers.py > paper_numbers_output.txt"""
import math, struct
import numpy as np

print("== 2.2 Goldberg: floating point")
print("0.1+0.2 =", repr(0.1 + 0.2), " == 0.3 ?", 0.1 + 0.2 == 0.3)
print("exact value stored for 0.1:", f"{0.1:.30f}")
for x in [1.0, 1e3, 1e8, 1e16]:
    print(f"double spacing (ulp) at {x:g}: {math.ulp(x):.3e}")
f32 = lambda v: struct.unpack('f', struct.pack('f', v))[0]
print("float32: 16777216+1 =", f32(f32(16777216.0) + 1.0), "(2^24, next float is 16777218)")
s = np.float32(0);
for _ in range(10_000_000): pass
xs = np.full(10_000_000, 0.1, dtype=np.float32)
naive = np.float32(0)
naive = np.cumsum(xs, dtype=np.float32)[-1]          # sequential float32 accumulation
pairwise = xs.sum(dtype=np.float32)                   # numpy uses pairwise summation
print(f"sum of 1e7 x 0.1 in float32: sequential {naive:.1f}, pairwise {pairwise:.1f}, exact 1000000")
x = 1e-8
print("(1-cos x)/x^2 at x=1e-8:", (1 - math.cos(x)) / x**2, " stable 2 sin^2(x/2)/x^2:", 2 * math.sin(x / 2)**2 / x**2)

print("\n== 5.2 RANSAC iterations N = log(1-p)/log(1-w^s), p=0.99")
for s_ in [2, 4, 7, 8]:
    row = [math.ceil(math.log(1 - 0.99) / math.log(1 - w**s_)) for w in (0.9, 0.7, 0.5, 0.3)]
    print(f"s={s_}: w=0.9 {row[0]}, w=0.7 {row[1]}, w=0.5 {row[2]}, w=0.3 {row[3]}")

print("\n== 7.3 attention: toy example")
Q = np.array([[1., 0., 1., 0.]]); K = np.array([[1., 0., 1., 0.], [0., 1., 0., 1.], [1., 1., 0., 0.]])
V = np.array([[1., 0.], [0., 1.], [0.5, 0.5]])
sc = Q @ K.T / math.sqrt(4); w = np.exp(sc - sc.max()); w /= w.sum()
print("scores", np.round(sc, 3), "weights", np.round(w, 3), "output", np.round(w @ V, 3))
rng = np.random.default_rng(0)
print("random q,k with unit-variance entries, 16 keys: mean max softmax weight (unscaled vs /sqrt(d))")
for d in [4, 16, 64, 256, 1024]:
    m_u, m_s = [], []
    for _ in range(2000):
        q = rng.standard_normal(d); k = rng.standard_normal((16, d)); z = k @ q
        for arr, zz in ((m_u, z), (m_s, z / math.sqrt(d))):
            e = np.exp(zz - zz.max()); arr.append((e / e.sum()).max())
    print(f"d={d}: std(q.k)={math.sqrt(d):.0f}, unscaled max weight {np.mean(m_u):.3f}, scaled {np.mean(m_s):.3f}")

print("\n== 7.6 scaling laws")
C_g = 6 * 280e9 * 300e9; C_c = 6 * 70e9 * 1.4e12
print(f"Gopher 280B x 300B tokens: C={C_g:.2e}; Chinchilla 70B x 1.4T: C={C_c:.2e}")
C3 = 3.14e23
N = math.sqrt(C3 / (6 * 20)); print(f"GPT-3 compute {C3:.2e}: D=20N rule -> N={N/1e9:.0f}B params, D={20*N/1e9:.0f}B tokens (GPT-3 used 175B, 300B)")
for C in [1e21, 1e23, 1e25]:
    print(f"C={C:.0e}: Chinchilla N_opt={math.sqrt(C/120)/1e9:.1f}B, D_opt={20*math.sqrt(C/120)/1e9:.0f}B")

print("\n== 8.2 LoRA")
d = 4096; r = 8
print(f"d={d} r={r}: full {d*d:,} params, LoRA {2*d*r:,} = {100*2*d*r/(d*d):.2f}%")

print("\n== 8.3 FlashAttention memory of the score matrix (fp16, one head)")
for n in [2048, 8192, 32768]:
    print(f"N={n}: N^2 x 2 bytes = {n*n*2/2**20:.0f} MiB")

print("\n== 3.1 Shannon")
H = lambda p: -p*math.log2(p) - (1-p)*math.log2(1-p)
for p in [0.01, 0.11, 0.5]:
    print(f"binary symmetric channel p={p}: capacity {1-H(p):.3f} bit/use")
print("entropy of fair coin 1 bit; of a die", round(math.log2(6), 3), "bits")

print("\n== 4.7 Dynamo quorum")
for N_, R, W in [(3, 2, 2), (3, 1, 3), (3, 1, 1)]:
    print(f"N={N_} R={R} W={W}: R+W>N {R+W>N_}")
