"""NumPy layout (strides, views, copies), vectorisation, and the pybind11 blur binding.
Build: g++ -O2 -shared -fPIC $(python3 -m pybind11 --includes) imgbind/imglib.cpp -o imgbind/imglib$(python3-config --extension-suffix)
Run:   python3 numpy_bind.py   (numbers quoted in chapters 10-11)"""
import sys, time, timeit
import numpy as np
sys.path.insert(0, "imgbind")
a = np.arange(12, dtype=np.int32).reshape(3, 4)
def info(name, v):
    print(f"{name:16s} shape={v.shape} strides={v.strides} C={v.flags['C_CONTIGUOUS']} F={v.flags['F_CONTIGUOUS']} "
          f"view={np.shares_memory(v, a)} offset={(v.__array_interface__['data'][0]-a.__array_interface__['data'][0])}")
info("a", a); info("a.T", a.T); info("a[:, ::2]", a[:, ::2]); info("a[1]", a[1]); info("a[:, 1]", a[:, 1])
info("a[::-1]", a[::-1]); info("a[[0,2]] (fancy)", a[[0, 2]]); info("a[a>5] (mask)", a[a > 5])
info("a.reshape(4,3)", a.reshape(4, 3)); info("a.T.copy()", a.T.copy())
b = np.broadcast_to(np.arange(4), (3, 4)); print("broadcast_to strides", b.strides)
v = a[:, 1]; v[:] = -1; print("after v[:] = -1, a[0] =", a[0].tolist())

x = np.random.default_rng(0).random(1_000_000)
def py_loop(xs):
    out = [0.0] * len(xs)
    for i, t in enumerate(xs): out[i] = t * 2.0 + 1.0
    return out
xl = x.tolist()
t_py = min(timeit.repeat(lambda: py_loop(xl), number=3, repeat=3)) / 3
t_np = min(timeit.repeat(lambda: x * 2.0 + 1.0, number=30, repeat=3)) / 30
t_np_it = min(timeit.repeat(lambda: [t * 2.0 + 1.0 for t in x], number=1, repeat=3))
print(f"2x+1 on 1e6: python list {t_py*1e3:.0f} ms, numpy {t_np*1e3:.2f} ms, python loop over numpy array {t_np_it*1e3:.0f} ms")
m = np.random.default_rng(0).random((4000, 4000))
t_c = min(timeit.repeat(lambda: m.copy(), number=3, repeat=3)) / 3
t_t = min(timeit.repeat(lambda: m.T.copy(), number=3, repeat=3)) / 3
t_rows = min(timeit.repeat(lambda: [m[i].sum() for i in range(4000)], number=2, repeat=3)) / 2
t_cols = min(timeit.repeat(lambda: [m[:, j].sum() for j in range(4000)], number=2, repeat=3)) / 2
print(f"4000x4000 float64 (128 MB): copy {t_c*1e3:.0f} ms, transpose-copy {t_t*1e3:.0f} ms; "
      f"4000 row sums {t_rows*1e3:.0f} ms, 4000 column sums {t_cols*1e3:.0f} ms")

import imglib
img = (np.random.default_rng(1).random((1080, 1920)) * 255).astype(np.uint8)
def blur_np(im):
    p = np.pad(im.astype(np.uint16), 1, mode="edge")
    s = sum(p[dy:dy + im.shape[0], dx:dx + im.shape[1]] for dy in range(3) for dx in range(3))
    return (s // 9).astype(np.uint8)
t_cpp = min(timeit.repeat(lambda: imglib.blur(img), number=5, repeat=3)) / 5
t_naive = min(timeit.repeat(lambda: imglib.blur_naive(img), number=5, repeat=3)) / 5
assert (imglib.blur(img) == imglib.blur_naive(img)).all()
assert (imglib.blur(img)[1:-1, 1:-1] == blur_np(img)[1:-1, 1:-1]).all()
t_npb = min(timeit.repeat(lambda: blur_np(img), number=5, repeat=3)) / 5
small = img[:60, :80]
t_pyb = min(timeit.repeat(lambda: [[sum(int(small[y+dy, x+dx]) for dy in (-1,0,1) for dx in (-1,0,1))//9
                                     for x in range(1, 79)] for y in range(1, 59)], number=1, repeat=2))
print(f"1080p blur: pybind11 naive C++ {t_naive*1e3:.1f} ms, tuned C++ {t_cpp*1e3:.1f} ms, numpy shifted sums {t_npb*1e3:.1f} ms, "
      f"pure python on 60x80 {t_pyb*1e3:.0f} ms (= {t_pyb*1e3*1080*1920/(58*78)/1e3:.0f} s scaled to 1080p)")
nc = img[:, ::2]
print("non-contiguous input -> forcecast copy, result shape", imglib.blur(nc).shape)
t_call = min(timeit.repeat(lambda: imglib.blur(img[:1, :1]), number=20000, repeat=3)) / 20000
print(f"pybind11 call overhead (1x1 image) {t_call*1e9:.0f} ns")
