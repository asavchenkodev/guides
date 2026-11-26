import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html, removed = cut(html, 's-13-3')
    if removed:
        box = re.search(r'<div class="box talk"><span class="box-title">Closing talk track</span>.*?</div>', removed, re.S)
        if box:
            i = html.find('<section id="s-13-2">')
            j = html.find('</section>', i) + len('</section>')
            html = html[:j] + '\n' + box.group(0) + html[j:]
    html = html.replace('<h2><span class="num">13</span>Talking about it</h2>',
                        '<h2><span class="num">13</span>Cheat sheet: key numbers and design questions</h2>')
    html = re.sub(r'<p class="lead">A reference you can open before a customer meeting.*?</p>',
                  '<p class="lead">The numbers that describe a camera-display system and the questions that expose risks early in a design. The glossary and self-check questions follow at the end of the chapter.</p>', html, flags=re.S)
    html = html.replace('<p>Short spoken answers for reviews and customer meetings. Each one fits in about thirty seconds; the chapters above hold the detail.</p>',
                        '<p class="lead">Short model answers first, then common myths, then questions that check understanding with why and what if.</p>')
    html = html.replace('The most useful thing to carry into a customer meeting is', 'The most useful thing to carry into a design review is')
    # AR/HMI 2026-11-13: chapters 13 (ch-ar) and 14 (ch-hmi) are inserted before the cheat sheet (id ch-13 kept)
    html = html.replace('<h2><span class="num">13</span>Cheat sheet: key numbers and design questions</h2>',
                        '<h2><span class="num">15</span>Cheat sheet: key numbers and design questions</h2>')
    html = html.replace('<span class="num">13.1</span>The KPIs', '<span class="num">15.1</span>The KPIs')
    html = html.replace('<span class="num">13.2</span>Questions that expose', '<span class="num">15.2</span>Questions that expose')
    html = html.replace('display controllers, Wayland and NullWS, asynchronous pipelines and debugging.</p>',
                        'display controllers, Wayland and NullWS, asynchronous pipelines and debugging, then AR overlays and head-up displays and how the HMI and safety-relevant content share a display.</p>')
    see = '<p class="see" id="see-6-4-vulkan">A Vulkan introduction for OpenGL ES programmers, with a frame compared call by call, is in <a href="gles-surround-view.html#ch-35">GPU programming for surround view 35</a>.</p>'
    if 'id="see-6-4-vulkan"' not in html:
        i = html.find('<section id="s-6-4">')
        j = html.find('</section>', i)
        html = html[:j] + see + '\n' + html[j:]
    return html
