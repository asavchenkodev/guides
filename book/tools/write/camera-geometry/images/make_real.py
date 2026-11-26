#!/usr/bin/env python3
"""Real images for the camera-geometry chapter (image plan, 2026-11-14).

    python3 book/tools/write/camera-geometry/images/make_real.py

Inputs (book/tools/images/sources/camera-geometry/, unpublished):
  comma10k-<n>_e_*.png / _f_*.png   comma10k imgs2 pairs (MIT): 'e' = wide fisheye road camera, 'f' = narrow road
                                    camera of the same comma three at the same instant
  opencv-samples-data-left01.jpg    OpenCV samples/data (Apache-2.0)
  opencv_contrib-ccalib-tutorial-sample.jpg   opencv_contrib ccalib omnidir tutorial input (Apache-2.0)
Outputs: book/img/camera-geometry/*.jpg|png (real images, never named f-*) and
book/tools/restructure/camera-geometry/insert/real-*.html (figures 10a, 12a, 21a; then run apply.py).

Fisheye model (our estimate, not a factory calibration): equidistant r = f*theta with the principal point at
the sensor centre (964, 604). f and the rotation narrow->wide are fitted to SIFT matches between the pair
(narrow camera: pinhole f = 2648 px, centre (964, 604), from openpilot common/transformations/camera.py).
The matches only cover the central +-20 deg, so the principal point is not estimated (it trades off against
the rotation); straight building edges and poles in the rectilinear views are the check at wider angles.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

BOOK = Path(__file__).resolve().parents[4]
SRC = BOOK / 'tools/images/sources/camera-geometry'
IMG = BOOK / 'img/camera-geometry'
INS = BOOK / 'tools/restructure/camera-geometry/insert'
TMP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/tmp/cg-real')
TMP.mkdir(parents=True, exist_ok=True); IMG.mkdir(parents=True, exist_ok=True); INS.mkdir(parents=True, exist_ok=True)
KF = np.array([[2648., 0, 964], [0, 2648., 604], [0, 0, 1]])
CX, CY = 964.0, 604.0
FIG_FRAME = '00300'
PAIRS = ['00300', '00225', '00004', '00075', '00750']


def pair(n):
    e = sorted(SRC.glob(f'comma10k-{n}_e_*.png'))[0]
    return e, Path(str(e).replace('_e_', '_f_'))


def fish(d, fe):
    rho = np.maximum(np.hypot(d[..., 0], d[..., 1]), 1e-12); th = np.arctan2(rho, d[..., 2])
    return np.stack([CX + fe * th * d[..., 0] / rho, CY + fe * th * d[..., 1] / rho], -1)


def fit_pair(n):
    e, f = pair(n)
    ie = cv2.imread(str(e), 0); jf = cv2.imread(str(f), 0); s = 0.4
    jfs = cv2.resize(jf, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    sift = cv2.SIFT_create(8000)
    ke, de = sift.detectAndCompute(ie, None); kf, df = sift.detectAndCompute(jfs, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(df, de, k=2) if a.distance < 0.75 * b.distance]
    pf = np.array([kf[g.queryIdx].pt for g in good]) / s; pe = np.array([ke[g.trainIdx].pt for g in good])
    rays = (np.linalg.inv(KF) @ np.c_[pf, np.ones(len(pf))].T).T
    res = lambda q, m: (fish(rays[m] @ Rotation.from_rotvec(q[:3]).as_matrix().T, q[3]) - pe[m]).ravel()
    m = np.ones(len(rays), bool); q = np.array([0, 0, 0, 600.])
    for thr in (25, 6, 3):
        q = least_squares(res, q, args=(m,), loss='soft_l1', f_scale=2.0).x
        err = np.linalg.norm(res(q, np.ones(len(rays), bool)).reshape(-1, 2), axis=1); m = err < thr
    q = least_squares(res, q, args=(m,), loss='soft_l1', f_scale=2.0).x
    err = np.linalg.norm(res(q, m).reshape(-1, 2), axis=1)
    return dict(pair=n, n=int(m.sum()), f=float(q[3]), rotvec=q[:3].tolist(), rms=float(np.sqrt((err**2).mean())),
                median=float(np.median(err)))


def prep(src, out, *extra):
    r = subprocess.run([sys.executable, str(BOOK / 'tools/images/prep.py'), 'img', str(src), str(out), *extra],
                       check=True, capture_output=True, text=True)
    print(r.stdout.strip())


def rot(yaw, pitch):
    y, p = np.radians(yaw), np.radians(pitch)
    Ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    return Ry @ Rx


def remap(src, d, fe):
    p = fish(d, fe).astype(np.float32)
    return cv2.remap(src, p[..., 0], p[..., 1], cv2.INTER_LINEAR, borderValue=(0, 0, 0))


def rect_view(src, fe, W, H, hfov, pitch=0.0):
    f = (W / 2) / np.tan(np.radians(hfov / 2))
    u, v = np.meshgrid(np.arange(W) - W / 2 + .5, np.arange(H) - H / 2 + .5)
    return remap(src, np.dstack([u / f, v / f, np.ones_like(u)]) @ rot(0, pitch).T, fe)


def cyl_view(src, fe, W, H, hfov, vfov, pitch=0.0):
    lon = np.radians((np.arange(W) - W / 2 + .5) / W * hfov); fv = (H / 2) / np.tan(np.radians(vfov / 2))
    L, V = np.meshgrid(lon, (np.arange(H) - H / 2 + .5) / fv)
    return remap(src, np.dstack([np.sin(L), V, np.cos(L)]) @ rot(0, pitch).T, fe)


T = 'font-family="Inter, system-ui, sans-serif"'
INK, TEAL, ORANGE, MUTED = '#1f3a5f', '#0f8b8d', '#d48a1e', '#5b6678'


def label(x, y, s, size=9.5, anchor='start', fill=INK, weight='600'):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" {T} font-size="{size}" font-weight="{weight}" fill="{fill}">{s}</text>'


def onphoto(x, y, s, size=8.5, anchor='start'):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" {T} font-size="{size}" font-weight="600" fill="#ffffff" '
            f'stroke="#000000" stroke-opacity=".75" stroke-width="2.4" paint-order="stroke" stroke-linejoin="round">{s}</text>')


def main():
    fits = [fit_pair(n) for n in PAIRS]
    for r in fits:
        print('pair', r['pair'], 'inliers', r['n'], 'f %.1f' % r['f'], 'rms %.2f px' % r['rms'],
              'rot deg', np.round(np.degrees(r['rotvec']), 2).tolist())
    fit = next(r for r in fits if r['pair'] == FIG_FRAME)
    fe = fit['f']
    json.dump(dict(fits=fits, model='equidistant, centre (964,604) fixed'), open(TMP / 'fits.json', 'w'), indent=1)
    hfov_sensor = 2 * np.degrees(CX / fe); vfov_sensor = 2 * np.degrees(CY / fe)
    print('fisheye: %.0f deg across the sensor width, %.0f deg across the height' % (hfov_sensor, vfov_sensor))

    # ---------- Figure 10a: fisheye + narrow pair, narrow footprint outlined ----------
    e, f = pair(FIG_FRAME)
    prep(e, IMG / 'comma-fisheye.jpg', '--max-width', '1200')
    prep(f, IMG / 'comma-narrow.jpg', '--max-width', '800')
    R = Rotation.from_rotvec(fit['rotvec']).as_matrix()
    W, H = 1928, 1208
    border = np.r_[np.c_[np.linspace(0, W, 40), np.zeros(40)], np.c_[np.full(40, W), np.linspace(0, H, 40)],
                   np.c_[np.linspace(W, 0, 40), np.full(40, H)], np.c_[np.zeros(40), np.linspace(H, 0, 40)]]
    rays = (np.linalg.inv(KF) @ np.c_[border, np.ones(len(border))].T).T @ R.T
    outline = fish(rays, fe)
    fw = 372.0; sc = fw / W; fh = H * sc
    nw = 600 - fw - 10; nh = H * nw / W; nx = fw + 10
    pts = ' '.join(f'{x * sc:.1f},{y * sc:.1f}' for x, y in outline)
    top = 14
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 {top + fh + 4:.0f}" role="img" '
           f'aria-label="A real fisheye frame from a comma three next to the narrow road camera frame taken at the same moment.">',
           f'<rect width="600" height="{top + fh + 4:.0f}" fill="#ffffff"/>',
           label(0, 10, 'a) wide fisheye road camera'), label(nx, 10, 'b) narrow road camera, same moment'),
           f'<g transform="translate(0,{top})">',
           f'<image href="../img/camera-geometry/comma-fisheye.jpg" x="0" y="0" width="{fw}" height="{fh:.1f}"/>',
           f'<polygon points="{pts}" fill="none" stroke="{ORANGE}" stroke-width="1.6"/>',
           onphoto(fw * 0.5, 60, "b)'s field of view", anchor='middle'),
           onphoto(4, 12, 'outside the', 7.5), onphoto(4, 21, 'image circle', 7.5),
           onphoto(fw - 4, 12, 'outside the', 7.5, 'end'), onphoto(fw - 4, 21, 'image circle', 7.5, 'end'),
           onphoto(fw * 0.5, fh - 12, 'own car: dashboard (and A-pillars at the sides)', 7.5, 'middle'),
           '</g>',
           f'<image href="../img/camera-geometry/comma-narrow.jpg" x="{nx}" y="{top}" width="{nw:.1f}" height="{nh:.1f}"/>',
           f'<rect x="{nx}" y="{top}" width="{nw:.1f}" height="{nh:.1f}" fill="none" stroke="{ORANGE}" stroke-width="1.6"/>',
           label(nx, top + nh + 16, f'a) ≈ {hfov_sensor:.0f}° × {vfov_sensor:.0f}° across the sensor', 8.5, weight='400', fill=MUTED),
           label(nx, top + nh + 29, f'b) ≈ {2 * np.degrees(np.arctan(CX / 2648)):.0f}° × {2 * np.degrees(np.arctan(CY / 2648)):.0f}°, '
                 f'4.2× the pixels per degree', 8.5, weight='400', fill=MUTED),
           label(nx, top + nh + 42, 'Both 1928 × 1208 px, same sensor type', 8.5, weight='400', fill=MUTED),
           '</svg>']
    ppd_ratio = 2648 / fe
    cap = (f'<figcaption><b>Figure 10a</b> · The same moment seen by the two forward cameras of a comma three dashcam '
           f'behind the windscreen: a) the wide fisheye road camera, b) the narrow road camera (orange: b\'s field of view '
           f'drawn into a). The fisheye shows everything this chapter predicts: vertical building edges and poles bend '
           f'away from the centre, the image circle is wider than the sensor so its top and bottom are cut off and only the '
           f'corners stay black, and the camera sees its own vehicle (dashboard, A-pillars), which a vehicle mask must '
           f'exclude. The price is resolution: about {fe * np.pi / 180:.0f} pixels per degree in the centre against '
           f'{2648 * np.pi / 180:.0f} for the narrow camera. Our estimate of the fisheye model: equidistant, '
           f'f ≈ {fe:.0f} px, fitted to {fit["n"]} feature matches with b) (RMS {fit["rms"]:.1f} px).'
           f'<span class="g-credit">Images: frame pair 00300 of the <a href="https://github.com/commaai/comma10k">comma10k</a> '
           f'dataset, comma.ai, MIT licence; resized. Outline and labels: ours.</span></figcaption>')
    (INS / 'real-10a.html').write_text('<!-- append: s-4-4 -->\n<figure id="f-10a" class="paper">' + ''.join(svg) + cap + '</figure>\n')

    # ---------- Figure 21a: views re-sampled from the real fisheye frame ----------
    src = cv2.imread(str(e))
    cv2.imwrite(str(TMP / 'rect100.png'), rect_view(src, fe, 1200, 800, 100, pitch=6))
    cv2.imwrite(str(TMP / 'rect140.png'), rect_view(src, fe, 1200, 800, 140, pitch=6))
    cv2.imwrite(str(TMP / 'cyl180.png'), cyl_view(src, fe, 1800, 640, 180, 80, pitch=8))
    prep(TMP / 'rect100.png', IMG / 'comma-rect100.jpg', '--max-width', '900')
    prep(TMP / 'rect140.png', IMG / 'comma-rect140.jpg', '--max-width', '900')
    prep(TMP / 'cyl180.png', IMG / 'comma-cyl180.jpg', '--max-width', '1600')
    pw = 295.0; ph = pw * 800 / 1200; cy0 = 14 + ph + 22; cw = 600.0; ch = cw * 640 / 1800
    Htot = cy0 + ch + 2
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 {Htot:.0f}" role="img" '
           f'aria-label="Rectilinear 100 and 140 degree views and a 180 degree cylindrical view re-sampled from the real fisheye frame.">',
           f'<rect width="600" height="{Htot:.0f}" fill="#ffffff"/>',
           label(0, 10, 'a) rectilinear, 100° wide'), label(305, 10, 'b) rectilinear, 140° wide'),
           f'<image href="../img/camera-geometry/comma-rect100.jpg" x="0" y="14" width="{pw}" height="{ph:.1f}"/>',
           f'<image href="../img/camera-geometry/comma-rect140.jpg" x="305" y="14" width="{pw}" height="{ph:.1f}"/>',
           label(0, cy0 - 4, 'c) cylindrical, 180° wide: equal angles across, vertical edges stay vertical'),
           f'<image href="../img/camera-geometry/comma-cyl180.jpg" x="0" y="{cy0:.1f}" width="{cw}" height="{ch:.1f}"/>',
           '</svg>']
    cap = (f'<figcaption><b>Figure 21a</b> · The recipe of Figure 21 applied to the real fisheye frame of Figure 10a. '
           f'a) A 100° pinhole view: the building edges, the lamp post and the utility pole are straight again, which is '
           f'the practical check that the lens model is right. b) The same at 140°: the centre shrinks while the stop sign '
           f'and the bushes at the edges are stretched, and the black area at the top holds rays the sensor never '
           f'recorded. c) A cylindrical panorama keeps 180° in one strip. Every pixel is looked up in the original frame '
           f'through the camera model; nothing is invented. Model: our equidistant estimate from Figure 10a, '
           f'virtual cameras tilted 6–8° up.'
           f'<span class="g-credit">Input image: frame pair 00300 of the <a href="https://github.com/commaai/comma10k">comma10k</a> '
           f'dataset, comma.ai, MIT licence. Re-sampled views: ours.</span></figcaption>')
    (INS / 'real-21a.html').write_text('<!-- after: f-21 -->\n<figure id="f-21a" class="paper">' + ''.join(svg) + cap + '</figure>\n')

    # ---------- Figure 12a: real checkerboard images and a corner at pixel level ----------
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.001)
    out = {}
    for key, name in (('normal', 'opencv-samples-data-left01.jpg'), ('fish', 'opencv_contrib-ccalib-tutorial-sample.jpg')):
        g = cv2.imread(str(SRC / name), 0)
        ok, c = cv2.findChessboardCorners(g, (9, 6), flags=cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE)
        assert ok, name
        c0 = c.reshape(-1, 2).copy()
        c1 = cv2.cornerSubPix(g, c.copy(), (5, 5), (-1, -1), crit).reshape(-1, 2)
        out[key] = (g, c0, c1)
        print(name, 'corners', len(c1), 'mean |subpix shift| %.2f px' % np.linalg.norm(c1 - c0, axis=1).mean())
    prep(SRC / 'opencv-samples-data-left01.jpg', IMG / 'opencv-chessboard.jpg')
    prep(SRC / 'opencv_contrib-ccalib-tutorial-sample.jpg', IMG / 'opencv-fisheye-chessboard.jpg')
    g, c0, c1 = out['normal']
    # zoom: one inner corner, 13 x 13 px, nearest-neighbour x18
    k = 22; cx, cy = c1[k]; half = 6
    x0, y0 = int(round(cx)) - half, int(round(cy)) - half
    patch = g[y0:y0 + 2 * half + 1, x0:x0 + 2 * half + 1]
    Z = 18
    cv2.imwrite(str(TMP / 'zoom.png'), cv2.resize(patch, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST))
    prep(TMP / 'zoom.png', IMG / 'opencv-chessboard-corner.png')
    # integer-pixel position the coarse detector would give (nearest pixel centre) vs. the sub-pixel result
    pw = 232.0; ph = pw * 480 / 640; zs = 600 - 2 * pw - 2 * 12  # zoom size
    zx = pw + 12; fx = zx + zs + 12; s1 = pw / 640
    zpx = zs / (2 * half + 1)
    def zpos(x, y):  # image coords -> zoom svg coords (pixel centres at integer coords)
        return zx + (x - x0 + .5) * zpx, 14 + (y - y0 + .5) * zpx
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 {14 + max(ph, zs) + 4:.0f}" role="img" '
           f'aria-label="Detected checkerboard corners in a normal-lens image and in a fisheye image, and one corner enlarged to pixel level.">',
           f'<rect width="600" height="{14 + max(ph, zs) + 4:.0f}" fill="#ffffff"/>',
           label(0, 10, 'a) normal lens, 54 corners'), label(zx, 10, 'b) one corner, 13 × 13 px'),
           label(fx, 10, 'c) fisheye, 54 corners'),
           f'<image href="../img/camera-geometry/opencv-chessboard.jpg" x="0" y="14" width="{pw}" height="{ph:.1f}"/>']
    for x, y in c1:
        svg.append(f'<circle cx="{x * s1:.1f}" cy="{14 + y * s1:.1f}" r="1.9" fill="{ORANGE}" stroke="#ffffff" stroke-width=".5"/>')
    svg.append(f'<rect x="{(x0 - .5) * s1:.1f}" y="{14 + (y0 - .5) * s1:.1f}" width="{13 * s1:.1f}" height="{13 * s1:.1f}" '
               f'fill="none" stroke="{TEAL}" stroke-width="1.2"/>')
    svg.append(f'<image href="../img/camera-geometry/opencv-chessboard-corner.png" x="{zx}" y="14" width="{zs:.1f}" height="{zs:.1f}" style="image-rendering:pixelated"/>')
    svg.append(f'<rect x="{zx}" y="14" width="{zs:.1f}" height="{zs:.1f}" fill="none" stroke="{TEAL}" stroke-width="1.2"/>')
    ix, iy = zpos(round(cx), round(cy)); sx, sy = zpos(cx, cy)
    svg.append(f'<rect x="{ix - zpx / 2:.1f}" y="{iy - zpx / 2:.1f}" width="{zpx:.1f}" height="{zpx:.1f}" fill="none" stroke="#ffffff" stroke-width="1" stroke-dasharray="2 1.5"/>')
    svg.append(f'<path d="M{sx - 6:.1f},{sy:.1f}h12M{sx:.1f},{sy - 6:.1f}v12" stroke="{ORANGE}" stroke-width="1.8"/>')
    svg.append(onphoto(zx + 4, 14 + zs - 16, 'sub-pixel corner', 6.8))
    svg.append(onphoto(zx + 4, 14 + zs - 6, f'x {cx:.2f}, y {cy:.2f}', 6.8))
    g2, _, c2 = out['fish']; s2 = pw / 640
    svg.append(f'<image href="../img/camera-geometry/opencv-fisheye-chessboard.jpg" x="{fx}" y="14" width="{pw}" height="{ph:.1f}"/>')
    for x, y in c2:
        svg.append(f'<circle cx="{fx + x * s2:.1f}" cy="{14 + y * s2:.1f}" r="1.9" fill="{ORANGE}" stroke="#ffffff" stroke-width=".5"/>')
    svg.append('</svg>')
    cap = ('<figcaption><b>Figure 12a</b> · Real calibration images. a) A printed 10 × 7 checkerboard seen through a normal '
           'lens; orange dots are the 54 inner corners found by OpenCV. b) One corner enlarged: the corner is the saddle '
           'point where the four squares meet, and its position is found from the grey-value gradients of the whole '
           'neighbourhood, so it lands between pixel centres (orange cross) rather than on the nearest pixel (dashed square). '
           'c) The same kind of board near the edge of a fisheye image: rows of corners that are straight on the board '
           'are visibly curved and the squares are compressed — exactly the information the distortion model needs, '
           'and exactly where detectors start to fail.'
           '<span class="g-credit">Images: a) <code>samples/data/left01.jpg</code> from <a href="https://github.com/opencv/opencv">OpenCV</a>, '
           'c) the input image of the omnidirectional calibration tutorial in <a href="https://github.com/opencv/opencv_contrib">opencv_contrib</a>; '
           'both Apache License 2.0. Corner detection (findChessboardCorners + cornerSubPix) and labels: ours.</span></figcaption>')
    (INS / 'real-12a.html').write_text('<!-- append: s-5-2 -->\n<figure id="f-12a" class="paper">' + ''.join(svg) + cap + '</figure>\n')


if __name__ == '__main__':
    main()
