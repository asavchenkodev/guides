// CPU emulation of the preprocessing kernels (no GPU needed): runs every thread of every block sequentially and
// checks that v1, v2 and v3 produce the same tensor, and how far the three-kernel v0 is from them.
// Build: g++ -O2 -std=c++17 emulate_preprocess.cpp -o emu && ./emu
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
struct D3 { unsigned x = 0, y = 0, z = 0; };
static D3 threadIdx, blockIdx, blockDim, gridDim;
typedef _Float16 __half;
struct float3 { float x, y, z; };
struct uint2 { unsigned x, y; };
static float3 make_float3(float a, float b, float c) { return {a, b, c}; }
static __half __float2half(float f) { return (__half)f; }
template <class T> static T __ldg(const T* p) { return *p; }
using std::max; using std::min;
#define __global__
#define __device__
#define __forceinline__ inline
#define __restrict__
#define __launch_bounds__(n)
#define KERNELS_PREPROCESS_ONLY
#include "kernels.cu"

template <class K> void launch(D3 grid, D3 block, K k) {
    gridDim = grid; blockDim = block;
    for (blockIdx.y = 0; blockIdx.y < grid.y; ++blockIdx.y)
        for (blockIdx.x = 0; blockIdx.x < grid.x; ++blockIdx.x)
            for (threadIdx.y = 0; threadIdx.y < block.y; ++threadIdx.y)
                for (threadIdx.x = 0; threadIdx.x < block.x; ++threadIdx.x) k();
}

int main() {
    const int W = 1920, H = 1080, pitch = 1920, OW = 960, OH = 544, rows = 540, top = 2;
    Norm n; const float mean[3] = {0.485f, 0.456f, 0.406f}, sd[3] = {0.229f, 0.224f, 0.225f};
    for (int c = 0; c < 3; ++c) { n.s[c] = 1.f / (255.f * sd[c]); n.b[c] = -mean[c] / sd[c]; }
    std::vector<uint8_t> img(pitch * H * 3 / 2);
    for (int r = 0; r < H; ++r) for (int x = 0; x < W; ++x)             // smooth gradients plus texture
        img[r * pitch + x] = (uint8_t)(16 + (219 * x / W + 40 * ((x / 7 + r / 5) % 2)) % 220);
    for (int r = 0; r < H / 2; ++r) for (int x = 0; x < W / 2; ++x) {
        img[pitch * H + r * pitch + 2 * x] = (uint8_t)(128 + 30 * std::sin(x * 0.01));
        img[pitch * H + r * pitch + 2 * x + 1] = (uint8_t)(128 + 30 * std::cos(r * 0.013));
    }
    const uint8_t *y = img.data(), *uv = img.data() + pitch * H;
    size_t N = (size_t)OW * OH * 3;
    std::vector<__half> o0(N), o1(N), o2(N), o3(N);
    std::vector<float> rgb((size_t)W * H * 3), small((size_t)OW * rows * 3);
    launch({W / 32, (H + 7) / 8}, {32, 8}, [&] { k0_nv12_to_rgb(y, uv, pitch, rgb.data(), W, H); });
    launch({OW / 32, (rows + 7) / 8}, {32, 8}, [&] { k0_resize(rgb.data(), W, H, small.data(), OW, rows, 2.f, 2.f); });
    launch({OW / 32, OH / 8}, {32, 8}, [&] { k0_normalize(small.data(), o0.data(), OW, OH, top, rows, n); });
    launch({(OH + 127) / 128, 1}, {128, 1}, [&] { k1_fused_rows(y, uv, pitch, W, H, o1.data(), OW, OH, top, rows, 2.f, n); });
    launch({OW / 32, OH / 8}, {32, 8}, [&] { k2_fused_pixels(y, uv, pitch, W, H, o2.data(), OW, OH, top, rows, 2.f, n); });
    launch({(OW / 4 + 31) / 32, OH / 8}, {32, 8}, [&] { k3_fused_2to1_vec(y, uv, pitch, o3.data(), OW, OH, top, rows, n); });
    auto cmp = [&](const char* name, const std::vector<__half>& a, const std::vector<__half>& b) {
        double mx = 0, sum = 0; size_t at = 0;
        for (size_t i = 0; i < N; ++i) { double d = std::fabs((double)a[i] - (double)b[i]); if (d > mx) { mx = d; at = i; } sum += d; }
        std::printf("%-8s max |diff| %.4f  mean %.5f  (in 8-bit levels: max %.2f)\n", name, mx, sum / N, mx * 255 * 0.226);
        std::printf("         worst at c=%zu r=%zu x=%zu: %.3f vs %.3f\n", at / ((size_t)OW * OH), at / OW % OH, at % OW, (double)a[at], (double)b[at]);
    };
    cmp("v1 v2", o1, o2); cmp("v2 v3", o2, o3); cmp("v0 v2", o0, o2);
    return 0;
}
