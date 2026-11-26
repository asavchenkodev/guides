# Property-based test of discount allocation (Section 4.4). Run: python3 property_split.py
from hypothesis import given, strategies as st, settings, find
def allocate_naive(prices, discount):
    total = sum(prices)
    return [round(discount * p / total) for p in prices]
def allocate_fixed(prices, discount):          # largest-remainder method
    total = sum(prices)
    exact = [discount * p / total for p in prices]
    shares = [int(x) for x in exact]
    rest = discount - sum(shares)
    order = sorted(range(len(prices)), key=lambda i: exact[i] - shares[i], reverse=True)
    for i in order[:rest]: shares[i] += 1
    return shares
prices_st = st.lists(st.integers(1, 100_000), min_size=1, max_size=20)
def bad(args):
    prices, d = args
    d = min(d, sum(prices))
    return sum(allocate_naive(prices, d)) != d
ex = find(st.tuples(prices_st, st.integers(0, 10_000)), bad, settings=settings(database=None))
print("naive counterexample (shrunk):", ex, "->", allocate_naive(ex[0], min(ex[1], sum(ex[0]))))
import random; random.seed(1); fails = 0
for _ in range(10000):
    ps = [random.randint(1, 100000) for _ in range(random.randint(1, 20))]; d = random.randint(0, sum(ps)//5)
    fails += sum(allocate_naive(ps, d)) != d
print("naive: random inputs that break the sum property:", fails, "/ 10000")
@settings(max_examples=2000, database=None)
@given(prices_st, st.integers(0, 10_000))
def test_fixed(prices, d):
    d = min(d, sum(prices)); s = allocate_fixed(prices, d)
    assert sum(s) == d and all(0 <= x <= p for x, p in zip(s, prices))
test_fixed(); print("fixed: 2000 examples pass")
