import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    # glossary (nested h3 inside the cheat sheet) and sources become top-level G and R sections
    html, _ = cut(html, 'ch-glossary')
    html, _ = cut(html, 's-14-x5')
    return html


_patch0 = patch


def patch(html):  # noqa: F811  supplement (2026-11-13): colour science in ch-4, new chapter 14 (EOL); cheat sheet becomes 15
    html = _patch0(html)
    html = html.replace('<span class="num">4</span>Colour: CFA and Bayer</h2>',
                        '<span class="num">4</span>Colour: CFA, Bayer and colour science</h2>')
    html = html.replace('<span class="num">14</span>Bring-up, debugging and the cheat sheet</h2>',
                        '<span class="num">15</span>Bring-up, debugging and the cheat sheet</h2>')
    html = html.replace('<figcaption><b>Figure 14.1</b> <b>Bring-up order.',
                        '<figcaption><b>Figure 15.1</b> <b>Bring-up order.')
    html = html.replace('<b>Figure 14.1</b> — <b>Bring-up order.', '<b>Figure 15.1</b> — <b>Bring-up order.')
    return html
