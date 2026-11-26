"""Numbers for deep-learning-vision 15.4 (Grad-CAM finds a shortcut) and 15.5 (FGSM/PGD on the same toy CNN).
Writes xai_adv.npz (images for figs.py) and prints the quoted numbers."""
import numpy as np
from toy_cnn import make_set, add_cue, train, acc, Net
rng = np.random.default_rng(7)
Xtr_c, ytr_c = make_set(3000, rng)                       # clean training set
Xtr_s, ytr_s = make_set(3000, rng, cue=True, cue_p=0.95)  # vertical bars carry a corner square 95 % of the time
Xte, yte = make_set(1000, rng)                           # clean test set
Xte_cue = Xte.copy()
for i in np.where(yte == 0)[0]:
    add_cue(Xte_cue[i])                                  # cue pasted onto horizontal bars
clean = train(Xtr_c, ytr_c, np.random.default_rng(1))
short = train(Xtr_s, ytr_s, np.random.default_rng(1))
print('== 15.4 shortcut')
print(f'train acc: clean model {acc(clean, Xtr_c, ytr_c):.3f}, shortcut model {acc(short, Xtr_s, ytr_s):.3f}')
print(f'clean test: clean model {acc(clean, Xte, yte):.3f}, shortcut model {acc(short, Xte, yte):.3f}')
print(f'test with cue on horizontal bars: clean model {acc(clean, Xte_cue, yte):.3f}, shortcut model {acc(short, Xte_cue, yte):.3f}')
h0 = yte == 0
for n, net in (('clean', clean), ('shortcut', short)):
    pr = net.prob(Xte_cue).argmax(1); pc = net.prob(Xte).argmax(1)
    print(f'{n}: horizontal+cue called vertical {np.mean(pr[h0] == 1):.3f}; clean vertical called vertical {np.mean(pc[~h0] == 1):.3f}; clean horizontal called horizontal {np.mean(pc[h0] == 0):.3f}')
# CAM energy in the cue corner for vertical-bar test images that carry the cue
vi = np.where(yte == 1)[0][:200]
def corner_share(net, X):
    sh = []
    for i in vi:
        x = X[i].copy(); add_cue(x)
        m = net.cam(x, 1)
        sh.append(m[22:28, 22:28].sum() / (m.sum() + 1e-9))   # cam cells whose 5x5 window covers the square
    return float(np.median(sh))
print(f'median share of CAM mass in the corner (vertical bar + cue): clean {corner_share(clean, Xte):.2f}, shortcut {corner_share(short, Xte):.2f}')
print('corner area share of map: %.3f' % (36 / 28 ** 2))
# pick an example for the figure: vertical bar with cue
i = vi[3]; x = Xte[i].copy(); add_cue(x)
j = np.where(yte == 0)[0][5]
xs = {'v_cue': x, 'h_cue': Xte_cue[j]}
cams = {f'{k}_{n}': net.cam(v, 1) for k, v in xs.items() for n, net in (('clean', clean), ('short', short))}
probs = {f'{k}_{n}': float(net.prob(v[None])[0, 1]) for k, v in xs.items() for n, net in (('clean', clean), ('short', short))}
print('P(vertical) for figure examples:', {k: round(v, 3) for k, v in probs.items()})

print('== 15.5 adversarial (clean model, clean test set)')
correct = clean.prob(Xte).argmax(1) == yte
Xc, yc = Xte[correct], yte[correct]
g = np.sign(clean.input_grad(Xc, yc))
def fgsm_acc(net, X, y, eps, sign):
    return float((net.prob(np.clip(X + eps * sign, 0, 1)).argmax(1) == y).mean())
rs = np.sign(rng.normal(size=Xc.shape)).astype(np.float32)
for e255 in (2, 4, 8, 16, 32):
    e = e255 / 255
    print(f'eps {e255}/255: FGSM acc {fgsm_acc(clean, Xc, yc, e, g):.3f}, random-sign acc {fgsm_acc(clean, Xc, yc, e, rs):.3f}')
def pgd(net, X, y, eps, steps=10):
    a = eps / 4; xa = X.copy()
    for _ in range(steps):
        xa = xa + a * np.sign(net.input_grad(xa, y))
        xa = np.clip(np.minimum(np.maximum(xa, X - eps), X + eps), 0, 1)
    return xa
for e255 in (4, 8):
    print(f'PGD-10 eps {e255}/255 acc {float((clean.prob(pgd(clean, Xc, yc, e255/255)).argmax(1) == yc).mean()):.3f}')
# minimal FGSM eps per image (grid in 1/255 steps)
P0 = clean.prob(Xc)
mins = []
for k in range(len(yc)):
    for e255 in range(1, 65):
        if clean.prob(np.clip(Xc[k:k+1] + e255 / 255 * g[k:k+1], 0, 1)).argmax(1)[0] != yc[k]:
            mins.append(e255); break
    else:
        mins.append(99)
print(f'median minimal FGSM eps: {np.median(mins):.0f}/255, share flipped by <=8/255: {np.mean(np.array(mins)<=8):.2f}')
# adversarial training
adv = train(Xtr_c, ytr_c, np.random.default_rng(1), adv_eps=8 / 255)
ga = np.sign(adv.input_grad(Xc, yc))
print(f'adv-trained: clean test {acc(adv, Xte, yte):.3f}; FGSM 8/255 {fgsm_acc(adv, Xc, yc, 8/255, ga):.3f}; PGD-10 8/255 {float((adv.prob(pgd(adv, Xc, yc, 8/255)).argmax(1) == yc).mean()):.3f}')
# figure example: one image, FGSM at the smallest flipping eps
k = int(np.argsort(mins)[len(mins) // 2]); e = 8 / 255
xa = np.clip(Xc[k] + e * g[k], 0, 1)
print(f'figure example: class {yc[k]}, eps 8/255 (min flip {mins[k]}/255), P(true) clean {P0[k, yc[k]]:.3f} -> adv {clean.prob(xa[None])[0, yc[k]]:.3f}')
# linear-model argument
d = 32 * 32
print('linear argument: eps*||w||_1 with ||w||_1 = d*mean|w|: for d=1024 and d=3*1920*1080 the gain ratio is %.0f' % (3 * 1920 * 1080 / d))
np.savez('xai_adv.npz', **{f'x_{k}': v for k, v in xs.items()}, **{f'cam_{k}': v for k, v in cams.items()},
         adv_x=Xc[k], adv_xa=xa, adv_d=xa - Xc[k], adv_eps=8, adv_y=yc[k],
         adv_p0=P0[k, yc[k]], adv_p1=clean.prob(xa[None])[0, yc[k]], **{f'p_{k}': v for k, v in probs.items()})
