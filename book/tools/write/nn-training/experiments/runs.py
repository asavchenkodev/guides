#!/usr/bin/env python3
"""All training experiments quoted in the nn-training chapter.  python3 runs.py <group> [<group> ...]

groups: curves seeds leak domain imbalance calib transfer grads story
Results: results/<run>.json (histories) and results/<group>_summary.json (numbers quoted in the text).
CPU only; each group takes 1-10 minutes on 4 cores.
"""
import json, sys
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
import pedsim
from common import dataset, train, evaluate, Net, pr_curve, recall_at_precision, ece, auroc, RES

torch.set_num_threads(int(__import__('os').environ.get('THREADS', '2')))


def save(name, obj):
    (RES / f'{name}_summary.json').write_text(json.dumps(obj, indent=1))
    print(json.dumps(obj, indent=1))


def probs(logits):
    return torch.softmax(torch.as_tensor(logits), 1)[:, 1].numpy()


def g_curves():
    tr, va = dataset()
    out = {}
    runs = {
        'healthy':   dict(lr=2e-3, aug=dict(), wd=0.05),
        'lr_high':   dict(lr=0.5, opt='sgd', wd=0, schedule='const', model_kw=dict(bn=False)),
        'lr_low':    dict(lr=1e-5, wd=0.05),
        'overfit':   dict(lr=1e-3, wd=0.0, n_train=600, bs=32, model_kw=dict(width=32), epochs=100, schedule='const'),
        'overfit_fixed': dict(lr=1e-3, wd=0.05, n_train=600, bs=32, model_kw=dict(width=32, dropout=0.3), aug=dict(),
                              epochs=100, schedule='const'),
        'underfit':  dict(lr=2e-3, wd=0.05, model_kw=dict(width=2)),
        'shuffled':  dict(lr=2e-3, wd=0.0, n_train=2000, bs=32, epochs=100, model_kw=dict(width=32), shuffle_labels=True),
        'warmup':    dict(lr=2e-3, aug=dict(), wd=0.05, warmup=200),
    }
    only = __import__('os').environ.get('ONLY')
    if only:
        old = json.loads((RES / 'curves_summary.json').read_text()) if (RES / 'curves_summary.json').exists() else {}
        out.update(old); runs = {k: v for k, v in runs.items() if k in only.split(',')}
    for k, kw in runs.items():
        kw.setdefault('epochs', 20)
        _, h = train(k, tr, va, **kw)
        out[k] = dict(final_train_loss=h['train_loss'][-1], final_val_loss=h['val_loss'][-1],
                      best_val_loss=min(h['val_loss']), best_epoch=int(np.nanargmin(h['val_loss']) + 1),
                      final_val_acc=h['val_acc'][-1], final_train_acc=h['train_acc'][-1],
                      epochs_run=len(h['epoch']), seconds=h['seconds'])
    save('curves', out)


def g_diverge():
    """7 conv layers, no BN, He init, SGD + momentum: how fast does a too-high LR blow up, and what does clipping do?"""
    import math
    d = pedsim.make(40, 50, 0); X = torch.from_numpy(d['x']); Y = torch.from_numpy(d['y'])
    res = {}
    for lr in (0.2, 0.5):
        for clip in (None, 1.0):
            torch.manual_seed(0); m = Net(bn=False, depth_extra=4)
            for mod in m.modules():
                if isinstance(mod, (nn.Conv2d, nn.Linear)):
                    nn.init.kaiming_normal_(mod.weight, nonlinearity='relu'); nn.init.zeros_(mod.bias)
            o = torch.optim.SGD(m.parameters(), lr=lr, momentum=0.9); losses, gns = [], []
            g = torch.Generator().manual_seed(0)
            for step in range(150):
                i = torch.randint(0, len(X), (64,), generator=g); l = F.cross_entropy(m(X[i]), Y[i])
                o.zero_grad(); l.backward()
                gns.append(torch.nn.utils.clip_grad_norm_(m.parameters(), clip if clip else 1e30).item())
                o.step(); losses.append(l.item())
                if not math.isfinite(l.item()):
                    break
            fin = [v for v in losses if math.isfinite(v)]
            res[f'lr{lr}_clip{clip}'] = dict(steps=len(losses), first_nonfinite_step=len(losses) if not math.isfinite(losses[-1]) else None,
                                             max_loss=max(fin), last_loss=losses[-1] if math.isfinite(losses[-1]) else str(losses[-1]),
                                             max_grad_norm=max(v for v in gns if math.isfinite(v)), mean_last20=sum(fin[-20:]) / len(fin[-20:]),
                                             losses=[v if math.isfinite(v) else None for v in losses])
    save('diverge', res)


def g_seeds():
    tr, va = dataset()
    accs, aps = [], []
    for s in range(5):
        m, h = train(f'seed{s}', tr, va, lr=2e-3, aug=dict(), wd=0.05, seed=s, epochs=20, save_logits=True)
        p = probs(h['val_logits']); _, _, _, ap = pr_curve(p, va['y'])
        accs.append(h['val_acc'][-1]); aps.append(ap)
    # same seed twice: is training deterministic on CPU?
    _, h2 = train('seed0_again', tr, va, lr=2e-3, aug=dict(), wd=0.05, seed=0, epochs=20)
    save('seeds', dict(val_acc=accs, ap=aps, acc_mean=float(np.mean(accs)), acc_std=float(np.std(accs, ddof=1)),
                       ap_mean=float(np.mean(aps)), ap_std=float(np.std(aps, ddof=1)),
                       seed0_repeat_equal=h2['val_acc'][-1] == accs[0], seed0_repeat_acc=h2['val_acc'][-1]))


def g_leak():
    # 24 drives x 60 frames: split randomly by frame vs hold out whole drives
    d = pedsim.make(24, 60, 7, night_frac=0.3, burst=10)
    rng = np.random.default_rng(0)
    idx = rng.permutation(len(d['y'])); cut = int(0.75 * len(idx))
    tr_f, te_f = pedsim.subset(d, idx[:cut]), pedsim.subset(d, idx[cut:])
    tr_d = pedsim.subset(d, np.where(d['drive'] < 18)[0]); te_d = pedsim.subset(d, np.where(d['drive'] >= 18)[0])
    fresh = pedsim.make(60, 50, 4242, burst=10)     # the "field": drives never seen in any split
    Xf, Yf = torch.from_numpy(fresh['x']), torch.from_numpy(fresh['y'])
    res = {}
    for name, (a, b) in {'frame_split': (tr_f, te_f), 'drive_split': (tr_d, te_d)}.items():
        m, h = train('leak_' + name, a, b, lr=1e-3, wd=0.0, epochs=60, bs=32, model_kw=dict(width=32))
        res[name] = dict(test_acc=h['val_acc'][-1], field_acc=evaluate(m, Xf, Yf)[1], n_train=len(a['y']), n_test=len(b['y']))
    save('leak', res)


def g_domain():
    tr, va = dataset(night_frac=0.0)                       # day-only training data
    _, vn = dataset(seed=50, night_frac=1.0, n_train_drives=1)  # night validation drives
    Xd, Yd = torch.from_numpy(va['x']), torch.from_numpy(va['y'])
    Xn, Yn = torch.from_numpy(vn['x']), torch.from_numpy(vn['y'])
    res = {}
    for name, aug in {'day_noaug': None, 'day_photometric': dict(geometric=True, photometric=True),
                      'day_geometric_only': dict(geometric=True, photometric=False)}.items():
        m, h = train('domain_' + name, tr, va, lr=2e-3, wd=0.05, aug=aug, epochs=20)
        _, ad, ld = evaluate(m, Xd, Yd); _, an, ln = evaluate(m, Xn, Yn)
        pd_, pn = probs(ld), probs(ln)
        msp_d = np.maximum(pd_, 1 - pd_); msp_n = np.maximum(pn, 1 - pn)
        en_d = -torch.logsumexp(ld, 1).numpy(); en_n = -torch.logsumexp(ln, 1).numpy()
        # Mahalanobis distance on penultimate features (one Gaussian fitted on day training features)
        m.eval()
        with torch.no_grad():
            ftr = torch.cat([m.features(torch.from_numpy(tr['x'][i:i + 1000])) for i in range(0, 4000, 1000)]).numpy()
            fd = m.features(Xd).numpy(); fn = m.features(Xn).numpy()
        mu = ftr.mean(0); cov = np.cov(ftr.T) + 1e-3 * np.eye(ftr.shape[1]); P = np.linalg.inv(cov)
        md = lambda f: np.einsum('ij,jk,ik->i', f - mu, P, f - mu)
        res[name] = dict(day_acc=ad, night_acc=an,
                         day_ap=pr_curve(pd_, va['y'])[3], night_ap=pr_curve(pn, vn['y'])[3],
                         ood_auroc_msp=auroc(1 - msp_n, 1 - msp_d), ood_auroc_energy=auroc(en_n, en_d),
                         ood_auroc_mahalanobis=auroc(md(fn), md(fd)),
                         mean_conf_day=float(msp_d.mean()), mean_conf_night=float(msp_n.mean()))
    # input drift: population stability index of mean crop brightness, day reference vs day / night
    def psi(ref, cur, bins=10):
        edges = np.quantile(ref, np.linspace(0, 1, bins + 1)); edges[0], edges[-1] = -np.inf, np.inf
        r = np.histogram(ref, edges)[0] / len(ref); c = np.histogram(cur, edges)[0] / len(cur)
        r, c = np.clip(r, 1e-4, None), np.clip(c, 1e-4, None)
        return float(np.sum((c - r) * np.log(c / r)))
    bt, bd, bn = tr['x'].mean((1, 2, 3)), va['x'].mean((1, 2, 3)), vn['x'].mean((1, 2, 3))
    mix = np.concatenate([bd[:2700], bn[:300]])
    res['psi_brightness'] = dict(day_vs_day=psi(bt, bd), day_vs_night=psi(bt, bn), day_vs_10pct_night=psi(bt, mix))
    save('domain', res)


def g_imbalance():
    tr, va = dataset(pos_frac=0.03)
    P = va['y'].sum(); res = dict(val_pos=int(P), val_n=int(len(va['y'])))
    for name, kw in {'ce': {}, 'weighted_ce': dict(class_weight=[1.0, 10.0]), 'focal': dict(loss='focal'),
                     'balanced_ce_eval': {}}.items():
        if name == 'balanced_ce_eval':
            continue
        m, h = train('imb_' + name, tr, va, lr=2e-3, wd=0.05, aug=dict(), epochs=20, save_logits=True, **kw)
        p = probs(h['val_logits']); y = va['y']
        pred = p > 0.5
        tp = int((pred & (y == 1)).sum()); fp = int((pred & (y == 0)).sum())
        res[name] = dict(acc=h['val_acc'][-1], ap=pr_curve(p, y)[3], recall_at_0_5=tp / P,
                         precision_at_0_5=tp / max(tp + fp, 1), recall_at_p90=recall_at_precision(p, y, 0.9),
                         mean_score_pos=float(p[y == 1].mean()), mean_score_neg=float(p[y == 0].mean()))
    res['all_negative_baseline_acc'] = float(1 - P / len(va['y']))
    save('imbalance', res)


def g_calib():
    tr, va = dataset()
    out = {}
    for name, kw in {'overfit': dict(lr=1e-3, wd=0.0, n_train=600, bs=32, model_kw=dict(width=32), epochs=100,
                                     schedule='const'),
                     'healthy': dict(lr=2e-3, aug=dict(), wd=0.05, epochs=20)}.items():
        m, h = train('calib_' + name, tr, va, save_logits=True, **kw)
        L = torch.tensor(h['val_logits']); y = torch.from_numpy(va['y'])
        # temperature fitted on the first half of val, evaluated on the second half
        half = len(y) // 2
        T = torch.ones(1, requires_grad=True)
        o = torch.optim.LBFGS([T], lr=0.1, max_iter=200)
        def closure():
            o.zero_grad(); l = F.cross_entropy(L[:half] / T, y[:half]); l.backward(); return l
        o.step(closure)
        Tv = float(T.item())
        def stats(t):
            pr = torch.softmax(L[half:] / t, 1); conf, pred = pr.max(1)
            corr = (pred == y[half:]).numpy().astype(float)
            e, rows = ece(conf.numpy(), corr)
            return dict(ece=e, nll=F.cross_entropy(L[half:] / t, y[half:]).item(), acc=float(corr.mean()),
                        mean_conf=float(conf.mean()), rows=rows)
        out[name] = dict(T=Tv, before=stats(1.0), after=stats(Tv))
        if name == 'overfit':  # logits for the interactive reliability diagram (second half of val, 1500 crops)
            sel = np.arange(half, len(y))[::1]
            (RES / 'calib_logits.json').write_text(json.dumps(
                dict(l0=[round(float(v), 3) for v in L[sel, 0]], l1=[round(float(v), 3) for v in L[sel, 1]],
                     y=[int(v) for v in y[sel]], T=Tv)))
    save('calib', out)


def g_transfer():
    src_tr, src_va = dataset(night_frac=0.0)                    # big day dataset
    small, _ = dataset(seed=70, night_frac=1.0, n_train_drives=12, n_val_drives=1, frames=25)  # 300 night crops
    _, vn = dataset(seed=80, night_frac=1.0, n_train_drives=1)
    Xn, Yn = torch.from_numpy(vn['x']), torch.from_numpy(vn['y'])
    pre, _ = train('tl_pretrain', src_tr, src_va, lr=2e-3, wd=0.05, aug=dict(photometric=False), epochs=15)
    state = {k: v.clone() for k, v in pre.state_dict().items()}
    res = dict(n_small=int(len(small['y'])), pretrained_zero_shot_night_acc=evaluate(pre, Xn, Yn)[1])
    day300 = pedsim.subset(src_tr, np.arange(300))
    replay = {k: np.concatenate([small[k], day300[k]]) for k in small}
    for name, kw in {'scratch': {}, 'linear_probe': dict(init_state=state, freeze_backbone=True, lr=1e-2),
                     'finetune': dict(init_state=state, lr=3e-4),
                     'finetune_high_lr': dict(init_state=state, lr=1e-2),
                     'finetune_replay': dict(init_state=state, lr=1e-3, data=replay)}.items():
        kw.setdefault('lr', 2e-3)
        data = kw.pop('data', small)
        m, h = train('tl_' + name, data, vn, wd=0.05, aug=dict(photometric=False), epochs=40, bs=32, **kw)
        res[name] = dict(night_acc=h['val_acc'][-1], best_night_acc=max(h['val_acc']),
                         day_acc_after=evaluate(m, torch.from_numpy(src_va['x']), torch.from_numpy(src_va['y']))[1])
    save('transfer', res)


def g_grads():
    """per-layer gradient norm at initialisation for a 20-conv-layer stack: where does the signal die?"""
    tr, _ = dataset(n_train_drives=10, n_val_drives=1)
    x = torch.from_numpy(tr['x'][:256]); y = torch.from_numpy(tr['y'][:256])
    res = {}
    cfgs = {'sigmoid_plain': dict(bn=False, act=nn.Sigmoid, depth_extra=17),
            'relu_plain': dict(bn=False, act=nn.ReLU, depth_extra=17),
            'relu_bn': dict(bn=True, act=nn.ReLU, depth_extra=17),
            'relu_bn_residual': dict(bn=True, act=nn.ReLU, depth_extra=17, residual=True)}
    for name, kw in cfgs.items():
        torch.manual_seed(0); m = Net(width=16, **kw)
        if not kw['bn']:  # default PyTorch init (kaiming_uniform with a=sqrt(5)) shrinks plain stacks; keep it
            pass
        l = F.cross_entropy(m(x), y); l.backward()
        convs = [mod for mod in m.modules() if isinstance(mod, nn.Conv2d)]
        res[name] = [float(c.weight.grad.norm() / c.weight.norm()) for c in convs]
    save('grads', res)


def g_story():
    """v0 .. v3 of the pedestrian classifier: what each change does per slice."""
    va = pedsim.make(120, 50, 9000, night_frac=0.3, far_frac=0.4)
    tr_v0 = pedsim.make(200, 50, 100, night_frac=0.03, hard_frac=0.1)           # day-heavy, few hard negatives
    mined = pedsim.make(60, 50, 300, night_frac=1.0, hard_frac=0.1)            # data engine: night drives
    mined_hard = pedsim.make(60, 50, 400, night_frac=0.3, hard_frac=0.9, pos_frac=0.2)  # hard negatives
    cat = lambda *ds: {k: np.concatenate([d[k] for d in ds]) for k in ds[0]}
    versions = {
        'v0': (tr_v0, dict(aug=None, epochs=15)),
        'v1_aug_short': (tr_v0, dict(aug=dict(), epochs=15)),       # augmentation with the v0 schedule
        'v1_aug': (tr_v0, dict(aug=dict(), epochs=30)),             # augmentation + 2x longer schedule
        'v2_night_data': (cat(tr_v0, mined), dict(aug=dict(), epochs=30)),
        'v3_hard_negatives': (cat(tr_v0, mined, mined_hard), dict(aug=dict(), epochs=30)),
    }
    y = va['y']; res = {}
    slices = {'all': np.ones_like(y, bool), 'day': va['night'] == 0, 'night': va['night'] == 1,
              'near': va['far'] == 0, 'far': va['far'] == 1, 'occluded': va['occluded'] == 1}
    for name, (tr, kw) in versions.items():
        m, h = train('story_' + name, tr, va, lr=2e-3, wd=0.05, save_logits=True, **kw)
        p = probs(h['val_logits']); r = {}
        # operating threshold fixed for the version: precision 0.95 on all of val
        prec, rec, s, ap = pr_curve(p, y)
        ok = np.where(prec >= 0.95)[0]; thr = float(s[ok[np.argmax(rec[ok])]]) if len(ok) else 1.0
        r['threshold'] = thr; r['ap'] = ap
        for sn, msk in slices.items():
            pos = msk & (y == 1)
            r['recall_' + sn] = float((p[pos] >= thr).mean()) if pos.any() else None
        neg = y == 0
        r['fpr_hard'] = float((p[neg & (va['hard'] == 1)] >= thr).mean())
        r['fpr_easy'] = float((p[neg & (va['hard'] == 0)] >= thr).mean())
        r['n_train'] = int(len(tr['y']))
        res[name] = r
    res['val_counts'] = {sn: int((msk & (y == 1)).sum()) for sn, msk in slices.items()}
    res['val_counts']['hard_neg'] = int(((y == 0) & (va['hard'] == 1)).sum())
    save('story', res)


if __name__ == '__main__':
    for g in sys.argv[1:]:
        globals()['g_' + g]()
