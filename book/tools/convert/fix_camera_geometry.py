"""Hand fixes for the Camera geometry chapter after a page-by-page review against the PDF.

Converter run: pdf2chapter.py Camera_Geometry_Automotive_Guide.pdf --skip 1 --keep-hyphens (the PDF was printed from a
browser, so a hyphen at a line end is real). The PDF sets its math with KaTeX; most inline math is put back by the
converter, the display equations and the sections where it failed are retyped in cg_sections.py.
"""
import sys, re
sys.path.insert(0, '/tmp/claude-0/w/fix')
import pymupdf as fitz, finalize
from cg_sections import S as SECTIONS, P as PATCHES

SLUG = 'camera-geometry'
PDF = '/mnt/project-files/guides/Camera_Geometry_Automotive_Guide.pdf'
d = fitz.open(PDF)
S = open(f'/tmp/claude-0/w/out/ch/{SLUG}.html').read()


def sub(pat, new, count=1, flags=0):
    global S
    n = len(re.findall(pat, S, flags))
    assert n >= 1, pat
    S = re.sub(pat, new, S, count=count, flags=flags)


def lit(old, new, count=1):
    global S
    assert old in S, old
    S = S.replace(old, new, count)


# --- sections retyped from the page images ---------------------------------------------------------------
def figure(fid, body):
    m = re.search(rf'<figure data-p="\d+" id="{fid}" class="pdf-fig">.*?</figure>', body, re.S)
    assert m, fid
    return m.group(0)


for sid, new in SECTIONS.items():
    i = S.index(f'<section id="{sid}">')
    h = S.index('</h3>\n', i) + len('</h3>\n')
    j = S.index('</section>', h)
    old = S[h:j]
    ps = re.findall(r'<p data-p="\d+">.*?</p>', old)
    new = re.sub(r'\{\{(f-\d+)\}\}', lambda m: figure(m.group(1), S), new)
    new = re.sub(r'\{\{orig-p:(\d+)\}\}', lambda m: ps[int(m.group(1))], new)
    new = re.sub(r'\{\{box:([^}]+)\}\}', lambda m: re.search(
        rf'<div data-p="\d+" class="box \w+"><span class="box-title">{re.escape(m.group(1))}.*?</div>', old, re.S).group(0), new)
    S = S[:h] + new.strip() + '\n' + S[j:]

# --- smaller patches inside sections the converter got mostly right --------------------------------------
for start, end, new in PATCHES:
    if start.startswith('re:'):
        sub(start[3:], lambda m, n=new: n, flags=re.S)
        continue
    i = S.index(start)
    j = i + len(start) if end is None or start.endswith(end) else S.index(end, i + len(start)) + len(end)
    S = S[:i] + new + S[j:]

# --- run-in subheadings set at 10.6 pt -------------------------------------------------------------------
n = 0
for pno in range(1, d.page_count):
    for b in d[pno].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t and all(abs(s['size'] - 10.6) < 0.05 for s in l['spans'] if s['text'].strip()):
                pat = rf'<p data-p="{pno + 1}">(?:<b>)?{re.escape(t)}(?:</b>)?</p>'
                if re.search(pat, S):
                    S = re.sub(pat, f'<h4>{t}</h4>', S, count=1)
                    n += 1
print('subheadings', n)

# --- chapter openings: kicker lines, reader tags, intro paragraph, the rule drawn under the title ----------
S = re.sub(r'<p data-p="\d+">(?:BEFORE YOU START|FOUNDATIONS|OPTICS|CALIBRATION|VIEW SYNTHESIS|PERCEPTION|IMPLEMENTATION|'
           r'QUALITY|REFERENCE)</p>\n', '', S)
S = re.sub(r'<figure data-p="\d+" class="todo-crop".*?</figure>\n', '', S)
lit('<figure data-p="26" id="f-p26-16" class="pdf-fig"><img src="../img/camera-geometry/f-p26-16.png" width="242" height="29" '
    'loading="lazy" alt="Figure"></figure>\n', '<p data-p="26">Manager: 6.1, 6.2, 6.5 — cost and process</p>\n')
# chapter 7's title wrapped onto two lines and came out as two chapters
sub(r'<p data-p="31">7</p>\n</section>\n<section class="chapter" id="ch-bowl">\n<h2 data-p="31">bowl</h2>\n', '')
lit('Views for the driver: single camera, top view, 3D</h2>', 'Views for the driver: single camera, top view, 3D bowl</h2>')


def tags(m):
    items = re.findall(r'<p data-p="\d+">((?:Engineer|ISP|Manager): [^<]*)</p>\n', m.group(0))
    return '<p class="see">Reading paths: ' + ' · '.join(items) + '</p>\n'


S, k = re.subn(r'(?:<p data-p="\d+">(?:Engineer|ISP|Manager): [^<]*</p>\n)+', tags, S)
print('reader tag rows', k)
S, k = re.subn(r'(</h2>\n(?:<p class="see">.*?</p>\n)?)<h4 data-p="\d+">(.*?)</h4>', r'\1<p>\2</p>', S)
print('intro paragraphs', k)

# chapter ids and numbers
chs = re.findall(r'<section class="chapter" id="([^"]+)">\n<h2 data-p="\d+">', S)
for num, cid in enumerate(chs):
    new_id = 'ch-cheat' if cid == 'ch-cheat-sheet' else ('ch-intro' if num == 0 else f'ch-{num}')
    S = S.replace(f'<section class="chapter" id="{cid}">', f'<section class="chapter" id="{new_id}">')
    if num:
        S = re.sub(rf'(<section class="chapter" id="{new_id}">\n<h2 data-p="\d+">)', rf'\1<span class="num">{num}</span>', S)

# the printed table of contents is replaced by the book's own navigation
sub(r'<section id="s-0-x1">.*?</section>\n', '', flags=re.S)

# --- glossary -------------------------------------------------------------------------------------------
i = S.index('<section id="s-11-3">'); j = S.index('<div data-p="48" class="box note">', i)
rows = re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', S[i:j])
rows = [(re.sub(r'^Term ', '', a), re.sub(r'^Meaning ', '', b)) for a, b in rows]
S = (S[:i] + '<section id="ch-glossary">\n<h3><span class="num">11.3</span>Glossary</h3>\n<dl class="glossary">\n' +
     '\n'.join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in rows) + '\n</dl>\n' + S[j:])
print('glossary terms', len(rows))

for left in ('id="f-p', 'todo-crop', '⟦?⟧', '<pre data-p'):
    if left in S:
        print('  ! still contains', left, S.count(left))
finalize.finalize(S, SLUG)
