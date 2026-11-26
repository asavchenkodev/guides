#!/usr/bin/env python3
"""Convert the two guides that have sources (C++ and GenAI, in guides/src/) into book chapters.

    python3 book/tools/src2book.py cpp   SRC_DIR  BOOK_DIR
    python3 book/tools/src2book.py genai SRC_DIR  BOOK_DIR

Faithful to the sources: same text, same figures (inline SVG from the figure scripts / figs/*.svg, charts as PNG),
same boxes; only the PDF layout is replaced by the book layout. Needs: markdown, pygments.
"""
import html, re, sys, shutil
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

MONTH = 'October 2026'


def hl(src, lang):
    src = html.unescape(src).strip('\n')
    try:
        lexer = get_lexer_by_name({'txt': 'text', 'sh': 'bash'}.get(lang, lang))
    except Exception:
        lexer = get_lexer_by_name('text')
    return '<pre class="hl"><code>' + highlight(src, lexer, HtmlFormatter(nowrap=True)) + '</code></pre>'


def svg_inline(svg, prefix):
    svg = re.sub(r'<\?xml.*?\?>', '', svg, flags=re.S)
    svg = re.sub(r'<metadata>.*?</metadata>', '', svg, flags=re.S)
    svg = re.sub(r'\s+xmlns:c2pa="[^"]*"', '', svg)
    # unique ids per figure (several SVGs share one page)
    ids = set(re.findall(r'\bid="([^"]+)"', svg))
    for i in sorted(ids, key=len, reverse=True):
        svg = svg.replace(f'id="{i}"', f'id="{prefix}-{i}"').replace(f'url(#{i})', f'url(#{prefix}-{i})') \
                 .replace(f'href="#{i}"', f'href="#{prefix}-{i}"')
    # responsive: drop fixed width/height on the root element
    svg = re.sub(r'<svg([^>]*?)\s(width|height)="[^"]*"', r'<svg\1', svg, count=1)
    svg = re.sub(r'<svg([^>]*?)\s(width|height)="[^"]*"', r'<svg\1', svg, count=1)
    svg = re.sub(r'<svg([^>]*?)\sstyle="[^"]*"', r'<svg\1', svg, count=1)
    return svg.strip()


def wrap_sections(body, chap):
    """Split chapter body at <h2>: everything after an h2 goes into <section id="s-chap-M">, h2 -> h3, h3 -> h4."""
    body = re.sub(r'<h3([^>]*)>(.*?)</h3>', r'<h4\1>\2</h4>', body, flags=re.S)
    parts = re.split(r'(<h2[^>]*>.*?</h2>)', body, flags=re.S)
    out = [parts[0]]
    used, x = set(), 0
    for i in range(1, len(parts), 2):
        h = re.sub(r'</?h2[^>]*>', '', parts[i]).strip()
        m = re.match(r'(\d+|[A-Z])\.(\d+)\s+(.*)', html.unescape(re.sub(r'<[^>]+>', '', h)))
        if m:
            sid, num, title = f's-{chap}-{m.group(2)}', f'{m.group(1)}.{m.group(2)}', re.sub(r'^\s*[\dA-Z]+\.\d+\s+', '', h)
        else:
            x += 1
            slug = re.sub(r'[^a-z0-9]+', '-', html.unescape(re.sub(r'<[^>]+>', '', h)).lower()).strip('-')[:28]
            sid, num, title = f's-{chap}-{slug or x}', '', h
        while sid in used:
            sid += 'b'
        used.add(sid)
        hn = f'<span class="num">{num}</span>' if num else ''
        out.append(f'<section id="{sid}">\n<h3>{hn}{title}</h3>\n{parts[i + 1].strip()}\n</section>')
    return '\n'.join(out)


def page(slug, title, subtitle, source, body, extra_head=''):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="guide-id" content="{slug}">
<meta name="guide-version" content="2026-10-29">
<title>{html.escape(title)}</title>
<!-- book:head -->
<!-- /book:head -->{extra_head}
</head>
<body>
<div class="g-layout">
<nav class="g-toc" aria-label="Contents"></nav>
<main class="g-doc" data-guide>
<header class="g-title">
  <div class="kicker"></div>
  <h1>{html.escape(title)}</h1>
  <p class="subtitle">{subtitle}</p>
</header>
{body}
</main>
</div>
</body>
</html>
'''


# ------------------------------------------------------------------------------------------- C++
CPP_BOX = {'why': ('why', 'Why it exists'), 'matters': ('why', 'Why it matters'), 'pitfall': ('pitfall', 'Pitfall'),
           'talk': ('talk', 'Talk track'), 'detail': ('detail', 'Interesting detail'),
           'numbers': ('numbers', 'Numbers worth knowing'), 'deeper': ('note', 'Going deeper'),
           'library': ('note', 'In your library'), 'car': ('practice', 'In the camera ECU')}


def cpp(src, book):
    sys.path.insert(0, str(src))
    import diagrams
    chapters = sorted((src / 'chapters').glob('*.html'))
    out = []
    for p in chapters:
        s = p.read_text(encoding='utf-8')
        if p.name.startswith('00_'):
            fronts = s.split('<div class="front">')
            s = fronts[1].strip()
            s = re.sub(r'</div>\s*$', '', s)          # close of the first front page
            note = re.search(r'<div class="box deeper"[^>]*>.*?</div>', fronts[2] if len(fronts) > 2 else '', re.S)
            if note:
                s += '\n' + re.sub(r' style="[^"]*"', '', note.group(0))
            s += '\n</div>'
            s = '<section class="chapter" data-num="0" id="ch0">' + s.replace('<div class="kicker">Before you start</div>', '')
            s = re.sub(r'<h1>How to use this guide</h1>', '<h1>How to use this chapter</h1>', s)
            s = re.sub(r'</div>\s*$', '</section>', s.strip())
        m = re.search(r'<section class="chapter" data-num="(\d+)" id="ch\d+">', s)
        n = int(m.group(1))
        # figures
        k = [0]

        def fig(mm):
            k[0] += 1
            f = diagrams.FIGS[mm.group(1)](f'{n}.{k[0]}')
            f = f.replace('<figure class="fig">', f'<figure id="f-{n}-{k[0]}" class="paper">', 1)
            f = re.sub(r'(<svg[^>]*>.*?</svg>)', lambda q: svg_inline(q.group(1), f'f{n}-{k[0]}'), f, count=1, flags=re.S)
            f = f.replace('</b> — ', '</b> ')
            return f
        s = re.sub(r'<!--fig:([a-z0-9_]+)-->', fig, s)
        # code
        s = re.sub(r'<pre class="(cpp|c|sh|txt)"(?: title="([^"]*)")?>(.*?)</pre>',
                   lambda mm: '<div class="code">' + (f'<div class="code-title">{mm.group(2)}</div>' if mm.group(2) else '')
                   + hl(mm.group(3), mm.group(1)) + '</div>', s, flags=re.S)
        # boxes: add titles
        def box(mm):
            kind, title = CPP_BOX.get(mm.group(1), ('note', ''))
            return f'<div class="box {kind}"><span class="box-title">{title}</span>'
        s = re.sub(r'<div class="box ([a-z]+)">', box, s)
        # Q&A
        s = re.sub(r'<div class="qa"><div class="q">(.*?)(?:<span class="lvl">(.*?)</span>)?</div><div class="a">(.*?)</div></div>',
                   lambda mm: f'<details><summary>{mm.group(1).strip()}' + (f'<span class="level">{mm.group(2)}</span>' if mm.group(2) else '')
                   + f'</summary><div class="answer"><p>{mm.group(3).strip()}</p></div></details>', s, flags=re.S)
        s = s.replace('<dl class="gloss">', '<dl class="glossary">')
        # chapter heading
        title = re.search(r'<h1>(.*?)</h1>', s, re.S).group(1)
        s = re.sub(r'<div class="kicker">[^<]*</div>\s*', '', s, count=1)
        s = re.sub(r'<h1>.*?</h1>', '', s, count=1, flags=re.S)
        s = re.sub(r'<p class="lede">(.*?)</p>', r'<p class="lead">\1</p>', s, count=1, flags=re.S)
        cls = 'chapter interview' if 'class="qa"' in p.read_text() else 'chapter'
        inner = re.sub(r'^\s*<section class="chapter" data-num="\d+" id="ch\d+">', '', s)
        inner = re.sub(r'</section>\s*$', '', inner.strip())
        inner = wrap_sections(inner, n)
        cid = {16: 'ch-cheat', 17: 'ch-interview', 18: 'ch-glossary'}.get(n, f'ch-{n}')
        out.append(f'<section class="{cls}" id="{cid}">\n<h2><span class="num">{n}</span>{title}</h2>\n{inner}\n</section>')
    body = '\n\n'.join(out)
    sub = ('Objects, lifetimes and undefined behaviour; memory layout, RAII and move semantics; templates, vtables and type '
           'erasure; C++11 to C++26; coroutines, modules and the ABI; cache-friendly code; and the MISRA / AUTOSAR rules '
           'that shape embedded C++.')
    (book / 'ch' / 'cpp.html').write_text(page('cpp', 'C and modern C++ from the inside', html.escape(sub),
                                                'Modern_CPP_Language_Internals_Guide.pdf (built from its HTML sources)', body),
                                           encoding='utf-8')
    print('wrote ch/cpp.html', len(body) // 1024, 'KB')


# ------------------------------------------------------------------------------------------- GenAI
GEN_BOX = {'why': ('why', 'Why it matters'), 'pitfall': ('pitfall', 'Pitfall'), 'talk': ('talk', 'Talk track'),
           'detail': ('detail', 'Interesting detail'), 'numbers': ('numbers', 'Numbers worth remembering'),
           'auto': ('practice', 'Automotive example')}


def genai(src, book):
    import markdown
    ext = ['tables', 'fenced_code', 'codehilite', 'md_in_html', 'attr_list', 'sane_lists']
    cfg = {'codehilite': {'guess_lang': False, 'css_class': 'hl-wrap'}}
    md = lambda t: markdown.markdown(t, extensions=ext, extension_configs=cfg)
    imgdir = book / 'img' / 'genai'
    imgdir.mkdir(parents=True, exist_ok=True)
    out = []
    for p in sorted((src / 'ch').glob('*.md')):
        raw = p.read_text(encoding='utf-8')
        fm, body = re.match(r'---\n(.*?)\n---\n(.*)', raw, re.S).groups()
        meta = dict(l.split(': ', 1) for l in fm.strip().splitlines())
        n = meta['n']
        k = [0]

        def fig(m):
            name, title, cap = (m.group(1).split('|') + ['', ''])[:3]
            width = None
            if '@' in name:
                name, width = name.split('@')
            k[0] += 1
            num = f'{n}.{k[0]}'
            svg, png = src / 'figs' / f'{name}.svg', src / 'charts' / f'{name}.png'
            if svg.exists():
                inner = svg_inline(svg.read_text(encoding='utf-8'), f'f{n}-{k[0]}')
                if width and width.endswith('%'):
                    inner = inner.replace('<svg', f'<svg style="max-width:{width}"', 1)
            else:
                shutil.copy(png, imgdir / f'{name}.png')
                inner = f'<img src="../img/genai/{name}.png" alt="{html.escape(title, quote=True)}" loading="lazy"' + \
                        (f' style="max-width:{width}"' if width else '') + '>'
            capt = f'<b>Figure {num}</b> <b>{html.escape(title)}.</b> ' + (md(cap)[3:-4] if cap else '')
            return f'\n<figure id="f-{n}-{k[0]}" class="paper">{inner}<figcaption>{capt}</figcaption></figure>\n'
        body = re.sub(r'\[\[fig:(.*?)\]\]', fig, body, flags=re.S)

        def box(m):
            kind, label, inner = m.group(1), (m.group(2) or '').strip(), m.group(3)
            cls, default = GEN_BOX.get(kind, ('note', ''))
            return f'\n<div class="box {cls}"><span class="box-title">{html.escape(label or default)}</span>\n{md(inner)}</div>\n'
        body = re.sub(r'^:::(\w+)[ \t]*(.*?)\n(.*?)\n:::[ \t]*$', box, body, flags=re.S | re.M)
        body = re.sub(r'^!lead (.*)$', lambda m: f'<p class="lead">{md(m.group(1))[3:-4]}</p>', body, flags=re.M)

        def qa(m):
            return (f'<details><summary>{md(m.group(1).strip())[3:-4]}</summary>'
                    f'<div class="answer">{md(m.group(2).strip())}</div></details>\n')
        body = re.sub(r'^Q: (.*?)\nA: (.*?)(?=\n\nQ: |\n\n#|\Z)', qa, body, flags=re.S | re.M)
        h = md(body)
        # the "how to read" block of chapter 0
        h = re.sub(r'<div class="howto"><h2>(.*?)</h2>', r'<h2>\1</h2>', h)
        h = h.replace('<div class="lbl">', '<span class="box-title">').replace('</div>\n<p>The engineering', '</span>\n<p>The engineering')
        h = re.sub(r'<span class="box-title">([^<]*)</div>', r'<span class="box-title">\1</span>', h)
        h = re.sub(r'<div class="box auto">', '<div class="box practice">', h)
        h = h.replace('<dl class="gloss">', '<dl class="glossary">')
        # code blocks from codehilite
        h = re.sub(r'<div class="hl-wrap"><pre>(?:<span></span>)?(.*?)</pre></div>', r'<pre class="hl"><code>\1</code></pre>', h, flags=re.S)
        chap = n if n.isdigit() else 'g'
        h = wrap_sections(h, chap)
        cls = 'chapter interview' if 'Q: ' in raw else 'chapter'
        cid = {'15': 'ch-cheat', '16': 'ch-interview', 'G': 'ch-glossary'}.get(n, f'ch-{n}')
        num = n if n.isdigit() else 'G'
        out.append(f'<section class="{cls}" id="{cid}">\n<h2><span class="num">{num}</span>{html.escape(meta["title"])}</h2>\n{h}\n</section>')
    body = '\n\n'.join(out)
    sub = ('Tokens and embeddings, what happens inside one request, training stages, prompting and context, fine-tuning, '
           'RAG, tool calling, agents and harnesses, evals, serving cost, security and coding agents.')
    (book / 'ch' / 'genai.html').write_text(page('genai', 'Generative AI, LLMs and agentic systems', html.escape(sub),
                                                  'GenAI_LLMs_and_Agents_Guide.pdf (built from its Markdown sources)', body),
                                             encoding='utf-8')
    print('wrote ch/genai.html', len(body) // 1024, 'KB')


if __name__ == '__main__':
    kind, src, book = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    {'cpp': cpp, 'genai': genai}[kind](src, book)
