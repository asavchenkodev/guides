#!/usr/bin/env python3
"""Hand fixes for embedded-compute.html (run after fix_common.py)."""
import html, json, re, sys
from fix_lib import *

path = sys.argv[1]
s = open(path).read()
PDF = json.load(open(sys.path[0] + '/cfg.json'))['emb']['pdf']
IMG = '../img/embedded-compute/'

# chapter numbers the converter could not read; their subtitle came out as a one-row table
for n in ('9', '13', '15'):
    s = s.replace('id="ch-X%s"' % n, 'id="ch-%s"' % n).replace('<span class="num">X%s</span>' % n, '<span class="num">%s</span>' % n)
    s = re.sub(r'(<h2><span class="num">%s</span>[^<]*</h2>)\s*<table class="rows"><tbody><tr><th scope="row"><strong>\d+</strong></th><td>(.*?)</td></tr></tbody></table>' % n,
               r'\1\n<p>\2</p>', s)
# chapter subtitle line + lead -> one lead paragraph that starts with the subtitle in bold
s = re.sub(r'(</h2>)\s*<p>([^<]{5,140}?)\.?</p>\s*<p class="lead">', r'\1\n<p class="lead"><strong>\2.</strong> ', s)


def body(sid, new):
    """replace everything after the h3 of section sid up to its first nested section / end"""
    global s
    m = re.search(r'(<section id="%s">\s*<h3>.*?</h3>)(.*?)(</section>)' % sid, s, re.S)
    s = s[:m.start()] + m.group(1) + '\n' + new + '\n' + m.group(3) + s[m.end():]


def fig(fid, page, rect, caption_title, caption_rest=''):
    global s
    s = recrop(s, path, PDF, page, rect, fid)
    w, h = round((rect[2] - rect[0]) * 1.333), round((rect[3] - rect[1]) * 1.333)
    return ('<figure id="%s" class="pdf-fig"><img src="%s%s.png" width="%d" height="%d" alt="%s" loading="lazy">'
            '<figcaption><b>Figure %s</b> <strong>%s</strong>.%s</figcaption></figure>'
            % (fid, IMG, fid, w, h, html.escape(caption_title), fid[2:].replace('-', '.'), caption_title, caption_rest))


# 4.2, 13.1, 13.5: text column with a figure beside it was read as a card grid
body('s-4-2', pdf_html('emb', 12, (45, 70, 306, 330)) + '\n' + fig('f-4-3', 12, (310, 68, 547, 226), 'SRAM and DRAM cells', ' Simplified.'))
body('s-13-1', pdf_html('emb', 50, (45, 262, 318, 505)) + '\n' + fig('f-13-1', 50, (322, 262, 547, 388), 'Bayer mosaic and demosaicing'))
body('s-13-5', pdf_html('emb', 52, (45, 215, 312, 430)) + '\n' + fig('f-13-5', 52, (322, 210, 547, 352), 'NV12 layout'))

# 4.1: the pyramid's labels were read as a table and the crop split across figures 4.1 / 4.2
s = sub_block(s, r'(<section id="s-4-1">.*?</p>\s*)<table>.*?</table>\s*', r'\1')
s = recrop(s, path, PDF, 11, (45, 324, 550, 480), 'f-4-1')
s = recrop(s, path, PDF, 11, (45, 512, 550, 657), 'f-4-2')

# 7.2: last row of the synchronisation table
s = sub_block(s, r'</tbody></table>\s*<div class="box note"><p><strong>Critical section</strong></p></div>\s*<div class="box note"><p>(.*?)</p></div>\s*<div class="box note"><p>(.*?)</p></div>',
              r'<tr><td><strong>Critical section</strong></td><td>\1</td><td>\2</td></tr></tbody></table>')

# 10.3: the intrinsic-name anatomy figure lost its big label and side panel
s = sub_block(s, r'<pre><code>\s*vqrshrun_n_s16.*?</pre>\s*<div class="box note"><p><strong>Other common letters</strong>.*?</div>\s*(?=<figure id="f-10-4")', '')
s = recrop(s, path, PDF, 38, (60, 612, 550, 690), 'f-10-4')

# 11.6: two columns split over a page break
left = pdf_html('emb', 42, (45, 745, 300, 805)) + pdf_html('emb', 43, (45, 40, 300, 200))
right = pdf_html('emb', 42, (300, 745, 550, 805)) + pdf_html('emb', 43, (300, 40, 550, 221))
fixl = lambda x: re.sub(r'</(ol|ul)>\s*<\1>', '', x)
s = sub_block(s, r'<div class="cards"><div class="card"><b>A reliable workflow</b>.*?</div></div>\s*<div class="cards">.*?</div></div>',
              lambda m: '<div class="cards"><div class="card"><b>A reliable workflow</b>' + fixl(left.replace('<p><strong>A reliable workflow</strong></p>', ''))
                        + '</div><div class="card"><b>Classic bugs</b>' + fixl(right.replace('<p><strong>Classic bugs</strong></p>', '')) + '</div></div>')

# 15.7 glossary paragraph soup -> dl.glossary
m = section(s, 's-15-7')
items = re.findall(r'<strong>([^<]+)</strong>\s*—\s*(.*?)(?=\s*<strong>|</p>)', m.group(0), re.S)
seen, dl = set(), ['<dl class="glossary">']
for t, d in items:
    i = gl_slug(t)
    while i in seen:
        i += '-2'
    seen.add(i)
    dl.append('<dt id="%s">%s</dt><dd>%s</dd>' % (i, t.strip(), d.strip()))
dl.append('</dl>')
s = s.replace(m.group(0), re.sub(r'<div class="cards">.*</div></div>', lambda x: '\n'.join(dl), m.group(0), flags=re.S), 1)

# 15.6 questions -> interview chapter
m = section(s, 's-15-6')
qs = re.findall(r'<tr><td><strong>(.*?)</strong></td><td>(.*?)</td></tr>', m.group(0), re.S)
s = s.replace(m.group(0), re.sub(r'(<h3>.*?</h3>).*(</section>)', lambda x: x.group(1) + '\n<p>The questions engineers, managers and customers ask most often about compute platforms, with short, accurate answers, are collected in <a href="#s-q-1">Q.1</a> at the end of the chapter.</p>\n' + x.group(2), m.group(0), flags=re.S), 1)
s = add_interview(s, [('Core questions', [(q, '<p>%s</p>' % a, 'Common') for q, a in qs])], before=r'</main>')

open(path, 'w').write(s)
print('fixed', path)
