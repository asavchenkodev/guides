import pymupdf,sys,collections
doc=pymupdf.open(sys.argv[1]); mn=float(sys.argv[2]) if len(sys.argv)>2 else 10.5
ex=collections.defaultdict(list)
for pn,p in enumerate(doc):
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            sz=max(s['size'] for s in l['spans']); t=''.join(s['text'] for s in l['spans']).strip()
            if sz>=mn and t: ex[(round(sz,1),'%06x'%l['spans'][0]['color'])].append((pn,round(l['bbox'][0]),t[:60]))
for k in sorted(ex,key=lambda k:-k[0]):
    v=ex[k]; print(k,len(v), v[:3], v[-2:])
