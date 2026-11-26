#!/usr/bin/env python3
"""crop.py pdf page x0 y0 x1 y1 out.png [dpi] -> prints width height (CSS px)"""
import sys, pymupdf
from PIL import Image
pdf, pn, x0, y0, x1, y1, out = sys.argv[1], int(sys.argv[2]), *map(float, sys.argv[3:7]), sys.argv[7]
dpi = int(sys.argv[8]) if len(sys.argv) > 8 else 170
p = pymupdf.open(pdf)[pn]
p.get_pixmap(clip=pymupdf.Rect(x0, y0, x1, y1), dpi=dpi).save(out)
im = Image.open(out).convert('RGB')
if out.endswith('.jpg'):
    im.save(out, quality=82, optimize=True); print(round((x1 - x0) * 1.333), round((y1 - y0) * 1.333)); sys.exit()
im.quantize(colors=200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True) if '--photo' not in sys.argv else im.save(out, optimize=True)
print(round((x1 - x0) * 1.333), round((y1 - y0) * 1.333))
