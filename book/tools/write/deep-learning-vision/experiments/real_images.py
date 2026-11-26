#!/usr/bin/env python3
"""Real images for the deep-learning-vision chapter (2026-11-14, IMAGE_PLAN).

Usage: python3 -I real_images.py WEIGHTS_DIR [OUT_DIR, default book/img/deep-learning-vision]
  WEIGHTS_DIR holds (all fetched from GitHub release assets):
    resnet50_ram-a26f946b.pth          timm, Apache-2.0
    jx_vit_base_p16_224-80ecf9dd.pth   timm (Google ViT-B/16 port), Apache-2.0
    yolo11n-seg.pt, rtdetr-l.pt        ultralytics/assets v8.3.0
    depth_anything_v2_vits.onnx        fabio-sim/Depth-Anything-ONNX v2.0.0 (Depth Anything V2 Small, Apache-2.0)
Inputs:  book/tools/images/sources/perception-tasks/comma2k19-example1-seg40-frame113.png (MIT, comma.ai)
         book/tools/images/sources/deep-learning-vision/distill-feature-visualization-sprite_hero.png (CC BY 4.0)
Outputs: book/img/deep-learning-vision/{distill-feature-vis,road-resnet-filters,road-resnet-stages,vit-patches,
         vit-posemb,road-crop,road-masks,road-depth}.jpg and real_images.json (numbers + boxes for figs_real.py).
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
BOOK = HERE.parents[3]
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else BOOK / 'img' / 'deep-learning-vision'
W = Path(sys.argv[1])
FRAME = BOOK / 'tools/images/sources/perception-tasks/comma2k19-example1-seg40-frame113.png'
SPRITE = BOOK / 'tools/images/sources/deep-learning-vision/distill-feature-visualization-sprite_hero.png'
J = {}


def save(im, name, q=85):
    im.convert('RGB').save(OUT / name, 'JPEG', quality=q, optimize=True)
    print('wrote', name, im.size)


frame = Image.open(FRAME).convert('RGB')                     # 1164 x 874
road = frame.crop((0, 110, 1164, 560))                       # the book's street.jpg crop (1164 x 450)
crop = road.crop((240, 0, 990, 450))                         # 750 x 450 centre: cars, lights, pedestrian

# ---------------------------------------------------------------- 1. Distill feature visualisation (as-is tiles)
sp = Image.open(SPRITE).convert('RGB')                       # 5 layer columns x 6 examples, 200 px tiles
T, G = 232, 20
dst = Image.new('RGB', (5 * T + 4 * G, 2 * T + G), 'white')
for col in range(5):
    for r, row in enumerate((0, 1)):
        t = sp.crop((col * 200, row * 200, col * 200 + 200, row * 200 + 200)).resize((T, T), Image.LANCZOS)
        dst.paste(t, (col * (T + G), r * (T + G)))
save(dst, 'distill-feature-vis.jpg')

# ---------------------------------------------------------------- 2. ResNet-50 filters and stage outputs
import torch, torchvision  # noqa: E402
torch.set_num_threads(4)
m = torchvision.models.resnet50()
m.load_state_dict(torch.load(W / 'resnet50_ram-a26f946b.pth', map_location='cpu'))
m.eval()
mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
inp = road.resize((640, 248), Image.BICUBIC)
x = (torch.from_numpy(np.asarray(inp)).permute(2, 0, 1)[None].float() / 255 - mean) / std
feats = {}
with torch.no_grad():
    h = m.maxpool(m.relu(m.bn1(m.conv1(x))))
    for name in ('layer1', 'layer2', 'layer3', 'layer4'):
        h = getattr(m, name)(h); feats[name] = h[0].numpy()
    # ImageNet top-5 on a centre square, for the caption only
    sq = road.crop((357, 0, 807, 450)).resize((224, 224), Image.BICUBIC)
    xs = (torch.from_numpy(np.asarray(sq)).permute(2, 0, 1)[None].float() / 255 - mean) / std
    p = m(xs).softmax(1)[0]
cats = torchvision.models.ResNet50_Weights.IMAGENET1K_V1.meta['categories']
J['resnet_top5'] = [(cats[i], round(float(p[i]), 3)) for i in p.topk(5).indices]
J['resnet_shapes'] = {k: list(v.shape) for k, v in feats.items()}
# conv1 filters: 64 x 3 x 7 x 7 -> 8 x 8 grid, each filter scaled to its own range
w = m.conv1.weight.detach().numpy()
FS, FG = 42, 6
grid = Image.new('RGB', (8 * FS + 7 * FG, 8 * FS + 7 * FG), 'white')
for k in range(64):
    f = w[k].transpose(1, 2, 0); f = (f - f.min()) / (f.max() - f.min() + 1e-9)
    t = Image.fromarray((f * 255).astype(np.uint8)).resize((FS, FS), Image.NEAREST)
    grid.paste(t, ((k % 8) * (FS + FG), (k // 8) * (FS + FG)))
save(grid, 'road-resnet-filters.jpg', q=90)


def heat(a):
    """activation map -> amber-on-navy colour image (0 = dark)"""
    a = np.clip(a / (np.percentile(a, 99.5) + 1e-9), 0, 1)
    lo, mid, hi = np.array([18, 32, 56]), np.array([15, 139, 141]), np.array([250, 214, 120])
    c = np.where(a[..., None] < 0.5, lo + (mid - lo) * (a[..., None] * 2), mid + (hi - mid) * ((a[..., None] - 0.5) * 2))
    return Image.fromarray(c.astype(np.uint8))


# one strip per stage: two channels drawn over the dimmed input, nearest upsampling so the grid stays visible.
# Channels: the six with the highest std/mean among those active on 6-35 % of the map were listed (probe run
# 2026-11-14); these two per stage were picked by eye as the clearest. They are examples, not "the" car channel.
CH = {'layer1': [20, 105], 'layer2': [351, 36], 'layer3': [14, 765], 'layer4': [1851, 1563]}
PW, PH, PG = 320, 124, 8
base = np.asarray(inp.convert('L').resize((PW, PH), Image.BICUBIC)).astype(float)[..., None] * 0.55
strip = Image.new('RGB', (4 * PW + 3 * PG, 2 * PH + PG), 'white')
chosen = CH
for s, name in enumerate(('layer1', 'layer2', 'layer3', 'layer4')):
    f = feats[name]
    for r, c in enumerate(CH[name]):
        a = np.clip(f[c] / (np.percentile(f[c], 99.5) + 1e-9), 0, 1)
        A = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((PW, PH), Image.NEAREST)).astype(float)[..., None] / 255
        col = np.asarray(heat(A[..., 0] * 0.999)).astype(float)
        mix = base * (1 - A) + col * A
        strip.paste(Image.fromarray(mix.astype(np.uint8)), (s * (PW + PG), r * (PH + PG)))
J['resnet_channels'] = chosen
save(strip, 'road-resnet-stages.jpg')
save(inp, 'road-resnet-input.jpg')

# ---------------------------------------------------------------- 3. ViT: real 224 image in 16 px patches, pos-embedding similarity
sq224 = road.crop((357, 0, 807, 450)).resize((224, 224), Image.BICUBIC)
big = sq224.resize((448, 448), Image.BICUBIC)
d = ImageDraw.Draw(big)
for i in range(1, 14):
    d.line([(i * 32, 0), (i * 32, 448)], fill=(255, 255, 255), width=2)
    d.line([(0, i * 32), (448, i * 32)], fill=(255, 255, 255), width=2)
save(big, 'vit-patches.jpg')
# 12 of the 196 tokens (row-major index = 14 * row + col), 64 px each
toks = Image.new('RGB', (12 * 64 + 11 * 6, 64), 'white')
order = [0, 1, 2, 9, 23, 119, 122, 123, 136, 137, 194, 195]   # sky, traffic light, cars, road
for k, t in enumerate(order):
    r, c = divmod(t, 14)
    toks.paste(sq224.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)).resize((64, 64), Image.NEAREST), (k * 70, 0))
save(toks, 'vit-tokens.jpg', q=90)
J['vit_token_order'] = order
sd = torch.load(W / 'jx_vit_base_p16_224-80ecf9dd.pth', map_location='cpu')
pe = sd['pos_embed'][0, 1:].numpy()                          # 196 x 768 (skip CLS)
pe = pe / np.linalg.norm(pe, axis=1, keepdims=True)
sim = pe @ pe.T                                              # 196 x 196 cosine similarity
# every second patch (7 x 7 of the 14 x 14 grid) so each small map is large enough to read. Cosine similarity below
# 0.6 is drawn dark: the maps also carry weaker echoes about 5 patches away (0.55-0.65) that would hide the peak.
TS, TG = 56, 6
pm = Image.new('RGB', (7 * TS + 6 * TG, 7 * TS + 6 * TG), 'white')
for gi, r in enumerate(range(0, 14, 2)):
    for gj, c in enumerate(range(0, 14, 2)):
        a = np.clip((sim[r * 14 + c].reshape(14, 14) - 0.6) / 0.4, 0, 1)
        pm.paste(heat(a * 0.999 + 1e-4 * (a.max() == 0)).resize((TS, TS), Image.NEAREST), (gj * (TS + TG), gi * (TS + TG)))
save(pm, 'vit-posemb.jpg', q=90)
nb = [sim[i, j] for i in range(196) for j in range(196) if i != j and abs(i // 14 - j // 14) + abs(i % 14 - j % 14) == 1]
far = [sim[i, j] for i in range(196) for j in range(196) if abs(i // 14 - j // 14) + abs(i % 14 - j % 14) >= 10]
J['vit_posemb'] = {'neighbour_mean': round(float(np.mean(nb)), 3), 'far_mean': round(float(np.mean(far)), 3),
                   'patch_embed': list(sd['patch_embed.proj.weight'].shape), 'pos_embed': list(sd['pos_embed'].shape)}

# ---------------------------------------------------------------- 4. detection + instance masks + depth on the centre crop
save(crop, 'road-crop.jpg')
from ultralytics import YOLO, RTDETR  # noqa: E402
cnp = np.asarray(crop)[:, :, ::-1].copy()                    # BGR for ultralytics
seg = YOLO(str(W / 'yolo11n-seg.pt'))
r = seg.predict(cnp, conf=0.25, iou=0.7, imgsz=768, verbose=False, retina_masks=True)[0]
dets, ov = [], np.asarray(crop).astype(float)
pal = [(15, 139, 141), (212, 138, 30), (106, 85, 194), (196, 71, 58), (63, 143, 74), (31, 58, 95)]
for k, (b, c, cl) in enumerate(zip(r.boxes.xyxy.numpy(), r.boxes.conf.numpy(), r.boxes.cls.numpy())):
    dets.append({'box': [round(float(v), 1) for v in b], 'conf': round(float(c), 2), 'cls': r.names[int(cl)]})
    mk = r.masks.data[k].numpy() > 0.5
    ov[mk] = ov[mk] * 0.45 + np.array(pal[k % len(pal)]) * 0.55
J['yolo_seg'] = dets
save(Image.fromarray(ov.astype(np.uint8)), 'road-masks.jpg')
import onnxruntime as ort  # noqa: E402
sess = ort.InferenceSession(str(W / 'depth_anything_v2_vits.onnx'))
z = np.asarray(crop.resize((518, 518), Image.BICUBIC)).astype(np.float32) / 255
z = ((z - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
dep = sess.run(None, {sess.get_inputs()[0].name: z})[0].squeeze()
dep = np.asarray(Image.fromarray(dep.astype(np.float32)).resize(crop.size, Image.BICUBIC))
dn = (dep - dep.min()) / (dep.max() - dep.min())
save(heat(dn * 0.999), 'road-depth.jpg')

# ---------------------------------------------------------------- 5. RT-DETR: all 300 queries vs. the confident ones, no NMS
det = RTDETR(str(W / 'rtdetr-l.pt'))
r = det.predict(cnp, conf=0.0, imgsz=640, max_det=300, verbose=False)[0]
q = [{'box': [round(float(v), 1) for v in b], 'conf': round(float(c), 3), 'cls': r.names[int(cl)]}
     for b, c, cl in zip(r.boxes.xyxy.numpy(), r.boxes.conf.numpy(), r.boxes.cls.numpy())]
q.sort(key=lambda t: -t['conf'])
conf = np.array([t['conf'] for t in q])
J['rtdetr'] = {'n': len(q), 'above_0.5': int((conf >= 0.5).sum()), 'between_0.1_0.5': int(((conf >= 0.1) & (conf < 0.5)).sum()),
               'below_0.1': int((conf < 0.1).sum()), 'queries': q}


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


hi = [t for t in q if t['conf'] >= 0.5]
J['rtdetr']['max_iou_among_confident'] = round(max([iou(a['box'], b['box']) for i, a in enumerate(hi) for b in hi[i + 1:]] or [0]), 3)
J['crop_size'] = list(crop.size)
(HERE / 'real_images.json').write_text(json.dumps(J, indent=1))
print(json.dumps({k: v for k, v in J.items() if k not in ('rtdetr', 'yolo_seg')}, indent=1))
print('rtdetr', {k: v for k, v in J['rtdetr'].items() if k != 'queries'}, J['rtdetr']['queries'][:8])
print('yolo_seg', J['yolo_seg'])
