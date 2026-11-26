"""Relative depth on CPU (both ONNX exports take a square input, so the wide street image is squashed) with two ONNX models: MiDaS v2.1 small (2019/2020) and Depth Anything V2 Small (2024).
Run: python3 depth_onnx.py <dir with model-small.onnx and depth_anything_v2_vits.onnx>
Prints latency and how each model orders a few image regions; writes depth_maps.png (inverse depth, near = bright)."""
import sys, time, statistics
from pathlib import Path
import numpy as np, onnxruntime as ort
from PIL import Image
HERE = Path(__file__).resolve().parent; MD = Path(sys.argv[1])
img = Image.open(HERE / 'street.jpg').convert('RGB'); W, H = img.size
def run(path, size, mean, std, keep_aspect):
    so = ort.SessionOptions(); so.intra_op_num_threads = 4
    s = ort.InferenceSession(str(path), so, providers=['CPUExecutionProvider'])
    inp = s.get_inputs()[0]
    if keep_aspect:   # DA-V2: short side 518, multiple of 14
        h = size; w = int(round(W / H * size / 14)) * 14
    else: h = w = size
    x = np.asarray(img.resize((w, h), Image.BICUBIC), np.float32) / 255.0
    x = ((x - mean) / std).transpose(2, 0, 1)[None].astype(np.float32)
    s.run(None, {inp.name: x}); ts = []
    for _ in range(5):
        t = time.perf_counter(); y = s.run(None, {inp.name: x})[0]; ts.append(time.perf_counter() - t)
    d = np.squeeze(y); d = np.asarray(Image.fromarray(d.astype(np.float32)).resize((W, H), Image.BILINEAR))
    return d, 1000 * statistics.median(ts), (h, w), inp.shape
IMN = (np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225]))
res = {'MiDaS v2.1 small': run(MD / 'model-small.onnx', 256, *IMN, False),
       'Depth Anything V2 Small': run(MD / 'depth_anything_v2_vits.onnx', 518, *IMN, False)}
# regions (x0,y0,x1,y1) in the 1164x450 street image (comma2k19 frame, see CREDITS.json)
regions = {'road just ahead': (450, 400, 700, 445), 'minivan on the left': (200, 265, 285, 330),
           'pedestrian at the crossing': (905, 265, 927, 330), 'parked cars far down the left': (405, 256, 485, 270),
           'fog at the end of the road': (500, 180, 600, 235), 'sky': (110, 11, 225, 67)}
for name, (d, ms, hw, shp) in res.items():
    lo, hi = np.percentile(d, 1), np.percentile(d, 99); n = (d - lo) / (hi - lo)
    print(f'{name}: input {hw[1]}x{hw[0]} (model input {shp}), {ms:.0f} ms median on 4 CPU threads')
    for rn, (a, b, c, e) in regions.items():
        print(f'   {rn:30s} normalised inverse depth {np.median(n[b:e, a:c]):.2f}')
    res[name] = (np.clip(n, 0, 1), ms)
# figure strip: image | MiDaS | DA-V2 (magma-like ramp without matplotlib)
def ramp(v):
    stops = np.array([[0, 0, 4], [59, 15, 112], [140, 41, 129], [222, 73, 104], [254, 159, 109], [252, 253, 191]], float)
    t = v * (len(stops) - 1); i = np.clip(t.astype(int), 0, len(stops) - 2); f = (t - i)[..., None]
    return (stops[i] * (1 - f) + stops[i + 1] * f).astype(np.uint8)
tiles = [np.asarray(img)] + [ramp(res[k][0]) for k in ['MiDaS v2.1 small', 'Depth Anything V2 Small']]
strip = np.concatenate([np.pad(t, ((0, 0), (0, 6), (0, 0)), constant_values=255) for t in tiles], axis=1)[:, :-6]
Image.fromarray(strip).save(HERE / 'depth_maps.png'); print('wrote depth_maps.png', strip.shape)
