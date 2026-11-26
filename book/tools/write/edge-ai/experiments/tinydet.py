#!/usr/bin/env python3
"""Real numbers for the edge-ai chapter: a small single-stage detector graph in "training export" form
(Conv -> BatchNormalization -> SiLU as Sigmoid*Mul, FPN neck with Resize/Concat, decoupled heads),
then what ONNX Runtime's graph optimiser does to it, what INT8 PTQ costs in output error, and CPU latency.

Weights are random (He init, BN gammas spread like a trained net), so the error numbers illustrate
mechanisms (calibration method, per-tensor vs per-channel), not the accuracy of a real detector.
    pip install onnx onnxruntime numpy ; python3 tinydet.py [outdir]
"""
import sys, time, collections, json
from pathlib import Path
import numpy as np, onnx
from onnx import helper as h, TensorProto as TP, numpy_helper as nh
import onnxruntime as ort
from onnxruntime.quantization import (quantize_static, CalibrationDataReader, QuantFormat, QuantType,
                                      CalibrationMethod)

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/tinydet'); OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)
H, W = 384, 640
nodes, inits = [], []
cnt = collections.Counter()


def name(p):
    cnt[p] += 1
    return f'{p}{cnt[p]}'


def conv_bn_silu(x, cin, cout, k=3, s=1, act=True, bn=True):
    w = rng.normal(0, np.sqrt(2 / (cin * k * k)), (cout, cin, k, k)).astype(np.float32)
    n = name('conv'); inits.append(nh.from_array(w, n + '.w'))
    y = n + '.out'
    nodes.append(h.make_node('Conv', [x, n + '.w'], [y], name=n, kernel_shape=[k, k], strides=[s, s],
                             pads=[k // 2] * 4))
    if bn:
        g = np.exp(rng.normal(0, 0.6, cout)).astype(np.float32)          # gammas spread over ~e^±1.2
        b = rng.normal(0, 0.2, cout).astype(np.float32)
        m = rng.normal(0, 0.1, cout).astype(np.float32)
        v = np.exp(rng.normal(0, 0.3, cout)).astype(np.float32)
        for t, a in zip('gbmv', (g, b, m, v)):
            inits.append(nh.from_array(a, f'{n}.bn.{t}'))
        z = n + '.bn'
        nodes.append(h.make_node('BatchNormalization', [y] + [f'{n}.bn.{t}' for t in 'gbmv'], [z], name=n + '_bn',
                                 epsilon=1e-5))
        y = z
    if act:
        sg = n + '.sig'; o = n + '.silu'
        nodes.append(h.make_node('Sigmoid', [y], [sg], name=n + '_sig'))
        nodes.append(h.make_node('Mul', [y, sg], [o], name=n + '_mul'))
        y = o
    return y


def block(x, c):      # residual bottleneck
    y = conv_bn_silu(x, c, c, 1)
    y = conv_bn_silu(y, c, c, 3)
    o = name('add'); nodes.append(h.make_node('Add', [x, y], [o], name=o))
    return o


x = 'images'
x = conv_bn_silu(x, 3, 16, 3, 2)            # /2
x = conv_bn_silu(x, 16, 32, 3, 2)           # /4
x = block(x, 32)
x = conv_bn_silu(x, 32, 64, 3, 2)           # /8
p3 = block(x, 64)
x = conv_bn_silu(p3, 64, 128, 3, 2)         # /16
p4 = block(x, 128)
x = conv_bn_silu(p4, 128, 256, 3, 2)        # /32
p5 = block(x, 256)
# FPN neck: upsample p5, concat with p4, reduce; upsample, concat with p3
inits.append(nh.from_array(np.array([1, 1, 2, 2], np.float32), 'up_scales'))
u = conv_bn_silu(p5, 256, 128, 1)
r = name('resize'); nodes.append(h.make_node('Resize', [u, '', 'up_scales'], [r], name=r, mode='nearest'))
c = name('concat'); nodes.append(h.make_node('Concat', [r, p4], [c], name=c, axis=1))
n4 = conv_bn_silu(c, 256, 128, 3)
u = conv_bn_silu(n4, 128, 64, 1)
r = name('resize'); nodes.append(h.make_node('Resize', [u, '', 'up_scales'], [r], name=r, mode='nearest'))
c = name('concat'); nodes.append(h.make_node('Concat', [r, p3], [c], name=c, axis=1))
n3 = conv_bn_silu(c, 128, 64, 3)
# decoupled heads on two levels: class logits -> Sigmoid, box regression (4) raw
outs = []
for lvl, (f, ch) in enumerate([(n3, 64), (n4, 128)]):
    t = conv_bn_silu(f, ch, 64, 3)
    cls = conv_bn_silu(t, 64, 8, 1, act=False, bn=False)
    sc = name('score'); nodes.append(h.make_node('Sigmoid', [cls], [sc], name=sc))
    box = conv_bn_silu(t, 64, 4, 1, act=False, bn=False)
    outs += [(sc, 8, lvl), (box, 4, lvl)]
outputs = []
for o, ch, lvl in outs:
    hh, ww = (H // 8, W // 8) if lvl == 0 else (H // 16, W // 16)
    outputs.append(h.make_tensor_value_info(o, TP.FLOAT, [1, ch, hh, ww]))
graph = h.make_graph(nodes, 'tinydet', [h.make_tensor_value_info('images', TP.FLOAT, [1, 3, H, W])], outputs, inits)
model = h.make_model(graph, opset_imports=[h.make_opsetid('', 17)], producer_name='tinydet', ir_version=9)
onnx.checker.check_model(model)
fp32 = OUT / 'tinydet_fp32.onnx'; onnx.save(model, fp32)


def ops(path):
    m = onnx.load(path)
    return collections.Counter(n.op_type for n in m.graph.node), len(m.graph.node)


res = {'params': int(sum(np.prod(i.dims) for i in inits))}
res['export'] = ops(fp32)
for lvl, tag in [(ort.GraphOptimizationLevel.ORT_ENABLE_BASIC, 'basic'),
                 (ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED, 'extended')]:
    so = ort.SessionOptions(); so.graph_optimization_level = lvl
    so.optimized_model_filepath = str(OUT / f'tinydet_{tag}.onnx')
    ort.InferenceSession(str(fp32), so, providers=['CPUExecutionProvider'])
    res[tag] = ops(OUT / f'tinydet_{tag}.onnx')


def image(seed, bright=1.0):
    """Smooth random 'scene': low-frequency noise + a few sharp blobs, in [0,1] then normalised."""
    r = np.random.default_rng(seed)
    lo = r.normal(0, 1, (3, H // 32, W // 32))
    img = np.kron(lo, np.ones((32, 32)))[:, :H, :W]
    img = (img - img.min()) / (np.ptp(img) + 1e-6)
    for _ in range(6):
        y0, x0 = r.integers(0, H - 40), r.integers(0, W - 60)
        img[:, y0:y0 + 40, x0:x0 + 60] = r.uniform(0, 1, (3, 1, 1))
    img = np.clip(img * bright + r.normal(0, 0.02, img.shape), 0, 1)
    return ((img - 0.45) / 0.25)[None].astype(np.float32)


class Reader(CalibrationDataReader):
    def __init__(self, seeds): self.it = iter([{'images': image(s)} for s in seeds])
    def get_next(self): return next(self.it, None)


calib = range(100, 132)          # 32 calibration images
test = [image(s) for s in range(1000, 1016)]
pre = OUT / 'tinydet_basic.onnx'   # quantise the BN-folded graph, as vendor tools do


def run(path):
    s = ort.InferenceSession(str(path), providers=['CPUExecutionProvider'])
    return [s.run(None, {'images': t}) for t in test]


ref = run(fp32)


def sqnr(path):
    out = run(path)
    per = []
    for k in range(len(outputs)):
        a = np.concatenate([r[k].ravel() for r in ref]); b = np.concatenate([o[k].ravel() for o in out])
        per.append(10 * np.log10(np.sum(a * a) / np.sum((a - b) ** 2)))
    return [round(float(v), 1) for v in per]


res['quant'] = {}
for meth, mname, extra in [(CalibrationMethod.MinMax, 'minmax', {}),
                           (CalibrationMethod.Percentile, 'percentile', {'CalibPercentile': 99.99}),
                           (CalibrationMethod.Entropy, 'entropy', {})]:
    for pc in (False, True):
        tag = f'{mname}_{"perchannel" if pc else "pertensor"}'
        q = OUT / f'tinydet_int8_{tag}.onnx'
        quantize_static(str(pre), str(q), Reader(calib), quant_format=QuantFormat.QDQ, per_channel=pc,
                        activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8, calibrate_method=meth,
                        extra_options=extra)
        res['quant'][tag] = sqnr(q)
        print(tag, res['quant'][tag], flush=True)
res['fp16_sqnr_note'] = 'n/a on CPU EP'


def bench(path, n=200, threads=4):
    so = ort.SessionOptions(); so.intra_op_num_threads = threads
    s = ort.InferenceSession(str(path), so, providers=['CPUExecutionProvider'])
    for _ in range(20):
        s.run(None, {'images': test[0]})
    t = []
    for i in range(n):
        a = time.perf_counter(); s.run(None, {'images': test[i % len(test)]}); t.append((time.perf_counter() - a) * 1e3)
    t = np.array(t)
    return {k: round(float(v), 2) for k, v in
            dict(p50=np.percentile(t, 50), p99=np.percentile(t, 99), max=t.max(), mean=t.mean()).items()}


res['latency_ms'] = {'fp32_export_noopt': None}
so = ort.SessionOptions(); so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
res['latency_ms'] = {
    'fp32': bench(fp32),
    'int8_percentile_perchannel': bench(OUT / 'tinydet_int8_percentile_perchannel.onnx'),
}
# unoptimised fp32 for the fusion speed-up
s0 = ort.SessionOptions(); s0.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL; s0.intra_op_num_threads = 4
sess = ort.InferenceSession(str(fp32), s0, providers=['CPUExecutionProvider'])
for _ in range(20): sess.run(None, {'images': test[0]})
tt = []
for i in range(200):
    a = time.perf_counter(); sess.run(None, {'images': test[i % 16]}); tt.append((time.perf_counter() - a) * 1e3)
res['latency_ms']['fp32_no_graph_opt'] = {'p50': round(float(np.percentile(tt, 50)), 2), 'p99': round(float(np.percentile(tt, 99)), 2)}
for k in ('export', 'basic', 'extended'):
    c, n = res[k]; res[k] = {'nodes': n, 'ops': dict(c)}
qc, qn = ops(OUT / 'tinydet_int8_percentile_perchannel.onnx'); res['int8_qdq'] = {'nodes': qn, 'ops': dict(qc)}
(OUT / 'results.json').write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
