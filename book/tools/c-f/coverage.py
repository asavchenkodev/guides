import pymupdf, re, sys, json, html
key, slug = sys.argv[1], sys.argv[2]
cfg = json.load(open(sys.path[0] + '/cfg.json'))[key]
d = pymupdf.open(cfg['pdf'])
h = open('book/ch/%s.html' % slug).read()
h = re.sub(r'<figure.*?</figure>', lambda m: re.sub(r'<img[^>]*>', '', m.group(0)), h, flags=re.S)
norm = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())
ht = norm(html.unescape(re.sub('<[^>]+>', ' ', h)))
figs = json.load(open('out/figlog/%s.json' % slug))
rec = json.load(open('book/figlog-recrop.json'))
regions = {}
for f in figs:
    regions.setdefault(f['page'], {})[f['id']] = f['rect']
for k, v in rec.items():
    sl, fid = k.split('/')
    if sl == slug:
        for pg in regions.values(): pg.pop(fid, None)
        regions.setdefault(v['page'], {})[fid] = v['rect']
# a figure that a fix script removed from the HTML no longer counts
for pg in regions.values():
    for fid in list(pg):
        if 'id="%s"' % fid not in h and '%s.png' % fid not in h: pg.pop(fid)
def in_fig(pn, bb):
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    return any(r[0] - 2 <= cx <= r[2] + 2 and r[1] - 2 <= cy <= r[3] + 2 for r in regions.get(pn, {}).values())
miss = []
for p in d:
    if p.number in cfg.get('skip_pages', []): continue
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if l['bbox'][1] < cfg.get('header_y', 30) or l['bbox'][3] > p.rect.height - cfg.get('footer_h', 30): continue
            if in_fig(p.number, l['bbox']): continue
            n = norm(t)
            if len(n) >= 20 and (n[:20] not in ht or n[-20:] not in ht):
                miss.append((p.number, round(l['bbox'][1]), t))
for m in miss: print(*m)
print('missing lines:', len(miss), file=sys.stderr)
