#!/usr/bin/env python3
"""Chapter 12 (Level 4 law in Germany and the EU) of standards-regulations, added 2026-11-19.
inserts-src/_p*.html are concatenated into one block l4-chapter.html; other inserts-src/*.html are copied as they are.
<!--FIG:name--> markers are filled from figs.py. Output: tools/restructure/standards-regulations/insert/, plus
interactive.js next to it. Run: python3 book/tools/write/standards-regulations/make_inserts.py
then python3 book/tools/restructure/apply.py standards-regulations && python3 book/tools/build_book.py"""
import importlib.util, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'restructure' / 'standards-regulations'
spec = importlib.util.spec_from_file_location('sr_figs', HERE / 'figs.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
used = set()
def fill(t):
    def f(mm):
        used.add(mm.group(1)); return m.FIGS[mm.group(1)]
    return re.sub(r'<!--FIG:([\w-]+)-->', f, t)
src = HERE / 'inserts-src'
parts = sorted(src.glob('_p*.html'))
blocks = {'l4-chapter.html': ''.join(p.read_text(encoding='utf-8') for p in parts)}
for f in sorted(src.glob('*.html')):
    if not f.name.startswith('_'):
        blocks[f.name] = f.read_text(encoding='utf-8')
(OUT / 'insert').mkdir(exist_ok=True)
for name, t in blocks.items():
    t = fill(t)
    (OUT / 'insert' / name).write_text(t, encoding='utf-8')
    print('wrote', name, len(t))
shutil.copy(HERE / 'interactive.js', OUT / 'interactive.js')
missing = set(m.FIGS) - used - {'interactive-js'}
if missing:
    sys.exit(f'figures not used: {sorted(missing)}')
