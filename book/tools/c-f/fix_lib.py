"""Helpers shared by the per-chapter fix scripts."""
import html, json, os, re
from PIL import Image


def sub_block(s, pat, rep, count=1):
    n = len(re.findall(pat, s, flags=re.S))
    if n == 0:
        print('  WARN no match:', pat[:70])
        return s
    return re.sub(pat, rep, s, count=count, flags=re.S)


def img_size(name, chapter_path):
    slug = os.path.basename(chapter_path)[:-5]
    p = os.path.join(os.path.dirname(chapter_path), '..', 'img', slug, name)
    w, h = Image.open(p).size
    dpi = 220 if name.endswith('.jpg') else 170
    return round(w * 96 / dpi), round(h * 96 / dpi)


def drop_empty_cols(s, header_text):
    def fix(m):
        t = m.group(0)
        rows = re.findall(r'<tr>.*?</tr>', t, re.S)
        cells = [re.findall(r'<t[hd]>(.*?)</t[hd]>', r, re.S) for r in rows]
        ncol = max(len(c) for c in cells)
        keep = [i for i in range(ncol) if any(i < len(c) and c[i].strip() for c in cells)]
        for r, c in zip(rows, cells):
            tag = 'th' if '<th>' in r else 'td'
            t = t.replace(r, '<tr>' + ''.join('<%s>%s</%s>' % (tag, c[i], tag) for i in keep if i < len(c)) + '</tr>', 1)
        return t
    return re.sub(r'<table>(?:(?!</table>).)*?%s.*?</table>' % re.escape(header_text), fix, s, count=1, flags=re.S)


def gl_slug(t):
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).lower()
    return 'gl-' + (re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:40] or 'x')


def table_to_glossary(s, sec_id):
    m = re.search(r'<section id="%s">.*?</section>' % sec_id, s, re.S)
    if not m:
        print('  WARN no section', sec_id)
        return s
    sec = m.group(0)
    tm = re.search(r'<table[^>]*>.*?</table>', sec, re.S)
    if not tm:
        return s
    entries = []
    for r in re.findall(r'<tr>(.*?)</tr>', tm.group(0), re.S):
        c = re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S)
        for i in range(0, len(c) - 1, 2):
            term = re.sub(r'</?strong>', '', c[i]).strip()
            if term and term.upper() not in ('TERM', 'ACRONYM', 'ABBREVIATION'):
                entries.append((term, c[i + 1].strip()))
    entries.sort(key=lambda e: html.unescape(e[0]).lower())
    seen, out = set(), ['<dl class="glossary">']
    for t, d in entries:
        i = gl_slug(t)
        while i in seen:
            i += '-2'
        seen.add(i)
        out.append('<dt id="%s">%s</dt><dd>%s</dd>' % (i, t, d))
    out.append('</dl>')
    return s.replace(sec, sec.replace(tm.group(0), '\n'.join(out), 1), 1)


BADGES = ('LAW', 'STD', 'PAS', 'RATING', 'TS', 'TR', 'PROCESS')
BADGE_WORDS = {'STD': 'standard', 'RATING': 'rating', 'LAW': 'regulation', 'PROCESS': 'process', 'PAS': 'publicly available'}


def fact_strips(s):
    """Chapter-opening fact strips (TYPE / EDITION / ... cards with a LAW/STD badge) -> compact rows table."""
    def fix(m):
        cards = re.findall(r'<div class="card"><b>([^<]+)</b>((?:(?!</?div).)*)</div>', m.group(0), re.S)
        rows, badge = [], ''
        for label, body in cards:
            val = ' '.join(re.sub(r'</?(?:strong|p)>', ' ', body).split())
            if not val and label.strip() in BADGES:
                badge = label.strip()
                continue
            tail = re.search(r'\s+((?:%s)(?:\s+(?:%s))*)$' % ('|'.join(BADGES), '|'.join(BADGES)), val)
            if tail:
                val = val[:tail.start()] + ' <span class="tag">%s</span>' % tail.group(1)
            val = re.sub(r'\s+([.,;])', r'\1', val).replace('safety- related', 'safety-related').replace('C- NCAP', 'C-NCAP')
            lab = label.strip()
            if lab.isupper() and not re.match(r'(UN|ISO) ', lab):
                lab = fix_case(lab.capitalize())
            rows.append('<tr><th scope="row">%s</th><td>%s</td></tr>' % (lab, val))
        if badge and rows and BADGE_WORDS.get(badge, '#') not in rows[0].lower():
            rows[0] = rows[0].replace('</td></tr>', ' <span class="tag">%s</span></td></tr>' % badge)
        return '<table class="rows"><tbody>' + ''.join(rows) + '</tbody></table>'
    pat = r'<div class="cards">(?:<div class="card"><b>[A-Z0-9/? ]{2,30}</b>(?:<p>(?:(?!</?p>|</?div).)*</p>)*</div>){3,6}</div>'
    return re.sub(pat, lambda m: fix(m) if m.group(0).count('<strong>') >= 3 else m.group(0), s, flags=re.S)


ACRONYMS = ['NCAP', 'EU', 'UN', 'US', 'ISO', 'SAE', 'AI', 'DMS', 'IQ', 'KPI', 'KPIs', 'ASIL', 'SOTIF', 'ODD', 'DNN', 'CV',
            'OEM', 'OEMs', 'ECU', 'GPU', 'CPU', 'ISP', 'SoC', 'ML', 'ASPICE', 'SOP', 'RFI', 'RFQ', 'HW', 'SW', 'API', 'DDR',
            'GLES', 'EGL', 'KMS', 'DRM', 'NPU', 'DSP', 'QNX', 'AUTOSAR', 'MISRA', 'HIL', 'SIL', 'OTA', 'CSMS', 'SUMS', 'TARA',
            'FMEA', 'FMEDA', 'FTTI', 'HARA', 'IEEE', 'MLE', 'SUP', 'SWE', 'SYS', 'MAN', 'ACQ', 'PA', 'CL', 'NPI', 'PPAP',
            'APQP', 'SOR', 'RFQs', 'NDA', 'BOM', 'LED', 'HDR', 'YUV', 'RGB', 'DMA', 'MMU', 'IOMMU', 'PCIe', 'CSI-2', 'SIMD', 'BP', 'GP', 'CDD', 'BSW', 'MCU', 'CI', 'MR', 'HMI', 'SVS', 'PC', 'IP', 'R&D', 'V-model']
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def fix_case(t):
    """Restore acronyms and month names after sentence-casing an ALL-CAPS title."""
    for w in ACRONYMS + MONTHS:
        t = re.sub(r'(?<![\w-])%s(?![\w])' % re.escape(w.lower()), w, t)
    first = {w.lower(): w for w in ACRONYMS}
    t = re.sub(r'^([A-Za-z][\w-]*)', lambda m: first.get(m.group(1).lower(), m.group(1)), t)
    t = re.sub(r'\blevel (\d)', r'Level \1', t)
    t = re.sub(r'\b(bp|gp)(\d)', lambda m: m.group(1).upper() + m.group(2), t)
    return t


def box_title_case(s):
    return re.sub(r'(<span class="box-title">)([^<]*)(</span>)', lambda m: m.group(1) + fix_case(m.group(2)) + m.group(3), s)


def heading_badges(s):
    pat = r'(<h[34]><span class="num">[^<]*</span>[^<]*?)\s+((?:%s)(?:\s+(?:%s))*)</h' % ('|'.join(BADGES), '|'.join(BADGES))
    return re.sub(pat, r'\1 <span class="tag">\2</span></h', s)


def numbered_paras(s):
    """<p>1. …</p><p>2. …</p> runs -> <ol>."""
    def fix(m):
        items = re.findall(r'<p>(<strong>)?\s*\d{1,2}\.\s+((?:(?!</p>).)*)</p>', m.group(0), re.S)
        items = [(a or '') + b for a, b in items]
        return '<ol>' + ''.join('<li>%s</li>' % i for i in items) + '</ol>'
    P = r'<p>(?:<strong>)?\s*%s\.\s+(?:(?!</p>).)*</p>\s*'
    return re.sub('(?:%s)(?:%s)+' % (P % '1', P % r'\d{1,2}'), fix, s, flags=re.S)


def recrop(s, chapter_path, pdf, page, rect, fid, dpi=170):
    """Re-render figure <fid> from the PDF with a hand-picked rect (points) and fix its width/height."""
    import pymupdf
    from PIL import Image as _I
    slug = os.path.basename(chapter_path)[:-5]
    out = os.path.join(os.path.dirname(chapter_path), '..', 'img', slug, fid + '.png')
    x0, y0, x1, y1 = rect
    pymupdf.open(pdf)[page].get_pixmap(clip=pymupdf.Rect(*rect), dpi=dpi).save(out)
    _I.open(out).convert('RGB').quantize(colors=200, method=_I.Quantize.MEDIANCUT, dither=_I.Dither.NONE).save(out, optimize=True)
    w, h = round((x1 - x0) * 1.333), round((y1 - y0) * 1.333)
    log = os.path.join(os.path.dirname(chapter_path), '..', 'figlog-recrop.json')
    try:
        d = json.load(open(log))
    except Exception:
        d = {}
    d['%s/%s' % (slug, fid)] = {'page': page, 'rect': list(rect)}
    json.dump(d, open(log, 'w'), indent=0)
    return re.sub(r'(%s\.png" )width="\d+" height="\d+"' % re.escape(fid), r'\1width="%d" height="%d"' % (w, h), s)


def qa_pairs(sec_html, q_re=r'<p><strong>(“[^<]*?”)</strong></p>'):
    """Split a section body into (question, answer_html) pairs; a question is a bold paragraph."""
    parts = re.split(q_re, sec_html)
    pairs = []
    for i in range(1, len(parts) - 1, 2):
        ans = parts[i + 1].strip()
        pairs.append((parts[i], ans))
    return parts[0], pairs


def details(q, a, level):
    q = q.strip()
    return '<details><summary>%s<span class="level">%s</span></summary><div class="answer">%s</div></details>' % (q, level, a)


def add_interview(s, groups, intro=None, before=r'<section class="chapter" id="ch-[A-Z]"'):
    """groups: [(h3 title or None, [(q, answer_html, level)])] -> #ch-interview chapter, placed before the appendices."""
    out = ['<section class="chapter interview" id="ch-interview">',
           '<h2><span class="num">Q</span>Self-check questions</h2>']
    if intro:
        out.append('<p>%s</p>' % intro)
    for n, (title, qs) in enumerate(groups, 1):
        if title:
            out.append('<section id="s-q-%d">\n<h3><span class="num">Q.%d</span>%s</h3>' % (n, n, title))
        out += [details(q, a, lv) for q, a, lv in qs]
        if title:
            out.append('</section>')
    out.append('</section>\n')
    block = '\n'.join(out)
    m = re.search(before, s) or re.search(r'<section class="chapter" id="ch-glossary"', s) or re.search(r'</main>', s)
    return s[:m.start()] + block + s[m.start():]


def section(s, sec_id):
    m = re.search(r'<section id="%s">.*?</section>' % re.escape(sec_id), s, re.S)
    return m


def merge_box_continuations(s):
    """A titled box split by a page break continues as an untitled note box: join them."""
    def fix(m):
        a, b = m.group(2), m.group(3)
        if a.endswith('</ul>') and b.startswith('<ul>'):
            body = a[:-5] + b[4:]
        elif a.endswith('</p>') and b.startswith('<p>'):
            body = a + b
        else:
            return m.group(0)
        return m.group(1) + body + '</div>'
    pat = r'(<div class="box \w+"><span class="box-title">[^<]*</span>)((?:(?!<div|</div>).)*)</div>\s*<div class="box note">((?:(?!<div|</div>).)*)</div>'
    prev = None
    while prev != s:
        prev, s = s, re.sub(pat, fix, s, flags=re.S)
    return s


def label_rows(s):
    """<p><strong>BP1</strong></p><p>text</p> runs (base / generic practices) -> table.rows."""
    L = r'<p><strong>((?:BP|GP|PA|RC|SWE|SYS)\s?[\d.]+)</strong></p>\s*<p>((?:(?!</p>).)*)</p>\s*'
    def fix(m):
        rows = re.findall(L, m.group(0), re.S)
        return '<table class="rows"><tbody>' + ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % r for r in rows) + '</tbody></table>\n'
    return re.sub('(?:%s){2,}' % L, fix, s, flags=re.S)


def before_after(s):
    """Weak/Good (Before/After) box pairs -> .ba grid."""
    B = r'<div class="box \w+"><span class="box-title">(%s)</span>((?:(?!<div|</div>).)*)</div>\s*'
    def fix(m):
        def body(t):
            return re.sub(r'<pre><code>\s+', '<pre><code>', t)
        return ('<div class="ba"><div class="before"><div class="lab">%s</div>%s</div>'
                '<div class="after"><div class="lab">%s</div>%s</div></div>\n' % (m.group(1), body(m.group(2)), m.group(3), body(m.group(4))))
    return re.sub(B % 'Weak|Bad|Before|Wrong|Vague' + B % 'Good|Better|After|Right|Precise', fix, s, flags=re.S)


def section_glossaries(s):
    for sid in re.findall(r'<section id="(s-[^"]+)">\s*<h3><span class="num">[^<]*</span>Glossary[^<]*</h3>', s):
        s = table_to_glossary(s, sid)
    return s


def rejoin_split_tables(s):
    """A table continued after a page break whose repeated header row became a headless rows-table."""
    def plain(t):
        return ' '.join(re.sub(r'<[^>]+>', ' ', t).split()).lower()
    pat = r'(<table><thead><tr>((?:(?!</tr>).)*)</tr></thead><tbody>(?:(?!<table).)*?)</tbody></table>\s*<table class="rows"><tbody><tr>(.*?)</tr>(.*?)</tbody></table>'
    def fix(m):
        h1 = [plain(c) for c in re.findall(r'<th>(.*?)</th>', m.group(2), re.S)]
        h2 = [plain(c) for c in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', m.group(3), re.S)]
        if h1 != h2:
            return m.group(0)
        rest = re.sub(r'<th scope="row">(.*?)</th>', r'<td>\1</td>', m.group(4), flags=re.S)
        return m.group(1) + rest + '</tbody></table>'
    return re.sub(pat, fix, s, flags=re.S)


def legend_table(s, ch_id, intro='Each process chapter uses the same building blocks:'):
    """A chapter that demonstrates box types with one-line samples -> compact table."""
    m = re.search(r'(<section class="chapter" id="%s">.*?)((?:<div class="box \w+"><span class="box-title">[^<]*</span><p>[^<]*</p></div>\s*){3,})' % ch_id, s, re.S)
    if not m:
        print('  WARN no legend in', ch_id)
        return s
    rows = re.findall(r'<span class="box-title">([^<]*)</span><p>([^<]*)</p>', m.group(2))
    return s.replace(m.group(0), m.group(1) + ('<p>%s</p>\n' % intro if intro else '') + '<table class="rows"><tbody>'
                     + ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % r for r in rows) + '</tbody></table>\n', 1)


def merge_continuation_rows(s):
    """Rows whose first cell is empty and whose previous row ends mid-sentence are wrapped lines of that row."""
    def fix_table(m):
        t = m.group(0)
        rows = re.findall(r'<tr>(.*?)</tr>', t, re.S)
        cells = [re.findall(r'(<t[hd][^>]*>)(.*?)</t[hd]>', r, re.S) for r in rows]
        out, changed = [], False
        for c in cells:
            def txt(x):
                return re.sub('<[^>]+>', '', x).strip()
            cont = False
            if out and c and len(c) == len(out[-1]) and '<th' not in c[0][0] and '<th' not in out[-1][0][0]:
                filled = [j for j, x in enumerate(c) if txt(x[1])]
                if filled == [0]:
                    cont = bool(re.search(r'[/&,–-]$', txt(out[-1][0][1])) or txt(c[0][1])[:1].islower())
                elif filled and not txt(c[0][1]):
                    cont = all(txt(out[-1][j][1]) for j in filled) and \
                        any(not re.search(r'[.!?)”"]$', txt(out[-1][j][1])) for j in filled)
            if cont:
                out[-1] = [(o[0], (o[1] + ' ' + n[1]).strip()) for o, n in zip(out[-1], c)]
                changed = True
            else:
                out.append(list(c))
        if not changed:
            return t
        body = ''.join('<tr>' + ''.join('%s%s</%s>' % (a, b, a[1:3]) for a, b in c) + '</tr>' for c in out)
        head = re.match(r'<table[^>]*>(?:<thead>.*?</thead>)?<tbody>', t, re.S)
        thead_rows = len(re.findall(r'<tr>', head.group(0)))
        body = ''.join('<tr>' + ''.join('%s%s</%s>' % (a, b, a[1:3]) for a, b in c) + '</tr>' for c in out[thead_rows:])
        return head.group(0) + body + '</tbody></table>'
    return re.sub(r'<table[^>]*>.*?</table>', fix_table, s, flags=re.S)


def pdf_table_by_gaps(pdf, page, y0, y1, xcuts, gap=6.0):
    """Re-read a table without row rules from the PDF: words are split into columns at xcuts,
    and a new row starts where all columns show a vertical gap larger than `gap` points."""
    import pymupdf
    p = pymupdf.open(pdf)[page]
    ws = [w for w in p.get_text('words') if y0 <= w[1] and w[3] <= y1]
    lines = sorted({round(w[1], 0) for w in ws})
    # group word tops into text lines
    tl = []
    for y in lines:
        if tl and y - tl[-1][-1] < 3:
            tl[-1].append(y)
        else:
            tl.append([y])
    tops = [l[0] for l in tl]
    bots = [max(w[3] for w in ws if l[0] - 1 <= w[1] <= l[-1] + 1) for l in tl]
    starts = [0] + [i for i in range(1, len(tops)) if tops[i] - bots[i - 1] > gap]
    rows = []
    for a, b in zip(starts, starts[1:] + [len(tops)]):
        ya, yb = tops[a] - 1, bots[b - 1] + 1
        cells = []
        for c in range(len(xcuts) + 1):
            xa = xcuts[c - 1] if c else -1
            xb = xcuts[c] if c < len(xcuts) else 1e9
            cw = sorted([w for w in ws if ya <= w[1] <= yb and xa <= w[0] < xb], key=lambda w: (round(w[1] / 3), w[0]))
            cells.append(' '.join(w[4] for w in cw))
        rows.append(cells)
    return rows


_CONV = {}


def pdf_html(key, page, rect, cfg_path=None):
    """Re-read a rectangle of the PDF as HTML paragraphs / bullet lists (inline bold, code, italics kept).
    Used where a side-by-side text + figure layout was misread as a card grid."""
    import json as _j, sys as _s
    here = os.path.dirname(os.path.abspath(__file__))
    _s.path.insert(0, here)
    import pdf2html
    if key not in _CONV:
        cfg = _j.load(open(cfg_path or os.path.join(here, 'cfg.json')))[key]
        _CONV[key] = pdf2html.Converter(cfg, key, '/tmp/claude-0/work/shots/conv_tmp')
    conv = _CONV[key]
    pg = conv.doc[page]
    lines = []
    for l in conv.page_lines(pg):
        sp = [x for x in l.spans if rect[0] - 1 <= (x.bbox[0] + x.bbox[2]) / 2 <= rect[2] + 1 and rect[1] - 1 <= (x.bbox[1] + x.bbox[3]) / 2 <= rect[3] + 1]
        if sp:
            bb = (min(x.bbox[0] for x in sp), min(x.bbox[1] for x in sp), max(x.bbox[2] for x in sp), max(x.bbox[3] for x in sp))
            lines.append(pdf2html.Line(sp, bb, l.block))
    lines.sort(key=lambda l: (round(l.bbox[1]), l.bbox[0]))
    # merge fragments of the same text line
    merged = []
    for l in lines:
        if merged and abs(l.bbox[1] - merged[-1].bbox[1]) < 2:
            m = merged[-1]
            merged[-1] = pdf2html.Line(m.spans + l.spans, (m.bbox[0], min(m.bbox[1], l.bbox[1]), max(m.bbox[2], l.bbox[2]), max(m.bbox[3], l.bbox[3])), m.block)
        else:
            merged.append(l)
    lines = merged
    dots = [d['rect'] for d in pg.get_drawings() if d.get('fill') and d['rect'].width < 5 and d['rect'].height < 5
            and rect[0] - 12 <= d['rect'].x0 <= rect[2] and rect[1] <= d['rect'].y0 <= rect[3]]
    groups = []
    for l in lines:
        txt = ''.join(sp.text for sp in l.spans).strip()
        bullet = (txt[:1] in '•▪–' and len(txt) > 2) or any(l.bbox[1] - 1 <= (d.y0 + d.y1) / 2 <= l.bbox[3] + 1 and d.x1 <= l.bbox[0] + 1 for d in dots)
        num = re.match(r'^\d{1,2}\.\s', txt)
        lh = l.bbox[3] - l.bbox[1]
        if not groups or bullet or num or l.bbox[1] - groups[-1]['bot'] > 0.45 * lh:
            groups.append({'lines': [], 'kind': 'li' if bullet else ('oli' if num else 'p'), 'bot': 0})
        groups[-1]['lines'].append(l)
        groups[-1]['bot'] = l.bbox[3]
    out, cur = [], None
    for g in groups:
        h = conv.inline_lines(g['lines'])
        h = re.sub(r'^\s*(?:•|▪|–)\s*', '', h)
        if g['kind'] == 'oli':
            h = re.sub(r'^(<strong>)?\s*\d{1,2}\.\s*', r'\1', h)
        tag = {'li': 'ul', 'oli': 'ol'}.get(g['kind'])
        if tag:
            if cur != tag:
                if cur:
                    out.append('</%s>' % cur)
                out.append('<%s>' % tag)
                cur = tag
            out.append('<li>%s</li>' % h)
        else:
            if cur:
                out.append('</%s>' % cur)
                cur = None
            out.append('<p>%s</p>' % h)
    if cur:
        out.append('</%s>' % cur)
    return '\n'.join(out)


def set_caption(s, fid, rest, drop_after=()):
    """Replace the text after the bold title in figure <fid>'s caption; drop stray caption-overflow
    paragraphs that follow the figure (given by their opening words)."""
    s = sub_block(s, r'(<figure id="%s".*?<figcaption><b>[^<]*</b> <strong>[^<]*</strong>)(.*?)(</figcaption></figure>)' % re.escape(fid),
                  lambda m: m.group(1) + rest + m.group(3))
    for start in drop_after:
        s = sub_block(s, r'(<figure id="%s".*?</figure>\s*)<p>%s(?:(?!</p>).)*</p>\s*' % (re.escape(fid), re.escape(start)),
                      lambda m: m.group(1))
    return s
