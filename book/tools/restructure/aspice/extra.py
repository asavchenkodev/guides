import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html, _ = cut(html, 's-13-3')
    html = html.replace('<h2><span class="num">0</span>How to use this guide</h2>\n<p>Automotive SPICE',
                        '<h2><span class="num">0</span>Overview</h2>\n<p class="lead">Automotive SPICE')
    html = html.replace('This guide translates the generic statements', 'This chapter translates the generic statements')
    html = html.replace('<p class="see"><em>Reading order:</em> read chapters 1–3 once to build the mental model, then use chapters 4–9 as the per-process reference before your interviews.</p>',
                        '<p>Sections 1–3 build the mental model; sections 4–9 are a per-process reference.</p>')
    html = html.replace('so you can find things quickly during preparation:', 'so you can find things quickly:')
    html = re.sub(r'(<span class="num">3</span>)Reference project used in this guide</h2>', r'\1The running example: a front camera for driver assistance</h2>', html)
    html = html.replace('<span class="num">12</span>Assessment day: how to defend your process</h2>', '<span class="num">12</span>How an assessment runs, and how to take part</h2>')
    html = html.replace('<span class="num">12.3</span>Conducting yourself in the interview</h3>', '<span class="num">12.3</span>Answering in assessment interviews</h3>')
    html = html.replace('<span class="num">12.4</span>A question bank to rehearse</h3>', '<span class="num">12.4</span>Typical assessor questions</h3>')
    html = html.replace('<span class="box-title">Personal preparation checklist</span>', '<span class="box-title">Preparation checklist</span>')
    html = html.replace('<h2><span class="num">13</span>Quick reference</h2>', '<h2><span class="num">13</span>Cheat sheet and version mapping</h2>')
    html = re.sub(r'<p class="lead">One page per need: the cheat sheet to read the evening before,.*?</p>',
                  '<p class="lead">The six SWE processes and Level 2 on one page, and the 3.1 → 4.0 mapping for programmes still using the older model. The glossary follows at the end of the chapter.</p>', html, flags=re.S)
    html = re.sub(r'<p>Questions an assessor typically asks for each SWE process, with answers that earn a good rating\..*?</p>',
                  '<p class="lead">Questions an assessor typically asks for each SWE process, with model answers that point to evidence: open the tool, show the trace, name the record. Section 12.4 lists more typical questions; the last group checks understanding with why and what if.</p>', html, flags=re.S)
    html = html.replace('this guide', 'this chapter').replace('This guide', 'This chapter')
    html = re.sub(r'\bthe guide\b', 'the chapter', html)
    return html
