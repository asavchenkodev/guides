"""Numbers quoted in the in-cabin sensing chapter (sections 2, 4 and 6) and data for figs.py.

    pip install pvlib numpy      # pvlib ships the ASTM G173-03 reference solar spectrum
    python3 cabin_numbers.py     # prints numbers, writes cabin_data.json next to this file
"""
import json, math
from pathlib import Path
import numpy as np
import pvlib

HERE = Path(__file__).resolve().parent
out = {}

# ---- 1. Sunlight around 850 and 940 nm (ASTM G173-03 global tilt, W/m^2/nm) ----
s = pvlib.spectrum.get_reference_spectra()['global']
wl = np.arange(700, 1101, 2.0)
g = np.interp(wl, s.index.values, s.values)
out['solar'] = {'wl': wl.tolist(), 'E': [round(v, 4) for v in g]}
def band(c, half):
    m = (wl >= c - half) & (wl <= c + half)
    return float(np.trapezoid(g[m], wl[m]))
b850, b940 = band(850, 25), band(940, 25)
print(f"sun in 850+-25 nm: {b850:.1f} W/m^2, in 940+-25 nm: {b940:.1f} W/m^2, ratio {b850/b940:.2f}")
full = s[(s.index >= 780) & (s.index <= 3000)]
E_ir_sun = float(np.trapezoid(full.values, full.index.values))
print(f"sun 780-3000 nm (IEC 62471 IR-eye band): {E_ir_sun:.0f} W/m^2  (IEC 62471 exempt limit for t>1000 s: 100 W/m^2)")
out['sun_850'], out['sun_940'] = round(b850, 1), round(b940, 1)

# ---- 2. A DMS illuminator: eye safety and the LED-versus-sun budget ----
Ie_peak = 1.5            # W/sr, one 940 nm IRED at high pulse current (typical datasheet order of magnitude)
n_led = 2
t_exp, period = 1.0e-3, 1 / 30  # 1 ms exposure, LED pulsed only during exposure, 30 frames/s
duty = t_exp / period
for d in (0.2, 0.65):
    E_pk = n_led * Ie_peak / d ** 2
    print(f"irradiance at {d:.2f} m: peak {E_pk:.1f} W/m^2, time-averaged {E_pk*duty:.2f} W/m^2 (duty {duty*100:.1f}%)")
E_face = n_led * Ie_peak / 0.65 ** 2
print(f"LED peak at the face {E_face:.1f} W/m^2 vs sun in a 50 nm band at 940 nm {b940:.1f} W/m^2 -> LED/sun {E_face/b940:.2f}")
print(f"same average LED power spread over a 33 ms exposure (continuous): LED/sun {E_face*duty/b940:.3f}")
b940n = band(940, 5)
print(f"VCSEL + 10 nm filter: sun in 940+-5 nm {b940n:.1f} W/m^2 -> LED/sun {E_face/b940n:.2f}")
out['led'] = {'E_face_peak': round(E_face, 1), 'duty': round(duty, 4)}

# ---- 3. Gaze zones and angular error (Monte Carlo) ----
# zones as (name, yaw_min, yaw_max, pitch_min, pitch_max) in degrees from the driver's eye, left-hand-drive car
ZONES = [
    ('road ahead', -20, 22, -9, 9), ('left mirror', -55, -38, -12, 0), ('rear-view mirror', 22, 38, 6, 16),
    ('right mirror', 52, 66, -14, -2), ('cluster', -10, 10, -26, -12), ('infotainment', 20, 42, -34, -14),
]
rng = np.random.default_rng(1)
def zone_of(y, p):
    for name, y0, y1, p0, p1 in ZONES:
        if y0 <= y <= y1 and p0 <= p <= p1: return name
    return 'other'
targets = {'road ahead (centre)': (0, 0), 'cluster (centre)': (0, -19), 'infotainment (centre)': (31, -24),
           'rear-view mirror (centre)': (30, 11), 'road ahead (near cluster edge)': (0, -7)}
gz = {}
for sigma in (2, 4, 6, 8):
    row = {}
    for tname, (ty, tp) in targets.items():
        truth = zone_of(ty, tp)
        smp = rng.normal(0, sigma, size=(20000, 2))
        hits = sum(zone_of(ty + a, tp + b) == truth for a, b in smp)
        row[tname] = round(hits / 20000 * 100, 1)
    gz[sigma] = row
    print(f"gaze error sigma {sigma} deg: " + ", ".join(f"{k} {v}%" for k, v in row.items()))
out['zones'] = ZONES; out['zone_acc'] = gz
# what an angular error means at the windscreen / mirror distance
for d in (0.8, 1.0):
    print(f"1 deg at {d} m = {math.tan(math.radians(1))*d*100:.1f} cm; 5 deg = {math.tan(math.radians(5))*d*100:.1f} cm")
# ADDW area 3: below a plane 30 deg down from the ocular reference point
print("ADDW area 3 boundary: 30 deg below horizontal; infotainment centre at -24 deg pitch lies above it")

# ---- 4. Child presence radar: breathing in the phase of one range bin ----
c0, f0 = 299_792_458.0, 60.5e9
lam = c0 / f0
B = 4e9
print(f"60.5 GHz wavelength {lam*1e3:.2f} mm; range resolution with {B/1e9:.0f} GHz sweep {c0/(2*B)*100:.2f} cm")
for d_mm in (0.2, 1.0, 5.0):
    print(f"  displacement {d_mm} mm -> phase change {4*math.pi*d_mm*1e-3/lam:.2f} rad")
fs, T = 20.0, 30.0
t = np.arange(0, T, 1 / fs)
def phase_signal(kind, seed):
    r = np.random.default_rng(seed)
    noise = r.normal(0, 0.06, t.size)                         # phase noise of a weak reflector
    sway = 0.15 * np.sin(2 * np.pi * 0.15 * t + 0.4)           # whole car rocking slowly (wind, parked)
    if kind == 'infant':
        breath = 4 * np.pi * 0.5e-3 / lam * np.sin(2 * np.pi * 0.6 * t)  # 0.5 mm amplitude, 36 breaths/min
        heart = 4 * np.pi * 0.05e-3 / lam * np.sin(2 * np.pi * 2.0 * t)  # 0.05 mm, 120 beats/min
        return noise + sway + breath + heart
    return noise + sway
sig = {}
for kind in ('empty', 'infant'):
    ph = phase_signal(kind, 3 if kind == 'empty' else 4)
    x = ph - ph.mean()
    win = np.hanning(x.size)
    X = np.abs(np.fft.rfft(x * win)) / (win.sum() / 2)
    f = np.fft.rfftfreq(x.size, 1 / fs)
    m = (f >= 0.3) & (f <= 1.5)
    pk = f[m][np.argmax(X[m])]
    ratio = X[m].max() / np.median(X[(f > 0.3) & (f < 5)])
    print(f"  {kind:6s}: strongest 0.3-1.5 Hz component {X[m].max():.3f} rad at {pk:.2f} Hz; peak/median {ratio:.1f}")
    sig[kind] = {'t': t[::2].round(2).tolist(), 'ph': x[::2].round(3).tolist(),
                 'f': f[f <= 3].round(3).tolist(), 'X': X[f <= 3].round(4).tolist()}
out['radar'] = sig

(HERE / 'cabin_data.json').write_text(json.dumps(out))
print("wrote cabin_data.json")
