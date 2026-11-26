#!/usr/bin/env python3
"""Build insert/*.html for apply.py from hand-written sources with figures and highlighted code.

Usage: python3 book/tools/restructure/make_inserts.py <slug>
Reads book/tools/restructure/<slug>/src/*.html (first line <!-- after: ID --> or <!-- append: ID -->, then ONE element
with an id), fills <!--FIG:name--> from <slug>/figs.py (FIGS dict, svglib), highlights
<pre class="hl"><code class="language-x"> blocks like write/assemble.py, and writes <slug>/insert/<same name>.
Then run apply.py <slug> and build_book.py. Added 2026-11-13 for the AR/HMI/Vulkan extensions.
"""
import importlib.util, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'write'))
from assemble import highlight  # noqa: E402


def main(slug):
    d = HERE / slug
    figs = {}
    if (d / 'figs.py').exists():
        spec = importlib.util.spec_from_file_location('figs_' + slug.replace('-', '_'), d / 'figs.py')
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        figs = m.FIGS
    (d / 'insert').mkdir(exist_ok=True)
    for f in sorted((d / 'src').glob('*.html')):
        t = f.read_text(encoding='utf-8')
        t = re.sub(r'<!--FIG:([\w-]+)-->', lambda m: figs[m.group(1)], t)
        t = highlight(t)
        missing = re.findall(r'<!--FIG:[\w-]+-->', t)
        assert not missing, missing
        (d / 'insert' / f.name).write_text(t, encoding='utf-8')
        print(slug, f.name, len(t))


if __name__ == '__main__':
    for s in sys.argv[1:]:
        main(s)
