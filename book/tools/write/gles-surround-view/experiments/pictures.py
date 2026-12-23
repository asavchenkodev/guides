"""Crops and combines the renders into the chapter's pictures: python3 pictures.py FRAMES OUT IMG_DIR"""
import sys
from pathlib import Path
from PIL import Image
fr, out, img = map(Path, sys.argv[1:4])
op = lambda n: Image.open(out / f'{n}.png').convert('RGB')
sv = lambda im, n, q=84: im.save(img / n, quality=q, progressive=True)


def row(ims, gap=12):
    w = sum(i.width for i in ims) + gap * (len(ims) - 1); s = Image.new('RGB', (w, ims[0].height), 'white'); x = 0
    for i in ims:
        s.paste(i, (x, 0)); x += i.width + gap
    return s


L = Image.LANCZOS
for n in ('front', 'left', 'rear', 'right'):
    sv(Image.open(fr / f'{n}.png').resize((960, 768) if n == 'front' else (480, 384), L), f'sv-cam-{n}.jpg')
sv(op('bowl').resize((1280, 720), L), 'sv-bowl.jpg')
sv(op('flat3d').resize((800, 450), L), 'sv-flat.jpg')
sv(op('top-blend').resize((900, 750), L), 'sv-top.jpg')
b = (720, 100, 1080, 400)
sv(row([op(n).crop(b).resize((480, 400), L) for n in ('top-hard', 'top-gain', 'top-blend')]), 'sv-seam.jpg')
sv(row([op(n).crop(b).resize((480, 400), L) for n in ('mesh-2.0', 'mesh-1.0', 'mesh-0.1')]), 'sv-mesh.jpg')
b = (560, 340, 980, 690)
sv(row([op(f'car-{n}').crop(b).resize((480, 400), L) for n in ('albedo', 'diffuse', 'full')]), 'sv-car.jpg')
