#!/usr/bin/env python3
"""Build the book: navigation data, search index, home page, and the shared <head> of every chapter.

    python3 book/tools/build_book.py          (run from anywhere; standard library only)

Reads  book/book.json            parts → chapters (order, titles, subtitles, sources)
       book/ch/<slug>.html       one page per chapter
Writes book/assets/book-data.js  window.BOOK: parts, chapters (number, title, sections) for navigation
       book/assets/search-index.js  window.BOOK_SEARCH: one entry per section with its text
       book/index.html           the home page (contents tree, search, marks)
       book/ch/<slug>.html       only the block between <!-- book:head --> and <!-- /book:head -->
       book/credits.html         image credits, from book/img/CREDITS.json (tools/images/credits.py)
Checks duplicate ids, missing images, image credits and leftover conversion markers (⟦?⟧, todo-crop) and prints them.
"""
import html, json, re, sys
from html.parser import HTMLParser
from pathlib import Path

import seo

BOOK = Path(__file__).resolve().parent.parent
SKIP_TAGS = {'script', 'style', 'svg', 'noscript', 'button', 'nav'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class Chapter(HTMLParser):
    """Collects h1, sections (id, level, number, title) and the text that belongs directly to each section."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, attrs, is_section, skip)
        self.sections = []       # dicts in document order
        self.sec_stack = []
        self.ids = []
        self.imgs = []
        self.h1 = ''
        self.in_h = None
        self.htext = ''
        self.hnum = ''
        self.in_num = False
        self.skip = 0
        self.has_math = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.append(a['id'])
        if tag == 'img' and a.get('src'):
            self.imgs.append(a['src'])
        if tag in VOID:
            return
        skip = tag in SKIP_TAGS or 'data-no-mark' in a or 'data-no-progress' in a
        is_sec = tag == 'section' and a.get('id')
        if is_sec:
            sec = dict(id=a['id'], level=len(self.sec_stack) + 1, n='', t='', text=[], words=0,
                       chapter='chapter' in (a.get('class') or ''))
            self.sections.append(sec)
            self.sec_stack.append(sec)
        if skip:
            self.skip += 1
        if tag in ('h1', 'h2', 'h3') and not self.skip:
            self.in_h, self.htext, self.hnum = tag, '', ''
        if tag == 'span' and self.in_h and 'num' in (a.get('class') or '').split():
            self.in_num = True
        self.stack.append((tag, is_sec, skip))

    def handle_endtag(self, tag):
        if tag in VOID or not any(t == tag for t, _, _ in self.stack):
            return
        while self.stack:
            t, is_sec, skip = self.stack.pop()
            if skip:
                self.skip -= 1
            if t == 'span' and self.in_num:
                self.in_num = False
            if t == self.in_h:
                title = re.sub(r'\s+', ' ', self.htext).strip()
                if t == 'h1':
                    self.h1 = title
                elif self.sec_stack and not self.sec_stack[-1]['t']:
                    self.sec_stack[-1]['t'] = title
                    self.sec_stack[-1]['n'] = self.hnum.strip()
                self.in_h = None
            if is_sec:
                self.sec_stack.pop()
            if t == tag:
                break

    def handle_data(self, data):
        if '\\(' in data or '\\[' in data:
            self.has_math = True
        if self.skip:
            return
        if self.in_h:
            if self.in_num:
                self.hnum += data
            else:
                self.htext += data
            return
        if self.sec_stack:
            self.sec_stack[-1]['text'].append(data)


# tab icon and home-screen app (offline reading): manifest + icons; the service worker sw.js is added by tools/publish.py
APP_HEAD = '''<link rel="icon" type="image/png" href="{r}assets/icons/favicon.png">
<link rel="manifest" href="{r}assets/app.webmanifest">
<link rel="apple-touch-icon" href="{r}assets/icons/apple-touch-icon.png">
<meta name="theme-color" content="#fbfaf7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#15181d" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Book">'''

HEAD = '''<!-- book:head -->
{seo}
''' + APP_HEAD.format(r='../') + '''
<link rel="stylesheet" href="../assets/guide.css">
<link rel="stylesheet" href="../assets/book.css">{katex_css}
<script src="../assets/book-data.js" defer></script>{katex_js}
<script src="../assets/book.js" defer></script>
<script src="../assets/guide.js" defer></script>
<script src="../assets/marks.js" defer></script>
<!-- /book:head -->'''
KATEX_CSS = '\n<link rel="stylesheet" href="../assets/vendor/katex/katex.min.css">'
KATEX_JS = ('\n<script src="../assets/vendor/katex/katex.min.js" defer></script>'
            '\n<script src="../assets/vendor/katex/auto-render.min.js" defer></script>')


def tex_words(t):
    """Inline LaTeX as plain words for the search index: \\(R = L/\\tan\\delta\\) -> 'R = L/tan delta'."""
    t = re.sub(r'\\(?:mathbf|mathrm|text|operatorname|boldsymbol|hat|bar|tilde)\b', '', t)
    t = re.sub(r'\\([a-zA-Z]+)', r' \1 ', t)
    t = re.sub(r'\\.|[{}^_&]', ' ', t)
    return ' ' + t + ' '


def clean(s):
    s = re.sub(r'\\\[.*?\\\]', ' ', s, flags=re.S)                  # display equations
    s = re.sub(r'\\\((.*?)\\\)', lambda m: tex_words(m.group(1)), s, flags=re.S)
    return re.sub(r'\s+', ' ', s).strip()


def main():
    cfg = json.loads((BOOK / 'book.json').read_text(encoding='utf-8'))
    parts, chapters, search, problems = [], [], [], []
    num = 0
    for pi, part in enumerate(cfg['parts']):
        pnum = part.get('num') or ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV'][pi]
        parts.append(dict(id=part['id'], num=pnum, title=part['title'], intro=part.get('intro', '')))
        for slug in part['chapters']:
            meta = cfg['chapters'].get(slug, {})
            f = BOOK / 'ch' / f'{slug}.html'
            if not f.exists():
                problems.append(f'{slug}: ch/{slug}.html missing (listed in book.json)')
                continue
            src = f.read_text(encoding='utf-8')
            p = Chapter()
            p.feed(src)
            num += 1
            title = meta.get('title') or p.h1 or slug
            secs = []
            for s in p.sections:
                text = clean(''.join(s['text']))
                s['words'] = len(text.split())
                if s['level'] <= 2:
                    secs.append(dict(id=s['id'], n=s['n'], t=s['t'], l=s['level']))
                search.append(dict(c=slug, id=s['id'], n=s['n'], t=s['t'] or title, x=text))
            words = sum(s['words'] for s in p.sections)
            chapters.append(dict(slug=slug, num=num, part=part['id'], title=title, subtitle=meta.get('subtitle', ''),
                                 words=words, sections=secs))  # sources stay in book.json only (private PDF names)
            # checks
            seen = set()
            for i in p.ids:
                if i in seen:
                    problems.append(f'{slug}: duplicate id "{i}"')
                seen.add(i)
            for im in p.imgs:
                if not im.startswith(('data:', 'http')) and not (f.parent / im).exists():
                    problems.append(f'{slug}: missing image {im}')
            n_gap, n_todo = src.count('⟦?⟧'), src.count('todo-crop')
            if n_gap or n_todo:
                problems.append(f'{slug}: {n_gap} ⟦?⟧ gaps, {n_todo} todo crops left from conversion')
            if f'name="guide-id" content="{slug}"' not in src:
                problems.append(f'{slug}: guide-id meta must be "{slug}"')
            # shared head block
            if 'seo' not in meta:
                problems.append(f'{slug}: "seo" (benefit, description) missing in book.json')
            page_seo = meta.get('seo') or dict(benefit=cfg['title'], description=meta.get('subtitle', ''))
            head = HEAD.format(seo=seo.head(cfg['site'], f'ch/{slug}.html', title, page_seo),
                               katex_css=KATEX_CSS if p.has_math else '', katex_js=KATEX_JS if p.has_math else '')
            if '<!-- book:head -->' in src:
                new = re.sub(r'<!-- book:head -->.*?<!-- /book:head -->', lambda m: head, src, flags=re.S)
            else:
                new = re.sub(r'\s*<link rel="stylesheet" href="\.\./assets/[^"]+">', '', src)
                new = re.sub(r'\s*<script src="\.\./assets/[^"]+" defer></script>', '', new)
                new = new.replace('</head>', head + '\n</head>', 1)
            top, body = new.split('<!-- book:head -->', 1)           # the title lives in the shared block
            new = re.sub(r'<title>.*?</title>\n?', '', top, flags=re.S) + '<!-- book:head -->' + body
            if new != src:
                f.write_text(new, encoding='utf-8')
    for f in sorted((BOOK / 'ch').glob('*.html')):
        if f.stem not in {c['slug'] for c in chapters} and not f.stem.startswith('_'):
            problems.append(f'ch/{f.name} is not listed in book.json')

    data = dict(title=cfg['title'], short=cfg.get('short', 'Book'), parts=parts, chapters=chapters)
    (BOOK / 'assets' / 'book-data.js').write_text(
        '/* generated by tools/build_book.py from book.json — do not edit */\nwindow.BOOK = ' +
        json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
    (BOOK / 'assets' / 'search-index.js').write_text(
        '/* generated by tools/build_book.py — do not edit */\nwindow.BOOK_SEARCH = ' +
        json.dumps(search, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
    (BOOK / 'index.html').write_text(home(cfg, parts, chapters), encoding='utf-8')
    sys.path.insert(0, str(BOOK / 'tools' / 'images'))
    import credits
    (BOOK / 'credits.html').write_text(credits.credits_html(titles={c['slug']: c['title'] for c in chapters},
                                                            head=seo.head(cfg['site'], 'credits.html', 'Image credits',
                                                                          cfg['seo']['credits'])),
                                       encoding='utf-8')
    problems += ['credits: ' + p for p in credits.check()]
    total = sum(c['words'] for c in chapters)
    print(f'{len(chapters)} chapters in {len(parts)} parts, {total:,} words, {len(search)} search entries')
    for pr in problems:
        print('  !', pr)


def home(cfg, parts, chapters):
    e = lambda s: html.escape(str(s), quote=True)
    out = []
    for p in parts:
        chs = [c for c in chapters if c['part'] == p['id']]
        if not chs:
            continue
        out.append(f'<section class="b-part" id="part-{e(p["id"])}">')
        out.append(f'<h2><span class="num">Part {e(p["num"])}</span>{e(p["title"])}</h2>')
        if p['intro']:
            out.append(f'<p>{e(p["intro"])}</p>')
        for c in chs:
            secs = ''.join(f'<li><a href="ch/{e(c["slug"])}.html#{e(s["id"])}"><span class="n">{e(s["n"])}</span>{e(s["t"])}</a></li>'
                           for s in c['sections'] if s['l'] == 1)
            out.append(
                f'<div class="b-ch" data-slug="{e(c["slug"])}"><div class="n">{c["num"]}</div>'
                f'<div><h3><a href="ch/{e(c["slug"])}.html">{e(c["title"])}</a></h3>'
                + (f'<div class="sub">{e(c["subtitle"])}</div>' if c['subtitle'] else '')
                + '</div>'
                f'<div class="stat"><span class="t"></span></div>'
                f'<details><summary>{len([s for s in c["sections"] if s["l"] == 1])} sections</summary><ol>{secs}</ol></details></div>')
        out.append('</section>')
    body = '\n'.join(out)
    sub = f'\n  <p class="subtitle">{e(cfg["subtitle"])}</p>' if cfg.get('subtitle') else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{seo.head(cfg["site"], "", cfg["title"], cfg["seo"]["index"])}
{APP_HEAD.format(r='')}
<link rel="stylesheet" href="assets/guide.css">
<link rel="stylesheet" href="assets/book.css">
<script src="assets/book-data.js" defer></script>
<script src="assets/book.js" defer></script>
<script src="assets/guide.js" defer></script>
</head>
<body data-page="home">
<main class="b-home-doc">
<header class="g-title">
  <h1>{e(cfg["title"])}</h1>{sub}
</header>
<div class="b-homebar" data-no-mark>
  <button type="button" class="b-q">Search all chapters <kbd>/</kbd></button>
</div>
{body}
<section class="b-marks gm-ui" data-no-mark>
  <h2>Marks</h2>
  <div class="gm-actions">
    <button type="button" class="primary" data-act="export">Export all marks</button>
    <button type="button" data-act="copy">Copy as text</button>
    <button type="button" data-act="import">Import</button>
    <input type="file" accept=".json,application/json" hidden>
  </div>
  <div class="b-mlist"></div>
</section>
<p class="b-foot"><a href="{e(cfg["site"]["home"])}">Author&#x27;s website</a> · <a href="credits.html">Image credits and licences</a><span class="b-offline" data-no-mark></span></p>
</main>
</body>
</html>
'''


if __name__ == '__main__':
    main()
