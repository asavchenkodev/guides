"""Write simulated calibration captures as DNG files that the real Raspberry Pi Camera Tuning Tool (rpi-ctt) accepts:
ColorChecker under four illuminants (<CCT>k_<lux>l.dng), flat fields for lens shading (alsc_<CCT>k_<n>.dng)
and dark frames (dark_<n>.dng). Run: python3 make_dngs.py OUTDIR"""
import sys
from pathlib import Path
import numpy as np
import tifffile
import isp_lib as L

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out/dng')
OUT.mkdir(parents=True, exist_ok=True)
CCT = {'A': 2856, 'FL11': 4000, 'D50': 5003, 'D65': 6504}


def write_dng(path, raw12, exposure_us=10000, iso=100):
    data = (raw12.astype(np.uint16) << 4)                 # 12-bit values in a 16-bit container
    cm = [(1, 1), (0, 1), (0, 1), (0, 1), (1, 1), (0, 1), (0, 1), (0, 1), (1, 1)]
    flat = [v for pair in cm for v in pair]
    extratags = [
        (50706, 'B', 4, (1, 4, 0, 0), True),              # DNGVersion
        (50708, 's', 0, 'SimCam', True),                  # UniqueCameraModel
        (33421, 'H', 2, (2, 2), True),                    # CFARepeatPatternDim
        (33422, 'B', 4, (0, 1, 1, 2), True),              # CFAPattern RGGB
        (50714, 'H', 1, (L.BLACK << 4,), True),           # BlackLevel
        (50717, 'H', 1, (65535,), True),                  # WhiteLevel
        (50721, '2i', 9, flat, True),                     # ColorMatrix1 (identity, unused by CTT)
        (50778, 'H', 1, (21,), True),                     # CalibrationIlluminant1 = D65
        (33434, '2I', 1, (exposure_us, 1000000), True),   # ExposureTime
        (34855, 'H', 1, (iso,), True),                    # ISOSpeedRatings
        (272, 's', 0, 'SimCam', True),                    # Model
    ]
    tifffile.imwrite(path, data, photometric=32803, extratags=extratags, compression=None)


def main():
    for ill, cct in CCT.items():
        sc, _, _ = L.chart_scene(ill)
        write_dng(OUT / f'{cct}k_1000l.dng', L.expose(sc))
        fl = L.flat_scene(ill)
        for n in (1, 2):
            write_dng(OUT / f'alsc_{cct}k_{n}.dng', L.expose(fl))
    for n in (1, 2, 3):
        write_dng(OUT / f'dark_{n}.dng', L.expose(np.zeros((972, 1296, 3))))
    print('wrote', len(list(OUT.glob('*.dng'))), 'DNG files to', OUT)


if __name__ == '__main__':
    main()
