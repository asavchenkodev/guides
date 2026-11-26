"""SVG figures for classic-cv Chapter 18 (image processing fundamentals) and Section 13.4 (uncertainty).
Image tiles come from experiments/ops.py (written to book/img/classic-cv/f-18-*.png|jpg)."""
import sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'write'))
from svglib import Svg, C  # noqa: E402

FIGS = {}
IMG = '../img/classic-cv/'


def fig(name):
    def deco(fn):
        FIGS[name] = fn(); return fn
    return deco


def image(s, x, y, w, h, f, label=None, sub=None, ly=None):
    s.raw(f'<image href="{IMG}{f}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"/>')
    s.rect(x, y, w, h, fill='none', stroke=C['line'], sw=0.6, rx=0)
    if label:
        s.text(x + w / 2, (ly if ly is not None else y + h + 9), label, size=6.4, weight=600)
    if sub:
        s.text(x + w / 2, (ly if ly is not None else y + h + 9) + 8, sub, size=5.9, fill=C['muted'])


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.raw(f'<g id="{gid}"></g>'); return s.render()


def grid(s, x0, y0, M, cell, title=None, colors=None, labels=None, tsize=6.4):
    H, W = M.shape
    for r in range(H):
        for c in range(W):
            v = M[r, c]
            fill = (colors(v) if colors else (C['navy_bg'] if not v else C['teal']))
            s.rect(x0 + c * cell, y0 + r * cell, cell, cell, fill=fill, stroke='#ffffff', sw=0.6, rx=0)
            if labels is not None and labels[r, c]:
                s.text(x0 + c * cell + cell / 2, y0 + r * cell + cell * 0.68, str(labels[r, c]), size=cell * 0.55, fill='#ffffff', weight=600)
    if title:
        s.text(x0 + W * cell / 2, y0 + H * cell + 10, title, size=tsize, weight=600)


def kgrid(s, x0, y0, K, cell=17, fmt=str, title=None, sub=None, hi=None):
    H, W = len(K), len(K[0])
    for r in range(H):
        for c in range(W):
            v = K[r][c]
            fill = C['teal_bg'] if v > 0 else (C['red_bg'] if v < 0 else C['grey_bg'])
            if hi and (r, c) == hi:
                fill = C['amber_bg']
            s.rect(x0 + c * cell, y0 + r * cell, cell, cell, fill=fill, stroke=C['line'], sw=0.6, rx=0)
            s.text(x0 + c * cell + cell / 2, y0 + r * cell + cell * 0.64, fmt(v), size=6.2, mono=True)
    if title:
        s.text(x0 + W * cell / 2, y0 - 6, title, size=6.6, weight=600)
    if sub:
        s.text(x0 + W * cell / 2, y0 + H * cell + 9, sub, size=5.9, fill=C['muted'])


@fig('kernels')
def _():
    s = Svg(600, 196, 'f181', 'Four convolution kernels: 3 by 3 box, 5 by 5 binomial Gaussian built as a column times a row, '
            'Sobel x as a smoothing column times a derivative row, and the 3 by 3 Laplacian')
    kgrid(s, 18, 40, [[1] * 3] * 3, cell=19, title='Box 3×3', sub='× 1/9 · average')
    b = [1, 4, 6, 4, 1]
    kgrid(s, 120, 30, [[b[r] * b[c] for c in range(5)] for r in range(5)], cell=17, title='Gaussian 5×5 (binomial)', sub='× 1/256 · sum is a shift')
    kgrid(s, 235, 30, [[v] for v in b], cell=17, sub='× 1/16')
    s.text(262, 74, '×', size=9)
    kgrid(s, 272, 64, [b], cell=17, sub='× 1/16')
    s.text(318, 112, 'column × row: 10 multiplies instead of 25', size=5.9, fill=C['muted'])
    kgrid(s, 380, 40, [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], cell=19, title='Sobel x', sub='= [1 2 1]ᵀ × [−1 0 1]')
    kgrid(s, 495, 40, [[0, 1, 0], [1, -4, 1], [0, 1, 0]], cell=19, title='Laplacian', sub='sum 0 · second derivative')
    # how one output pixel is made
    y = 150
    s.text(18, y, 'One output pixel:', size=6.6, weight=600, anchor='start')
    s.text(18, y + 12, 'out(x, y) = Σᵢ Σⱼ k(i, j) · in(x − i, y − j)   — slide the kernel, multiply, add, write one pixel.', size=6.4, anchor='start', mono=False)
    s.text(18, y + 24, 'Kernel sums to 1: brightness kept (smoothing). Sums to 0: flat areas give 0 (derivatives, edges). Teal positive, red negative.', size=6.0, anchor='start', fill=C['muted'])
    s.text(18, y + 36, 'A k×k kernel needs k−1 buffered image lines in a streaming pipeline; a separable one needs k + k multiplies per pixel instead of k².', size=6.0, anchor='start', fill=C['muted'])
    return s.render()


FIGS['scale'] = dyn(600, 220, 'f182', 'Intensity profile across a double lane marking with noise, smoothed at the chosen scale, '
                    'and the derivative used for edge detection', 'sc-dyn')
FIGS['tri'] = dyn(600, 200, 'f132', 'Triangulated positions of a point under pixel noise with the first-order 2-sigma ellipse, '
                  'and depth error versus depth on log-log axes', 'tu-dyn')


@fig('nfilters')
def _():
    s = Svg(600, 352, 'f183', 'A lane marking crop with Gaussian noise and 2 percent impulse pixels, and the results of a '
            'Gaussian, a median and a bilateral filter')
    t = [('f-18-nf-noisy.png', 'Input: noise σ 12 + 2 % hot/dead pixels', 'PSNR 21.1 dB · 582 pixels off by > 60'),
         ('f-18-nf-gau.png', 'Gaussian 5×5, σ 1.2', 'PSNR 32.0 dB · impulses smeared into blobs · edge 2.9 px wide'),
         ('f-18-nf-med.png', 'Median 5×5', 'PSNR 36.3 dB · impulses gone · edge 0.9 px wide'),
         ('f-18-nf-bil.png', 'Bilateral d 9, σ range 40, σ space 3', 'PSNR 23.4 dB · edges sharp, but 308 impulses survive')]
    for i, (f, a, b) in enumerate(t):
        x = 8 + (i % 2) * 296; y = 6 + (i // 2) * 176
        image(s, x, y, 288, 144, f, a, b)
    return s.render()


@fig('canny')
def _():
    s = Svg(600, 342, 'f184', 'Canny edge detection in five steps on a highway image: input, gradient magnitude, '
            'non-maximum suppression, double threshold and hysteresis', svg_id='canny-svg')
    s.raw('<style>#canny-svg [data-step]:not(.on){opacity:0}</style>')
    stages = ['1 Smooth', '2 Gradient', '3 Thin (NMS)', '4 Two thresholds', '5 Hysteresis']
    for i, n in enumerate(stages):
        x = 10 + i * 117
        s.g(step=str(i + 1)); s.rect(x - 2, 4, 110, 24, fill=C['teal_bg'], stroke=C['teal'], sw=1.4, rx=5); s.end()
        s.box(x, 6, 106, 20, n, kind='idle', size=6.6)
        if i < 4:
            s.line(x + 106, 16, x + 117, 16, C['muted'], 0.9, arrow='a')
    imgs = ['f-18-cn-in.jpg', 'f-18-cn-mag.jpg', 'f-18-cn-nms.png', 'f-18-cn-dt.png', 'f-18-cn-out.png']
    notes = ['Input crop 480×240 (5×5 Gaussian, σ 1.4, is applied before the gradient)',
             'Sobel magnitude: bright = strong edge; median 4, 99th percentile 244',
             'Only local maxima across the edge survive; grey = below the low threshold (most of the 37 225 maxima)',
             'White: ≥ 150 (strong, 1 252 px) · grey: 50–149 (weak, 1 602 px)',
             'Weak pixels kept only if connected to strong ones: 2 047 edge pixels']
    for i, (f, n) in enumerate(zip(imgs, notes)):
        s.g(step=str(i + 1)); image(s, 60, 34, 480, 240, f); s.text(300, 290, n, size=6.6); s.end()
    s.text(300, 308, 'Same crop in every step. Thresholds apply to the L2 gradient magnitude of the smoothed 8-bit image.', size=5.9, fill=C['muted'])
    return s.render()


@fig('otsu')
def _():
    h, sb = np.load(HERE / 'experiments' / 'hist_test5.npy')
    s = Svg(600, 186, 'f185', 'Grey-level histogram of the road half of a shadowed highway image with the Otsu threshold at 107, '
            'the between-class variance curve, and the two class means')
    x0, x1, y0, y1 = 50, 580, 150, 22
    X = lambda v: x0 + v / 255 * (x1 - x0)
    hm = h.max(); bars = []
    for v in range(256):
        hh = h[v] / hm * (y0 - y1)
        bars.append(f'M{X(v):.1f},{y0}v{-hh:.1f}')
    s.path(' '.join(bars), color=C['muted'], sw=1.6)
    sm = sb.max()
    pts = ' '.join(f'{X(v):.1f},{y0 - sb[v] / sm * (y0 - y1):.1f}' for v in range(256))
    s.raw(f'<polyline points="{pts}" fill="none" stroke="{C["teal"]}" stroke-width="1.3"/>')
    s.line(X(107), y1 - 6, X(107), y0, C['red'], 1.2, dash='3 2')
    s.text(X(107) + 3, y1 - 8, 'Otsu T = 107 (maximum of the teal curve)', size=6.4, fill=C['red'], anchor='start')
    for m, lab in ((48, 'shadow + asphalt mean 48'), (166, 'sunlit concrete + paint mean 166')):
        s.line(X(m), y0, X(m), y0 + 6, C['ink'], 1.0)
        s.text(X(m), y0 + 14, lab, size=6.0)
    s.line(x0, y0, x1, y0, C['line'], 0.8)
    for v in (0, 64, 128, 192, 255):
        s.text(X(v), y0 + 26, str(v), size=5.8, fill=C['muted'])
    s.text(x0 - 6, (y0 + y1) / 2, 'pixels', size=6, fill=C['muted'], anchor='end')
    s.text(x1, y1 + 8, 'between-class variance σ²_B(T)', size=6.2, fill=C['teal'], anchor='end')
    s.text(x1, y1 + 17, 'grey bars: histogram', size=6.2, fill=C['muted'], anchor='end')
    return s.render()


@fig('thresh')
def _():
    s = Svg(600, 474, 'f186', 'The road half of a highway image with tree shadows, thresholded globally with Otsu and with a local adaptive threshold')
    t = [('f-18-th-in.jpg', 'Input: road half of a sunny highway frame with tree shadows and a concrete patch'),
         ('f-18-th-otsu.png', 'Global Otsu (T = 107): 54 % white; the split is sunlit concrete vs shadow, not paint vs road'),
         ('f-18-th-ada.png', 'Adaptive: brighter than the 51×51 local mean + 25 → 12 % white; markings and car bodies remain')]
    for i, (f, a) in enumerate(t):
        y = 4 + i * 157
        image(s, 20, y, 560, 140, f, a)
    return s.render()


def tiny_morph():
    import cv2
    A = np.zeros((9, 11), np.uint8)
    A[2:7, 2:5] = 1; A[2:7, 6:9] = 1                     # two blocks with a one-pixel gap
    A[3, 5] = 1                                          # thin bridge across the gap
    A[7, 9] = 1                                          # speck
    k = np.ones((3, 3), np.uint8)
    return A, cv2.erode(A, k, borderValue=0), cv2.dilate(A, k), cv2.morphologyEx(A, cv2.MORPH_OPEN, k, borderValue=0), cv2.morphologyEx(A, cv2.MORPH_CLOSE, k)


@fig('morph')
def _():
    s = Svg(600, 150, 'f187', 'Binary morphology with a 3 by 3 square structuring element: input, erosion, dilation, opening and closing')
    A, er, di, op, cl = tiny_morph()
    for i, (M, t, sub) in enumerate([(A, 'Input', 'speck, gap, 1-px bridge'), (er, 'Erosion (min)', 'shrinks, kills thin parts'),
                                     (di, 'Dilation (max)', 'grows, fills gaps'), (op, 'Opening', 'erode then dilate'),
                                     (cl, 'Closing', 'dilate then erode')]):
        x = 8 + i * 119
        grid(s, x, 8, M, 10, t)
        s.text(x + 55, 117, sub, size=5.9, fill=C['muted'])
    s.text(300, 140, 'Opening removes the speck and cuts the bridge but keeps both blocks; closing fills the gap and merges them. Square SE 3×3.', size=6.0)
    return s.render()


@fig('bev')
def _():
    s = Svg(600, 214, 'f188', "Lane markings on a bird's-eye view: grey image, opening as background estimate, white top-hat, "
            'binary mask, and connected components that pass an area and shape filter')
    t = [('f-18-bv-in.jpg', "Bird's-eye view", '320×480 from a homography'),
         ('f-18-bv-open.jpg', 'Opening 25×1', 'road without the paint'),
         ('f-18-bv-th.jpg', 'Top-hat = in − opening', 'only thin bright parts'),
         ('f-18-bv-bw.png', 'Otsu on top-hat (T 53)', '+ 3×3 opening'),
         ('f-18-bv-cc.png', 'Components, 8-connected', '5 of 7 pass area/shape')]
    for i, (f, a, b) in enumerate(t):
        x = 8 + i * 119
        image(s, x + 3, 4, 108, 162, f, a, b, ly=178)
    return s.render()


def two_pass(B):
    H, W = B.shape; L = np.zeros_like(B, int); parent = [0]; eq = []
    def find(a):
        while parent[a] != a: a = parent[a]
        return a
    for r in range(H):
        for c in range(W):
            if not B[r, c]: continue
            nb = [L[r - 1, c] if r else 0, L[r, c - 1] if c else 0]
            nb = [v for v in nb if v]
            if not nb:
                parent.append(len(parent)); L[r, c] = len(parent) - 1
            else:
                m = min(nb); L[r, c] = m
                for v in nb:
                    a, b = find(v), find(m)
                    if a != b:
                        parent[max(a, b)] = min(a, b); eq.append((max(v, m), min(v, m)))
    F = np.vectorize(lambda v: find(v) if v else 0)(L)
    roots = sorted(set(F[F > 0].ravel())); remap = {r: i + 1 for i, r in enumerate(roots)}
    return L, np.vectorize(lambda v: remap.get(v, 0))(F), eq


@fig('ccl')
def _():
    B = np.zeros((7, 14), np.uint8)
    B[1:6, 1] = 1; B[1:6, 4] = 1; B[5, 1:5] = 1             # U shape: two arms meet at the bottom
    B[1:3, 7:9] = 1; B[4:6, 7:9] = 1; B[3, 8] = 1           # two blocks joined by one pixel (4-connected)
    B[1:3, 10:12] = 1; B[3:5, 12:14] = 1                     # two blocks touching only diagonally
    L1, L2, eq = two_pass(B)
    s = Svg(600, 168, 'f189', 'Two-pass connected-component labelling with 4-connectivity: provisional labels with recorded '
            'equivalences, then resolved final labels', svg_id='ccl-svg')
    s.raw('<style>#ccl-svg [data-step]:not(.on){opacity:0}</style>')
    pal = ['#0f8b8d', '#d48a1e', '#6a4c93', '#c4473a', '#2e7d32', '#1f3a5f']
    cell = 15
    grid(s, 20, 14, B, cell, None, colors=lambda v: C['teal'] if v else C['navy_bg'])
    s.g(step='1')
    grid(s, 20, 14, L1, cell, None, colors=lambda v: '#5b6678' if v else C['navy_bg'], labels=L1)
    s.text(250, 30, 'Pass 1, row by row: a pixel takes the smallest label', size=6.6, anchor='start', weight=600)
    s.text(250, 42, 'of its upper and left neighbours, or a new one.', size=6.6, anchor='start')
    s.text(250, 60, 'Where two different labels meet, record that they', size=6.4, anchor='start')
    s.text(250, 71, 'are the same object (union-find):', size=6.4, anchor='start')
    s.text(250, 86, '  '.join(f'{a} ≡ {b}' for a, b in sorted(set(eq))), size=6.6, anchor='start', mono=True, fill=C['red'])
    s.end()
    s.g(step='2')
    grid(s, 20, 14, L2, cell, None, colors=lambda v: pal[(v - 1) % len(pal)] if v else C['navy_bg'], labels=L2)
    s.text(250, 30, 'Pass 2: replace every label by the root of its set.', size=6.6, anchor='start', weight=600)
    s.text(250, 42, f'{L2.max()} objects remain. Area, bounding box and centroid', size=6.6, anchor='start')
    s.text(250, 54, 'are accumulated in the same pass.', size=6.6, anchor='start')
    s.text(250, 72, 'With 8-connectivity the diagonal pixel in the right-hand', size=6.4, anchor='start', fill=C['muted'])
    s.text(250, 83, 'pair would join its two parts into one object.', size=6.4, anchor='start', fill=C['muted'])
    s.end()
    s.text(125, 132, 'binary mask 14×7, 4-connectivity', size=6.0, fill=C['muted'])
    return s.render()


@fig('night')
def _():
    s = Svg(600, 380, 'f1810', 'A highway frame simulated at one fortieth of the light, then brightened with a gamma curve, '
            'global histogram equalisation and CLAHE, each with its histogram')
    t = [('f-18-nt-dark.jpg', 'Simulated night: 1/40 of the light, shot + read noise', 'mean 15 · flat-asphalt noise σ 5.8 · 55 grey levels used'),
         ('f-18-nt-gam.jpg', 'Gamma 0.45 (a fixed curve)', 'mean 67 · noise σ 16.6 · still 55 levels: gaps in the histogram'),
         ('f-18-nt-he.jpg', 'Global histogram equalisation', 'mean 125 · noise σ 70.6 (×12) · 46 levels'),
         ('f-18-nt-cl.jpg', 'CLAHE, 8×8 tiles, clip limit 2', 'mean 40 · noise σ 13.3 (×2.3) · 128 levels')]
    for i, (f, a, b) in enumerate(t):
        x = 8 + (i % 2) * 296; y = 4 + (i // 2) * 188
        image(s, x, y, 288, 158, f, a, b)
    return s.render()


@fig('pyramid')
def _():
    s = Svg(600, 214, 'f1811', 'A Gaussian pyramid of a 1280 by 720 frame drawn to scale, and a zone plate reduced by four with '
            'plain decimation and with two pyramid steps')
    sizes = [(1280, 720), (640, 360), (320, 180), (160, 90), (80, 45)]
    x = 10
    for i, (w, h) in enumerate(sizes):
        ww, hh = w / 11, h / 11
        s.rect(x, 150 - hh, ww, hh, fill=C['teal_bg'] if i else C['navy_bg'], stroke=C['teal'], sw=0.8, rx=0)
        s.text(x + ww / 2, 162, f'{w}×{h}', size=5.9)
        s.text(x + ww / 2, 171, f'L{i}', size=5.9, fill=C['muted'])
        x += ww + 16
    s.text(140, 190, 'Each level: blur (5-tap binomial) then drop every second row and column.', size=6.0)
    s.text(140, 200, 'All levels together cost 1 + 1/4 + 1/16 + … ≈ 1.33 × the base image.', size=6.0)
    for i, (f, a, b) in enumerate([('f-18-py-zp.png', 'Zone plate (synthetic)', 'frequency rises outwards'),
                                   ('f-18-py-dec.png', 'Decimate ×4', 'false rings: aliasing'),
                                   ('f-18-py-pyr.png', 'pyrDown twice', 'fine rings fade to grey')]):
        image(s, 330 + i * 90, 40, 82, 82, f, a, b)
    return s.render()


if __name__ == '__main__':
    for k, v in FIGS.items():
        print(k, len(v))
