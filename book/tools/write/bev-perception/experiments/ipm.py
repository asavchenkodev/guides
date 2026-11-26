"""Worked IPM example for the BEV chapter (section 3).

A pinhole front camera, 1920 x 1080, f = 1200 px, principal point at the image centre, mounted 1.5 m above the road
at the vehicle origin's x = 2.0 m (windscreen), pitched 5 degrees down, no roll or yaw. Vehicle frame ISO 8855:
x forward, y left, z up, origin on the ground below the rear axle.

Run: python3 experiments/ipm.py   (prints every number quoted in section 3 and section 11)
"""
import math
import numpy as np

W, H_IMG = 1920, 1080
F = 1200.0
CX, CY = 960.0, 540.0
CAM_H = 1.5           # camera height above road (m)
CAM_X = 2.0           # camera x position in vehicle frame (m)
PITCH = math.radians(5.0)

K = np.array([[F, 0, CX], [0, F, CY], [0, 0, 1.0]])


def R_vehicle_from_camera(pitch=PITCH, yaw=0.0):
    """Camera optical frame (x right, y down, z forward) -> vehicle frame (x fwd, y left, z up)."""
    # optical -> 'level camera' axes in vehicle orientation
    base = np.array([[0, 0, 1.0],    # vehicle x = optical z
                     [-1.0, 0, 0],   # vehicle y = -optical x
                     [0, -1.0, 0]])  # vehicle z = -optical y
    # pitch down by +pitch: rotate about vehicle y axis
    cp, sp = math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    Rz = np.array([[cy_, -sy_, 0], [sy_, cy_, 0], [0, 0, 1]])
    return Rz @ Ry @ base


def t_vehicle(cam_h=CAM_H):
    return np.array([CAM_X, 0.0, cam_h])


def pixel_to_ground(u, v, pitch=PITCH, cam_h=CAM_H, slope=0.0, yaw=0.0):
    """Intersect the ray of pixel (u, v) with the plane z = slope * (x - CAM_X) (slope: rise per metre)."""
    R = R_vehicle_from_camera(pitch, yaw)
    d = R @ np.linalg.solve(K, np.array([u, v, 1.0]))
    o = t_vehicle(cam_h)
    # plane: z - slope*(x - CAM_X) = 0  ->  o_z + s d_z - slope*(o_x + s d_x - CAM_X) = 0
    den = d[2] - slope * d[0]
    if den >= 0:
        return None  # ray does not hit the plane in front
    s = -(o[2] - slope * (o[0] - CAM_X)) / den
    return o + s * d


def ground_to_pixel(X, Y, Z=0.0, pitch=PITCH, cam_h=CAM_H, yaw=0.0):
    R = R_vehicle_from_camera(pitch, yaw)
    pc = R.T @ (np.array([X, Y, Z]) - t_vehicle(cam_h))
    p = K @ pc
    return p[:2] / p[2]


def homography(pitch=PITCH, cam_h=CAM_H):
    """H maps ground (X, Y, 1) to pixel (u, v, 1): H = K [r1 r2 t] in camera coordinates."""
    R = R_vehicle_from_camera(pitch)
    Rc = R.T                      # vehicle -> camera
    tc = -Rc @ t_vehicle(cam_h)
    return K @ np.column_stack([Rc[:, 0], Rc[:, 1], tc])


def main():
    np.set_printoptions(precision=4, suppress=True)
    print('horizon row v_h =', round(CY - F * math.tan(PITCH), 1))
    H = homography()
    print('H (ground -> pixel), normalised so H[2,2]=1:\n', H / H[2, 2])
    for (u, v) in [(960, 700), (1300, 700), (960, 600), (960, 560)]:
        g = pixel_to_ground(u, v)
        print(f'pixel ({u},{v}) -> ground X={g[0]:.2f} m, Y={g[1]:.2f} m (range from camera {g[0]-CAM_X:.2f} m)')
    # round trip
    print('ground (20, 0) -> pixel', ground_to_pixel(20, 0), '; (20, -3) ->', ground_to_pixel(20, -3))
    print()
    print('Sensitivity table: true range from camera d, row of the contact point, error of one pixel row, 1 deg pitch error,')
    print('2% uphill slope, 0.1 m camera height error, 0.5 deg yaw error (lateral)')
    rows = []
    for d in [5, 10, 20, 40, 60]:
        u, v = ground_to_pixel(CAM_X + d, 0)
        g1 = pixel_to_ground(u, v - 1)           # one row higher -> farther
        gp = pixel_to_ground(u, v, pitch=PITCH - math.radians(1.0))  # we believe 1 deg less pitch (car nosed down by braking)
        gs = None
        # true scene: road rises 2%; the true contact point is on the slope; IPM assumes flat
        # find pixel of contact point on slope at range d: z = 0.02*d
        us, vs = ground_to_pixel(CAM_X + d, 0, Z=0.02 * d)
        gs = pixel_to_ground(us, vs)
        gh = pixel_to_ground(u, v, cam_h=CAM_H + 0.1)
        lat = d * math.tan(math.radians(0.5))
        rows.append((d, v, g1[0] - CAM_X - d, (gp[0] - CAM_X - d) if gp is not None else float('inf'),
                     (gs[0] - CAM_X - d) if gs is not None else float('inf'), gh[0] - CAM_X - d, lat))
        print(f'd={d:3d} m  row={v:7.1f}  1px:{rows[-1][2]:+6.2f} m  pitch1deg:{rows[-1][3]:+8.2f} m  '
              f'slope2%:{rows[-1][4]:+7.2f} m  h+0.1:{rows[-1][5]:+6.2f} m  yaw0.5deg lateral:{lat:.2f} m')
    print()
    # smearing: object of height Hobj at range d, top of object is painted at d*h/(h-H)
    for Hobj in [0.3, 0.55, 1.0, 1.4, 1.8]:
        d = 10.0
        if Hobj < CAM_H:
            print(f'object {Hobj} m tall at {d} m: top painted at {d*CAM_H/(CAM_H-Hobj):.1f} m')
        else:
            print(f'object {Hobj} m tall at {d} m: top is above the camera, ray never meets the road (smear to the edge)')
    # mono depth from size prior: car height 1.5 m with +-0.15 m prior uncertainty
    print('size prior: 10% height error -> 10% range error at any range (2 m at 20 m)')


if __name__ == '__main__':
    main()
