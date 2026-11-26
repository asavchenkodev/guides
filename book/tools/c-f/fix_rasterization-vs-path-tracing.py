#!/usr/bin/env python3
"""Hand fixes for rasterization-vs-path-tracing.html (run after fix_common.py)."""
import re, sys
from fix_lib import *

path = sys.argv[1]
s = open(path).read()

# 11: numbered workflow inside a note box -> titled practice box with a list
s = sub_block(s, r'<div class="box note"><p><strong>Recommended workflow</strong></p><p>(.*?)</p>((?:<p><strong>\d</strong>\..*?</p>)+)</div>',
              lambda m: '<div class="box practice"><span class="box-title">Recommended workflow</span><p>%s</p><ol>%s</ol></div>'
                        % (m.group(1), ''.join('<li>%s</li>' % x.strip() for x in re.findall(r'<p><strong>\d</strong>\.(.*?)</p>', m.group(2), re.S))))

# 12: talking points are already questions with answers -> interview chapter
m = re.search(r'<section class="chapter" id="ch-12">\s*<h2><span class="num">12</span>Talking points and common questions</h2>(.*?)(<div class="box detail"><span class="box-title">One-liners.*?</div>)\s*</section>', s, re.S)
qs = re.findall(r'<h4>(.*?)</h4>\s*((?:<p>.*?</p>\s*)+)', m.group(1), re.S)
s = s.replace(m.group(0), '<section class="chapter interview" id="ch-interview">\n<h2><span class="num">Q</span>Self-check questions</h2>\n'
              + '<p>The questions that come up when simulation results are discussed with customers, safety assessors and perception teams.</p>\n'
              + '\n'.join(details(q, a.strip(), 'Common') for q, a in qs) + '\n' + m.group(2) + '\n</section>', 1)

# sources live inside the glossary appendix
s = s.replace('<section id="s-13-1">\n<h3><span class="num">13.1</span>', '<section id="s-G-1">\n<h3><span class="num">G.1</span>', 1)

open(path, 'w').write(s)
print('fixed', path)
