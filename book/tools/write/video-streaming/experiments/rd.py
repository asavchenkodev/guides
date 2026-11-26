#!/usr/bin/env python3
"""Rate-distortion sweep: x264, x265, SVT-AV1 and MJPEG on the synthetic drive sequence (180 frames, 720p30).

For each encoder and quality setting: bitrate, PSNR-Y and SSIM-Y (ffmpeg psnr/ssim filters against the lossless
reference), encode speed. Then the bitrate each codec needs for the same PSNR (log-interpolated), which is what
"codec X saves N %" means.   usage: rd.py REF.mkv  -> prints a table, writes rd.json next to this script
"""
import json, re, subprocess, sys, time, math
from pathlib import Path
REF = sys.argv[1]; OUT = Path('/tmp/claude-0/v'); HERE = Path(__file__).parent
N, FPS = 180, 30

ENC = {
    'MJPEG':        (['-c:v', 'mjpeg', '-pix_fmt', 'yuvj420p', '-q:v'], [2, 4, 8, 16, 31], 'avi'),
    'H.264 x264':   (['-c:v', 'libx264', '-preset', 'medium', '-crf'], [18, 23, 28, 33, 38], 'mp4'),
    'H.265 x265':   (['-c:v', 'libx265', '-preset', 'medium', '-x265-params', 'log-level=error', '-crf'], [18, 23, 28, 33, 38], 'mp4'),
    'AV1 SVT-AV1':  (['-c:v', 'libsvtav1', '-preset', '6', '-crf'], [25, 32, 40, 48, 55], 'mp4'),
}

def metrics(path):
    r = subprocess.run(['ffmpeg', '-v', 'info', '-i', path, '-i', REF, '-lavfi',
                        '[0:v]setpts=N/30/TB,format=yuv420p[a];[1:v]setpts=N/30/TB,format=yuv420p[b];[a]split[a1][a2];[b]split[b1][b2];[a1][b1]psnr;[a2][b2]ssim',
                        '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.search(r'PSNR y:([\d.]+)', r).group(1)), float(re.search(r'SSIM Y:([\d.]+)', r).group(1))

res = {}
for name, (args, qs, ext) in ENC.items():
    res[name] = []
    for q in qs:
        out = OUT / f"rd_{name.split()[0].replace('.', '')}_{q}.{ext}"
        t = time.time()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', REF, '-threads', '4', *args, str(q), '-an', str(out)], check=True)
        dt = time.time() - t
        kbps = out.stat().st_size * 8 / (N / FPS) / 1000
        p, s = metrics(str(out))
        res[name].append(dict(q=q, kbps=round(kbps), psnr=round(p, 2), ssim=round(s, 4), fps=round(N / dt, 1)))
        print(f'{name:12s} q={q:3d} {kbps:8.0f} kbit/s  PSNR-Y {p:5.2f} dB  SSIM-Y {s:.4f}  {N/dt:6.1f} fps', flush=True)

def rate_at(pts, target):
    pts = sorted(pts, key=lambda d: d['psnr'])
    for a, b in zip(pts, pts[1:]):
        if a['psnr'] <= target <= b['psnr']:
            f = (target - a['psnr']) / (b['psnr'] - a['psnr'])
            return math.exp(math.log(a['kbps']) + f * (math.log(b['kbps']) - math.log(a['kbps'])))
for target in (36, 38, 40, 42):
    r = {k: rate_at(v, target) for k, v in res.items()}
    base = r['H.264 x264']
    print(f'PSNR {target} dB: ' + '  '.join(f"{k.split()[0]} {v:.0f} kbit/s ({(v/base-1)*100:+.0f}%)" if v and base else f"{k.split()[0]} n/a" for k, v in r.items()))
(HERE / 'rd.json').write_text(json.dumps(res, indent=1))
raw = 1280 * 720 * 1.5 * 8 * FPS / 1e6
print(f'raw yuv420p 720p30 = {raw:.0f} Mbit/s')
