#!/usr/bin/env python3
"""Draft an HTML book chapter from one of the guide PDFs.

    python3 pdf2chapter.py SRC.pdf --slug camera-geometry --out book/ch/camera-geometry.html \
        --skip 1-2 --title "Camera geometry" --kicker "Computer vision"

What it does, page by page:
  * drops running headers/footers (text repeated in the top/bottom band of many pages);
  * finds figures by their "Figure N.M" captions and crops each one to a PNG (book/img/<slug>/);
  * finds tables (PyMuPDF find_tables) and rebuilds them from the text inside each cell;
  * turns filled/left-bar rectangles that hold body text into callout boxes (label -> box type);
  * monospace runs -> <pre>/<code>, bold/italic runs -> <b>/<i>;
  * headings by size + numbering ("3", "3.2", "CHAPTER 03") -> section.chapter#ch-N / section#s-N-M / h4;
  * paragraphs and bullet lists from line spacing and indentation, joined across page breaks.
Glyphs the PDF stores without text (KaTeX in Chrome/pypdf PDFs) show up as a gap; the gap is marked
with ⟦?⟧ and an empty vertical gap with ink is cropped as <figure class="todo-crop">, so a person
(or Claude) can rewrite that math by hand. The output is a draft: always review it against the PDF.
"""
import argparse, collections, html, os, re, statistics, sys
import pymupdf as fitz

MONO = re.compile(r'mono|courier|consol|menlo|code', re.I)
BOLD = re.compile(r'bold|semi|black|heavy|demi', re.I)
ITAL = re.compile(r'italic|oblique', re.I)
MATHF = re.compile(r'katex|cmmi|cmsy|cmex|math', re.I)
CAPTION = re.compile(r'^\s*(Figure|Fig\.)\s*([A-Z]?\d+(?:[.\-]\d+)*[a-z]?)\s*[.:—–-]?\s*', re.I)
TCAPTION = re.compile(r'^\s*Table\s*([A-Z]?\d+(?:\.\d+)*)\s*[.:—–-]?\s*', re.I)
BULLET = re.compile(r'^\s*([•●▪◦·∙‣■□–]|-(?=\s))\s*')
KICKER = re.compile(r'^\s*C\s*H\s*A\s*P\s*T\s*E\s*R\s*([0-9 ]+)\s*$', re.I)
GAP = '⟦?⟧'

BOX_KINDS = [
    ('why', r'WHY'),
    ('pitfall', r'PITFALL|WATCH OUT|MISTAKE|TRAP|CAUTION|WARNING|GOTCHA|DON.T'),
    ('talk', r'TALK|PHRASE|CUSTOMER|SAY IT|INTERVIEW'),
    ('numbers', r'NUMBER|RULE OF THUMB|BUDGET|FIGURES'),
    ('detail', r'DETAIL|INTERESTING|DID YOU KNOW|DEEP DIVE|ASIDE|HISTORY'),
    ('practice', r'VEHICLE|IN THE CAR|PRACTICE|ENGINEERING|FIELD|EXAMPLE|PROJECT|DEBUG|TIP'),
]


def esc(s):
    return html.escape(s, quote=False)


def parse_pages(spec, n):
    out = set()
    for part in (spec or '').split(','):
        part = part.strip()
        if not part:
            continue
        a, _, b = part.partition('-')
        a = int(a)
        b = int(b) if b else a
        out.update(range(a - 1, min(b, n)))
    return out


def rgb(c):
    if c is None:
        return None
    if isinstance(c, int):
        return ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255
    return tuple(c[:3])


def whiteish(c, lim=0.965):
    c = rgb(c)
    return c is None or min(c) >= lim


class Line:
    __slots__ = ('page', 'x0', 'y0', 'x1', 'y1', 'size', 'color', 'font', 'runs', 'text', 'used', 'bold', 'mono')

    def __init__(self, page, bbox, runs, size, color, font):
        self.page = page
        self.x0, self.y0, self.x1, self.y1 = bbox
        self.runs = runs  # list of [role, text]
        self.size, self.color, self.font = size, color, font
        self.text = ''.join(t for _, t in runs)
        self.used = False
        roles = [r for r, t in runs if t.strip()]
        self.bold = bool(roles) and all(r and 'b' in r for r in roles)
        self.mono = bool(roles) and all(r == 'code' for r in roles)

    @property
    def cy(self):
        return (self.y0 + self.y1) / 2

    @property
    def w(self):
        return self.x1 - self.x0


class Conv:
    def __init__(self, a):
        self.a = a
        self.doc = fitz.open(a.pdf)
        self.skip = parse_pages(a.skip, len(self.doc))
        self.pages = [i for i in range(len(self.doc)) if i not in self.skip]
        if a.pages:
            keep = parse_pages(a.pages, len(self.doc))
            self.pages = [i for i in self.pages if i in keep]
        self.imgdir = a.img
        os.makedirs(self.imgdir, exist_ok=True)
        self.figcount = collections.Counter()
        self.notes = []

    # ---------------------------------------------------------------- fonts
    def font_roles(self):
        """Regular vs emphasis for Type3 fonts (no names): per size, fonts carrying most of the text are regular."""
        per = collections.defaultdict(collections.Counter)
        for pno in self.pages:
            for b in self.doc[pno].get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    for s in l['spans']:
                        per[round(s['size'], 1)][s['font']] += len(s['text'].strip())
        self.regular = {}
        for size, cnt in per.items():
            tot = sum(cnt.values()) or 1
            self.regular[size] = {f for f, c in cnt.items() if c / tot >= 0.07}

    def role(self, span):
        f = span['font']
        if MONO.search(f):
            return 'code'
        if f.startswith('Type3'):
            reg = self.regular.get(round(span['size'], 1), set())
            return None if f in reg else 'rare'
        r = ''
        if BOLD.search(f) or span['flags'] & 16:
            r += 'b'
        if ITAL.search(f) or span['flags'] & 2:
            r += 'i'
        if MATHF.search(f) and 'Italic' in f:
            r = 'i'
        return r or None

    # ---------------------------------------------------------------- lines
    def page_lines(self, pno):
        page = self.doc[pno]
        lines = []
        for b in page.get_text('rawdict')['blocks']:
            for l in b.get('lines', []):
                if abs(l['dir'][0] - 1) > 0.01:
                    continue  # rotated text belongs to figures
                chars, prev, sizes, cbox = [], None, collections.Counter(), []  # [role, text], boxes
                for s in l['spans']:
                    role = self.role(s)
                    t3 = s['font'].startswith('Type3')
                    for ch in s['chars']:
                        c = ch['c']
                        x0, x1 = ch['bbox'][0], ch['bbox'][2]
                        if prev is not None:
                            gap = x0 - prev[1]
                            if c != ' ' and prev[0] != ' ':
                                if t3 and gap > 0.5 * s['size']:
                                    chars.append([None, ' ' + GAP + ' ']); cbox.append(None)
                                elif gap > 0.13 * s['size']:
                                    chars.append([None, ' ']); cbox.append(None)
                            elif t3 and gap > 0.45 * s['size'] and (c == ' ' or prev[0] == ' '):
                                chars.append([None, GAP + ' ' if prev[0] == ' ' else ' ' + GAP]); cbox.append(None)
                        chars.append([('t3' + (role or '')) if t3 else role, c]); cbox.append(ch['bbox'])
                        sizes[(round(s['size'], 1), s['color'], s['font'])] += 1
                        prev = (c, x1)
                # Type3 fonts carry no weight information: measure ink per word on a rendered copy instead
                if any(r and r.startswith('t3') for r, _ in chars):
                    self.t3_bold(page, chars, cbox)
                for ch in chars:
                    if ch[0] and ch[0].startswith('t3'):
                        ch[0] = ch[0][2:] or None
                        if ch[0] == 'rare':
                            ch[0] = None
                runs = []
                for role, c in chars:
                    self._add(runs, role, c)
                if not ''.join(t for _, t in runs).strip():
                    continue
                (size, color, font), _ = sizes.most_common(1)[0]
                lines.append(Line(pno, l['bbox'], runs, size, color, font))
        # merge fragments that sit on the same baseline (bullets drawn separately, per-word ReportLab output)
        lines.sort(key=lambda L: (round(L.cy), L.x0))
        merged = []
        for L in lines:
            m = merged[-1] if merged else None
            if m and abs(m.cy - L.cy) < 0.35 * max(m.size, L.size) and 0 <= L.x0 - m.x1 < 2.5 * L.size \
                    and abs(m.size - L.size) < 2.5:
                sep = '' if m.text.endswith(' ') or L.text.startswith(' ') else ' '
                runs = m.runs + ([[None, sep]] if sep else []) + L.runs
                big = m if len(m.text) >= len(L.text) or BULLET.match(m.text) else L
                nl = Line(m.page, (m.x0, min(m.y0, L.y0), L.x1, max(m.y1, L.y1)), runs, big.size, big.color, big.font)
                merged[-1] = nl
            else:
                merged.append(L)
        merged.sort(key=lambda L: (L.y0, L.x0))
        return merged

    def t3_bold(self, page, chars, cbox):
        boxes = [b for b in cbox if b]
        if not boxes:
            return
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
        zoom = 4
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=fitz.Rect(x0, y0, x1, y1), colorspace=fitz.csGRAY, alpha=False)
        W, Hh, buf = pix.width, pix.height, pix.samples
        words, cur = [], []
        for i, (ch, b) in enumerate(zip(chars, cbox)):
            if b is None or ch[1].isspace() or not ch[1].strip():
                if cur:
                    words.append(cur)
                cur = []
                continue
            cur.append(i)
        if cur:
            words.append(cur)
        dens = []
        for w in words:
            bx0 = min(cbox[i][0] for i in w); bx1 = max(cbox[i][2] for i in w)
            px0 = max(0, int((bx0 - x0) * zoom)); px1 = min(W, int((bx1 - x0) * zoom))
            if px1 - px0 < 3:
                dens.append(None)
                continue
            ink = tot = 0
            for yy in range(Hh):
                row = buf[yy * W + px0: yy * W + px1]
                ink += sum(255 - v for v in row)
                tot += len(row)
            letters = sum(chars[i][1].isalnum() for i in w)
            dens.append(ink / max(tot, 1) if letters >= 3 else None)
        vals = sorted(d for d in dens if d is not None)
        if len(vals) < 2:
            return
        med = vals[len(vals) // 2]
        for w, d in zip(words, dens):
            bold = d is not None and d > med * 1.38
            for i in w:
                r = chars[i][0] or ''
                if r.startswith('t3'):
                    r = r[2:]
                    if r == 'rare':
                        r = ''
                    chars[i][0] = 't3' + ('b' if bold and 'b' not in r else '') + r

    @staticmethod
    def _add(runs, role, t):
        if runs and runs[-1][0] == role:
            runs[-1][1] += t
        else:
            runs.append([role, t])

    # ---------------------------------------------------------------- global stats
    def analyse(self):
        self.font_roles()
        self.lines = {p: self.page_lines(p) for p in self.pages}
        H = self.doc[self.pages[0]].rect.height
        self.H = H
        band = collections.Counter()
        for p, ls in self.lines.items():
            seen = set()
            for L in ls:
                if L.y0 < 0.075 * H or L.y1 > 0.935 * H:
                    k = re.sub(r'\d+', '#', L.text.strip().lower())
                    if k not in seen:
                        band[k] += 1
                        seen.add(k)
        need = max(3, 0.2 * len(self.pages))
        szg = collections.Counter()
        for ls in self.lines.values():
            for L in ls:
                szg[L.size] += len(L.text)
        self.body_guess = szg.most_common(1)[0][0]
        for p, ls in self.lines.items():
            keep = []
            for L in ls:
                if (L.y0 < 0.075 * H or L.y1 > 0.935 * H) and not KICKER.match(L.text):
                    k = re.sub(r'\d+', '#', L.text.strip().lower())
                    if band[k] >= need or re.fullmatch(r'#|page #|# / #|#\s*of\s*#', k):
                        continue
                    if band[k] >= 2 and L.size < self.body_guess - 0.4:
                        continue
                keep.append(L)
            self.lines[p] = keep
        sz = collections.Counter()
        for ls in self.lines.values():
            for L in ls:
                sz[L.size] += len(L.text)
        self.body = sz.most_common(1)[0][0]
        body_lines = [L for ls in self.lines.values() for L in ls if abs(L.size - self.body) < 0.3]
        self.body_color = collections.Counter(L.color for L in body_lines).most_common(1)[0][0]
        self.L = collections.Counter(round(L.x0) for L in body_lines).most_common(1)[0][0]
        xs = sorted(L.x1 for L in body_lines)
        self.R = xs[int(len(xs) * 0.97)]
        self.colw = self.R - self.L
        pitches = []
        for ls in self.lines.values():
            prev = None
            for L in ls:
                if abs(L.size - self.body) < 0.3 and abs(L.x0 - self.L) < 3:
                    if prev is not None and 0 < L.y0 - prev.y0 < 2.2 * self.body:
                        pitches.append(L.y0 - prev.y0)
                    prev = L
        self.pitch = statistics.median(pitches) if pitches else self.body * 1.45
        print(f'body {self.body}pt, margins {self.L:.0f}-{self.R:.0f}, line pitch {self.pitch:.1f}', file=sys.stderr)

    def flowlike(self, L):
        return (L.size >= self.body - 0.7 and L.x0 <= self.L + 32 and L.w >= 0.28 * self.colw) or \
               (L.size >= self.body + 1 and L.x0 <= self.L + 6)

    # ---------------------------------------------------------------- page objects
    def crop(self, pno, rect, name, dpi=None):
        dpi = dpi or self.a.dpi
        page = self.doc[pno]
        rect = rect & page.rect
        pix = page.get_pixmap(dpi=dpi, clip=rect, alpha=False)
        path = os.path.join(self.imgdir, name + '.png')
        pix.save(path)
        try:
            from PIL import Image
            im = Image.open(path)
            q = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            q.save(path, optimize=True)
            if os.path.getsize(path) > 220_000:
                os.remove(path)
                im.convert('RGB').save(os.path.join(self.imgdir, name + '.jpg'), quality=84, optimize=True)
                return name + '.jpg', round(rect.width * 1.333), round(rect.height * 1.333)
        except Exception as e:
            print('image', name, e, file=sys.stderr)
        return name + '.png', round(rect.width * 1.333), round(rect.height * 1.333)

    def ink(self, pno, rect):
        page = self.doc[pno]
        rect = rect & page.rect
        if rect.is_empty or rect.height < 4:
            return False
        pix = page.get_pixmap(dpi=30, clip=rect, alpha=False, colorspace=fitz.csGRAY)
        return any(v < 200 for v in pix.samples)

    def objects(self, pno):
        page = self.doc[pno]
        lines = self.lines[pno]
        W, H = page.rect.width, page.rect.height
        draws = [d for d in page.get_drawings() if not (d['rect'].width > 0.9 * W and d['rect'].height > 0.9 * H)]
        images = [fitz.Rect(i['bbox']) for i in page.get_image_info() if fitz.Rect(i['bbox']).width > 8]
        objs = []
        taken = []  # rects already claimed

        def inside(L, r, tol=2):
            return r.x0 - tol <= L.x0 and L.x1 <= r.x1 + tol and r.y0 - tol <= L.cy <= r.y1 + tol

        # caption blocks
        caps = []
        for i, L in enumerate(lines):
            m = CAPTION.match(L.text)
            kind = 'fig'
            if not m:
                m = TCAPTION.match(L.text)
                kind = 'tab'
            if not m or L.size > self.body + 0.6 or L.used:
                continue
            block = [L]
            for M in lines[i + 1:]:
                last = block[-1]
                if abs(M.size - L.size) < 0.4 and 0 <= M.y0 - last.y1 < 0.9 * L.size and M.x0 >= L.x0 - 30 \
                        and not CAPTION.match(M.text):
                    block.append(M)
                elif M.y0 > last.y1 + 2:
                    break
            caps.append((kind, m, block))
        barriers = []
        for L in lines:
            if self.flowlike(L) and not any(L in b for _, _, b in caps):
                barriers.append(L.y1)
        for _, _, b in caps:
            barriers.append(b[-1].y1)
        # boxes (filled panels and left bars) are barriers too
        boxes = self.find_boxes(page, draws, lines)
        for r in boxes:
            barriers.append(r.y1)

        top_margin = min([L.y0 for L in lines] + [0.07 * H])
        for kind, m, block in caps:
            cap = block[0]
            num = m.group(2) if kind == 'fig' else m.group(1)
            if kind == 'fig':
                top = max([b for b in barriers if b <= cap.y0 + 1 and b not in (cap.y1,)] + [top_margin - 2])
                band = fitz.Rect(self.L - 40, top + 0.5, self.R + 40, cap.y0 - 0.5)
                parts = [d['rect'] for d in draws if d['rect'].intersects(band) and d['rect'].height < band.height + 8]
                parts += [r for r in images if r.intersects(band)]
                parts += [fitz.Rect(L.x0, L.y0, L.x1, L.y1) for L in lines
                          if band.contains(fitz.Point(L.x0 + 1, L.cy)) and L not in block]
                if not parts:
                    continue
                u = fitz.Rect(parts[0])
                for r in parts[1:]:
                    u |= r
                u &= band
                if u.height < 10:
                    continue
                u = fitz.Rect(u.x0 - 4, u.y0 - 4, u.x1 + 4, u.y1 + 3)
                for L in lines:
                    if u.contains(fitz.Point((L.x0 + L.x1) / 2, L.cy)) and L not in block:
                        L.used = True
                for L in block:
                    L.used = True
                taken.append(u)
                objs.append(dict(t='figure', y=u.y0, rect=u, num=num, cap=block, page=pno))
            else:
                for L in block:
                    L.used = True
                objs.append(dict(t='tcap', y=cap.y0, num=num, cap=block, page=pno))

        # tables
        try:
            tabs = page.find_tables().tables
        except Exception:
            tabs = []
        for t in tabs:
            r = fitz.Rect(t.bbox)
            if t.col_count < 2 or any(r.intersects(x) and (r & x).get_area() > 0.3 * r.get_area() for x in taken):
                continue
            # header bars drawn as a separate filled rect just above the detected grid
            for d in draws:
                dr = d['rect']
                if d.get('fill') is not None and abs(dr.y1 - r.y0) < 4 and abs(dr.width - r.width) < 0.1 * r.width:
                    r |= dr
            tl = [L for L in lines if inside(L, r, 1.5) and not L.used]
            if len(tl) < 3:
                continue
            xs = sorted({round(c[0]) for c in t.cells if c})
            cols = []
            for x in xs:
                if not cols or x - cols[-1] > 12:
                    cols.append(x)
            if len(cols) < 2:
                continue
            seps = sorted({round(d['rect'].y0) for d in draws if r.contains(d['rect']) and d['rect'].height < 2.5
                           and d['rect'].width > 0.3 * r.width} |
                          {round(y) for d in draws if d.get('fill') is not None and r.contains(d['rect'])
                           and d['rect'].width > 0.3 * r.width and d['rect'].height > 6 for y in (d['rect'].y0, d['rect'].y1)})
            tl.sort(key=lambda L: (L.y0, L.x0))
            rows, cur, cur_y1 = [], None, None
            def colof(L):
                k = 0
                for i, x in enumerate(cols):
                    if L.x0 >= x - 3:
                        k = i
                return k
            for L in tl:
                c = colof(L)
                newrow = cur is None
                if not newrow:
                    if len(seps) >= 2:
                        newrow = any(cur_y1 - 1 <= y <= L.y0 + 1 for y in seps)
                    else:
                        newrow = (c == 0 and cur[0]) or L.y0 - cur_y1 > 0.6 * L.size
                if newrow:
                    cur = [[] for _ in cols]
                    rows.append(cur)
                    cur_y1 = L.y1
                cur[c].append(L)
                cur_y1 = max(cur_y1, L.y1)
                L.used = True
            for L in lines:
                if inside(L, r, 1):
                    L.used = True
            taken.append(r)
            objs.append(dict(t='table', y=r.y0, rect=r, rows=rows, page=pno))

        # boxes
        for r in boxes:
            if any(r.intersects(x) and (r & x).get_area() > 0.5 * r.get_area() for x in taken):
                continue
            inner = [L for L in lines if inside(L, r) and not L.used]
            if not inner:
                continue
            for L in inner:
                L.used = True
            taken.append(r)
            objs.append(dict(t='box', y=r.y0, rect=r, lines=inner, page=pno))

        # uncaptioned drawings (diagrams without caption, display equations drawn as paths)
        free = [d['rect'] for d in draws
                if not any(x.contains(d['rect']) or (x & d['rect']).get_area() > 0.6 * max(d['rect'].get_area(), 1) for x in taken)
                and not (d['rect'].height < 2.5 and d['rect'].width > 0.5 * self.colw)  # rules
                and not (d['rect'].width < 7 and d['rect'].height > 8)]  # bars
        free += [r for r in images if not any(x.intersects(r) for x in taken)]
        clusters = []
        for r in sorted(free, key=lambda r: r.y0):
            r = fitz.Rect(r)
            for c in clusters:
                if (c + (-6, -6, 6, 6)).intersects(r):
                    c |= r
                    break
            else:
                clusters.append(r)
        changed = True
        while changed:
            changed = False
            for i in range(len(clusters)):
                for j in range(i + 1, len(clusters)):
                    if (clusters[i] + (-6, -6, 6, 6)).intersects(clusters[j]):
                        clusters[i] |= clusters[j]
                        del clusters[j]
                        changed = True
                        break
                if changed:
                    break
        for c in clusters:
            if c.width * c.height < 1800 or c.height < 12:
                continue
            lab = [L for L in lines if not L.used and c.contains(fitz.Point((L.x0 + L.x1) / 2, L.cy))]
            if any(self.flowlike(L) and L.size >= self.body - 0.3 and L.w > 0.6 * self.colw for L in lab):
                continue  # a panel around body text that was not recognised as a box: keep the text
            for L in lab:
                L.used = True
            u = c + (-4, -4, 4, 4)
            taken.append(u)
            objs.append(dict(t='figure', y=u.y0, rect=u, num=None, cap=[], page=pno))

        # remaining text lines
        for L in lines:
            if not L.used:
                objs.append(dict(t='line', y=L.y0, line=L, page=pno))
        objs.sort(key=lambda o: (o['y'], o.get('line').x0 if o['t'] == 'line' else 0))

        # vertical gaps with ink between flow lines: content the text layer lost (math drawn as Type3 glyphs)
        out, prev_y = [], top_margin
        for o in objs:
            y0 = o['rect'].y0 if 'rect' in o else (o['line'].y0 if o['t'] == 'line' else o['y'])
            if y0 - prev_y > 1.6 * self.pitch:
                g = fitz.Rect(self.L - 10, prev_y + 1, self.R + 10, y0 - 1)
                if self.ink(pno, g):
                    out.append(dict(t='todo', y=g.y0, rect=g, page=pno))
            out.append(o)
            if o['t'] == 'line':
                prev_y = max(prev_y, o['line'].y1)
            elif 'rect' in o:
                prev_y = max(prev_y, o['rect'].y1, o['cap'][-1].y1 if o.get('cap') else 0)
            else:
                prev_y = max(prev_y, o['cap'][-1].y1)
        return out

    def find_boxes(self, page, draws, lines):
        cands = []
        for d in draws:
            r = d['rect']
            filled = d.get('fill') is not None and not whiteish(d['fill'])
            if filled and r.width >= 0.3 * self.colw and r.height >= 12:
                cands.append(fitz.Rect(r))
            elif d.get('fill') is not None and r.width <= 6.5 and r.height >= 12 and abs(r.x0 - self.L) < 20:
                cands.append(fitz.Rect(r.x0, r.y0, self.R + 8, r.y1))
            elif d.get('color') is not None and d.get('fill') is None and d['items'] and d['items'][0][0] == 're' \
                    and r.width >= 0.5 * self.colw and r.height >= 14:
                cands.append(fitz.Rect(r))  # outlined box
        cands.sort(key=lambda r: (r.y0, r.x0))
        out = []
        for r in cands:
            for o in out:
                if o.intersects(r) and (o & r).get_area() > 0.3 * min(o.get_area(), r.get_area()):
                    o |= r
                    break
            else:
                out.append(r)
        res = []
        for r in out:
            inner = [L for L in lines if r.x0 - 2 <= L.x0 and L.x1 <= r.x1 + 2 and r.y0 - 2 <= L.cy <= r.y1 + 2]
            if not inner:
                continue
            if not any(L.size >= self.body * 0.78 for L in inner):
                continue
            # a panel that holds a whole diagram (many small labels) is a figure, not a box
            small = sum(1 for L in inner if L.size < self.body * 0.8)
            if small > 3 and small > len(inner) / 2:
                continue
            res.append(r)
        return res

    # ---------------------------------------------------------------- html building
    def runs_html(self, runs):
        out = []
        for role, t in runs:
            t = esc(t)
            if not t:
                continue
            if role == 'code':
                out.append(f'<code>{t}</code>' if t.strip() else t)
            elif role and t.strip():
                lead = t[:len(t) - len(t.lstrip())]
                trail = t[len(t.rstrip()):]
                core = t.strip()
                if 'b' in role:
                    core = f'<b>{core}</b>'
                if 'i' in role:
                    core = f'<i>{core}</i>'
                out.append(lead + core + trail)
            else:
                out.append(t)
        s = ''.join(out)
        s = re.sub(r'</b>(\s*)<b>', r'\1', s)
        s = re.sub(r'</i>(\s*)<i>', r'\1', s)
        s = re.sub(r'</code><code>', '', s)
        return s

    def join_lines(self, lines):
        """Join wrapped lines into one paragraph of inline HTML."""
        runs = []
        for i, L in enumerate(lines):
            r = [list(x) for x in L.runs]
            if runs:
                prev = runs[-1][1]
                nxt = r[0][1] if r else ''
                if re.search(r'[A-Za-z]-$', prev) and re.match(r'[a-z]', nxt):
                    runs[-1][1] = prev[:-1]
                elif not prev.endswith((' ', '/')) and not nxt.startswith(' '):
                    runs.append([None, ' '])
            runs.extend(r)
        s = self.runs_html(runs)
        return re.sub(r'\s+', ' ', s).strip()

    def heading_info(self, L):
        t = L.text.strip()
        m3 = re.match(r'^(\d+)\.(\d+)\.(\d+)\s+(.*)', t)
        m2 = re.match(r'^(\d+)\.(\d+)\.?\s+(.*)', t)
        m1 = re.match(r'^(?:Chapter\s+)?(\d+)[.:]?\s+(?!\d)(.*)', t, re.I)
        if m3:
            return 4, (int(m3.group(1)), int(m3.group(2)), int(m3.group(3))), m3.group(4)
        if m2:
            return 3, (int(m2.group(1)), int(m2.group(2))), m2.group(3)
        if m1 and len(t) < 90:
            return 2, (int(m1.group(1)),), m1.group(2)
        return None, None, t

    def is_heading(self, L, prev):
        t = L.text.strip()
        if len(t) > 110 or len(t) < 2 or t.endswith(('.', ',', ';')) and not re.match(r'^\d', t):
            return False
        if L.size >= self.body + 1.2:
            return True
        if L.bold and L.size >= self.body - 0.6 and L.w < 0.8 * self.colw and L.color != self.body_color:
            gap_ok = prev is None or prev.page != L.page or L.y0 - prev.y1 > 0.5 * L.size
            return gap_ok and not BULLET.match(t)
        return False

    def build(self):
        self.analyse()
        items = []  # flat stream of blocks
        for pno in self.pages:
            for o in self.objects(pno):
                items.append(o)
        # pass 1: classify lines into headings / text
        stream = []
        prev = None
        for o in items:
            if o['t'] != 'line':
                stream.append(o)
                continue
            L = o['line']
            km = KICKER.match(L.text)
            if km:
                stream.append(dict(t='kicker', num=int(km.group(1).replace(' ', '')), page=L.page))
                prev = L
                continue
            if self.is_heading(L, prev):
                # multi-line headings
                if stream and stream[-1]['t'] == 'heading' and stream[-1]['page'] == L.page and \
                        abs(stream[-1]['lines'][-1].size - L.size) < 0.3 and L.y0 - stream[-1]['lines'][-1].y1 < 0.6 * L.size:
                    stream[-1]['lines'].append(L)
                else:
                    stream.append(dict(t='heading', lines=[L], page=L.page))
            else:
                stream.append(dict(t='text', line=L, page=L.page))
            prev = L
        # heading levels: numbered headings vote for their style's level
        style_votes = collections.defaultdict(collections.Counter)
        for s in stream:
            if s['t'] == 'heading':
                L = s['lines'][0]
                lvl, num, _ = self.heading_info(L)
                s['lvl'], s['num'] = lvl, num
                s['style'] = (round(L.size), L.color)
                if lvl:
                    style_votes[s['style']][lvl] += 1
        style_level = {k: v.most_common(1)[0][0] for k, v in style_votes.items()}
        sizes_h2 = [k[0] for k, v in style_level.items() if v == 2]
        max_h3 = max([k[0] for k, v in style_level.items() if v == 3] + [0])
        for i, s in enumerate(stream):
            if s['t'] != 'heading':
                continue
            if s['lvl'] is None:
                lv = style_level.get(s['style'])
                if lv is None:
                    sz = s['style'][0]
                    lv = 2 if (sizes_h2 and sz >= min(sizes_h2)) or sz > max_h3 + 3 else 4
                s['lvl'] = lv
            if i > 0 and stream[i - 1]['t'] == 'kicker':
                s['lvl'] = 2
                s['num'] = (stream[i - 1]['num'],)
        return self.emit(stream)

    def emit(self, stream):
        out = []
        open_ch = open_s = False
        ch_num, s_num = 0, 0
        para, plist, pitem = [], [], []
        cur_list = None
        last_text = None
        ids = set()
        unnum = collections.Counter()

        def uid(base):
            k, i = base, 2
            while k in ids:
                k = f'{base}-{i}'
                i += 1
            ids.add(k)
            return k

        def flush():
            nonlocal para, cur_list, pitem
            if para:
                out.append(f'<p>{self.join_lines(para)}</p>')
                para = []
            if pitem:
                cur_list.append(pitem)
                pitem = []
            if cur_list:
                tag = 'ol' if cur_list.ordered else 'ul'
                lis = ''.join(f'<li>{self.join_lines(it)}</li>' for it in cur_list)
                out.append(f'<{tag}>{lis}</{tag}>')
                cur_list = None

        class Lst(list):
            ordered = False

        for s in stream:
            t = s['t']
            if t == 'kicker':
                continue
            if t == 'heading':
                flush()
                L = s['lines'][0]
                text = self.join_lines(s['lines'])
                lvl, num = s['lvl'], s['num']
                plain = re.sub(r'<[^>]+>', '', text)
                if num:
                    plain_title = re.sub(r'^(?:Chapter\s+)?[\d.]+\s*[.:]?\s*', '', plain, flags=re.I)
                else:
                    plain_title = plain
                if lvl == 2:
                    if open_s:
                        out.append('</section>')
                    if open_ch:
                        out.append('</section>')
                    if num:
                        ch_num = num[0]
                        cid, n = uid(f'ch-{ch_num}'), str(ch_num)
                    else:
                        key = re.sub(r'[^a-z]+', '-', plain_title.lower()).strip('-')[:24] or 'x'
                        cid, n = uid(f'ch-{key}'), ''
                    s_num = 0
                    out.append(f'<section class="chapter" id="{cid}">')
                    out.append(f'<h2><span class="num">{n}</span>{esc(plain_title)}</h2>' if n else f'<h2>{esc(plain_title)}</h2>')
                    open_ch, open_s = True, False
                elif lvl == 3:
                    if open_s:
                        out.append('</section>')
                    if num:
                        sid, n = uid(f's-{num[0]}-{num[1]}'), f'{num[0]}.{num[1]}'
                    else:
                        s_num += 1
                        sid, n = uid(f's-{ch_num}-x{s_num}'), ''
                    out.append(f'<section id="{sid}">')
                    out.append(f'<h3><span class="num">{n}</span>{esc(plain_title)}</h3>' if n else f'<h3>{esc(plain_title)}</h3>')
                    open_s = True
                else:
                    if num:
                        out.append(f'<h4><span class="num">{".".join(map(str, num))}</span>{esc(plain_title)}</h4>')
                    else:
                        out.append(f'<h4>{esc(plain)}</h4>')
                last_text = None
                continue
            if t == 'text':
                L = s['line']
                if L.mono:
                    flush()
                    if out and out[-1].startswith('<pre data-src') and last_text is not None and \
                            L.page == last_text.page and L.y0 - last_text.y1 < 0.8 * L.size:
                        pass
                    out.append(f'<pre data-src="{L.x0:.1f}|{L.size}"><code>{esc(L.text.rstrip())}</code></pre>')
                    last_text = L
                    continue
                bm = BULLET.match(L.text)
                nm = re.match(r'^\s*(\d{1,2})[.)]\s+(?=[A-Z(])', L.text)
                new_para = True
                if last_text is not None and not bm and not nm:
                    same_page = L.page == last_text.page
                    gap = L.y0 - last_text.y0
                    same_style = abs(L.size - last_text.size) < 0.6
                    if same_style and ((same_page and 0 < gap < self.pitch * (L.size / self.body) * 1.32) or
                                       (not same_page and not re.search(r'[.!?:"”)]$', last_text.text.strip()))):
                        if (pitem and L.x0 > self.L + 4 - 1) or (para and abs(L.x0 - para[0].x0) < 12) or \
                                (para and not same_page):
                            new_para = False
                        elif para and L.x0 <= para[0].x0 + 1:
                            new_para = False
                if bm or nm:
                    if para:
                        out.append(f'<p>{self.join_lines(para)}</p>')
                        para = []
                    if cur_list is None:
                        cur_list = Lst()
                        cur_list.ordered = bool(nm)
                    if pitem:
                        cur_list.append(pitem)
                    stripped = Line(L.page, (L.x0, L.y0, L.x1, L.y1), self.strip_prefix(L.runs, (bm or nm).end()), L.size, L.color, L.font)
                    pitem = [stripped]
                elif not new_para:
                    (pitem if pitem else para).append(L)
                else:
                    flush()
                    para = [L]
                last_text = L
                continue
            flush()
            last_text = None
            if t == 'figure':
                out.append(self.figure_html(s))
            elif t == 'todo':
                self.figcount['todo'] += 1
                name = f'todo-p{s["page"] + 1}-{self.figcount["todo"]}'
                fn, w, h = self.crop(s['page'], s['rect'], name)
                out.append(f'<figure class="todo-crop" data-page="{s["page"] + 1}"><img src="../img/{self.a.slug}/{fn}" width="{w}" height="{h}" alt="TODO: content the PDF text layer lost (page {s["page"] + 1})"></figure>')
            elif t == 'table':
                out.append(self.table_html(s))
            elif t == 'tcap':
                cap = self.join_lines(s['cap'])
                out.append(f'<p class="tcap">{cap}</p>')
            elif t == 'box':
                out.append(self.box_html(s))
        flush()
        if open_s:
            out.append('</section>')
        if open_ch:
            out.append('</section>')
        body = '\n'.join(out)
        body = re.sub(r'</code></pre>\n<pre data-src="[^"]*"><code>', '\n', body)
        body = re.sub(r'<pre data-src="[^"]*">', '<pre>', body)
        body = re.sub(r'</p>\n<p class="tcap">', '</p>\n<p class="tcap">', body)
        return body

    @staticmethod
    def strip_prefix(runs, n):
        out, k = [], n
        for role, t in runs:
            if k >= len(t):
                k -= len(t)
                continue
            out.append([role, t[k:]])
            k = 0
        return out

    def figure_html(self, s):
        num = s['num']
        if num:
            fid = 'f-' + re.sub(r'[^0-9A-Za-z]+', '-', num)
        else:
            self.figcount['u'] += 1
            fid = f'f-p{s["page"] + 1}-{self.figcount["u"]}'
        self.figcount[fid] += 1
        if self.figcount[fid] > 1:
            fid += f'-{self.figcount[fid]}'
        fn, w, h = self.crop(s['page'], s['rect'], fid)
        cap = ''
        alt = ''
        if s['cap']:
            c = self.join_lines(s['cap'])
            plain = re.sub(r'<[^>]+>', '', c)
            m = CAPTION.match(plain)
            rest = plain[m.end():] if m else plain
            # keep inline markup of the caption body when possible
            body = re.sub(r'^\s*(<b>)?\s*(Figure|Fig\.)\s*[A-Z]?\d+(?:[.\-]\d+)*[a-z]?\s*[.:—–-]?\s*(</b>)?\s*', '', c, flags=re.I)
            body = re.sub(r'^</b>\s*', '', body)
            cap = f'<figcaption><b>Figure {esc(num)}</b> {body}</figcaption>'
            alt = rest[:160]
        alt = html.escape(alt or 'Figure', quote=True)
        return (f'<figure id="{fid}" class="pdf-fig"><img src="../img/{self.a.slug}/{fn}" width="{w}" height="{h}" '
                f'loading="lazy" alt="{alt}">{cap}</figure>')

    def table_html(self, s):
        rows = s['rows']
        out = ['<table>']
        for i, row in enumerate(rows):
            cells = []
            hdr = i == 0 and all(all(L.bold or L.color != self.body_color for L in c) for c in row if c)
            for c in row:
                if c is None:
                    continue
                c = sorted(c, key=lambda L: (L.y0, L.x0))
                txt = self.join_lines(c) if c else ''
                if hdr:
                    txt = re.sub(r'</?b>', '', txt)
                cells.append(f'<{"th" if hdr else "td"}>{txt}</{"th" if hdr else "td"}>')
            out.append('<tr>' + ''.join(cells) + '</tr>')
        out.append('</table>')
        return '\n'.join(out)

    def box_html(self, s):
        lines = sorted(s['lines'], key=lambda L: (L.y0, L.x0))
        if all(L.mono for L in lines):
            x0 = min(L.x0 for L in lines)
            cw = lines[0].size * 0.6
            txt = '\n'.join(' ' * max(0, round((L.x0 - x0) / cw)) + L.text.rstrip() for L in lines)
            return f'<pre><code>{esc(txt)}</code></pre>'
        label, kind = None, 'note'
        first = lines[0]
        ft = first.text.strip()
        letters = re.sub(r'[^A-Za-z]', '', ft.split('|')[0])
        if (letters and letters.isupper() and len(ft) < 90) or (first.bold and first.size < self.body and len(ft) < 70):
            label = ft
            lines = lines[1:]
        if label:
            up = label.upper()
            for k, pat in BOX_KINDS:
                if re.search(pat, up):
                    kind = k
                    break
        # equations-only panels
        if not label and len(lines) <= 3 and all(len(L.text) < 80 and '=' in L.text for L in lines):
            return '\n'.join(f'<div class="formula">{self.join_lines([L])}</div>' for L in lines)
        inner, para, items = [], [], []
        prev = None
        for L in lines:
            bm = BULLET.match(L.text)
            if bm:
                if para:
                    inner.append(f'<p>{self.join_lines(para)}</p>')
                    para = []
                items.append([Line(L.page, (L.x0, L.y0, L.x1, L.y1), self.strip_prefix(L.runs, bm.end()), L.size, L.color, L.font)])
            elif items and prev is not None and L.y0 - prev.y0 < self.pitch * 1.3 and L.x0 > lines[0].x0 + 4:
                items[-1].append(L)
            else:
                if items:
                    inner.append('<ul>' + ''.join(f'<li>{self.join_lines(i)}</li>' for i in items) + '</ul>')
                    items = []
                if para and prev is not None and (L.y0 - prev.y0 > self.pitch * 1.35 or L.mono != prev.mono):
                    inner.append(f'<p>{self.join_lines(para)}</p>')
                    para = []
                para.append(L)
            prev = L
        if para:
            inner.append(f'<p>{self.join_lines(para)}</p>')
        if items:
            inner.append('<ul>' + ''.join(f'<li>{self.join_lines(i)}</li>' for i in items) + '</ul>')
        title = ''
        if label:
            main, _, extra = label.partition('|')
            title = f'<span class="box-title">{esc(main.strip())}</span>'
            if extra.strip():
                inner.insert(0, f'<p><b>{esc(extra.strip())}</b></p>')
        return f'<div class="box {kind}">{title}{"".join(inner)}</div>'


PAGE = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="guide-id" content="{slug}">
<meta name="guide-version" content="{version}">
<title>{title}</title>
<link rel="stylesheet" href="../assets/guide.css">
<link rel="stylesheet" href="../assets/book.css">
<script src="../assets/book.js" defer></script>
<script src="../assets/guide.js" defer></script>
<script src="../assets/marks.js" defer></script>
</head>
<body>
<div class="g-layout">
<nav class="g-toc" aria-label="Contents"></nav>
<main class="g-doc" data-guide>
<header class="g-title">
  <div class="kicker">{kicker}</div>
  <h1>{title}</h1>
  <p class="subtitle">{subtitle}</p>
</header>
{body}
</main>
</div>
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pdf')
    ap.add_argument('--slug', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--img', help='image folder (default: <out dir>/../img/<slug>)')
    ap.add_argument('--skip', default='', help='1-based pages to skip, e.g. 1-3,40')
    ap.add_argument('--pages', default='', help='only these 1-based pages')
    ap.add_argument('--title', default='TITLE')
    ap.add_argument('--subtitle', default='')
    ap.add_argument('--kicker', default='')
    ap.add_argument('--month', default='October 2026')
    ap.add_argument('--version', default='2026-10-29')
    ap.add_argument('--dpi', type=int, default=200)
    ap.add_argument('--fragment', action='store_true', help='write only the body')
    a = ap.parse_args()
    if not a.img:
        a.img = os.path.join(os.path.dirname(os.path.abspath(a.out)), '..', 'img', a.slug)
    c = Conv(a)
    body = c.build()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.fragment:
        doc = body
    else:
        doc = PAGE.format(slug=a.slug, version=a.version, title=esc(a.title), subtitle=esc(a.subtitle),
                          kicker=esc(a.kicker), month=esc(a.month), source=esc(os.path.basename(a.pdf)), body=body)
    open(a.out, 'w').write(doc)
    gaps = body.count(GAP)
    todo = body.count('todo-crop')
    print(f'wrote {a.out}: {len(body) // 1024} KB, {body.count("<figure")} figures, {body.count("<table")} tables, '
          f'{body.count("class=\"box")} boxes, {gaps} {GAP} gaps, {todo} todo crops', file=sys.stderr)


if __name__ == '__main__':
    main()
