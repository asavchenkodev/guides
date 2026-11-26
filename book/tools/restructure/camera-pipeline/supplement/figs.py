"""Figures for the camera-pipeline supplement (colour science, SNR versus light, end-of-line calibration).
Data comes from experiments/data_cp.json (run experiments/cp_numbers.py first)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'write'))
from svglib import Svg, C

D = json.loads((HERE / 'experiments' / 'data_cp.json').read_text())
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def enc(v):
    v = max(0.0, min(1.0, v))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def hexc(rgb):
    return '#' + ''.join(f'{int(round(enc(c) * 255)):02x}' for c in rgb)


@fig('xy')
def _():
    s = Svg(600, 330, 'cpx', 'CIE 1931 xy chromaticity diagram with the spectral locus, the sRGB and BT.2020 gamuts, '
            'and the 24 ColorChecker patches as the camera sees them after white balance only and after a colour matrix; '
            'right: the patches rendered three ways')
    X = lambda x: 46 + x * 360
    Y = lambda y: 300 - y * 330
    s.rect(X(0), Y(0.85), 0.75 * 360, 0.85 * 330, fill='#ffffff', stroke=C['line'])
    for t in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
        s.line(X(t), Y(0), X(t), Y(0) + 3, C['muted'], 0.6)
        s.text(X(t), Y(0) + 11, f'{t:.1f}', size=5.8, fill=C['muted'])
    for t in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        s.line(X(0) - 3, Y(t), X(0), Y(t), C['muted'], 0.6)
        s.text(X(0) - 5, Y(t) + 2, f'{t:.1f}', size=5.8, fill=C['muted'], anchor='end')
    s.text(X(0.375), 324, 'x', size=6.4, fill=C['muted'], italic=True)
    s.text(18, Y(0.42), 'y', size=6.4, fill=C['muted'], italic=True)
    loc = D['locus']
    pts = ' '.join(f'{X(a):.1f},{Y(b):.1f}' for _, a, b in loc)
    s.raw(f'<polygon points="{pts}" fill="#f4f6f9" stroke="{C["ink"]}" stroke-width="0.9"/>')
    for w, a, b in loc:
        if w in (460, 480, 500, 520, 540, 560, 580, 600, 620):
            dx = -8 if w < 505 else 8
            s.text(X(a) + dx, Y(b) + 2, f'{w}', size=5.6, fill=C['muted'], anchor='end' if dx < 0 else 'start')
    for key, col, lab, dash in (('prim_ITU-R BT.2020', C['violet'], 'BT.2020', '3 2'), ('prim_sRGB', C['teal_d'], 'sRGB / BT.709', None)):
        p = D[key]
        pts = ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in p)
        s.raw(f'<polygon points="{pts}" fill="none" stroke="{col}" stroke-width="1.1"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')
    s.text(X(0.708) - 2, Y(0.292) + 12, 'BT.2020', size=6, fill=C['violet'], anchor='end')
    s.text(X(0.64) - 4, Y(0.33) - 6, 'sRGB', size=6, fill=C['teal_d'], anchor='end')
    for (a, b), (c, d) in zip(D['cc_xy_true'], D['cc_xy_raw']):
        s.line(X(a), Y(b), X(c), Y(d), C['red'], 0.6)
    for a, b in D['cc_xy_raw']:
        s.circle(X(a), Y(b), 1.8, fill='#ffffff', stroke=C['red'], sw=0.8)
    for a, b in D['cc_xy_true']:
        s.circle(X(a), Y(b), 1.8, fill=C['ink'], stroke=C['ink'], sw=0.5)
    s.circle(X(0.3127), Y(0.329), 2.4, fill='#ffffff', stroke=C['amber_d'], sw=1.1)
    s.text(X(0.3127) + 4, Y(0.329) + 18, 'D65 white', size=5.8, fill=C['amber_d'], anchor='start')
    lx, ly = X(0.43), Y(0.80)
    s.circle(lx, ly, 1.8, fill=C['ink'], stroke=C['ink'], sw=0.5)
    s.text(lx + 5, ly + 2, 'patch colour (target)', size=5.8, anchor='start')
    s.circle(lx, ly + 10, 1.8, fill='#ffffff', stroke=C['red'], sw=0.8)
    s.text(lx + 5, ly + 12, 'camera RGB, white balance only', size=5.8, anchor='start', fill=C['red'])
    s.text(X(0.43) - 2, ly + 23, 'read as sRGB: pulled towards white', size=5.8, anchor='start', fill=C['muted'])
    # swatches
    rows = (('cc_srgb_true', 'Target (what the eye sees)'), ('cc_srgb_raw', f'White balance only: mean ΔE00 {sum(D["de_raw"])/24:.1f}'),
            ('cc_srgb_ccm', f'White balance + CCM: mean ΔE00 {sum(D["de_ccm"])/24:.1f}'))
    x0, y0, q = 372, 26, 17
    for k, (key, lab) in enumerate(rows):
        yy = y0 + k * 98
        s.text(x0, yy - 6, lab, size=6.4, weight=600, anchor='start')
        for i, rgb in enumerate(D[key]):
            r, c = divmod(i, 6)
            s.rect(x0 + c * (q + 3), yy + r * (q + 3), q, q, fill=hexc(rgb), stroke='#d6dbe2', sw=0.4, rx=1.5)
    s.text(x0, 316, 'Same 24 spectra, same white balance. Only the 3×3 matrix differs.', size=5.8, fill=C['muted'], anchor='start')
    return s.render()


@fig('tf')
def _():
    s = Svg(600, 250, 'cpt', 'Left: transfer functions mapping linear light to code value (linear, sRGB, BT.709). '
            'Right: code values per photographic stop for 8-bit linear, 8-bit sRGB and 12-bit linear encodings, '
            'and a shadow ramp quantised to 8-bit linear versus 8-bit sRGB')
    X = lambda v: 40 + v * 190
    Y = lambda v: 200 - v * 170
    s.rect(X(0), Y(1), 190, 170, fill='#ffffff', stroke=C['line'])
    for t in (0, 0.25, 0.5, 0.75, 1):
        s.text(X(t), 212, f'{t:g}', size=5.8, fill=C['muted'])
        s.text(X(0) - 4, Y(t) + 2, f'{t:g}', size=5.8, fill=C['muted'], anchor='end')
    s.text(X(0.5), 224, 'linear light (scene, relative)', size=6.2, fill=C['muted'])
    s.text(12, Y(0.5), 'code', size=6.2, fill=C['muted'])
    s.text(12, Y(0.5) + 8, 'value', size=6.2, fill=C['muted'])

    def srgb(v):
        return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055

    def b709(v):
        return 4.5 * v if v < 0.018 else 1.099 * v ** 0.45 - 0.099
    for f, col, lab, lx, ly, dash in ((lambda v: v, C['muted'], 'linear', 0.62, 0.55, '3 2'),
                                      (srgb, C['teal_d'], 'sRGB', 0.05, 0.42, None),
                                      (b709, C['amber_d'], 'BT.709', 0.17, 0.30, None)):
        pts = ' '.join(f'{X(i / 200):.1f},{Y(f(i / 200)):.1f}' for i in range(201))
        s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.2"' + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')
        s.text(X(lx), Y(ly), lab, size=6.2, fill=col, anchor='start')
    s.line(X(0.18), Y(0), X(0.18), Y(srgb(0.18)), C['line'], 0.7, dash='2 2')
    s.line(X(0), Y(srgb(0.18)), X(0.18), Y(srgb(0.18)), C['line'], 0.7, dash='2 2')
    s.text(X(0.18) + 3, Y(0) - 4, '18 % grey → code 0.46 (sRGB)', size=5.8, fill=C['muted'], anchor='start')
    s.text(X(0.5), 14, 'Encoding curves', size=6.8, weight=600)
    # bars: codes per stop, log scale
    bd = {(b, e): ps for b, e, ps, _, _ in D['bitdepth']}
    series = ((8, 'linear', C['red'], '8-bit linear'), (8, 'sRGB', C['teal'], '8-bit sRGB'), (12, 'linear', C['ink'], '12-bit linear'))
    import math
    bx0, by0, bw, bh = 300, 150, 280, 120
    BY = lambda v: by0 - (math.log10(v) / math.log10(2048)) * bh
    s.text(bx0 + bw / 2, 14, 'Code values per stop (log scale)', size=6.8, weight=600)
    for v in (1, 4, 16, 64, 256, 1024):
        s.line(bx0, BY(v), bx0 + bw, BY(v), '#e3e7ed', 0.5)
        s.text(bx0 - 3, BY(v) + 2, str(v), size=5.6, fill=C['muted'], anchor='end')
    gw = bw / 8
    for k in range(8):
        for j, (b, e, col, _) in enumerate(series):
            v = max(bd[(b, e)][k], 1)
            x = bx0 + k * gw + 4 + j * 9
            s.rect(x, BY(v), 8, by0 - BY(v), fill=col, stroke='none', rx=0.5)
        s.text(bx0 + k * gw + gw / 2, by0 + 9, ['top', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th'][k], size=5.6, fill=C['muted'])
    s.text(bx0 + bw / 2, by0 + 18, 'stop below white (each stop halves the light)', size=5.8, fill=C['muted'])
    for j, (_, _, col, lab) in enumerate(series):
        s.rect(bx0 + 150 + 0, 26 + j * 9, 7, 6, fill=col, stroke='none', rx=0.5)
        s.text(bx0 + 160, 32 + j * 9, lab, size=5.8, anchor='start')
    # shadow ramps
    ry = 186
    s.text(bx0, ry - 3, 'Darkest 5 stops (0 to 3 % of white), brightened ×32 for display:', size=5.8, anchor='start', fill=C['muted'])
    for row, (lab, q) in enumerate((('8-bit linear', 'lin'), ('8-bit sRGB', 'srgb'))):
        y = ry + 2 + row * 22
        segs, prev, start = [], None, 0
        n = 280
        for i in range(n + 1):
            v = (i / n) / 32
            if q == 'lin':
                c = round(v * 255) / 255
            else:
                code = round(srgb(v) * 255) / 255
                c = code / 12.92 if code <= 0.04045 else ((code + 0.055) / 1.055) ** 2.4
            if prev is None:
                prev = c
            if c != prev or i == n:
                segs.append((start, i, prev)); start, prev = i, c
        for a, b, c in segs:
            g = int(round(enc(min(c * 32, 1)) * 255))
            s.rect(bx0 + a, y, b - a + 0.4, 12, fill=f'#{g:02x}{g:02x}{g:02x}', stroke='none', rx=0)
        s.rect(bx0, y, n, 12, fill='none', stroke=C['line'], sw=0.5, rx=0)
        s.text(bx0 + n - 2, y + 20, f'{lab}: {len(segs)} levels', size=5.8, anchor='end', fill=C['ink'])
    return s.render()


def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


FIGS['snr-plot'] = dyn(600, 230, 'cps', 'SNR of a green pixel versus scene illuminance on a log scale, for the chosen pixel '
                       'pitch, f-number, exposure time and read noise, with a fixed reference curve and the SNR 1 and SNR 10 points', 'snr-dyn')


@fig('eol-station')
def _():
    s = Svg(600, 236, 'cpe', 'The end-of-line station for a camera module: eight steps from loading to traceability, '
            'and what each step writes into the calibration record', svg_id='cpe')
    steps = [('1 Load and identify', ['scan serial, power on', 'link up, read sensor ID']),
             ('2 Focus check', ['SFR at centre and', 'corners vs limits']),
             ('3 Dark frames', ['black level, hot and', 'dead pixel map']),
             ('4 Flat field, light 1', ['shading table, R/G and', 'B/G at ~D65']),
             ('5 Flat field, light 2/3', ['R/G and B/G at A', '(and TL84 or LED)']),
             ('6 Charts', ['intrinsics (geometry),', 'optional colour check']),
             ('7 Write and verify', ['EEPROM/OTP + CRC,', 'read back, re-measure']),
             ('8 Verdict and upload', ['pass/fail, all data', 'to the factory database'])]
    s.raw('<style>#cpe [data-step]:not(.on){opacity:0}</style>')
    w, h = 132, 46
    for i, (t, rows) in enumerate(steps):
        r, c = divmod(i, 4)
        x, y = 18 + c * 144, 22 + r * 84
        s.box(x, y, w, h, t, rows, kind='idle', size=6.2)
        s.g(step=str(i + 1))
        s.rect(x - 3, y - 3, w + 6, h + 6, fill='none', stroke=C['teal'], sw=2.0, rx=6)
        s.end()
        if c < 3:
            s.line(x + w, y + h / 2, x + w + 12, y + h / 2, C['muted'], 0.9, arrow='a')
    s.path(f'M {18 + 3 * 144 + w / 2} {22 + h} L {18 + 3 * 144 + w / 2} {80} L {18 + w / 2} {80} L {18 + w / 2} {106 - 3}', C['muted'], 0.9, arrow='a')
    s.text(300, 14, 'Camera-module end of line (supplier plant): every unit, every step logged', size=6.8, weight=600)
    # record strip
    y = 190
    s.text(18, y - 8, 'Calibration record that travels with the module:', size=6.2, weight=600, anchor='start')
    fields = [('header', 40, C['grey_bg']), ('ID', 30, C['grey_bg']), ('black', 34, C['teal_bg']), ('defects', 50, C['teal_bg']),
              ('WB ratios', 64, C['amber_bg']), ('shading table 17×17×4', 150, C['amber_bg']),
              ('intrinsics', 66, C['violet_bg']), ('focus', 40, C['grey_bg']), ('CRC', 30, C['red_bg'])]
    x = 18
    for name, fw, col in fields:
        s.rect(x, y, fw, 20, fill=col, stroke=C['line'], sw=0.7, rx=1.5)
        s.text(x + fw / 2, y + 12.5, name, size=5.8)
        x += fw + 2
    s.text(18, y + 34, 'from steps:', size=5.8, anchor='start', fill=C['muted'])
    s.text(130, y + 34, '1', size=5.8, fill=C['muted']); s.text(148, y + 34, '3', size=5.8, fill=C['muted'])
    s.text(275, y + 34, '4, 5', size=5.8, fill=C['muted']); s.text(455, y + 34, '6', size=5.8, fill=C['muted'])
    s.text(498, y + 34, '2', size=5.8, fill=C['muted']); s.text(533, y + 34, '7', size=5.8, fill=C['muted'])
    return s.render()


@fig('eol-spread')
def _():
    s = Svg(600, 262, 'cpu', 'Left: R/G and B/G of 600 simulated camera modules relative to the golden sample, with a plus '
            'or minus 6 percent box. Right: colour difference of a module against the golden sample with golden gains only, '
            'with two-light and with three-light per-unit ratios, under four light sources')
    cx, cy, sc = 150, 128, 9.5
    s.rect(cx - 13 * sc, cy - 11 * sc, 26 * sc, 22 * sc, fill='#ffffff', stroke=C['line'])
    s.rect(cx - 6 * sc, cy - 6 * sc, 12 * sc, 12 * sc, fill='none', stroke=C['amber_d'], sw=1.0, rx=0, extra='stroke-dasharray="3 2"')
    for t in (-12, -6, 0, 6, 12):
        s.text(cx + t * sc, cy + 11 * sc + 9, f'{t:+d}' if t else '0', size=5.8, fill=C['muted'])
    for t in (-10, -6, 0, 6, 10):
        s.text(cx - 13 * sc - 3, cy - t * sc + 2, f'{t:+d}' if t else '0', size=5.8, fill=C['muted'], anchor='end')
    pts = D['eol_scatter']
    for a, b in pts:
        if abs(a) < 13 and abs(b) < 11:
            out = abs(a) > 6 or abs(b) > 6
            s.circle(cx + a * sc, cy - b * sc, 1.1, fill=C['red'] if out else C['teal'], stroke='none', sw=0)
    s.circle(cx, cy, 2.6, fill='#ffffff', stroke=C['ink'], sw=1.2)
    s.rect(cx + 4, cy - 15, 28, 9, fill='#ffffff', stroke='none', rx=1)
    s.text(cx + 18, cy - 8.5, 'golden', size=5.8, weight=600)
    s.text(cx, 256, 'R/G relative to golden (%)', size=6.2, fill=C['muted'])
    s.text(cx - 13 * sc, cy - 11 * sc - 6, 'B/G relative to golden (%), D65', size=6.2, fill=C['muted'], anchor='start')
    s.text(cx + 6 * sc - 2, cy - 6 * sc + 8, '±6 % box', size=5.8, fill=C['amber_d'], anchor='end')
    # bars
    de = D['eol_de']
    bx0, by0, bh = 330, 200, 160
    s.text(460, 14, 'Unit vs golden, 24 patches, ΔE00 (95th percentile)', size=6.6, weight=600)
    vmax = 3.6
    BY = lambda v: by0 - v / vmax * bh
    for v in (0, 1, 2, 3):
        s.line(bx0, BY(v), 590, BY(v), '#e3e7ed', 0.5)
        s.text(bx0 - 3, BY(v) + 2, str(v), size=5.6, fill=C['muted'], anchor='end')
    modes = (('golden', C['red'], 'golden gains only'), ('otp2', C['amber'], 'per-unit ratios, 2 lights'), ('otp3', C['teal'], 'per-unit ratios, 3 lights'))
    for k, (ill, lab) in enumerate((('D65', 'D65'), ('A', 'A (2856 K)'), ('TL84', 'TL84 (fluor.)'), ('LED', 'LED 4100 K'))):
        gx = bx0 + 8 + k * 65
        for j, (m, col, _) in enumerate(modes):
            v = de[f'{ill}_{m}'][3]
            s.rect(gx + j * 17, BY(v), 15, by0 - BY(v), fill=col, stroke='none', rx=0.5)
            s.text(gx + j * 17 + 7.5, BY(v) - 3, f'{v:.1f}', size=5.6, fill=C['ink'])
        s.text(gx + 24, by0 + 10, lab, size=5.8, fill=C['muted'])
    for j, (_, col, lab) in enumerate(modes):
        s.rect(bx0 + 4 + j * 88, 224, 7, 6, fill=col, stroke='none', rx=0.5)
        s.text(bx0 + 14 + j * 88, 230, lab, size=5.8, anchor='start')
    return s.render()


@fig('eol-apply')
def _():
    s = Svg(600, 150, 'cpa', 'What the camera software does with the calibration record at start-up: read, check, '
            'check plausibility, then apply per-unit data or fall back to golden values with a diagnostic')
    b = [(14, 'Read record', ['EEPROM over I²C', 'or sensor OTP'], 'idle'),
         (128, 'Integrity', ['magic, version,', 'length, CRC'], 'idle'),
         (242, 'Plausibility', ['ratios within limits', 'of golden; table sane'], 'idle')]
    for x, t, rows, k in b:
        s.box(x, 30, 100, 42, t, rows, kind=k, size=6.2)
    s.line(114, 51, 128, 51, C['muted'], 0.9, arrow='a'); s.line(228, 51, 242, 51, C['muted'], 0.9, arrow='a')
    s.box(380, 12, 206, 44, 'Apply per-unit data', ['WB gains = golden gains × golden/unit ratio', 'shading = unit table; defect map merged'], kind='ok', size=6.2)
    s.box(380, 82, 206, 52, 'Fall back to golden values', ['set a DTC, report "uncalibrated" to', 'perception and calibration monitors;', 'never block the camera stream'], kind='bad', size=6.2)
    s.line(342, 44, 380, 34, C['green_d'], 0.9, arrow='g'); s.text(360, 32, 'pass', size=5.8, fill=C['green_d'])
    s.line(342, 60, 380, 106, C['red'], 0.9, arrow='r'); s.text(352, 96, 'fail', size=5.8, fill=C['red'])
    s.line(178, 72, 178, 106, C['red'], 0.9); s.line(178, 106, 380, 106, C['red'], 0.9, arrow='r')
    s.text(190, 100, 'missing or corrupt', size=5.8, fill=C['red'], anchor='start')
    s.text(300, 146, 'The check runs once per power-up, before the first frame reaches the ISP.', size=5.8, fill=C['muted'])
    return s.render()
