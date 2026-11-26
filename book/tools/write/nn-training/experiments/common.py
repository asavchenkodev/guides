"""Shared model, training loop and metrics for the nn-training chapter experiments (CPU, PyTorch).

Every run writes its per-epoch history to results/<name>.json so the figures and the numbers quoted in the
chapter can be regenerated: python3 runs.py <group>.
"""
import json, math, time
from pathlib import Path
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
import pedsim

RES = Path(__file__).resolve().parent / 'results'
RES.mkdir(exist_ok=True)


def dataset(seed=0, n_train_drives=200, n_val_drives=60, frames=50, **kw):
    """train / val split BY DRIVE (val drives are generated with a different seed, so they never share a drive)."""
    tr = pedsim.make(n_train_drives, frames, seed, **kw)
    va = pedsim.make(n_val_drives, frames, seed + 1000, **kw)
    return tr, va


class Net(nn.Module):
    """small CNN classifier: 3 conv stages + global average pooling + linear head (2 logits)."""

    def __init__(self, width=16, bn=True, dropout=0.0, depth_extra=0, act=nn.ReLU, residual=False):
        super().__init__()
        def block(ci, co):
            layers = [nn.Conv2d(ci, co, 3, padding=1, bias=not bn)]
            if bn:
                layers.append(nn.BatchNorm2d(co))
            layers.append(act())
            return nn.Sequential(*layers)
        w = width
        self.s1 = block(1, w); self.s2 = block(w, 2 * w); self.s3 = block(2 * w, 4 * w)
        self.extra = nn.ModuleList([block(4 * w, 4 * w) for _ in range(depth_extra)])
        self.residual = residual
        self.drop = nn.Dropout(dropout) if dropout else nn.Identity()
        self.head = nn.Linear(4 * w, 2)

    def features(self, x):
        x = F.max_pool2d(self.s1(x), 2)
        x = F.max_pool2d(self.s2(x), 2)
        x = self.s3(x)
        for b in self.extra:
            x = x + b(x) if self.residual else b(x)
        return x.mean((2, 3))

    def forward(self, x):
        return self.head(self.drop(self.features(x)))


def augment(x, g, photometric=True, geometric=True):
    """camera-style augmentation on a batch (N,1,32,32): flips/shifts, gain, gamma, noise."""
    n = x.shape[0]
    if geometric:
        flip = torch.rand(n, generator=g) < 0.5
        x = torch.where(flip[:, None, None, None], x.flip(3), x)
        dx, dy = torch.randint(-2, 3, (2,), generator=g).tolist()
        x = torch.roll(x, (dy, dx), (2, 3))
    if photometric:
        gain = torch.empty(n, 1, 1, 1).uniform_(0.25, 1.2, generator=g)
        gamma = torch.empty(n, 1, 1, 1).uniform_(0.7, 1.4, generator=g)
        sig = torch.empty(n, 1, 1, 1).uniform_(0.0, 0.06, generator=g)
        x = (x.clamp_min(1e-4) ** gamma) * gain + sig * torch.randn(x.shape, generator=g)
        x = x.clamp(0, 1)
    return x


def evaluate(model, X, Y, bs=1000):
    model.eval()
    with torch.no_grad():
        logits = torch.cat([model(X[i:i + bs]) for i in range(0, len(X), bs)])
    loss = F.cross_entropy(logits, Y).item()
    acc = (logits.argmax(1) == Y).float().mean().item()
    return loss, acc, logits


def train(name, tr, va, epochs=20, lr=1e-3, opt='adamw', wd=1e-4, bs=128, model_kw=None, aug=None, seed=0,
          schedule='cosine', warmup=0, n_train=None, shuffle_labels=False, clip=None, class_weight=None,
          loss='ce', focal_gamma=2.0, extra_eval=None, save_logits=False, init_state=None, freeze_backbone=False,
          log_every_step=False, momentum=0.9):
    torch.manual_seed(seed); np.random.seed(seed)
    g = torch.Generator().manual_seed(seed)
    Xtr = torch.from_numpy(tr['x']); Ytr = torch.from_numpy(tr['y'])
    if n_train:
        idx = torch.randperm(len(Xtr), generator=torch.Generator().manual_seed(1234))[:n_train]
        Xtr, Ytr = Xtr[idx], Ytr[idx]
    if shuffle_labels:
        Ytr = Ytr[torch.randperm(len(Ytr), generator=torch.Generator().manual_seed(99))]
    Xva = torch.from_numpy(va['x']); Yva = torch.from_numpy(va['y'])
    model = Net(**(model_kw or {}))
    if init_state is not None:
        model.load_state_dict(init_state)
    params = [p for n_, p in model.named_parameters() if not (freeze_backbone and not n_.startswith('head'))]
    if freeze_backbone:
        for n_, p in model.named_parameters():
            p.requires_grad = n_.startswith('head')
    if opt == 'sgd':
        o = torch.optim.SGD(params, lr=lr, momentum=momentum, weight_decay=wd)
    elif opt == 'adam':
        o = torch.optim.Adam(params, lr=lr, weight_decay=wd)
    else:
        o = torch.optim.AdamW(params, lr=lr, weight_decay=wd)
    steps_per_epoch = math.ceil(len(Xtr) / bs); total = epochs * steps_per_epoch

    def lr_at(step):
        if warmup and step < warmup:
            return (step + 1) / warmup
        if schedule == 'cosine':
            t = (step - warmup) / max(1, total - warmup)
            return 0.5 * (1 + math.cos(math.pi * t))
        return 1.0
    sched = torch.optim.lr_scheduler.LambdaLR(o, lr_at)
    cw = torch.tensor(class_weight, dtype=torch.float32) if class_weight else None
    hist = dict(name=name, epoch=[], train_loss=[], val_loss=[], val_acc=[], train_acc=[], grad_norm=[], lr=[],
                step_loss=[], extra=[])
    step = 0; t0 = time.time()
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(len(Xtr), generator=g)
        tl, ta, n, gn = 0.0, 0.0, 0, []
        for i in range(0, len(Xtr), bs):
            b = perm[i:i + bs]; x, y = Xtr[b], Ytr[b]
            if aug is not None:
                x = augment(x, g, **aug)
            out = model(x)
            if loss == 'focal':
                logp = F.log_softmax(out, 1).gather(1, y[:, None])[:, 0]
                l = (-(1 - logp.exp()) ** focal_gamma * logp)
                if cw is not None:
                    l = l * cw[y]
                l = l.mean()
            else:
                l = F.cross_entropy(out, y, weight=cw)
            o.zero_grad(set_to_none=True)
            l.backward()
            tot = torch.sqrt(sum((p.grad ** 2).sum() for p in model.parameters() if p.grad is not None)).item()
            if clip:
                torch.nn.utils.clip_grad_norm_(model.parameters(), clip)
            o.step(); sched.step(); step += 1
            lv = l.item()
            if log_every_step:
                hist['step_loss'].append(lv)
            if not math.isfinite(lv):
                tl = float('nan'); n = 1
                break
            tl += lv * len(b); ta += (out.argmax(1) == y).float().sum().item(); n += len(b); gn.append(tot)
        vl, vacc, logits = evaluate(model, Xva, Yva)
        hist['epoch'].append(ep + 1); hist['train_loss'].append(tl / n); hist['train_acc'].append(ta / max(n, 1))
        hist['val_loss'].append(vl); hist['val_acc'].append(vacc)
        hist['grad_norm'].append(float(np.median(gn)) if gn else float('nan'))
        hist['lr'].append(o.param_groups[0]['lr'])
        if extra_eval:
            hist['extra'].append({k: evaluate(model, *v)[1] for k, v in extra_eval.items()})
        if not math.isfinite(tl / n):
            break
    hist['seconds'] = time.time() - t0
    if save_logits:
        hist['val_logits'] = logits.tolist()
    (RES / f'{name}.json').write_text(json.dumps(hist))
    return model, hist


# ---------------- metrics

def pr_curve(scores, labels):
    """precision/recall at every threshold (descending scores) + AP (all-point interpolation)."""
    o = np.argsort(-scores); s, l = scores[o], labels[o]
    tp = np.cumsum(l); fp = np.cumsum(1 - l); P = l.sum()
    prec = tp / (tp + fp); rec = tp / P
    # all-point interpolated AP: precision envelope, integrate over recall steps
    env = np.maximum.accumulate(prec[::-1])[::-1]
    ap = float(np.sum(np.diff(np.concatenate([[0], rec])) * env))
    return prec, rec, s, ap


def recall_at_precision(scores, labels, p_min):
    prec, rec, s, _ = pr_curve(scores, labels)
    ok = prec >= p_min
    return float(rec[ok].max()) if ok.any() else 0.0


def ece(probs, correct, bins=10):
    edges = np.linspace(0, 1, bins + 1); e = 0.0; rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (probs > a) & (probs <= b)
        if m.any():
            conf, acc = probs[m].mean(), correct[m].mean()
            e += m.mean() * abs(conf - acc); rows.append((float(a), float(b), int(m.sum()), float(conf), float(acc)))
    return float(e), rows


def auroc(score_pos, score_neg):
    """probability that a random positive scores higher than a random negative (ties count half)"""
    s = np.concatenate([score_pos, score_neg]); r = s.argsort().argsort() + 1.0
    n1, n0 = len(score_pos), len(score_neg)
    return float((r[:n1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
