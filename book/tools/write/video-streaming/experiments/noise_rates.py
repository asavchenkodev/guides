#!/usr/bin/env python3
"""Raw data rates of typical camera streams, and what sensor noise costs an encoder.

Noise: the same 90 frames rendered with Gaussian sensor noise sigma 0, 2 and 5 (8-bit RGB levels), x264 CRF 23
medium; at CRF 18 and 23; then sigma 5 with a temporal denoiser (hqdn3d) in front of the encoder.
"""
import subprocess
from pathlib import Path
V = Path('/tmp/claude-0/v')
print('Raw stream rates (uncompressed):')
for name, w, h, bits, fps in (('1080p30 YUV 4:2:0 8-bit (display path)', 1920, 1080, 12, 30),
                              ('720p30 YUV 4:2:0 8-bit (this chapter)', 1280, 720, 12, 30),
                              ('8 MP RAW12 at 30 fps (front camera)', 3840, 2160, 12, 30),
                              ('8 MP YUV 4:2:2 8-bit at 30 fps (after ISP)', 3840, 2160, 16, 30),
                              ('4K60 YUV 4:2:0 10-bit (streaming master)', 3840, 2160, 15, 60)):
    r = w * h * bits * fps / 1e9
    print(f'  {name:45s} {r:6.2f} Gbit/s = {r/8*3600:6.0f} GB per hour')
r = 3840 * 2160 * 12 * 30 / 1e9 * 8 + 1920 * 1536 * 12 * 30 / 1e9 * 4
print(f'  vehicle with 8 x 8 MP + 4 x 3 MP RAW12 cameras: {r:.1f} Gbit/s = {r/8*3600/1000:.1f} TB per hour')

def enc(src, vf=None, name='x', crf=23):
    p = V / f'noise_{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-frames:v', '90'] + (['-vf', vf] if vf else []) +
                   ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), str(p)], check=True)
    return p.stat().st_size * 8 / 3 / 1000
print('x264 medium, 90 frames, kbit/s at CRF 18 / 23:')
for name, src, vf in (('sigma 0', V / 'n0.mkv', None), ('sigma 2', V / 'drive.mkv', None), ('sigma 5', V / 'n5.mkv', None),
                      ('sigma 5 + hqdn3d', V / 'n5.mkv', 'hqdn3d=4:3:6:4.5')):
    n = name.replace(" ", "_").replace("+", "")
    print(f'  {name:18s} ' + ' / '.join(f'{enc(src, vf, n + str(c), c):6.0f}' for c in (18, 23)))
