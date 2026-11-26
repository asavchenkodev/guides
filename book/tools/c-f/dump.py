import pymupdf,sys
doc=pymupdf.open(sys.argv[1]); pn=int(sys.argv[2])
p=doc[pn]
print('PAGE',pn,p.rect)
for d in p.get_drawings():
    r=d['rect']
    if d.get('fill') and r.width>30 and r.height>10:
        print('FILL',[round(x) for x in r],d['fill'],len(d['items']))
for b in p.get_text('dict')['blocks']:
    if b['type']==1: print('IMG',[round(x) for x in b['bbox']]); continue
    for l in b['lines']:
        s=' | '.join(f"[{sp['font'][:14]} {sp['size']:.1f} #{sp['color']:06x}]{sp['text']}" for sp in l['spans'])
        print([round(x) for x in l['bbox']],s[:220])
