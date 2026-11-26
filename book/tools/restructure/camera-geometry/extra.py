import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html = re.sub(r'<p class="see">Reading paths:[^<]*</p>\s*', '', html)      # per-role reading paths
    html, _ = cut(html, 's-0-x2')                                               # "three readers, three paths"
    html = html.replace('<h2>What this guide is, and how to use it</h2>', '<h2>Overview and key numbers</h2>')
    html = html.replace('This guide explains the whole chain', 'This chapter explains the whole chain')
    html = html.replace('produced specifically for this guide', 'produced specifically for this chapter')
    html, _ = cut(html, 'ch-glossary')                                          # nested 11.3, now chapter G
    html = re.sub(r'<div class="box note"><span class="box-title">ABOUT THIS DOCUMENT</span>.*?</div>\s*', '', html, flags=re.S)
    # real images (2026-11-14, tools/write/camera-geometry/images/make_real.py); guarded so re-runs are no-ops
    for old, new in [
        ('not an artist\'s impression.', 'not an artist\'s impression. Figures 10a, 12a and 21a add real camera images for comparison.'),
        ('(different bumpers, towbars, mirror shapes).', '(different bumpers, towbars, mirror shapes). Figure 10a shows both effects in a real fisheye frame.'),
        ('because the optimiser fits the wrong target perfectly.', 'because the optimiser fits the wrong target perfectly. Figure 12a shows corner detection on real images.'),
        ('its orientation (Figure 21):', 'its orientation (Figure 21, and Figure 21a for a real camera):'),
    ]:
        if new not in html:
            html = html.replace(old, new, 1)
    return html
