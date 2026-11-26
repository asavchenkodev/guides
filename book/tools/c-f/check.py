import sys, json, re, html, pymupdf, collections
cfgs = json.load(open(sys.argv[1])); key = sys.argv[2]; c = cfgs[key]
body = open(sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else f"/tmp/claude-0/work/out/draft/{c['slug']}.body.html").read()
txt = html.unescape(re.sub(r'<[^>]+>', ' ', body))
norm = lambda s: re.sub(r'[\W_]+', '', s).lower()
T = norm(txt)
doc = pymupdf.open(c['pdf'])
sizes = collections.Counter()
for p in doc:
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']: sizes[round(s['size'], 1)] += len(s['text'])
bs = sizes.most_common(1)[0][0]
miss = []
for pn, p in enumerate(doc):
    if pn in c.get('skip_pages', []): continue
    H = p.rect.height
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            sz = max(s['size'] for s in l['spans'])
            if l['bbox'][1] < c.get('header_y', 40) or l['bbox'][3] > H - c.get('footer_h', 30): continue
            n = norm(t)
            if len(n) < 6: continue
            if n not in T and sz >= bs - 0.45:
                miss.append((pn, round(sz, 1), t[:90]))
print(key, 'missing body lines:', len(miss))
for m in miss[:int(sys.argv[4]) if len(sys.argv) > 4 else 25]: print('  ', m)
