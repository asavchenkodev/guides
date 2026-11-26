#!/usr/bin/env python3
"""Fill <!--FIG:name--> markers in inserts-src/*.html with figs.py output and write the blocks to
tools/restructure/deep-learning-vision/insert/ (applied by tools/restructure/apply.py, which is idempotent).
Also copies interactive.js next to them. Run: python3 book/tools/write/deep-learning-vision/make_inserts.py
then python3 book/tools/restructure/apply.py deep-learning-vision && python3 book/tools/build_book.py"""
import importlib.util, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'restructure' / 'deep-learning-vision'
spec = importlib.util.spec_from_file_location('dlv_figs', HERE / 'figs.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
used = set()
for f in sorted((HERE / 'inserts-src').glob('*.html')):
    t = f.read_text(encoding='utf-8')
    def fill(mm):
        used.add(mm.group(1)); return m.FIGS[mm.group(1)]
    t = re.sub(r'<!--FIG:([\w-]+)-->', fill, t)
    (OUT / 'insert' / f.name).write_text(t, encoding='utf-8')
    print('wrote', f.name, len(t))
shutil.copy(HERE / 'interactive.js', OUT / 'interactive.js')
missing = set(m.FIGS) - used
if missing:
    sys.exit(f'figures not used: {sorted(missing)}')
