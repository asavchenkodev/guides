"""Helpers for hand fixes of converted chapters: column-aware text extraction, crops, anchored replacement."""
import html, re
import pymupdf as fitz

def spans_html(spans):
    out = []
    for s in spans:
        t = html.escape(s['text'], quote=False)
        f = s['font']
        if not t.strip():
            out.append(t); continue
        if 'Bold' in f or 'Semi' in f:
            t = f'<b>{t}</b>'
        elif 'Italic' in f or 'Oblique' in f:
            t = f'<i>{t}</i>'
        out.append(t)
    h = ''.join(out)
    return re.sub(r'</b>(\s*)<b>', r'\1', re.sub(r'</i>(\s*)<i>', r'\1', h))

def lines(doc, pno, rect):
    """Lines (y0, x0, html, bold_only, size) inside rect on 1-based page pno."""
    p = doc[pno - 1]
    R = fitz.Rect(rect)
    res = []
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            bb = fitz.Rect(l['bbox'])
            if not R.contains(fitz.Point((bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2)):
                continue
            sp = [s for s in l['spans'] if s['text']]
            if not sp: continue
            txt = ''.join(s['text'] for s in sp).strip()
            if not txt: continue
            bold = all(('Bold' in s['font'] or 'Semi' in s['font']) for s in sp if s['text'].strip())
            res.append(dict(y0=bb.y0, y1=bb.y1, x0=bb.x0, h=spans_html(sp).strip(), t=txt, bold=bold,
                            size=max(s['size'] for s in sp), color=sp[0]['color']))
    res.sort(key=lambda L: (round(L['y0'], 0), L['x0']))
    return res

def join(ls):
    s = ''
    for L in ls:
        h = L['h']
        if re.search(r'[A-Za-z][-\u2010\u00ad]$', s) and re.match(r'[a-z]', L['t']):
            s = s[:-1] + h
        else:
            s = (s + ' ' + h) if s else h
    return re.sub(r'</b>(\s*)<b>', r'\1', s)

def paras(ls, gap=1.5):
    """Group lines into paragraphs by vertical gap (in units of line height)."""
    out, cur = [], []
    for L in ls:
        if cur and L['y0'] - cur[-1]['y0'] > gap * (cur[-1]['y1'] - cur[-1]['y0']) + 2:
            out.append(cur); cur = []
        cur.append(L)
    if cur: out.append(cur)
    return out

def crop(doc, pno, rect, path, dpi=200):
    p = doc[pno - 1]
    pix = p.get_pixmap(clip=fitz.Rect(rect), dpi=dpi)
    from PIL import Image
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    im.quantize(colors=256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)
    return im.size

def replace_between(src, start, end, new, include_end=True):
    i = src.index(start)
    j = src.index(end, i)
    if include_end:
        j += len(end)
    return src[:i] + new + src[j:]

# ---- HTML-born layouts (cards with coloured pills) -------------------------------------------
PILL_COLORS = {  # fill colour of a pill -> class (Mathematics guide legend)
    (0.16, 0.47, 0.84): 'la', (0.38, 0.31, 0.84): 'geo', (0.35, 0.39, 0.46): 'calc', (0.07, 0.5, 0.35): 'prob',
    (0.92, 0.41, 0.2): 'opt', (0.69, 0.47, 0.0): 'sig', (0.89, 0.29, 0.28): 'num'}

def _pill_class(fill):
    if not fill:
        return ''
    best = min(PILL_COLORS, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, fill)))
    return PILL_COLORS[best] if sum((a - b) ** 2 for a, b in zip(best, fill)) < 0.02 else ''

def pills_in(doc, pno, rect):
    p = doc[pno - 1]
    R = fitz.Rect(rect)
    out = []
    for d in p.get_drawings():
        r = d['rect']
        f = d.get('fill')
        if f and R.contains(r) and 7 < r.height < 22 and r.width < 0.9 * R.width and min(f) < 0.8:
            out.append((r, _pill_class(f)))
    return sorted(out, key=lambda x: (x[0].y0, x[0].x0))

def card_html(doc, pno, rect, title_min=7.9):
    ls = lines(doc, pno, rect)
    pills = pills_in(doc, pno, rect)
    used = set()
    ph = []
    for r, cls in pills:
        t = ' '.join(L['t'] for i, L in enumerate(ls) if r.contains(fitz.Point(L['x0'] + 2, (L['y0'] + L['y1']) / 2)) and not used.add(i))
        if t:
            ph.append(f'<span class="pill {cls}">{html.escape(t)}</span>')
    rest = [L for i, L in enumerate(ls) if i not in used]
    num = [L for L in rest if re.fullmatch(r'\d{1,2}', L['t'])]
    rest = [L for L in rest if L not in num]
    title = [L for L in rest if L['bold'] and L['size'] >= title_min]
    body = [L for L in rest if L not in title]
    h = ''
    if num:
        h += f'<span class="n">{num[0]["t"]}</span>'
    if title:
        h += f'<b>{re.sub(r"</?b>", "", join(title))}</b>'
    if body:
        h += f'<p>{join(body)}</p>'
    if ph:
        h += '<div class="pills">' + ''.join(ph) + '</div>'
    return f'<div class="card">{h}</div>'

def card_rects(doc, pno, area, min_w=40, min_h=40):
    p = doc[pno - 1]
    A = fitz.Rect(area)
    rs = []
    for d in p.get_drawings():
        r = d['rect']
        if d.get('fill') and A.contains(r) and r.width >= min_w and r.height >= min_h and not any(abs(r.x0 - q.x0) < 2 and abs(r.y0 - q.y0) < 2 for q in rs):
            rs.append(r)
    return sorted(rs, key=lambda r: (round(r.y0 / 10), r.x0))

def cards(doc, pno, area, cls='cards', **kw):
    return f'<div class="{cls}">' + ''.join(card_html(doc, pno, r) for r in card_rects(doc, pno, area, **kw)) + '</div>'
