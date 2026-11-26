"""Numbers quoted in the truck perception chapter (sections 1, 3, 6, 8, 10).
Run: python3 truck_numbers.py   (numpy only)"""
import math
import numpy as np

print("== 1.2 / 2.3 direct vision in front of the cab (illustrative cab geometry) ==")
# eye height, lower window edge height and its distance ahead of the eye, cab front distance ahead of eye
for name, eye, sill_h, sill_dx, front_dx in [("high long-haul cab", 2.50, 1.90, 0.90, 1.20),
                                              ("low-entry city cab", 1.75, 1.00, 0.95, 1.10),
                                              ("passenger car", 1.20, 1.00, 1.90, 2.10)]:
    k = (eye - sill_h) / sill_dx                       # slope of the sight line over the sill
    ground = eye / k - front_dx                        # first visible ground point ahead of the vehicle front
    child_head = (eye - 1.10) / k - front_dx           # 1.10 m tall child (~5-6 years): top of head visible from
    print(f"{name:20s} ground hidden up to {ground:5.2f} m ahead; 1.10 m child hidden closer than {max(child_head,0):4.2f} m")

print("side windows: eye 2.5 m high, 0.6 m left of centre, sill 1.9 m; cab half width 1.25 m")
for side, dy in (("nearside (passenger)", 1.85), ("driver side", 0.65)):
    k = (2.5 - 1.9) / dy
    print(f"  {side:20s} ground hidden up to {2.5/k-dy:4.2f} m beside the cab; 1.10 m child hidden within {(2.5-1.1)/k-dy:4.2f} m")

print("\n== 3.4 flat-ground monocular range: error per 1 deg of pitch error ==")
for h in (1.3, 2.5):
    for d in (10, 30, 50):
        a = math.atan2(h, d); a2 = a - math.radians(1.0)
        print(f"h={h} m d={d:2d} m: true angle {math.degrees(a):5.2f} deg, range with 1 deg pitch error {h/math.tan(a2):6.1f} m (err {h/math.tan(a2)-d:+5.1f} m)")

print("\n== 6.4 steady-state off-tracking, tractor-semitrailer ==")
L1, a = 3.6, 0.5                                       # tractor wheelbase, fifth wheel ahead of rear axle
for L2 in (7.0, 7.7, 8.2):
    for R1 in (10.0, 12.0, 20.0):                       # tractor rear-axle centre radius
        Rf = math.hypot(R1, L1); Rh = math.hypot(R1, a); R2 = math.sqrt(Rh**2 - L2**2)
        th = math.degrees(math.asin(L2 / Rh) - math.atan2(a, R1))   # checked against the ODE in articulation_fusion.py
        print(f"L2={L2} R1={R1:4.1f}: front axle R {Rf:5.2f}, trailer axle R {R2:5.2f}, off-tracking {Rf-R2:4.2f} m, articulation {th:4.1f} deg")

print("\n== 8.2 stopping distance from 80 km/h (assumptions in the chapter) ==")
v = 80 / 3.6
for name, lat, dec in [("car (0.2 s brake build-up, 9 m/s2)", 0.2, 9.0), ("truck loaded (0.45 s, 5 m/s2)", 0.45, 5.0)]:
    print(f"{name}: build-up {v*lat:4.1f} m + braking {v*v/(2*dec):4.1f} m = {v*lat + v*v/(2*dec):5.1f} m")
print(f"1.5 s of warning before braking at 80 km/h adds {1.5*v:4.1f} m")

print("\n== 10.1 viewpoint: depression angle to a pedestrian's feet ==")
for d in (5, 10, 30):
    print(f"d={d:2d} m: car camera 1.3 m {math.degrees(math.atan2(1.3,d)):5.1f} deg, truck windscreen camera 2.6 m {math.degrees(math.atan2(2.6,d)):5.1f} deg")
