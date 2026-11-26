"""Small helpers for the hand-written chapter figures (inline SVG for figure.paper).

Figures are drawn for a white page (figure.paper keeps them on white in dark mode), with the same
palette as the converted chapters: navy text, teal accent, red for errors, amber for waiting.
"""
from html import escape

FONT = "Inter, system-ui, sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"
C = {
    'ink': '#1f3a5f', 'muted': '#5b6678', 'line': '#b7c0cc', 'paper': '#ffffff',
    'teal': '#0f8b8d', 'teal_d': '#0b6466', 'teal_bg': '#e9f5f5',
    'navy_bg': '#eaf0f8', 'grey_bg': '#f3f6f9',
    'red': '#c4473a', 'red_bg': '#fbeceb',
    'amber': '#d48a1e', 'amber_d': '#9a5c08', 'amber_bg': '#fdf4e6',
    'green': '#3f8f4a', 'green_d': '#2f6e37', 'green_bg': '#f1f6ee',
    'violet': '#6a55c2', 'violet_bg': '#efecfa',
}
# segment kinds for timelines: fill, stroke, text colour
KIND = {
    'run':   (C['teal_bg'], C['teal'], C['teal_d']),
    'work':  (C['navy_bg'], C['ink'], C['ink']),
    'wait':  (C['amber_bg'], C['amber'], C['amber_d']),
    'bad':   (C['red_bg'], C['red'], C['red']),
    'ok':    (C['green_bg'], C['green'], C['green_d']),
    'idle':  (C['grey_bg'], C['line'], C['muted']),
    'lock':  (C['violet_bg'], C['violet'], C['violet']),
}
ARROWS = {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'k': C['ink'], 'g': C['green'], 'm': C['amber']}


def f(v):
    return ('%.1f' % v).rstrip('0').rstrip('.') if isinstance(v, float) else str(v)


class Svg:
    def __init__(self, w, h, fid, label='', svg_id=None, cls=None):
        self.w, self.h, self.fid, self.label = w, h, fid, label
        self.svg_id, self.cls = svg_id, cls
        self.out = []

    # ---- primitives
    def raw(self, s):
        self.out.append(s)

    def rect(self, x, y, w, h, fill=C['grey_bg'], stroke=C['line'], sw=0.9, rx=4, extra=''):
        self.out.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{rx}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{sw}"{extra}/>')

    def text(self, x, y, s, size=7, weight=400, anchor='middle', fill=C['ink'], mono=False, italic=False):
        fam = MONO if mono else FONT
        it = ' font-style="italic"' if italic else ''
        wt = f' font-weight="{weight}"' if weight != 400 else ''
        self.out.append(f'<text x="{f(x)}" y="{f(y)}" text-anchor="{anchor}" font-family="{fam}"{wt}{it} '
                        f'font-size="{size}" fill="{fill}">{escape(s, quote=False)}</text>')

    def lines(self, x, y, rows, size=7, lh=None, **kw):
        lh = lh or size * 1.35
        for i, r in enumerate(rows):
            self.text(x, y + i * lh, r, size=size, **kw)

    def line(self, x1, y1, x2, y2, color=C['muted'], sw=1.0, arrow=None, dash=None, start_arrow=False):
        m = ''
        if arrow:
            m = f' marker-end="url(#{self.fid}-ah{arrow})"'
            if start_arrow:
                m += f' marker-start="url(#{self.fid}-ah{arrow})"'
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.out.append(f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="{color}" '
                        f'stroke-width="{sw}"{d}{m}/>')

    def path(self, d, color=C['muted'], sw=1.0, fill='none', arrow=None, dash=None):
        m = f' marker-end="url(#{self.fid}-ah{arrow})"' if arrow else ''
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.out.append(f'<path d="{d}" stroke="{color}" stroke-width="{sw}" fill="{fill}"{da}{m}/>')

    def circle(self, cx, cy, r, fill=C['paper'], stroke=C['ink'], sw=0.9):
        self.out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def g(self, step=None, extra=''):
        s = f' data-step="{step}"' if step is not None else ''
        self.out.append(f'<g{s}{extra}>')

    def end(self):
        self.out.append('</g>')

    # ---- composites
    def box(self, x, y, w, h, title=None, rows=(), kind='idle', size=7, tsize=None, rx=4, align='middle', sw=0.9):
        fill, stroke, tc = KIND[kind]
        self.rect(x, y, w, h, fill, stroke, sw=sw, rx=rx)
        n = (1 if title else 0) + len(rows)
        tsize = tsize or size + 0.8
        lh = size * 1.35
        total = (tsize * 1.3 if title else 0) + len(rows) * lh
        cy = y + h / 2 - total / 2 + (tsize if title else size) * 0.85
        cx = x + w / 2 if align == 'middle' else x + 6
        if title:
            self.text(cx, cy, title, size=tsize, weight=700, fill=tc, anchor=align)
            cy += tsize * 1.3
        for r in rows:
            self.text(cx, cy, r, size=size, fill=C['muted'] if title else tc, anchor=align)
            cy += lh

    def render(self):
        defs = ''.join(
            f'<marker id="{self.fid}-ah{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>' for k, c in ARROWS.items())
        sid = f' id="{self.svg_id}"' if self.svg_id else ''
        cls = f' class="{self.cls}"' if self.cls else ''
        return (f'<svg xmlns="http://www.w3.org/2000/svg"{sid}{cls} viewBox="0 0 {self.w} {self.h}" role="img" '
                f'aria-label="{escape(self.label)}"><defs>{defs}</defs>' + ''.join(self.out) + '</svg>')


class Timeline:
    """Horizontal lanes (threads, cores, engines) with time running left to right."""

    def __init__(self, svg, lanes, x0=70, y0=20, lane_h=22, gap=8, t0=0.0, t1=10.0, x1=None, label_w=None):
        self.s, self.lanes = svg, lanes
        self.x0, self.y0, self.lh, self.gap = x0, y0, lane_h, gap
        self.t0, self.t1 = t0, t1
        self.x1 = x1 if x1 is not None else svg.w - 10
        for i, name in enumerate(lanes):
            y = self.y(i)
            svg.line(self.x0, y + lane_h / 2, self.x1, y + lane_h / 2, C['line'], 0.6, dash='2 2')
            svg.text(self.x0 - 6, y + lane_h / 2 + 2.5, name, size=7, weight=700, anchor='end')

    def x(self, t):
        return self.x0 + (t - self.t0) / (self.t1 - self.t0) * (self.x1 - self.x0)

    def y(self, lane):
        return self.y0 + lane * (self.lh + self.gap)

    def bottom(self):
        return self.y(len(self.lanes) - 1) + self.lh

    def seg(self, lane, ta, tb, label='', kind='run', size=6.5, step=None):
        if step is not None:
            self.s.g(step)
        fill, stroke, tc = KIND[kind]
        x, y = self.x(ta), self.y(lane)
        self.s.rect(x, y, self.x(tb) - x, self.lh, fill, stroke, rx=3)
        if label:
            self.s.text((x + self.x(tb)) / 2, y + self.lh / 2 + size * 0.35, label, size=size, fill=tc)
        if step is not None:
            self.s.end()

    def mark(self, lane, t, label, color=C['red'], above=True, size=6.5):
        x, y = self.x(t), self.y(lane)
        self.s.line(x, y - 3, x, y + self.lh + 3, color, 1.2)
        self.s.text(x, (y - 6) if above else (y + self.lh + 10), label, size=size, fill=color)

    def arrow(self, la, ta, lb, tb, color='t', label=None, dy=0):
        xa, xb = self.x(ta), self.x(tb)
        ya = self.y(la) + (self.lh if lb > la else 0)
        yb = self.y(lb) + (0 if lb > la else self.lh)
        col = ARROWS[color]
        self.s.line(xa, ya, xb, yb, col, 1.0, arrow=color)
        if label:
            self.s.text((xa + xb) / 2 + 4, (ya + yb) / 2 + dy, label, size=6.2, fill=col, anchor='start')

    def axis(self, ticks, unit='', y=None, fmt=lambda t: f(t)):
        y = y if y is not None else self.bottom() + 6
        self.s.line(self.x0, y, self.x1, y, C['muted'], 0.7, arrow='a')
        for t in ticks:
            x = self.x(t)
            self.s.line(x, y - 2, x, y + 2, C['muted'], 0.7)
            self.s.text(x, y + 9, fmt(t) + unit, size=6, fill=C['muted'])
