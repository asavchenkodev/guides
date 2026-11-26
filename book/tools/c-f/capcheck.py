import pymupdf, re, sys, json, html
key, slug = sys.argv[1], sys.argv[2]
cfg = json.load(open(sys.path[0] + '/cfg.json'))[key]
d = pymupdf.open(cfg['pdf'])
h = open('book/ch/%s.html' % slug).read()
norm = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())
caps = {m.group(1): norm(html.unescape(re.sub('<[^>]+>', '', m.group(2)))) for m in re.finditer(r'<figure id="([^"]+)".*?<figcaption>(.*?)</figcaption>', h, re.S)}
for p in d:
    L = sorted([(l['bbox'], ''.join(s['text'] for s in l['spans']), l['spans'][0]['size'])
                for b in p.get_text('dict')['blocks'] for l in b.get('lines', []) if l['spans']], key=lambda x: (x[0][1], x[0][0]))
    for i, (bb, t, sz) in enumerate(L):
        if not t.startswith('Figure'): continue
        last = bb
        for bb2, t2, sz2 in L[i + 1:]:
            if abs(bb2[0] - bb[0]) < 3 and 0 <= bb2[1] - last[3] < 5 and abs(sz2 - sz) < 0.3:
                t += ' ' + t2; last = bb2
            elif bb2[1] > last[3] + 5:
                break
        t = t.strip()
        m = re.match(r'Figure\s+([\dA-Z]+(?:[.\-]\d+)*)', t)
        if not m: continue
        fid = 'f-' + m.group(1).replace('.', '-')
        if fid not in caps:
            print('NO FIG', fid, t[:60]); continue
        n = norm(t)
        if n[-25:] not in caps[fid]:
            print('TRUNC', fid, '| pdf end:', t[-70:])
