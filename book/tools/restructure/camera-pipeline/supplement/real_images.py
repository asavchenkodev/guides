#!/usr/bin/env python3
"""Real-image figures for camera-pipeline (2026-11-14): a real Bayer mosaic (Fig 4.2b), one exposure versus a
merged burst versus a tone-mapped result (Fig 5.1b) and a real raw frame through the first ISP stages (Fig 10.1b).

Source: Google HDR+ Burst Photography Dataset (Hasinoff et al. 2016), CC BY-SA 4.0, anonymous download from
storage.googleapis.com/hdrplusdata. The large DNGs are fetched into sources/camera-pipeline/raw/ (not synced,
not published; SHA-256 in fetch.json); the small sidecars and the licence notice live next to them.

    python3 real_images.py            # writes book/img/camera-pipeline/hdrplus-*.jpg|png and insert/real-*.html
Needs numpy, rawpy, tifffile, opencv-python-headless, Pillow.
"""
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np, rawpy, tifffile, cv2
from PIL import Image

HERE = Path(__file__).resolve().parent
BOOK = HERE.parents[3]
sys.path.insert(0, str(BOOK / 'tools' / 'write'))
from svglib import Svg, C  # noqa: E402

SRC = BOOK / 'tools' / 'images' / 'sources' / 'camera-pipeline'
OUT = BOOK / 'img' / 'camera-pipeline'
INS = HERE.parent / 'insert'
BUCKET = 'https://storage.googleapis.com/hdrplusdata/20171106_subset'
STREET, SKY, BERRY = '33TJ_20150612_201525_012', '33TJ_20150607_135208_428', '6FHF_20150308_130849_627'
FILES = {  # local name -> path in the bucket
    f'{STREET}/payload_N000.dng': f'bursts/{STREET}/payload_N000.dng',
    f'{STREET}/merged.dng': f'results_20171023/{STREET}/merged.dng',
    f'{STREET}/final.jpg': f'results_20171023/{STREET}/final.jpg',
    f'{STREET}/lens_shading_map_N000.tiff': f'bursts/{STREET}/lens_shading_map_N000.tiff',
    f'{STREET}/rgb2rgb.txt': f'bursts/{STREET}/rgb2rgb.txt',
    f'{SKY}/payload_N000.dng': f'bursts/{SKY}/payload_N000.dng',
    f'{SKY}/lens_shading_map_N000.tiff': f'bursts/{SKY}/lens_shading_map_N000.tiff',
    f'{SKY}/rgb2rgb.txt': f'bursts/{SKY}/rgb2rgb.txt',
    f'{BERRY}/payload_N000.dng': f'bursts/{BERRY}/payload_N000.dng',
    f'{BERRY}/lens_shading_map_N000.tiff': f'bursts/{BERRY}/lens_shading_map_N000.tiff',
    f'{BERRY}/rgb2rgb.txt': f'bursts/{BERRY}/rgb2rgb.txt',
}
BIG = ('.dng', '.jpg')


def path(name):
    return SRC / ('raw' if name.endswith(BIG) else 'sidecar') / name


def fetch():
    shas = {}
    for name, rel in FILES.items():
        p = path(name)
        if not p.is_file():
            p.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['curl', '-sSf', '-o', str(p), f'{BUCKET}/{rel}'], check=True)
        shas[name] = {'url': f'{BUCKET}/{rel}', 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
    (SRC / 'fetch.json').write_text(json.dumps(shas, indent=1) + '\n')


# ---------------------------------------------------------------- a deliberately simple ISP
def load(name):
    r = rawpy.imread(str(path(name)))
    raw = r.raw_image_visible.astype(np.float32)
    blk, wht = float(np.mean(r.black_level_per_channel)), float(r.white_level)
    desc = r.color_desc.decode()                      # 'RGBG'
    pat = [[desc[r.raw_pattern[i, j]] for j in (0, 1)] for i in (0, 1)]
    cols = r.raw_colors_visible
    wb = np.array(r.camera_whitebalance[:3], np.float32)
    return dict(m=(raw - blk) / (wht - blk), pat=pat, cols=cols, wb=wb / wb[1])


def masks(d):
    """Boolean planes R, G, B of the CFA (pattern from the DNG: BGGR on the Nexus 6)."""
    h, w = d['m'].shape
    out = {c: np.zeros((h, w), bool) for c in 'RGB'}
    for i in (0, 1):
        for j in (0, 1):
            out[d['pat'][i][j]][i::2, j::2] = True
    return out


def lsc_gain(name, d):
    """HDR+ lens_shading_map: 13x17x4 float gains, channel order [R, Gred, Gblue, B]; bilinear to full size."""
    g = tifffile.imread(str(path(name)))
    h, w = d['m'].shape
    full = {k: cv2.resize(g[:, :, i], (w, h), interpolation=cv2.INTER_LINEAR) for i, k in enumerate('R12B')}
    M, out = masks(d), np.ones((h, w), np.float32)
    rows_r = np.zeros((h, w), bool)
    rr = [i for i in (0, 1) if 'R' in d['pat'][i]][0]
    rows_r[rr::2, :] = True
    out[M['R']] = full['R'][M['R']]
    out[M['B']] = full['B'][M['B']]
    out[M['G'] & rows_r] = full['1'][M['G'] & rows_r]
    out[M['G'] & ~rows_r] = full['2'][M['G'] & ~rows_r]
    return out, g


def demosaic(m, d):
    """Bilinear demosaic: each colour plane is filled from its neighbours (the simplest textbook method)."""
    M = masks({**d, 'm': m})   # crops must start on even rows/columns to keep the CFA phase
    krb = np.array([[1, 2, 1], [2, 4, 2], [1, 2, 1]], np.float32) / 4
    kg = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32) / 4
    out = []
    for c, k in (('R', krb), ('G', kg), ('B', krb)):
        out.append(cv2.filter2D(m * M[c], -1, k, borderType=cv2.BORDER_REFLECT))
    return np.dstack(out)


def ccm_of(name):
    return np.array([float(v) for v in path(name).read_text().split()], np.float32).reshape(3, 3)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def u8(x):
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def save(arr, name, width=None, nearest=False, q=84):
    im = Image.fromarray(arr)
    if width and im.width != width:
        im = im.resize((width, round(im.height * width / im.width)), Image.NEAREST if nearest else Image.LANCZOS)
    p = OUT / name
    if name.endswith('.png'):
        im.save(p, optimize=True)
    else:
        im.save(p, quality=q, optimize=True, progressive=True)
    print(f'{name}: {im.width}x{im.height}, {p.stat().st_size // 1024} KB')
    return im.size


def frame_rgb(d, gain, lsc=None, ccm=None, wb=True):
    m = d['m'] * (lsc if lsc is not None else 1.0)
    rgb = demosaic(m, d)
    if wb:
        rgb = rgb * d['wb'][None, None, :]
    if ccm is not None:
        rgb = rgb @ ccm.T
    return srgb(rgb * gain)


# ---------------------------------------------------------------- figure data
def make_images():
    OUT.mkdir(parents=True, exist_ok=True)
    st = load(f'{STREET}/payload_N000.dng')
    lsc_st, _ = lsc_gain(f'{STREET}/lens_shading_map_N000.tiff', st)
    ccm_st = ccm_of(f'{STREET}/rgb2rgb.txt')
    info = {'wb_street': st['wb'].round(3).tolist(), 'ccm_street': ccm_st.round(3).tolist(), 'pattern': st['pat']}

    # Fig 4.2b: a 48 x 30 pixel patch (strawberry and the teal rim of its basket) as the sensor delivers it
    be = load(f'{BERRY}/payload_N000.dng')
    lsc_be, _ = lsc_gain(f'{BERRY}/lens_shading_map_N000.tiff', be)
    ccm_be = ccm_of(f'{BERRY}/rgb2rgb.txt')
    x0, y0, w, h = MOSAIC
    pad = 2
    big = be['m'] * lsc_be
    mo = big[y0:y0 + h, x0:x0 + w]
    gain = 0.9 / np.percentile(mo, 99.5)
    save(u8(srgb(mo * gain)), 'hdrplus-mosaic-raw.png', width=w * 8, nearest=True)
    Ms = {c: v[y0:y0 + h, x0:x0 + w] for c, v in masks(be).items()}
    tint = np.zeros((h, w, 3), np.float32)
    for k, c in enumerate('RGB'):
        tint[..., k] = np.where(Ms[c], mo, 0)
    save(u8(srgb(tint * gain)), 'hdrplus-mosaic-cfa.png', width=w * 8, nearest=True)
    dm = demosaic(big[y0 - pad:y0 + h + pad, x0 - pad:x0 + w + pad], be)[pad:-pad, pad:-pad]
    gwb = 0.9 / np.percentile(dm * be['wb'][None, None, :], 99.5)
    dm = srgb((dm * be['wb'][None, None, :]) @ ccm_be.T * gwb)
    save(u8(dm), 'hdrplus-mosaic-rgb.png', width=w * 8, nearest=True)
    cx0, cy0, cw, ch = CONTEXT
    ctx = u8(frame_rgb({**be, 'm': be['m'][cy0:cy0 + ch, cx0:cx0 + cw]}, gwb,
                       lsc_be[cy0:cy0 + ch, cx0:cx0 + cw], ccm_be))
    save(ctx, 'hdrplus-mosaic-context.jpg', width=360)
    info['mosaic_gain'] = round(float(gain), 2)
    info['pattern_berry'] = be['pat']
    full = frame_rgb(st, 1.0, lsc_st, ccm_st)

    # Fig 5.1b: one short exposure, the same frame x8, the merged burst x8 (same simple ISP), HDR+ final
    save(u8(full), 'hdrplus-street-single.jpg', width=1200)
    sx0, sy0, sw, sh = SHADOW
    one = frame_rgb({**st, 'm': st['m'][sy0:sy0 + sh, sx0:sx0 + sw]}, 8.0, lsc_st[sy0:sy0 + sh, sx0:sx0 + sw], ccm_st)
    save(u8(one), 'hdrplus-street-shadow-single.jpg', width=sw, q=90)
    mg = load(f'{STREET}/merged.dng')
    mg_c = {**mg, 'm': mg['m'][sy0:sy0 + sh, sx0:sx0 + sw]}
    # merged.dng has already been lens-shading corrected? check the brightness ratio against the single frame
    ratio = float(np.median(mg['m'][::8, ::8]) / np.median((st['m'] * lsc_st)[::8, ::8]))
    ratio_nolsc = float(np.median(mg['m'][::8, ::8]) / np.median(st['m'][::8, ::8]))
    info['merged_over_single_median'] = round(ratio, 3)
    info['merged_over_single_nolsc_median'] = round(ratio_nolsc, 3)
    use_lsc = abs(ratio_nolsc - 1) < abs(ratio - 1)   # True -> merged is NOT yet shading corrected
    info['merged_needs_lsc'] = bool(use_lsc)
    lsc_c = lsc_st[sy0:sy0 + sh, sx0:sx0 + sw]
    norm = 1.0 / (ratio_nolsc if use_lsc else ratio)
    mrgb = frame_rgb({**mg_c, 'm': mg_c['m'] * norm}, 8.0, lsc_c if use_lsc else None, ccm_st)
    save(u8(mrgb), 'hdrplus-street-shadow-merged.jpg', width=sw, q=90)
    fin = np.asarray(Image.open(path(f'{STREET}/final.jpg')).convert('RGB'))
    info['final_shape'] = list(fin.shape)
    save(fin, 'hdrplus-street-final.jpg', width=1200)
    # noise in a flat shadow patch (std/mean of the green channel, linear), single versus merged
    fx0, fy0, fw, fh = FLAT
    def cv(m):
        g = m[fy0:fy0 + fh, fx0:fx0 + fw]
        Mg = masks(st)['G'][fy0:fy0 + fh, fx0:fx0 + fw]
        v = g[Mg]
        return float(v.std() / v.mean()), float(v.mean())
    info['flat_cv_single'], info['flat_mean_single'] = cv(st['m'])
    info['flat_cv_merged'], info['flat_mean_merged'] = cv(mg['m'] * norm)
    info['clip_single_pct'] = round(float((st['m'] >= 0.99).mean() * 100), 3)

    # Fig 10.1b: the sky frame through the first stages
    sk = load(f'{SKY}/payload_N000.dng')
    lsc_sk, g = lsc_gain(f'{SKY}/lens_shading_map_N000.tiff', sk)
    ccm_sk = ccm_of(f'{SKY}/rgb2rgb.txt')
    gsk = 0.62 / np.percentile((sk['m'] * lsc_sk)[::4, ::4], 50)
    stages = [('hdrplus-stage-1-demosaic.jpg', dict(lsc=None, ccm=None, wb=False)),
              ('hdrplus-stage-2-wb.jpg', dict(lsc=None, ccm=None, wb=True)),
              ('hdrplus-stage-3-lsc.jpg', dict(lsc=lsc_sk, ccm=None, wb=True)),
              ('hdrplus-stage-4-ccm.jpg', dict(lsc=lsc_sk, ccm=ccm_sk, wb=True))]
    for name, kw in stages:
        save(u8(frame_rgb(sk, gsk, **kw)), name, width=600)
    info['wb_sky'] = sk['wb'].round(3).tolist()
    info['ccm_sky'] = ccm_sk.round(3).tolist()
    info['lsc_sky_max'] = g.max(axis=(0, 1)).round(2).tolist()
    info['lsc_sky_min'] = g.min(axis=(0, 1)).round(2).tolist()
    info['lsc_sky'] = g.round(3).tolist()
    info['sky_gain'] = round(float(gsk), 2)
    (HERE / 'experiments' / 'real_images.json').write_text(json.dumps(info, indent=1) + '\n')
    return info



# ---------------------------------------------------------------- figures (inline SVG, figure.paper)
IMG = '../img/camera-pipeline/'
LIC = ('<span class="g-credit">Raw frames: <a href="https://storage.googleapis.com/hdrplusdata/README.html">HDR+ Burst '
       'Photography Dataset</a>, Hasinoff et al., Google, <a href="https://creativecommons.org/licenses/by-sa/4.0/">'
       'CC BY-SA 4.0</a>; {what}. This figure is shared under the same licence.</span>')


def img(s, x, y, w, h, name, pix=False):
    st = ' style="image-rendering:pixelated"' if pix else ''
    s.raw(f'<image href="{IMG}{name}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
          f'preserveAspectRatio="none"{st}/>')
    s.rect(x, y, w, h, fill='none', stroke=C['line'], sw=0.6, rx=0)


def label(s, x, y, t, sub=None):
    s.text(x, y, t, size=7.4, weight=700, anchor='start')
    if sub:
        s.text(x, y + 9, sub, size=6.4, fill=C['muted'], anchor='start')


def block(where, fid, svg, cap):
    return f'<!-- {where} -->\n<figure id="{fid}" class="paper">{svg}<figcaption>{cap}</figcaption></figure>\n'


def fig_mosaic(info):
    W, w, h = 600, 138, 86.25
    s = Svg(W, 128, 'f42b', 'A real raw patch from a phone sensor: a strawberry crossed by the teal rim of its basket, '
            'shown as the grey mosaic the sensor delivers, with each pixel tinted by its filter colour, and after demosaicing')
    xs = [4, 156, 308, 460]
    heads = [('Where the patch is', 'white box, 48 x 30 pixels'), ('1 · Raw: one number per pixel', 'what the sensor sends'),
             ('2 · Which filter each pixel had', 'B G / G R repeating'), ('3 · After demosaicing', 'three numbers per pixel')]
    for x, (t, sub) in zip(xs, heads):
        label(s, x, 12, t, sub)
    names = ['hdrplus-mosaic-context.jpg', 'hdrplus-mosaic-raw.png', 'hdrplus-mosaic-cfa.png', 'hdrplus-mosaic-rgb.png']
    for x, n in zip(xs, names):
        img(s, x, 30, w, h, n, pix=n.endswith('.png'))
    k = w / 480
    mx, my, mw, mh = MOSAIC
    cx, cy = CONTEXT[:2]
    s.rect(xs[0] + (mx - cx) * k, 30 + (my - cy) * k, mw * k, mh * k, fill='none', stroke='#ffffff', sw=1.2, rx=0)
    for a, b in zip(xs[:-1], xs[1:]):
        s.line(a + w + 2, 30 + h / 2, b - 2, 30 + h / 2, C['teal'], 1.2, arrow='t')
    cap = ('<b>Figure 4.2b</b> <b>The same idea in a real raw file.</b> A 48 x 30 pixel patch from a Nexus 6 phone '
           'sensor (BGGR pattern): red strawberry at the top, the teal rim of the basket across the middle. In the raw '
           'data (1) the red area shows a fine checkerboard, because only one pixel in four (the R sites) sees much light '
           'there; across the teal rim the pattern flips, because now G and B are bright and R is dark. Tinting each '
           'value with its filter colour (2) makes this visible. Demosaicing (3, here the simplest bilinear method, '
           'then white balance and the phone\'s colour matrix) estimates the two missing colours at every '
           'pixel from the neighbours, which is why the edge of the rim comes out slightly soft. '
           + LIC.format(what='crop of frame 0 of burst 6FHF_20150308_130849_627, enlarged 8x without smoothing, '
                             'processed for this book'))
    return block('after: f-4-2', 'f-4-2b', s.render(), cap)


def fig_hdr(info):
    W = 600
    w = 294
    h1 = w * 890 / 1200
    h2 = w * 360 / 560
    y1, y2 = 24, 24 + h1 + 30
    s = Svg(W, y2 + h2 + 6, 'f51b', 'A sunset street scene: one short phone exposure exposed for the sky, the final '
            'merged and tone-mapped HDR+ result, and a shadow crop of the single frame and of the merged burst '
            'brightened three stops')
    label(s, 4, 12, 'a · One frame, exposed for the sky (0.72 ms, ISO 40)')
    label(s, 302, 12, 'b · Final result: burst merged, local tone mapping')
    img(s, 4, y1, w, h1, 'hdrplus-street-single.jpg')
    img(s, 302, y1, w, h1, 'hdrplus-street-final.jpg')
    k = w / 4208
    x0, y0, sw, sh = SHADOW
    s.rect(4 + x0 * k, y1 + y0 * k, sw * k, sh * k, fill='none', stroke='#ffffff', sw=1.2, rx=0)
    s.text(4 + (x0 + sw) * k + 4, y1 + y0 * k + 8, 'crop c, d', size=6.6, fill='#ffffff', anchor='start')
    label(s, 4, y2 - 6, 'c · Crop of (a), brightened 8x (+3 stops)')
    label(s, 302, y2 - 6, 'd · Same crop of the merged burst, brightened 8x')
    img(s, 4, y2, w, h2, 'hdrplus-street-shadow-single.jpg')
    img(s, 302, y2, w, h2, 'hdrplus-street-shadow-merged.jpg')
    pct = info['flat_mean_single'] * 100
    cap = ('<b>Figure 5.1b</b> <b>A real scene with more range than one exposure.</b> (a) A phone frame exposed so '
           f'that the sky does not clip (only {info["clip_single_pct"]:.2f} % of pixels reach full scale). The shaded '
           f'road reaches only about {pct:.1f} % of full scale, so noise is a large fraction of the signal. (c) Brightening that frame 8x shows the problem: the shadows are coarse colour noise. '
           '(d) The phone captured a burst of short frames with the same exposure; aligning and averaging them adds '
           'signal faster than noise, so the same crop is clean '
           f'(on a flat patch of road the pixel-to-pixel spread falls from {info["flat_cv_single"] * 100:.0f} % of the '
           f'mean to {info["flat_cv_merged"] * 100:.0f} %; part of what remains is the asphalt texture). (b) A local tone curve then lifts the shadows and keeps '
           'the sky, which is what the eye expects. Panels a, c and d use our simple pipeline (black level, lens '
           'shading, bilinear demosaic, white balance, colour matrix, sRGB curve). Automotive cameras reach the same '
           'goal differently: a car moves too much during a 10-frame burst, so they capture the long and short views of '
           'each row within one frame (multi-exposure, DCG, split pixel, LOFIC above). '
           + LIC.format(what='burst 33TJ_20150612_201525_012: frame 0 and the dataset\'s merged.dng (processed for '
                             'this book) and its final.jpg (resized)'))
    return block('append: s-5-x1', 'f-5-1b', s.render(), cap)


def fig_stages(info):
    W = 600
    w, gap = 196, 6
    h = w * 445 / 600
    y0 = 22
    H = y0 + 2 * h + 20 + 14
    s = Svg(W, H, 'f101b', 'A raw frame of blue sky with two birds after demosaicing only, after white balance, after '
            'lens shading correction and after the colour matrix, with the lens shading gains along the middle row')
    panels = [('1 · Demosaic only', 'hdrplus-stage-1-demosaic.jpg'), ('2 · + white balance', 'hdrplus-stage-2-wb.jpg'),
              ('3 · + lens shading correction', 'hdrplus-stage-3-lsc.jpg'), ('4 · + colour matrix (CCM)', 'hdrplus-stage-4-ccm.jpg')]
    for i, (t, n) in enumerate(panels):
        x = 4 + (i % 2) * (w + gap)
        y = y0 + (i // 2) * (h + 20)
        label(s, x, y - 6, t)
        img(s, x, y, w, h, n)
    # LSC gain profile along the middle row of the 13 x 17 map
    g = np.array(info['lsc_sky'])
    row = g[g.shape[0] // 2]
    px0, px1, py0, py1 = 440, 590, y0 + 8, y0 + 2 * h + 2
    lo, hi = 1.0, 3.0
    X = lambda i: px0 + (px1 - px0) * i / (len(row) - 1)
    Y = lambda v: py1 - (py1 - py0) * (v - lo) / (hi - lo)
    label(s, 412, 12, 'Lens shading gain, middle row')
    s.line(px0, py1, px1, py1, C['line'], 0.8)
    s.line(px0, py0, px0, py1, C['line'], 0.8)
    for v in (1.0, 1.5, 2.0, 2.5, 3.0):
        s.line(px0 - 3, Y(v), px0, Y(v), C['muted'], 0.6)
        s.text(px0 - 5, Y(v) + 2.2, f'{v:.1f}x', size=6.2, fill=C['muted'], anchor='end')
    s.text((px0 + px1) / 2, py1 + 10, 'left edge  ·  centre  ·  right edge', size=6.2, fill=C['muted'])
    for ch, col, nm in ((0, '#c4473a', 'R'), (None, '#3f8f4a', 'G'), (3, '#2f5fb3', 'B')):
        v = (row[:, 1] + row[:, 2]) / 2 if ch is None else row[:, ch]
        pts = ' '.join(f'{X(i):.1f},{Y(t):.1f}' for i, t in enumerate(v))
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.4"/>')
        s.text(X(len(row) - 1) + 3, Y(v[-1]) + 2.2, nm, size=6.8, weight=700, fill=col, anchor='start')
    mx = info['lsc_sky_max']
    cap = ('<b>Figure 10.1b</b> <b>The first stages on a real raw frame.</b> Blue sky with two birds, one frame from a '
           'Nexus 6. (1) Demosaicing alone gives a green image, because the green pixels are the most sensitive and '
           'nothing has balanced the channels yet. (2) White balance (R x'
           f'{info["wb_sky"][0]:.2f}, B x{info["wb_sky"][2]:.2f}, from the camera\'s own estimate) makes the centre '
           'neutral, but the corners stay dark and slightly tinted. (3) The lens shading map, a 13 x 17 grid of gains '
           f'per colour channel that the phone stores with every frame, lifts the corners by up to {mx[0]:.1f}x for '
           f'red and {mx[1]:.1f}x for green; red needs more, which is the colour shading in the table that follows. (4) The '
           'colour matrix maps the sensor\'s colours to sRGB and gives the sky its saturated blue. The display curve '
           'and brightness are the same in all four panels. '
           + LIC.format(what='frame 0 of burst 33TJ_20150607_135208_428 with its lens shading map and colour matrix, '
                             'processed for this book'))
    return block('after: f-10-1', 'f-10-1b', s.render(), cap)


def make_figs(info):
    INS.mkdir(exist_ok=True)
    for name, fn in (('real-1-f-4-2b.html', fig_mosaic), ('real-2-f-5-1b.html', fig_hdr),
                     ('real-3-f-10-1b.html', fig_stages)):
        (INS / name).write_text(fn(info), encoding='utf-8')
        print('wrote', INS / name)


# crops in full-resolution sensor pixels (x, y, w, h); even numbers keep the CFA phase
MOSAIC = (2950, 2146, 48, 30)     # BERRY frame: strawberry crossed by the teal rim of its basket
CONTEXT = (2734, 1994, 480, 300)  # BERRY frame: the same place, wider (offsets even)
SHADOW = (420, 2720, 560, 360)    # wheel and road in the shade, lower left
FLAT = (1800, 2800, 60, 40)       # asphalt patch for the noise number

if __name__ == '__main__':
    fetch()
    if len(sys.argv) > 1 and sys.argv[1] == 'fetch':
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'figs':
        info = json.loads((HERE / 'experiments' / 'real_images.json').read_text())
    else:
        info = make_images()
        print(json.dumps({k: v for k, v in info.items() if k != 'lsc_sky'}))
    make_figs(info)
