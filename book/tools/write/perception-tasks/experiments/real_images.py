"""Real-image figures added 2026-11-14 (f-6-2, f-6-3 photo inset, f-8-2, f-13-1).

All pixels come from the comma2k19 example segment (MIT, comma.ai):
  Example_1/b0c9d2329ad1606b|2018-08-02--08-34-47/40/video.hevc  (1164x874, 20 fps, 1200 frames)
  .../global_pose/frame_positions                                  (ECEF, metres, one row per frame)
Usage: python3 real_images.py VIDEO FRAME_POSITIONS OUT_IMG_DIR SOURCES_DIR
Needs opencv-python-headless and numpy. Prints every number quoted in the chapter.
"""
import json, sys
from pathlib import Path
import cv2, numpy as np

video, fpos, out, src = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
HERE = Path(__file__).resolve().parent
ROW0, ROW1 = 110, 560                     # same crop as street.jpg: bonnet and dashboard removed
NEED = [20, 60, 100, 205, 206, 480, 1140]
JPG = [cv2.IMWRITE_JPEG_QUALITY, 82]

cap, frames, n = cv2.VideoCapture(video), {}, 0
while len(frames) < len(NEED):
    ok, f = cap.read()
    if not ok:
        break
    if n in NEED:
        frames[n] = f
        cv2.imwrite(str(src / f'comma2k19-example1-seg40-frame{n:04d}.png'), f)
    n += 1
crop = lambda k: frames[k][ROW0:ROW1]

# distance driven from each frame to frame 113 (the chapter's street image)
p = np.load(fpos)
d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
print('speed at frame 205 (m/s, from positions, 20 fps):', round(float((d[215] - d[195]) / 1.0), 1))
print('distance driven to frame 113 (m):', {k: round(float(d[113] - d[k]), 1) for k in (20, 60, 100)})

# ---- f-6-2: traffic lights on the approach -------------------------------------------------------
cv2.imwrite(str(out / 'tl-approach.jpg'), crop(20), JPG)


def blobs(img, cond, y0, y1):
    b, g, r = [img[..., i].astype(int) for i in range(3)]
    m = cond(r, g, b).astype(np.uint8)
    m[:y0] = 0
    m[y1:] = 0
    k, _, st, cen = cv2.connectedComponentsWithStats(m)
    return [(int(cen[i][0]), int(cen[i][1]), int(st[i][2]), int(st[i][3])) for i in range(1, k) if st[i][4] >= 12]


green = lambda r, g, b: (g - r > 45) & (g > 110)
red = lambda r, g, b: (r - g > 60) & (r > 130)
print('frame 20 lit green lenses (x, y, w, h), full-frame px:', blobs(frames[20], green, 250, 420))
print('frame 20 lit red lenses   (x, y, w, h), full-frame px:', blobs(frames[20], red, 330, 390))
# the mast-arm light over the ego lanes, followed by hand: frame -> lens centre in full-frame px
TRACK = {20: (612, 340), 60: (615, 310), 100: (640, 233)}
for k, (cx, cy) in TRACK.items():
    z = frames[k][cy - 18:cy + 18, cx - 24:cx + 24]
    cv2.imwrite(str(out / f'tl-zoom-{k:03d}.png'), cv2.resize(z, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST))
    b = [t for t in blobs(frames[k], green, cy - 10, cy + 10) if abs(t[0] - cx) < 10]
    print(f'frame {k}: lit lens blob w x h =', b[0][2:] if b else None)
f = 910.0                                 # comma2k19 camera_intrinsics.txt
print('geometric size of a 0.30 m lens at 60/80 m with f=910 px:', round(f * .3 / 60, 1), round(f * .3 / 80, 1))

# ---- f-6-3 inset: a real US school sign in fog --------------------------------------------------
s = frames[1140][230:350, 800:960]
cv2.imwrite(str(out / 'sign-school.png'), cv2.resize(s, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST))
sb = blobs(frames[1140], lambda r, g, b: (r > 150) & (g > 150) & (b < 110), 230, 350)
print('school sign yellow blob (x, y, w, h):', sb)

# ---- f-8-2: optical flow between consecutive frames (DIS, a classic method) ----------------------
ga, gb = [cv2.cvtColor(crop(k), cv2.COLOR_BGR2GRAY) for k in (205, 206)]
flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(ga, gb, None)
mag = np.hypot(flow[..., 0], flow[..., 1])
reg = {'white car in the next lane': (800, 280, 990, 370), 'parked car, right edge': (1030, 280, 1150, 370),
       'parked cars, far left': (50, 280, 180, 300), 'car near the vanishing point': (645, 265, 690, 295),
       'road just ahead': (300, 400, 500, 440)}
for name, (x0, y0, x1, y1) in reg.items():
    print(f'flow median |v| {name}: {np.median(mag[y0:y1, x0:x1]):.1f} px/frame')
SAT = 30.0                                # px/frame at full colour saturation
hsv = np.zeros(flow.shape[:2] + (3,), np.uint8)
hsv[..., 0] = (np.degrees(np.arctan2(flow[..., 1], flow[..., 0])) % 360 / 2).astype(np.uint8)
hsv[..., 1] = np.clip(mag / SAT * 255, 0, 255).astype(np.uint8)
hsv[..., 2] = 255
cv2.imwrite(str(out / 'flow-frame.jpg'), crop(205), JPG)
cv2.imwrite(str(out / 'flow-color.jpg'), cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR), JPG)
step, vec = 48, []
for y in range(step // 2, ROW1 - ROW0, step):
    for x in range(step // 2, 1164, step):
        u, v = np.median(flow[y - 6:y + 7, x - 6:x + 7].reshape(-1, 2), axis=0)
        vec.append([x, y, round(float(u), 1), round(float(v), 1)])
(HERE / 'flow_vectors.json').write_text(json.dumps({'sat_px': SAT, 'vectors': vec}))
print('flow vectors:', len(vec))

# ---- f-13-1: degradation tiles ----------------------------------------------------------------
cv2.imwrite(str(out / 'wiper.jpg'), frames[480][ROW0:ROW1, 0:700], JPG)
cv2.imwrite(str(out / 'fog.jpg'), frames[1140][ROW0:ROW1, 400:1100], JPG)
