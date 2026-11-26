"""Image-processing operators of Chapter 18 on real road images (Udacity test images, MIT licence, see ../sources).

Writes the image tiles used by the figures to book/img/classic-cv/ and prints every number quoted in the text.
Run: python3 -I book/tools/restructure/classic-cv/ext/experiments/ops.py   (needs opencv-python-headless, numpy)
"""
import sys
from pathlib import Path
import numpy as np
import cv2

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'sources'
OUT = HERE.parents[4] / 'img' / 'classic-cv'
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)


def load(name):
    return cv2.imread(str(SRC / name), cv2.IMREAD_COLOR)


def gray(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)


def save(name, im, q=88):
    p = OUT / name
    if name.endswith('.jpg'):
        cv2.imwrite(str(p), im, [cv2.IMWRITE_JPEG_QUALITY, q])
    else:
        cv2.imwrite(str(p), im, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    return p.stat().st_size


def psnr(a, b):
    return 10 * np.log10(255.0 ** 2 / np.mean((a.astype(float) - b.astype(float)) ** 2))


sizes = {}
# ---------------------------------------------------------------- 18.3 noise filters (crop of straight_lines1)
g = gray(load('udacity_p1_solidWhiteCurve.jpg'))
clean = g[400:520, 200:440].copy()                        # left dashed marking on asphalt, 240x120
noisy = clean.astype(float) + rng.normal(0, 12, clean.shape)
imp = rng.random(clean.shape)
noisy[imp < 0.01] = 255; noisy[(imp >= 0.01) & (imp < 0.02)] = 0     # 2 % impulses: hot and dead pixels
noisy = np.clip(noisy, 0, 255).astype(np.uint8)
gau = cv2.GaussianBlur(noisy, (5, 5), 1.2)
med = cv2.medianBlur(noisy, 5)
bil = cv2.bilateralFilter(noisy, 9, 40, 3)
print('18.3 crop 240x120, noise sigma 12 + 2% impulses')
for n, im in (('noisy', noisy), ('gaussian5', gau), ('median5', med), ('bilateral9', bil)):
    hot = int(np.sum(np.abs(im.astype(int) - clean.astype(int)) > 60))
    # edge width: 10-90 % rise across the marking's left edge, mean over rows of the column profile
    print(f'  {n:11s} PSNR {psnr(im, clean):5.1f} dB, pixels off by >60: {hot}')
for n, im in (('clean', clean), ('noisy', noisy), ('gau', gau), ('med', med), ('bil', bil)):
    sizes['nf-' + n] = save(f'f-18-nf-{n}.png', cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))

# edge sharpness after each filter, measured on a clean synthetic step + same noise (averaged profile)
step = np.full((200, 200), 60.0); step[:, 100:] = 200.0
sn = step + rng.normal(0, 12, step.shape); m = rng.random(step.shape)
sn[m < 0.01] = 255; sn[(m >= 0.01) & (m < 0.02)] = 0; sn = np.clip(sn, 0, 255).astype(np.uint8)
def width(im):
    p = im[20:180, 80:120].astype(float).mean(0); lo, hi = p[:5].mean(), p[-5:].mean()
    a = lo + 0.1 * (hi - lo); b = lo + 0.9 * (hi - lo)
    xs = np.arange(len(p)); return np.interp(b, p, xs) - np.interp(a, p, xs)
print('  10-90%% edge width (px) on a noisy step: gaussian %.1f, median %.1f, bilateral %.1f' % (
    width(cv2.GaussianBlur(sn, (5, 5), 1.2)), width(cv2.medianBlur(sn, 5)), width(cv2.bilateralFilter(sn, 9, 40, 3))))

# ---------------------------------------------------------------- 18.4 Canny steps (solidWhiteCurve)
g = gray(load('udacity_p1_solidWhiteCurve.jpg'))[300:540, 240:720]          # 480x240 lower road area
sm = cv2.GaussianBlur(g, (5, 5), 1.4)
gx = cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(sm, cv2.CV_32F, 0, 1, ksize=3)
mag = np.hypot(gx, gy); ang = (np.rad2deg(np.arctan2(gy, gx)) + 180) % 180
# non-maximum suppression along the quantised gradient direction
nms = np.zeros_like(mag); H, W = mag.shape
q = ((ang + 22.5) // 45).astype(int) % 4                 # 0: horizontal gradient, 1: 45, 2: vertical, 3: 135
off = {0: (0, 1), 1: (1, 1), 2: (1, 0), 3: (1, -1)}
for k, (dy, dx) in off.items():
    a = np.roll(np.roll(mag, dy, 0), dx, 1); b = np.roll(np.roll(mag, -dy, 0), -dx, 1)
    sel = (q == k) & (mag >= a) & (mag >= b)
    nms[sel] = mag[sel]
nms[0, :] = nms[-1, :] = nms[:, 0] = nms[:, -1] = 0
lo, hi = 50, 150                                           # thresholds on the Sobel magnitude (L2)
can = cv2.Canny(g if False else sm, lo, hi, L2gradient=True)
print('18.4 Canny crop 480x240: |grad| p50 %.0f p99 %.0f max %.0f' % tuple(np.percentile(mag, [50, 99, 100])))
print('  NMS survivors >0: %d, >= low %d: %d, >= high %d: %d, final after hysteresis: %d' % (
    int((nms > 0).sum()), lo, int((nms >= lo).sum()), hi, int((nms >= hi).sum()), int((can > 0).sum())))
# a too-low and a too-high pair for the text
for l2, h2 in ((20, 60), (100, 300)):
    print(f'  thresholds {l2}/{h2}: {int((cv2.Canny(sm, l2, h2, L2gradient=True) > 0).sum())} edge pixels')
sizes['cn-in'] = save('f-18-cn-in.jpg', g)
sizes['cn-mag'] = save('f-18-cn-mag.jpg', np.clip(mag / np.percentile(mag, 99.5) * 255, 0, 255).astype(np.uint8))
nmsv = np.where(nms >= lo, 255, np.where(nms > 0, 70, 0)).astype(np.uint8)
sizes['cn-nms'] = save('f-18-cn-nms.png', nmsv)
cls = np.zeros_like(g); cls[nms >= lo] = 110; cls[nms >= hi] = 255
sizes['cn-dt'] = save('f-18-cn-dt.png', cls)
sizes['cn-out'] = save('f-18-cn-out.png', can)

# ---------------------------------------------------------------- 18.5 thresholds (test5, tree shadows)
g = gray(load('udacity_adv_test5.jpg'))[400:720, :]                         # road half, 1280x320
hist = np.bincount(g.ravel(), minlength=256)
T, otsu = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
p = hist / hist.sum(); w0 = np.cumsum(p); mu = np.cumsum(p * np.arange(256)); muT = mu[-1]
sb = np.where((w0 > 0) & (w0 < 1), (muT * w0 - mu) ** 2 / np.maximum(w0 * (1 - w0), 1e-12), 0)
ada = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 51, -25)
print('18.5 test5 road half: Otsu T = %d (argmax sigma_b^2 = %d), share above T %.0f %%, adaptive 51x51 C=-25: %.1f %% above' % (
    T, int(np.argmax(sb)), 100 * (otsu > 0).mean(), 100 * (ada > 0).mean()))
dark = g[g < T]; light = g[g >= T]
print('  class means %.0f / %.0f' % (dark.mean(), light.mean()))
np.save(HERE / 'hist_test5.npy', np.stack([hist, sb]))
half = lambda im: cv2.resize(im, (640, 160), interpolation=cv2.INTER_AREA)
sizes['th-in'] = save('f-18-th-in.jpg', half(g))
sizes['th-otsu'] = save('f-18-th-otsu.png', half(otsu))
sizes['th-ada'] = save('f-18-th-ada.png', half(ada))

# ---------------------------------------------------------------- 18.6/18.7 bird's-eye view, top-hat, components
im = load('udacity_adv_straight_lines1.jpg'); g = gray(im)
src = np.float32([[585, 455], [698, 455], [1110, 720], [205, 720]])
dst = np.float32([[80, 0], [240, 0], [240, 480], [80, 480]])
Hm = cv2.getPerspectiveTransform(src, dst)
bev = cv2.warpPerspective(g, Hm, (320, 480), flags=cv2.INTER_LINEAR)
# marking width in BEV px: measure on the left solid line
row = bev[400].astype(int); print('18.6 BEV row 400 left line region:', row[60:100].tolist())
se = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
th = cv2.morphologyEx(bev, cv2.MORPH_TOPHAT, se)
Tt, bw = cv2.threshold(th, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
bw = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
n, lab, st, cen = cv2.connectedComponentsWithStats(bw, connectivity=8)
keep = []
for i in range(1, n):
    x, y, w, h, a = st[i]
    if a >= 60 and h >= 2.5 * w:
        keep.append(i)
print('  top-hat 25x1, Otsu on top-hat T=%d; components (8-conn) %d, kept (area>=60, h>=2.5w) %d' % (Tt, n - 1, len(keep)))
for i in keep:
    x, y, w, h, a = st[i]; print(f'    comp {i}: x={x} y={y} w={w} h={h} area={a} centroid=({cen[i][0]:.0f},{cen[i][1]:.0f})')
pal = [(31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40), (148, 103, 189), (140, 86, 75), (227, 119, 194), (23, 190, 207), (188, 189, 34)]
col = np.full((*bw.shape, 3), 250, np.uint8)
col[bw > 0] = (200, 200, 200)
for k, i in enumerate(keep):
    col[lab == i] = pal[k % len(pal)][::-1]
plain = cv2.morphologyEx(bev, cv2.MORPH_OPEN, se)
sizes['bv-in'] = save('f-18-bv-in.jpg', bev)
sizes['bv-open'] = save('f-18-bv-open.jpg', plain)
sizes['bv-th'] = save('f-18-bv-th.jpg', cv2.normalize(th, None, 0, 255, cv2.NORM_MINMAX))
sizes['bv-bw'] = save('f-18-bv-bw.png', bw)
sizes['bv-cc'] = save('f-18-bv-cc.png', col)
# what a global threshold on the BEV does
Tg, bwg = cv2.threshold(bev, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
print('  global Otsu directly on BEV: T=%d, %.1f %% of pixels white (top-hat path: %.1f %%)' % (Tg, 100 * (bwg > 0).mean(), 100 * (bw > 0).mean()))

# ---------------------------------------------------------------- 18.8 night: simulated low light + contrast
im = load('udacity_adv_test6.jpg'); g = gray(im)[300:720, 320:1280]                # 960x420
lin = (g / 255.0) ** 2.2
full_well = 6000.0; read = 4.0; k = 1 / 40                                     # 40x less light
e = rng.poisson(lin * full_well * k) + rng.normal(0, read, g.shape)
dark = np.clip(((np.clip(e, 0, None) / full_well) ** (1 / 2.2)) * 255, 0, 255).astype(np.uint8)
gam = (255 * (dark / 255.0) ** 0.45).astype(np.uint8)
he = cv2.equalizeHist(dark)
cl = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(dark)
patch = (slice(330, 400), slice(380, 520))                                    # flat asphalt patch in the crop
print('18.8 night sim (1/40 light, full well 6000 e-, read 4 e-): mean dark %.1f' % dark.mean())
for n, x in (('dark', dark), ('gamma0.45', gam), ('globalHE', he), ('CLAHE2', cl)):
    pp = x[patch].astype(float)
    print(f'  {n:9s} mean {x.mean():5.1f}  flat-patch mean {pp.mean():5.1f} std {pp.std():4.1f}  used levels {len(np.unique(x))}')
def withhist(x):
    h = np.bincount(x.ravel(), minlength=256).astype(float); h = h / h.max()
    small = cv2.resize(x, (480, 210), interpolation=cv2.INTER_AREA)
    pane = np.full((50, 480), 255, np.uint8)
    for i in range(256):
        hh = int(round(46 * min(1, h[i] * 3)))
        x0 = int(i * 480 / 256); pane[49 - hh:49, x0:x0 + 2] = 90
    return np.vstack([small, np.full((4, 480), 255, np.uint8), pane])
for n, x in (('dark', dark), ('gam', gam), ('he', he), ('cl', cl)):
    sizes['nt-' + n] = save(f'f-18-nt-{n}.jpg', withhist(x), q=85)

# ---------------------------------------------------------------- 18.9 pyramids and aliasing
yy, xx = np.mgrid[0:512, 0:512] - 256.0                  # synthetic zone plate: frequency grows with radius
zp = (127.5 + 127.5 * np.cos(np.pi * (xx ** 2 + yy ** 2) / 1024)).astype(np.uint8)
up = lambda x: cv2.resize(x, (256, 256), interpolation=cv2.INTER_NEAREST)
sizes['py-zp'] = save('f-18-py-zp.png', cv2.resize(zp, (256, 256), interpolation=cv2.INTER_AREA))
sizes['py-dec'] = save('f-18-py-dec.png', up(zp[::4, ::4]))
sizes['py-pyr'] = save('f-18-py-pyr.png', up(cv2.pyrDown(cv2.pyrDown(zp))))
g = gray(load('udacity_adv_straight_lines1.jpg'))
l0 = g.astype(np.float32) - cv2.pyrUp(cv2.pyrDown(g)).astype(np.float32)
sizes['py-lap'] = save('f-18-py-lap.jpg', np.clip(128 + 3 * l0[420:720:2, 200:1100:2], 0, 255).astype(np.uint8))
lv = [g]
for i in range(4):
    lv.append(cv2.pyrDown(lv[-1]))
print('18.9 pyramid sizes', [x.shape[::-1] for x in lv], 'total/base = %.3f' % (sum(x.size for x in lv) / g.size))
# reconstruction check of a Laplacian pyramid in float
G = [g.astype(np.float32)]
for i in range(4): G.append(cv2.pyrDown(G[-1]))
L = [G[i] - cv2.pyrUp(G[i + 1], dstsize=G[i].shape[::-1]) for i in range(4)] + [G[4]]
r = L[4]
for i in range(3, -1, -1): r = cv2.pyrUp(r, dstsize=L[i].shape[::-1]) + L[i]
print('  Laplacian pyramid reconstruction max error %.2e' % np.abs(r - G[0]).max())
print('sizes KB:', {k: round(v / 1024) for k, v in sizes.items()}, 'total %d KB' % (sum(sizes.values()) / 1024))
