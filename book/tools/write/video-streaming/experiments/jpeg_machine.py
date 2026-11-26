#!/usr/bin/env python3
"""JPEG step by step and compression vs. machine vision, on frame 0 / frames of the synthetic drive sequence.

1. One 8x8 luma block across a lane-marking edge: level shift, 2-D DCT-II, IJG quantisation table at quality 75/50/20,
   number of non-zero coefficients. Writes the block to jpeg_block.json for the interactive figure.
2. JPEG (OpenCV/libjpeg) quality sweep on the whole frame: bytes, bits per pixel, PSNR-Y. Lossless PNG for comparison.
3. Machine vision proxy: ORB keypoints matched between frames 60 and 61 (RANSAC homography inliers on the road
   region is not meaningful in 3-D, so we count cross-checked matches whose displacement agrees with the
   lossless reference within 2 px) after x264 at several CRF values.
4. Region-of-interest coding: ffmpeg addroi gives the lead-car region a lower QP; bitrate and PSNR inside/outside.
usage: jpeg_machine.py REF.mkv
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2
REF = sys.argv[1]; V = Path('/tmp/claude-0/v'); HERE = Path(__file__).parent; W, H = 1280, 720

def yframes(path, n=None):
    a = ['ffmpeg', '-v', 'error', '-i', path] + (['-frames:v', str(n)] if n else []) + ['-f', 'rawvideo', '-pix_fmt', 'gray', '-']
    return np.frombuffer(subprocess.run(a, capture_output=True).stdout, np.uint8).reshape(-1, H, W)
def psnr(a, b): return 10 * np.log10(255 ** 2 / ((a.astype(float) - b) ** 2).mean())

Y = yframes(REF, 62)
# 1. one block -------------------------------------------------------------------------------------------------------
QL = np.array([16,11,10,16,24,40,51,61,12,12,14,19,26,58,60,55,14,13,16,24,40,57,69,56,14,17,22,29,51,87,80,62,
               18,22,37,56,68,109,103,77,24,35,55,64,81,104,113,92,49,64,78,87,103,121,120,101,72,92,95,98,112,100,103,99]).reshape(8, 8)
def qtable(q): s = 5000 / q if q < 50 else 200 - 2 * q; return np.clip((QL * s + 50) // 100, 1, 255)
k = np.arange(8); C = np.sqrt(2 / 8) * np.cos((2 * k[None, :] + 1) * k[:, None] * np.pi / 16); C[0] /= np.sqrt(2)
# find a block on the dashed/solid lane line near the bottom: strongest horizontal gradient in rows 600..680
best = None
for by in range(600, 680, 8):
    for bx in range(0, W - 8, 8):
        b = Y[0, by:by + 8, bx:bx + 8].astype(float)
        if b.max() - b.min() > 120 and (best is None or b.std() > best[0]): best = (b.std(), by, bx)
_, by, bx = best
blk = Y[0, by:by + 8, bx:bx + 8].astype(int)
D = C @ (blk - 128) @ C.T
print(f'block at x={bx} y={by}; values min {blk.min()} max {blk.max()}; DC coefficient {D[0,0]:.0f}')
for q in (90, 75, 50, 20):
    Q = np.round(D / qtable(q)); R = np.clip(C.T @ (Q * qtable(q)) @ C + 128, 0, 255)
    print(f'  quality {q}: non-zero coefficients {int((Q != 0).sum())} of 64, block PSNR {psnr(R, blk):.1f} dB, max error {np.abs(R-blk).max():.0f}')
(HERE / 'jpeg_block.json').write_text(json.dumps(dict(x=bx, y=by, block=blk.tolist())))

# 2. JPEG sweep on the frame ------------------------------------------------------------------------------------------
bgr = cv2.cvtColor(np.ascontiguousarray(subprocess.run(['ffmpeg', '-v', 'error', '-i', REF, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                    capture_output=True).stdout and np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', REF, '-frames:v', '1', '-f', 'rawvideo',
                    '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout, np.uint8).reshape(H, W, 3)), cv2.COLOR_BGR2BGRA)[:, :, :3].copy()
y0 = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)[:, :, 0]
png = cv2.imencode('.png', bgr, [cv2.IMWRITE_PNG_COMPRESSION, 9])[1]
print(f'frame raw RGB {W*H*3/1e6:.2f} MB; PNG lossless {len(png)/1e6:.2f} MB ({W*H*3/len(png):.1f}:1)')
for q in (95, 75, 50, 20, 5):
    j = cv2.imencode('.jpg', bgr, [cv2.IMWRITE_JPEG_QUALITY, q])[1]
    d = cv2.imdecode(j, 1); yd = cv2.cvtColor(d, cv2.COLOR_BGR2YCrCb)[:, :, 0]
    print(f'  JPEG q={q:2d}: {len(j)/1000:6.1f} kB  {len(j)*8/(W*H):.2f} bit/px  ratio {W*H*3/len(j):5.1f}:1  PSNR-Y {psnr(yd, y0):.2f} dB')

# 3. ORB matches vs CRF ----------------------------------------------------------------------------------------------
orb = cv2.ORB_create(3000); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
def flow(a, b):
    ka, da = orb.detectAndCompute(a, None); kb, db = orb.detectAndCompute(b, None)
    ms = bf.match(da, db); return ka, kb, ms, len(ka)
ka, kb, ms, nk = flow(Y[60], Y[61])
reff = {tuple(np.round(ka[m.queryIdx].pt)): np.subtract(kb[m.trainIdx].pt, ka[m.queryIdx].pt) for m in ms}
print(f'reference (lossless): {nk} keypoints, {len(ms)} cross-checked matches')
res = []
for crf in (18, 23, 28, 33, 38, 43):
    p = V / f'orb_{crf}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', REF, '-frames:v', '62', '-c:v', 'libx264', '-crf', str(crf), str(p)], check=True)
    D2 = yframes(str(p)); ka2, kb2, ms2, nk2 = flow(D2[60], D2[61])
    # a match is "good" when its displacement agrees with the reference flow at the nearest reference keypoint (within 2 px)
    pts = np.array(list(reff.keys())); fl = np.array(list(reff.values())); good = 0
    for m in ms2:
        a = np.array(ka2[m.queryIdx].pt); d = np.array(kb2[m.trainIdx].pt) - a
        i = np.argmin(((pts - a) ** 2).sum(1))
        if ((pts[i] - a) ** 2).sum() < 9 and np.abs(fl[i] - d).max() < 2: good += 1
    kbps = p.stat().st_size * 8 / (62 / 30) / 1000
    res.append(dict(crf=crf, kbps=round(kbps), psnr=round(psnr(D2[60], Y[60]), 2), kp=nk2, matches=len(ms2), good=good))
    print(f'  CRF {crf}: {kbps:6.0f} kbit/s PSNR-Y {res[-1]["psnr"]:.2f}  keypoints {nk2}  matches {len(ms2)}  consistent with reference {good}')

# 4. ROI coding (qoffset is scaled by 25 QP in FFmpeg's libx264 wrapper; the first ROI listed wins where they overlap) ------------------------------------------------------------------------------------------------------
roi = (560, 300, 160, 130)      # x, y, w, h around the lead car (frames 0..61)
x, y, w, h = roi
for name, vf in (('flat', 'null'), ('roi', f'addroi=x={x}:y={y}:w={w}:h={h}:qoffset=-0.3,addroi=x=0:y=0:w=iw:h=ih:qoffset=0.06')):
    p = V / f'roi_{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', REF, '-frames:v', '62', '-vf', vf, '-c:v', 'libx264', '-crf', '30', str(p)], check=True)
    D2 = yframes(str(p)); m = np.zeros((H, W), bool); m[y:y + h, x:x + w] = True
    pin = 10 * np.log10(255 ** 2 / np.mean([((D2[i].astype(float) - Y[i]) ** 2)[m].mean() for i in range(62)]))
    pout = 10 * np.log10(255 ** 2 / np.mean([((D2[i].astype(float) - Y[i]) ** 2)[~m].mean() for i in range(62)]))
    print(f'  {name:4s}: {p.stat().st_size*8/(62/30)/1000:6.0f} kbit/s  PSNR-Y inside ROI {pin:.2f} dB, outside {pout:.2f} dB')
(HERE / 'machine.json').write_text(json.dumps(res))
