import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html = html.replace('<p class="lead">If you only read one page, read this one. Everything else in the document expands on these points, with diagrams and numbers you can reuse in presentations.</p>',
                        '<p class="lead">The main points of the chapter on one page; the sections that follow expand them with diagrams and numbers.</p>')
    html = html.replace('<span class="box-title">The 20-second explanation for a customer</span>', '<span class="box-title">The short explanation</span>')
    html, _ = cut(html, 's-G-1')
    if '<section id="s-q-1">' not in html:
        html = re.sub(r'(<h2><span class="num">Q</span>Self-check questions</h2>\s*)<p>The questions that come up when simulation results are discussed with customers, safety assessors and perception teams\.</p>\s*(.*?)(</section>\s*<section class="chapter" id="ch-glossary">)',
                      lambda m: m.group(1) + '<p class="lead">Short model answers first, then questions that check understanding with why and what if.</p>\n<section id="s-q-1">\n<h3><span class="num">Q.1</span>Core questions</h3>\n' + m.group(2) + '</section>\n' + m.group(3),
                      html, flags=re.S)
    html = html.replace('<span class="level">Common</span>', '<span class="level">Basic</span>')
    return html
