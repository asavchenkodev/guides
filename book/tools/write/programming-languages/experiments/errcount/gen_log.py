#!/usr/bin/env python3
"""Generate a synthetic web access log: ts method path status latency_ms (seeded, reproducible)."""
import random, sys
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2_000_000
rnd = random.Random(7)
paths = ['/api/orders', '/api/orders/item', '/api/users', '/api/users/login', '/api/cart', '/api/cart/checkout',
         '/api/search', '/api/payments', '/api/payments/refund', '/api/inventory', '/health', '/metrics',
         '/static/app.js', '/static/app.css', '/api/recommendations', '/api/reviews']
weights = [9, 6, 7, 5, 8, 3, 10, 4, 1, 3, 6, 2, 9, 9, 4, 3]
err = {'/api/payments': .03, '/api/search': .012, '/api/cart/checkout': .02, '/api/recommendations': .025,
       '/api/inventory': .008}
methods = ['GET', 'GET', 'GET', 'POST']
out = sys.stdout
for i in range(n):
    p = rnd.choices(paths, weights)[0]
    r = rnd.random()
    st = 500 + rnd.choice((0, 2, 3, 4)) if r < err.get(p, .002) else (404 if r > .995 else 200)
    out.write(f'2026-11-06T{10 + i // 360000:02d}:{i // 6000 % 60:02d}:{i // 100 % 60:02d}Z {rnd.choice(methods)} {p} {st} {rnd.randint(1, 400)}\n')
