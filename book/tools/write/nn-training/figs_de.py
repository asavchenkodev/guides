"""Figures of Chapter 15 (data engine, scene mining, closed loop). Imported at the end of figs.py: add(FIGS)."""
import json, math
from pathlib import Path
from svglib import Svg, C

HERE = Path(__file__).resolve().parent
RES = HERE / 'experiments' / 'data_engine'


def _arrow(s, x1, y1, x2, y2, col='a', dash=None):
    s.line(x1, y1, x2, y2, {'a': C['muted'], 't': C['teal'], 'r': C['red'], 'm': C['amber']}[col], 1.0, arrow=col, dash=dash)


def loop():
    s = Svg(600, 250, 'f151', 'The data engine loop in eight steps, from a precise question to a verified fix and back', svg_id='de-loop-svg')
    s.raw('<style>#de-loop-svg [data-step]:not(.on){opacity:0}</style>')
    st = [
        ('1 Question', ['what scene, which ODD slice,', 'how many, which test slice']),
        ('2 Acquire', ['fleet triggers for new data,', 'search for logged data']),
        ('3 Verify', ['VLM check and human review', 'of the candidates']),
        ('4 Curate', ['deduplicate, diversify,', 'assign splits, freeze test']),
        ('5 Label', ['auto-label offline,', 'humans correct and audit']),
        ('6 Train', ['candidate model on the', 'new dataset version']),
        ('7 Evaluate', ['slices open loop, scenarios', 'closed loop, shadow mode']),
        ('8 Root cause', ['attribute each failure,', 'turn it into a question']),
    ]
    pos = [(20, 30), (165, 30), (310, 30), (455, 30), (455, 150), (310, 150), (165, 150), (20, 150)]
    W, H = 125, 62
    for (t, rows), (x, y) in zip(st, pos):
        kind = 'wait' if t[0] in '18' else ('work' if t[0] in '23' else 'run')
        s.box(x, y, W, H, t, rows, kind=kind, size=6.2, tsize=7.4)
    for i in range(3):
        _arrow(s, pos[i][0] + W, 61, pos[i + 1][0] - 2, 61)
    _arrow(s, 517, 92, 517, 148)
    for i in range(4, 7):
        _arrow(s, pos[i][0], 181, pos[i + 1][0] + W + 2, 181)
    _arrow(s, 82, 150, 82, 94)
    s.text(300, 124, 'one turn of the loop: days to weeks; the speed of the loop is the speed of improvement', size=6.4, fill=C['muted'], italic=True)
    s.text(20, 16, 'amber: decisions   ·   navy: finding data   ·   teal: making and checking the model', size=6.2, fill=C['muted'], anchor='start')
    for i, (x, y) in enumerate(pos):
        s.g(step=str(i + 1)); s.rect(x - 3, y - 3, W + 6, H + 6, 'none', C['red'], 1.6, rx=6); s.end()
    return s.render()


def cascade():
    s = Svg(600, 232, 'f153', 'Search cascade over a log archive: metadata filter, embedding search, VLM check, human review, with counts and costs')
    rows = [
        ('Log archive, indexed at 1 frame/s', '1.8 billion frames', '500 000 h of recordings', 'embedding at ingest: once, ~250 GPU-h', 'grey_bg'),
        ('1 Metadata filter', '90 million', 'night (sun elevation), urban map class, < 60 km/h', 'database query: seconds', 'navy_bg'),
        ('2 Embedding search', '200 000', 'text + 3 example queries, approximate nearest neighbours', 'milliseconds per query', 'teal_bg'),
        ('3 VLM check', '8 000', '"Is a person stepping out from behind a parked vehicle?"', '~0.2 s per frame: ~11 GPU-h', 'violet_bg'),
        ('4 Human review', '5 000', 'confirmed examples go to curation', '~3 s per frame: ~7 person-h', 'amber_bg'),
    ]
    y = 14
    widths = [560, 470, 380, 290, 220]
    for (t, n, d, cost, bg), w in zip(rows, widths):
        x = 20 + (560 - w) / 2 * 0.0
        s.rect(20, y, w * 0.62, 36, C[bg], C['line'], 0.8, rx=3)
        s.text(26, y + 13, t, size=7, weight=700, anchor='start')
        s.text(26, y + 26, n, size=7.2, anchor='start', fill=C['ink'], mono=True)
        s.text(370, y + 13, d, size=6.1, anchor='start', fill=C['ink'])
        s.text(370, y + 26, cost, size=6.1, anchor='start', fill=C['muted'])
        if y > 14:
            pass
        y += 43
    s.text(300, 228, 'Illustrative budget for one mining question. Each stage is cheap per item only because the stage before it shrank the set.', size=6.1, fill=C['muted'], italic=True)
    return s.render()


def attribution():
    d = json.loads((RES / 'closed_loop.json').read_text())
    s = Svg(600, 262, 'f157', 'Root-cause attribution of closed-loop collisions by counterfactual substitution, and the effect of the data fix')
    # left: procedure
    s.text(20, 16, 'Procedure for each failure', size=7, weight=700, anchor='start')
    s.box(20, 26, 170, 30, 'Collision in the campaign', ['re-simulate the same variant'], kind='bad', size=6, tsize=6.8)
    s.box(20, 76, 170, 30, 'Detector replaced by oracle', ['collision gone?  yes: detector'], kind='work', size=6, tsize=6.8)
    s.box(20, 126, 170, 30, '+ confirmation 1-of-1', ['gone?  yes: confirmation delay'], kind='work', size=6, tsize=6.8)
    s.box(20, 176, 170, 38, 'Still collides', ['not fixable by perception:', 'a requirement, ODD or planner question'], kind='wait', size=6, tsize=6.8)
    for y in (56, 106, 156):
        _arrow(s, 105, y, 105, y + 19, 'a')
    # right: stacked bars
    X0, W = 250, 320
    tot = d['collisions']
    s.text(X0, 16, f'{tot} collisions in {d["variants"]:,} variants ({tot / d["variants"]:.1%})', size=7, weight=700, anchor='start')
    parts = [('detector', d['detector'], C['red']), ('confirmation', d['confirmation'], C['amber']), ('unavoidable', d['unavoidable'], C['line'])]
    x = X0
    for lab, v, col in parts:
        w = v / tot * W
        s.rect(x, 26, w, 22, col, '#ffffff', 0.6, rx=0)
        s.text(x + w / 2, 40, f'{lab} {v} ({v / tot:.0%})', size=6.2, fill='#ffffff' if col != C['line'] else C['ink'], weight=600)
        x += w
    # slice of detector-caused
    s.text(X0, 70, 'Which slice the detector-caused failures come from', size=6.8, weight=700, anchor='start')
    rows = [('night share of all variants', d['night_share_all']), ('night share of detector-caused collisions', d['night_share_det'])]
    y = 80
    for lab, v in rows:
        s.rect(X0, y, W, 12, C['grey_bg'], C['line'], 0.5, rx=0)
        s.rect(X0, y, v * W, 12, C['navy_bg'], C['ink'], 0.6, rx=0)
        s.text(X0 + 4, y + 8.6, f'{lab}: {v:.0%}', size=6, anchor='start')
        y += 18
    s.text(X0, y + 6, f'median time-to-collision when the pedestrian appears: {d["ttc_det"]:.1f} s (all variants {d["ttc_all"]:.1f} s)', size=6, anchor='start', fill=C['muted'])
    # after fix
    s.text(X0, 152, 'After mining night step-outs and retraining (assumed effect)', size=6.8, weight=700, anchor='start')
    rr = [('night frame recall', d['night_recall_before'], d['night_recall_after'], '{:.3f}'),
          ('collisions', d['collisions'], d['collisions_after'], '{}'),
          ('night collisions', d['night_col_before'], d['night_col_after'], '{}')]
    y = 166
    for lab, a, b, f in rr:
        s.text(X0, y + 7, lab, size=6.2, anchor='start')
        s.text(X0 + 150, y + 7, f.format(a), size=6.4, anchor='end', mono=True)
        _arrow(s, X0 + 156, y + 4, X0 + 186, y + 4, 't')
        s.text(X0 + 192, y + 7, f.format(b), size=6.4, anchor='start', mono=True, fill=C['teal_d'])
        y += 15
    s.text(X0, y + 10, f'The {d["unavoidable"]} unavoidable collisions stay: better data cannot fix them.', size=6.2, anchor='start', fill=C['muted'])
    s.text(300, 256, 'Toy closed loop (experiments/data_engine/closed_loop.py): the method is the point, not the numbers.', size=6, fill=C['muted'], italic=True)
    return s.render()


def _plot(s, x, y, w, h, xr, yr, title, xt, yt, yfmt, xlabel):
    X = lambda v: x + (v - xr[0]) / (xr[1] - xr[0]) * w
    Y = lambda v: y + h - (min(max(v, yr[0]), yr[1]) - yr[0]) / (yr[1] - yr[0]) * h
    s.rect(x, y, w, h, '#ffffff', C['line'], 0.7, rx=0)
    s.text(x, y - 6, title, size=6.8, weight=700, anchor='start')
    for v in yt:
        s.line(x, Y(v), x + w, Y(v), '#e6eaef', 0.5); s.text(x - 3, Y(v) + 2, yfmt(v), size=5.6, anchor='end', fill=C['muted'])
    for v in xt:
        s.text(X(v), y + h + 8, f'{v:g}', size=5.6, fill=C['muted'])
    s.text(x + w / 2, y + h + 17, xlabel, size=5.8, fill=C['muted'])
    return X, Y


def _poly(s, X, Y, xs, ys, col, sw=1.3, dash=None):
    pts = ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in zip(xs, ys))
    d = f' stroke-dasharray="{dash}"' if dash else ''
    s.raw(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}"{d} stroke-linejoin="round"/>')


def search_top():
    d = json.loads((RES / 'clip_search.json').read_text())
    iw, ih = d['sheet']['size']; W = 520; H = W * ih / iw; x0, y0 = 66, 26
    s = Svg(600, 30 + H + 30, 'f154a', 'Top six frames for the text query a person walking across the street, from whole-frame and from tiled embeddings, with hits marked')
    s.text(x0, 14, 'Query: "a person walking across the street"   ·   3000 comma10k frames, 99 with a pedestrian (reference)', size=6.4, anchor='start', fill=C['ink'])
    s.raw(f'<image href="../img/nn-training/de-search-top.jpg" x="{x0}" y="{y0}" width="{W}" height="{H:.1f}" preserveAspectRatio="none"/>')
    tw = W * 150 / iw; th = W * (ih - 4) / 2 / iw; pad = W * 4 / iw
    for r, (lab, hits) in enumerate(zip(['whole frame', 'six tiles'], d['sheet']['hits'])):
        yy = y0 + r * (th + pad)
        s.text(x0 - 6, yy + th / 2 + 2, lab, size=6.4, anchor='end', weight=600)
        s.text(x0 - 6, yy + th / 2 + 11, f'{sum(hits)} of 6 hits', size=5.8, anchor='end', fill=C['muted'])
        for c, h in enumerate(hits):
            xx = x0 + c * (tw + pad)
            col = C['green'] if h else C['red']
            s.rect(xx + 0.8, yy + 0.8, tw - 1.6, th - 1.6, 'none', col, 1.6, rx=1)
            s.rect(xx + 3, yy + 3, 26, 9, col, col, 0.5, rx=1.5)
            s.text(xx + 16, yy + 9.7, 'hit' if h else 'miss', size=5.8, fill='#ffffff', weight=700)
    s.text(300, y0 + H + 16, 'Images: comma10k (MIT). Green: the reference labels contain a pedestrian at least 30 px tall.', size=6, fill=C['muted'])
    return s.render()


def search_curves():
    d = json.loads((RES / 'clip_search.json').read_text()); cv = d['curve']; ks = cv['k']; prev = d['prevalence']['ped']
    s = Svg(600, 190, 'f154b', 'Precision and recall against search depth for whole-frame and tiled embeddings, with the random baseline')
    pct = lambda v: f'{v * 100:.0f}%'
    X, Y = _plot(s, 50, 26, 225, 120, (0, 1000), (0, 0.5), 'Precision of the top k', (0, 250, 500, 750, 1000), (0, 0.1, 0.2, 0.3, 0.4, 0.5), pct, 'depth k (frames reviewed)')
    _poly(s, X, Y, ks, cv['g']['p'], C['muted'], dash='3 2'); _poly(s, X, Y, ks, cv['t']['p'], C['teal'])
    _poly(s, X, Y, [0, 1000], [prev, prev], C['red'], 0.9, '1.5 1.5')
    s.text(X(990), Y(prev) - 3, f'random: {prev:.1%}', size=5.8, anchor='end', fill=C['red'])
    X2, Y2 = _plot(s, 345, 26, 225, 120, (0, 1000), (0, 1), 'Recall: share of the 99 pedestrian frames found', (0, 250, 500, 750, 1000), (0, 0.25, 0.5, 0.75, 1), pct, 'depth k (frames reviewed)')
    _poly(s, X2, Y2, ks, cv['g']['r'], C['muted'], dash='3 2'); _poly(s, X2, Y2, ks, cv['t']['r'], C['teal'])
    _poly(s, X2, Y2, [0, 1000], [0, 1000 / d['n']], C['red'], 0.9, '1.5 1.5')
    s.text(X2(1000) - 3, Y2(1000 / d['n']) - 4, 'random', size=5.8, anchor='end', fill=C['red'])
    s.line(200, 176, 216, 176, C['teal'], 1.3); s.text(220, 178, 'six tiles, best tile', size=6, anchor='start')
    s.line(320, 176, 336, 176, C['muted'], 1.3, dash='3 2'); s.text(340, 178, 'whole frame (224 centre crop)', size=6, anchor='start')
    return s.render()


def dedup():
    d = json.loads((RES / 'clip_search.json').read_text())['seg']
    n = d['n']; iw, ih = d['sheet']
    s = Svg(600, 214, 'f156', 'Similarity of consecutive frames and to the first frame over a 60 s rainy drive, the eight frames k-centre selection picks, and how many frames remain after deduplication')
    X, Y = _plot(s, 50, 24, 520, 92, (0, 60), (0.7, 1.0), 'CLIP similarity over one minute of driving (20 fps)', (0, 10, 20, 30, 40, 50, 60), (0.7, 0.8, 0.9, 1.0), lambda v: f'{v:.1f}', 'time (s)')
    ts = [i / 20 for i in range(n)]
    _poly(s, X, Y, ts, d['sim0'], C['muted'], 1.0, '3 2')
    _poly(s, X, Y, ts[1:], d['cons'], C['teal'], 1.0)
    for i in d['kcenter']:
        s.line(X(i / 20), 24, X(i / 20), 116, C['red'], 0.8, dash='1.5 1.5')
    lx = 330
    for lab, col, dash in (('vs previous frame', C['teal'], None), ('vs first frame', C['muted'], '3 2'), ('k-centre picks', C['red'], '1.5 1.5')):
        s.line(lx, 16, lx + 12, 16, col, 1.1, dash=dash); s.text(lx + 15, 18, lab, size=5.8, anchor='start'); lx += 15 + len(lab) * 3.1 + 14
    W = 520; H = W * ih / iw
    s.raw(f'<image href="../img/nn-training/de-dedup-kcenter.jpg" x="50" y="148" width="{W}" height="{H:.1f}" preserveAspectRatio="none"/>')
    tw = W / 8
    for c, i in enumerate(d['kcenter']):
        s.text(50 + c * tw + tw / 2, 145, f'{i / 20:.2f} s', size=5.8, fill=C['ink'])
    dd = d['dedup']
    s.text(50, 148 + H + 12, 'Frames left after greedy deduplication of 1200: ' + ',  '.join(f'{dd[k]} at {k}' for k in ('0.98', '0.95', '0.92', '0.9')) + '.  Images: comma2k19 (MIT).', size=6, anchor='start', fill=C['muted'])
    return s.render()


def add(FIGS):
    FIGS['de-loop'] = loop()
    FIGS['de-cascade'] = cascade()
    FIGS['de-attrib'] = attribution()
    s = Svg(600, 200, 'f152', 'Trigger designer: precision of uploads against the false-fire rate, and daily clips against the upload budget')
    s.raw('<g id="de-trig-dyn"></g>')
    FIGS['de-trigger'] = s.render()
    FIGS['de-search-top'] = search_top()
    FIGS['de-search-curves'] = search_curves()
    FIGS['de-dedup'] = dedup()
