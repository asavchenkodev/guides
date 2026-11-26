// A tiny "C++ image library" (3x3 box blur on 8-bit grey images) and its pybind11 binding.
#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include <cstdint>
#include <vector>
#include <algorithm>
namespace py = pybind11;

// Plain C++: knows nothing about Python.
void box_blur(const uint8_t* src, uint8_t* dst, int h, int w, long stride) {
    for (int y = 0; y < h; ++y)
        for (int x = 0; x < w; ++x) {
            int sum = 0, n = 0;
            for (int dy = -1; dy <= 1; ++dy)
                for (int dx = -1; dx <= 1; ++dx) {
                    int yy = y + dy, xx = x + dx;
                    if (yy >= 0 && yy < h && xx >= 0 && xx < w) { sum += src[yy * stride + xx]; ++n; }
                }
            dst[y * w + x] = uint8_t(sum / n);
        }
}

// Same result, but the interior (no bounds checks) is a tight loop the compiler can vectorise.
static uint8_t edge_pixel(const uint8_t* src, int h, int w, long stride, int y, int x) {
    int sum = 0, n = 0;
    for (int yy = std::max(y - 1, 0); yy <= std::min(y + 1, h - 1); ++yy)
        for (int xx = std::max(x - 1, 0); xx <= std::min(x + 1, w - 1); ++xx) { sum += src[yy * stride + xx]; ++n; }
    return uint8_t(sum / n);
}
void box_blur_fast(const uint8_t* src, uint8_t* dst, int h, int w, long stride) {
    std::vector<uint16_t> col(w);
    for (int y = 0; y < h; ++y) {
        uint8_t* d = dst + long(y) * w;
        if (y == 0 || y == h - 1 || w < 3) {
            for (int x = 0; x < w; ++x) d[x] = edge_pixel(src, h, w, stride, y, x);
            continue;
        }
        const uint8_t *a = src + (y - 1) * stride, *b = a + stride, *c = b + stride;
        for (int x = 0; x < w; ++x) col[x] = uint16_t(a[x] + b[x] + c[x]);      // vertical sums
        for (int x = 1; x + 1 < w; ++x) d[x] = uint8_t((col[x - 1] + col[x] + col[x + 1]) / 9);
        d[0] = edge_pixel(src, h, w, stride, y, 0);
        d[w - 1] = edge_pixel(src, h, w, stride, y, w - 1);
    }
}

// Binding: borrow the NumPy buffer (no copy), release the GIL while C++ runs.
template <void (*F)(const uint8_t*, uint8_t*, int, int, long)>
py::array_t<uint8_t> blur(py::array_t<uint8_t, py::array::c_style | py::array::forcecast> img) {
    auto in = img.unchecked<2>();
    int h = int(in.shape(0)), w = int(in.shape(1));
    py::array_t<uint8_t> out({h, w});
    const uint8_t* src = img.data();
    uint8_t* dst = out.mutable_data();
    {
        py::gil_scoped_release nogil;
        F(src, dst, h, w, w);
    }
    return out;
}

PYBIND11_MODULE(imglib, m) {
    m.doc() = "toy image library";
    m.def("blur", &blur<box_blur_fast>, py::arg("img"), "3x3 box blur of a 2-D uint8 array");
    m.def("blur_naive", &blur<box_blur>, py::arg("img"));
}
