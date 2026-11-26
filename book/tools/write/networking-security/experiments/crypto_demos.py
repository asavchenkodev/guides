#!/usr/bin/env python3
"""Small, real demonstrations for Chapter 8 (applied cryptography).
1 avalanche of SHA-256; 2 length-extension forgery against H(secret||msg) with a pure-Python SHA-256;
3 AES-GCM nonce reuse leaks plaintext XOR; 4 ECDSA nonce reuse reveals the private key (pure-Python P-256);
5 password hashing cost (PBKDF2 600k vs one SHA-256). Run: python3 crypto_demos.py > crypto_demos_output.txt
"""
import hashlib, hmac, os, struct, time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

print('# 1 avalanche')
a, b = hashlib.sha256(b'transfer 100 EUR').digest(), hashlib.sha256(b'transfer 900 EUR').digest()
diff = sum(bin(x ^ y).count('1') for x, y in zip(a, b))
print(f'SHA-256("transfer 100 EUR") = {a.hex()[:32]}...')
print(f'SHA-256("transfer 900 EUR") = {b.hex()[:32]}...')
print(f'bits that differ: {diff} of 256')

# ---- 2 pure-Python SHA-256 with settable state, for length extension ----
K = [int(x, 16) for x in (
    '428a2f98 71374491 b5c0fbcf e9b5dba5 3956c25b 59f111f1 923f82a4 ab1c5ed5 d807aa98 12835b01 243185be 550c7dc3 '
    '72be5d74 80deb1fe 9bdc06a7 c19bf174 e49b69c1 efbe4786 0fc19dc6 240ca1cc 2de92c6f 4a7484aa 5cb0a9dc 76f988da '
    '983e5152 a831c66d b00327c8 bf597fc7 c6e00bf3 d5a79147 06ca6351 14292967 27b70a85 2e1b2138 4d2c6dfc 53380d13 '
    '650a7354 766a0abb 81c2c92e 92722c85 a2bfe8a1 a81a664b c24b8b70 c76c51a3 d192e819 d6990624 f40e3585 106aa070 '
    '19a4c116 1e376c08 2748774c 34b0bcb5 391c0cb3 4ed8aa4a 5b9cca4f 682e6ff3 748f82ee 78a5636f 84c87814 8cc70208 '
    '90befffa a4506ceb bef9a3f7 c67178f2').split()]
IV = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
R = lambda x, n: ((x >> n) | (x << (32 - n))) & 0xffffffff
def compress(h, blk):
    w = list(struct.unpack('>16I', blk))
    for i in range(16, 64):
        s0 = R(w[i-15], 7) ^ R(w[i-15], 18) ^ (w[i-15] >> 3); s1 = R(w[i-2], 17) ^ R(w[i-2], 19) ^ (w[i-2] >> 10)
        w.append((w[i-16] + s0 + w[i-7] + s1) & 0xffffffff)
    a, b, c, d, e, f, g, hh = h
    for i in range(64):
        t1 = (hh + (R(e, 6) ^ R(e, 11) ^ R(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) & 0xffffffff
        t2 = ((R(a, 2) ^ R(a, 13) ^ R(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) & 0xffffffff
        a, b, c, d, e, f, g, hh = (t1 + t2) & 0xffffffff, a, b, c, (d + t1) & 0xffffffff, e, f, g
    return [(x + y) & 0xffffffff for x, y in zip(h, (a, b, c, d, e, f, g, hh))]
def pad(n): return b'\x80' + b'\0' * ((55 - n) % 64) + struct.pack('>Q', 8 * n)
def sha256(msg, state=IV, prefix_len=0):
    data = msg + pad(prefix_len + len(msg)); h = list(state)
    for i in range(0, len(data), 64): h = compress(h, data[i:i+64])
    return struct.pack('>8I', *h)
assert sha256(b'abc') == hashlib.sha256(b'abc').digest()

print('\n# 2 length extension against tag = SHA-256(secret || msg)')
secret = os.urandom(16)                       # the attacker does not know it, only its length
msg = b'user=alice&role=viewer'
tag = hashlib.sha256(secret + msg).digest()
ext = b'&role=admin'
glue = pad(len(secret) + len(msg))
forged_msg = msg + glue + ext
state = list(struct.unpack('>8I', tag))       # the published tag IS the internal state
forged_tag = sha256(ext, state, prefix_len=len(secret) + len(msg) + len(glue))
print('server accepts forged message:', hashlib.sha256(secret + forged_msg).digest() == forged_tag)
print(f'forged message is {len(forged_msg)} bytes: original + {len(glue)} bytes of padding + {ext!r}')
h1 = hmac.new(secret, msg, 'sha256').digest()
print('HMAC tags of the two messages equal?', h1 == hmac.new(secret, forged_msg, 'sha256').digest())

print('\n# 3 AES-GCM nonce reuse')
key, nonce = AESGCM.generate_key(bit_length=128), os.urandom(12)
p1, p2 = b'{"amount": 100, "to": "bob"}  ', b'{"pin": "4711", "user": "eve"}'
c1, c2 = AESGCM(key).encrypt(nonce, p1, None), AESGCM(key).encrypt(nonce, p2, None)
recovered = bytes(x ^ y ^ z for x, y, z in zip(c1, c2, p1))
print('attacker knows p1 and sees c1, c2 ->', recovered)

print('\n# 4 ECDSA (P-256) nonce reuse')
P = 2**256 - 2**224 + 2**192 + 2**96 - 1; A = -3
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
def add(p, q):
    if p is None: return q
    if q is None: return p
    if p[0] == q[0] and (p[1] + q[1]) % P == 0: return None
    l = (3 * p[0] * p[0] + A) * pow(2 * p[1], -1, P) if p == q else (q[1] - p[1]) * pow(q[0] - p[0], -1, P)
    x = (l * l - p[0] - q[0]) % P; return (x, (l * (p[0] - x) - p[1]) % P)
def mul(k, p):
    r = None
    while k:
        if k & 1: r = add(r, p)
        p = add(p, p); k >>= 1
    return r
def sign(d, m, k):
    z = int.from_bytes(hashlib.sha256(m).digest(), 'big'); r = mul(k, G)[0] % N
    return r, pow(k, -1, N) * (z + r * d) % N
d = int.from_bytes(os.urandom(32), 'big') % N; k = int.from_bytes(os.urandom(32), 'big') % N
m1, m2 = b'firmware v1.2', b'firmware v1.3'
(r1, s1), (r2, s2) = sign(d, m1, k), sign(d, m2, k)
z1, z2 = (int.from_bytes(hashlib.sha256(m).digest(), 'big') for m in (m1, m2))
k_rec = (z1 - z2) * pow(s1 - s2, -1, N) % N
d_rec = (s1 * k_rec - z1) * pow(r1, -1, N) % N
print('same r in both signatures:', r1 == r2, '| private key recovered:', d_rec == d)

print('\n# 5 password hashing cost')
t = time.perf_counter(); [hashlib.sha256(b'correct horse battery staple') for _ in range(100000)]; one = (time.perf_counter() - t) / 1e5
t = time.perf_counter(); hashlib.pbkdf2_hmac('sha256', b'correct horse battery staple', os.urandom(16), 600_000); pb = time.perf_counter() - t
print(f'one SHA-256 of a password: {one*1e9:.0f} ns (Python, one core); PBKDF2-HMAC-SHA256 600k iterations: {pb*1000:.0f} ms ({pb/one:,.0f}x)')
