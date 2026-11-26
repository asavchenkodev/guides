#!/usr/bin/env python3
"""Compact index of the book's anchors, for cross-links without reading other chapters.

  python3 book/tools/write/anchors.py                  chapters: slug, part, title, section count
  python3 book/tools/write/anchors.py autosar linux    all h2/h3 anchors of these chapters
  python3 book/tools/write/anchors.py -k 'watchdog|DoIP' [--skip slug] [-n 20]
                                                      sections whose title or text matches, ranked, with a snippet
  python3 book/tools/write/anchors.py -g 'ASIL|watchdog'  glossary entries that match (slug#gl-id  term)

Link form inside a chapter: <a href="autosar.html#s-4-2">AUTOSAR 4.2</a>; assemble.py checks every such link.
"""
import argparse, html, json, re, signal
from pathlib import Path

BOOK = Path(__file__).resolve().parents[2]
SEC = re.compile(r'<section[^>]*\bid="([^"]+)"[^>]*>\s*<h([23])[^>]*>(.*?)</h\2>', re.S)


def text(s):
    s = re.sub(r'<(svg|script|style)\b.*?</\1>', ' ', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def head(h):
    m = re.match(r'\s*<span class="num">([^<]*)</span>(.*)', h, re.S)
    return (m.group(1), text(m.group(2))) if m else ('', text(h))


def order():
    b = json.loads((BOOK / 'book.json').read_text(encoding='utf-8'))
    out = []
    for p in b['parts']:
        for slug in p['chapters']:
            out.append((slug, p['id'], b['chapters'].get(slug, {}).get('title', slug)))
    return out


def sections(slug):
    p = BOOK / 'ch' / f'{slug}.html'
    if not p.exists():
        return []
    s = p.read_text(encoding='utf-8')
    ms = list(SEC.finditer(s))
    res = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(s)
        num, title = head(m.group(3))
        res.append((m.group(1), int(m.group(2)), num, title, s[m.end():end]))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slugs', nargs='*')
    ap.add_argument('-k', help='regex (case-insensitive) searched in section titles and text')
    ap.add_argument('-g', help='regex searched in glossary terms')
    ap.add_argument('-n', type=int, default=20, help='max results for -k (default 20)')
    ap.add_argument('--skip', action='append', default=[], help='chapter slug to leave out (e.g. the one being written)')
    a = ap.parse_args()
    chapters = [c for c in order() if c[0] not in a.skip]

    if a.g:
        rx = re.compile(a.g, re.I)
        for slug, _, _ in chapters:
            p = BOOK / 'ch' / f'{slug}.html'
            if not p.exists():
                continue
            for gid, term in re.findall(r'<dt id="([^"]+)">(.*?)</dt>', p.read_text(encoding='utf-8'), re.S):
                if rx.search(text(term)):
                    print(f'{slug}#{gid}  {text(term)}')
        return

    if a.k:
        rx = re.compile(a.k, re.I)
        hits = []
        for slug, _, _ in chapters:
            for sid, lvl, num, title, body in sections(slug):
                if lvl != 3 or sid.startswith('s-q'):
                    continue
                t = text(body)
                n = len(rx.findall(t)) + 3 * len(rx.findall(title))
                if n:
                    m = rx.search(t) or rx.search(title)
                    src = t if rx.search(t) else title
                    snip = src[max(0, m.start() - 60):m.end() + 60]
                    hits.append((n, slug, sid, num, title, snip))
        hits.sort(key=lambda h: -h[0])
        for n, slug, sid, num, title, snip in hits[:a.n]:
            print(f'{slug}#{sid}  {num} {title}  [{n}]  …{snip}…')
        if len(hits) > a.n:
            print(f'({len(hits) - a.n} more; raise -n or narrow the regex)')
        return

    if a.slugs:
        for slug in a.slugs:
            for sid, lvl, num, title, _ in sections(slug):
                print(f'{slug}#{sid}  {"" if lvl == 2 else "  "}{num} {title}')
        return

    for slug, part, title in chapters:
        n = sum(1 for s in sections(slug) if s[1] == 3)
        print(f'{slug:28} {part:12} {n:3}  {title}')


if __name__ == '__main__':
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
