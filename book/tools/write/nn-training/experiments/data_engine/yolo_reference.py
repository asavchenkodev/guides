"""Reference labels for the mining experiment: YOLO11n (COCO, ultralytics assets v8.4.0) on the full-resolution
comma10k frames (1164x874, imgsz 1184). A frame counts as containing a pedestrian if a 'person' box has
confidence >= 0.4 and height >= 30 px, a truck if a 'truck' box has confidence >= 0.4 and height >= 60 px.
Usage: python3 -I yolo_reference.py IMG_DIR OUT.json   (run from a scratch dir; weights download to cwd)"""
import sys, os, json
from ultralytics import YOLO
D, OUT = sys.argv[1:3]
m = YOLO('yolo11n.pt'); res = {}
names = sorted(os.listdir(D))
for i in range(0, len(names), 16):
    for n, r in zip(names[i:i + 16], m.predict([os.path.join(D, n) for n in names[i:i + 16]], imgsz=1184, conf=0.25, iou=0.6, verbose=False)):
        b = []
        for (x1, y1, x2, y2), c, k in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.boxes.cls.tolist()):
            b.append([r.names[int(k)], round(c, 3), round(x1), round(y1), round(x2), round(y2)])
        res[n] = b
json.dump(res, open(OUT, 'w'))
print('frames', len(res))
