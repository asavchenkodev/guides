#!/usr/bin/env python3
"""GOP structure, rate control and packet loss on the synthetic drive sequence (x264 via ffmpeg).

1. Frame types and sizes for a GOP of 30 with 3 B-frames (ffprobe, decode and display order).
2. A scene cut (frames 90+ are a mirrored, darkened view): per-frame sizes for CRF, for CBR with a tiny VBV buffer and
   IDR every 30 frames, and for CBR with periodic intra refresh.
3. Packet loss: slices of <= 1200 bytes (one RTP packet each), 1 % of slice NAL units dropped with a fixed seed,
   decoded by FFmpeg's H.264 decoder with its error concealment; per-frame PSNR-Y against the lossless reference.
usage: gop.py REF.mkv -> prints numbers, writes gop.json
"""
import json, re, subprocess, sys, random
from pathlib import Path
import numpy as np
REF = sys.argv[1]; V = Path('/tmp/claude-0/v'); HERE = Path(__file__).parent
W, H = 1280, 720
out = {}

def ff(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)
def frames(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'frame=pict_type,pkt_size',
                        '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.split()
    pr = [l.split(',')[:2] for l in r]
    return [(b, int(a)) if a.isdigit() else (a, int(b)) for a, b in pr]
def yplanes(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float64)
def psnr(a, b):
    n = min(len(a), len(b)); m = ((a[:n] - b[:n]) ** 2).mean(axis=(1, 2)); return 10 * np.log10(255 ** 2 / np.maximum(m, 1e-3))

# 1. GOP structure ---------------------------------------------------------------------------------------------------
g = V / 'gop30.mp4'
ff('-i', REF, '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-x264-params', 'keyint=30:min-keyint=30:bframes=3:scenecut=0', '-an', str(g))
fr = frames(str(g))
pkts = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'packet=pts,dts,size,flags', '-of', 'csv=p=0', str(g)],
                      capture_output=True, text=True).stdout.split()
types = ''.join(t for t, _ in fr)
print('display order, first 34 frames:', types[:34])
by = {}
for t, s in fr: by.setdefault(t, []).append(s)
for t in 'IPB': print(f'  {t}: n={len(by.get(t, []))} mean {np.mean(by[t])/1000:.1f} kB')
out['gop'] = dict(types=types, sizes=[s for _, s in fr])
# decode order from packets (dts order) for the first 10 packets
pk = [l.split(',') for l in pkts][:10]
pts0 = sorted(int(p[0]) for p in [l.split(',') for l in pkts])
step = pts0[1] - pts0[0]
print('decode order (display index of each packet):', [ (int(p[0]) - pts0[0]) // step for p in pk])

# 2. Rate control around a scene cut -------------------------------------------------------------------------------
cut = V / 'cut.mkv'
ff('-i', REF, '-filter_complex', "[0:v]split[a][b];[a]trim=end_frame=90[a1];[b]trim=start_frame=90,setpts=PTS-STARTPTS,hflip,eq=brightness=-0.12:saturation=0.6[b1];[a1][b1]concat=n=2:v=1",
   '-c:v', 'ffv1', str(cut))
modes = {
    'crf23': ['-crf', '23', '-x264-params', 'keyint=30:min-keyint=30'],
    'cbr_idr': ['-b:v', '1500k', '-maxrate', '1500k', '-bufsize', '100k', '-x264-params', 'keyint=30:min-keyint=30:nal-hrd=cbr:bframes=0:rc-lookahead=0:sync-lookahead=0'],
    'cbr_ir': ['-b:v', '1500k', '-maxrate', '1500k', '-bufsize', '100k', '-x264-params', 'keyint=30:intra-refresh=1:nal-hrd=cbr:bframes=0:rc-lookahead=0:sync-lookahead=0'],
}
ref = yplanes(str(cut)); out['rc'] = {}
for k, a in modes.items():
    p = V / f'rc_{k}.mp4'
    ff('-i', str(cut), '-c:v', 'libx264', '-preset', 'medium', *a, '-an', str(p))
    s = [x for _, x in frames(str(p))]; q = psnr(yplanes(str(p)), ref)
    out['rc'][k] = dict(sizes=s, psnr=[round(x, 2) for x in q])
    print(f'{k:8s} total {sum(s)*8/6/1000:6.0f} kbit/s  max frame {max(s)/1000:5.1f} kB  median {np.median(s)/1000:4.1f} kB  '
          f'PSNR mean {q.mean():.2f} min {q.min():.2f} (frames 88-96: {" ".join(f"{x:.1f}" for x in q[88:97])})')

# 3. Packet loss -----------------------------------------------------------------------------------------------------
def nals(b):
    idx = [m.start() for m in re.finditer(b'\x00\x00\x01', b)]
    return [b[i:j] for i, j in zip(idx, idx[1:] + [len(b)])]
refd = yplanes(REF); out['loss'] = {}
for k, xp in {'idr60': 'keyint=60:min-keyint=60', 'idr15': 'keyint=15:min-keyint=15', 'ir60': 'keyint=60:intra-refresh=1', 'ir15': 'keyint=15:intra-refresh=1'}.items():
    hb = V / f'loss_{k}.h264'
    ff('-i', REF, '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', '2000k', '-maxrate', '2000k', '-bufsize', '200k',
       '-x264-params', f'{xp}:bframes=0:slice-max-size=1200:scenecut=0', '-bsf:v', 'h264_mp4toannexb', '-f', 'h264', str(hb))
    data = hb.read_bytes(); units = nals(data)
    slices = [i for i, u in enumerate(units) if (u[3] & 0x1f) in (1, 5)]
    random.seed(3); drop = set(random.sample(slices, max(1, len(slices) // 100)))
    lossy = V / f'loss_{k}_drop.h264'
    lossy.write_bytes(b''.join(u for i, u in enumerate(units) if i not in drop))
    clean = psnr(yplanes(str(hb)), refd); lq = psnr(yplanes(str(lossy)), refd)
    out['loss'][k] = dict(clean=[round(x, 2) for x in clean], lossy=[round(x, 2) for x in lq],
                          dropped_frames=sorted({sum(1 for j in slices if j <= i and (units[j][3] & 0x1f) in (1, 5) and units[j][4] & 0x80) - 1 for i in drop}))
    bad = (clean - lq) > 1.0
    print(f'{k:6s} {len(slices)} slices, dropped {len(drop)}; clean PSNR {clean.mean():.2f}, lossy mean {lq.mean():.2f} min {lq.min():.2f}; '
          f'frames >1 dB worse: {bad.sum()} of {len(lq)}; avg slices/frame {len(slices)/len(clean):.1f}')
(HERE / 'gop.json').write_text(json.dumps(out))
