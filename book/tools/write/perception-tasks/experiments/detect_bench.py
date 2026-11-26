"""Detectors on CPU: YOLO11n (NMS), YOLO26n (NMS-free, if available), RT-DETR-L (NMS-free), and the
open-vocabulary YOLOE-11S with text prompts. Run from a scratch dir (weights download there):
  cd /tmp/x && python3 /path/experiments/detect_bench.py /path/experiments"""
import sys, time, statistics, json
from pathlib import Path
import torch
torch.set_num_threads(4)
from ultralytics import YOLO, RTDETR
EXP = Path(sys.argv[1]); IMG = str(EXP / 'street.jpg')
res = {}
def bench(name, model, **kw):
    model.predict(IMG, verbose=False, **kw)                       # warm-up
    ts = []
    for _ in range(10):
        t = time.perf_counter(); r = model.predict(IMG, verbose=False, **kw)[0]; ts.append(time.perf_counter() - t)
    sp = r.speed
    names = [r.names[int(c)] for c in r.boxes.cls]
    res[name] = dict(ms_total=round(1000 * statistics.median(ts), 1), pre=round(sp['preprocess'], 1),
                     infer=round(sp['inference'], 1), post=round(sp['postprocess'], 1), n=len(names),
                     classes={k: names.count(k) for k in sorted(set(names))})
    print(name, json.dumps(res[name])); return r
for name, ctor, w in [('YOLO11n', YOLO, 'yolo11n.pt'), ('YOLO26n', YOLO, 'yolo26n.pt'), ('RT-DETR-L', RTDETR, 'rtdetr-l.pt')]:
    try:
        m = ctor(w); print(name, 'params %.1fM' % (sum(p.numel() for p in m.model.parameters()) / 1e6))
        r = bench(name, m, imgsz=640, conf=0.25)
        r.save(filename=str(Path.cwd() / f'det_{name}.jpg'))
    except Exception as e:
        print(name, 'FAILED', type(e).__name__, str(e)[:200])
# Open vocabulary: YOLOE with text prompts that are not COCO classes
try:
    m = YOLO('yoloe-11s-seg.pt')
    prompts = ['car', 'person', 'street lamp', 'lane marking', 'tall building', 'sea wall', 'hat']
    m.set_classes(prompts)
    r = bench('YOLOE-11S text', m, imgsz=640, conf=0.15)
    r.save(filename=str(Path.cwd() / 'det_yoloe.jpg'))
    for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
        print('  ', r.names[int(c)], round(s, 2), [round(v) for v in b])
except Exception as e:
    print('YOLOE FAILED', type(e).__name__, str(e)[:300])
(EXP / 'detect_bench_output.json').write_text(json.dumps(res, indent=1))
