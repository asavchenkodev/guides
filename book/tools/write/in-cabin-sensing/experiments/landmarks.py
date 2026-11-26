"""Real face-landmark run (MediaPipe Face Landmarker, 478 points + blendshapes + head pose) on a public-domain
NASA portrait (skimage.data.astronaut), then a geometry experiment on the model's own 3D landmarks:
how the eye aspect ratio (EAR) changes with head pitch/yaw and with simulated eyelid closure.

Run (from a scratch dir that holds face_landmarker.task, downloaded from
storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task):
    python3 landmarks.py /path/to/face_landmarker.task /path/to/out_dir
"""
import sys, time, math
import numpy as np
import mediapipe as mp
from skimage import data
import cv2

task, outdir = sys.argv[1], sys.argv[2]
img = data.astronaut()                      # 512x512 RGB, public domain (NASA)
H, W = img.shape[:2]
V = mp.tasks.vision
opts = V.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=task),
                               output_face_blendshapes=True, output_facial_transformation_matrixes=True,
                               num_faces=1)
lm = V.FaceLandmarker.create_from_options(opts)
mpimg = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img))
res = lm.detect(mpimg)
ts = []
for _ in range(30):
    t0 = time.perf_counter(); lm.detect(mpimg); ts.append((time.perf_counter() - t0) * 1e3)
pts = np.array([[p.x * W, p.y * H, p.z * W] for p in res.face_landmarks[0]])
print(f"landmarks: {len(pts)}  median CPU time per frame (detector+mesh+blendshapes): {np.median(ts):.1f} ms")

# EAR with the 6-point definition of Soukupova & Cech (2016) on MediaPipe indices
EYES = {'right': [33, 160, 158, 133, 153, 144], 'left': [362, 385, 387, 263, 373, 380]}
def ear(P, idx):
    p1, p2, p3, p4, p5, p6 = (P[i, :2] for i in idx)
    return (np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)) / (2 * np.linalg.norm(p1 - p4))
for k, idx in EYES.items():
    print(f"EAR {k} eye: {ear(pts, idx):.3f}")
bs = {c.category_name: c.score for c in res.face_blendshapes[0]}
print("blendshapes eyeBlinkLeft/Right: %.3f %.3f, eyeLookDownLeft %.3f" % (bs['eyeBlinkLeft'], bs['eyeBlinkRight'], bs['eyeLookDownLeft']))
M = np.array(res.facial_transformation_matrixes[0])
R = M[:3, :3]
yaw = math.degrees(math.atan2(-R[2, 0], math.hypot(R[0, 0], R[1, 0])))
pitch = math.degrees(math.atan2(R[2, 1], R[2, 2]))
roll = math.degrees(math.atan2(R[1, 0], R[0, 0]))
print(f"head pose from transformation matrix: yaw {yaw:.1f}  pitch {pitch:.1f}  roll {roll:.1f} deg; translation z {M[2,3]:.1f} cm")
# interocular distance in pixels (outer corners) and iris diameter: what resolution the eye gets
iod = np.linalg.norm(pts[33, :2] - pts[263, :2])
iris = np.linalg.norm(pts[469, :2] - pts[471, :2])
eyew = np.linalg.norm(pts[33, :2] - pts[133, :2])
print(f"outer-corner distance {iod:.0f} px, eye width {eyew:.0f} px, iris diameter {iris:.1f} px")

# ---- geometry experiment on the 3D mesh ----
c = pts.mean(0)
P0 = pts - c
def rot(pitch_deg, yaw_deg):
    a, b = math.radians(pitch_deg), math.radians(yaw_deg)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    return Ry @ Rx
def close_eye(P, frac):
    """Move upper-lid points (p2,p3) toward the lower-lid points by frac of the gap (0 open, 1 shut)."""
    Q = P.copy()
    for idx in EYES.values():
        for up, lo in ((idx[1], idx[5]), (idx[2], idx[4])):
            Q[up] = P[up] + frac * (P[lo] - P[up]) * 0.95
    return Q
def mean_ear(P):
    return np.mean([ear(P, i) for i in EYES.values()])
base = mean_ear(P0)
print(f"\nEAR frontal (mesh, open): {base:.3f}")
print('pitch (rotation about the camera x axis, both signs) vs EAR, eyes open:')
for p in [-30, 0, 10, 20, 30, 40]:
    e = mean_ear(P0 @ rot(p, 0).T)
    print(f"  head pitched {p:2d} deg: EAR {e:.3f} ({e/base*100:.0f}% of frontal)")
print("yaw vs EAR, eyes open:")
for y in [0, 20, 40, 60]:
    e = mean_ear(P0 @ rot(0, y).T)
    print(f"  yaw {y:2d} deg: EAR {e:.3f} ({e/base*100:.0f}%)")
print("eyelid closure vs EAR, frontal:")
for f in [0, 0.3, 0.5, 0.8]:
    print(f"  {int(f*100):2d}% closed: EAR {mean_ear(close_eye(P0, f)):.3f}")

# ---- figure: crop with eye contours, iris points and EAR points ----
vis = cv2.cvtColor(img, cv2.COLOR_RGB2BGR).copy()
x0, y0 = int(pts[:, 0].min()) - 12, int(pts[:, 1].min()) - 18
x1, y1 = int(pts[:, 0].max()) + 12, int(pts[:, 1].max()) + 10
for i, p in enumerate(pts):
    cv2.circle(vis, (int(round(p[0])), int(round(p[1]))), 1, (200, 200, 200), -1, cv2.LINE_AA)
for idx in EYES.values():
    for i in idx:
        cv2.circle(vis, (int(round(pts[i, 0])), int(round(pts[i, 1]))), 2, (40, 160, 230), -1, cv2.LINE_AA)
for i in range(468, 478):
    cv2.circle(vis, (int(round(pts[i, 0])), int(round(pts[i, 1]))), 1, (60, 60, 230), -1, cv2.LINE_AA)
crop = vis[max(0, y0):y1, max(0, x0):x1]
scale = 360 / crop.shape[1]
crop = cv2.resize(crop, (360, int(crop.shape[0] * scale)), interpolation=cv2.INTER_AREA)
cv2.imwrite(f"{outdir}/face-mesh.jpg", crop, [cv2.IMWRITE_JPEG_QUALITY, 82])
print("crop box", max(0, x0), max(0, y0), x1, y1, "->", crop.shape[1], "x", crop.shape[0])
