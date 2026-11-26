// decode.cu: threshold and compact the raw detector outputs on the GPU (one thread per location).
#include <cuda_fp16.h>
#include <cstdint>

constexpr int kLocations = 10710, kClasses = 8;          // 120x68 + 60x34 + 30x17 at 960x544

struct Candidate {                                        // 24 bytes
  float x0, y0, x1, y1, score;
  int16_t cls;
  uint16_t loc;                                           // location index: a stable tie-breaker for sorting
};

struct Level { int first, w; float stride; };
__device__ __forceinline__ Level levelOf(int i) {
  return i < 8160 ? Level{0, 120, 8.f} : i < 10200 ? Level{8160, 60, 16.f} : Level{10200, 30, 32.f};
}

// logits: [kClasses][kLocations] raw class scores; ltrb: [4][kLocations] distances to the box edges in strides.
// threshLogit = log(p / (1 - p)) for the score threshold p, e.g. -1.0986 for p = 0.25.
__global__ void decode(__half const* __restrict__ logits, __half const* __restrict__ ltrb, float threshLogit,
                       Candidate* __restrict__ out, int* count, int maxOut) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  if (i >= kLocations) return;
  float best = -1e30f;
  int cls = 0;
  for (int c = 0; c < kClasses; ++c) {                    // neighbouring threads read neighbouring halves
    float v = __half2float(logits[c * kLocations + i]);
    if (v > best) { best = v; cls = c; }
  }
  if (best < threshLogit) return;                         // almost every thread leaves here, no exp() computed
  int slot = atomicAdd(count, 1);
  if (slot >= maxOut) return;                             // bounded; the count still says how many were lost
  Level L = levelOf(i);
  int j = i - L.first;
  float cx = (j % L.w + 0.5f) * L.stride, cy = (j / L.w + 0.5f) * L.stride;
  float l = __half2float(ltrb[0 * kLocations + i]) * L.stride, t = __half2float(ltrb[1 * kLocations + i]) * L.stride;
  float r = __half2float(ltrb[2 * kLocations + i]) * L.stride, b = __half2float(ltrb[3 * kLocations + i]) * L.stride;
  out[slot] = Candidate{cx - l, cy - t, cx + r, cy + b, 1.f / (1.f + __expf(-best)), int16_t(cls), uint16_t(i)};
}
