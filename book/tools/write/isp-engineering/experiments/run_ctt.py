"""Run the real Raspberry Pi Camera Tuning Tool (pip install rpi-ctt, v1.4.0) on the simulated captures from
make_dngs.py and print the numbers quoted in the chapter (section 11). Run: python3 run_ctt.py WORKDIR"""
import json, subprocess, sys, re
from pathlib import Path

W = Path(sys.argv[1] if len(sys.argv) > 1 else 'out/ctt').resolve()
(W / 'dng').mkdir(parents=True, exist_ok=True)
(W / 'out').mkdir(exist_ok=True)
here = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(here / 'make_dngs.py'), str(W / 'dng')], check=True, cwd=here)
subprocess.run(['ctt', '-t', 'pisp', '-i', str(W / 'dng'), '-o', str(W / 'out'), '--name', 'simcam'],
               check=True, cwd=W / 'out', stdout=subprocess.DEVNULL)
d = json.loads((W / 'out' / 'simcam_pisp.json').read_text())
alg = {k: v for a in d['algorithms'] for k, v in a.items()}
print('algorithms in tuning file:', len(alg), ', '.join(k.replace('rpi.', '') for k in alg))
print('black_level (16-bit):', alg['rpi.black_level']['black_level'])
print('noise:', alg['rpi.noise'], ' geq:', alg['rpi.geq'])
print('lux:', alg['rpi.lux'])
ct = alg['rpi.awb']['ct_curve']
print('awb ct_curve (CT, r, b):', [tuple(ct[i:i + 3]) for i in range(0, len(ct), 3)])
al = alg['rpi.alsc']
lut = al['luminance_lut']
print(f"alsc: luminance_strength {al['luminance_strength']}, luminance table {len(lut)} cells, max gain {max(lut):.3f};",
      'Cr tables', [(c['ct'], round(max(c['table']), 3)) for c in al['calibrations_Cr']],
      'Cb tables', [(c['ct'], round(max(c['table']), 3)) for c in al['calibrations_Cb']])
for c in alg['rpi.ccm']['ccms']:
    print('ccm', c['ct'], [round(x, 3) for x in c['ccm']])
m = json.loads((W / 'out' / 'simcam_pisp_metrics.json').read_text())
for c in m['ccm']:
    print(f"ccm {c['ct']} K: mean dE {c['metric_before']:.1f} -> {c['metric_after']:.2f}, max {c['max_before']:.1f} -> {c['max_after']:.2f}")
log = (W / 'out' / 'simcam_pisp.log').read_text()
for pat in ('Gamma curve vs sRGB.*', 'End-to-end tone vs sRGB.*'):
    mm = re.search(pat, log)
    if mm:
        print(mm.group(0))
