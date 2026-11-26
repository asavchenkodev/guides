#!/usr/bin/env python3
"""Hand fixes for standards-regulations.html (run after fix_common.py)."""
import json, re, sys
from fix_lib import *

path = sys.argv[1]
s = open(path).read()
PDF = json.load(open(sys.path[0] + '/cfg.json'))['std']['pdf']

# figures whose labels were lifted out as cards / boxes: re-crop whole figure, drop the fragments
s = recrop(s, path, PDF, 3, (45, 366, 550, 518), 'f-1-3')
s = sub_block(s, r'<div class="cards"><div class="card"><b>“What if it breaks\?”</b>.*?</div></div>\s*(?=<figure id="f-1-3")', '')
s = recrop(s, path, PDF, 5, (45, 596, 550, 734), 'f-2-1')
s = sub_block(s, r'<div class="cards"><div class="card"><b>10 → ASIL D</b>.*?</div></div>\s*(?=<figure id="f-2-1")', '')
s = recrop(s, path, PDF, 16, (45, 436, 550, 560), 'f-5-1')
s = sub_block(s, r'(?:<div class="box note"><p><strong>[^<]*</strong></p></div>\s*){3}(?=<figure id="f-5-1")', '')

s = recrop(s, path, PDF, 22, (45, 112, 550, 210), 'f-7-2')
s = sub_block(s, r'<div class="cards"><div class="card"><b>100 km/h</b>.*?</div></div>\s*(?=<figure id="f-7-2")', '')

# 1.5: the UN regulations text landed in a separate untitled card
s = sub_block(s, r'<div class="card"><b>UN regulations</b></div>(<div class="card"><b>US FMVSS</b>.*?</div>)<div class="card">(<p><strong>“UN R152.*?</p>)</div>',
              r'<div class="card"><b>UN regulations</b>\2</div>\1')

# 10.1: capability-level chart was not found as a figure (its caption sat inside the grid)
s = recrop(s, path, PDF, 28, (45, 522, 296, 664), 'f-10-2')
s = sub_block(s, r'<div class="cards"><div class="card"><b>innovating</b></div><div class="card"><b>What assessors look for in MLE</b>(<ul>.*?</ul>)</div>.*?</div></div>\s*<table class="rows"><tbody><tr><th scope="row">requirement\.</th>.*?</table>',
              r'<figure id="f-10-2" class="pdf-fig"><img src="../img/standards-regulations/f-10-2.png" width="335" height="189" alt="Capability levels." loading="lazy">'
              r'<figcaption><b>Figure 10.2</b> <strong>Capability levels</strong>. CL2 (planned, monitored, work products controlled) is the usual OEM entry requirement.</figcaption></figure>\n'
              r'<div class="box practice"><span class="box-title">What assessors look for in MLE</span>\1</div>')

# C.1 glossary table -> dl.glossary (tooltips)
s = table_to_glossary(s, 's-C-1')

# 13.2 myths + 13.3 tough questions -> interview chapter after chapter 13
m2, m3 = section(s, 's-13-2'), section(s, 's-13-3')
_, myths = qa_pairs(m2.group(0))
_, tough = qa_pairs(m3.group(0))
box = re.search(r'<div class="box detail"><span class="box-title">Presenting standards.*?</div>', tough[-1][1], re.S).group(0)
tough[-1] = (tough[-1][0], tough[-1][1].replace(box, '').replace('</section>', '').strip())
myths[-1] = (myths[-1][0], myths[-1][1].replace('</section>', '').strip())
s = s.replace(m3.group(0), '', 1)
s = s.replace(m2.group(0), '<section id="s-13-2">\n<h3><span class="num">13.2</span>Presenting standards to a non-specialist audience</h3>\n'
              + re.sub(r'<div class="box detail"><span class="box-title">[^<]*</span>(.*)</div>$', r'\1', box, flags=re.S)
              + '\n<p>Common myths and the tough questions customers ask are collected as practice questions in the self-check section below.</p>\n</section>', 1)
s = add_interview(s, [('Myths to correct (politely)', [(q, a, 'Myth') for q, a in myths]),
                      ('Tough customer questions', [(q, a, 'Customer') for q, a in tough])],
                  before=r'<section class="chapter" id="ch-C"')

open(path, 'w').write(s)
print('fixed', path)
