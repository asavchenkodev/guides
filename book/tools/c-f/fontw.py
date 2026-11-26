import pymupdf,sys,collections,statistics
doc=pymupdf.open(sys.argv[1])
w=collections.defaultdict(lambda: collections.defaultdict(list))  # font -> char -> list
cnt=collections.Counter(); sizes=collections.defaultdict(collections.Counter)
for p in doc:
    for b in p.get_text('rawdict')['blocks']:
        for l in b.get('lines',[]):
            for s in l['spans']:
                f=s['font']; 
                for c in s['chars']:
                    ch=c['c']
                    if ch.isalnum():
                        w[f][ch].append((c['bbox'][2]-c['bbox'][0])/s['size'])
                cnt[f]+=len(s['chars']); sizes[f][round(s['size'],1)]+=len(s['chars'])
base=collections.defaultdict(list)
top=[f for f,_ in cnt.most_common(4)]
for f in top:
    for ch,v in w[f].items(): base[ch]+=v
bm={ch:statistics.median(v) for ch,v in base.items()}
for f,n in cnt.most_common(60):
    rs=[statistics.median(v)/bm[ch] for ch,v in w[f].items() if ch in bm and bm[ch]>0]
    if rs: print(f[:22],n,round(statistics.median(rs),3),dict(sizes[f].most_common(3)))
