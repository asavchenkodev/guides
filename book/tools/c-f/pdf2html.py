#!/usr/bin/env python3
"""Draft converter for the WeasyPrint-style guides (parts C-F) into book chapter HTML.

Output is a draft: headings, paragraphs, lists, callout boxes, tables, code blocks and
cropped figures (PNG). A hand-cleaning pass follows.

usage: pdf2html.py <config.json> <doc-key> <out_dir>
"""
import html, json, os, re, statistics, sys, collections
import pymupdf
from PIL import Image

BOX_KINDS = [
    (r'WHY IT (EXISTS|MATTERS)|WHY THIS MATTERS|WHY IT WORKS', 'why', None),
    (r'WATCH OUT|PITFALL|COMMON (MISTAKE|TRAP)|TRAP|RED FLAG|WARNING|BEWARE|CAREFUL|DON.T', 'pitfall', None),
    (r'SAY IT|TALK TRACK|HOW TO SAY|ONE SENTENCE|IN A MEETING|SAY THIS|SAMPLE ANSWER|WHAT TO SAY', 'talk', None),
    (r'NUMBER|RULE OF THUMB|BUDGET|TYPICAL VALUES', 'numbers', None),
    (r'IN PRACTICE|IN THE VEHICLE|ENGINEERING NOTE|TOOLBOX|USEFUL|CHECKLIST|HOW TO|EXAMPLE|IN OUR PROJECT|ON THE BENCH', 'practice', None),
    (r'.', 'detail', None),
]

def esc(s):
    return html.escape(s, quote=False)

def rgb(c):
    if c is None:
        return None
    return tuple(round(x, 3) for x in c[:3])

def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def rect_contains(outer, inner, tol=2):
    return (inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol and
            inner[2] <= outer[2] + tol and inner[3] <= outer[3] + tol)

def overlap_y(a, b):
    return min(a[3], b[3]) - max(a[1], b[1])

def is_mono(font):
    return 'Mono' in font or 'Courier' in font or 'Consol' in font

class Span:
    __slots__ = ('text', 'font', 'size', 'color', 'bold', 'mono', 'italic', 'bbox', 'chars')
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

class Line:
    def __init__(self, spans, bbox, block):
        self.spans = spans
        self.bbox = bbox
        self.block = block
        self.used = False
        self.bullet = False
        self.container = None
    @property
    def text(self):
        return ''.join(s.text for s in self.spans)
    @property
    def size(self):
        ss = [s.size for s in self.spans if s.text.strip()]
        return max(ss) if ss else 0
    @property
    def color(self):
        for s in self.spans:
            if s.text.strip():
                return s.color
        return 0
    @property
    def all_bold(self):
        t = [s for s in self.spans if s.text.strip()]
        return bool(t) and all(s.bold for s in t)
    @property
    def all_mono(self):
        t = [s for s in self.spans if s.text.strip()]
        return bool(t) and all(s.mono for s in t)

def spaced_caps_fix(chars, size):
    """Rebuild letter-spaced small-caps titles like 'W H Y  I T' from char gaps."""
    pts = [c for c in chars if c['c'] != ' ']
    if len(pts) < 3:
        return None
    gaps = [pts[i + 1]['bbox'][0] - pts[i]['bbox'][2] for i in range(len(pts) - 1)]
    med = statistics.median(gaps)
    if med < 0.12 * size:
        return None
    out = pts[0]['c']
    for g, c in zip(gaps, pts[1:]):
        out += (' ' if g > med * 1.9 + 0.5 else '') + c['c']
    return out

class Converter:
    def __init__(self, cfg, key, out_dir):
        self.cfg = cfg
        self.key = key
        self.out_dir = out_dir
        self.doc = pymupdf.open(cfg['pdf'])
        self.slug = cfg['slug']
        self.img_dir = os.path.join(out_dir, 'img', self.slug)
        os.makedirs(self.img_dir, exist_ok=True)
        self.bold_fonts = self.detect_bold()
        sizes = collections.Counter()
        for p in self.doc:
            for bl in p.get_text('dict')['blocks']:
                for l in bl.get('lines', []):
                    for sp in l['spans']:
                        sizes[round(sp['size'], 1)] += len(sp['text'])
        self.body_size = cfg.get('body_size') or sizes.most_common(1)[0][0]
        self.out = []
        self.fig_count = collections.Counter()
        self.fig_log = []

    # ---------- font weight detection (Type3 fonts carry no names) ----------
    def descriptor_weights(self):
        """Type3 fonts from WeasyPrint keep a FontDescriptor with the real name and weight."""
        names = set()
        for p in self.doc:
            for b in p.get_text('rawdict')['blocks']:
                for l in b.get('lines', []):
                    for sp in l['spans']:
                        names.add(sp['font'])
        known = {}
        for f in names:
            m = re.match(r'Type3 \((\d+) 0 R\)', f)
            if not m:
                continue
            fd = re.search(r'/FontDescriptor (\d+) 0 R', self.doc.xref_object(int(m.group(1))))
            if not fd:
                continue
            o = self.doc.xref_object(int(fd.group(1)))
            wt = re.search(r'/FontWeight (\d+)', o)
            name = re.search(r'/FontName /(\S+)', o)
            if not wt:
                continue
            known[f] = int(wt.group(1)) >= 600 or bool(name and re.search('Bold|Black|Heavy', name.group(1)))
        return known

    def detect_bold(self):
        known = self.descriptor_weights()
        bold = self.detect_bold_by_width()
        return {f for f in bold if known.get(f, True)} | {f for f, b in known.items() if b}

    def detect_bold_by_width(self):
        w = collections.defaultdict(lambda: collections.defaultdict(list))
        cnt = collections.Counter()
        for p in self.doc:
            for b in p.get_text('rawdict')['blocks']:
                for l in b.get('lines', []):
                    for s in l['spans']:
                        for c in s['chars']:
                            if c['c'].isalnum():
                                w[s['font']][c['c']].append((c['bbox'][2] - c['bbox'][0]) / max(s['size'], 1))
                        cnt[s['font']] += len(s['chars'])
        regular = [f for f, _ in cnt.most_common(6) if not re.search('Bold|Semi|Black|Heavy|Mono', f)][:3]
        base = collections.defaultdict(list)
        for f in regular:
            for ch, v in w[f].items():
                base[ch] += v
        bm = {ch: statistics.median(v) for ch, v in base.items() if v}
        bold = set()
        for f in cnt:
            if re.search('Bold|Semi|Black|Heavy', f):
                bold.add(f)
                continue
            if is_mono(f) or f in regular:
                continue
            rs = [statistics.median(v) / bm[ch] for ch, v in w[f].items() if ch in bm and bm[ch] > 0]
            if len(rs) >= 1 and statistics.median(rs) >= self.cfg.get('bold_ratio', 1.035):
                bold.add(f)
        return bold

    # ---------- page model ----------
    def page_lines(self, page):
        lines = []
        d = page.get_text('rawdict')
        for bi, b in enumerate(d['blocks']):
            if b['type'] != 0:
                continue
            for l in b['lines']:
                spans = []
                for s in l['spans']:
                    t = ''.join(c['c'] for c in s['chars'])
                    if not t:
                        continue
                    font = s['font']
                    sp = Span(text=t, font=font, size=round(s['size'], 1), color=s['color'],
                              bold=font in self.bold_fonts, mono=is_mono(font),
                              italic=('Italic' in font or 'Oblique' in font), bbox=s['bbox'], chars=s['chars'])
                    spans.append(sp)
                if not spans or not ''.join(s.text for s in spans).strip():
                    continue
                # letter-spaced caps titles
                allch = [c for s in spans for c in s.chars]
                txt = ''.join(c['c'] for c in allch).strip()
                if txt.upper() == txt and re.search('[A-Z]', txt) and spans[0].size < 9.6 and txt.count(' ') >= 3:
                    fixed = spaced_caps_fix(allch, spans[0].size)
                    if fixed:
                        spans = [Span(text=fixed, font=spans[0].font, size=spans[0].size, color=spans[0].color,
                                      bold=True, mono=False, italic=False, bbox=l['bbox'], chars=[])]
                ln = Line(spans, tuple(l['bbox']), bi)
                ln.bkey = (round(b['bbox'][1]), round(b['bbox'][0]), bi)
                lines.append(ln)
        if self.cfg.get('order', 'block') == 'block':
            idx = {id(l): i for i, l in enumerate(lines)}
            lines.sort(key=lambda l: (l.bkey, idx[id(l)]))
        return lines

    def fills(self, page):
        out = []
        for d in page.get_drawings():
            r = d['rect']
            out.append({'rect': (r.x0, r.y0, r.x1, r.y1), 'fill': rgb(d.get('fill')), 'stroke': rgb(d.get('color')),
                        'w': r.width, 'h': r.height, 'n': len(d['items'])})
        return out

    # ---------- classification helpers ----------
    def role(self, line):
        """Return role of a line from the config's (size,color) table."""
        sz = line.size
        col = '%06x' % line.color
        for r in self.cfg['roles']:
            if abs(sz - r['size']) <= r.get('tol', 0.15) and (('color' not in r) or col in r['color'].split('|')):
                if r.get('bold') is True and not line.all_bold:
                    continue
                return r['role']
        return None

    # ---------- main ----------
    def run(self):
        cfg = self.cfg
        pages = range(len(self.doc))
        skip = set(cfg.get('skip_pages', []))
        elements = []
        for pn in pages:
            if pn in skip:
                continue
            page = self.doc[pn]
            elements += self.page_elements(pn, page)
        self.elements = elements
        return elements

    def page_elements(self, pn, page):
        cfg = self.cfg
        H = page.rect.height
        lines = [l for l in self.page_lines(page)
                 if l.bbox[1] > cfg.get('header_y', 40) and l.bbox[3] < H - cfg.get('footer_h', 30)]
        draws = self.fills(page)
        imgs = [tuple(i['bbox']) for i in page.get_image_info()]
        elems = []  # (order_key, element)

        # --- tables ---
        tables = []
        try:
            if self.cfg.get('table_engine') == 'plumber':
                tf = self.plumber_tables(pn)
            else:
                tf = page.find_tables()
            for t in tf.tables:
                bb = tuple(t.bbox)
                if bb[2] - bb[0] < 150 or t.row_count < 2:
                    continue
                tables.append(t)
        except Exception:
            pass

        # --- figure captions ---
        caps = [l for l in lines if re.match(cfg.get('caption_re', r'^\s*Figure\s+[\dA-Z]+[.\d]*'), l.text)
                and (l.spans[0].bold or l.size < cfg.get('caption_max', 9.2))]
        figures = []
        for c in caps:
            region = self.figure_region(page, c, lines, draws, imgs, tables)
            if region is None:
                continue
            # caption continuation lines
            cap_lines = [c]
            for l in lines:
                if l is c or l.used:
                    continue
                if (l.bbox[1] > cap_lines[-1].bbox[1] and l.bbox[1] - cap_lines[-1].bbox[3] < 4
                        and abs(l.size - c.size) < 0.4 and l.bbox[0] >= c.bbox[0] - 3):
                    cap_lines.append(l)
            for l in cap_lines:
                l.used = True
            for l in lines:
                if not l.used and rect_contains(region, l.bbox, 3):
                    l.used = True
            figures.append((region, cap_lines))

        # --- tables consume lines ---
        tab_elems = []
        for t in tables:
            bb = tuple(t.bbox)
            if any(rect_contains(f[0], bb, 4) for f in figures):
                continue
            # column boundaries from the detected cells; rows from vertical gaps between text lines
            xs = sorted(set(round(c[0]) for c in t.cells if c))
            cols = []
            for x in xs:
                if not cols or x - cols[-1] > 8:
                    cols.append(x)
            tl = [l for l in lines if not l.used and rect_contains(bb, l.bbox, 3)]
            for l in tl:
                l.used = True
            tl.sort(key=lambda l: (l.bbox[1], l.bbox[0]))
            rows_l = []
            cur = None
            bottom = -1
            for l in tl:
                if cur is None or l.bbox[1] - bottom > max(0.42 * l.size, 2.6):
                    cur = []
                    rows_l.append(cur)
                    bottom = l.bbox[3]
                cur.append(l)
                bottom = max(bottom, l.bbox[3])
            rows = []
            for rl in rows_l:
                cells = [[] for _ in cols]
                for l in rl:
                    ci = max(i for i, x in enumerate(cols) if l.bbox[0] >= x - 4) if l.bbox[0] >= cols[0] - 4 else 0
                    cells[ci].append(l)
                rows.append([self.inline_lines(sorted(c, key=lambda l: (l.bbox[1], l.bbox[0]))) for c in cells])
            # header row: has white or bold text
            tab_elems.append((bb, rows))

        # --- callout boxes: tinted fills that hold text ---
        boxes = []
        pw = page.rect.width
        for d in draws:
            f = d['fill']
            if not f or d['w'] < cfg.get('box_min_w', 120) or d['h'] < 22:
                continue
            if lum(f) < 0.80 or lum(f) > 0.995:
                continue
            r = d['rect']
            if any(rect_contains(fg[0], r, 4) for fg in figures):
                continue
            if any(rect_contains(t[0], r, 3) for t in tab_elems):
                continue
            inside = [l for l in lines if not l.used and rect_contains(r, l.bbox, 2)]
            if not inside:
                continue
            first = inside[0]
            title = first.text.strip()
            if not (title.upper() == title and re.search('[A-Z]{3}', title) and first.size < cfg.get('box_title_max', 9.5)):
                if not cfg.get('untitled_boxes', True):
                    continue
                title = None
            # nested duplicate (border rect + fill rect): skip if same lines already in a box
            if any(set(map(id, inside)) <= set(map(id, b[2])) for b in boxes):
                continue
            boxes.append((r, title, inside))
        for r, title, inside in boxes:
            for l in inside:
                l.container = ('box', id(r))

        # --- keyword pills under chapter titles: drop ---
        pills = [d['rect'] for d in draws if d['fill'] and 9 < d['h'] < 19 and 18 < d['w'] < 180 and lum(d['fill']) > 0.85]
        for pr in pills:
            band = [q for q in pills if abs(q[1] - pr[1]) < 2]
            if len(band) < 2:
                continue
            for l in lines:
                if not l.used and l.size <= 8.6 and rect_contains(pr, l.bbox, 1.5):
                    l.used = True
        # --- bullets: small dots left of a line ---
        dots = [d for d in draws if d['fill'] and d['w'] < 6.5 and d['h'] < 6.5 and abs(d['w'] - d['h']) < 1.2]
        for l in lines:
            if l.used:
                continue
            for d in dots:
                r = d['rect']
                cy = (r[1] + r[3]) / 2
                if l.bbox[0] - 16 < r[0] < l.bbox[0] - 1 and l.bbox[1] - 1 < cy < l.bbox[3] + 1:
                    l.bullet = True
                    break
            t = l.text.lstrip()
            if t[:1] in '•●▪◦' or re.match(r'^[–-]\s', t):
                l.bullet = True
                # strip the glyph
                s0 = l.spans[0]
                s0.text = re.sub(r'^\s*[•●▪◦–-]\s*', '', s0.text)

        # --- emit in stream order ---
        events = []
        for region, cap_lines in figures:
            events.append((region[1], 'fig', (region, cap_lines)))
        for bb, rows in tab_elems:
            events.append((bb[1], 'table', rows))
        # flow lines: preserve stream order but place figures/tables by y among them
        box_index = {}
        for r, title, inside in boxes:
            box_index[id(r)] = (r, title, inside)
        flow = []
        for l in lines:
            if l.used:
                continue
            flow.append(l)
        # --- multi-column regions (cards side by side, label/description rows) ---
        if self.cfg.get('columns', True):
            free = [l for l in flow if not l.container]
            mc = set()
            for a in free:
                for b in free:
                    if a is b or id(b) in mc and id(a) in mc:
                        continue
                    ov = overlap_y(a.bbox, b.bbox)
                    if ov > 0.5 * min(a.bbox[3] - a.bbox[1], b.bbox[3] - b.bbox[1]) and (b.bbox[0] - a.bbox[2] > 6 or a.bbox[0] - b.bbox[2] > 6):
                        if self.role(a) in ('h2', 'h3') or self.role(b) in ('h2', 'h3'):
                            continue
                        mc.add(id(a)); mc.add(id(b))
            if mc:
                rows = sorted([l for l in free if id(l) in mc], key=lambda l: l.bbox[1])
                regions = []
                for l in rows:
                    if regions and l.bbox[1] - regions[-1][1] < 2.2 * l.size:
                        regions[-1][1] = max(regions[-1][1], l.bbox[3])
                    else:
                        regions.append([l.bbox[1], l.bbox[3]])
                for r0, r1 in regions:
                    members = [l for l in free if l.bbox[1] >= r0 - 1 and l.bbox[3] <= r1 + 1 and self.role(l) not in ('h2', 'h3', 'lead')]
                    if members:
                        rw = max(l.bbox[2] for l in members) - min(l.bbox[0] for l in members)
                        bottom = r1
                        for l in sorted(free, key=lambda l: l.bbox[1]):
                            if l.bbox[1] <= r1 or l in members:
                                continue
                            if l.bbox[1] - bottom < 1.6 * l.size and (l.bbox[2] - l.bbox[0]) < 0.55 * rw and self.role(l) not in ('h2', 'h3', 'h4', 'lead'):
                                members.append(l)
                                bottom = l.bbox[3]
                            elif l.bbox[1] - bottom >= 1.6 * l.size or (l.bbox[2] - l.bbox[0]) >= 0.55 * rw:
                                break
                    if len(members) < 3:
                        continue
                    xs = sorted(set(round(l.bbox[0]) for l in members))
                    cols = []
                    for x in xs:
                        if cols and x - cols[-1][-1] < 25:
                            cols[-1].append(x)
                        else:
                            cols.append([x])
                    if len(cols) < 2:
                        continue
                    starts = [c[0] for c in cols]
                    colm = [[] for _ in cols]
                    for l in members:
                        ci = max(i for i, x in enumerate(starts) if l.bbox[0] >= x - 3)
                        colm[ci].append(l)
                    colm = [sorted(c, key=lambda l: l.bbox[1]) for c in colm if c]
                    if len(colm) < 2:
                        continue
                    width = max(l.bbox[2] for l in members) - min(l.bbox[0] for l in members)
                    lw = max(l.bbox[2] for l in colm[0]) - min(l.bbox[0] for l in colm[0])
                    kind = 'rows' if (len(colm) == 2 and lw < 0.38 * width) else 'cards'
                    for l in members:
                        l.container = ('cols', id(members[0]))
                    box_index[id(members[0])] = (kind, colm)

        out = []
        ev = sorted(events, key=lambda e: e[0])
        seen_boxes = set()
        for l in flow:
            while ev and ev[0][0] < l.bbox[1] - 1 and not (l.container and l.container[0] == 'box' and ev[0][0] > box_index[l.container[1]][0][1]):
                out.append(ev.pop(0)[1:])
            if l.container and l.container[0] == 'cols':
                bid = l.container[1]
                if bid in seen_boxes:
                    continue
                seen_boxes.add(bid)
                out.append(('cols', box_index[bid]))
                continue
            if l.container:
                bid = l.container[1]
                if bid in seen_boxes:
                    continue
                seen_boxes.add(bid)
                r, title, inside = box_index[bid]
                out.append(('box', (title, inside)))
                continue
            out.append(('line', l))
        out += [e[1:] for e in ev]
        res = []
        for kind, obj in out:
            if kind == 'fig':
                res.append(('fig', self.save_figure(pn, page, *obj)))
            else:
                res.append((kind, obj))
        return res

    def plumber_tables(self, pn):
        import pdfplumber, types
        if not hasattr(self, '_pl'):
            self._pl = pdfplumber.open(self.cfg['pdf'])
        out = []
        for t in self._pl.pages[pn].find_tables():
            out.append(types.SimpleNamespace(bbox=t.bbox, cells=list(t.cells), row_count=len(t.rows)))
        return types.SimpleNamespace(tables=out)

    def figure_region(self, page, cap, lines, draws, imgs, tables):
        top = cap.bbox[1]
        body_min = self.body_size - 0.45
        frames = [d['rect'] for d in draws if rect_contains(d['rect'], cap.bbox, 1) and d['h'] > 40 and d['w'] > 150]
        if frames:
            fr = min(frames, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
            return (fr[0], fr[1], fr[2], cap.bbox[1] - 2)
        tbbs = [tuple(t.bbox) for t in tables]
        flow = [l for l in lines if l is not cap and (l.size >= body_min or self.role(l) in ('h2', 'h3', 'h4', 'lead'))]
        def blocked(y0, y1):
            return any(l.bbox[3] > y0 + 1 and l.bbox[1] < y1 - 1 for l in flow)
        items = [d['rect'] for d in draws if (d['w'] > 0.5 or d['h'] > 0.5)] + list(imgs)
        items += [l.bbox for l in lines if l is not cap and l.size < body_min]
        items = [g for g in items if g[3] <= top + 1 and not any(rect_contains(t, g, 2) for t in tbbs)]
        items.sort(key=lambda g: -g[3])
        x0, x1 = page.rect.width, 0
        cur_top = top
        found = False
        changed = True
        while changed:
            changed = False
            for g in items:
                if g[1] >= cur_top - 0.5:
                    continue
                if g[3] < cur_top - self.cfg.get('fig_gap', 70):
                    continue
                if blocked(g[3], cur_top) or blocked(g[1], g[3]):
                    continue
                cur_top = g[1]
                x0 = min(x0, g[0]); x1 = max(x1, g[2])
                changed = found = True
        if not found or top - cur_top < 12:
            return None
        for l in lines:
            if l.bbox[1] >= cur_top - 2 and l.bbox[3] <= top + 1:
                x0 = min(x0, l.bbox[0]); x1 = max(x1, l.bbox[2])
        return (max(x0 - 4, 0), cur_top - 4, min(x1 + 4, page.rect.width), top - 2)

    def save_figure(self, pn, page, region, cap_lines):
        cap = self.inline_lines(cap_lines)
        m = re.match(r'(?:<b>)?\s*Figure\s+([\dA-Z]+(?:\.\d+)*)', re.sub('<[^>]+>', '', cap) if False else cap)
        plain = re.sub('<[^>]+>', '', cap)
        m = re.match(r'\s*Figure\s+([\dA-Z]+(?:[.\-]\d+)*)', plain)
        num = m.group(1) if m else 'p%d' % pn
        self.fig_count[num] += 1
        fid = num if self.fig_count[num] == 1 else '%s-%d' % (num, self.fig_count[num])
        name = 'f-%s.png' % fid.replace('.', '-')
        clip = pymupdf.Rect(*region)
        pix = page.get_pixmap(clip=clip, dpi=self.cfg.get('dpi', 170))
        path = os.path.join(self.img_dir, name)
        pix.save(path)
        try:
            im = Image.open(path).convert('RGB')
            q = im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            q.save(path, optimize=True)
        except Exception:
            pass
        w = round((region[2] - region[0]) * 1.333)
        h = round((region[3] - region[1]) * 1.333)
        self.fig_log.append({'id': 'f-' + fid.replace('.', '-'), 'page': pn, 'rect': list(region)})
        return {'num': num, 'id': 'f-' + fid.replace('.', '-'), 'src': '../img/%s/%s' % (self.slug, name),
                'caption': cap, 'width': w, 'height': h, 'page': pn}

    # ---------- inline formatting ----------
    def inline_spans(self, spans):
        # char-level styles, then bold decided per word (Type3 subsets make span-level weight noisy)
        chars = []
        for s in spans:
            for ch in s.text:
                chars.append([ch, s.bold, s.italic, s.mono])
        i = 0
        n = len(chars)
        while i < n:
            if chars[i][0].isspace():
                i += 1
                continue
            j = i
            while j < n and not chars[j][0].isspace():
                j += 1
            alnum = [c for c in chars[i:j] if c[0].isalnum()] or chars[i:j]
            bold = sum(1 for c in alnum if c[1]) * 2 >= len(alnum)
            for c in chars[i:j]:
                c[1] = bold
            i = j
        # spaces between two bold words stay bold
        for k in range(1, n - 1):
            if chars[k][0].isspace() and chars[k - 1][1] and chars[k + 1][1]:
                chars[k][1] = True
        out = []
        cur = None
        for ch, b_, it, mo in chars:
            st = ('b' if b_ else '') + ('i' if it else '') + ('c' if mo else '')
            if ch.isspace() and cur is not None:
                cur[1] += ch
                continue
            if cur and cur[0] == st:
                cur[1] += ch
            else:
                cur = [st, ch]
                out.append(cur)
        res = ''
        for st, t in out:
            lead = len(t) - len(t.lstrip())
            trail = len(t) - len(t.rstrip())
            core = esc(t.strip())
            if not core:
                res += t
                continue
            if 'c' in st:
                core = '<code>%s</code>' % core
            if 'b' in st and 'c' not in st:
                core = '<strong>%s</strong>' % core
            if 'i' in st:
                core = '<em>%s</em>' % core
            res += t[:lead] + core + (t[len(t) - trail:] if trail else '')
        return res

    def inline_lines(self, lines):
        parts = []
        for l in lines:
            s = self.inline_spans(l.spans).strip()
            if not s:
                continue
            if parts and parts[-1].endswith('-') and not parts[-1].endswith(' -') and re.match(r'[a-z]', re.sub('<[^>]+>', '', s)[:1] or 'X'):
                # keep hyphen for compound words (e.g. "back-" + "channel")
                parts[-1] = parts[-1] + s
            else:
                parts.append(s)
        txt = ' '.join(parts)
        txt = re.sub(r'</strong> <strong>', ' ', txt)
        txt = re.sub(r'</code> <code>', ' ', txt)
        txt = re.sub(r'</em> <em>', ' ', txt)
        return txt


def build_blocks(conv, elements):
    """Group lines into paragraphs, list items, headings, code blocks."""
    cfg = conv.cfg
    blocks = []
    para = None

    def flush():
        nonlocal para
        if para:
            blocks.append(para)
        para = None

    def line_kind(l):
        r = conv.role(l)
        if r:
            return r
        if l.all_mono:
            return 'code'
        return 'body'

    def group_lines(lines, in_box=False):
        nonlocal para
        res = []
        p = None
        for l in lines:
            k = line_kind(l)
            if k == 'skip':
                continue
            if in_box and re.fullmatch(r'\s*\d{1,2}\s*', l.text):
                if p is not None:
                    res.append(p)
                res.append({'kind': 'body', 'lines': [l]})
                p = None
                continue
            if in_box and k not in ('code',):
                k = 'body' if k != 'box_title' else k
            if p is not None:
                last = p['lines'][-1]
                gap = l.bbox[1] - last.bbox[3]
                pk = 'body' if p['kind'] == 'li' else p['kind']
                same = (k == pk and not l.bullet and abs(l.size - last.size) < 0.6
                        and gap < max(0.55 * l.size, 3.0) and gap > -l.size)
                if p['kind'] == 'li' and same and l.bbox[0] < p['lines'][0].bbox[0] - 3:
                    same = False
                if k == 'code' and p['kind'] == 'code' and gap < 2.6 * l.size:
                    same = True
                if k in ('h2', 'h3', 'h4', 'lead', 'kicker') and k == p['kind'] and gap < 0.8 * l.size:
                    same = True
                if same and p['kind'] in ('body', 'li') and l.bbox[0] < last.bbox[0] - 8 and p['kind'] == 'li':
                    same = False
                if same:
                    p['lines'].append(l)
                    continue
                res.append(p)
            p = {'kind': 'li' if (l.bullet and k == 'body') else k, 'lines': [l]}
        if p:
            res.append(p)
        return res

    pending = []
    def flush_pending():
        nonlocal pending
        if pending:
            blocks.extend(group_lines(pending))
        pending = []

    for kind, obj in elements:
        if kind == 'line':
            pending.append(obj)
            continue
        flush_pending()
        if kind == 'box':
            title, inside = obj
            body = inside[1:] if title else inside
            blocks.append({'kind': 'box', 'title': title, 'items': group_lines(body, in_box=True)})
        elif kind == 'table':
            blocks.append({'kind': 'table', 'rows': obj})
        elif kind == 'cols':
            ck, colm = obj
            if ck == 'rows':
                # label column + description column -> two-column table rows aligned by the label lines
                left, right = colm
                rows = []
                for i, l in enumerate(left):
                    nxt = left[i + 1].bbox[1] if i + 1 < len(left) else 1e9
                    rows.append([[l], [r for r in right if l.bbox[1] - 3 <= r.bbox[1] < nxt - 3]])
                # left lines that continue a label (no right text starting with them) join the previous row
                merged = []
                for lab, desc in rows:
                    if merged and not desc and lab[0].bbox[1] - merged[-1][0][-1].bbox[3] < 0.6 * lab[0].size:
                        merged[-1][0].extend(lab)
                    else:
                        merged.append([lab, desc])
                blocks.append({'kind': 'table', 'rows': [None] + [[conv.inline_lines(a), conv.inline_lines(b)] for a, b in merged], 'headless': True})
            else:
                cards = []
                for col in colm:
                    cur = []
                    for i, l in enumerate(col):
                        title_like = (l.all_bold or (l.text.strip().upper() == l.text.strip() and re.search('[A-Z]{3}', l.text))) and len(l.text) < 70
                        if cur and title_like and l.bbox[1] - col[i - 1].bbox[3] > 0.7 * l.size:
                            cards.append(cur)
                            cur = []
                        cur.append(l)
                    if cur:
                        cards.append(cur)
                cards.sort(key=lambda c: (round(c[0].bbox[1] / 12), c[0].bbox[0]))
                blocks.append({'kind': 'cards', 'cards': [group_lines(c, in_box=True) for c in cards]})
        elif kind == 'fig':
            blocks.append({'kind': 'fig', 'fig': obj})
    flush_pending()
    # paragraphs split by a page break (often with a figure or box placed in between)
    i = 0
    while i < len(blocks):
        b = blocks[i]
        if b['kind'] in ('body', 'li') and b.get('lines'):
            t0 = ''.join(l.text for l in b['lines']).lstrip()
            if t0[:1].islower() or t0[:1] in ',;)(':
                j = i - 1
                while j >= 0 and i - j <= 4 and blocks[j]['kind'] in ('fig', 'box', 'table', 'code'):
                    j -= 1
                if j >= 0 and blocks[j]['kind'] in ('body', 'li'):
                    tj = ''.join(l.text for l in blocks[j]['lines']).rstrip()
                    if tj and tj[-1] not in '.:!?"”':
                        blocks[j]['lines'].extend(b['lines'])
                        del blocks[i]
                        continue
        i += 1
    if cfg.get('colon_lists'):
        i = 0
        while i < len(blocks):
            b = blocks[i]
            txt = ''.join(l.text for l in b.get('lines', [])).rstrip() if b['kind'] == 'body' else ''
            if txt.endswith(':'):
                j = i + 1
                while (j < len(blocks) and blocks[j]['kind'] == 'body' and len(blocks[j]['lines']) <= cfg.get('colon_list_maxlines', 1)
                       and not ''.join(l.text for l in blocks[j]['lines']).rstrip().endswith(':')):
                    j += 1
                if j - i - 1 >= 2:
                    ordered = bool(re.search(r'sequence|steps|order|roughly means|procedure', txt, re.I))
                    for k in range(i + 1, j):
                        blocks[k]['kind'] = 'li'
                        blocks[k]['ordered'] = ordered
                i = j
                continue
            i += 1
    # li continuation: body lines starting at same x as previous li text and no gap -> handled by gap rule
    return blocks


def box_class(title):
    if not title:
        return 'note'
    t = title.upper()
    for pat, cls, _ in BOX_KINDS:
        if re.search(pat, t):
            return cls
    return 'detail'


def code_text(conv, lines):
    xs = [l.bbox[0] for l in lines]
    x0 = min(xs)
    out = []
    prev = None
    for l in lines:
        if prev is not None:
            pitch = l.size * 1.45
            extra = int(round((l.bbox[1] - prev.bbox[1]) / pitch)) - 1
            out.extend([''] * max(0, min(extra, 3)))
        prev = l
        cw = l.size * 0.602
        ind = int(round((l.bbox[0] - x0) / cw)) if cw else 0
        t = ''.join(s.text for s in l.spans)
        out.append(' ' * ind + t.rstrip())
    return esc('\n'.join(out))


def render(conv, blocks):
    cfg = conv.cfg
    H = []
    ch = 0
    sec = 0
    sub = 0
    open_sec = False
    open_ch = False
    chap_num = None
    cur_ch = '0'

    def close_sec():
        nonlocal open_sec
        if open_sec:
            H.append('</section>')
            open_sec = False

    def close_ch():
        nonlocal open_ch
        close_sec()
        if open_ch:
            H.append('</section>')
            open_ch = False

    def items_html(items):
        out = []
        in_list = False
        for it in items:
            k = it['kind']
            if k == 'li':
                if not in_list:
                    out.append('<ul>')
                    in_list = True
                out.append('<li>%s</li>' % conv.inline_lines(it['lines']))
                continue
            if in_list:
                out.append('</ul>')
                in_list = False
            if k == 'code':
                out.append('<pre><code>%s</code></pre>' % code_text(conv, it['lines']))
            else:
                out.append('<p>%s</p>' % conv.inline_lines(it['lines']))
        if in_list:
            out.append('</ul>')
        return out

    in_list = False
    dropping = False
    steps = []

    def step_idx(b):
        if b['kind'] != 'box' or b['title'] or not b['items']:
            return None
        for i, it in enumerate(b['items']):
            if it.get('lines') and re.fullmatch(r'\s*\d{1,2}\s*', ''.join(l.text for l in it['lines'])):
                return i
        return None

    def is_step(b):
        return step_idx(b) is not None

    def flush_steps():
        if steps:
            H.append('<ol class="steps">' + ''.join('<li>%s</li>' % x for x in steps) + '</ol>')
            steps.clear()

    for b in blocks:
        if steps and not is_step(b):
            flush_steps()
        k = b['kind']
        if k != 'li' and in_list:
            H.append('</%s>' % in_list)
            in_list = False
        if k == 'chapnum':
            chap_num = re.sub(r'\D', '', ''.join(l.text for l in b['lines'])) or None
            continue
        if dropping and k not in ('h2', 'h3', 'chapnum'):
            continue
        if k == 'h3' and dropping:
            k = 'h2'
            b = dict(b, kind='h2')
        dropping = False
        if k == 'h2' and html.unescape(re.sub(r'<[^>]+>', '', conv.inline_lines(b['lines']))).strip() in cfg.get('drop_chapters', ['Contents', 'What is inside', 'Table of Contents']):
            close_ch()
            dropping = True
            continue
        if k == 'h2':
            close_ch()
            ch += 1
            sec = 0
            title = html.unescape(re.sub(r'<[^>]+>', '', conv.inline_lines(b['lines'])))
            m = re.match(r'^\s*(\d+)[.:]?\s+(.*)', title) or re.match(r'^\s*Appendix\s+([A-Z])[.:]?\s+(.*)', title)
            if m:
                num, title = m.group(1), m.group(2)
            elif chap_num and chap_num.isdigit():
                num = str(int(chap_num))
            else:
                num = cfg.get('unnumbered', {}).get(title, 'X%d' % ch)
            chap_num = None
            cur_ch = num
            sec = 0
            H.append('<section class="chapter" id="ch-%s">' % num)
            H.append('<h2><span class="num">%s</span>%s</h2>' % (num, esc(title)))
            open_ch = True
            continue
        if k in ('h3', 'h4'):
            title = html.unescape(re.sub(r'<[^>]+>', '', conv.inline_lines(b['lines'])))
            if k == 'h3':
                close_sec()
                sec += 1
                m = re.match(r'^\s*([\dA-Z]+)\.(\d+)\s+(.*)', title)
                if m:
                    n = '%s.%s' % (m.group(1), m.group(2))
                    title = m.group(3)
                else:
                    n = '%s.%d' % (cur_ch, sec)
                H.append('<section id="s-%s">' % n.replace('.', '-'))
                H.append('<h3><span class="num">%s</span>%s</h3>' % (n, esc(title)))
                open_sec = True
            else:
                H.append('<h4>%s</h4>' % esc(title))
            continue
        if k == 'lead':
            H.append('<p class="lead">%s</p>' % conv.inline_lines(b['lines']))
            continue
        if k == 'li':
            if not in_list:
                in_list = 'ol' if b.get('ordered') else 'ul'
                H.append('<%s>' % in_list)
            H.append('<li>%s</li>' % conv.inline_lines(b['lines']))
            continue
        if k == 'code':
            H.append('<pre><code>%s</code></pre>' % code_text(conv, b['lines']))
            continue
        if k == 'box' and b['items'] and all(it['kind'] == 'code' for it in b['items']) and not b['title']:
            lines = [l for it in b['items'] for l in it['lines']]
            H.append('<pre><code>%s</code></pre>' % code_text(conv, lines))
            continue
        if is_step(b):
            i = step_idx(b)
            its = b['items'][:i] + b['items'][i + 1:]
            inner = items_html(its)
            if len(inner) > 1 and inner[0].startswith('<p>') and len(re.sub('<[^>]+>', '', inner[0])) < 80:
                inner[0] = '<b>%s</b> ' % re.sub(r'</?strong>', '', inner[0][3:-4])
            steps.append(''.join(inner))
            continue
        if k == 'box':
            cls = box_class(b['title'])
            title = b['title'][:1] + b['title'][1:].lower() if b['title'] else ''
            inner = items_html(b['items'])
            H.append('<div class="box %s">%s%s</div>' % (
                cls, ('<span class="box-title">%s</span>' % esc(title)) if title else '', ''.join(inner)))
            continue
        if k == 'cards':
            out = ['<div class="cards">']
            for items in b['cards']:
                inner = items_html(items)
                if inner and inner[0].startswith('<p>') and len(re.sub('<[^>]+>', '', inner[0])) < 70:
                    t = re.sub(r'</?strong>', '', inner[0][3:-4])
                    inner[0] = '<b>%s</b>' % t
                out.append('<div class="card">%s</div>' % ''.join(inner))
            out.append('</div>')
            H.append(''.join(out))
            continue
        if k == 'table' and b.get('headless'):
            H.append('<table class="rows"><tbody>' + ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (a, c) for a, c in b['rows'][1:]) + '</tbody></table>')
            continue
        if k == 'table':
            rows = b['rows']
            if H and H[-1].startswith('<table>') and rows:
                head = '<thead><tr>%s</tr></thead>' % re.sub(r'</?strong>', '', ''.join('<th>%s</th>' % (c or '') for c in rows[0] if c is not None))
                ncols_prev = H[-1].split('</thead>')[0].count('<th>')
                ncols = len([c for c in rows[0] if c is not None])
                if head in H[-1] or ncols == ncols_prev:
                    data = rows[1:] if head in H[-1] else rows
                    extra = ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % (c or '') for c in r if c is not None) for r in data)
                    H[-1] = H[-1].replace('</tbody></table>', extra + '</tbody></table>')
                    continue
            out = ['<table>']
            for i, r in enumerate(rows):
                tag = 'th' if i == 0 else 'td'
                cells = ''.join('<%s>%s</%s>' % (tag, c or '', tag) for c in r if c is not None)
                if i == 0:
                    out.append('<thead><tr>%s</tr></thead><tbody>' % re.sub(r'</?strong>', '', cells))
                else:
                    out.append('<tr>%s</tr>' % cells)
            out.append('</tbody></table>')
            H.append(''.join(out))
            continue
        if k == 'fig':
            f = b['fig']
            cap = f['caption']
            pm = re.match(r'^\s*(?:</?strong>\s*)*Fig(?:ure|\.)(?:\s|</?strong>)+[\dA-Z]+(?:[.\-]\d+)*\s*(?:</strong>)?\s*[—–:.-]?\s*(?:</strong>)?\s*', cap)
            if pm:
                pre = pm.group(0)
                cap = '<strong>' * max(0, pre.count('<strong>') - pre.count('</strong>')) + cap[pm.end():]
            cap = re.sub(r'^<strong>\s*</strong>', '', cap).strip()
            for tg in ('strong', 'em', 'code'):
                while cap.count('</%s>' % tg) > cap.count('<%s>' % tg):
                    cap = cap.replace('</%s>' % tg, '', 1)
                while cap.count('<%s>' % tg) > cap.count('</%s>' % tg):
                    cap = cap + '</%s>' % tg
            alt = re.split(r'(?<=[.!?])\s', re.sub(r'<[^>]+>', '', cap).strip())[0][:160]
            H.append('<figure id="%s" class="pdf-fig"><img src="%s" width="%d" height="%d" alt="%s" loading="lazy"><figcaption><b>Figure %s</b> %s</figcaption></figure>' % (
                f['id'], f['src'], f['width'], f['height'], html.escape(alt, quote=True), f['num'], cap))
            continue
        if k == 'kicker' or k == 'skip':
            continue
        H.append('<p>%s</p>' % conv.inline_lines(b['lines']))
    flush_steps()
    if in_list:
        H.append('</%s>' % in_list)
    close_ch()
    return H


def main():
    cfgs = json.load(open(sys.argv[1]))
    key = sys.argv[2]
    out_dir = sys.argv[3]
    cfg = cfgs[key]
    conv = Converter(cfg, key, out_dir)
    els = conv.run()
    blocks = build_blocks(conv, els)
    body = render(conv, blocks)
    os.makedirs(os.path.join(out_dir, 'draft'), exist_ok=True)
    with open(os.path.join(out_dir, 'draft', cfg['slug'] + '.body.html'), 'w') as f:
        f.write('\n'.join(body))
    os.makedirs(os.path.join(out_dir, 'figlog'), exist_ok=True)
    with open(os.path.join(out_dir, 'figlog', cfg['slug'] + '.json'), 'w') as f:
        json.dump(conv.fig_log, f)
    print(cfg['slug'], 'blocks', len(blocks), 'figs', sum(1 for b in blocks if b['kind'] == 'fig'),
          'tables', sum(1 for b in blocks if b['kind'] == 'table'), 'boxes', sum(1 for b in blocks if b['kind'] == 'box'))


if __name__ == '__main__':
    main()
