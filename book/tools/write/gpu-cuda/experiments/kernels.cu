// Kernels of the GPU computing and CUDA chapter (book/ch/gpu-cuda.html).
// Compiled without a GPU by nvrtc_build.py (NVRTC + ptxas for sm_87, Jetson AGX Orin / DRIVE Orin);
// the register counts and SASS quoted in the chapter come from build/kernels.sm_87.*.
#ifndef KERNELS_PREPROCESS_ONLY
#include <cuda_fp16.h>
#include <mma.h>
#endif
#ifdef __CUDACC_RTC__
typedef unsigned char uint8_t;      // NVRTC has no system headers
#else
#include <cstdint>
#endif

// ---------------------------------------------------------------- shared helpers
struct Norm { float s[3], b[3]; };     // out = rgb * s + b  (folds /255, mean and std per channel)

__device__ __forceinline__ float3 yuv2rgb(float y, float u, float v) {   // BT.709, limited (video) range
    y = 1.164f * (y - 16.f); u -= 128.f; v -= 128.f;
    return make_float3(y + 1.793f * v, y - 0.213f * u - 0.533f * v, y + 2.112f * u);
}
__device__ __forceinline__ float clamp255(float x) { return fminf(fmaxf(x, 0.f), 255.f); }

// ---------------------------------------------------------------- v0: three kernels, as ported from OpenCV calls
__global__ void k0_nv12_to_rgb(const uint8_t* y, const uint8_t* uv, int pitch, float* rgb, int W, int H) {
    int x = blockIdx.x * blockDim.x + threadIdx.x, r = blockIdx.y * blockDim.y + threadIdx.y;
    if (x >= W || r >= H) return;
    float Y = y[r * pitch + x];
    const uint8_t* c = uv + (r / 2) * pitch + (x / 2) * 2;
    float3 p = yuv2rgb(Y, c[0], c[1]);
    float* o = rgb + ((size_t)r * W + x) * 3;                      // HWC, FP32
    o[0] = clamp255(p.x); o[1] = clamp255(p.y); o[2] = clamp255(p.z);
}
__global__ void k0_resize(const float* in, int W, int H, float* out, int OW, int OH, float sx, float sy) {
    int x = blockIdx.x * blockDim.x + threadIdx.x, r = blockIdx.y * blockDim.y + threadIdx.y;
    if (x >= OW || r >= OH) return;
    float fx = (x + 0.5f) * sx - 0.5f, fy = (r + 0.5f) * sy - 0.5f;   // pixel-centre convention
    int x0 = max((int)floorf(fx), 0), y0 = max((int)floorf(fy), 0);
    int x1 = min(x0 + 1, W - 1), y1 = min(y0 + 1, H - 1);
    float ax = fx - floorf(fx), ay = fy - floorf(fy);
    for (int c = 0; c < 3; ++c) {
        float a = in[((size_t)y0 * W + x0) * 3 + c], b = in[((size_t)y0 * W + x1) * 3 + c];
        float d = in[((size_t)y1 * W + x0) * 3 + c], e = in[((size_t)y1 * W + x1) * 3 + c];
        out[((size_t)r * OW + x) * 3 + c] = (a + (b - a) * ax) * (1 - ay) + (d + (e - d) * ax) * ay;
    }
}
__global__ void k0_normalize(const float* in, __half* out, int OW, int OH, int top, int rows, Norm n) {
    int x = blockIdx.x * blockDim.x + threadIdx.x, r = blockIdx.y * blockDim.y + threadIdx.y;
    if (x >= OW || r >= OH) return;
    int ri = r - top;
    for (int c = 0; c < 3; ++c) {
        float v = (ri >= 0 && ri < rows) ? in[((size_t)ri * OW + x) * 3 + c] : 114.f;   // letterbox grey
        out[(size_t)c * OW * OH + (size_t)r * OW + x] = __float2half(v * n.s[c] + n.b[c]);  // CHW, FP16
    }
}

// ---------------------------------------------------------------- fused bilinear sample of one output pixel
__device__ __forceinline__ float3 sample_nv12(const uint8_t* y, const uint8_t* uv, int pitch, int W, int H,
                                              float fx, float fy) {
    int x0 = max((int)floorf(fx), 0), y0 = max((int)floorf(fy), 0);
    int x1 = min(x0 + 1, W - 1), y1 = min(y0 + 1, H - 1);
    float ax = fx - floorf(fx), ay = fy - floorf(fy);
    float a = y[y0 * pitch + x0], b = y[y0 * pitch + x1], d = y[y1 * pitch + x0], e = y[y1 * pitch + x1];
    float Y = (a + (b - a) * ax) * (1 - ay) + (d + (e - d) * ax) * ay;
    // chroma: half resolution, sample centres assumed at the centre of each 2x2 luma block
    float cx = (fx + 0.5f) * 0.5f - 0.5f, cy = (fy + 0.5f) * 0.5f - 0.5f;
    int u0 = max((int)floorf(cx), 0), v0 = max((int)floorf(cy), 0);
    int u1 = min(u0 + 1, W / 2 - 1), v1 = min(v0 + 1, H / 2 - 1);
    float bx = cx - floorf(cx), by = cy - floorf(cy);
    const uint8_t *p00 = uv + v0 * pitch + 2 * u0, *p01 = uv + v0 * pitch + 2 * u1;
    const uint8_t *p10 = uv + v1 * pitch + 2 * u0, *p11 = uv + v1 * pitch + 2 * u1;
    float U = (p00[0] + (p01[0] - p00[0]) * bx) * (1 - by) + (p10[0] + (p11[0] - p10[0]) * bx) * by;
    float V = (p00[1] + (p01[1] - p00[1]) * bx) * (1 - by) + (p10[1] + (p11[1] - p10[1]) * bx) * by;
    return yuv2rgb(Y, U, V);
}

// ---------------------------------------------------------------- v1: fused, one thread per output row (CPU-style)
__global__ void k1_fused_rows(const uint8_t* y, const uint8_t* uv, int pitch, int W, int H,
                              __half* out, int OW, int OH, int top, int rows, float s, Norm n) {
    int r = blockIdx.x * blockDim.x + threadIdx.x;               // lanes of a warp = 32 different rows
    if (r >= OH) return;
    size_t plane = (size_t)OW * OH;
    for (int x = 0; x < OW; ++x) {
        int ri = r - top;
        float3 p = make_float3(114.f, 114.f, 114.f);
        if (ri >= 0 && ri < rows) p = sample_nv12(y, uv, pitch, W, H, (x + 0.5f) * s - 0.5f, (ri + 0.5f) * s - 0.5f);
        size_t o = (size_t)r * OW + x;
        out[o]             = __float2half(clamp255(p.x) * n.s[0] + n.b[0]);
        out[plane + o]     = __float2half(clamp255(p.y) * n.s[1] + n.b[1]);
        out[2 * plane + o] = __float2half(clamp255(p.z) * n.s[2] + n.b[2]);
    }
}

// ---------------------------------------------------------------- v2: fused, one thread per output pixel
__global__ void k2_fused_pixels(const uint8_t* __restrict__ y, const uint8_t* __restrict__ uv, int pitch, int W, int H,
                                __half* __restrict__ out, int OW, int OH, int top, int rows, float s, Norm n) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;               // lanes of a warp = 32 neighbouring pixels
    int r = blockIdx.y * blockDim.y + threadIdx.y;
    if (x >= OW || r >= OH) return;
    int ri = r - top;
    float3 p = make_float3(114.f, 114.f, 114.f);
    if (ri >= 0 && ri < rows) p = sample_nv12(y, uv, pitch, W, H, (x + 0.5f) * s - 0.5f, (ri + 0.5f) * s - 0.5f);
    size_t plane = (size_t)OW * OH, o = (size_t)r * OW + x;
    out[o]             = __float2half(clamp255(p.x) * n.s[0] + n.b[0]);
    out[plane + o]     = __float2half(clamp255(p.y) * n.s[1] + n.b[1]);
    out[2 * plane + o] = __float2half(clamp255(p.z) * n.s[2] + n.b[2]);
}

// ---------------------------------------------------------------- v3: exact 2:1, four output pixels per thread
// For an exact 2:1 downscale with pixel-centre sampling, bilinear = mean of a 2x2 luma block, and the output
// pixel sits on a chroma sample. Each thread loads 8 luma bytes from two rows and 4 UV pairs with 64-bit loads
// and stores 4 halves (64 bits) per plane. Requires pitch % 8 == 0 and OW % 4 == 0.
__global__ void __launch_bounds__(256) k3_fused_2to1_vec(const uint8_t* __restrict__ y, const uint8_t* __restrict__ uv,
        int pitch, __half* __restrict__ out, int OW, int OH, int top, int rows, Norm n) {
    int q = blockIdx.x * blockDim.x + threadIdx.x;               // quad of output pixels
    int r = blockIdx.y * blockDim.y + threadIdx.y;
    if (q * 4 >= OW || r >= OH) return;
    int ri = r - top;
    size_t plane = (size_t)OW * OH, o = (size_t)r * OW + q * 4;
    __half h[3][4];
    if (ri >= 0 && ri < rows) {
        uint2 l0 = __ldg(reinterpret_cast<const uint2*>(y + (2 * ri) * pitch) + q);
        uint2 l1 = __ldg(reinterpret_cast<const uint2*>(y + (2 * ri + 1) * pitch) + q);
        uint2 c  = __ldg(reinterpret_cast<const uint2*>(uv + ri * pitch) + q);
        const uint8_t *a = (const uint8_t*)&l0, *b = (const uint8_t*)&l1, *cc = (const uint8_t*)&c;
        #pragma unroll
        for (int k = 0; k < 4; ++k) {
            float Y = 0.25f * (a[2 * k] + a[2 * k + 1] + b[2 * k] + b[2 * k + 1]);
            float3 p = yuv2rgb(Y, cc[2 * k], cc[2 * k + 1]);
            h[0][k] = __float2half(clamp255(p.x) * n.s[0] + n.b[0]);
            h[1][k] = __float2half(clamp255(p.y) * n.s[1] + n.b[1]);
            h[2][k] = __float2half(clamp255(p.z) * n.s[2] + n.b[2]);
        }
    } else {
        #pragma unroll
        for (int c = 0; c < 3; ++c)
            #pragma unroll
            for (int k = 0; k < 4; ++k) h[c][k] = __float2half(114.f * n.s[c] + n.b[c]);
    }
    #pragma unroll
    for (int c = 0; c < 3; ++c)
        *reinterpret_cast<uint2*>(out + c * plane + o) = *reinterpret_cast<uint2*>(h[c]);
}

#ifndef KERNELS_PREPROCESS_ONLY
// ---------------------------------------------------------------- divergence demo
__global__ void diverge(float* v, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    float x = v[i];
    if (x > 0.f) x = sqrtf(x) * 2.f;      // lanes with x > 0
    else         x = -x * x;              // the other lanes
    v[i] = x;
}

// ---------------------------------------------------------------- reductions (sum of floats)
__global__ void reduce_interleaved(const float* in, float* out, int n) {   // classic first attempt
    extern __shared__ float sm[];
    unsigned t = threadIdx.x, i = blockIdx.x * blockDim.x + t;
    sm[t] = i < n ? in[i] : 0.f;
    __syncthreads();
    for (unsigned s = 1; s < blockDim.x; s *= 2) {
        if (t % (2 * s) == 0) sm[t] += sm[t + s];         // divergent: active lanes spread over all warps
        __syncthreads();
    }
    if (t == 0) out[blockIdx.x] = sm[0];
}
__global__ void reduce_sequential(const float* in, float* out, int n) {
    extern __shared__ float sm[];
    unsigned t = threadIdx.x, i = blockIdx.x * blockDim.x + t;
    sm[t] = i < n ? in[i] : 0.f;
    __syncthreads();
    for (unsigned s = blockDim.x / 2; s > 0; s >>= 1) {
        if (t < s) sm[t] += sm[t + s];                    // active lanes packed into the first warps
        __syncthreads();
    }
    if (t == 0) out[blockIdx.x] = sm[0];
}
__device__ __forceinline__ float warp_sum(float v) {
    #pragma unroll
    for (int o = 16; o > 0; o >>= 1) v += __shfl_down_sync(0xffffffffu, v, o);
    return v;
}
__global__ void reduce_shuffle(const float* __restrict__ in, float* out, int n) {
    float v = 0.f;                                        // grid-stride loop: each thread sums many elements
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += gridDim.x * blockDim.x) v += in[i];
    v = warp_sum(v);                                      // 32 -> 1 inside each warp, no shared memory
    __shared__ float part[32];
    int lane = threadIdx.x & 31, w = threadIdx.x >> 5;
    if (lane == 0) part[w] = v;
    __syncthreads();
    if (w == 0) {
        v = lane < (blockDim.x >> 5) ? part[lane] : 0.f;
        v = warp_sum(v);
        if (lane == 0) atomicAdd(out, v);                 // one atomic per block
    }
}

// ---------------------------------------------------------------- histogram of an 8-bit image
__global__ void hist_global(const uint8_t* img, int n, unsigned* bins) {
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += gridDim.x * blockDim.x)
        atomicAdd(&bins[img[i]], 1u);
}
__global__ void hist_shared(const uint8_t* __restrict__ img, int n, unsigned* bins) {
    __shared__ unsigned h[256];
    for (int b = threadIdx.x; b < 256; b += blockDim.x) h[b] = 0;
    __syncthreads();
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < n; i += gridDim.x * blockDim.x)
        atomicAdd(&h[img[i]], 1u);                        // shared-memory atomics: on-chip, per block
    __syncthreads();
    for (int b = threadIdx.x; b < 256; b += blockDim.x)
        if (h[b]) atomicAdd(&bins[b], h[b]);              // 256 global atomics per block
}

// ---------------------------------------------------------------- transpose (bank conflicts)
constexpr int TILE = 32;
__global__ void transpose_naive(const float* in, float* out, int W, int H) {
    int x = blockIdx.x * TILE + threadIdx.x, y = blockIdx.y * TILE + threadIdx.y;
    for (int j = 0; j < TILE; j += blockDim.y)
        if (x < W && y + j < H) out[(size_t)x * H + y + j] = in[(size_t)(y + j) * W + x];   // strided writes
}
template <int PAD>
__global__ void transpose_tiled(const float* in, float* out, int W, int H) {
    __shared__ float tile[TILE][TILE + PAD];              // PAD = 1 shifts each row by one bank
    int x = blockIdx.x * TILE + threadIdx.x, y = blockIdx.y * TILE + threadIdx.y;
    for (int j = 0; j < TILE; j += blockDim.y)
        if (x < W && y + j < H) tile[threadIdx.y + j][threadIdx.x] = in[(size_t)(y + j) * W + x];
    __syncthreads();
    x = blockIdx.y * TILE + threadIdx.x; y = blockIdx.x * TILE + threadIdx.y;
    for (int j = 0; j < TILE; j += blockDim.y)
        if (x < H && y + j < W) out[(size_t)(y + j) * H + x] = tile[threadIdx.x][threadIdx.y + j];  // column read
}
template __global__ void transpose_tiled<0>(const float*, float*, int, int);
template __global__ void transpose_tiled<1>(const float*, float*, int, int);

// ---------------------------------------------------------------- matrix multiply C = A * B (row-major, N x N)
__global__ void mm_naive(const float* A, const float* B, float* C, int N) {
    int col = blockIdx.x * blockDim.x + threadIdx.x, row = blockIdx.y * blockDim.y + threadIdx.y;
    if (row >= N || col >= N) return;
    float acc = 0.f;
    for (int k = 0; k < N; ++k) acc += A[row * N + k] * B[k * N + col];
    C[row * N + col] = acc;
}
constexpr int T = 32;
__global__ void mm_tiled(const float* __restrict__ A, const float* __restrict__ B, float* C, int N) {
    __shared__ float As[T][T], Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int col = blockIdx.x * T + tx, row = blockIdx.y * T + ty;
    float acc = 0.f;
    for (int k0 = 0; k0 < N; k0 += T) {                   // N % T == 0 assumed
        As[ty][tx] = A[row * N + k0 + tx];                // each element of A and B is loaded once per tile...
        Bs[ty][tx] = B[(k0 + ty) * N + col];
        __syncthreads();
        #pragma unroll
        for (int k = 0; k < T; ++k) acc += As[ty][k] * Bs[k][tx];   // ...and used T times from shared memory
        __syncthreads();
    }
    C[row * N + col] = acc;
}
// 64x64 block tile, each thread computes a 4x4 micro-tile held in registers (register blocking)
constexpr int BT = 64, BK = 16, RT = 4;
__global__ void __launch_bounds__(256) mm_regblock(const float* __restrict__ A, const float* __restrict__ B, float* C, int N) {
    __shared__ float As[BK][BT], Bs[BK][BT];               // As stored transposed: As[k][row]
    int tid = threadIdx.x, tr = tid / 16, tc = tid % 16;   // 16 x 16 threads, each owns rows tr*4.., cols tc*4..
    int row0 = blockIdx.y * BT, col0 = blockIdx.x * BT;
    float acc[RT][RT] = {};
    for (int k0 = 0; k0 < N; k0 += BK) {
        for (int e = tid; e < BT * BK; e += 256) {         // cooperative loads, 4 elements per thread each
            int r = e / BK, k = e % BK;  As[k][r] = A[(row0 + r) * N + k0 + k];
            int kk = e / BT, c = e % BT; Bs[kk][c] = B[(k0 + kk) * N + col0 + c];
        }
        __syncthreads();
        #pragma unroll
        for (int k = 0; k < BK; ++k) {
            float a[RT], b[RT];
            #pragma unroll
            for (int i = 0; i < RT; ++i) { a[i] = As[k][tr * RT + i]; b[i] = Bs[k][tc * RT + i]; }
            #pragma unroll
            for (int i = 0; i < RT; ++i)
                #pragma unroll
                for (int j = 0; j < RT; ++j) acc[i][j] += a[i] * b[j];   // 16 FMAs per 8 shared loads
        }
        __syncthreads();
    }
    #pragma unroll
    for (int i = 0; i < RT; ++i)
        #pragma unroll
        for (int j = 0; j < RT; ++j) C[(row0 + tr * RT + i) * N + col0 + tc * RT + j] = acc[i][j];
}
// tensor cores through the WMMA API: one warp computes a 16x16 tile of C from FP16 inputs, FP32 accumulate
using namespace nvcuda;
__global__ void mm_wmma(const __half* A, const __half* B, float* C, int N) {
    int warp = (blockIdx.x * blockDim.x + threadIdx.x) / 32;
    int tilesN = N / 16, tr = warp / tilesN, tc = warp % tilesN;
    if (tr >= tilesN) return;
    wmma::fragment<wmma::matrix_a, 16, 16, 16, __half, wmma::row_major> a;
    wmma::fragment<wmma::matrix_b, 16, 16, 16, __half, wmma::row_major> b;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> c;
    wmma::fill_fragment(c, 0.f);
    for (int k = 0; k < N; k += 16) {
        wmma::load_matrix_sync(a, A + tr * 16 * N + k, N);
        wmma::load_matrix_sync(b, B + k * N + tc * 16, N);
        wmma::mma_sync(c, a, b, c);                       // compiles to HMMA instructions
    }
    wmma::store_matrix_sync(C + tr * 16 * N + tc * 16, c, N, wmma::mem_row_major);
}
#endif  // KERNELS_PREPROCESS_ONLY
