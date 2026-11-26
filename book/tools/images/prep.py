#!/usr/bin/env python3
"""Prepare a real (third-party) image for the book: crop, resize, convert, strip metadata, report hashes.

    python3 book/tools/images/prep.py img SRC OUT [--crop X0,Y0,X1,Y1] [--max-width 1600] [--quality 82]
    python3 book/tools/images/prep.py frame VIDEO N OUT.png      (frame N, 0-based, via ffmpeg; needs ffmpeg)
    python3 book/tools/images/prep.py sha SRC                    (SHA-256 of a file, for CREDITS.json)

`img` writes JPEG (progressive, no EXIF) unless OUT ends in .png (line art, screenshots). Defaults follow
plan/IMAGE_PLAN.md: JPEG quality 82, at most 1600 px wide (use --max-width 900 for small insets).
It prints the values CREDITS.json and the <img> tag need: size in pixels, bytes, SHA-256 of SRC and OUT.
Keep SRC (the untouched original) in book/tools/images/sources/<slug>/; OUT goes to book/img/<slug>/.
Standard library + Pillow only.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageOps


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def cmd_img(a):
    im = ImageOps.exif_transpose(Image.open(a.src))
    if im.mode not in ('RGB', 'L'):
        im = im.convert('RGBA' if a.out.endswith('.png') else 'RGB')
    if a.crop:
        x0, y0, x1, y1 = (int(v) for v in a.crop.split(','))
        im = im.crop((x0, y0, x1, y1))
    if im.width > a.max_width:
        im = im.resize((a.max_width, round(im.height * a.max_width / im.width)), Image.LANCZOS)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == '.png':
        im.save(out, optimize=True)
    else:
        im.convert('RGB').save(out, quality=a.quality, optimize=True, progressive=True)   # no exif= → metadata dropped
    print(f'{out}: {im.width} x {im.height} px, {out.stat().st_size / 1024:.0f} KB')
    print(f'  sha256 source {sha256(a.src)}')
    print(f'  sha256 output {sha256(out)}')
    print(f'  <img src="../img/{out.parent.name}/{out.name}" width="{im.width}" height="{im.height}" loading="lazy" alt="…">')


def cmd_frame(a):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', a.video, '-vf', f"select='eq(n,{a.n})'",
                    '-vsync', '0', a.out], check=True)
    im = Image.open(a.out)
    print(f'{a.out}: frame {a.n}, {im.width} x {im.height} px; sha256 video {sha256(a.video)}; sha256 frame {sha256(a.out)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('img')
    p.add_argument('src'); p.add_argument('out')
    p.add_argument('--crop'); p.add_argument('--max-width', type=int, default=1600)
    p.add_argument('--quality', type=int, default=82)
    p = sub.add_parser('frame')
    p.add_argument('video'); p.add_argument('n', type=int); p.add_argument('out')
    p = sub.add_parser('sha')
    p.add_argument('src')
    a = ap.parse_args()
    if a.cmd == 'img':
        cmd_img(a)
    elif a.cmd == 'frame':
        cmd_frame(a)
    else:
        print(sha256(a.src))


if __name__ == '__main__':
    sys.exit(main())
