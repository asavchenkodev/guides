#!/usr/bin/env python3
"""Restructure an imported (PDF-converted) chapter into the layout of the hand-written chapters.

Usage: python3 book/tools/restructure/apply.py <slug> [<slug> ...]

Idempotent. Reads book/ch/<slug>.html as it is now and only touches whole sections by id, so text-level
passes by other scripts can run before or after it. Inputs in book/tools/restructure/<slug>/:
  cheat.html, interview.html, glossary.html, reading.html   complete <section class="chapter" id="ch-…"> blocks;
                                                             replace the section with that id or are inserted
  leads.json      {"ch-3": "lead text"}: <p class="lead"> added after the h2 of a section that has none
  config.json     {"lead_first_p": true}: a plain <p> directly after a chapter h2 becomes <p class="lead">
  remove.json     ["ch-intro", …]: sections removed (wrapper text only)
  extra.py        optional: def patch(html) -> html for chapter-specific moves
  insert/*.html   blocks whose first line is <!-- after: ID --> or <!-- append: SECTION-ID -->; the block must
                  carry an id; an existing element with that id is replaced instead (idempotent)
  interactive.js  injected as <script id="rs-interactive"> before </body>
h2 numbers of ch-interview / ch-glossary / ch-reading are normalised to Q / G / R.
End matter is put in the order: other sections, ch-cheat, ch-interview, ch-glossary, ch-reading.
Then run python3 book/tools/build_book.py.
"""
import json, re, sys, importlib.util
from pathlib import Path

BOOK = Path(__file__).resolve().parents[2]
TAIL = ['ch-cheat', 'ch-interview', 'ch-glossary', 'ch-reading']
FRAG = {'cheat.html': 'ch-cheat', 'interview.html': 'ch-interview', 'glossary.html': 'ch-glossary',
        'reading.html': 'ch-reading'}


def find_section(html, sid):
    m = re.search(r'<section\b[^>]*\bid="%s"[^>]*>' % re.escape(sid), html)
    if not m:
        return None
    depth, pos = 0, m.start()
    for t in re.finditer(r'<section\b|</section>', html[m.start():]):
        depth += 1 if t.group(0) != '</section>' else -1
        if depth == 0:
            return m.start(), m.start() + t.end()
    raise ValueError('unbalanced section ' + sid)


def find_elem(html, eid):
    m = re.search(r'<(\w+)\b[^>]*\bid="%s"[^>]*>' % re.escape(eid), html)
    if not m:
        return None
    tag, depth = m.group(1), 0
    for t in re.finditer(r'<%s\b|</%s>' % (tag, tag), html[m.start():]):
        depth += -1 if t.group(0).startswith('</') else 1
        if depth == 0:
            return m.start(), m.start() + t.end()
    raise ValueError('unbalanced ' + eid)


def insert_block(html, block):
    head, body = block.split('\n', 1)
    mode, ref = re.match(r'<!--\s*(after|append):\s*([\w-]+)\s*-->', head).groups()
    bid = re.search(r'\bid="([^"]+)"', body).group(1)
    span = find_elem(html, bid)
    if span:
        return html[:span[0]] + body.strip() + html[span[1]:]
    a, b = find_elem(html, ref)
    if mode == 'after':
        return html[:b] + '\n' + body.strip() + html[b:]
    i = html.rindex('</section>', a, b)
    return html[:i].rstrip() + '\n' + body.strip() + '\n' + html[i:]


def cut(html, sid):
    span = find_section(html, sid)
    if not span:
        return html, None
    a, b = span
    # also take surrounding whitespace
    while b < len(html) and html[b] in ' \t\r\n':
        b += 1
    return html[:a] + html[b:], html[span[0]:span[1]]


def main(slug):
    d = BOOK / 'tools' / 'restructure' / slug
    p = BOOK / 'ch' / f'{slug}.html'
    html = p.read_text(encoding='utf-8')
    orig = html
    for sid in json.loads((d / 'remove.json').read_text()) if (d / 'remove.json').exists() else []:
        html, _ = cut(html, sid)
    extra = d / 'extra.py'
    if extra.exists():
        spec = importlib.util.spec_from_file_location('extra', extra)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        html = mod.patch(html)
    for f in sorted((d / 'insert').glob('*.html')) if (d / 'insert').exists() else []:
        html = insert_block(html, f.read_text(encoding='utf-8'))
    js = d / 'interactive.js'
    if js.exists():
        html = re.sub(r'\n?<script id="rs-interactive">.*?</script>', '', html, flags=re.S)
        i = html.rindex('</body>')
        html = html[:i] + '<script id="rs-interactive">\n' + js.read_text(encoding='utf-8') + '\n</script>\n' + html[i:]
    tail = {}
    for sid in TAIL:
        html, sec = cut(html, sid)
        if sec:
            tail[sid] = sec
    for fn, sid in FRAG.items():
        if (d / fn).exists():
            sec = (d / fn).read_text(encoding='utf-8').strip()
            assert sec.startswith('<section') and f'id="{sid}"' in sec.split('>', 1)[0], fn
            tail[sid] = sec
    block = '\n\n'.join(tail[s] for s in TAIL if s in tail)
    i = html.rindex('</main>')
    html = html[:i].rstrip() + '\n\n' + block + '\n\n' + html[i:]
    for sid, num in (('ch-interview', 'Q'), ('ch-glossary', 'G'), ('ch-reading', 'R')):
        span = find_section(html, sid)
        if span:
            sec = html[span[0]:span[1]]
            if re.search(r'<h2[^>]*>\s*<span class="num">', sec):
                sec = re.sub(r'(<h2[^>]*>\s*<span class="num">)[^<]*(</span>)', r'\g<1>%s\2' % num, sec, count=1)
            else:
                sec = re.sub(r'(<h2[^>]*>)', r'\1<span class="num">%s</span>' % num, sec, count=1)
            if sid == 'ch-reading':
                sec = sec.replace('</span>Where to go deeper</h2>', '</span>Further reading</h2>')
            if sid == 'ch-glossary':                       # give every term a stable id
                used = set(re.findall(r'\bid="([^"]+)"', html))
                def dt(m):
                    base = 'gl-' + (re.sub(r'[^a-z0-9]+', '-', re.sub(r'<[^>]+>', '', m.group(1)).lower()).strip('-')[:40] or 'term')
                    gid, k = base, 2
                    while gid in used:
                        gid, k = f'{base}-{k}', k + 1
                    used.add(gid)
                    return f'<dt id="{gid}">{m.group(1)}</dt>'
                sec = re.sub(r'<dt>(.*?)</dt>', dt, sec)
            html = html[:span[0]] + sec + html[span[1]:]
    cfg = json.loads((d / 'config.json').read_text()) if (d / 'config.json').exists() else {}
    if cfg.get('lead_first_p'):
        html = re.sub(r'(<section class="chapter[^"]*" id="ch-[\w-]+"[^>]*>\s*<h2[^>]*>.*?</h2>\s*)<p>', r'\1<p class="lead">', html)
    leads = json.loads((d / 'leads.json').read_text()) if (d / 'leads.json').exists() else {}
    for sid, lead in leads.items():
        span = find_section(html, sid)
        assert span, sid
        a, b = span
        sec = html[a:b]
        h2 = re.search(r'</h2>\s*', sec)
        if re.match(r'<p class="lead"', sec[h2.end():]):
            continue
        sec = sec[:h2.end()] + f'<p class="lead">{lead}</p>\n' + sec[h2.end():]
        html = html[:a] + sec + html[b:]
    # inline code in a question title does not wrap inside the flex <summary> (mobile overflow): keep it as text
    span = find_section(html, 'ch-interview')
    if span:
        a, b = span
        sec = re.sub(r'<summary>.*?</summary>', lambda m: re.sub(r'</?code>', '', m.group(0)), html[a:b], flags=re.S)
        html = html[:a] + sec + html[b:]
    # long URLs and paths in the reading list overflow on phones: allow breaks after / . _ -
    span = find_section(html, 'ch-reading')
    if span:
        a, b = span
        def brk(m):
            w = m.group(0)
            if len(w) < 28 or '<wbr>' in w:
                return w
            return re.sub(r'([/._-])(?=[^/._-])', r'\1<wbr>', w)
        parts = re.split(r'(<[^>]+>)', html[a:b])
        parts = [x if x.startswith('<') else re.sub(r'[^\s<>]+', brk, x) for x in parts]
        html = html[:a] + ''.join(parts) + html[b:]
    # ids must stay unique
    ids = re.findall(r'\bid="([^"]+)"', html)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        sys.exit(f'{slug}: duplicate ids {dup[:10]}')
    if html != orig:
        p.write_text(html, encoding='utf-8')
    print(slug, 'changed' if html != orig else 'unchanged', len(orig), '->', len(html))


if __name__ == '__main__':
    for s in sys.argv[1:]:
        main(s)
