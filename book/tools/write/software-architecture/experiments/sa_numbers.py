#!/usr/bin/env python3
"""Numbers quoted in ch/software-architecture.html, reproducible.

Running example: a multi-camera perception and visualisation ECU with four 3 MP surround fisheye cameras and one
8 MP front camera at 30 fps, a vision SoC with ISP, GPU, NPU and 8 GB LPDDR5 (64-bit, 6400 MT/s), and a safety MCU.
All sizes are illustrative but typical; the point is the method (count buffers and bytes per frame per stage).

Run: python3 sa_numbers.py  (writes out/sa_numbers.txt as well)
"""
from pathlib import Path

MB = 1e6
FPS = 30
out = []


def p(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    out.append(s)


# ------------------------------------------------------------------ cameras and frame sizes
SUR = dict(n=4, w=1920, h=1536)          # 2.95 MP fisheye
FRONT = dict(n=1, w=3840, h=2160)        # 8.3 MP
def raw12(c): return c['w'] * c['h'] * 1.5            # packed RAW12
def nv12(c): return c['w'] * c['h'] * 1.5             # 8-bit Y + half-resolution interleaved UV
TENSOR_SUR = 640 * 512 * 3                           # int8 network input per surround camera
TENSOR_FRONT = 1280 * 704 * 3                        # int8 network input of the front network

p('== frame sizes')
p(f'surround RAW12 {raw12(SUR)/MB:.2f} MB, NV12 {nv12(SUR)/MB:.2f} MB, tensor {TENSOR_SUR/MB:.2f} MB')
p(f'front    RAW12 {raw12(FRONT)/MB:.2f} MB, NV12 {nv12(FRONT)/MB:.2f} MB, tensor {TENSOR_FRONT/MB:.2f} MB')

# ------------------------------------------------------------------ memory budget (static allocation at start-up)
p('\n== memory budget (MB)')
items = [
    ('Raw capture rings, 3 per camera', 3 * (SUR['n'] * raw12(SUR) + raw12(FRONT))),
    ('NV12 frame pools, 6 per camera', 6 * (SUR['n'] * nv12(SUR) + nv12(FRONT))),
    ('Network input tensors, double-buffered', 2 * (SUR['n'] * TENSOR_SUR + TENSOR_FRONT)),
    ('NPU weights (surround 25 MB, front 40 MB)', 65 * MB),
    ('NPU activation workspace (60 + 90 MB)', 150 * MB),
    ('Display framebuffers 1920x720 RGBA, triple', 3 * 1920 * 720 * 4),
    ('3D car model, textures, overlay assets', 64 * MB),
    ('Surround-view meshes and blend masks', 24 * MB),
    ('Recording ring: 10 s, H.265 (4 x 8 + 20 Mbit/s)', 10 * (4 * 8e6 + 20e6) / 8),
    ('Object lists, tracks, maps, logs', 32 * MB),
]
tot = 0
for name, b in items:
    tot += b
    p(f'  {name:52s} {b/MB:8.1f}')
p(f'  {"pipeline total":52s} {tot/MB:8.1f}')
OS_MW = 1500 * MB
p(f'  {"OS, middleware, services, page cache":52s} {OS_MW/MB:8.1f}')
alloc = tot + OS_MW
p(f'  {"allocated":52s} {alloc/MB:8.1f}  of 8192 MB -> {alloc/8192e6*100:.0f} % ; headroom {8192 - alloc/MB:.0f} MB')

# ------------------------------------------------------------------ DDR bandwidth per second at 30 fps
p('\n== DDR bandwidth (GB/s at 30 fps)')
PEAK = 6400e6 * 8           # 64-bit bus = 8 bytes per transfer
sur_pix = SUR['n'] * nv12(SUR) * (1 + 1 + 1 + 1 + 1 + 1)   # capture write, ISP read, ISP write, GPU read, preproc read, encoder read
sur_t = SUR['n'] * TENSOR_SUR * 2                            # preproc write, NPU read
front_pix = nv12(FRONT) * (1 + 1 + 1 + 1 + 1)              # capture write, ISP read, ISP write, preproc read, encoder read
front_t = TENSOR_FRONT * 2
bw = [
    ('surround pixels (6 passes over 4 x 4.4 MB)', (sur_pix + sur_t) * FPS),
    ('front pixels (5 passes over 12.4 MB)', (front_pix + front_t) * FPS),
    ('NPU surround: weights 25 MB + activation spill 40 MB per batch', 65 * MB * FPS),
    ('NPU front: weights 40 MB + activation spill 60 MB', 100 * MB * FPS),
    ('GPU render: textures, overdraw, 3D car (estimate)', 2.0e9),
    ('display: framebuffer write 30 Hz + scan-out 60 Hz', 1920 * 720 * 4 * (30 + 60)),
    ('CPU, OS, middleware (estimate)', 2.0e9),
]
tb = 0
for name, b in bw:
    tb += b
    p(f'  {name:62s} {b/1e9:6.2f}')
p(f'  {"total":62s} {tb/1e9:6.2f}  = {tb/PEAK*100:.0f} % of {PEAK/1e9:.1f} GB/s peak')
npu = (65 + 100) * MB * FPS
p(f'  NPU weights+spill share of total: {npu/tb*100:.0f} %; unbatched surround (4 x 65 MB): {4*65*MB*FPS/1e9:.1f} GB/s')

# The rear-view glass-to-glass budget is the model of Figure 11.1 in ../interactive.js (checked by check_interactive.js).

# ------------------------------------------------------------------ perception latency budget, exposure to object list
p('\n== perception budget (ms), exposure to object list on Ethernet: typical / worst')
per = [
    ('Exposure + readout (mid-exposure to last line)', 27, 37),
    ('Capture, ISP', 7.5, 10),
    ('Wait for the batch (4 cameras, sync window)', 4, 8),
    ('Pre-processing (GPU)', 3, 5),
    ('Inference, batch of 4 (NPU)', 18, 24),
    ('Post-processing, NMS (CPU pool)', 3, 6),
    ('Tracking and fusion of cameras', 2, 3),
    ('Serialise, publish (SOME/IP), switch', 1, 2),
]
t = [sum(s[i] for s in per) for i in (1, 2)]
for s in per:
    p(f'  {s[0]:58s} {s[1]:6.1f} {s[2]:6.1f}')
p(f'  {"total":58s} {t[0]:6.1f} {t[1]:6.1f}   requirement 100 ms p99 -> margin {100 - t[1]:.0f} ms')

# ------------------------------------------------------------------ queueing: why utilisation budgets keep headroom
p('\n== M/M/1 mean time in system / service time = 1/(1-rho)')
for rho in (0.5, 0.7, 0.8, 0.9, 0.95):
    p(f'  utilisation {rho:.2f}: {1/(1-rho):5.1f} x')

# ------------------------------------------------------------------ rate-monotonic utilisation bound
p('\n== Liu-Layland bound n(2^(1/n)-1)')
for n in (1, 2, 3, 4, 5, 10):
    p(f'  n={n:2d}: {n*(2**(1/n)-1):.3f}')

# ------------------------------------------------------------------ retries
p('\n== retry amplification: expected calls reaching the bottom per top request')


def amp(p_fail, attempts, layers):
    e, q = 1.0, p_fail
    for _ in range(layers):
        if q >= 1:
            e_layer, q_next = attempts, 1.0
        else:
            e_layer = (1 - q ** attempts) / (1 - q)
            q_next = q ** attempts
        e *= e_layer
        q = q_next
    return e, q


for pf in (0.01, 0.5, 0.9, 1.0):
    for a, l in ((3, 1), (3, 3), (4, 4)):
        e, q = amp(pf, a, l)
        p(f'  p_fail={pf:4.2f} attempts/layer={a} layers={l}: load x{e:6.2f}, end failure {q:.4f}')

# ------------------------------------------------------------------ availability
p('\n== availability')
year_h = 365.25 * 24
for a in (0.99, 0.999, 0.9999, 0.99999):
    p(f'  {a*100:.3f} %: {(1-a)*year_h:8.2f} h/year = {(1-a)*year_h*60:8.1f} min/year')
a = 0.999
p(f'  three in series at 99.9 %: {a**3*100:.2f} %; two in parallel: {(1-(1-a)**2)*100:.4f} %')
# a car: 1 h per day of driving, 365 days
p(f'  restart of a 300 ms process at 30 fps loses {0.3*FPS:.0f} frames')

# ------------------------------------------------------------------ messages: SOME/IP object list size
p('\n== object list message')
obj = 64 * (4 + 4 * 3 + 4 * 3 + 4 * 3 + 2 + 1 + 1)   # id, pos, size, velocity, class, confidence bytes
hdr = 16 + 8
p(f'  64 objects -> {obj + hdr} bytes per message, {(obj + hdr) * 30 * 8 / 1e6:.2f} Mbit/s at 30 Hz')

Path(__file__).with_name('out').mkdir(exist_ok=True)
(Path(__file__).parent / 'out' / 'sa_numbers.txt').write_text('\n'.join(out) + '\n')

# ------------------------------------------------------------------ decision matrix (Section 13.1)
p('\n== decision matrix: frame transport between view and perception processes')
crit = ['bandwidth/latency', 'fault containment', 'portability', 'effort', 'debuggability']
opts = {'A copy over IPC': [1, 5, 5, 5, 4], 'B own shared-memory ring': [5, 2, 4, 3, 2],
        'C kernel buffer handles behind a port': [5, 4, 4, 2, 3]}
for wname, w in (('base', [30, 25, 15, 15, 15]), ('effort valued higher', [30, 10, 15, 30, 15])):
    p(f'  weights {wname}: ' + ', '.join(f'{c} {x}' for c, x in zip(crit, w)))
    for o, sc in opts.items():
        p(f'    {o:40s} {sum(a * b for a, b in zip(w, sc)) / 100:.2f}')
p(f'  extra DDR traffic for option A: copy 4 surround cameras to perception and recorder: '
  f'{2 * 2 * SUR["n"] * nv12(SUR) * FPS / 1e9:.2f} GB/s')

# ------------------------------------------------------------------ cloud counterpart (Section 14.3)
p('\n== fleet clip backend')
cars, clips, size = 1_000_000, 5, 50e6
day = cars * clips * size
p(f'  {cars:,} cars x {clips} clips x {size/1e6:.0f} MB = {day/1e12:.0f} TB/day, mean {day/86400/1e9:.2f} GB/s, '
  f'peak x3 {3*day/86400/1e9:.1f} GB/s; uploads {cars*clips/86400:.0f}/s mean')
p(f'  per year {day*365/1e15:.0f} PB; at 30 days retention {day*30/1e15:.1f} PB')
p(f'  one clip over LTE at 5 Mbit/s: {size*8/5e6:.0f} s')
