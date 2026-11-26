#!/usr/bin/env python3
"""Every number quoted in ch/automotive-sensors.html, computed in one place.

Run: python3 sensor_numbers.py   (prints sections in chapter order; no dependencies beyond numpy)
"""
import math
import numpy as np

c = 299_792_458.0
deg = math.pi / 180


def h(t):
    print('\n== ' + t)


h('1.2 wavelengths')
for name, f in [('radar 77 GHz', 77e9), ('radar 24 GHz', 24e9), ('GNSS L1 1575.42 MHz', 1575.42e6),
                ('GNSS L5 1176.45 MHz', 1176.45e6)]:
    print(f'{name:22s} lambda = {c / f * 1e3:.2f} mm')
for T in (20,):
    cs = 331.3 + 0.606 * T
    for f in (40e3, 48e3, 58e3):
        print(f'ultrasonic {f/1e3:.0f} kHz at {T} C: lambda = {cs / f * 1e3:.2f} mm')

h('2.3 stereo vs mono range error')
f_px, B, dd = 1600.0, 0.25, 0.25          # focal length px, baseline m, disparity noise px
for Z in (10, 20, 50, 100):
    d = f_px * B / Z
    print(f'Z={Z:3d} m disparity {d:5.1f} px  stereo sigma_Z = {Z**2 * dd / (f_px * B):5.2f} m'
          f'  mono 8% = {0.08 * Z:4.1f} m  mono pitch 0.1deg h=1.3: {Z**2 * 0.1 * deg / 1.3:5.2f} m')

h('2.5 thermal: Wien peak')
for name, T in [('sun 5772 K', 5772), ('skin 306 K', 306), ('road 290 K', 290), ('hot exhaust 500 K', 500)]:
    print(f'{name:18s} peak {2897.77 / T:6.2f} um')

h('3 FMCW radar')
f0 = 77e9
lam = c / f0
print(f'lambda = {lam*1e3:.3f} mm, Doppler = {2/lam:.1f} Hz per m/s')
for Bw in (0.15e9, 0.3e9, 0.5e9, 1e9, 4e9):
    print(f'B = {Bw/1e9:4.2f} GHz -> range resolution {c/(2*Bw)*100:6.2f} cm')
# example chirp used in the text and as interactive default
Bw, Tramp, Tidle, N, fif = 1e9, 25e-6, 5e-6, 128, 20e6
S = Bw / Tramp
Tr = Tramp + Tidle
print(f'example: B=1 GHz, ramp 25 us, S={S/1e12:.0f} MHz/us, period {Tr*1e6:.0f} us, N={N}')
for R in (1, 50, 75):
    print(f'  beat at {R} m = {2*R*S/c/1e6:.3f} MHz, delay {2*R/c*1e9:.1f} ns')
print(f'  R_max (IF {fif/1e6:.0f} MHz) = {fif*c/(2*S):.1f} m')
print(f'  v_max = {lam/(4*Tr):.1f} m/s = {lam/(4*Tr)*3.6:.0f} km/h; dv = {lam/(2*N*Tr):.3f} m/s; frame {N*Tr*1e3:.2f} ms')
print(f'  phase step per chirp at 1 m/s: {4*math.pi*1*Tr/lam/deg:.1f} deg; Doppler shift during one ramp '
      f'{2*30/lam/1e3:.1f} kHz at 30 m/s vs beat {2*50*S/c/1e6:.1f} MHz at 50 m')
print(f'  range migration over frame at 30 m/s: {30*N*Tr*100:.1f} cm (vs 15 cm bin)')
# long-range mode
Bw2, Tramp2 = 0.3e9, 30e-6
S2 = Bw2 / Tramp2
print(f'long range mode B=0.3 GHz ramp 30 us: res {c/(2*Bw2):.2f} m, beat at 200 m {2*200*S2/c/1e6:.1f} MHz, '
      f'R_max(20 MHz) {fif*c/(2*S2):.0f} m')
h('3.5 angle')
for Nv in (4, 8, 12, 16, 48, 192):
    print(f'N_v={Nv:3d}: angular resolution ~ 2/N = {2/Nv/deg:5.2f} deg at boresight, {2/(Nv*math.cos(60*deg))/deg:5.2f} deg at 60')
print('phase step between elements d=lambda/2 at 10 deg:', f'{180*math.sin(10*deg):.1f} deg')
h('3.7 radar equation: range ratio for RCS')
for name, s in [('car 10 m2', 10), ('motorbike 3 m2', 3), ('pedestrian 0.5 m2', 0.5), ('pedestrian 0.1 m2', 0.1)]:
    print(f'{name:18s} {10*math.log10(s):6.1f} dBsm  range relative to car: {(s/10)**0.25:.2f}')
print(f'doubling range: {40*math.log10(2):.1f} dB')

h('4 lidar')
for R in (1, 100, 200, 300):
    print(f'R={R} m round trip {2*R/c*1e9:.0f} ns')
print(f'1 ns -> {c*1e-9/2*100:.1f} cm')
for prf in (100e3, 375e3, 1e6):
    print(f'pulse rate {prf/1e3:.0f} kHz per channel -> unambiguous {c/(2*prf):.0f} m')
for rho in (0.05, 0.10, 0.80):
    print(f'reflectivity {rho:.2f}: max range relative to 10%: {math.sqrt(rho/0.10):.2f}  (200 m spec -> {200*math.sqrt(rho/0.10):.0f} m)')
for ch, cols, hz in [(32, 1800, 10), (128, 2048, 10), (128, 1024, 20)]:
    pts = ch * cols * hz
    print(f'{ch} ch x {cols} cols x {hz} Hz = {pts/1e6:.2f} Mpts/s, x16 B = {pts*16*8/1e6:.0f} Mbit/s')
for a in (0.05, 0.1, 0.2):
    print(f'{a} deg at 100 m: spacing {100*a*deg*100:.1f} cm')
print(f'FMCW lidar 1550 nm Doppler: {2/1550e-9/1e6:.2f} MHz per m/s')
print(f'motion distortion 10 Hz sweep at 30 m/s: {30*0.1:.1f} m; yaw 20 deg/s during sweep: {20*0.1:.0f} deg')
h('4.8 fog attenuation (Koschmieder alpha = 3.912 / V)')
for V in (1000, 200, 100, 50):
    a = 3.912 / V
    for R in (25, 50, 100):
        print(f'V={V:4d} m R={R:3d} m two-way {10*math.log10(math.exp(-2*a*R)):6.1f} dB', end=' | ')
    print()

h('5 ultrasonic')
for T in (-20, 0, 20, 40):
    print(f'T={T:3d} C: c = {331.3+0.606*T:.1f} m/s')
cs = 343.4
for R in (0.15, 0.3, 1.0, 2.5, 4.5, 5.0):
    print(f'R={R} m: echo after {2*R/cs*1e3:.2f} ms')
print(f'ringing 0.9 ms -> dead zone {0.9e-3*cs/2*100:.0f} cm')
err = (343.4 / (331.3 - 0.606 * 20) - 1)
print(f'assume 20 C at -20 C: range error {err*100:.1f} %  -> at 0.30 m {0.30*err*100:.1f} cm')
print(f'12 sensors one after another at 30 ms each: {12*30} ms; at 5 km/h car moves {5/3.6*0.36:.2f} m')
# trilateration noise: two sensors 0.4 m apart, range noise 1 cm
rng = np.random.default_rng(1)
a = 0.2
for (x, y) in [(0.0, 1.0), (0.6, 1.0), (0.0, 2.5), (1.0, 2.5)]:
    r1 = np.hypot(x + a, y) + rng.normal(0, 0.01, 20000)
    r2 = np.hypot(x - a, y) + rng.normal(0, 0.01, 20000)
    xe = (r1**2 - r2**2) / (4 * a)
    ye = np.sqrt(np.maximum(r1**2 - (xe + a)**2, 0))
    print(f'target ({x},{y}) sigma x = {xe.std()*100:.1f} cm, sigma y = {ye.std()*100:.1f} cm')

h('6 GNSS')
print(f'1 us clock error = {c*1e-6:.0f} m; 1 ns = {c*1e-9:.2f} m')
print(f'L1/L5 ionosphere ratio (f1/f5)^2 = {(1575.42/1176.45)**2:.2f}')
print(f'satellite at 20200 km: signal travel {20200e3/c*1e3:.0f} ms')
h('6.4/6.6 dead reckoning (model of the interactive)')


def dr(t, v, gyro_dph, acc_mg, scale_pct):
    bg = gyro_dph * deg / 3600
    ba = acc_mg * 9.81e-3
    g = 9.81
    wheel = math.hypot(scale_pct / 100 * v * t, 0.5 * v * bg * t * t)
    imu = math.hypot(0.5 * ba * t * t + g * bg * t**3 / 6, 0.5 * v * bg * t * t)
    return wheel, imu


for t in (10, 30, 60, 120):
    w, i = dr(t, 25, 36, 1, 0.5)
    print(f't={t:3d} s v=25 gyro 36 deg/h acc 1 mg scale 0.5%: wheel+gyro {w:6.1f} m  IMU only {i:7.1f} m')
print(f'heading error after 60 s at 36 deg/h: {36/3600*60:.2f} deg')
print(f'accel bias 1 mg alone after 60 s: {0.5*9.81e-3*3600:.1f} m; tilt 0.1 deg -> {9.81*math.sin(0.1*deg)*1000/9.81:.2f} mg')
print(f'tunnel 1 km at 90 km/h: {1000/25:.0f} s')
print('wheel: tyre circumference 2.0 m, 48 teeth x 2 edges ->', f'{2.0/96*100:.1f} cm per edge;',
      f'at 0.2 m/s {0.2/(2.0/96):.1f} edges/s')
print(f'yaw from wheel speeds: track 1.6 m, 0.1 % speed error at 25 m/s -> {25*0.001/1.6/deg:.2f} deg/s')

h('7.4 error vs range models (figure 7.1)')
for d in (10, 30, 60, 100, 150):
    print(f'd={d:3d}: long mono {0.08*d:5.2f} stereo {d*d*0.25/400:6.2f} radar 0.25 lidar 0.03 | lat cam {d*0.15*deg:5.3f} '
          f'radar {d*1*deg:5.2f} lidar {d*0.1*deg/math.sqrt(12):5.3f}')

h('10.1 requirements')


def stop(v_kmh, t_react, a):
    v = v_kmh / 3.6
    return v * t_react + v * v / (2 * a)


print(f'AEB 60 km/h, 0.6 s latency+actuation, 9 m/s2: {stop(60, 0.6, 9):.1f} m (+1-2 s of track confirmation)')
print(f'AEB pedestrian 40 km/h: {stop(40, 0.6, 9):.1f} m')
print(f'ACC 130 km/h stationary end of queue, 1.0 s, 3.5 m/s2: {stop(130, 1.0, 3.5):.0f} m')
print(f'ACC 130 km/h, 1.0 s, 5 m/s2: {stop(130, 1.0, 5):.0f} m')
print(f'lane change: rear car +90 km/h faster (25 m/s), 4 s gap: {25*4:.0f} m')
print(f'cross traffic 50 km/h, 3 s: {50/3.6*3:.0f} m')
print(f'lateral offset 3.5 m lane at 200 m needs angle {math.atan(1.75/200)/deg:.2f} deg (half lane)')
