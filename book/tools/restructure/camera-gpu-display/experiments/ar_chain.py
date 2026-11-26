"""Numbers quoted in chapter 13 (AR overlays) of camera-gpu-display.

Follows one navigation arrow tip from map coordinates to a pixel on the centre display (camera image)
and on an AR head-up display, then computes the misregistration caused by each error source.
Run: python3 ar_chain.py   (numpy only)
"""
import math
import numpy as np

D2R = math.pi / 180


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def roty(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


# ---------------------------------------------------------------- 1. map -> vehicle
# vehicle frame: x forward, y left, z up, origin on the ground below the rear axle
veh_E, veh_N, veh_yaw = 1250.0, 830.0, 30 * D2R          # pose from localization (ENU, yaw from east)
cam_pos = np.array([2.0, 0.0, 1.30])                     # camera behind the windscreen
cam_pitch = 1.0 * D2R                                     # looks 1 deg down
tip_v = np.array([cam_pos[0] + 40.0, -3.5, 0.0])          # arrow tip: next lane to the right, 40 m ahead of the camera
R_ev = rotz(veh_yaw)                                      # vehicle -> ENU rotation
tip_enu = R_ev @ tip_v + np.array([veh_E, veh_N, 0.0])
print('1 map/ENU   tip = (%.2f, %.2f, %.2f) m' % tuple(tip_enu))
back = R_ev.T @ (tip_enu - np.array([veh_E, veh_N, 0.0]))
print('2 vehicle   tip = (%.2f, %.2f, %.2f) m' % tuple(back))

# ---------------------------------------------------------------- 2. vehicle -> camera -> pixel
W, H, f = 1920, 1080, 1200.0
print('  camera HFOV %.1f deg, VFOV %.1f deg' % (2 * math.degrees(math.atan(W / 2 / f)), 2 * math.degrees(math.atan(H / 2 / f))))


def to_cam(p, pitch=cam_pitch, yaw=0.0, pos=cam_pos):
    q = p - pos
    q = rotz(-yaw) @ q
    q = roty(-pitch) @ q                                  # pitch down = rotate about y (positive pitch looks down)
    # camera optical frame: X right, Y down, Z forward
    return np.array([-q[1], -q[2], q[0]])


def project(c):
    return np.array([W / 2 + f * c[0] / c[2], H / 2 + f * c[1] / c[2]])


c = to_cam(tip_v)
uv = project(c)
print('3 camera    tip = (%.2f, %.2f, %.2f) m (X right, Y down, Z forward)' % tuple(c))
print('4 image     tip = (%.1f, %.1f) px' % tuple(uv))
disp = uv * (1280 / 1920)                                 # centre display shows the whole image at 1280x720
print('5 display   tip = (%.1f, %.1f) px on 1280x720' % tuple(disp))
for d in (15, 30, 40, 60, 80):
    a = math.degrees(math.atan(1.30 / d))
    print('  ground point %2d m ahead: %.2f deg below horizontal, image row %.0f' % (d, a, H / 2 + f * math.tan((a - 1.0) * D2R)))

# ---------------------------------------------------------------- 3. HUD branch
eye = np.array([0.9, 0.37, 1.20])                         # driver's eye (left-hand drive)
VID = 10.0
fov_h, fov_v, look_down = 10.0, 4.0, 2.7                  # degrees; virtual image centred 2.7 deg below horizontal
hud_w, hud_h = 1200, 480                                  # 120 px per degree
v = tip_v - eye
az = math.degrees(math.atan2(-v[1], v[0]))                # positive to the right
el = math.degrees(math.atan2(-v[2], math.hypot(v[0], v[1])))  # positive downwards
# intersection with the virtual image plane (perpendicular to x at VID, tilted by look-down: keep it simple, use angles)
hx = hud_w / 2 + az * hud_w / fov_h
hy = hud_h / 2 + (el - look_down) * hud_h / fov_v
print('6 HUD       tip seen %.2f deg right, %.2f deg down -> virtual-image px (%.0f, %.0f) of %dx%d' % (az, el, hx, hy, hud_w, hud_h))
print('  HUD vertical FOV covers the road from %.1f m to %.1f m' % (1.2 / math.tan((look_down + 2) * D2R), 1.2 / math.tan((look_down - 2) * D2R)))
print('  at %d m the tip is %.0f px per deg; one HUD pixel = %.1f cm laterally at 40 m' % (VID, hud_w / fov_h, 40 * math.tan(D2R / 120) * 100))


# ---------------------------------------------------------------- 4. misregistration
def ground_shift(h, d, dv_deg):
    """Ground distance where the drawn point appears if it is drawn dv_deg lower (positive) than it should be."""
    a = math.atan(h / d) + dv_deg * D2R
    return float('inf') if a <= 0 else h / math.tan(a)


print('\nvertical errors (camera height 1.30 m):')
for dv in (0.1, 0.25, 0.5):
    print('  %.2f deg low : 30 m -> %.1f m, 40 m -> %.1f m, 60 m -> %.1f m' % (dv, ground_shift(1.3, 30, dv), ground_shift(1.3, 40, dv), ground_shift(1.3, 60, dv)))
    print('  %.2f deg high: 30 m -> %.1f m, 40 m -> %.1f m, 60 m -> %.1f m' % (dv, ground_shift(1.3, 30, -dv), ground_shift(1.3, 40, -dv), ground_shift(1.3, 60, -dv)))
print('lateral: 1 deg heading error at 40 m = %.2f m; 0.2 deg = %.2f m' % (40 * math.tan(D2R), 40 * math.tan(0.2 * D2R)))
for yr, lat in ((10, 100), (10, 50), (20, 100)):
    print('latency %d ms at %d deg/s yaw: %.2f deg -> %.2f m at 40 m' % (lat, yr, yr * lat / 1000, 40 * math.tan(yr * lat / 1000 * D2R)))
print('pitch bump 5 deg/s for 50 ms: %.2f deg' % (5 * 0.05))

# parallax: eye offset vs virtual image distance
for de_mm in (10, 50):
    for vid in (2.5, 10.0):
        e = de_mm / 1000 * (1 / vid - 1 / 40)
        print('eye offset %d mm, VID %.1f m, object 40 m: %.2f mrad = %.3f deg' % (de_mm, vid, e * 1000, math.degrees(e)))
e = 0.05 * (1 / 10 - 1 / 40)
print('  50 mm vertical eye error at VID 10 m moves the 40 m point (eye h 1.2 m) to %.1f / %.1f m' % (ground_shift(1.2, 40, math.degrees(e)), ground_shift(1.2, 40, -math.degrees(e))))
ipd = 0.065
for vid in (2.5, 10.0):
    dis = ipd * (1 / vid - 1 / 40)
    print('binocular disparity VID %.1f m vs object at 40 m: %.2f mrad = %.2f deg = %.1f arcmin' % (vid, dis * 1000, math.degrees(dis), math.degrees(dis) * 60))

# ---------------------------------------------------------------- 5. error budget (AR-HUD, point 40 m ahead, eye height 1.2 m)
D, h = 40.0, 1.2
budget = [  # name, vertical deg, horizontal deg, lateral m (direct)
    ('HUD/camera mounting calibration', 0.05, 0.05, 0),
    ('Body pitch after live estimation', 0.10, 0, 0),
    ('Localization heading', 0, 0.20, 0),
    ('Localization lateral position', 0, 0, 0.15),
    ('Map lane geometry', 0, 0, 0.10),
    ('Residual latency 15 ms at 10 deg/s', 0, 0.15, 0),
    ('Eye tracking 10 mm', math.degrees(0.010 * (1 / 10 - 1 / D)), math.degrees(0.010 * (1 / 10 - 1 / D)), 0),
    ('Windscreen warp residual 1 arcmin', 1 / 60, 1 / 60, 0),
]
print('\nerror budget at %.0f m (1-sigma contributions)' % D)
lat2 = lon2 = 0
rows = []
for n, dv, dh, dl in budget:
    lat = D * math.tan(dh * D2R) + dl
    lon = D - ground_shift(h, D, dv) if dv else 0.0
    lat2 += lat ** 2; lon2 += lon ** 2
    rows.append((n, lat, lon))
    print('  %-38s lateral %.3f m  longitudinal %.2f m' % (n, lat, lon))
print('  RSS: lateral %.2f m, longitudinal %.2f m; worst-case sum lateral %.2f m, longitudinal %.2f m' % (
    math.sqrt(lat2), math.sqrt(lon2), sum(r[1] for r in rows), sum(r[2] for r in rows)))

# ---------------------------------------------------------------- 6. same tip 60 m ahead on the HUD
tip60 = np.array([cam_pos[0] + 60.0, -3.5, 0.0])
v = tip60 - eye
az = math.degrees(math.atan2(-v[1], v[0])); el = math.degrees(math.atan2(-v[2], math.hypot(v[0], v[1])))
print('\nHUD tip at 60 m: %.2f deg right, %.2f deg down -> px (%.0f, %.0f)' % (az, el, hud_w / 2 + az * hud_w / fov_h, hud_h / 2 + (el - look_down) * hud_h / fov_v))
