import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html = html.replace("<span class=\"num\">14</span>Manager's corner and cheat sheet</h2>",
                        '<span class="num">14</span>Cheat sheet and review questions</h2>')
    html, _ = cut(html, 's-14-x4')          # glossary moves to ch-glossary
    # supplement chapters 14-19 (ids ch-dist ... ch-solvers) are inserted before it: the cheat sheet becomes 20
    html = html.replace('<span class="num">14</span>Cheat sheet and review questions</h2>',
                        '<span class="num">20</span>Cheat sheet and review questions</h2>')
    html = html.replace('Linear algebra, geometry, rotations, calculus, probability, optimization, signals and numerics</p>',
                        'Linear algebra, geometry, rotations, calculus, probability, optimization, signals and numerics; '
                        'distributions, information theory, validation statistics, Lie groups, automatic differentiation '
                        'and solvers in practice</p>')
    return html
