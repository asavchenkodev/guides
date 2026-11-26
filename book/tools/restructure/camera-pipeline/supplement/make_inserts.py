"""Build insert/*.html blocks for apply.py from supplement/src/*.html (one block per '<!-- after|append: ID -->' header),
filling <!--FIG:name--> from supplement/figs.py and highlighting code with assemble.highlight.
Run: python3 book/tools/restructure/camera-pipeline/supplement/make_inserts.py && python3 book/tools/restructure/apply.py camera-pipeline"""
import re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / 'write'))
from figs import FIGS
from assemble import highlight
out = HERE.parent / 'insert'; out.mkdir(exist_ok=True)
for f in sorted((HERE / 'src').glob('*.html')):
    parts = re.split(r'(?m)^(?=<!--\s*(?:after|append):)', f.read_text(encoding='utf-8'))
    for k, part in enumerate(p for p in parts if p.strip()):
        body = re.sub(r'<!--FIG:([\w-]+)-->', lambda m: FIGS[m.group(1)], part)
        body = highlight(body)
        bid = re.search(r'\bid="([^"]+)"', body.split('\n', 1)[1]).group(1)
        (out / f'sup-{f.stem}-{k}-{bid}.html').write_text(body.strip() + '\n', encoding='utf-8')
        print('insert', bid)
