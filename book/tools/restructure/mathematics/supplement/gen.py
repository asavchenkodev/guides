#!/usr/bin/env python3
"""Turn the supplement source (chapters 14-19 of ch/mathematics.html plus pointers) into restructure inserts.

src.html holds blocks; each block starts with a line '<!-- after: ID -->' or '<!-- append: ID -->' and its element
carries an id (see ../../apply.py). gen.py fills <!--FIG:name--> from figs.py, highlights <pre class="hl"> code with
pygments (same as tools/write/assemble.py) and writes ../insert/50-NN-<id>.html, plus ../interactive.js.
Then: python3 book/tools/restructure/apply.py mathematics && python3 book/tools/build_book.py
"""
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'write'))
from assemble import highlight  # noqa: E402

spec = importlib.util.spec_from_file_location('figs_sup', HERE / 'figs.py')
figs = importlib.util.module_from_spec(spec); spec.loader.exec_module(figs)
FIGS = figs.FIGS

src = (HERE / 'src.html').read_text(encoding='utf-8')
src = re.sub(r'<!--FIG:([\w-]+)-->', lambda m: FIGS[m.group(1)], src)
src = highlight(src)
blocks = re.split(r'\n(?=<!--\s*(?:after|append):)', '\n' + src.strip())
out = HERE.parent / 'insert'
out.mkdir(exist_ok=True)
for old in out.glob('50-*.html'):
    old.unlink()
n = 0
for b in blocks:
    b = b.strip()
    if not b:
        continue
    bid = re.search(r'\bid="([^"]+)"', b.split('\n', 1)[1]).group(1)
    n += 1
    (out / f'50-{n:02d}-{bid}.html').write_text(b + '\n', encoding='utf-8')
(HERE.parent / 'interactive.js').write_text((HERE / 'interactive.js').read_text(encoding='utf-8'), encoding='utf-8')
print(f'{n} insert blocks written to {out}')
