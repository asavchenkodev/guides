"""Hand fixes for the Camera pipeline chapter after a page-by-page review against the PDF."""
import sys, re, html
sys.path.insert(0, '/tmp/claude-0/w/fix')
import pymupdf as fitz, finalize

SLUG = 'camera-pipeline'
PDF = '/mnt/project-files/guides/Automotive_Camera_Pipeline_Guide.pdf'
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


# --- formula blocks in monospace on a grey panel came out as images: keep them as text -------------------
def mono_lines(pno, y0, y1):
    out = []
    for b in d[pno - 1].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            sp = l['spans']
            if sp and all('Mono' in s['font'] for s in sp) and y0 <= l['bbox'][1] <= y1:
                out.append((l['bbox'][1], ''.join(s['text'] for s in sp).rstrip()))
    return [t for _, t in sorted(out)]


def code_block(lines):
    return '<pre><code>' + html.escape('\n'.join(lines), quote=False) + '</code></pre>'


for fid, pno, y0, y1 in (('f-p8-1', 8, 320, 360), ('f-p9-2', 9, 265, 290), ('f-p29-4', 29, 270, 305), ('f-p29-5', 29, 590, 640)):
    sub(rf'<figure data-p="\d+" id="{fid}" class="pdf-fig">.*?</figure>', lambda m, a=(pno, y0, y1): code_block(mono_lines(*a)))
sub(r'<figure data-p="\d+" id="f-p18-3" class="pdf-fig">.*?</figure>',
    lambda m: code_block(mono_lines(18, 560, 595)) + '\n' + code_block(mono_lines(18, 615, 660)))

# --- the rule under each chapter intro is a drawn line, not lost content ---------------------------------
n = len(re.findall(r'<figure data-p="\d+" class="todo-crop".*?</figure>\n', S))
S = re.sub(r'<figure data-p="\d+" class="todo-crop".*?</figure>\n', '', S)
print('rules dropped', n)

# --- run-in subheadings set 1 pt above the body (Type3 fonts carry no weight to detect them by) ---------
heads = []
for pno in range(2, d.page_count):
    for b in d[pno].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t and all(abs(s['size'] - 10.6) < 0.05 for s in l['spans'] if s['text'].strip()):
                heads.append((pno + 1, t))
for p, t in heads:
    sub(rf'<p data-p="{p}">(?:<b>)?{re.escape(t)}(?:</b>)?</p>', f'<h4 data-p="{p}">{t}</h4>')
print('subheadings', len(heads))

# --- p35-36: the symptom table lost its header into the first row and its last row into boxes -----------
lit('<table data-p="35">\n<tr><td>You see Green/magenta image, checkerboard colours</td><td>Look at Bayer order',
    '<table data-p="35">\n<tr><th>You see</th><th>Look at</th></tr>\n<tr><td>Green/magenta image, checkerboard colours</td><td>Bayer order')
sub(r'</table>\n<figure data-p="36" id="f-p36-6".*?</figure>\n<p data-p="36">Look at</p>\n'
    r'<div data-p="36" class="box note"><p>(CRC errors only when other cameras run)</p></div>\n'
    r'<div data-p="36" class="box note"><p>(Crosstalk, power-supply noise, spread-spectrum settings, harness routing)</p></div>\n',
    r'<tr><td>\1</td><td>\2</td></tr>\n</table>\n')

# --- ch 14 is the cheat sheet; its glossary (two tables over two pages) becomes a definition list -------
lit('<section class="chapter" id="ch-14">', '<section class="chapter" id="ch-cheat">')
i = S.index('<section id="s-14-x4">'); j = S.index('</section>', i)
rows = re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', S[i:j])
rows = [(re.sub(r'</?b>', '', a), b) for a, b in rows if a not in ('Term',)]
rows = [(re.sub(r'^Term ', '', a), re.sub(r'^Meaning ', '', b)) for a, b in rows]   # header merged into the first row
rows.sort(key=lambda r: r[0].lower())
S = (S[:i] + '<section id="ch-glossary">\n<h3>Glossary</h3>\n<dl class="glossary">\n' +
     '\n'.join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in rows) + '\n</dl>\n' + S[j:])
print('glossary terms', len(rows))

# --- sources: the list lost its bullets and ran into one paragraph -------------------------------------
m = re.search(r'(<h3 data-p="37">Sources and further reading</h3>\n<p data-p="37">Product figures.*?</p>\n)<p data-p="37">(.*?)</p>', S, re.S)
items = re.split(r' (?=(?:Analog Devices|Texas Instruments|TI E2E forum|Qualcomm|Thundercomm|NVIDIA Developer Forums|'
                 r'RidgeRun Developer Wiki|MIPI Alliance|EE Times / Embedded\.com) — )', m.group(2))
S = S[:m.start()] + m.group(1) + '<ul class="refs">' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>' + S[m.end():]
print('sources', len(items))

for left in ('id="f-p', 'todo-crop', '<pre data-p'):
    if left in S:
        print('  ! still contains', left, S.count(left))
finalize.finalize(S, SLUG)
