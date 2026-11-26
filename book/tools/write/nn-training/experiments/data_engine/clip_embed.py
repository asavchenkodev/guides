"""Embed dashcam frames with OpenCLIP ViT-B/32 (LAION-400M, epoch 32; weights from the open_clip GitHub release
v0.2-weights). Two views per frame: the standard 224 centre crop, and six overlapping square tiles (2 rows x 3)
covering the whole frame. Also embeds the 1200 frames of the comma2k19 example segment (centre crop only).
Usage: python3 -I clip_embed.py WEIGHTS.pt C10K_SMALL_DIR SEG_DIR OUT.npz"""
import sys, os, numpy as np, torch, open_clip
from PIL import Image
torch.set_num_threads(4)
W, C10K, SEG, OUT = sys.argv[1:5]
model, _, pre = open_clip.create_model_and_transforms('ViT-B-32-quickgelu', pretrained=W)
model.eval()

def tiles(im):
    w, h = im.size; s = h * 0.62; out = []
    for r in (0, 1):
        for c in (0, 1, 2):
            x = c * (w - s) / 2; y = r * (h - s)
            out.append(im.crop((int(x), int(y), int(x + s), int(y + s))))
    return out

@torch.no_grad()
def emb(ims):
    x = torch.stack([pre(i) for i in ims]); e = model.encode_image(x); return torch.nn.functional.normalize(e, dim=-1).numpy()

names = sorted(os.listdir(C10K)); G, T = [], []
for i in range(0, len(names), 32):
    ims = [Image.open(os.path.join(C10K, n)).convert('RGB') for n in names[i:i + 32]]
    G.append(emb(ims)); T.append(emb([t for im in ims for t in tiles(im)]).reshape(len(ims), 6, -1))
    if i % 640 == 0: print(i, flush=True)
segn = sorted(os.listdir(SEG)); S = []
for i in range(0, len(segn), 64):
    S.append(emb([Image.open(os.path.join(SEG, n)).convert('RGB') for n in segn[i:i + 64]]))
np.savez_compressed(OUT, names=np.array(names), glob=np.concatenate(G).astype(np.float16), tiles=np.concatenate(T).astype(np.float16),
                    seg=np.concatenate(S).astype(np.float16), segnames=np.array(segn))
print('done')
