#!/usr/bin/env python3
"""Draw the icons of the book (an open book on the accent blue), no fonts or third-party art.

    python3 book/tools/pwa/make_icons.py      -> book/assets/icons/icon-192.png, icon-512.png, apple-touch-icon.png,
                                                  favicon.png

Home-screen icons: full-bleed squares without transparency (iOS rounds the corners itself); the drawing stays inside the
central 70 % so the same files work as Android "maskable" icons.
Browser tab icon (favicon.png): a bigger, simpler book with rounded corners, readable at 16 px.
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / 'assets' / 'icons'
BG, PAGE, EDGE, LINE = (47, 111, 176), (251, 250, 247), (214, 226, 240), (150, 176, 206)


def icon(size):
    S = 4 * size                                   # draw large, downsample for smooth edges
    im = Image.new('RGB', (S, S), BG)
    d = ImageDraw.Draw(im)
    u = S / 100                                    # 100 x 100 design grid
    P = lambda pts: [(x * u, y * u) for x, y in pts]
    # left and right pages, slightly lifted at the outer corners, spine at x = 50
    d.polygon(P([(50, 34), (50, 74), (35, 70), (20, 71), (20, 31), (35, 30)]), fill=PAGE)
    d.polygon(P([(50, 34), (50, 74), (65, 70), (80, 71), (80, 31), (65, 30)]), fill=PAGE)
    d.polygon(P([(18, 72), (35, 71), (50, 75), (65, 71), (82, 72), (82, 75), (65, 74), (50, 78), (35, 74), (18, 75)]),
              fill=EDGE)
    d.line(P([(50, 34), (50, 74)]), fill=LINE, width=max(1, int(1.2 * u)))
    for i in range(5):                             # text lines
        y = 39 + 6.5 * i
        d.line(P([(25, y), (45, y + 1.2)]), fill=LINE, width=max(1, int(1.6 * u)))
        d.line(P([(55, y + 1.2), (75, y)]), fill=LINE, width=max(1, int(1.6 * u)))
    return im.resize((size, size), Image.LANCZOS)


def favicon(size):
    S = 8 * size
    im = Image.new('RGBA', (S, S), BG + (0,))
    d = ImageDraw.Draw(im)
    u = S / 16                                     # 16 x 16 design grid = pixels of a small tab icon
    P = lambda pts: [(x * u, y * u) for x, y in pts]
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=3 * u, fill=BG)
    d.polygon(P([(7.5, 5), (7.5, 13), (5, 12), (2, 12), (2, 4), (5, 4)]), fill=PAGE)
    d.polygon(P([(8.5, 5), (8.5, 13), (11, 12), (14, 12), (14, 4), (11, 4)]), fill=PAGE)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for name, size in (('icon-192.png', 192), ('icon-512.png', 512), ('apple-touch-icon.png', 180)):
        icon(size).save(OUT / name, optimize=True)
        print('wrote', OUT / name)
    favicon(64).save(OUT / 'favicon.png', optimize=True)
    print('wrote', OUT / 'favicon.png')
