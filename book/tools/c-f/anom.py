import re,sys,html
s=open(sys.argv[1]).read()
for m in re.finditer(r'<p>(.*?)</p>', s):
    t=html.unescape(re.sub('<[^>]+>','',m.group(1))).strip()
    if len(t)<45 or re.match(r'[a-z(]',t) :
        line=s[:m.start()].count('\n')+1
        print(line, repr(t[:100]))
