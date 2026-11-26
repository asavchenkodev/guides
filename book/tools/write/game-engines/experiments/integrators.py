"""Integrator and timestep measurements for game-engines Sections 2 and 5.2.
Run: python3 -I integrators.py
(1) Jump apex with explicit Euler vs semi-implicit Euler at different frame rates (variable-timestep bug).
(2) Spring (k=100 N/m, m=1 kg, x0=1 m) for 10 s: energy drift of explicit Euler, semi-implicit Euler, velocity Verlet.
"""
import math

G, V0 = 9.81, 5.0                       # jump: initial upward speed 5 m/s, exact apex v0^2/2g
print(f"exact apex {V0*V0/(2*G):.4f} m")
for hz in (30, 60, 144, 240):
    dt = 1.0 / hz
    for name in ("explicit", "semi-implicit"):
        y, v, apex = 0.0, V0, 0.0
        while v > 0 or y > 0:
            if name == "explicit":
                y += v * dt; v -= G * dt
            else:
                v -= G * dt; y += v * dt
            apex = max(apex, y)
            if y < 0: break
        print(f"  {hz:3d} Hz {name:13s} apex {apex:.4f} m  ({100*(apex/(V0*V0/(2*G))-1):+.1f} %)")

K, M = 100.0, 1.0
E0 = 0.5 * K * 1.0
for hz in (30, 60, 120):
    dt = 1.0 / hz
    res = []
    for name in ("explicit", "semi-implicit", "verlet"):
        x, v = 1.0, 0.0
        for _ in range(int(10 * hz)):
            if name == "explicit":
                a = -K / M * x; x += v * dt; v += a * dt
            elif name == "semi-implicit":
                v += -K / M * x * dt; x += v * dt
            else:
                a = -K / M * x; x += v * dt + 0.5 * a * dt * dt; a2 = -K / M * x; v += 0.5 * (a + a2) * dt
        E = 0.5 * M * v * v + 0.5 * K * x * x
        res.append(f"{name} E/E0={E/E0:.3g}")
    print(f"spring {hz:3d} Hz: " + ", ".join(res))
# stability limit of semi-implicit Euler for a spring: dt < 2/omega
print(f"semi-implicit stable while dt < 2/omega = {2/math.sqrt(K/M)*1000:.0f} ms")
