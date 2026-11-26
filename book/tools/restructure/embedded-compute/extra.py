import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html, _ = cut(html, 's-15-6')
    html, _ = cut(html, 's-15-7')
    html, removed = cut(html, 's-15-8')
    if removed:
        box = re.search(r'<div class="box detail"><span class="box-title">The whole guide in one paragraph</span>.*?</div>', removed, re.S)
        if box:
            i = html.find('<section id="s-15-5">')
            j = html.find('</section>', i) + len('</section>')
            html = html[:j] + '\n' + box.group(0).replace('The whole guide in one paragraph', 'The whole chapter in one paragraph') + html[j:]
    html = html.replace('<span class="box-title">Say it in a meeting</span>', '<span class="box-title">In short</span>')
    html = html.replace('<span class="num">1.4</span>What each role needs from this guide</h3>', '<span class="num">1.4</span>What each role needs to understand</h3>')
    html = html.replace('If you remember one chapter of this guide, make it this one.', 'If you remember one part of this chapter, make it this one.')
    html = html.replace('Colours follow the rest of the guide:', 'Colours follow the rest of the chapter:')
    html = html.replace('Everything in this guide exists to', 'Everything in this chapter exists to')
    html = html.replace('this guide', 'this chapter')
    # real-image pass 2026-11-14 (figures 2.1b and 2.3 come from insert/a1-a4)
    html = html.replace('<p>Each block has its own clock', '<p id="p-2-5-power">Each block has its own clock')
    html = html.replace('It has no external DRAM and needs none.</p>', "It has no external DRAM and needs none. An application processor's DRAM and flash are separate chips next to it, as the board photo in Figure 2.1b shows.</p>")
    return html
