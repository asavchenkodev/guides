#!/usr/bin/env python3
"""Assemble a hand-written chapter: tools/write/<slug>/src.html + figs.py -> ch/<slug>.html.

- <!--FIG:name--> is replaced by FIGS['name'] from tools/write/<slug>/figs.py (inline SVG strings).
- <pre class="hl"><code class="language-cpp">...</code></pre> is highlighted with pygments (book.css classes).
- Checks: duplicate ids, missing #anchors inside the page, and links to other chapters (<slug>.html#id).
Run from anywhere: python3 book/tools/write/assemble.py concurrency
"""
import html, importlib.util, re, sys
from pathlib import Path

BOOK = Path(__file__).resolve().parents[2]


def highlight(src):
    try:
        from pygments import highlight as hl
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import get_lexer_by_name
    except ImportError:
        print('warning: pygments not installed, code left plain')
        return src

    def rep(m):
        lang, code = m.group(1), html.unescape(m.group(2))
        out = hl(code.strip('\n'), get_lexer_by_name(lang), HtmlFormatter(nowrap=True))
        return f'<pre class="hl"><code>{out.rstrip()}</code></pre>'
    return re.sub(r'<pre class="hl"><code class="language-(\w+)">(.*?)</code></pre>', rep, src, flags=re.S)


def check(slug, page):
    ids = re.findall(r'\sid="([^"]+)"', page)
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        print('duplicate ids:', sorted(dup))
    idset = set(ids)
    # strip svg so marker refs do not count
    body = re.sub(r'<svg.*?</svg>', '', page, flags=re.S)
    for a in sorted(set(re.findall(r'href="#([^"]+)"', body))):
        if a not in idset:
            print('missing anchor in page: #' + a)
    for other, a in sorted(set(re.findall(r'href="(?:\.\./ch/)?([a-z0-9-]+)\.html#([^"]+)"', body))):
        p = BOOK / 'ch' / f'{other}.html'
        if not p.exists():
            print(f'missing chapter: {other}.html')
        elif f'id="{a}"' not in p.read_text(encoding='utf-8'):
            print(f'missing anchor: {other}.html#{a}')


def main(slug):
    d = BOOK / 'tools' / 'write' / slug
    src = (d / 'src.html').read_text(encoding='utf-8')
    figs = {}
    if (d / 'figs.py').exists():
        sys.path.insert(0, str(d.parent))
        spec = importlib.util.spec_from_file_location(f'figs_{slug.replace("-", "_")}', d / 'figs.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        figs = mod.FIGS

    def fig(m):
        name = m.group(1)
        if name not in figs:
            print('missing figure:', name)
            return m.group(0)
        return figs[name]
    page = re.sub(r'<!--FIG:([\w-]+)-->', fig, src)
    used = set(re.findall(r'<!--FIG:([\w-]+)-->', src))
    for k in figs:
        if k not in used:
            print('unused figure:', k)
    page = highlight(page)
    check(slug, page)
    out = BOOK / 'ch' / f'{slug}.html'
    out.write_text(page, encoding='utf-8')
    print(f'wrote {out} ({len(page) // 1024} KB, {len(figs)} figures)')


if __name__ == '__main__':
    main(sys.argv[1])
