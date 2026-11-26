"""Object sizes, refcounts, caches, dict layout, GC thresholds, bytecode and specialisation.
Run with CPython 3.14: python3.14 internals.py   (numbers quoted in chapters 2-4)"""
import sys, dis, gc, timeit

print("version", sys.version.split()[0], "gil_enabled", getattr(sys, "_is_gil_enabled", lambda: True)())
for name, obj in [("int 1", 1), ("int 2**30", 2**30), ("int 2**64", 2**64), ("float", 1.0), ("None", None),
                  ("str ''", ""), ("str 'abc'", "abc"), ("str 'é'", "é"), ("tuple()", ()), ("tuple 3", (1, 2, 3)),
                  ("list []", []), ("list 3", [1, 2, 3]), ("dict {}", {}), ("dict 3", {"a": 1, "b": 2, "c": 3}),
                  ("set()", set()), ("object()", object())]:
    print(f"getsizeof {name:10s} {sys.getsizeof(obj)}")

class P:  pass
class S:
    __slots__ = ("x", "y")
p = P(); p.x = 1; p.y = 2
s = S(); s.x = 1; s.y = 2
print("instance plain", sys.getsizeof(p), "+__dict__", sys.getsizeof(p.__dict__) if hasattr(p, "__dict__") else "-",
      "slots", sys.getsizeof(s))

# list of 1e6 floats vs array
import array
lst = [float(i) for i in range(1_000_000)]
print("list 1e6 floats: list obj", sys.getsizeof(lst), "per float obj", sys.getsizeof(lst[1]),
      "total MB", round((sys.getsizeof(lst) + sum(sys.getsizeof(x) for x in lst)) / 1e6, 1))
print("array('d') 1e6", round(sys.getsizeof(array.array("d", lst)) / 1e6, 1), "MB")

# small int cache and interning
a = 256; b = int("256"); c = 257; d = int("257")
print("256 is 256:", a is b, " 257 is 257:", c is d)
print("immortal refcount of None:", sys.getrefcount(None), " of 1:", sys.getrefcount(1))
x = []
print("refcount new list (incl. arg):", sys.getrefcount(x))
y = x; z = [x, x]
print("after y=x and [x,x]:", sys.getrefcount(x))

# list growth pattern
l = []; last = sys.getsizeof(l); caps = []
for i in range(40):
    l.append(i); sz = sys.getsizeof(l)
    if sz != last: caps.append((i + 1, (sz - 56) // 8)); last = sz
print("list capacity jumps (len->cap):", caps[:10])

print("gc thresholds", gc.get_threshold(), "counts", gc.get_count())

def add_all(xs):
    total = 0
    for x in xs:
        total += x
    return total
print("--- dis add_all")
dis.dis(add_all)
for _ in range(2000): add_all([1, 2, 3])
print("--- adaptive after warmup (int)")
dis.dis(add_all, adaptive=True)

# timing: python loop vs sum vs numpy
import numpy as np
data = list(range(1_000_000)); arr = np.arange(1_000_000)
t_loop = min(timeit.repeat(lambda: add_all(data), number=5, repeat=3)) / 5
t_sum = min(timeit.repeat(lambda: sum(data), number=5, repeat=3)) / 5
t_np = min(timeit.repeat(lambda: arr.sum(), number=50, repeat=3)) / 50
print(f"sum 1e6 ints: loop {t_loop*1e3:.1f} ms, builtin sum {t_sum*1e3:.1f} ms, numpy {t_np*1e3:.2f} ms")
t_attr = min(timeit.repeat("o.x", setup="class C: pass\no=C(); o.x=1", number=2_000_000, repeat=3)) / 2e6
t_add = min(timeit.repeat("a+b", setup="a=1;b=2", number=5_000_000, repeat=3)) / 5e6
print(f"attribute load {t_attr*1e9:.1f} ns, int add {t_add*1e9:.1f} ns")
print("switchinterval", sys.getswitchinterval())
