import re,sys,html
s=open(sys.argv[1]).read()
body=s[s.index('<main'):]
lines=body.split('\n')
for i,l in enumerate(lines):
    m=re.match(r'\s*<(\w+)([^>]*)>',l)
    if not m: continue
    tag=m.group(1); attrs=m.group(2)
    t=html.unescape(re.sub(r'<[^>]+>',' ',l)); t=re.sub(r'\s+',' ',t).strip()
    if tag=='section': continue
    if tag in('h2','h3'): print(f'{i:4d} ## {t[:90]}'); continue
    if tag=='p' and len(t)>90 and 'class' not in attrs: print(f'{i:4d} p  {t[:70]}…'); continue
    extra=''
    if tag=='table': extra=' rows=%d'%l.count('<tr>')
    if tag=='div': extra=' '+re.findall(r'class="([^"]+)"',attrs)[0] if 'class' in attrs else ''
    w=int(sys.argv[2]) if len(sys.argv)>2 else 140
    print(f'{i:4d} {tag}{extra} {t[:w]}')
