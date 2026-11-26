import json, math
from pathlib import Path
from svglib import Svg, Timeline, C, KIND

HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments' / 'out'
CAL = json.loads((EXP / 'cal.json').read_text())
PIPE = json.loads((EXP / 'pipe.json').read_text())
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def img(s, uri, x, y, w, h, pixelated=False):
    st = ' style="image-rendering:pixelated"' if pixelated else ''
    s.raw(f'<image href="{uri}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"{st}/>')


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


def axes(s, x0, y0, w, h, xt, yt, xl, yl, fx, fy, xfmt=str, yfmt=str):
    """Plot frame with ticks; fx/fy map data -> svg."""
    s.rect(x0, y0, w, h, fill='none', stroke=C['line'], sw=0.8, rx=0)
    for v in xt:
        X = fx(v)
        s.line(X, y0 + h, X, y0 + h + 3, C['muted'], 0.7)
        s.text(X, y0 + h + 11, xfmt(v), size=6, fill=C['muted'])
    for v in yt:
        Y = fy(v)
        s.line(x0 - 3, Y, x0, Y, C['muted'], 0.7)
        s.line(x0, Y, x0 + w, Y, '#e6eaef', 0.5)
        s.text(x0 - 5, Y + 2, yfmt(v), size=6, anchor='end', fill=C['muted'])
    s.text(x0 + w / 2, y0 + h + 22, xl, size=6.4, fill=C['muted'])
    s.raw(f'<text x="{x0 - 30}" y="{y0 + h / 2}" font-size="6.4" fill="{C["muted"]}" text-anchor="middle" '
          f'font-family="Inter, system-ui, sans-serif" transform="rotate(-90 {x0 - 30} {y0 + h / 2})">{yl}</text>')


# ------------------------------------------------------------------ chapter 1
@fig('job')
def _():
    s = Svg(600, 250, 'f11', 'What an ISP engineer takes in, does and delivers')
    s.text(90, 16, 'Inputs', size=7.4, weight=600)
    s.text(300, 16, 'The work', size=7.4, weight=600)
    s.text(510, 16, 'Deliverables', size=7.4, weight=600)
    ins = [('Sensor + lens module', ['datasheet, register map, OTP']),
           ('SoC ISP + SDK', ['hardware blocks, 3A library']),
           ('Customer requirements', ['viewing KPIs, CV KPIs, regs']),
           ('Reference & lab', ['charts, light sources, scenes'])]
    for i, (t, r) in enumerate(ins):
        s.box(20, 26 + i * 54, 140, 44, t, r, kind='idle', size=6.2)
    work = [('1 Characterise the sensor', ['black level, noise, linearity, defects'], 'work'),
            ('2 Calibrate per design', ['shading, white points, CCMs'], 'run'),
            ('3 Tune the pipeline', ['NR, sharpness, tone, 3A, per gain/CCT'], 'run'),
            ('4 Validate', ['lab KPIs, scene regression, drives'], 'ok')]
    for i, (t, r, k) in enumerate(work):
        s.box(215, 26 + i * 54, 170, 44, t, r, kind=k, size=6.2)
        if i < 3:
            s.line(300, 70 + i * 54, 300, 80 + i * 54, C['teal'], 1.1, arrow='t')
        s.line(160, 48 + i * 54, 213, 48 + i * 54, C['muted'], 0.9, arrow='a')
    s.path('M385 210 C 410 210 410 48 386 48', C['amber'], 1.0, arrow='m', dash='3 2')
    s.text(418, 132, 'iterate', size=6, fill=C['amber_d'])
    outs = [('Tuning file(s)', ['one per sensor mode, versioned']),
            ('Calibration data', ['design-level + per-unit spec']),
            ('IQ report', ['KPI table vs targets']),
            ('Release notes', ['what changed, why, risks'])]
    for i, (t, r) in enumerate(outs):
        s.box(440, 26 + i * 54, 140, 44, t, r, kind='ok' if i == 0 else 'idle', size=6.2)
    s.line(385, 48, 438, 48, C['muted'], 0.9, arrow='a')
    s.line(385, 210, 438, 156, C['muted'], 0.9, arrow='a')
    s.line(385, 156, 438, 210, C['muted'], 0.9, arrow='a')
    s.line(385, 102, 438, 102, C['muted'], 0.9, arrow='a')
    s.text(300, 244, 'Steps 2-4 repeat for every sensor mode (linear / HDR, resolutions) and every platform the camera ships on.',
           size=6.2, fill=C['muted'])
    return s.render()


@fig('phases')
def _():
    s = Svg(600, 220, 'f12', 'Typical ISP tuning phases across a camera project timeline')
    lanes = ['Sensor bring-up', 'Characterisation', 'Calibration', 'Objective tuning', 'Subjective tuning',
             'Scene regression', 'Field drives', 'Freeze + release']
    t = Timeline(s, lanes, x0=110, y0=22, lane_h=16, gap=5, t0=0, t1=24, x1=585)
    t.seg(0, 0, 3, 'first image', kind='work')
    t.seg(1, 2, 5, 'BL, PTC, defects', kind='work')
    t.seg(2, 4, 8, 'LSC, AWB, CCM', kind='run')
    t.seg(3, 6, 13, 'charts in lab', kind='run')
    t.seg(4, 9, 17, 'scenes, panels', kind='run')
    t.seg(5, 8, 23, 'raw library re-run nightly', kind='wait')
    t.seg(6, 11, 21, 'day/night, tunnels, rain', kind='wait')
    t.seg(7, 18, 20, 'CV freeze', kind='ok')
    t.seg(7, 22, 24, 'SOP', kind='ok')
    for m, lab in ((4, 'B-sample'), (12, 'C-sample'), (20, 'D/PPAP')):
        t.mark(0, m, lab, color=C['violet'])
    t.axis([0, 4, 8, 12, 16, 20, 24], unit=' mo')
    s.text(345, 214, 'Months are indicative; the order and the overlaps are the point, not the durations.', size=6, fill=C['muted'])
    return s.render()


@fig('stages')
def _():
    s = Svg(600, 250, 'f13', 'One low-light raw frame processed stage by stage by a small reference ISP', svg_id='stg')
    s.raw('<style>#stg [data-step]:not(.on){opacity:0}</style>')
    names = [('raw', 'Raw mosaic after black level (brightened)'), ('lsc', 'After lens shading correction'),
             ('wb', 'After white balance gains (still a mosaic)'), ('demosaic', 'After demosaic (camera RGB)'),
             ('ccm', 'After colour correction matrix (sRGB primaries)'), ('nr', 'After luma + chroma noise reduction'),
             ('sharpen', 'After sharpening (final, with gamma)')]
    for i, (k, lab) in enumerate(names):
        s.g(step=str(i + 1))
        img(s, PIPE['stages'][k], 20, 20, 210, 210, pixelated=True)
        s.text(125, 244, lab, size=6.6, fill=C['ink'])
        s.end()
    s.rect(20, 20, 210, 210, fill='none', stroke=C['line'], sw=0.8, rx=0)
    chain = ['Black level', 'Lens shading', 'White balance', 'Demosaic', 'Colour matrix', 'Noise reduction', 'Sharpen + gamma']
    for i, c in enumerate(chain):
        y = 26 + i * 30
        s.box(270, y, 130, 22, None, (), kind='idle', size=6.6)
        s.g(step=' '.join(str(j) for j in range(i + 1, 8)))
        s.rect(270, y, 130, 22, fill=C['teal_bg'], stroke=C['teal'], sw=0.9, rx=4)
        s.end()
        s.text(335, y + 14, c, size=7, weight=600)
        if i < 6:
            s.line(335, y + 22, 335, y + 30, C['muted'], 0.8, arrow='a')
    notes = ['Green checkerboard: R and B pixels', 'Corners lifted to centre level', 'R, B scaled; grey becomes grey',
             'Full RGB, but muted, noisy colour', 'Saturated colours, more chroma noise', 'Smooth areas clean, edges kept',
             'Edges crisper, noise held back by coring']
    for i, n in enumerate(notes):
        s.g(step=str(i + 1))
        s.text(412, 26 + i * 30 + 14, n, size=6.3, anchor='start', fill=C['teal_d'])
        s.end()
    return s.render()


# ------------------------------------------------------------------ chapter 2
@fig('ptc')
def _():
    s = Svg(600, 250, 'f21', 'Photon transfer curve of the simulated sensor at gain 1 and gain 8')
    x0, y0, w, h = 70, 18, 330, 190
    fx = lambda v: x0 + (math.log10(v) - 0) / 4 * w
    fy = lambda v: y0 + h - (math.log10(v) - (-0.5)) / 4.5 * h
    axes(s, x0, y0, w, h, [1, 10, 100, 1000, 10000], [1, 10, 100, 1000],
         'mean signal above black level (DN)', 'temporal noise (DN rms)', fx, fy, lambda v: f'{v:g}', lambda v: f'{v:g}')
    for key, col, lab in (('ptc1', C['teal'], 'gain 1'), ('ptc8', C['amber'], 'gain 8')):
        pts = [(m, math.sqrt(v)) for m, v in CAL[key]['points'] if m > 1 and v > 0]
        s.path('M' + ' L'.join(f'{fx(m):.1f},{fy(n):.1f}' for m, n in pts), col, 1.3)
        for m, n in pts[::3]:
            s.circle(fx(m), fy(n), 1.6, fill=col, stroke=col, sw=0.5)
        rd = CAL[key]['read_dn']
        s.line(fx(1), fy(rd), fx(30), fy(rd), col, 0.8, dash='3 2')
        sat = CAL[key]['sat_dn']
        mx = max(n for m, n in pts)
        if key == 'ptc8':
            s.text(fx(sat) - 4, fy(mx) - 6, f'saturation {sat:.0f} DN (both gains)', size=6, anchor='end', fill=C['ink'])
    s.text(fx(1.2), fy(CAL['ptc1']['read_dn']) - 4, f"read floor {CAL['ptc1']['read_dn']:.1f} DN", size=6, anchor='start', fill=C['teal_d'])
    s.text(fx(1.2), fy(CAL['ptc8']['read_dn']) - 4, f"read floor {CAL['ptc8']['read_dn']:.1f} DN", size=6, anchor='start', fill=C['amber_d'])
    s.text(fx(120), fy(9), 'slope 1/2: shot noise', size=6, fill=C['muted'])
    p1, p8 = CAL['ptc1'], CAL['ptc8']
    s.box(420, 30, 170, 170, 'What the curve gives', [
        f"K = variance/mean slope", f"gain 1: {p1['K']:.3f} DN/e-", f"gain 8: {p8['K']:.2f} DN/e-", '',
        f"read noise {p1['read_dn']/p1['K']:.1f} / {p8['read_dn']/p8['K']:.1f} e-",
        f"full well (at peak) {p1['fw_e']:.0f} e-", f"dynamic range {p1['dr']:.0f} dB at gain 1",
        f"dynamic range {p8['dr']:.0f} dB at gain 8", '', 'All from flat-field pairs,', 'no knowledge of the sensor needed'],
        kind='idle', size=6.2, align='start')
    return s.render()


# ------------------------------------------------------------------ chapter 3
@fig('rawchain')
def _():
    s = Svg(600, 150, 'f31', 'Raw-domain blocks in order, with the calibration data each one needs')
    blocks = [('Decompand', 'PWL LUT', 'sensor datasheet'), ('Black level', 'offset per CFA', 'dark frames'),
              ('Defect pixels', 'static map + dynamic', 'dark/flat frames'), ('HDR merge', 'ratios, weights', 'exposure ratios'),
              ('Lens shading', 'gain mesh per CCT', 'flat fields'), ('WB gains', 'R, B gains', 'AWB per frame'),
              ('Raw NR', 'noise model', 'PTC per gain')]
    w = 78
    for i, (t, a, b) in enumerate(blocks):
        x = 8 + i * (w + 6)
        s.box(x, 22, w, 46, t, [a], kind='run', size=6.1)
        s.box(x, 92, w, 30, None, [b], kind='idle', size=5.9)
        s.line(x + w / 2, 90, x + w / 2, 70, C['amber'], 0.9, arrow='m', dash='2 2')
        if i < 6:
            s.line(x + w, 45, x + w + 6, 45, C['teal'], 1.0, arrow='t')
    s.text(300, 14, 'Raw (Bayer) domain: one colour per pixel, values still proportional to light', size=6.6, fill=C['ink'])
    s.text(300, 140, 'Bottom row: what you must measure before the block can be tuned. Order matters: each block assumes the ones before it worked.',
           size=6.1, fill=C['muted'])
    return s.render()


@fig('dpc')
def _():
    s = Svg(600, 200, 'f32', 'Defect pixel correction: hot pixels removed versus distant point lights destroyed, by threshold')
    x0, y0, w, h = 70, 20, 340, 140
    thr = [20, 80, 160, 320, 640]
    fx = lambda i: x0 + 20 + i * (w - 40) / 4
    fy = lambda v: y0 + h - v * h
    axes(s, x0, y0, w, h, [], [0, 0.25, 0.5, 0.75, 1], 'detection threshold above the brightest same-colour neighbour (DN)',
         'share of cases', fx, fy, yfmt=lambda v: f'{v*100:.0f} %')
    for i, t in enumerate(thr):
        s.text(fx(i), y0 + h + 11, str(t), size=6, fill=C['muted'])
    series = [(False, 'fixed', C['teal'], 'hot pixels removed, same-colour test', None),
              (False, 'damaged', C['red'], 'point lights destroyed, same-colour test', None),
              (True, 'fixed', C['teal'], 'hot pixels removed, + neighbour check', '4 2'),
              (True, 'damaged', C['red'], 'point lights destroyed, + neighbour check', '4 2')]
    for j, (nc, key, col, lab, dash) in enumerate(series):
        pts = [r[key] for r in PIPE['dpc'] if r['nc'] == nc]
        s.path('M' + ' L'.join(f'{fx(i):.1f},{fy(v):.1f}' for i, v in enumerate(pts)), col, 1.4, dash=dash)
        for i, v in enumerate(pts):
            s.circle(fx(i), fy(v), 1.8, fill=col, stroke=col)
        s.line(425, 40 + j * 20, 445, 40 + j * 20, col, 1.4, dash=dash)
        s.text(450, 42 + j * 20, lab, size=6, anchor='start')
    s.text(505, 140, '0.1 % hot pixels and 120 distant', size=6, fill=C['muted'])
    s.text(505, 149, 'lights in a 30 e- night scene', size=6, fill=C['muted'])
    return s.render()


@fig('lsc')
def _():
    s = Svg(600, 218, 'f33', 'Lens shading: measured luminance gain map and the effect of correction strength')
    g = CAL['lsc']['lum_gain']
    gy, gx = len(g), len(g[0])
    cw, ch = 14, 14
    x0, y0 = 20, 30
    gmax = max(max(r) for r in g)
    for j in range(gy):
        for i in range(gx):
            v = (g[j][i] - 1) / (gmax - 1)
            r, gg, b = int(255 - 60 * v), int(250 - 150 * v), int(240 - 200 * v)
            s.rect(x0 + i * cw, y0 + j * ch, cw, ch, fill=f'rgb({r},{gg},{b})', stroke='none', rx=0)
    for (j, i) in ((0, 0), (gy // 2, gx // 2)):
        s.text(x0 + i * cw + cw / 2, y0 + j * ch + 9.5, f'{g[j][i]:.2f}', size=5.6)
    s.text(x0 + gx * cw / 2, 20, f'Luminance gain map, {gx} x {gy} cells (max {gmax:.2f})', size=6.4)
    s.text(x0 + gx * cw / 2, y0 + gy * ch + 12, 'measured from 4 averaged flat fields under D65', size=6, fill=C['muted'])
    sw = CAL['lsc']['sweep']
    bx0, by0, bw, bh = 300, 30, 280, 130
    s.text(bx0 + bw / 2, 20, 'Correction strength on a dark flat (5 % of full scale)', size=6.4)
    for i, r in enumerate(sw):
        x = bx0 + 18 + i * 66
        hb = r['corner_rel'] * 100
        s.rect(x, by0 + bh - hb, 22, hb, fill=C['teal_bg'], stroke=C['teal'], rx=0)
        hn = r['corner_noise_rel'] * 50
        s.rect(x + 24, by0 + bh - hn, 22, hn, fill=C['red_bg'], stroke=C['red'], rx=0)
        s.text(x + 11, by0 + bh - hb - 3, f"{r['corner_rel']*100:.0f}%", size=5.8, fill=C['teal_d'])
        s.text(x + 35, by0 + bh - hn - 3, f"x{r['corner_noise_rel']:.2f}", size=5.8, fill=C['red'])
        s.text(x + 23, by0 + bh + 11, f"strength {r['s']:.1f}", size=6)
    s.line(bx0, by0 + bh, bx0 + bw, by0 + bh, C['line'], 0.8)
    s.rect(bx0 + 10, by0 + bh + 22, 8, 8, fill=C['teal_bg'], stroke=C['teal'], rx=0)
    s.text(bx0 + 22, by0 + bh + 29, 'corner brightness vs centre', size=6, anchor='start')
    s.rect(bx0 + 140, by0 + bh + 22, 8, 8, fill=C['red_bg'], stroke=C['red'], rx=0)
    s.text(bx0 + 152, by0 + bh + 29, 'corner noise vs centre noise', size=6, anchor='start')
    return s.render()


@fig('noisemodel')
def _():
    s = Svg(600, 190, 'f34', 'A noise filter driven by the noise model: the threshold follows the expected noise at each brightness')
    x0, y0, w, h = 70, 18, 330, 130
    K, rd = CAL['ptc1']['K'], CAL['ptc1']['read_dn']
    fx = lambda v: x0 + v / 3800 * w
    sig = lambda m: math.sqrt(rd ** 2 + K * m)
    fy = lambda v: y0 + h - v / 45 * h
    axes(s, x0, y0, w, h, [0, 1000, 2000, 3000], [0, 10, 20, 30, 40], 'signal above black (DN, gain 1)', 'noise sigma (DN)', fx, fy)
    xs = [i * 40 for i in range(95)]
    s.path('M' + ' L'.join(f'{fx(m):.1f},{fy(sig(m)):.1f}' for m in xs), C['teal'], 1.5)
    s.path('M' + ' L'.join(f'{fx(m):.1f},{fy(1.0 * sig(m)):.1f}' for m in xs), C['teal'], 0)
    s.path('M' + ' L'.join(f'{fx(m):.1f},{fy(min(44, 2.0 * sig(m))):.1f}' for m in xs), C['amber'], 1.1, dash='4 2')
    s.path('M' + ' L'.join(f'{fx(m):.1f},{fy(12):.1f}' for m in xs), C['red'], 1.1, dash='2 2')
    s.text(fx(3000), fy(sig(3000)) + 10, 'measured sigma(I)', size=6, fill=C['teal_d'])
    s.text(fx(2600), fy(44) + 10, 'threshold = 2 x sigma(I) (capped)', size=6, fill=C['amber_d'])
    s.text(fx(600), fy(12) - 4, 'fixed threshold', size=6, fill=C['red'])
    s.box(420, 24, 170, 120, 'Why a curve, not a number', [
        'A fixed threshold smooths', 'too little in bright areas (noise', 'above it survives) and too much', 'in dark areas (detail below it',
        'is erased). The ISP stores sigma(I)', 'as a small LUT per gain, measured', 'from the PTC; tuning scales it.'], kind='idle', size=6.1, align='start')
    return s.render()


# ------------------------------------------------------------------ chapter 4
@fig('locus')
def _():
    s = Svg(600, 240, 'f41', 'White points of the simulated camera in the R/G, B/G plane: the locus AWB searches along')
    x0, y0, w, h = 70, 16, 300, 190
    fx = lambda v: x0 + (v - 0.4) / 0.8 * w
    fy = lambda v: y0 + h - (v - 0.3) / 0.7 * h
    axes(s, x0, y0, w, h, [0.4, 0.6, 0.8, 1.0, 1.2], [0.3, 0.5, 0.7, 0.9], 'R / G (raw, black subtracted)', 'B / G', fx, fy,
         lambda v: f'{v:.1f}', lambda v: f'{v:.1f}')
    loc = CAL['locus']
    pts = ' L'.join(f'{fx(rg):.1f},{fy(bg):.1f}' for _, rg, bg in loc)
    s.path('M' + pts, C['amber'], 7, dash=None) if False else None
    s.raw(f'<path d="M{pts}" fill="none" stroke="{C["amber_bg"]}" stroke-width="14" stroke-linecap="round"/>')
    s.path('M' + pts, C['amber'], 1.3)
    for cct, rg, bg in loc:
        if cct in (2300, 2856, 4000, 5000, 6500, 9000):
            s.circle(fx(rg), fy(bg), 1.7, fill=C['amber'], stroke=C['amber'])
            s.text(fx(rg) + 6, fy(bg) - 5, f'{cct} K', size=5.8, anchor='start', fill=C['amber_d'])
    for n, (rg, bg) in CAL['named_wp'].items():
        if n == 'FL11':
            s.circle(fx(rg), fy(bg), 2.4, fill=C['violet'], stroke=C['violet'])
            s.text(fx(rg) - 6, fy(bg) + 10, 'TL84 (F11)', size=5.8, anchor='end', fill=C['violet'])
    s.text(fx(0.95), fy(0.82), 'grey zone (tolerance band)', size=6, fill=C['amber_d'])
    named = CAL['named_wp']
    rows = [f"{n:4s} R/G {rg:.2f}  B/G {bg:.2f}" for n, (rg, bg) in named.items()]
    s.box(390, 24, 200, 150, 'Calibrated white points', rows + ['', 'WB gains are the inverses:', f"D65: R x{1/named['D65'][0]:.2f}, B x{1/named['D65'][1]:.2f}",
                                                             f"A:   R x{1/named['A'][0]:.2f}, B x{1/named['A'][1]:.2f}"],
          kind='idle', size=6.1, align='start')
    s.text(300, 234, 'Fluorescent light sits off the blackbody/daylight curve (green-shifted), so AWB needs it as an extra reference point.',
           size=6, fill=C['muted'])
    return s.render()


@fig('awb')
def _():
    s = Svg(600, 200, 'f42', 'Angular error of three AWB algorithms on four scenes under D65')
    x0, y0, w, h = 60, 18, 400, 140
    scenes = ['chart', 'foliage', 'red bus', 'no grey']
    algs = [('grey world', C['muted']), ('max RGB', C['violet']), ('grey search', C['teal'])]
    fy = lambda v: y0 + h - v / 32 * h
    axes(s, x0, y0, w, h, [], [0, 5, 10, 20, 30], '', 'angular error (degrees)', lambda v: v, fy)
    for i, sc in enumerate(scenes):
        e = CAL['awb'][f'{sc}|D65']
        for j, (a, col) in enumerate(algs):
            x = x0 + 20 + i * 98 + j * 22
            v = e[a]
            s.rect(x, fy(v), 18, y0 + h - fy(v), fill=col, stroke='none', rx=0)
            s.text(x + 9, fy(v) - 3, f'{v:.1f}', size=5.7)
        s.text(x0 + 20 + i * 98 + 31, y0 + h + 11, sc, size=6.4)
    for j, (a, col) in enumerate(algs):
        s.rect(480, 40 + j * 18, 9, 9, fill=col, stroke='none', rx=0)
        s.text(494, 48 + j * 18, a, size=6.2, anchor='start')
    s.text(530, 118, 'about 3 degrees is', size=6, fill=C['muted'])
    s.text(530, 127, 'already a visible cast', size=6, fill=C['muted'])
    s.line(x0, fy(3), x0 + w, fy(3), C['red'], 0.8, dash='3 2')
    return s.render()


@fig('ccmpatches')
def _():
    s = Svg(600, 222, 'f43', 'ColorChecker patches: reference colour, after white balance only, after the fitted CCM')
    import colour
    tgt = CAL['ccm']['target']; wb = CAL['ccm']['wbonly']; cc = CAL['ccm']['cam']
    dw, dc = CAL['ccm']['de_wb'], CAL['ccm']['de_ccm']
    def hexc(rgb):
        e = [max(0.0, min(1.0, v)) for v in rgb]
        e = [12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in e]
        return '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in e)
    pw, ph = 90, 40
    for i in range(24):
        r, c = divmod(i, 6)
        x, y = 20 + c * (pw + 6), 20 + r * (ph + 6)
        s.rect(x, y, pw / 3, ph, fill=hexc(tgt[i]), stroke='none', rx=0)
        s.rect(x + pw / 3, y, pw / 3, ph, fill=hexc(wb[i]), stroke='none', rx=0)
        s.rect(x + 2 * pw / 3, y, pw / 3, ph, fill=hexc(cc[i]), stroke='none', rx=0)
        s.rect(x, y + ph, pw, 0.01, fill='none', stroke='none', rx=0)
        s.text(x + pw / 2 + pw / 6, y + ph - 3, f'{dc[i]:.1f}', size=5.6, fill='#ffffff' if tgt[i][1] < 0.25 else C['ink'])
        s.text(x + pw / 2 - pw / 6 + 0.5, y + ph - 3, f'{dw[i]:.1f}', size=5.6, fill='#ffffff' if tgt[i][1] < 0.25 else C['ink'])
    import statistics
    s.text(300, 216, f'Each patch: reference | WB only (dE00 shown, mean {statistics.mean(dw):.1f}) | WB + CCM (mean {statistics.mean(dc):.2f})',
           size=6.3, fill=C['muted'])
    return s.render()


@fig('ccmtrade')
def _():
    s = Svg(600, 200, 'f44', 'Colour accuracy versus noise amplification when the CCM is blended toward identity')
    x0, y0, w, h = 70, 18, 330, 140
    tr = CAL['ccm']['trade']
    fx = lambda v: x0 + (v - 1.0) / 0.9 * w
    fy = lambda v: y0 + h - v / 7 * h
    axes(s, x0, y0, w, h, [1.0, 1.2, 1.4, 1.6, 1.8], [0, 2, 4, 6], 'mean noise gain of the CCM rows', 'mean dE00 on the 24 patches', fx, fy,
         lambda v: f'{v:.1f}', lambda v: f'{v:g}')
    s.path('M' + ' L'.join(f"{fx(t['ng']):.1f},{fy(t['de']):.1f}" for t in tr), C['teal'], 1.4)
    for t in tr:
        if round(t['alpha'] * 10) % 2 == 0:
            s.circle(fx(t['ng']), fy(t['de']), 2, fill=C['teal'], stroke=C['teal'])
            s.text(fx(t['ng']) + 5, fy(t['de']) - 4, f"a={t['alpha']:.1f}", size=5.8, anchor='start', fill=C['teal_d'])
    s.box(420, 24, 170, 130, 'Reading the curve', [
        'a = 0: identity, no extra noise,', 'but colours are wrong (WB only).', 'a = 1: least-error CCM; noise in', 'each channel grows ~1.7x.',
        'a > 1 overshoots: more noise', 'and worse colour.', 'Low-light CCMs are often', 'blended toward identity.'], kind='idle', size=6.1, align='start')
    return s.render()


# ------------------------------------------------------------------ chapter 5
@fig('demosaic')
def _():
    s = Svg(600, 250, 'f51', 'Demosaicing a zone plate and a striped flag crop with three algorithms (noise-free input)')
    D = PIPE['demosaic']
    cols = ['truth', 'bilinear', 'malvar', 'menon']
    labs = ['reference', 'bilinear', 'Malvar-He-Cutler', 'Menon (directional)']
    for j, c in enumerate(cols):
        x = 20 + j * 145
        s.text(x + 60, 14, labs[j], size=6.6, weight=600 if j else 400)
        for i, row in enumerate(('zone', 'flag')):
            y = 22 + i * 112
            img(s, D[f'{row}|{c}']['img'], x, y, 120, 100, pixelated=True)
            s.rect(x, y, 120, 100, fill='none', stroke=C['line'], sw=0.6, rx=0)
            if c != 'truth':
                d = D[f'{row}|{c}']
                t = f"PSNR {d['psnr']:.1f} dB" + (f", false colour {d['false_colour']*255:.0f}" if row == 'zone' else '')
                s.text(x + 60, y + 108, t, size=5.8, fill=C['muted'])
    return s.render()


FIGS['nrsh-plot'] = None   # filled below (needs images in JS)


@fig('nrsh')
def _():
    s = Svg(600, 170, 'f52', 'Noise reduction and sharpening on a low-light test target: slanted edge, flat patch, low-contrast texture')
    s.raw('<image id="nrsh-img" x="20" y="10" width="300" height="150" preserveAspectRatio="none" style="image-rendering:pixelated"/>')
    s.rect(20, 10, 300, 150, fill='none', stroke=C['line'], sw=0.6, rx=0)
    s.text(95, 168, 'slanted edge', size=6, fill=C['muted'])
    s.text(245, 46, 'flat patch', size=6, fill='#ffffff')
    s.text(245, 120, 'texture', size=6, fill='#ffffff')
    s.raw('<g id="nrsh-dyn"></g>')
    return s.render()


# ------------------------------------------------------------------ chapter 6
@fig('tm')
def _():
    out = {}
    T = PIPE['tm']
    keys = ['expose window', 'expose room', 'global log curve', 'local, Gaussian base', 'local, edge-aware base']
    for i, k in enumerate(keys):
        s = Svg(600, 250, f'f61t{i}', f'HDR scene rendered with: {k}')
        img(s, T[k]['img'], 20, 10, 320, 240)
        t = T[k]
        s.box(360, 20, 220, 120, k, [f"room mean level {t['m_room']*255:.0f} / 255",
                                       f"local contrast in room {t['c_room']*255:.1f}", f"local contrast in window {t['c_win']*255:.1f}",
                                       f"wall next to window vs further: {t['halo']*255:+.0f}"], kind='idle', size=6.4, align='start')
        out[k] = s.render()
    return out


FIGS.update({f'tm-{i}': v for i, v in enumerate(FIGS.pop('tm').values())})


# ------------------------------------------------------------------ chapter 7
@fig('loop3a')
def _():
    s = Svg(600, 200, 'f71', 'The 3A control loop: statistics from frame n set the sensor for frame n+2')
    s.box(20, 70, 90, 50, 'Sensor', ['exposure, gain'], kind='work', size=6.4)
    s.box(140, 70, 90, 50, 'ISP pipeline', ['WB gains, CCM, LTM'], kind='run', size=6.4)
    s.box(260, 70, 90, 50, 'Statistics', ['zone sums, histograms'], kind='idle', size=6.4)
    s.box(380, 70, 100, 50, '3A algorithms', ['AE, AWB (, AF)', 'on CPU/MCU/DSP'], kind='run', size=6.4)
    s.line(110, 95, 138, 95, C['teal'], 1.1, arrow='t')
    s.line(230, 95, 258, 95, C['teal'], 1.1, arrow='t')
    s.line(350, 95, 378, 95, C['teal'], 1.1, arrow='t')
    s.path('M430 70 C 430 30 65 30 65 68', C['amber'], 1.1, arrow='m')
    s.text(250, 30, 'new exposure/gain over I2C: lands 1-2 frames later (sensor pipeline)', size=6.2, fill=C['amber_d'])
    s.path('M430 120 C 430 160 185 160 185 122', C['violet'], 1.1, arrow='m')
    s.text(310, 168, 'WB gains / CCM / tone: next frame', size=6.2, fill=C['violet'])
    s.box(500, 60, 90, 70, 'Outputs', ['viewing stream', 'CV stream', 'metadata (exp.,', 'gain, CCT, lux)'], kind='ok', size=6.1)
    s.line(480, 95, 498, 95, C['muted'], 0.9, arrow='a')
    s.text(300, 192, 'Delay in the loop is why AE must be damped: a full correction every frame overshoots.', size=6.2, fill=C['muted'])
    return s.render()


FIGS['ae-plot'] = dyn(600, 210, 'f72', 'Auto-exposure response to a tunnel exit: luma per frame for the chosen speed and sensor delay', 'ae-dyn')


@fig('antibanding')
def _():
    s = Svg(600, 170, 'f73', 'Mains flicker and exposure: integrating a whole number of light cycles removes banding')
    x0, x1, yb = 30, 570, 110
    per = 54  # px per 10 ms (100 Hz light from 50 Hz mains)
    pts = []
    for i in range(0, x1 - x0 + 1, 3):
        t = i / per
        pts.append(f'{x0 + i},{yb - 70 * abs(math.sin(math.pi * t)) ** 1.0:.1f}')
    s.path('M' + ' L'.join(pts), C['amber'], 1.2)
    s.text(x0, 30, 'light output of a 50 Hz lamp: 100 Hz ripple', size=6.2, anchor='start', fill=C['amber_d'])
    s.rect(x0 + 20, yb + 10, per * 1.4, 12, fill=C['red_bg'], stroke=C['red'], rx=2)
    s.text(x0 + 20 + per * 0.7, yb + 18.5, '14 ms: rows see 1.4 cycles', size=5.8, fill=C['red'])
    s.rect(x0 + 200, yb + 10, per * 2, 12, fill=C['green_bg'], stroke=C['green'], rx=2)
    s.text(x0 + 200 + per, yb + 18.5, '20 ms: exactly 2 cycles', size=5.8, fill=C['green_d'])
    s.rect(x0 + 360, yb + 10, per * 1, 12, fill=C['green_bg'], stroke=C['green'], rx=2)
    s.text(x0 + 360 + per / 2, yb + 18.5, '10 ms', size=5.8, fill=C['green_d'])
    s.text(300, 150, 'With a rolling shutter each row starts later; if the exposure is not a multiple of 10 ms (50 Hz) or 8.33 ms (60 Hz),',
           size=6.1, fill=C['muted'])
    s.text(300, 160, 'rows integrate different amounts of light and dark bands roll through the image. LED PWM lights need LFM instead.',
           size=6.1, fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ chapter 8
@fig('order')
def _():
    s = Svg(600, 200, 'f81', 'Tuning order: what each step depends on')
    nodes = {'BL': (60, 40, 'Black level'), 'NOISE': (60, 110, 'Noise profile'), 'DPC': (60, 170, 'Defect map'),
             'LSC': (190, 40, 'Lens shading'), 'AWB': (310, 40, 'AWB white points'), 'CCM': (430, 40, 'CCMs'),
             'NR': (190, 140, 'Noise reduction'), 'SH': (310, 140, 'Sharpening'), 'TONE': (430, 140, 'Tone / LTM'),
             'AE': (540, 90, 'AE targets'), }
    for k, (x, y, t) in nodes.items():
        s.box(x - 50, y - 14, 100, 28, t, (), kind='run' if k in ('BL', 'NOISE', 'DPC', 'LSC') else 'work', size=6.5)
    edges = [('BL', 'LSC'), ('LSC', 'AWB'), ('AWB', 'CCM'), ('BL', 'NOISE'), ('NOISE', 'NR'), ('NR', 'SH'), ('SH', 'TONE'),
             ('CCM', 'TONE'), ('TONE', 'AE'), ('CCM', 'NR'), ('NOISE', 'DPC')]
    for a, b in edges:
        xa, ya, _ = nodes[a]; xb, yb, _ = nodes[b]
        if ya == yb:
            s.line(xa + 50, ya, xb - 50, yb, C['teal'], 1.0, arrow='t')
        elif xa == xb:
            s.line(xa, ya + 14, xb, yb - 14, C['teal'], 1.0, arrow='t')
        else:
            s.line(xa + (40 if xb > xa else -40), ya + (14 if yb > ya else -14), xb + (-40 if xb > xa else 40), yb + (-14 if yb > ya else 14),
                   C['teal'], 1.0, arrow='t')
    s.text(300, 194, 'Calibration (dark blue) is measured; tuning (orange) is chosen. Change anything upstream and re-check everything downstream.',
           size=6.2, fill=C['muted'])
    return s.render()


@fig('triggers')
def _():
    s = Svg(600, 220, 'f82', 'Parameter sets indexed by gain and colour temperature, with interpolation between them')
    x0, y0, w, h = 80, 20, 330, 160
    gains = [1, 2, 4, 8, 16, 32]
    ccts = [2800, 4000, 5000, 6500]
    fx = lambda i: x0 + i * w / 5
    fy = lambda j: y0 + h - j * h / 3
    s.rect(x0, y0, w, h, fill='none', stroke=C['line'], rx=0)
    for i, g in enumerate(gains):
        s.line(fx(i), y0, fx(i), y0 + h, '#e6eaef', 0.6)
        s.text(fx(i), y0 + h + 11, f'{g}x', size=6, fill=C['muted'])
    for j, c in enumerate(ccts):
        s.line(x0, fy(j), x0 + w, fy(j), '#e6eaef', 0.6)
        s.text(x0 - 6, fy(j) + 2, f'{c} K', size=6, anchor='end', fill=C['muted'])
    for i in range(6):
        for j in range(4):
            s.circle(fx(i), fy(j), 3, fill=C['teal_bg'], stroke=C['teal'])
    px, py = fx(2.6), fy(1.4)
    s.rect(fx(2), fy(2), fx(3) - fx(2), fy(1) - fy(2), fill=C['amber_bg'], stroke=C['amber'], rx=0)
    for (i, j) in ((2, 1), (3, 1), (2, 2), (3, 2)):
        s.circle(fx(i), fy(j), 3.5, fill=C['amber'], stroke=C['amber_d'])
    s.circle(px, py, 3.5, fill=C['red'], stroke=C['red'])
    s.text(px + 6, py - 5, 'current frame: 6.1x, 4560 K', size=6, anchor='start', fill=C['red'])
    s.text(x0 + w / 2, y0 + h + 24, 'total gain (analog x digital) or lux index; vendors name the regions "triggers"', size=6.2, fill=C['muted'])
    s.box(430, 26, 160, 150, 'What lives on which axis', ['gain/lux axis:', ' NR strength, sharpening,', ' CCM saturation, LTM,', ' black level, DPC',
                                                         'CCT axis:', ' CCM, lens shading,', ' AWB weights',
                                                         'Interpolate between the 4 nearest', 'sets; hysteresis stops flicker.'],
          kind='idle', size=6.1, align='start')
    return s.render()


@fig('regress')
def _():
    s = Svg(600, 170, 'f83', 'Regression loop: a raw library re-processed by the bit-exact ISP model after every tuning change')
    s.box(20, 50, 100, 60, 'Raw library', ['lab charts + scenes', 'drive clips, metadata'], kind='idle', size=6.1)
    s.box(150, 50, 110, 60, 'ISP simulator', ['bit-exact C model', '+ tuning file under test'], kind='run', size=6.1)
    s.box(290, 50, 100, 60, 'Metrics', ['SNR, SFR, dE, DR', 'CV KPIs (mAP, recall)'], kind='work', size=6.1)
    s.box(420, 50, 80, 60, 'Gate', ['within limits', 'vs baseline?'], kind='wait', size=6.1)
    s.box(520, 25, 70, 40, 'Release', ['tag + notes'], kind='ok', size=6.1)
    s.box(520, 95, 70, 40, 'Review', ['diff images'], kind='bad', size=6.1)
    for a, b in ((120, 148), (260, 288), (390, 418)):
        s.line(a, 80, b, 80, C['teal'], 1.1, arrow='t')
    s.line(500, 70, 518, 48, C['green'], 1.0, arrow='g')
    s.line(500, 90, 518, 112, C['red'], 1.0, arrow='r')
    s.path('M555 137 C 555 150 205 150 205 114', C['muted'], 0.9, dash='3 2', arrow='a')
    s.text(380, 160, 'fix the tuning, never only the threshold', size=6, fill=C['muted'])
    s.text(300, 16, 'The same raw frames every night: a change in output can only come from the tuning or the code.', size=6.3, fill=C['ink'])
    return s.render()


# ------------------------------------------------------------------ chapter 9 / 10 / 11
@fig('qcom')
def _():
    s = Svg(600, 230, 'f91', 'Qualcomm Spectra camera path and where Chromatix tuning data enters (public information)')
    s.box(20, 30, 80, 40, 'Sensor', ['CSI-2 / SerDes'], kind='work', size=6.2)
    s.box(130, 30, 100, 40, 'IFE / IFE-lite', ['front end, stats'], kind='run', size=6.2)
    s.box(260, 30, 100, 40, 'BPS', ['Bayer processing'], kind='run', size=6.2)
    s.box(390, 30, 100, 40, 'IPE', ['YUV processing'], kind='run', size=6.2)
    s.box(510, 30, 80, 40, 'Consumers', ['display, encoder,', 'CV / NPU'], kind='ok', size=6.0)
    for a, b in ((100, 128), (230, 258), (360, 388), (490, 508)):
        s.line(a, 50, b, 50, C['teal'], 1.1, arrow='t')
    s.path('M180 30 C 180 12 440 12 440 28', C['teal'], 0.9, arrow='t', dash='3 2')
    s.text(310, 10, 'video path can skip BPS', size=5.8, fill=C['teal_d'])
    s.box(130, 100, 230, 46, 'Camera software (CamX / CHI on Android/Linux)', ['pipelines, 3A (AEC, AWB, AF), tuning lookup by triggers'],
          kind='idle', size=6.1)
    s.line(245, 100, 245, 72, C['muted'], 0.9, arrow='a')
    s.box(390, 100, 200, 46, 'Tuning binaries', ['com.qti.tuned.<sensor>.bin', 'com.qti.sensormodule.<sensor>.bin'], kind='ok', size=6.0)
    s.line(390, 123, 362, 123, C['muted'], 0.9, arrow='a')
    s.box(20, 170, 170, 46, 'Chromatix (PC tool)', ['Developer Edition / Chromatix 7', 'XML parameters per module'], kind='work', size=6.1)
    s.box(215, 170, 170, 46, 'Raw captures', ['charts and scenes, per', 'illuminant and light level'], kind='idle', size=6.1)
    s.line(215, 193, 192, 193, C['muted'], 0.9, arrow='a')
    s.path('M105 170 C 105 150 470 160 470 148', C['amber'], 1.0, arrow='m')
    s.text(470, 200, 'Modules carry versions, e.g. cc13, gamma15, lsc34', size=5.9, fill=C['muted'])
    s.text(470, 210, '(per an open-source converter; verify on your SDK)', size=5.9, fill=C['muted'])
    return s.render()


@fig('ti')
def _():
    s = Svg(600, 240, 'f101', 'TI Jacinto/AM6xA VPAC with the VISS blocks and the DCC tuning flow')
    blocks = [('RAWFE', ['decompand, WDR merge,', 'DPC, LSC, WB, H3A']), ('NSF4', ['raw noise filter']), ('FCP', ['CFA interp. (CFAI),', 'CCM, gamma, RGB->YUV']),
              ('GLBCE', ['global/local', 'contrast']), ('EE', ['edge enhancer'])]
    s.rect(14, 20, 420, 70, fill=C['navy_bg'], stroke=C['line'], rx=6)
    s.text(224, 32, 'VISS (Vision Imaging Subsystem)', size=6.6, weight=600)
    for i, (t, r) in enumerate(blocks):
        x = 22 + i * 82
        s.box(x, 38, 76, 44, t, r, kind='run', size=5.9)
        if i < 4:
            s.line(x + 76, 60, x + 82, 60, C['teal'], 1.0, arrow='t')
    s.box(450, 30, 60, 50, 'LDC', ['dewarp'], kind='work', size=6.0)
    s.box(525, 30, 65, 50, 'MSC', ['multi-scaler', 'pyramids'], kind='work', size=6.0)
    s.line(434, 55, 448, 55, C['teal'], 1.0, arrow='t')
    s.line(510, 55, 523, 55, C['teal'], 1.0, arrow='t')
    flow = [('1 Sensor driver', ['in SDK, streams raw']), ('2 Default profile', ['config -> XML ->', 'dcc_viss.bin, dcc_2a.bin']),
            ('3 Capture raw', ['ColorChecker under', 'D65, D50, TL84, A']), ('4 Tuning tool', ['plug-ins: BLC, H3A,', 'AWB, CCM, NSF4, EE...']),
            ('5 Export + rebuild', ['XML per plug-in ->', 'generate_dcc.sh']), ('6 Live tuning', ['send DCC to the', 'board, no restart'])]
    for i, (t, r) in enumerate(flow):
        x = 14 + i * 98
        s.box(x, 130, 90, 50, t, r, kind='idle' if i != 3 else 'ok', size=5.9)
        if i < 5:
            s.line(x + 90, 155, x + 98, 155, C['muted'], 0.9, arrow='a')
    s.path('M545 180 C 545 220 300 220 300 182', C['amber'], 1.0, arrow='m', dash='3 2')
    s.text(420, 226, 'iterate per plug-in', size=6, fill=C['amber_d'])
    s.text(300, 116, 'Tuning flow (TI app notes SPRAD86A for AM6xA, SPRACU7A for TDA4VM)', size=6.4)
    return s.render()


@fig('ctt')
def _():
    s = Svg(600, 200, 'f111', 'Running the open Raspberry Pi camera tuning tool on the simulated captures')
    s.box(20, 30, 140, 120, 'Input DNGs (15)', ['ColorChecker at 2856, 4000,', '5003, 6504 K, 1000 lux:', ' <CCT>k_<lux>l.dng', '',
                                                  'flat fields per CCT:', ' alsc_<CCT>k_<n>.dng', '', 'dark frames: dark_<n>.dng'], kind='idle', size=6.0, align='start')
    s.box(200, 30, 170, 120, 'ctt -t pisp -i dng/', ['finds the chart (template match)', 'black level from darks', 'ALSC tables from flats',
                                                    'noise + GEQ from grey patches', 'lux reference', 'AWB CT curve from greys', 'CCM per CCT (dE optimised)'],
          kind='run', size=6.0, align='start')
    s.box(410, 30, 170, 120, 'simcam_pisp.json', ['16 algorithm blocks:', 'rpi.black_level 4096 (16-bit)', 'rpi.awb ct_curve, 4 points',
                                                   'rpi.alsc 32x32 tables per CCT', 'rpi.ccm 4 matrices', 'rpi.noise, rpi.geq, rpi.lux',
                                                   '+ defaults: agc, contrast, ...'], kind='ok', size=6.0, align='start')
    s.line(160, 90, 198, 90, C['teal'], 1.1, arrow='t')
    s.line(370, 90, 408, 90, C['teal'], 1.1, arrow='t')
    s.text(300, 175, 'CCM fit reported by the tool: mean dE 23-25 before -> 1.3-2.0 after; max 33-37 -> 2.8-6.0', size=6.3, fill=C['muted'])
    s.text(300, 187, 'The defaults it copies (AGC, contrast, sharpening) are exactly what a tuning engineer then tunes by hand.', size=6.3, fill=C['muted'])
    return s.render()


# ------------------------------------------------------------------ chapter 12 / 13
@fig('lab')
def _():
    s = Svg(600, 260, 'f121', 'A camera IQ lab seen from above (not to scale)')
    s.rect(10, 10, 580, 240, fill='#fbfbfc', stroke=C['ink'], sw=1.0, rx=0)
    s.text(300, 24, 'Dark room: black walls and ceiling, no windows, light-tight door, stable 23 C', size=6.4)
    s.rect(30, 40, 200, 90, fill=C['grey_bg'], stroke=C['line'], rx=2)
    s.text(130, 52, 'Reflective chart wall', size=6.4, weight=600)
    s.rect(70, 60, 120, 50, fill='#ffffff', stroke=C['line'], rx=0)
    s.text(130, 88, 'chart on a frame', size=6, fill=C['muted'])
    s.box(30, 140, 60, 36, 'Lamp', ['45 deg'], kind='work', size=6)
    s.box(170, 140, 60, 36, 'Lamp', ['45 deg'], kind='work', size=6)
    s.line(90, 150, 110, 112, C['amber'], 0.8, arrow='m', dash='2 2')
    s.line(170, 150, 150, 112, C['amber'], 0.8, arrow='m', dash='2 2')
    s.box(105, 200, 50, 30, 'Camera', ['on rail'], kind='run', size=6)
    s.line(130, 200, 130, 132, C['teal'], 0.9, arrow='t', dash='3 2')
    s.text(124, 194, 'chart fills ~1/3 of frame', size=5.8, anchor='end', fill=C['teal_d'])
    s.box(260, 40, 120, 60, 'Light booth', ['D65, TL84, A, CWF,', 'horizon; ColorChecker'], kind='idle', size=6.1)
    s.box(260, 115, 120, 50, 'Uniform source', ['integrating sphere or', 'flat LED panel'], kind='idle', size=6.1)
    s.box(260, 180, 120, 50, 'Transmissive HDR', ['backlit charts, DC LED,', 'flicker LED (PWM)'], kind='idle', size=6.1)
    s.box(400, 40, 170, 60, 'Instruments', ['lux meter, spectroradiometer/', 'chroma meter, luminance meter'], kind='ok', size=6.1)
    s.box(400, 115, 170, 50, 'Climate chamber', ['-40 to +105 C: black level,', 'hot pixels, focus shift'], kind='wait', size=6.1)
    s.box(400, 180, 170, 50, 'Capture PC + target board', ['raw capture, tuning tool,', 'analysis software'], kind='run', size=6.1)
    return s.render()


@fig('sfr')
def _():
    s = Svg(600, 200, 'f131', 'Measured slanted-edge SFR of the test target for four processing settings')
    import numpy as np, sys
    sys.path.insert(0, str(HERE / 'experiments'))
    x0, y0, w, h = 70, 16, 340, 140
    fx = lambda v: x0 + v / 0.5 * w
    fy = lambda v: y0 + h - v / 1.6 * h
    axes(s, x0, y0, w, h, [0, 0.1, 0.2, 0.3, 0.4, 0.5], [0, 0.5, 1.0, 1.5], 'spatial frequency (cycles/pixel; 0.5 = Nyquist)', 'SFR (MTF)', fx, fy,
         lambda v: f'{v:g}', lambda v: f'{v:g}')
    cur = json.loads((EXP / 'sfr.json').read_text())
    cols = [C['muted'], C['teal'], C['amber'], C['red']]
    for i, (lab, (f, m)) in enumerate(cur.items()):
        pts = [(a, b) for a, b in zip(f, m) if a <= 0.5]
        s.path('M' + ' L'.join(f'{fx(a):.1f},{fy(min(b, 1.6)):.1f}' for a, b in pts), cols[i], 1.3)
        s.line(430, 40 + i * 18, 450, 40 + i * 18, cols[i], 1.3)
        s.text(455, 42 + i * 18, lab, size=6.1, anchor='start')
    s.line(x0, fy(0.5), x0 + w, fy(0.5), C['line'], 0.6, dash='3 2')
    s.text(x0 + w - 4, fy(0.5) - 3, 'MTF50 level', size=5.8, anchor='end', fill=C['muted'])
    s.text(505, 125, 'SFR above 1 = sharpening', size=6, fill=C['muted'])
    s.text(505, 134, 'boost; it also boosts noise', size=6, fill=C['muted'])
    return s.render()


@fig('cdp')
def _():
    s = Svg(600, 170, 'f132', 'Contrast detection probability: how often a patch pair stays distinguishable after noise and processing')
    import random
    random.seed(4)
    x0 = 30
    for k, (mu1, mu2, sd, lab) in enumerate(((0.45, 0.55, 0.02, 'bright, little noise'), (0.45, 0.55, 0.06, 'dark, more noise'))):
        bx = x0 + k * 290
        s.text(bx + 120, 14, lab, size=6.4, weight=600)
        for side, mu in ((0, mu1), (1, mu2)):
            vals = [random.gauss(mu, sd) for _ in range(400)]
            bins = [0] * 40
            for v in vals:
                i = int((v - 0.2) / 0.015)
                if 0 <= i < 40:
                    bins[i] += 1
            col = C['teal'] if side else C['violet']
            pts = ' L'.join(f'{bx + i * 6:.1f},{120 - b * 0.7:.1f}' for i, b in enumerate(bins))
            s.path('M' + pts, col, 1.2)
        s.line(bx, 120, bx + 240, 120, C['line'], 0.8)
        same = sum(1 for _ in range(4000) if abs((random.gauss(mu2, sd) - random.gauss(mu1, sd)) / (mu1 + mu2) * 2 - 0.2) < 0.1)
        s.text(bx + 120, 138, f'CDP for nominal 20 % contrast (+-50 % interval): {same / 40:.0f} %', size=6.2, fill=C['ink'])
    s.text(300, 160, 'IEEE 2020 uses this idea: a camera that looks fine on SNR can still lose small contrasts a detector needs.', size=6.2, fill=C['muted'])
    return s.render()


_g = PIPE['grid']
NRSH = {'nr': _g['nr'], 'sh': _g['sh'], 'cells': {k: {kk: v[kk] for kk in ('snr', 'mtf50', 'tex', 'over', 'img')} for k, v in _g['cells'].items()}}
FIGS['interactive-js'] = 'var NRSH_DATA = ' + json.dumps(NRSH) + ';\n' + (HERE / 'interactive.js').read_text(encoding='utf-8')
del FIGS['nrsh-plot']


# ---- Real raw images (HDR+ Burst Photography Dataset, CC BY-SA 4.0), added 2026-11-14 -------------
# Images: experiments/real_hdrplus.py -> book/img/isp-engineering/hdrplus-*.  Numbers: out/real_hdrplus.json.
REAL = json.loads((EXP / 'real_hdrplus.json').read_text())
IMG = '../img/isp-engineering/'


def label(s, x, y, t, size=6.4):
    s.text(x, y, t, size=size, weight=600, anchor='start')


@fig('realraw')
def _():
    R = REAL['books']
    s = Svg(600, 328, 'f14', 'A real raw file from a phone: the stored values, our minimal pipeline, the phone pipeline, and a zoom into the Bayer mosaic')
    W, H = 186, 138
    panels = (('hdrplus-books-raw.jpg', 'A · Raw values as stored (linear)'),
              ('hdrplus-books-ours.jpg', 'B · Minimal pipeline (ours)'),
              ('hdrplus-books-final.jpg', 'C · Phone pipeline (HDR+ result)'))
    for k, (f, t) in enumerate(panels):
        x = 12 + k * 195
        label(s, x, 14, t)
        img(s, IMG + f, x, 20, W, H)
    zx, zy, zw, _ = R['zoom']
    sx, sy = W / R['shape'][1], H / R['shape'][0]
    bx, by = 12 + zx * sx, 20 + zy * sy
    s.rect(bx - 3, by - 3, 8, 8, fill='none', stroke=C['red'], sw=1.0, rx=0)
    s.line(bx + 1, by + 5, 100, 188, C['red'], 0.8)
    label(s, 40, 320, 'D · 40×40 raw pixels (zoom of the red box)')
    img(s, IMG + 'hdrplus-books-mosaic.png', 40, 188, 120, 120, pixelated=True)
    label(s, 182, 320, 'E · The same, tinted by filter colour')
    img(s, IMG + 'hdrplus-books-mosaic-cfa.png', 182, 188, 120, 120, pixelated=True)
    # CFA tile legend
    tx, ty = 330, 192
    for (dx, dy, c, t) in ((0, 0, '#3a5bd9', 'B'), (14, 0, C['green'], 'G'), (0, 14, C['green'], 'G'), (14, 14, C['red'], 'R')):
        s.rect(tx + dx, ty + dy, 14, 14, fill=c, stroke='#ffffff', sw=0.6, rx=0)
        s.text(tx + dx + 7, ty + dy + 9.5, t, size=6.4, weight=600, fill='#ffffff')
    s.lines(366, 198, ['BGGR mosaic: every pixel measured one colour,',
                       'half of them green. Inside the brass the blue',
                       'pixels stay dark, which is the colour information.'], size=6.2, anchor='start', fill=C['ink'])
    blk, med, p99 = R['black'], R['raw_median_dn'], R['raw_p99_dn']
    s.lines(330, 246, [f'10-bit file: black level {blk:.0f} DN, white level {R["white"]:.0f} DN.',
                       f'Median pixel {med:.0f} DN, only {med - blk:.0f} DN above black;',
                       f'99 % of pixels are below {p99:.0f} DN. Panel A is the file',
                       'shown without any processing: dark and green-tinted.',
                       f'White balance gains from the file: R ×{R["wb_gains"][0]:.2f}, B ×{R["wb_gains"][2]:.2f}.'],
            size=6.2, anchor='start', fill=C['muted'])
    return s.render()


@fig('realnoise')
def _():
    R = REAL['night']
    s = Svg(600, 232, 'f22', 'Real sensor noise at night: one raw frame against the merge of seven frames of the same burst')
    label(s, 10, 14, 'Scene (merged burst)')
    img(s, IMG + 'hdrplus-night-scene.jpg', 10, 20, 180, 135)
    cx, cy, cw, ch = R['crop']
    k = 180 / 4048
    s.rect(10 + cx * k, 20 + cy * k, cw * k, ch * k, fill='none', stroke=C['red'], sw=1.0, rx=0)
    for j, (f, t) in enumerate((('hdrplus-night-single.jpg', 'One raw frame'),
                               ('hdrplus-night-merged.jpg', f'HDR+ merge of {R["frames"]} frames'))):
        x = 202 + j * 200
        label(s, x, 14, t + ' (1:1 crop, same pipeline)')
        img(s, IMG + f, x, 20, 192, 144)
    sk = R['sky']
    s.lines(10, 182, [f'Dark sky, measured: σ = {sk["single"]["std"]:.4f} of full scale in one frame, {sk["merged"]["std"]:.4f} after the merge '
                      f'({R["std_ratio"]:.1f}× lower; √{R["frames"]} = {R["frames"] ** 0.5:.1f}).',
                      f'The file\'s own noise model (DNG NoiseProfile tag): σ² = S·x + O with S = {R["noise_profile_S"]:.2e}, O = {R["noise_profile_O"]:.2e}.',
                      f'Its read-noise floor √O = {R["read_sigma_fs"]:.4f} of full scale ≈ {R["read_sigma_dn"]:.1f} DN matches the measured dark-sky noise; at 10 % of full scale',
                      f'shot noise dominates: σ = {R["sigma_at_10pct_fs"]:.4f}.'], size=6.2, anchor='start', fill=C['ink'])
    return s.render()


@fig('reallsc')
def _():
    R = REAL['sky']
    s = Svg(600, 200, 'f33b', 'A blue sky without and with the phone\'s own lens shading correction, and the correction gains from centre to corner')
    for j, (f, t) in enumerate((('hdrplus-sky-nolsc.jpg', 'White balance only, no shading correction'),
                               ('hdrplus-sky-lsc.jpg', 'With the phone\'s 17×13 shading map'))):
        x = 10 + j * 198
        label(s, x, 14, t, size=6.2)
        img(s, IMG + f, x, 20, 190, 141)
    x0, y0, w, h = 438, 24, 150, 130
    fx = lambda v: x0 + v * w
    fy = lambda g: y0 + h - (g - 1) / 2.6 * h
    axes(s, x0, y0, w, h, [0, 0.5, 1], [1, 2, 3], '', '', fx, fy, xfmt=lambda v: {0: 'centre', 0.5: 'half way', 1: 'corner'}[v],
         yfmt=lambda g: f'{g:.0f}×')
    cols = {'R': C['red'], 'Gr': C['green'], 'B': '#3a5bd9'}
    for c, col in cols.items():
        pr = R['diag_profile'][c]
        n = len(pr) - 1
        s.path('M' + ' L'.join(f'{fx(i / n):.1f},{fy(v):.1f}' for i, v in enumerate(pr)), col, 1.4)
        i = list(cols).index(c)
        s.line(x0 + 6, y0 + 9 + i * 9, x0 + 18, y0 + 9 + i * 9, col, 1.4)
        s.text(x0 + 21, y0 + 11 + i * 9, {'R': 'red', 'Gr': 'green', 'B': 'blue'}[c], size=6, anchor='start', fill=col, weight=600)
    s.text(x0 + w / 2, 14, 'Gain along the diagonal', size=6.4, weight=600)
    s.text(x0 + w / 2, y0 + h + 22, 'top-left quarter of the map', size=6, fill=C['muted'])
    cm = R['corner_max']
    s.lines(10, 176, [f'Largest gains in the map: red {cm["R"]:.2f}×, green {cm["Gr"]:.2f}×, blue {cm["B"]:.2f}×. The corners receive about a third of the centre\'s light, and red',
                      'falls off faster than green and blue, so without correction the corners are dark and their colour shifts.'], size=6.2, anchor='start', fill=C['ink'])
    return s.render()


@fig('realdemosaic')
def _():
    R = REAL['city']
    s = Svg(600, 186, 'f51b', 'Three demosaic algorithms on the same real raw mosaic of a building facade')
    label(s, 10, 14, 'Scene')
    img(s, IMG + 'hdrplus-city-scene.jpg', 10, 20, 150, 111)
    x, y, n, _ = R['crop']
    k = 150 / R['shape'][1]
    s.rect(10 + x * k - 1, 20 + y * k - 1, n * k + 2, n * k + 2, fill='none', stroke=C['red'], sw=1.0, rx=0)
    for j, (f, t) in enumerate((('bilinear', 'Bilinear'), ('malvar', 'Malvar-He-Cutler'), ('menon', 'Menon (directional)'))):
        xx = 172 + j * 142
        label(s, xx, 14, t)
        img(s, IMG + f'hdrplus-city-{f}.png', xx, 20, 136, 136, pixelated=True)
    s.text(10, 176, f'{n}×{n} raw pixels, enlarged 3× without smoothing. Same mosaic, white balance and colour matrix; only the demosaic differs.',
           size=6.2, anchor='start', fill=C['ink'])
    return s.render()
