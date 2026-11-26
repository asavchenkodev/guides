#!/usr/bin/env python3
"""Generic clean-ups applied to every converted chapter (after pdf2html.py + page.py).

usage: fix_common.py <chapter.html>   (edits in place)
"""
import html, re, sys
sys.path.insert(0, sys.path[0])
from fix_lib import fact_strips, heading_badges, numbered_paras, box_title_case, merge_box_continuations, label_rows, before_after, section_glossaries, rejoin_split_tables, merge_continuation_rows

path = sys.argv[1]
s = open(path).read()

# --- spacing around inline code and punctuation (PDF spans leave stray spaces); never inside <pre> ---
def tidy(t):
    t = re.sub(r'</code>\s+([,.;:)!?])', r'</code>\1', t)
    t = re.sub(r'\(\s+<code>', '(<code>', t)
    t = re.sub(r'(\w) ([,;:])(?= )', r'\1\2', t)
    t = t.replace('<strong> ', ' <strong>').replace(' </strong>', '</strong> ')
    t = re.sub(r'<strong>([^<]*?)([,.;:])</strong>', r'<strong>\1</strong>\2', t)
    return t


parts = re.split(r'(<pre>.*?</pre>)', s, flags=re.S)
s = ''.join(p if p.startswith('<pre>') else tidy(p) for p in parts)


def slug(t):
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t[:40] or 'x'


# --- glossary chapters: table -> dl.glossary ---
def glossary(m):
    sec = m.group(0)
    tm = re.search(r'<table>(.*?)</table>', sec, re.S)
    if not tm:
        return sec
    rows = re.findall(r'<tr>(.*?)</tr>', tm.group(1), re.S)
    grid = []
    for r in rows:
        cells = [c.strip() for c in re.findall(r'<t[hd]>(.*?)</t[hd]>', r, re.S)]
        # a wrapped definition continues in a row with an empty term cell
        if grid and len(cells) == len(grid[-1]) and len(cells) % 2 == 1 and not cells[0] and any(cells):
            grid[-1] = [(a + ' ' + b).strip() for a, b in zip(grid[-1], cells)]
        else:
            grid.append(cells)
    entries = []
    extra = None
    if grid and len(grid[0]) == 3 and '<th>' in rows[0]:
        extra = re.sub(r'(?i)\s*usage$', '', re.sub(r'<[^>]+>', '', grid[0][2]).strip())
    for cells in grid:
        if extra and len(cells) == 3:
            term, mean = cells[0], cells[1]
            if cells[2] and re.sub(r'<[^>]+>', '', cells[2]) not in re.sub(r'<[^>]+>', '', term + ' ' + mean):
                mean += '<br><small>%s: <i>%s</i></small>' % (extra, cells[2])
            if term and re.sub(r'<[^>]+>', '', term).strip().lower() not in ('term', 'english', 'acronym', 'abbreviation'):
                entries.append((term, mean))
            continue
        for i in range(0, len(cells) - 1, 2):
            term, mean = cells[i].strip(), cells[i + 1].strip()
            if not term or re.sub(r'<[^>]+>', '', term).strip().lower() in ('term', 'english', 'acronym', 'abbreviation'):
                continue
            entries.append((term, mean))
    if len(entries) < 3:
        return sec
    if any(len(re.findall(r'<t[hd]>', r)) == 4 for r in rows[:2]):
        entries.sort(key=lambda e: re.sub(r'<[^>]+>', '', e[0]).lower())
    seen = set()
    dl = ['<dl class="glossary">']
    for term, mean in entries:
        t = re.sub(r'</?strong>', '', term)
        i = 'gl-' + slug(t)
        while i in seen:
            i += '-2'
        seen.add(i)
        dl.append('<dt id="%s">%s</dt><dd>%s</dd>' % (i, t, mean))
    dl.append('</dl>')
    sec = sec.replace(tm.group(0), '\n'.join(dl), 1)
    sec = re.sub(r'<section class="chapter" id="ch-[^"]+">', '<section class="chapter" id="ch-glossary">', sec, count=1)
    sec = re.sub(r'<h2><span class="num">[^<]*</span>', '<h2><span class="num">G</span>', sec, count=1)
    return sec


s = re.sub(r'<section class="chapter" id="ch-[^"]+">\s*<h2><span class="num">[^<]*</span>Glossary[^<]*</h2>.*?(?=<section class="chapter"|</main>)',
           glossary, s, flags=re.S)

# --- runs of untitled boxes that start with a short bold title and hold a list -> cheat-sheet grid ---
card_re = re.compile(r'<div class="box note"><p><strong>([^<]{2,60})</strong></p>(<ul>.*?</ul>)</div>', re.S)


def cheats(m):
    cards = card_re.findall(m.group(0))
    return '<div class="cheatsheet">' + ''.join('<div><h4>%s</h4>%s</div>' % (t, u) for t, u in cards) + '</div>'


s = re.sub(r'(?:<div class="box note"><p><strong>[^<]{2,60}</strong></p><ul>.*?</ul></div>\s*){2,}', cheats, s, flags=re.S)

# --- fact strips, LAW/STD badges in headings, '1. … 2. …' paragraph runs ---
s = fact_strips(s)
s = heading_badges(s)
s = numbered_paras(s)
s = box_title_case(s)
s = merge_box_continuations(s)
s = label_rows(s)
s = before_after(s)
s = section_glossaries(s)
s = rejoin_split_tables(s)
s = merge_continuation_rows(s)

open(path, 'w').write(s)
print('fixed', path)
