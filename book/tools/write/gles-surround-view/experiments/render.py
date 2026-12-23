"""Builds remap meshes and jobs for sv_gles, renders the chapter pictures, prints the numbers quoted in the text.
python3 render.py FRAMES_DIR OUT_DIR"""
import struct, subprocess, sys
import numpy as np
from pathlib import Path
from PIL import Image
from scene import CAMS, NAMES, GAIN, W, H, project
HERE = Path(__file__).resolve().parent
CX0, CY0 = 2.35, 0.95                       # car corner: seams start here


def weights(x, y, half):
    """Blend weight of front, left, rear, right at a ground/bowl position; half = half width of the seam in degrees."""
    def end(xx):
        phi = np.degrees(np.arctan2(np.abs(y) - CY0, xx - CX0))
        t = np.clip((45 + half - phi) / (2 * half), 0, 1) if half > 0 else (phi < 45).astype(float)
        return t * t * (3 - 2 * t)
    f, r = end(x), end(-x); s = np.clip(1 - f - r, 0, 1)
    return np.stack([f, s * (y > 0), r, s * (y <= 0)], -1)


def top_grid(cell, ex=6.0, ey=5.0):
    nx, ny = int(round(2 * ex / cell)) + 1, int(round(2 * ey / cell)) + 1
    x, y = np.meshgrid(np.linspace(-ex, ex, nx), np.linspace(-ey, ey, ny), indexing='ij')
    return np.stack([x, y, 0 * x], -1)


def bowl_grid(nr=70, na=181, a=5.0, b=3.8, rmax=2.25, k=2.6):
    rho, ang = np.meshgrid(np.linspace(0.18, rmax, nr), np.linspace(0, 2 * np.pi, na), indexing='ij')
    return np.stack([a * rho * np.cos(ang), b * rho * np.sin(ang), k * np.maximum(rho - 1, 0) ** 2], -1)


def tris(n, m):
    i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1], i[1:, :-1], i[:-1, 1:], i[1:, 1:]
    return np.stack([a, b, d, a, d, c], -1).reshape(-1, 6).reshape(-1, 3)


def cam_meshes(P, half):
    w = weights(P[..., 0], P[..., 1], half); T = tris(*P.shape[:2]); out = []
    for k, n in enumerate(NAMES):
        u, v, th = project(n, P)
        bad = (th > np.radians(95)) | (u < 0) | (u > W) | (v < 0) | (v > H)
        wk = w[..., k]
        vt = np.concatenate([P, (u / W)[..., None], (v / H)[..., None], wk[..., None]], -1).reshape(-1, 6).astype('f4')
        use = (wk.reshape(-1)[T] > 0).any(1) & ~(bad.reshape(-1)[T]).any(1)
        out.append((vt, T[use].astype('u4')))
    return out


def loft(xs, half_w, z0, z1, mat, n=48, p=3.2):
    a = np.linspace(0, 2 * np.pi, n); c, s = np.cos(a), np.sin(a)
    sg = lambda q: np.sign(q) * np.abs(q) ** (2 / p)
    P = np.stack([np.stack([np.full(n, x), w * sg(c), (b + t) / 2 + (t - b) / 2 * sg(s)], -1) for x, w, b, t in zip(xs, half_w, z0, z1)])
    du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = np.cross(du, dv)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    ctr = np.stack([xs, 0 * xs, (z0 + z1) / 2], -1)[:, None]; N *= np.sign((N * (P - ctr)).sum(-1, keepdims=True) + 1e-9)
    return np.concatenate([P, N, np.broadcast_to(mat, P.shape[:2] + (4,))], -1).reshape(-1, 10), tris(len(xs), n)


def car():
    S = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0), 0, 1))
    a = np.linspace(0, 2 * np.pi, 48); parts = []; sg = lambda q: np.sign(q) * np.abs(q) ** 0.5
    for i, al in enumerate((-0.35, -0.5, -0.999)):         # soft contact shadow, also covers the area no camera sees
        P = np.stack([np.stack([q * (2.62 - 0.07 * i) * sg(np.cos(a)), q * (1.20 - 0.07 * i) * sg(np.sin(a)), 0 * a + 0.004 + 0.002 * i], -1) for q in (0.0, 1.0)])
        parts.append((np.concatenate([P, 0 * P, np.broadcast_to((0.03, 0.03, 0.04, al), (2, 48, 4))], -1).reshape(-1, 10), tris(2, 48)))
    x = 2.3 * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 70)); e = np.sqrt(np.clip(1 - (np.abs(x) / 2.301) ** 7, 0.0004, 1))
    parts += [loft(x, 0.92 * (0.45 + 0.55 * e) * e ** .3, 0.24 + 0.12 * (1 - e), 0.24 + (0.66 - 0.10 * S(0.6, 2.2, x)) * e, (0.02, 0.22, 0.26, 0.28))]
    x = np.linspace(-1.75, 1.12, 60); r = S(-1.75, -0.75, x) * (1 - S(0.05, 1.12, x))
    parts.append(loft(x, 0.60 + 0.16 * r, np.full(60, 0.6), 0.80 + 0.64 * r, (0.015, 0.018, 0.022, 0.12), p=4))
    x = np.linspace(-0.98, 0.22, 30); r = np.clip(np.sin(np.pi * (x + .98) / 1.2), 0, 1) ** .25
    parts.append(loft(x, 0.70 * r, np.full(30, 1.38), 1.385 + 0.075 * r, (0.02, 0.22, 0.26, 0.28), p=5))
    for wx in (1.42, -1.42):
        for wy in (0.77, -0.77):
            a = np.linspace(0, 2 * np.pi, 40); t = np.array([-.12, -.11, .11, .12]); rr = np.array([0, .33, .33, 0])
            P = np.stack([np.stack([wx + q * np.cos(a), np.full(40, wy + s), 0.33 + q * np.sin(a)], -1) for s, q in zip(t, rr)])
            N = np.stack([np.stack([0 * a, np.full(40, np.sign(s)), 0 * a], -1) if q == 0 else np.stack([np.cos(a), 0 * a, np.sin(a)], -1) for s, q in zip(t, rr)])
            parts.append((np.concatenate([P, N, np.broadcast_to((0.02, 0.02, 0.02, 0.8), (4, 40, 4))], -1).reshape(-1, 10), tris(4, 40)))
    # guide lines: predicted path for a slight left turn, drawn last with blending
    s = np.linspace(2.5, 6.4, 40); th = (s - 2.5) / 11.0
    for off in (1.0, -1.0):
        c = np.stack([2.5 + 11 * np.sin(th), 11 * (1 - np.cos(th))], -1); nn = np.stack([-np.sin(th), np.cos(th)], -1)
        P = np.stack([np.concatenate([c + nn * (off + q), np.full((40, 1), 0.012)], -1) for q in (-.05, .05)])
        parts.append((np.concatenate([P, 0 * P, np.broadcast_to((1.0, 0.80, 0.10, -0.85), (2, 40, 4))], -1).reshape(-1, 10), tris(2, 40)))
    v, t, o = [], [], 0
    for a, b in parts:
        v.append(a); t.append(b + o); o += len(a)
    return np.concatenate(v).astype('f4'), np.concatenate(t).astype('u4')


def look(eye, at, fov, asp, near=0.3, far=60):
    eye, at = np.array(eye, float), np.array(at, float); f = at - eye; f /= np.linalg.norm(f)
    s = np.cross(f, (0, 0, 1.0)); s /= np.linalg.norm(s); u = np.cross(s, f)
    V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = s, u, -f; V[:3, 3] = -V[:3, :3] @ eye
    t = 1 / np.tan(np.radians(fov) / 2); Q = np.zeros((4, 4)); Q[0, 0], Q[1, 1] = t / asp, t
    Q[2, 2], Q[2, 3], Q[3, 2] = (far + near) / (near - far), 2 * far * near / (near - far), -1
    return Q @ V


def top_mvp(ex=6.0, ey=5.0):                      # car points right in the picture
    M = np.zeros((4, 4)); M[0, 0], M[1, 1], M[2, 2], M[3, 3] = 1 / ex, 1 / ey, -0.1, 1
    return M


def render(frames, out, size, mvp, meshes, eye=(0, 0, 10), gain=None, car_mesh=None, msaa=4, mode=2):
    gain = np.ones((4, 3)) if gain is None else gain
    b = struct.pack('4i', *size, msaa, mode) + np.asarray(mvp, 'f4').T.tobytes() + np.asarray(eye, 'f4').tobytes() + np.asarray(gain, 'f4').tobytes()
    for v, t in meshes:
        b += struct.pack('2i', len(v), t.size) + v.tobytes() + t.tobytes()
    v, t = car_mesh if car_mesh else (np.zeros((0, 10), 'f4'), np.zeros((0, 3), 'u4'))
    b += struct.pack('2i', len(v), t.size) + v.tobytes() + t.tobytes()
    job = Path(out).with_suffix('.job'); job.write_bytes(b); ppm = Path(out).with_suffix('.ppm')
    subprocess.run([str(HERE / 'sv_gles'), str(frames), str(job), str(ppm)], check=True)
    im = Image.open(ppm).convert('RGB'); im.load(); job.unlink(); ppm.unlink(); im.save(out)
    return im


if __name__ == '__main__':
    fr, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(exist_ok=True)
    G = np.array([[1 / g for g in GAIN[n]] for n in NAMES]); cm = car()
    top = top_grid(0.10); R = lambda *a, **k: render(fr, *a, **k)
    R(out / 'top-hard.png', (1080, 900), top_mvp(), cam_meshes(top, 0), car_mesh=cm)
    R(out / 'top-gain.png', (1080, 900), top_mvp(), cam_meshes(top, 0), gain=G, car_mesh=cm)
    R(out / 'top-blend.png', (1080, 900), top_mvp(), cam_meshes(top, 9), gain=G, car_mesh=cm)
    eye = (-6.6, -3.4, 4.6); mv = look(eye, (0.9, 0.3, 0.2), 50, 16 / 9); bm = cam_meshes(bowl_grid(), 9)
    R(out / 'bowl.png', (1600, 900), mv, bm, eye=eye, gain=G, car_mesh=cm)
    flat = top_grid(0.10, 14, 14)
    R(out / 'flat3d.png', (1600, 900), mv, cam_meshes(flat, 9), eye=eye, gain=G, car_mesh=cm)
    for m, n in enumerate(('albedo', 'diffuse', 'full')):
        R(out / f'car-{n}.png', (1600, 900), mv, bm, eye=eye, gain=G, car_mesh=cm, mode=m)
    R(out / 'car-nomsaa.png', (800, 450), mv, bm, eye=eye, gain=G, car_mesh=cm, msaa=0)
    R(out / 'car-msaa.png', (800, 450), mv, bm, eye=eye, gain=G, car_mesh=cm, msaa=4)
    for c in (2.0, 1.0, 0.5, 0.1):
        R(out / f'mesh-{c}.png', (1080, 900), top_mvp(), cam_meshes(top_grid(c), 9), gain=G, car_mesh=cm)
    # interpolation error of the mesh, in camera pixels, for the part of the top view each camera covers
    print('bowl vertices', len(bm[0][0]), ' car triangles', len(cm[1]))
    print('cell[m]  vertices  mean  p95  max error [camera px]  | max error on the ground [cm]')
    for c in (2.0, 1.0, 0.5, 0.25, 0.1, 0.05):
        g = top_grid(c); err, eg = [], []
        for k, n in enumerate(NAMES):
            u, v, th = project(n, g); q = np.stack([u, v], -1); ok = th < np.radians(95)
            fr_ = np.linspace(0, 1, 9)[1:-1]
            for s in fr_:
                for t in fr_:                                # triangle (a,b,d) or (a,d,c), same split as tris()
                    a, b, cc, d = q[:-1, :-1], q[1:, :-1], q[:-1, 1:], q[1:, 1:]
                    li = a + s * (b - a) + t * (d - b) if s >= t else a + t * (cc - a) + s * (d - cc)
                    P = g[:-1, :-1] + np.array([s * c, t * c, 0])
                    ue, ve, the = project(n, P); w = weights(P[..., 0], P[..., 1], 9)[..., k]
                    use = (w > 0) & ok[:-1, :-1] & ok[1:, 1:] & ok[1:, :-1] & ok[:-1, 1:] & ~((abs(P[..., 0]) < 2.75) & (abs(P[..., 1]) < 1.3))
                    e = np.hypot(li[..., 0] - ue, li[..., 1] - ve)
                    du = np.hypot(*(np.array(project(n, P + (0.01, 0, 0))[:2]) - np.array([ue, ve]))); dv = np.hypot(*(np.array(project(n, P + (0, 0.01, 0))[:2]) - np.array([ue, ve])))
                    err.append(e[use]); eg.append((e / np.minimum(du, dv))[use])
        e, eg = np.concatenate(err), np.concatenate(eg)
        print(f'{c:5.2f} {g.shape[0] * g.shape[1]:8d}  {e.mean():6.2f} {np.percentile(e, 95):6.2f} {e.max():6.2f}  | {eg.max():6.1f}')
    u = np.linspace(0.5, 1, 200001); e16 = np.abs(u.astype('f2').astype(float) - u) * W
    print('float16 texture coordinate 0.5..1: step %.2f px, max rounding error %.2f px of 1920' % (W * 2 ** -11, e16.max()))
    # where the top of a pole lands on the ground
    for hz in (0.3, 0.6, 0.65):
        for n in ('front', 'left'):
            p = np.array([3.75, 2.35]); c = np.array(CAMS[n][0]); k = c[2] / (c[2] - hz)
            print(f'pole 1.0 m, point at {hz} m: {n} paints it at', np.round(c[:2] + (p - c[:2]) * k, 2))
    # sampling density of the top view: camera pixels per output pixel (1080 px for 12 m)
    for x, y, n in ((3.0, 0.0, 'front'), (5.9, 0.0, 'front'), (5.9, 4.0, 'front'), (0.7, 1.5, 'left'), (0.7, 4.9, 'left')):
        P = np.array([x, y, 0.0]); s = 12 / 1080
        J = [np.hypot(*(np.array(project(n, P + d)[:2]) - np.array(project(n, P)[:2]))) for d in ((s, 0, 0), (0, s, 0))]
        print(f'{n} at ({x},{y}): camera px per output px = {J[0]:.2f} along x, {J[1]:.2f} along y')
