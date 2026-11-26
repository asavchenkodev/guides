"""Scene-mining experiment for Sections 15.4-15.6 on 3000 comma10k frames (MIT) and the 1200-frame comma2k19
example segment (MIT), with OpenCLIP ViT-B/32 (LAION-400M) embeddings from clip_embed.py and reference labels
from yolo_reference.py. Prints the numbers quoted in the text, writes clip_search.json and two thumbnail
sheets into book/img/nn-training/.
Usage: python3 -I clip_search.py WEIGHTS.pt EMB.npz REF.json META.json SMALL_DIR SEG_DIR"""
import sys, json, math, numpy as np, torch, open_clip
from pathlib import Path
from PIL import Image, ImageDraw
W, EMB, REF, META, SMALL, SEG = sys.argv[1:7]
HERE = Path(__file__).resolve().parent
IMG = HERE.parents[4] / 'img' / 'nn-training'
IMG.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
model, _, pre = open_clip.create_model_and_transforms('ViT-B-32-quickgelu', pretrained=W); model.eval()
tok = open_clip.get_tokenizer('ViT-B-32-quickgelu')
E = np.load(EMB); names = [str(n) for n in E['names']]
G = E['glob'].astype(np.float32); T = E['tiles'].astype(np.float32); SG = E['seg'].astype(np.float32)
ref = json.load(open(REF)); meta = {m[0][:-4]: m[3] for m in json.load(open(META))}
key = [n[:-4] for n in names]
N = len(names)

def has(n, cls, conf, hmin):
    return [b for b in ref[n + '.png'] if b[0] == cls and b[1] >= conf and b[5] - b[3] >= hmin]
gt = {
    'ped': np.array([bool(has(k, 'person', 0.4, 30)) for k in key]),
    'truck': np.array([bool(has(k, 'truck', 0.4, 60)) for k in key]),
    'night': np.array([meta[k] < 35 for k in key]),
}
pedh = np.array([max([b[5] - b[3] for b in has(k, 'person', 0.4, 30)] or [0]) for k in key])

@torch.no_grad()
def text(q):
    e = model.encode_text(tok([q])); return torch.nn.functional.normalize(e, dim=-1).numpy()[0]

def ap(score, y):
    o = np.argsort(-score); h = y[o]; c = np.cumsum(h); P = c / np.arange(1, len(h) + 1)
    return float((P * h).sum() / max(1, h.sum()))

def pk(score, y, k):
    return float(y[np.argsort(-score)[:k]].mean())

def rk(score, y, k):
    return float(y[np.argsort(-score)[:k]].sum() / max(1, y.sum()))

Q = {
    'ped': ['a pedestrian', 'a person walking across the street', 'a dashcam photo of a pedestrian crossing the road', 'people'],
    'truck': ['a truck', 'a dashcam photo of a large truck on the road'],
    'night': ['a road at night', 'a dashcam photo taken at night'],
}
out = {'n': N, 'prevalence': {c: float(y.mean()) for c, y in gt.items()}, 'queries': []}
print('frames', N, {c: int(y.sum()) for c, y in gt.items()})
scores = {}
for c, qs in Q.items():
    for q in qs:
        t = text(q); sg = G @ t; st = (T @ t).max(1)
        r = dict(cls=c, q=q, ap_g=ap(sg, gt[c]), ap_t=ap(st, gt[c]), p24_g=pk(sg, gt[c], 24), p24_t=pk(st, gt[c], 24),
                 p100_g=pk(sg, gt[c], 100), p100_t=pk(st, gt[c], 100), r300_g=rk(sg, gt[c], 300), r300_t=rk(st, gt[c], 300))
        out['queries'].append(r); scores[q] = (sg, st)
        print(f"{c:5s} {q[:48]:48s} AP g {r['ap_g']:.2f} t {r['ap_t']:.2f} | P@24 g {r['p24_g']:.2f} t {r['p24_t']:.2f} | P@100 g {r['p100_g']:.2f} t {r['p100_t']:.2f} | R@300 g {r['r300_g']:.2f} t {r['r300_t']:.2f}")

# curves for the main pedestrian query
MQ = 'a person walking across the street'
sg, st = scores[MQ]; y = gt['ped']
ks = [k for k in range(10, 1001, 10)]
curves = {v: {'p': [pk(s, y, k) for k in ks], 'r': [rk(s, y, k) for k in ks]} for v, s in (('g', sg), ('t', st))}
out['curve'] = {'q': MQ, 'k': ks, **curves}
# small vs large pedestrians: recall in the top 300
for v, s in (('g', sg), ('t', st)):
    top = set(np.argsort(-s)[:300])
    for lab, m in (('small', (pedh >= 30) & (pedh < 60)), ('large', pedh >= 60)):
        idx = np.where(m)[0]; rr = np.mean([i in top for i in idx])
        out.setdefault('size', {})[f'{v}_{lab}'] = [float(rr), int(len(idx))]
print('recall@300 by pedestrian height', out['size'])

# recall estimate by sampling: verify the top 300, label a random 200 of the rest
rng = np.random.default_rng(3); o = np.argsort(-st); top, rest = o[:300], o[300:]
F = int(y[top].sum()); smp = rng.choice(rest, 200, replace=False); ps = y[smp].mean()
z = 1.96; n = 200; c = (ps + z * z / (2 * n)) / (1 + z * z / n); h = z * math.sqrt(ps * (1 - ps) / n + z * z / (4 * n * n)) / (1 + z * z / n)
est_rest = [len(rest) * (c - h), len(rest) * ps, len(rest) * (c + h)]
out['estimate'] = dict(found=F, sample_pos=int(y[smp].sum()), rest=len(rest), est_rest=est_rest,
                       recall_est=[F / (F + est_rest[2]), F / (F + est_rest[1]), F / (F + max(est_rest[0], 0))],
                       recall_true=F / int(y.sum()), pos_total=int(y.sum()))
print('estimate', out['estimate'])

# query by example: the frame with the largest pedestrian among the top tile hits
ex = int(max(o[:50], key=lambda i: pedh[i]))
im = Image.open(f'{SMALL}/{names[ex]}').convert('RGB'); sx = im.size[0] / 1164
b = max(has(key[ex], 'person', 0.4, 30), key=lambda b: b[5] - b[3])
pad = 0.6 * (b[5] - b[3]); crop = im.crop(tuple(int(v * sx) for v in (b[2] - pad, b[3] - pad * 0.4, b[4] + pad, b[5] + pad * 0.4)))
with torch.no_grad():
    ce = torch.nn.functional.normalize(model.encode_image(pre(crop)[None]), dim=-1).numpy()[0]
s_frame = G @ G[ex]; s_frame[ex] = -9; s_crop = (T @ ce).max(1); s_crop[ex] = -9
out['example'] = dict(name=names[ex], p24_frame=pk(s_frame, y, 24), p24_crop=pk(s_crop, y, 24),
                      ap_frame=ap(s_frame, y), ap_crop=ap(s_crop, y))
print('query by example', out['example'])

# thumbnail sheet: top 6 per view for the main query
def sheet(rows, path, tw=150):
    th = round(tw * 874 / 1164); pad = 4
    S = Image.new('RGB', (6 * tw + 5 * pad, len(rows) * th + (len(rows) - 1) * pad), 'white')
    for r, idxs in enumerate(rows):
        for c, i in enumerate(idxs):
            S.paste(Image.open(f'{SMALL}/{names[i]}').convert('RGB').resize((tw, th), Image.LANCZOS), (c * (tw + pad), r * (th + pad)))
    S.save(path, quality=84); return S.size
rows = [list(np.argsort(-sg)[:6]), list(np.argsort(-st)[:6])]
out['sheet'] = dict(size=sheet(rows, IMG / 'de-search-top.jpg', 150), hits=[[bool(y[i]) for i in r] for r in rows],
                    names=[[names[i] for i in r] for r in rows])

# near duplicates and k-center selection on the 60 s segment
cons = (SG[1:] * SG[:-1]).sum(1)
def dedup(th):
    keep = [0]
    for i in range(1, len(SG)):
        if (SG[keep] @ SG[i]).max() < th: keep.append(i)
    return keep
dd = {str(th): len(dedup(th)) for th in (0.98, 0.95, 0.92, 0.9, 0.85)}
def kcenter(k):
    sel = [0]; d = 1 - SG @ SG[0]
    while len(sel) < k:
        i = int(np.argmax(d)); sel.append(i); d = np.minimum(d, 1 - SG @ SG[i])
    return sel
def coverage(sel):
    return float((SG @ SG[sel].T).max(1).mean()), float((SG @ SG[sel].T).max(1).min())
K = 8; kc = kcenter(K); uni = list(np.linspace(0, len(SG) - 1, K).astype(int)); rnd = list(rng.choice(len(SG), K, replace=False))
out['seg'] = dict(n=len(SG), cons_median=float(np.median(cons)), cons_p5=float(np.percentile(cons, 5)), cons=[round(float(v), 4) for v in cons],
                  sim0=[round(float(v), 4) for v in SG @ SG[0]], dedup=dd, kcenter=sorted(int(i) for i in kc),
                  cov_kc=coverage(kc), cov_uni=coverage(uni), cov_rnd=coverage(rnd))
print('segment', {k: v for k, v in out['seg'].items() if k not in ('cons', 'sim0')})
segn = sorted(Path(SEG).iterdir())
tw = 120; th = round(tw * 3 / 4); Sh = Image.new('RGB', (K * tw + (K - 1) * 3, th), 'white')
for c, i in enumerate(sorted(kc)):
    im = Image.open(segn[i]).convert('RGB'); w, h = im.size; im = im.crop((0, 0, w, round(w * 3 / 4))) if h > w * 3 / 4 else im
    Sh.paste(im.resize((tw, th), Image.LANCZOS), (c * (tw + 3), 0))
Sh.save(IMG / 'de-dedup-kcenter.jpg', quality=84); out['seg']['sheet'] = Sh.size
# comma10k near-duplicates
sim = G @ G.T; np.fill_diagonal(sim, 0); out['c10k_pairs_095'] = int((np.triu(sim) > 0.95).sum())
print('comma10k pairs > 0.95', out['c10k_pairs_095'])
json.dump(out, open(HERE / 'clip_search.json', 'w'), indent=1)
