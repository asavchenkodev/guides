import re,sys
s=open(sys.argv[1]).read()
def plain(t): return ' '.join(re.sub('<[^>]+>',' ',t).split())
for m in re.finditer(r'<div class="cards">((?:(?!<div class="cards">).)*?)</div></div>', s, re.S):
    n=m.group(1).count('class="card"'); t=plain(m.group(1))
    if len(t)/n<40: print('CARDS-short', n, t[:100])
for m in re.finditer(r'<p><strong>([^<]{1,40})</strong>:?</p>', s): print('BOLD-P', m.group(1))
for m in re.finditer(r'<div class="box note">(.{0,100})', s): print('NOTE', plain(m.group(1))[:90])
for m in re.finditer(r'<td></td>', s): print('EMPTY-TD', plain(s[max(0,m.start()-120):m.start()])[-60:])
for m in re.finditer(r'<table class="rows"><tbody>(.*?)</tbody></table>', s, re.S):
    if m.group(1).count('<tr>')<=2: print('ROWS-small', plain(m.group(1))[:100])
for m in re.finditer(r'<section id="s-[^"]*">\s*<h3>(.*?)</h3>\s*</section>', s): print('EMPTY-SEC', plain(m.group(1)))
for m in re.finditer(r'<h[234]>(?:(?!</h).)*</h[234]>', s):
    if 'class="num"' not in m.group(0) and '<h4>' not in m.group(0): print('NONUM', plain(m.group(0)))
