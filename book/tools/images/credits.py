#!/usr/bin/env python3
"""Image credits: one manifest (book/img/CREDITS.json), one gate, two outputs.

    python3 book/tools/images/credits.py            check the manifest against book/img and the chapters
    python3 book/tools/images/credits.py notices    print the THIRD_PARTY_NOTICES.txt text

Used by build_book.py (writes book/credits.html, prints problems as warnings) and publish.py (fails on
problems, writes THIRD_PARTY_NOTICES.txt and copies the licence texts to licenses/).

The gate: every file under img/ is either listed in an `images` entry or matches a `generated` pattern;
every entry's licence is in `allowed_licenses` (NC, ND, unknown fail unless the entry has an
`approved_exception` naming who approved it and why); licences marked needs_text (MIT, BSD, Apache) have
their licence files; listed files exist; each chapter in used_in exists, references the file, and mentions
the entry's credit_mark (so the caption credits the source). Standard library only.
"""
import fnmatch
import html
import json
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parents[2]
MANIFEST = BOOK / 'img' / 'CREDITS.json'
KATEX = ('KaTeX (assets/vendor/katex/, incl. fonts): MIT licence, see assets/vendor/katex/LICENSE.')


def load():
    return json.loads(MANIFEST.read_text(encoding='utf-8'))


def check(m=None):
    m = m or load()
    probs, owned = [], {}
    lic = m['allowed_licenses']
    for e in m['images']:
        eid = e.get('id', '?')
        for k in ('id', 'files', 'title', 'author', 'source_url', 'license', 'used_in', 'credit_mark', 'retrieved'):
            if not e.get(k) and k != 'used_in':
                probs.append(f'{eid}: field "{k}" missing')
        L = e.get('license')
        if L not in lic and not e.get('approved_exception'):
            probs.append(f'{eid}: licence {L!r} not allowed (NC/ND/unknown need "approved_exception")')
        if lic.get(L, {}).get('needs_text'):
            if not e.get('license_files'):
                probs.append(f'{eid}: {L} needs license_files (the licence text ships with the book)')
            if not e.get('copyright'):
                probs.append(f'{eid}: {L} needs a copyright line')
        for lf in e.get('license_files', []):
            if not (BOOK / lf).is_file():
                probs.append(f'{eid}: licence file {lf} missing')
        for f in e['files']:
            owned[f] = eid
            if not (BOOK / 'img' / f).is_file():
                probs.append(f'{eid}: img/{f} missing')
        for u in e.get('used_in', []):
            ch = BOOK / 'ch' / f'{u["chapter"]}.html'
            if not ch.is_file():
                probs.append(f'{eid}: chapter {u["chapter"]} missing')
                continue
            src = ch.read_text(encoding='utf-8')
            if not any(f'img/{f}' in src for f in e['files']):
                probs.append(f'{eid}: {u["chapter"]} uses none of its files')
            if e.get('credit_mark') and e['credit_mark'].lower() not in src.lower():
                probs.append(f'{eid}: {u["chapter"]} does not credit "{e["credit_mark"]}" (add a g-credit line)')
    for p in sorted((BOOK / 'img').rglob('*')):
        if not p.is_file() or p == MANIFEST:
            continue
        rel = p.relative_to(BOOK / 'img').as_posix()
        if rel not in owned and not any(fnmatch.fnmatch(rel, g) for g in m['generated']):
            probs.append(f'img/{rel}: no CREDITS.json entry and not a generated pattern')
    return probs


def notices(m=None):
    m = m or load()
    out = ['Third-party material in this book', '=' * 33, '', KATEX, '']
    for e in m['images']:
        L = m['allowed_licenses'].get(e['license'], {'name': e['license'], 'url': ''})
        files = ', '.join('img/' + f for f in e['files'][:4]) + (f' and {len(e["files"]) - 4} more' if len(e['files']) > 4 else '')
        out.append(f'{e["title"]}.\n  {(e.get("copyright") or e["author"]).rstrip(".")}. Source: {e.get("source_name", "")} {e["source_url"]}'
                   f'\n  Licence: {L["name"]} {L["url"]}' +
                   (''.join(f'\n  Licence text: licenses/{Path(lf).name}' for lf in e.get('license_files', []))) +
                   (f'\n  Changes: {e["modifications"]}' if e.get('modifications') else '') + f'\n  Files: {files}\n')
    out.append('All other figures, diagrams and images were generated for this book (synthetic scenes, simulations, '
               'plots and our own renders). A per-chapter list is in credits.html.')
    return '\n'.join(out) + '\n'


def credits_html(m=None, titles=None, head='<title>Image credits</title>'):
    """book/credits.html: one table per chapter. titles: slug -> chapter title (from book-data).
    head: title and search tags of the page (tools/seo.py)."""
    m = m or load()
    titles = titles or {}
    e_ = lambda s: html.escape(str(s), quote=True)
    by_ch = {}
    for e in m['images']:
        for u in e.get('used_in', []):
            by_ch.setdefault(u['chapter'], []).append(e)
    rows = []
    for slug in sorted(by_ch, key=lambda s: list(titles).index(s) if s in titles else 999):
        rows.append(f'<h2><a href="ch/{e_(slug)}.html">{e_(titles.get(slug, slug))}</a></h2>')
        rows.append('<table class="rows"><thead><tr><th>Image</th><th>Source and author</th><th>Licence</th><th>Changes</th></tr></thead><tbody>')
        for e in by_ch[slug]:
            L = m['allowed_licenses'].get(e['license'], {'name': e['license'], 'url': ''})
            lic = f'<a href="{e_(L["url"])}">{e_(L["name"])}</a>' if L.get('url') else e_(L['name'])
            if e.get('license_files'):
                lic += ' · ' + ', '.join(f'<a href="licenses/{e_(Path(lf).name)}">text</a>' for lf in e['license_files'])
            rows.append(f'<tr><td>{e_(e["title"])}<br><small>{e_(", ".join(e["files"][:3]))}'
                        f'{" …" if len(e["files"]) > 3 else ""}</small></td>'
                        f'<td><a href="{e_(e["source_url"])}">{e_(e.get("source_name") or e["source_url"])}</a><br>'
                        f'{e_(e.get("copyright") or e["author"])}</td><td>{lic}</td><td>{e_(e.get("modifications", ""))}</td></tr>')
        rows.append('</tbody></table>')
    body = '\n'.join(rows)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{head}
<link rel="icon" type="image/png" href="assets/icons/favicon.png">
<link rel="stylesheet" href="assets/guide.css">
<link rel="stylesheet" href="assets/book.css">
</head>
<body data-page="credits">
<main class="b-home-doc">
<header class="g-title">
  <p><a href="index.html">← Contents</a></p>
  <h1>Image credits</h1>
  <p class="subtitle">Real photographs and images derived from them, with their sources and licences.</p>
</header>
<p>Most figures in this book are drawn or computed for it: diagrams, plots, simulations and synthetic scenes.
The images below come from others, used under the licences named, or are our own model and algorithm outputs on
those images. Licence texts that must travel with the images are linked. KaTeX (formula rendering) is MIT licensed.</p>
{body}
</main>
</body>
</html>
'''


if __name__ == '__main__':
    if sys.argv[1:] == ['notices']:
        print(notices())
    else:
        pr = check()
        print('\n'.join(pr) if pr else 'credits check clean')
        sys.exit(1 if pr else 0)
