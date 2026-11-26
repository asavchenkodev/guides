import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html, _ = cut(html, 's-C-1')
    html, _ = cut(html, 's-C-2')
    html = html.replace('<span class="num">C</span>Quick reference</h2>', '<span class="num">C</span>Cheat sheet: quick reference</h2>')
    html = html.replace('<span class="box-title">Say it to a customer</span>', '<span class="box-title">In short</span>')
    html = html.replace('<h2><span class="num">13</span>Talking to customers</h2>', '<h2><span class="num">13</span>Explaining standards briefly</h2>')
    html = re.sub(r'<p class="lead">You rarely have time to explain a standard in full\..*?</p>',
                  '<p class="lead">A standard rarely gets explained in full. Here are short, accurate one-sentence explanations and advice on presenting standards to a non-specialist audience; common myths and practical questions follow in the self-check section.</p>', html, flags=re.S)
    html = html.replace('<th>Elevator pitch</th>', '<th>In one sentence</th>')
    html = html.replace('<span class="num">Q.1</span>Myths to correct (politely)</h3>', '<span class="num">Q.1</span>Common myths</h3>')
    html = html.replace('<span class="num">Q.2</span>Tough customer questions</h3>', '<span class="num">Q.2</span>Questions from practice</h3>')
    html = html.replace('<span class="level">Customer</span>', '<span class="level">Practice</span>')
    html = html.replace('this guide', 'this chapter').replace('This guide', 'This chapter')
    return renumber_l4(html)


def renumber_l4(html):
    """Chapter 12 (Level 4 law, id ch-l4) was inserted on 2026-11-19: old chapters 12 and 13 show as 13 and 14.
    Ids (ch-12, s-12-*, f-12-1, ch-13, s-13-*) are kept so marks stay attached. Idempotent."""
    from apply import find_section
    for sid, old, new in (('ch-13', '13', '14'), ('ch-12', '12', '13')):
        span = find_section(html, sid)
        if not span:
            continue
        a, b = span
        sec = html[a:b]
        sec = re.sub(r'<span class="num">%s(\.\d+)?</span>' % old, lambda m: '<span class="num">%s%s</span>' % (new, m.group(1) or ''), sec)
        sec = re.sub(r'<b>Figure %s\.(\d+)</b>' % old, r'<b>Figure %s.\1</b>' % new, sec)
        if sid == 'ch-13':
            sec = sec.replace('(Figure 12.1)', '(Figure 13.1)')
        html = html[:a] + sec + html[b:]
    return html
