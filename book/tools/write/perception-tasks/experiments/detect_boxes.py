"""Boxes for Figures 2.2 and 10.1 and the NMS count in Section 2.1. Run from the weights dir:
  python3 detect_boxes.py <experiments dir>   -> boxes.json"""
import sys, json, torch
from pathlib import Path
torch.set_num_threads(4)
from ultralytics import YOLO, RTDETR
EXP = Path(sys.argv[1]); IMG = str(EXP / 'street.jpg'); out = {}
def boxes(r): return [[r.names[int(c)], round(s, 2)] + [round(v) for v in b] for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
m = YOLO('yolo11n.pt')
for iou in (0.7, 0.999):
    r = m.predict(IMG, verbose=False, imgsz=640, conf=0.25, iou=iou)[0]
    print(f'YOLO11n conf>=0.25, NMS IoU {iou}: {len(r.boxes)} boxes; letterboxed input {r.orig_shape} -> ', r.speed)
    out[f'yolo11n_iou{iou}'] = boxes(r)
m = YOLO('yolo26n.pt')
r = m.predict(IMG, verbose=False, imgsz=640, conf=0.25)[0]   # end-to-end head, no NMS
print(f'YOLO26n conf>=0.25: {len(r.boxes)} boxes'); out['yolo26n'] = boxes(r)
r = RTDETR('rtdetr-l.pt').predict(IMG, verbose=False, imgsz=640, conf=0.25)[0]; out['rtdetr'] = boxes(r)
m = YOLO('yoloe-11s-seg.pt')
for key, prompts in (('yoloe_a', ['car', 'person', 'traffic light', 'street lamp', 'street sign', 'tree', 'house']),
                     ('yoloe_b', ['vehicle', 'pedestrian', 'traffic signal', 'lamp post', 'road sign', 'SUV', 'crosswalk'])):
    m.set_classes(prompts); r = m.predict(IMG, verbose=False, imgsz=640, conf=0.15)[0]
    out[key] = {'prompts': prompts, 'boxes': boxes(r)}; print(key, len(r.boxes), 'boxes')
(EXP / 'boxes.json').write_text(json.dumps(out))
from collections import Counter
for k, v in out.items():
    b = v if isinstance(v, list) else v['boxes']
    print(k, len(b), dict(Counter(x[0] for x in b)), [(x[0], x[1]) for x in b][:12] if k.startswith('yoloe') else '')
