#!/usr/bin/env python3
"""Numbers quoted in the GPU computing and CUDA chapter. No GPU was available where the chapter was written, so the
timings are a model: DRAM bytes / achievable bandwidth, issue slots from the real SASS instruction counts of
build/kernels.sm_87.sass.txt, and a fixed launch gap. Replace them with bench_preprocess.cu results on a board.
Run: python3 numbers.py
"""
import math

# ---------------------------------------------------------------- Jetson AGX Orin 64 GB GPU (Ampere, sm_87)
SM = 16; SCHED = 4; CLK = 1.30e9            # GPU max clock (MAXN)
CORES = 2048; TC_FP16_DENSE = 42.5e12       # 170 sparse INT8 TOPS -> 85 dense INT8 -> 42.5 dense FP16
BW_PEAK = 204.8e9                           # LPDDR5, 256-bit
BW_EFF = 150e9                              # assumed achievable for a streaming kernel (~73% of peak)
LAUNCH = 4e-6                               # assumed gap per dependent kernel launch in one stream
FP32 = CORES * 2 * CLK
print(f'Orin GPU: FP32 peak {FP32/1e12:.2f} TFLOPS, ridge FP32 {FP32/BW_PEAK:.1f} FLOP/B, '
      f'ridge FP16 tensor {TC_FP16_DENSE/BW_PEAK:.0f} FLOP/B')

# ---------------------------------------------------------------- Little's law
lat_ns = 550                                # assumed loaded DRAM latency seen by an SM
inflight = BW_PEAK * lat_ns * 1e-9
print(f'bytes in flight to saturate DRAM: {inflight/1e3:.0f} KB total, {inflight/SM/1e3:.1f} KB per SM, '
      f'= {inflight/SM/128:.0f} 128-B warp loads per SM')

# ---------------------------------------------------------------- the frame
W, H = 1920, 1080; OW, OH = 960, 544; ROWS = 540
nv12 = W * H * 3 // 2
out16 = OW * OH * 3 * 2
print(f'NV12 in {nv12/1e6:.2f} MB, FP16 CHW out {out16/1e6:.2f} MB, ideal {(nv12+out16)/1e6:.2f} MB '
      f'-> {(nv12+out16)/BW_PEAK*1e6:.1f} us at peak, {(nv12+out16)/BW_EFF*1e6:.1f} us at {BW_EFF/1e9:.0f} GB/s')

rgb32 = W * H * 3 * 4; small32 = OW * ROWS * 3 * 4
v0 = [('k0_nv12_to_rgb', nv12 + rgb32), ('k0_resize', rgb32 + small32), ('k0_normalize', small32 + out16)]
v0_bytes = sum(b for _, b in v0)
for n, b in v0:
    print(f'  v0 {n:16s} {b/1e6:6.2f} MB')
print(f'v0 total {v0_bytes/1e6:.1f} MB = {v0_bytes/(nv12+out16):.1f}x ideal; '
      f'time ~ {v0_bytes/BW_EFF*1e6 + 3*LAUNCH*1e6:.0f} us')

# issue-limited time from static SASS counts (one pass, no loops): warp instructions / (SM*SCHED per cycle)
pix = OW * OH
def issue_us(instr_per_thread, threads):
    return instr_per_thread * threads / 32 / (SM * SCHED) / CLK * 1e6
k2_ins, k3_ins = 199, 215                   # from build/sass_stats.txt
t2_issue = issue_us(k2_ins, pix); t3_issue = issue_us(k3_ins, pix / 4)
t_mem = (nv12 + out16) / BW_EFF * 1e6
print(f'v2 issue {t2_issue:.0f} us vs memory {t_mem:.0f} us -> ~{max(t2_issue, t_mem) * 1.3 + LAUNCH*1e6:.0f} us '
      f'(both near their limit, overlap imperfect: x1.3)')
print(f'v3 issue {t3_issue:.0f} us vs memory {t_mem:.0f} us -> ~{t_mem + LAUNCH*1e6:.0f} us (memory bound)')
print(f'memory instructions per output pixel: v2 {12+3}, v3 {(3+3)/4}')

# v1: one thread per row: OH threads = 17 warps for 16 SMs, no latency hiding
warps = math.ceil(OH / 32)
cyc_iter = 199 * 5 + 700 + 12 * 32          # dependent issue ~5 cycles, one DRAM round trip, 32-sector replays per load
t1 = cyc_iter * OW / CLK * 1e6
print(f'v1: {OH} threads = {warps} warps on {SM} SMs ({warps/(SM*48)*100:.1f}% of resident-warp capacity); '
      f'~{cyc_iter} cycles per pixel per thread x {OW} -> ~{t1/1e3:.1f} ms')

copy = 2 * nv12                             # memcpy of the camera frame into a cudaMalloc buffer (read + write)
print(f'v4: staging copy on Orin {copy/1e6:.1f} MB -> {copy/BW_EFF*1e6:.0f} us; '
      f'discrete H2D over PCIe 4.0 x16 (~25 GB/s pinned) {nv12/25e9*1e6:.0f} us, pageable (~12 GB/s) {nv12/12e9*1e6:.0f} us')

# ---------------------------------------------------------------- occupancy on sm_87
LIM = dict(warps=48, blocks=16, regs=65536, smem=164 * 1024, reg_unit=256, smem_unit=128, smem_reserved=1024)
def occupancy(threads, regs, smem):
    wpb = math.ceil(threads / 32)
    b_w = LIM['warps'] // wpb
    rpw = math.ceil(regs * 32 / LIM['reg_unit']) * LIM['reg_unit']
    b_r = (LIM['regs'] // rpw) // wpb
    s = math.ceil((smem + LIM['smem_reserved']) / LIM['smem_unit']) * LIM['smem_unit']
    b_s = LIM['smem'] // s if smem else 99
    b = min(b_w, b_r, b_s, LIM['blocks'])
    return b, b * wpb, b * wpb / LIM['warps'], dict(warps=b_w, regs=b_r, smem=b_s, blocks=LIM['blocks'])
for name, t, r, s in [('k2_fused_pixels', 256, 34, 0), ('k3_fused_2to1_vec', 256, 24, 0), ('mm_tiled', 1024, 38, 8192),
                      ('mm_regblock', 256, 40, 8192), ('reduce_shuffle', 256, 12, 128), ('example 128 regs', 256, 128, 0),
                      ('example 48 KB smem', 128, 32, 48 * 1024)]:
    b, w, o, lim = occupancy(t, r, s)
    print(f'occupancy {name:18s} {t:4d} thr {r:3d} regs {s:6d} B smem -> {b:2d} blocks {w:2d} warps {o*100:3.0f}%  {lim}')

# ---------------------------------------------------------------- roofline points (intensity vs DRAM traffic)
pre_flops = 34                              # per output pixel: 2x2 mean 4, yuv2rgb 9, clamp 6, normalise 6, misc
print(f'preprocess intensity {pre_flops/12:.1f} FLOP/B -> attainable {min(FP32, pre_flops/12*BW_EFF)/1e9:.0f} GFLOP/s')
N = 2048
for name, bytes_ in [('naive (no reuse)', 2 * N**3 * 4), ('tiled T=32', 2 * N**3 * 4 / 32), ('regblock 64', 2 * N**3 * 4 / 64)]:
    print(f'matmul N={N} {name:16s} intensity {2*N**3/bytes_:6.2f} FLOP/B')
print(f'reduction intensity {1/4:.2f} FLOP/B; 8 Mi floats -> {8*2**20*4/BW_EFF*1e6:.0f} us')

# ---------------------------------------------------------------- coalescing cases (32 lanes)
def sectors(addrs, size):
    s = set()
    for a in addrs:
        for b in range(a, a + size):
            s.add(b // 32)
    return len(s)
cases = {
    'float, stride 1': ([4 * i for i in range(32)], 4),
    'float, stride 1, +4 B offset': ([4 + 4 * i for i in range(32)], 4),
    'float, stride 2': ([8 * i for i in range(32)], 4),
    'float, stride 32': ([128 * i for i in range(32)], 4),
    'byte, stride 2 (k2 luma)': ([2 * i for i in range(32)], 1),
    'byte, rows 2*1920 apart (k1 luma)': ([2 * 1920 * i for i in range(32)], 1),
    'uint2 (k3 luma)': ([8 * i for i in range(32)], 8),
    'half, stride 1 (k2 store)': ([2 * i for i in range(32)], 2),
}
for k, (a, sz) in cases.items():
    n = sectors(a, sz)
    print(f'coalescing {k:34s} {n:2d} sectors, efficiency {32*sz/(n*32)*100:5.1f}%')
def bank_conflict(stride_words):
    banks = {}
    for i in range(32):
        w = i * stride_words
        banks.setdefault(w % 32, set()).add(w)
    return max(len(v) for v in banks.values())
for s in (1, 2, 4, 8, 16, 32, 33):
    print(f'shared stride {s:2d} words: {bank_conflict(s)}-way')
