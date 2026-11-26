"""Figures for ch/video-streaming.html. Data from experiments/*.json (see experiments/*_output.txt)."""
import base64, json, math
from pathlib import Path
from svglib import Svg, C, KIND

HERE = Path(__file__).resolve().parent
EXP = HERE / 'experiments'
FIGS = {}
def fig(name):
    def deco(fn): FIGS[name] = fn(); return fn
    return deco

RD = json.loads((EXP / 'rd.json').read_text())
GOP = json.loads((EXP / 'gop.json').read_text())
ORB = json.loads((EXP / 'machine.json').read_text())

def axes(s, x0, y0, w, h, xt, yt, xlab, ylab, size=6):
    """Plot frame: x0,y0 = top-left of plot area. xt/yt: lists of (pixel, label)."""
    for px, lab in yt:
        s.line(x0, px, x0 + w, px, C['line'], 0.4)
        s.text(x0 - 4, px + 2, lab, size=size, anchor='end', fill=C['muted'])
    for px, lab in xt:
        s.line(px, y0 + h, px, y0 + h + 3, C['muted'], 0.6)
        s.text(px, y0 + h + 10, lab, size=size, fill=C['muted'])
    s.line(x0, y0 + h, x0 + w, y0 + h, C['muted'], 0.8)
    s.line(x0, y0, x0 + 0, y0 + h, C['muted'], 0.8)
    if xlab: s.text(x0 + w / 2, y0 + h + 21, xlab, size=size + 0.4, fill=C['ink'])
    if ylab: s.text(x0, y0 - 7, ylab, size=size + 0.4, anchor='start', fill=C['ink'])

def poly(s, pts, color, sw=1.3, dash=None):
    s.path('M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts), color=color, sw=sw, dash=dash)

def dyn(w, h, fid, lab, gid):
    s = Svg(w, h, fid, lab); s.line(-20, -20, -19, -20, C['muted'], 0.5, arrow='t'); s.raw(f'<g id="{gid}"></g>'); return s.render()

# ---------------------------------------------------------------------------------------------------- 1.1 chain
@fig('chain')
def _():
    s = Svg(600, 196, 'f11', 'End-to-end video chain from sensor to display or neural network, with data rates and chapter sections')
    top = [(8, 'Sensor + ISP', ['RAW → YUV', '8 MP: 3–4 Gbit/s'], 'idle', 'camera-pipeline'),
           (124, 'Encoder', ['JPEG / H.264 / H.265 / AV1', 'rate control · §2–5'], 'run', ''),
           (240, 'Packetiser / muxer', ['RTP, MPEG-TS, MP4', '§7'], 'work', ''),
           (356, 'Network or storage', ['loss, jitter, bandwidth', '5–20 Mbit/s'], 'wait', ''),
           (472, 'Receiver', ['jitter buffer, demux', 'decoder · §5.4, §7.3'], 'work', '')]
    for x, t, rows, k, _ in top:
        s.box(x, 22, 112, 48, t, rows, kind=k, size=6.2)
    for x in (120, 236, 352, 468):
        s.line(x, 46, x + 4, 46, C['teal'], 1.2, arrow='t')
    s.text(300, 12, 'One camera stream, end to end', size=7.2, weight=600)
    # consumers
    s.line(528, 70, 528, 96, C['teal'], 1.2, arrow='t')
    s.box(380, 100, 96, 40, 'Display', ['remote viewing, CMS'], kind='ok', size=6.1)
    s.box(484, 100, 108, 40, 'Neural network', ['artefacts matter · §9'], kind='ok', size=6.1)
    s.line(528, 96, 428, 96, C['teal'], 1.0); s.line(428, 96, 428, 100, C['teal'], 1.0, arrow='t')
    s.box(8, 100, 150, 44, 'Around the path', ['quality metrics (§8)', 'hardware, pipelines (§6)'], kind='idle', size=6.1)
    s.path('M592 46 L597 46 L597 156 L190 156 L190 72', color=C['amber'], sw=0.9, dash='3 2', arrow='a')
    s.text(394, 168, 'feedback: lost-packet reports, key-frame requests, bandwidth estimate → encoder bitrate', size=6.1, fill=C['amber_d'])
    s.text(300, 192, 'Raw 720p30 is 332 Mbit/s; H.264 at CRF 23 carries it in 1.7 Mbit/s (≈190:1) on the test sequence of this chapter.', size=6.1, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 2.1 JPEG pipeline
@fig('jpeg-pipe')
def _():
    s = Svg(600, 150, 'f21', 'JPEG encoder stages: colour transform, chroma subsampling, 8x8 DCT, quantisation, zigzag, run-length and Huffman coding')
    st = [('RGB → YCbCr', ['separate brightness', 'from colour'], 'idle'), ('Chroma 4:2:0', ['halve Cb, Cr in', 'both directions'], 'work'),
          ('8×8 blocks, DCT', ['pixels → 64', 'frequency terms'], 'work'), ('Quantise', ['divide by table,', 'round: LOSS HERE'], 'bad'),
          ('Zigzag + RLE', ['low → high freq,', 'runs of zeros'], 'work'), ('Huffman', ['short codes for', 'common symbols'], 'work')]
    for i, (t, r, k) in enumerate(st):
        x = 8 + i * 98
        s.box(x, 26, 88, 46, t, r, kind=k, size=6.1)
        if i: s.line(x - 10, 49, x - 1, 49, C['teal'], 1.1, arrow='t')
    s.text(300, 14, 'Baseline JPEG (ITU-T T.81) encoder; the decoder runs the same steps backwards', size=7, weight=600)
    s.text(57, 90, 'reversible (almost)', size=6, fill=C['muted'])
    s.text(155, 90, '50 % fewer samples', size=6, fill=C['red'])
    s.text(253, 90, 'reversible', size=6, fill=C['muted'])
    s.text(351, 90, 'the quality knob', size=6, fill=C['red'])
    s.text(449, 90, 'lossless', size=6, fill=C['muted'])
    s.text(547, 90, 'lossless', size=6, fill=C['muted'])
    s.rect(8, 104, 584, 38, fill=C['grey_bg'], stroke=C['line'])
    s.text(300, 118, 'Measured on frame 0 (1280×720): raw RGB 2.76 MB · PNG lossless 0.98 MB (2.8:1)', size=6.4)
    s.text(300, 132, 'JPEG q95 211 kB (13:1, 46.0 dB) · q75 63 kB (44:1, 40.1 dB) · q50 43 kB (65:1, 37.7 dB) · q20 28 kB (100:1, 34.9 dB)', size=6.4)
    return s.render()

FIGS['jq-plot'] = dyn(600, 192, 'f22', 'Interactive: an 8x8 image block, its quantised DCT coefficients and the decoded block for a chosen JPEG quality', 'jq-dyn')

# ---------------------------------------------------------------------------------------------------- 3.1 hybrid loop
@fig('hybrid')
def _():
    s = Svg(600, 236, 'f31', 'Block-based hybrid video encoder: prediction, residual, transform, quantisation, entropy coding and the decoder loop inside the encoder', svg_id='svg-hybrid')
    s.raw('<style>#svg-hybrid [data-step]:not(.on){opacity:0}</style>')
    B = lambda x, y, w, t, r=(), k='work': s.box(x, y, w, 34, t, r, kind=k, size=6)
    B(8, 30, 74, 'Input frame', ['split into blocks'], 'idle')
    s.circle(112, 47, 9, fill=C['paper']); s.text(112, 50, '−', size=10)
    B(140, 30, 74, 'Transform', ['DCT-like'])
    B(232, 30, 74, 'Quantise', ['step from QP'], 'bad')
    B(324, 30, 86, 'Entropy coding', ['CAVLC / CABAC'])
    B(430, 30, 74, 'Bitstream', ['NAL units'], 'ok')
    for a, b in ((82, 103), (121, 140), (214, 232), (306, 324), (410, 430)):
        s.line(a, 47, b, 47, C['teal'], 1.1, arrow='t')
    B(232, 96, 74, 'Inverse Q + T', ['same as decoder'])
    s.line(269, 64, 269, 96, C['teal'], 1.1, arrow='t')
    s.circle(200, 113, 9, fill=C['paper']); s.text(200, 116, '+', size=9)
    s.line(232, 113, 209, 113, C['teal'], 1.1, arrow='t')
    B(120, 150, 92, 'In-loop filters', ['deblock (+SAO, ALF)'])
    s.line(200, 122, 180, 150, C['teal'], 1.1, arrow='t')
    B(232, 150, 100, 'Decoded picture buffer', ['reference frames'], 'wait')
    s.line(212, 167, 232, 167, C['teal'], 1.1, arrow='t')
    B(8, 150, 100, 'Prediction', ['inter: motion comp.', 'intra: neighbours'], 'run')
    s.path('M282 184 L282 200 L58 200 L58 184', color=C['teal'], sw=1.1, arrow='t')
    s.line(58, 150, 58, 106, C['teal'], 1.1)
    s.path('M58 106 L112 106 L112 56', color=C['teal'], sw=1.1, arrow='t')
    s.path('M58 120 L191 120 L195 117', color=C['teal'], sw=0.9, dash='3 2')
    s.text(84, 102, 'prediction', size=5.8, fill=C['muted'])
    s.text(140, 128, 'prediction (added back)', size=5.8, fill=C['muted'])
    B(352, 150, 98, 'Motion estimation', ['search refs (§3.2)'], 'run')
    s.line(332, 160, 352, 160, C['teal'], 1.0, arrow='t')
    s.path('M401 184 L401 212 L40 212 L40 184', color=C['violet'], sw=0.9, dash='3 2', arrow='t')
    s.text(220, 222, 'motion vectors and modes → also sent to the entropy coder', size=5.8, fill=C['violet'])
    s.text(300, 14, 'Every block: predict, code the difference, rebuild exactly what the decoder will see', size=7, weight=600)
    hl = lambda x, y, w, h: s.rect(x, y, w, h, fill='none', stroke=C['amber'], sw=2.0, rx=6)
    s.g(step='1'); hl(4, 146, 108, 42); hl(348, 146, 106, 42); s.end()
    s.g(step='2'); hl(100, 26, 210, 42); s.end()
    s.g(step='3'); hl(320, 26, 188, 42); s.end()
    s.g(step='4'); hl(116, 92, 220, 96); s.end()
    return s.render()

# ---------------------------------------------------------------------------------------------------- 3.2 motion
@fig('motion')
def _():
    s = Svg(600, 190, 'f32', 'Motion estimation: a block in the current frame is matched inside a search window of the reference frame; the motion vector and a small residual are coded')
    for x0, title in ((20, 'Reference frame (already decoded)'), (320, 'Current frame')):
        s.rect(x0, 26, 260, 140, fill=C['grey_bg'], stroke=C['line'])
        s.text(x0 + 130, 18, title, size=6.8, weight=600)
        for i in range(1, 13): s.line(x0 + i * 20, 26, x0 + i * 20, 166, '#e3e7ec', 0.4)
        for j in range(1, 7): s.line(x0, 26 + j * 20, x0 + 260, 26 + j * 20, '#e3e7ec', 0.4)
    # object: car drawn in both, shifted
    def car(x, y):
        s.rect(x, y, 34, 22, fill='#b8463c', stroke=C['ink'], sw=0.6, rx=2); s.rect(x + 4, y + 4, 26, 6, fill='#5a2420', stroke='none', rx=1)
    car(98, 84); car(424, 92)
    s.rect(60, 50, 120, 96, fill='none', stroke=C['amber'], sw=1.0, rx=1, extra='stroke-dasharray="3 2"')
    s.text(120, 160, 'search window ±48 px', size=6, fill=C['amber_d'])
    s.rect(100, 86, 20, 20, fill='none', stroke=C['teal'], sw=1.6, rx=0)
    s.rect(420, 92, 20, 20, fill='none', stroke=C['red'], sw=1.6, rx=0)
    s.rect(400, 86, 20, 20, fill='none', stroke=C['muted'], sw=0.6, rx=0, extra='stroke-dasharray="2 2"')
    s.line(410, 96, 428, 101, C['teal'], 1.2, arrow='t')
    s.text(462, 128, 'current block (16×16)', size=6, fill=C['red'])
    s.text(462, 138, 'motion vector (+20, +6) px', size=6, fill=C['teal_d'])
    s.text(110, 78, 'best match', size=6, fill=C['teal_d'])
    s.text(300, 182, 'Sent: motion vector (as a difference to its neighbours\' vectors) + the transformed residual = current − shifted reference. Real encoders use sub-pixel vectors (¼ px).', size=5.9, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 3.3 GOP
@fig('gop')
def _():
    s = Svg(600, 250, 'f33', 'Frame types of a measured x264 GOP: display order, decode order and frame sizes')
    types = GOP['gop']['types']; sizes = GOP['gop']['sizes']
    col = {'I': ('#fbe4e1', C['red']), 'P': ('#dff1f1', C['teal']), 'B': ('#ece8f6', C['violet'])}
    s.text(8, 14, 'Display order (what the viewer sees)', size=6.8, weight=600, anchor='start')
    for i in range(13):
        t = types[i]; x = 8 + i * 44
        s.rect(x, 20, 38, 22, fill=col[t][0], stroke=col[t][1], sw=0.9)
        s.text(x + 19, 34, f'{t}{i}', size=6.8, weight=600)
    # reference arcs for B1..B3 -> I0, P4 (b-pyramid: B2 is the middle reference)
    for b, r in ((2, 0), (2, 4), (1, 0), (1, 2), (3, 2), (3, 4), (4, 0)):
        x1 = 8 + b * 44 + 19; x2 = 8 + r * 44 + 19
        s.path(f'M{x1} 42 Q {(x1 + x2) / 2} {58 + abs(x1 - x2) * 0.08} {x2} 43', color=C['muted'], sw=0.6, arrow='a')
    s.text(300, 72, 'arrows: "predicted from". B2 is itself a reference for B1 and B3 (B-pyramid); P4 is predicted from I0.', size=5.9, fill=C['muted'])
    s.text(8, 90, 'Decode / transmission order (measured packet order)', size=6.8, weight=600, anchor='start')
    order = [0, 4, 2, 1, 3, 8, 6, 5, 7, 12]
    for j, i in enumerate(order):
        t = types[i]; x = 8 + j * 44
        s.rect(x, 96, 38, 22, fill=col[t][0], stroke=col[t][1], sw=0.9)
        s.text(x + 19, 110, f'{t}{i}', size=6.8, weight=600)
    s.text(450, 110, '… a reference must arrive before', size=5.9, fill=C['muted'], anchor='start')
    s.text(450, 118, 'the frames that use it', size=5.9, fill=C['muted'], anchor='start')
    # sizes bars
    x0, y0, w, h = 40, 142, 548, 78
    mx = 35000
    axes(s, x0, y0, w, h, [(x0 + i * w / 34 + 6, str(i)) for i in range(0, 34, 3)], [(y0 + h - v / mx * h, f'{v // 1000}') for v in (0, 10000, 20000, 30000)], 'frame (display order), x264 CRF 23, keyint 30, 3 B-frames, measured with ffprobe', 'kB per frame')
    for i in range(34):
        t = types[i]; v = sizes[i]; bh = v / mx * h
        s.rect(x0 + i * w / 34 + 2, y0 + h - bh, w / 34 - 4, bh, fill=col[t][1], stroke='none', rx=0.5)
    s.text(586, 135, 'mean I 31.7 kB · P 11.2 kB · B 5.0 kB', size=6.2, anchor='end', fill=C['ink'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 3.4 NAL
@fig('nal')
def _():
    s = Svg(600, 176, 'f34', 'H.264 bitstream structure: NAL units in Annex B byte-stream format with start codes versus length-prefixed AVCC format in MP4')
    s.text(8, 14, 'Annex B byte stream (.h264 files, MPEG-TS, most hardware encoders)', size=6.8, weight=600, anchor='start')
    items = [('00 00 00 01', 'grey_bg', 46), ('SPS', 'amber_bg', 34), ('00 00 01', 'grey_bg', 38), ('PPS', 'amber_bg', 30), ('00 00 01', 'grey_bg', 38),
             ('IDR slice 1', 'navy_bg', 74), ('00 00 01', 'grey_bg', 38), ('IDR slice 2', 'navy_bg', 74), ('00 00 01', 'grey_bg', 38), ('P slice …', 'teal_bg', 70)]
    x = 8
    for t, c, w in items:
        s.rect(x, 22, w, 22, fill=C[c], stroke=C['line'], rx=1); s.text(x + w / 2, 36, t, size=6, mono=t[0] == '0'); x += w + 2
    s.text(8, 66, 'AVCC / length-prefixed (MP4, MKV): no start codes; SPS/PPS live once in the avcC box of the file header', size=6.8, weight=600, anchor='start')
    items = [('len=6812', 'grey_bg', 50), ('IDR slice 1', 'navy_bg', 74), ('len=7120', 'grey_bg', 50), ('IDR slice 2', 'navy_bg', 74), ('len=903', 'grey_bg', 46), ('P slice …', 'teal_bg', 70)]
    x = 8
    for t, c, w in items:
        s.rect(x, 74, w, 22, fill=C[c], stroke=C['line'], rx=1); s.text(x + w / 2, 88, t, size=6, mono=t.startswith('len')); x += w + 2
    s.text(8, 118, 'NAL unit header, H.264 (1 byte):', size=6.8, weight=600, anchor='start')
    for i, (lab, w) in enumerate((('F', 22), ('NRI (2)', 44), ('type (5 bits)', 110))):
        x = 8 + sum(v for _, v in (('F', 22), ('NRI (2)', 44), ('type (5 bits)', 110))[:i])
        s.rect(x, 124, w, 20, fill=C['paper'], stroke=C['ink'], sw=0.7, rx=0); s.text(x + w / 2, 137, lab, size=6)
    s.lines(196, 128, ['type 1 = non-IDR slice · 5 = IDR slice · 6 = SEI · 7 = SPS · 8 = PPS · 9 = access unit delimiter',
                       'H.265 uses a 2-byte header (6-bit type, layer id, temporal id) and adds a VPS; AV1 uses OBUs instead of NAL units.'], size=6, anchor='start', fill=C['ink'])
    s.text(300, 166, 'Emulation prevention: the encoder inserts 0x03 after any 00 00 inside a payload, so a start code can never appear by accident.', size=5.9, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 4.1 RD curves
@fig('rd')
def _():
    s = Svg(600, 250, 'f41', 'Measured rate-distortion curves of MJPEG, H.264, H.265 and AV1 on the 720p30 test sequence: PSNR-Y against bitrate on a log scale')
    x0, y0, w, h = 52, 26, 380, 190
    lx = lambda k: x0 + (math.log10(k) - math.log10(150)) / (math.log10(30000) - math.log10(150)) * w
    py = lambda p: y0 + h - (p - 33) / (45 - 33) * h
    axes(s, x0, y0, w, h, [(lx(v), (f'{v/1000:g}M' if v >= 1000 else str(v))) for v in (200, 500, 1000, 2000, 5000, 10000, 20000)],
         [(py(p), str(p)) for p in range(33, 46, 2)], 'bitrate (kbit/s, log scale), 180 frames 1280×720 at 30 fps', 'PSNR-Y (dB)')
    cols = {'MJPEG': C['red'], 'H.264 x264': C['amber_d'], 'H.265 x265': C['teal'], 'AV1 SVT-AV1': C['violet']}
    for k, pts in RD.items():
        P = sorted(pts, key=lambda d: d['kbps'])
        poly(s, [(lx(d['kbps']), py(d['psnr'])) for d in P], cols[k], 1.5)
        for d in P: s.circle(lx(d['kbps']), py(d['psnr']), 2.0, fill=cols[k], stroke='none')
    s.line(x0, py(40), x0 + w, py(40), C['muted'], 0.6, dash='2 2')
    lg = [('MJPEG (q 2…31)', 'MJPEG', '8959'), ('H.264 x264 medium (CRF 18…38)', 'H.264 x264', '1053'),
          ('H.265 x265 medium (CRF 18…38)', 'H.265 x265', '619'), ('AV1 SVT-AV1 preset 6 (CRF 25…55)', 'AV1 SVT-AV1', '309')]
    s.text(446, 32, 'Bitrate for 40 dB', size=6.6, weight=600, anchor='start')
    for i, (lab, k, r) in enumerate(lg):
        y = 46 + i * 30
        s.line(446, y, 462, y, cols[k], 2); s.text(466, y + 2, lab.split(' (')[0], size=6.2, anchor='start')
        s.text(466, y + 11, f'{r} kbit/s · ' + lab.split('(')[1][:-1], size=5.8, anchor='start', fill=C['muted'])
    s.lines(446, 172, ['Encode speed on 4 cores at', 'the middle setting: MJPEG 100 fps,', 'x264 54, x265 38, SVT-AV1 19 fps.',
                       'Synthetic, low-detail content flatters', 'the newer codecs (see text).'], size=5.9, anchor='start', fill=C['muted'])
    return s.render()

FIGS['vb-plot'] = dyn(600, 222, 'f51', 'Interactive: frame sizes and the resulting delay in the encoder output buffer for IDR frames versus intra refresh', 'vb-dyn')

# ---------------------------------------------------------------------------------------------------- 5.2 rate control around a cut
@fig('rc')
def _():
    s = Svg(600, 262, 'f52', 'Measured per-frame sizes and PSNR around a scene cut for CRF, CBR with IDR frames and CBR with intra refresh')
    rc = GOP['rc']
    cols = {'crf23': C['amber_d'], 'cbr_idr': C['red'], 'cbr_ir': C['teal']}
    names = {'crf23': 'CRF 23 (quality-constant, 1.79 Mbit/s)', 'cbr_idr': 'CBR 1.5 Mbit/s, 100 kbit buffer, IDR every 30', 'cbr_ir': 'CBR 1.5 Mbit/s, 100 kbit buffer, intra refresh'}
    x0, w = 46, 400
    X = lambda i: x0 + i / 179 * w
    y0, h = 24, 92
    Ys = lambda v: y0 + h - min(v, 34000) / 34000 * h
    axes(s, x0, y0, w, h, [(X(i), str(i)) for i in range(0, 180, 30)], [(Ys(v), str(v // 1000)) for v in (0, 10000, 20000, 30000)], None, 'kB per frame')
    for k in ('crf23', 'cbr_idr', 'cbr_ir'):
        poly(s, [(X(i), Ys(v)) for i, v in enumerate(rc[k]['sizes'])], cols[k], 1.0)
    y1, h1 = 150, 80
    Yp = lambda p: y1 + h1 - (min(max(p, 32), 44) - 32) / 12 * h1
    axes(s, x0, y1, w, h1, [(X(i), str(i)) for i in range(0, 180, 30)], [(Yp(p), str(p)) for p in (32, 36, 40, 44)], 'frame number (scene cut at frame 90)', 'PSNR-Y (dB)')
    for k in ('crf23', 'cbr_idr', 'cbr_ir'):
        poly(s, [(X(i), Yp(v)) for i, v in enumerate(rc[k]['psnr'])], cols[k], 1.0)
    for y, hh in ((y0, h), (y1, h1)):
        s.line(X(90), y, X(90), y + hh, C['ink'], 0.6, dash='2 2')
    s.text(X(90) + 3, y0 + 8, 'cut', size=6, anchor='start')
    for i, k in enumerate(('crf23', 'cbr_idr', 'cbr_ir')):
        y = 34 + i * 34
        s.line(460, y, 476, y, cols[k], 2)
        s.lines(480, y + 2, [names[k].split(',')[0], ', '.join(names[k].split(', ')[1:]) or ' '], size=5.9, anchor='start')
    s.lines(460, 150, ['CRF: I frames 3–5× the size of', 'P frames, flat quality.', '', 'CBR + IDR: every 30th frame', 'starved, a 3 dB saw-tooth.', '',
                       'Intra refresh: constant size,', 'smoother quality; all three dip', 'after the cut.'], size=5.9, anchor='start', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 5.3 latency budget
@fig('latency')
def _():
    s = Svg(600, 196, 'f53', 'Glass-to-glass latency budgets: low-latency streaming, a video call and the same pipeline with a default encoder')
    segs = ['capture', 'ISP', 'encode', 'packetise + network', 'jitter buffer', 'decode', 'display']
    cols = ['#c9d3df', '#9fb4c8', C['red'], C['amber'], '#e9c46a', C['teal'], '#7fb8b9']
    rows = [('Low-latency LAN stream', [17, 5, 7, 3, 15, 5, 17]), ('Video call over the internet', [17, 5, 15, 60, 60, 8, 17]),
            ('Same LAN stream, default x264', [17, 5, 1391, 3, 15, 5, 17])]
    x0, sc = 150, 400 / 300
    for r, (name, v) in enumerate(rows):
        y = 34 + r * 40
        s.text(x0 - 6, y + 12, name, size=6.4, anchor='end')
        x = x0
        for i, d in enumerate(v):
            ww = min(d, 300 - (x - x0) / sc) * sc if x < x0 + 400 else 0
            if ww > 0: s.rect(x, y, ww, 18, fill=cols[i], stroke='#ffffff', sw=0.6, rx=0)
            x += ww
        tot = sum(v)
        s.text(min(x, x0 + 400) + 4, y + 12, f'{tot} ms' if tot < 300 else f'→ {tot/1000:.2f} s', size=6.6, weight=600, anchor='start')
    s.raw(f'<path d="M{x0+396} 112 l6 -4 l-4 12 l6 -4" fill="none" stroke="{C["ink"]}" stroke-width="0.8"/>')
    for i in range(0, 301, 50):
        s.line(x0 + i * sc, 150, x0 + i * sc, 153, C['muted'], 0.6); s.text(x0 + i * sc, 161, str(i), size=5.8, fill=C['muted'])
    s.line(x0, 150, x0 + 400, 150, C['muted'], 0.6)
    s.text(x0 + 200, 170, 'milliseconds (typical values; encoder rows measured with the GStreamer latency tracer)', size=6, fill=C['muted'])
    for i, n in enumerate(segs):
        x = 14 + i * 84
        s.rect(x, 180, 9, 9, fill=cols[i], stroke='none', rx=1); s.text(x + 12, 187, n, size=6, anchor='start')
    s.text(300, 14, 'Where the milliseconds go, camera glass to display glass', size=7, weight=600)
    return s.render()

# ---------------------------------------------------------------------------------------------------- 5.4 loss
@fig('loss')
def _():
    s = Svg(600, 252, 'f54', 'Measured per-frame PSNR when one percent of slices are lost, for IDR every 60 frames, IDR every 15 frames and intra refresh over 15 frames')
    L = GOP['loss']
    x0, w = 52, 420
    X = lambda i: x0 + i / 179 * w
    rows = [('idr60', 'IDR every 60 frames', C['red']), ('idr15', 'IDR every 15 frames', C['amber_d']), ('ir15', 'intra refresh, 15-frame period', C['teal'])]
    for r, (k, lab, c) in enumerate(rows):
        y0, h = 24 + r * 70, 46
        Y = lambda p: y0 + h - (min(max(p, 20), 44) - 20) / 24 * h
        axes(s, x0, y0, w, h, [(X(i), str(i)) for i in range(0, 180, 30)] if r == 2 else [], [(Y(p), str(p)) for p in (20, 32, 44)], 'frame number' if r == 2 else None, None)
        poly(s, [(X(i), Y(v)) for i, v in enumerate(L[k]['clean'])], C['line'], 1.0)
        poly(s, [(X(i), Y(v)) for i, v in enumerate(L[k]['lossy'])], c, 1.2)
        cl, lo = sum(L[k]['clean']) / 180, sum(L[k]['lossy']) / 180
        bad = sum(1 for a, b in zip(L[k]['clean'], L[k]['lossy']) if a - b > 1)
        s.text(x0 + 4, y0 - 4, lab, size=6.6, weight=600, anchor='start', fill=c)
        s.lines(482, y0 + 10, [f'mean {lo:.1f} dB (no loss {cl:.1f})', f'{bad} of 180 frames', '> 1 dB worse than clean'], size=6, anchor='start')
    s.text(8, 14, 'PSNR-Y (dB)', size=6.4, anchor='start')
    s.text(300, 248, 'grey: same stream without loss. 2 Mbit/s, slices ≤ 1200 bytes (≈ 6 per frame), 1 % of slices dropped (fixed seed), FFmpeg decoder concealment.', size=5.8, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 6.1 V4L2 M2M
@fig('v4l2')
def _():
    s = Svg(600, 214, 'f61', 'V4L2 memory-to-memory encoder: the application queues raw frames on the OUTPUT queue and dequeues bitstream buffers from the CAPTURE queue')
    s.box(8, 30, 130, 150, 'Application', ['(GStreamer v4l2h264enc,', 'FFmpeg h264_v4l2m2m,', 'or your own code)', '', 'VIDIOC_S_FMT ×2', 'VIDIOC_REQBUFS', 'VIDIOC_STREAMON', 'loop: QBUF / DQBUF', 'poll() for ready buffers'], kind='idle', size=6.1)
    s.box(440, 30, 152, 150, '/dev/videoN: encoder', ['driver + firmware', 'fixed-function hardware', '', 'controls: bitrate, GOP,', 'profile, level, QP range,', 'force key frame', '(VIDIOC_S_EXT_CTRLS)'], kind='run', size=6.1)
    s.rect(160, 34, 260, 62, fill=C['navy_bg'], stroke=C['line'])
    s.text(290, 46, 'OUTPUT queue: raw frames go in (NV12)', size=6.5, weight=600)
    for i in range(5): s.rect(186 + i * 44, 56, 34, 28, fill=C['paper'], stroke=C['ink'], sw=0.6, rx=2); s.text(203 + i * 44, 73, f'buf{i}', size=5.8, mono=True)
    s.line(140, 70, 180, 70, C['teal'], 1.2, arrow='t'); s.line(400, 70, 438, 70, C['teal'], 1.2, arrow='t')
    s.rect(160, 112, 260, 62, fill=C['teal_bg'], stroke=C['line'])
    s.text(290, 124, 'CAPTURE queue: bitstream comes out', size=6.5, weight=600)
    for i in range(4): s.rect(196 + i * 52, 134, 40, 28, fill=C['paper'], stroke=C['ink'], sw=0.6, rx=2); s.text(216 + i * 52, 151, f'H.264 {i}', size=5.8, mono=True)
    s.line(438, 148, 400, 148, C['teal'], 1.2, arrow='t'); s.line(180, 148, 140, 148, C['teal'], 1.2, arrow='t')
    s.text(300, 14, '"OUTPUT" and "CAPTURE" are named from the application\'s point of view', size=7, weight=600)
    s.lines(300, 194, ['Zero copy: raw buffers are dmabuf file descriptors exported by the camera or ISP driver (V4L2_MEMORY_DMABUF), so pixels are never copied by the CPU.',
                       'Decoders are the mirror image: bitstream on OUTPUT, frames on CAPTURE. Stateless codecs (request API) leave reference management to user space.'], size=5.9, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 6.2 GStreamer graph
@fig('gst')
def _():
    s = Svg(600, 200, 'f62', 'GStreamer pipeline of a camera that streams, records and feeds a neural network at the same time')
    B = lambda x, y, w, t, r=(), k='work': s.box(x, y, w, 30, t, r, kind=k, size=5.9)
    B(8, 84, 64, 'v4l2src', ['camera'], 'idle')
    B(88, 84, 74, 'capsfilter', ['NV12 1280×720/30'], 'idle')
    B(178, 84, 40, 'tee', [], 'wait')
    s.line(72, 99, 88, 99, C['teal'], 1, arrow='t'); s.line(162, 99, 178, 99, C['teal'], 1, arrow='t')
    rows = [(24, ['queue', 'v4l2h264enc', 'h264parse', 'rtph264pay', 'udpsink'], 'live stream (RTP)'),
            (84, ['queue', 'v4l2h264enc', 'h264parse', 'splitmuxsink', ''], 'recording, 60 s files'),
            (144, ['queue leaky', 'videoscale', 'appsink', '', ''], 'to the neural network')]
    for y, els, lab in rows:
        s.path(f'M218 99 C 230 99, 228 {y + 15}, 240 {y + 15}', color=C['teal'], sw=1, arrow='t')
        x = 242
        for e in els:
            if not e: continue
            k = 'run' if 'enc' in e else ('ok' if e.endswith('sink') else 'work')
            B(x, y, 62, e, [], k)
            x += 70
            if e != els[-1] and els[els.index(e) + 1]: s.line(x - 8, y + 15, x, y + 15, C['teal'], 1, arrow='t')
        s.text(x - 4 if x < 560 else 590, y - 3, lab, size=5.9, fill=C['muted'], anchor='end')
    s.text(300, 12, 'Elements linked by pads; caps negotiate the format; queue = new thread; tee = fan-out', size=6.8, weight=600)
    s.text(300, 192, 'One raw buffer feeds three branches; with dmabuf memory the tee hands out references, not copies. A leaky queue drops frames instead of stalling the camera.', size=5.8, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 7.1 MP4 layouts
@fig('mp4')
def _():
    s = Svg(600, 150, 'f71', 'MP4 file layouts: index at the end, fast-start with the index first, and fragmented MP4 with small index fragments')
    rows = [('Plain MP4 (recorder default)', [('ftyp', 30, 'grey_bg'), ('mdat: all audio and video samples', 330, 'navy_bg'), ('moov: index', 80, 'amber_bg')], 'index written at the end: power loss = unplayable file'),
            ('Fast start (+faststart)', [('ftyp', 30, 'grey_bg'), ('moov: index', 80, 'amber_bg'), ('mdat: all samples', 330, 'navy_bg')], 'moved to the front after recording: web playback starts at once'),
            ('Fragmented MP4 (CMAF, DASH, HLS)', [('ftyp', 30, 'grey_bg'), ('moov', 34, 'amber_bg')] + [x for i in range(5) for x in (('moof', 30, 'amber_bg'), ('mdat', 44, 'navy_bg'))], 'small index per fragment: crash-safe, streamable')]
    for r, (name, parts, note) in enumerate(rows):
        y = 16 + r * 44
        s.text(8, y, name, size=6.6, weight=600, anchor='start')
        x = 8
        for t, w, c in parts:
            s.rect(x, y + 5, w, 18, fill=C[c], stroke=C['line'], rx=1); s.text(x + w / 2, y + 17, t, size=5.9); x += w + 1
        s.text(x + 6, y + 17, '', size=5.9)
        s.text(592, y, note, size=5.9, anchor='end', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 7.2 RTP
@fig('rtp')
def _():
    s = Svg(600, 214, 'f72', 'RTP header fields and the measured packet sequence of the first H.264 frame of a GStreamer stream')
    s.text(8, 14, 'RTP fixed header (RFC 3550), 12 bytes, 32 bits per row', size=6.8, weight=600, anchor='start')
    fields = [[('V=2', 2), ('P', 1), ('X', 1), ('CC', 4), ('M', 1), ('PT=96', 7), ('sequence number (16)', 16)], [('timestamp (32): 90 kHz clock for video', 32)], [('SSRC: stream identifier (32)', 32)]]
    for r, row in enumerate(fields):
        x = 8
        for t, b in row:
            w = b * 9.6
            s.rect(x, 20 + r * 18, w, 16, fill=C['amber_bg'] if t in ('M',) else C['paper'], stroke=C['ink'], sw=0.6, rx=0)
            s.text(x + w / 2, 31 + r * 18, t, size=5.9); x += w
    s.lines(326, 24, ['M (marker) = last packet of a frame', 'timestamp: same for all packets of a frame;', '+3000 per frame at 30 fps (90000/30)',
                      'sequence: +1 per packet → loss detection'], size=6, anchor='start')
    s.text(8, 92, 'Measured: first frame of the stream (rtph264pay mtu=1200), 22 packets, 16.4 kB', size=6.8, weight=600, anchor='start')
    seq = [('AUD', 14, 'grey_bg'), ('SPS', 41, 'amber_bg'), ('PPS', 17, 'amber_bg'), ('SEI', 715, 'grey_bg'), ('SPS', 41, 'amber_bg'), ('PPS', 17, 'amber_bg')] + \
          [('FU-A S', 1200, 'navy_bg'), ('FU-A', 1200, 'navy_bg'), ('FU-A', 1200, 'navy_bg'), ('FU-A E', 84, 'navy_bg'),
           ('FU-A S', 1200, 'teal_bg'), ('FU-A', 1200, 'teal_bg'), ('…', 0, 'paper'), ('FU-A E', 274, 'teal_bg'), ('…', 0, 'paper'), ('FU-A E', 277, 'violet_bg')]
    x = 8
    for t, b, c in seq:
        w = 30 if b else 14
        s.rect(x, 100, w, 30, fill=C[c], stroke=C['line'], rx=1)
        s.text(x + w / 2, 112, t, size=5.6);
        if b: s.text(x + w / 2, 124, str(b), size=5.6, fill=C['muted'])
        x += w + 2
    s.text(x - 18, 142, 'M=1', size=6, fill=C['red'], weight=600)
    s.lines(8, 156, ['The encoder made 4 IDR slices (one per thread, sliced threads in zero-latency mode); each slice is larger than the MTU, so the payloader cuts it into',
                     'FU-A fragments (S = start bit, E = end bit). Losing any fragment loses the whole slice. P frames were 3–8 kB: 5–10 packets, small slices sent whole.',
                     'SPS/PPS are repeated before every key frame (config-interval=-1) so a receiver can join at any IDR. Timestamps rose by 2970–3060 per frame:',
                     'the source file had millisecond timestamps, a reminder that RTP timestamps come from the capture clock, not from a frame counter.'], size=5.9, anchor='start', fill=C['ink'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 7.3 jitter buffer
@fig('jitter')
def _():
    s = Svg(600, 186, 'f73', 'Jitter buffer: packets sent at a steady rate arrive with variable delay and are played out after a fixed buffer delay; a packet later than its deadline is lost for playback')
    x0, sc = 90, 2.3
    X = lambda t: x0 + t * sc
    lanes = [('sender', 30), ('arrival', 74), ('playout', 118)]
    for n, y in lanes:
        s.text(x0 - 8, y + 3, n, size=6.6, anchor='end'); s.line(x0, y, X(215), y, C['line'], 0.6)
    send = [0, 33, 67, 100, 133, 167]
    net = [24, 41, 30, 92, 28, 35]          # one-way delays (ms), packet 3 is delayed
    D = 75                                   # playout delay
    for i, (t, d) in enumerate(zip(send, net)):
        late = d > D
        s.circle(X(t), 30, 3, fill=C['teal'], stroke='none'); s.text(X(t), 22, f'f{i}', size=5.8)
        s.line(X(t), 33, X(t + d), 71, C['red'] if late else C['muted'], 0.7, arrow='r' if late else 'a')
        s.circle(X(t + d), 74, 3, fill=C['red'] if late else C['teal'], stroke='none')
        if not late:
            s.line(X(t + d), 77, X(t + D), 115, C['muted'], 0.5, dash='2 2')
            s.rect(X(t + D) - 4, 113, 8, 10, fill=C['teal_bg'], stroke=C['teal'], sw=0.7, rx=1)
        else:
            s.rect(X(t + D) - 4, 113, 8, 10, fill=C['red_bg'], stroke=C['red'], sw=0.7, rx=1); s.text(X(t + D), 134, 'f3 missing:', size=5.8, fill=C['red'])
            s.text(X(t + D), 142, 'conceal / freeze', size=5.8, fill=C['red'])
            s.text(X(t + d) - 6, 70, 'late (92 ms)', size=5.8, fill=C['red'], anchor='end')
    s.line(X(0), 128, X(D), 128, C['amber_d'], 0.8, arrow='k', start_arrow=True); s.text(X(D / 2), 138, f'buffer delay {D} ms', size=5.8, fill=C['amber_d'])
    s.lines(300, 156, ['Deeper buffer: fewer late packets, more latency. Adaptive buffers track the measured jitter (WebRTC);',
                       'fixed ones are simpler (GStreamer rtpjitterbuffer latency=…, default 200 ms).'], size=5.9, fill=C['ink'])
    s.text(300, 180, 'time (ms) → each frame is sent every 33 ms; one-way network delay 24–41 ms, one outlier of 92 ms', size=5.9, fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 9.1 crops
@fig('crops')
def _():
    s = Svg(600, 404, 'f91', 'Crops of frame 60 around the lead car: lossless reference, H.264 at CRF 43, H.264 at CRF 30, and CRF 30 with a region of interest on the car')
    panels = [('lossless.png', 'Lossless reference', ''), ('crf43.png', 'H.264 CRF 43 · 297 kbit/s', 'blocking, smeared lane marks'),
              ('flat30.png', 'H.264 CRF 30 · 896 kbit/s', 'car region 33.0 dB'), ('roi30.png', 'CRF 30 + ROI on the car · 945 kbit/s', 'car region 41.6 dB, rest 36.1 dB')]
    for i, (f, t, sub) in enumerate(panels):
        x = 8 + (i % 2) * 296; y = 22 + (i // 2) * 196
        b64 = base64.b64encode((EXP / 'crops' / f).read_bytes()).decode()
        s.raw(f'<image x="{x}" y="{y}" width="288" height="180" preserveAspectRatio="none" style="image-rendering:pixelated" href="data:image/png;base64,{b64}"/>')
        s.rect(x, y, 288, 180, fill='none', stroke=C['line'], sw=0.6, rx=0)
        s.text(x, y - 5, t, size=6.6, weight=600, anchor='start')
        s.text(x + 288, y - 5, sub, size=6, anchor='end', fill=C['muted'])
    return s.render()

# ---------------------------------------------------------------------------------------------------- 9.2 ORB matches
@fig('orb')
def _():
    s = Svg(600, 214, 'f92', 'Measured: ORB feature matches between two consecutive frames that agree with the lossless reference, against H.264 bitrate')
    x0, y0, w, h = 52, 24, 360, 150
    lx = lambda k: x0 + (math.log10(k) - math.log10(250)) / (math.log10(4000) - math.log10(250)) * w
    py = lambda v: y0 + h - v / 1800 * h
    axes(s, x0, y0, w, h, [(lx(v), str(v)) for v in (300, 500, 1000, 2000, 3000)], [(py(v), str(v)) for v in range(0, 1801, 400)], 'H.264 bitrate (kbit/s, log), x264 CRF 18…43', 'matches consistent with the reference flow')
    s.line(x0, py(1699), x0 + w, py(1699), C['muted'], 0.7, dash='3 2'); s.text(x0 + w - 2, py(1699) - 3, 'lossless: 1699 matches', size=5.9, anchor='end', fill=C['muted'])
    P = sorted(ORB, key=lambda d: d['kbps'])
    poly(s, [(lx(d['kbps']), py(d['good'])) for d in P], C['teal'], 1.5)
    for d in P:
        s.circle(lx(d['kbps']), py(d['good']), 2.2, fill=C['teal'], stroke='none')
        s.text(lx(d['kbps']), py(d['good']) + 11, f"CRF {d['crf']} · {d['psnr']:.0f} dB", size=5.7, fill=C['muted'])
    s.lines(428, 40, ['Keypoint count barely changes', '(2532–2656): the detector still', 'fires, but on block edges and', 'ringing, so fewer matches', 'describe real motion.', '',
                      'From CRF 18 to CRF 33 (−80 %', 'bitrate) the consistent matches', 'fall 18 %; at CRF 43 they fall', '73 %. PSNR alone does not', 'tell you where the cliff is.'], size=6, anchor='start')
    return s.render()

# ---------------------------------------------------------------------------------------------------- 10.1 logger
@fig('logger')
def _():
    s = Svg(600, 200, 'f101', 'Vehicle video paths: raw development logging, onboard ring buffer with triggered clip upload, and live remote viewing')
    s.text(300, 12, 'Three ways video leaves a vehicle, with very different budgets', size=7, weight=600)
    s.box(8, 24, 96, 160, 'Cameras', ['8 × 8 MP + 4 × 3 MP', 'RAW12, 30 fps', '', '28 Gbit/s', '12.7 TB per hour'], kind='idle', size=6.1)
    rows = [(24, 'Development logger', ['raw or lossless, PTP time stamps,', 'replay into ISP and perception'], 'work', 'NVMe array / data cartridge', ['shipped as disks; GB/s'], 'wait'),
            (82, 'Ring buffer in the ECU', ['last 30 s encoded H.265,', 'trigger: hard brake, disengage'], 'run', 'Clip upload over LTE/5G', ['blurred faces and plates;', '10–50 MB per event'], 'ok'),
            (140, 'Low-latency encoder', ['WebRTC / SRT, 1–8 Mbit/s,', 'adapts to the uplink'], 'run', 'Remote viewing / teleop', ['operator; target < 200 ms', 'glass to glass'], 'ok')]
    for y, t, r, k, t2, r2, k2 in rows:
        s.line(104, y + 22, 132, y + 22, C['teal'], 1.1, arrow='t')
        s.box(134, y, 190, 44, t, r, kind=k, size=6.1)
        s.line(324, y + 22, 352, y + 22, C['teal'], 1.1, arrow='t')
        s.box(354, y, 236, 44, t2, r2, kind=k2, size=6.1)
    s.text(300, 196, 'A camera monitor system (digital mirror) is a fourth path: usually uncompressed over a serial link to the display, so no codec latency at all.', size=5.9, fill=C['muted'])
    return s.render()


# ---------------------------------------------------------------------------------------------------- real images (comma2k19, MIT)
REAL = json.loads((EXP / 'real_images.json').read_text())

@fig('jpeg-real')
def _():
    s = Svg(600, 404, 'f23r', 'Crops of a real road frame: the original and JPEG at quality 80, 20 and 5, enlarged 1.5 times')
    J = REAL['jpeg']
    panels = [('jpeg-orig.png', 'Original frame (decoded camera video)', ''),
              ('jpeg-q80.png', f"JPEG q = 80 · {J['80']['bytes'] / 1000:.0f} kB · {J['80']['psnr_y']} dB", 'no visible loss'),
              ('jpeg-q20.png', f"JPEG q = 20 · {J['20']['bytes'] / 1000:.0f} kB · {J['20']['psnr_y']} dB", 'ringing along the lamp arms'),
              ('jpeg-q5.png', f"JPEG q = 5 · {J['5']['bytes'] / 1000:.0f} kB · {J['5']['psnr_y']} dB", '8×8 and 16×16 blocks, colour bleeding')]
    for i, (fn, t, sub) in enumerate(panels):
        x = 8 + (i % 2) * 296; y = 22 + (i // 2) * 196
        s.raw(f'<image x="{x}" y="{y}" width="288" height="180" preserveAspectRatio="none" style="image-rendering:pixelated" href="../img/video-streaming/{fn}"/>')
        s.rect(x, y, 288, 180, fill='none', stroke=C['line'], sw=0.6, rx=0)
        s.text(x, y - 5, t, size=6.6, weight=600, anchor='start')
        s.text(x + 288, y - 5, sub, size=6, anchor='end', fill=C['muted'])
    return s.render()

@fig('mv-real')
def _():
    M = REAL['mv']; k = 600 / 1164; h = 620 * k
    s = Svg(600, h + 22, 'f33r', 'A real road frame with the motion vectors x264 chose for it, averaged on a 48-pixel grid')
    s.raw(f'<defs><marker id="f33r-mv" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto">'
          f'<path d="M0,0 L10,5 L0,10 z" fill="#ffd23f" stroke="#1a1a1a" stroke-width="1"/></marker></defs>')
    s.raw(f'<image x="0" y="0" width="600" height="{h:.1f}" href="../img/video-streaming/road-motion.jpg"/>')
    for x, y, vx, vy in M['cells']:
        X, Y = x * k, y * k
        if math.hypot(vx, vy) < 1:
            s.raw(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="1.3" fill="#ffd23f" stroke="#1a1a1a" stroke-width="0.5"/>'); continue
        X2, Y2 = X + vx * k, Y + vy * k
        s.raw(f'<line x1="{X:.1f}" y1="{Y:.1f}" x2="{X2:.1f}" y2="{Y2:.1f}" stroke="#1a1a1a" stroke-width="2.2" stroke-linecap="round"/>'
              f'<line x1="{X:.1f}" y1="{Y:.1f}" x2="{X2:.1f}" y2="{Y2:.1f}" stroke="#ffd23f" stroke-width="1.1" marker-end="url(#f33r-mv)"/>')
    s.text(0, h + 14, 'Arrows: where the content of each 48 × 48 pixel area moved between frame 449 and 450 (true length, 20 frames/s); dots: no motion', size=6, anchor='start', fill=C['muted'])
    return s.render()

@fig('deblock-real')
def _():
    s = Svg(600, 210, 'f35r', 'The same H.264 frame at QP 44 decoded without and with the in-loop deblocking filter')
    D = REAL['deblock']
    panels = [('deblock-off.png', 'QP 44, deblocking off', f"{D['deblock-off']['kbit_s']} kbit/s · {D['deblock-off']['psnr_y_frame750']} dB"),
              ('deblock-on.png', 'QP 44, deblocking on (the default)', f"{D['deblock-on']['kbit_s']} kbit/s · {D['deblock-on']['psnr_y_frame750']} dB")]
    for i, (fn, t, sub) in enumerate(panels):
        x = 8 + i * 296; y = 22
        s.raw(f'<image x="{x}" y="{y}" width="288" height="180" preserveAspectRatio="none" style="image-rendering:pixelated" href="../img/video-streaming/{fn}"/>')
        s.rect(x, y, 288, 180, fill='none', stroke=C['line'], sw=0.6, rx=0)
        s.text(x, y - 5, t, size=6.6, weight=600, anchor='start')
        s.text(x + 288, y - 5, sub, size=6, anchor='end', fill=C['muted'])
    return s.render()

FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
