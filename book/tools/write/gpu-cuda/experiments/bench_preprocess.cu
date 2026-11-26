// Benchmark of the preprocessing versions of Chapter 6 on a real GPU (Jetson / DRIVE Orin or a discrete card).
// Build:  nvcc -O3 -std=c++17 -arch=sm_87 bench_preprocess.cu -o bench   (sm_86/sm_89 for desktop Ampere/Ada)
// Run:    ./bench          prints the median time per version over 200 runs, measured with CUDA events.
// The chapter's numbers are a model (numbers.py) because the container that wrote it had no GPU; this program is
// what replaces them with measurements.
#include "kernels.cu"
#include <cuda_runtime.h>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <vector>

#define CK(x) do { cudaError_t e = (x); if (e != cudaSuccess) { \
    std::fprintf(stderr, "%s:%d %s\n", __FILE__, __LINE__, cudaGetErrorString(e)); std::exit(1); } } while (0)

template <class F> float median_ms(F launch, cudaStream_t s, int reps = 200) {
    cudaEvent_t a, b; CK(cudaEventCreate(&a)); CK(cudaEventCreate(&b));
    std::vector<float> t;
    for (int i = 0; i < 10; ++i) launch();                 // warm-up: clocks, caches, lazy module loading
    for (int i = 0; i < reps; ++i) {
        CK(cudaEventRecord(a, s)); launch(); CK(cudaEventRecord(b, s));
        CK(cudaEventSynchronize(b));
        float ms; CK(cudaEventElapsedTime(&ms, a, b)); t.push_back(ms);
    }
    std::sort(t.begin(), t.end());
    return t[t.size() / 2];
}

int main() {
    const int W = 1920, H = 1080, pitch = 1920, OW = 960, OH = 544, rows = 540, top = 2;
    const float s = 2.f;
    Norm n;
    const float mean[3] = {0.485f, 0.456f, 0.406f}, stdv[3] = {0.229f, 0.224f, 0.225f};
    for (int c = 0; c < 3; ++c) { n.s[c] = 1.f / (255.f * stdv[c]); n.b[c] = -mean[c] / stdv[c]; }

    uint8_t* nv12; __half* out; float *rgb, *small;
    CK(cudaMalloc(&nv12, pitch * H * 3 / 2));
    CK(cudaMalloc(&out, sizeof(__half) * OW * OH * 3));
    CK(cudaMalloc(&rgb, sizeof(float) * W * H * 3));
    CK(cudaMalloc(&small, sizeof(float) * OW * rows * 3));
    std::vector<uint8_t> host(pitch * H * 3 / 2);
    for (size_t i = 0; i < host.size(); ++i) host[i] = (uint8_t)(i * 2654435761u >> 24);
    CK(cudaMemcpy(nv12, host.data(), host.size(), cudaMemcpyHostToDevice));
    const uint8_t* uv = nv12 + pitch * H;
    cudaStream_t st; CK(cudaStreamCreate(&st));
    dim3 b2(32, 8);

    float t0 = median_ms([&] {
        k0_nv12_to_rgb<<<dim3((W + 31) / 32, (H + 7) / 8), b2, 0, st>>>(nv12, uv, pitch, rgb, W, H);
        k0_resize<<<dim3(OW / 32, (rows + 7) / 8), b2, 0, st>>>(rgb, W, H, small, OW, rows, s, s);
        k0_normalize<<<dim3(OW / 32, OH / 8), b2, 0, st>>>(small, out, OW, OH, top, rows, n);
    }, st);
    float t1 = median_ms([&] {
        k1_fused_rows<<<(OH + 127) / 128, 128, 0, st>>>(nv12, uv, pitch, W, H, out, OW, OH, top, rows, s, n);
    }, st, 20);
    float t2 = median_ms([&] {
        k2_fused_pixels<<<dim3(OW / 32, OH / 8), b2, 0, st>>>(nv12, uv, pitch, W, H, out, OW, OH, top, rows, s, n);
    }, st);
    float t3 = median_ms([&] {
        k3_fused_2to1_vec<<<dim3((OW / 4 + 31) / 32, OH / 8), b2, 0, st>>>(nv12, uv, pitch, out, OW, OH, top, rows, n);
    }, st);
    CK(cudaGetLastError());
    std::printf("v0 three kernels  %8.1f us\nv1 thread per row %8.1f us\nv2 thread per px  %8.1f us\n"
                "v3 2:1 vectorised %8.1f us\n", t0 * 1e3, t1 * 1e3, t2 * 1e3, t3 * 1e3);
    return 0;
}
