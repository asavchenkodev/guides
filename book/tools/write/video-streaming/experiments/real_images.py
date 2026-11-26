#!/usr/bin/env python3
"""Real-image figures of ch/video-streaming.html (Figures 2.3, 3.3 and 3.5), from the comma2k19 example clip (MIT).

    python3 real_images.py VIDEO.hevc OUTDIR

VIDEO = comma2k19 Example_1/b0c9d2329ad1606b|2018-08-02--08-34-47/40/video.hevc (1164x874, 20 fps, 1200 frames).
Writes into OUTDIR: the source frames (frame750.png, frame450.png), the crops used by the figures (PNG, exact pixels),
 and real_images.json (sizes, PSNR, vectors). Needs ffmpeg with
libx264, Pillow, numpy and PyAV (pip install av) for the motion vectors.
"""
import io, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
import av

VIDEO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
H = 620                                  # rows 620.. are bonnet and dashboard
CROP = (330, 150, 522, 270)              # 192 x 120: street lamp, sign and tree against the sky (frame 750)
DB_CROP = (400, 220, 592, 340)           # 192 x 120: sign, red light, tree and sky (frame 750)
res = {}

def frames(first, n):
    """Decode frames first..first+n-1 of the clip (RGB, bonnet cropped off)."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(VIDEO), '-vf', f"select='between(n,{first},{first + n - 1})',crop=1164:{H}:0:0",
                          '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(n, H, 1164, 3)

def luma(a):
    a = a.astype(np.float64); return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]

def psnr(a, b):
    return round(float(10 * np.log10(255 ** 2 / np.mean((luma(a) - luma(b)) ** 2))), 1)

def x264(clip, extra, name):
    """Encode RGB frames with libx264 (yuv420p, no B frames), return (bytes, decoded RGB frames)."""
    f = OUT / f'{name}.h264'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'1164x{H}', '-r', '20', '-i', '-',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-bf', '0', *extra, str(f)], input=clip.tobytes(), check=True)
    dec = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         check=True, capture_output=True).stdout
    return f, np.frombuffer(dec, np.uint8).reshape(-1, H, 1164, 3)

def save_crop(a, name, c=CROP):
    Image.fromarray(a[c[1]:c[3], c[0]:c[2]]).save(OUT / name, optimize=True)

# ------------------------------------------------------------------ Figure 2.3: JPEG artefacts on frame 750
f750 = frames(750, 1)[0]
Image.fromarray(f750).save(OUT / 'frame750.png')
save_crop(f750, 'jpeg-orig.png')
png = io.BytesIO(); Image.fromarray(f750).save(png, 'PNG', optimize=True)
res['frame'] = {'size': [1164, H], 'raw_rgb_bytes': 1164 * H * 3, 'png_bytes': len(png.getvalue())}
res['jpeg'] = {}
for q in (80, 20, 5):
    buf = io.BytesIO(); Image.fromarray(f750).save(buf, 'JPEG', quality=q)      # Pillow default: 4:2:0 chroma
    dec = np.asarray(Image.open(io.BytesIO(buf.getvalue())).convert('RGB'))
    save_crop(dec, f'jpeg-q{q}.png')
    res['jpeg'][q] = {'bytes': len(buf.getvalue()), 'ratio': round(1164 * H * 3 / len(buf.getvalue())), 'psnr_y': psnr(f750, dec),
                      'psnr_y_crop': psnr(f750[CROP[1]:CROP[3], CROP[0]:CROP[2]], dec[CROP[1]:CROP[3], CROP[0]:CROP[2]])}

# ------------------------------------------------------------------ Figure 3.5: H.264 at QP 44, deblocking off / on, frames 740..760
clip = frames(740, 21)
res['deblock'] = {}
for name, extra in (('deblock-off', ['-qp', '44', '-x264-params', 'no-deblock=1']), ('deblock-on', ['-qp', '44'])):
    f, dec = x264(clip, extra, name)
    save_crop(dec[10], f'{name}.png', DB_CROP)                                            # frame 750, a P frame
    res['deblock'][name] = {'kbit_s': round(f.stat().st_size * 8 / (len(clip) / 20) / 1000), 'psnr_y_frame750': psnr(clip[10], dec[10]),
                            'psnr_y_crop': psnr(clip[10][DB_CROP[1]:DB_CROP[3], DB_CROP[0]:DB_CROP[2]], dec[10][DB_CROP[1]:DB_CROP[3], DB_CROP[0]:DB_CROP[2]])}
    f.unlink()

# ------------------------------------------------------------------ Figure 3.3: real motion vectors, frame 450
clip = frames(440, 11)
f, _ = x264(clip, ['-crf', '23', '-preset', 'medium', '-refs', '1', '-g', '30'], 'mv')
res['mv'] = {'encoder': 'libx264 CRF 23, preset medium, one reference frame, no B frames, frames 440-450 (frame 450 is a P frame)'}
c = av.open(str(f)); st = c.streams.video[0]; st.codec_context.options = {'flags2': '+export_mvs'}
for i, fr in enumerate(c.decode(st)):
    if i != 10: continue
    res['mv']['pict_type'] = {1: 'I', 2: 'P', 3: 'B'}.get(int(fr.pict_type), str(fr.pict_type))
    sd = fr.side_data.get('MOTION_VECTORS')
    mv = np.array([(m.w, m.h, m.src_x, m.src_y, m.dst_x, m.dst_y, m.source) for m in sd], dtype=np.int32)
c.close(); f.unlink()
mv = mv[mv[:, 6] < 0]                         # source < 0: predicted from a past frame (the only kind without B frames)
res['mv']['blocks'] = int(len(mv))
# Average the vectors (dst - src = where the content moved) on a 48-pixel grid so the figure stays readable.
G = 48; cells = {}
for w, h, sx, sy, dx, dy, _ in mv:
    k = (dx // G, dy // G); a = cells.setdefault(k, [0.0, 0.0, 0])
    a[0] += (dx - sx) * w * h; a[1] += (dy - sy) * w * h; a[2] += w * h
res['mv']['grid'] = G
res['mv']['cells'] = [[int(kx * G + G // 2), int(ky * G + G // 2), round(ax / n, 2), round(ay / n, 2)]
                      for (kx, ky), (ax, ay, n) in sorted(cells.items()) if (ky * G + G // 2) < H]
mag = np.hypot(mv[:, 4] - mv[:, 2], mv[:, 5] - mv[:, 3])
res['mv']['zero_fraction'] = round(float(np.mean(mag == 0)), 3)
res['mv']['max_px'] = round(float(mag.max()), 1)
Image.fromarray(clip[10]).save(OUT / 'frame450.png')
(OUT / 'real_images.json').write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != 'mv'}, indent=1))
print({k: v for k, v in res['mv'].items() if k != 'cells'})
