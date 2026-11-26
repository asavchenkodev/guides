import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut, find_section


SEE = ('<p class="see" id="see-16-1">The operators in this list are explained in depth, with real road images, in '
       '<a href="#ch-18">Chapter 18</a>.</p>')


def patch(html):
    # one-time moves from the imported cheat sheet (old s-18-3/s-18-4 lived inside ch-cheat); since 2026-11-13
    # s-18-* ids belong to Chapter 18, so only cut them while they are still inside the cheat sheet
    span = find_section(html, 'ch-cheat')
    for sid in ('s-18-3', 's-18-4'):          # common questions -> Q.1, further reading -> R
        s = find_section(html, sid)
        if span and s and span[0] < s[0] < span[1]:
            html, _ = cut(html, sid)
            span = find_section(html, 'ch-cheat')
    if 'id="see-16-1"' not in html:           # pointer from the 16.1 summary to Chapter 18
        a, b = find_section(html, 's-16-1')
        i = html.rindex('</section>', a, b)
        html = html[:i] + SEE + '\n' + html[i:]
    return html
