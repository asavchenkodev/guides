"""Build the Optics chapter from two PDFs after a page-by-page review.

Base: Chapter_1_Light_Lenses_and_the_Sensor_Plane.pdf (the fuller, better illustrated text).
Added from camera_optics_book_chapter.pdf: aperture and diffraction, what is inside a real lens, aberrations,
resolution and MTF, perspective, telecentric lenses, the inspection-camera example, the selection checklist,
misconceptions and the formula rows the base lacks. Its sections that repeat the base (pinhole, FOV, focus,
distortion, fisheye) are left out; a few unique paragraphs from them are placed in the matching base section.
The base typesets every equation and most tables as images or zebra-filled cells: rewritten as LaTeX / HTML.
"""
import sys, re, html
sys.path.insert(0, '/tmp/claude-0/w/fix')
import pymupdf as fitz, fixlib, finalize

SLUG = 'optics'
W = '/tmp/claude-0/w'
PDF_A = '/mnt/project-files/guides/Chapter_1_Light_Lenses_and_the_Sensor_Plane.pdf'
IMG = f'{W}/out/img/optics-a'
d = fitz.open(PDF_A)
S = open(f'{W}/out/ch/optics-a.html').read()
B = open(f'{W}/out/ch/optics-b.html').read()


def sub(pat, new, count=1, flags=0):
    global S
    n = len(re.findall(pat, S, flags))
    assert n >= 1, pat
    S = re.sub(pat, new, S, count=count, flags=flags)


def lit(old, new, count=1):
    global S
    assert old in S, old
    S = S.replace(old, new, count)


def cut(start, end, new='', include_end=True):
    """Replace S from the first occurrence of start up to (and including) end."""
    global S
    i = S.index(start)
    j = S.index(end, i) + (len(end) if include_end else 0)
    S = S[:i] + new + S[j:]


def eq(tex, tag=None):
    t = f' \\tag{{{tag}}}' if tag else ''
    return f'<div class="eq">\\[ {tex}{t} \\]</div>'


def drop_fig(fid):
    sub(rf'<figure data-p="\d+" id="{fid}" class="pdf-fig">.*?</figure>\n', '')


def table(head, rows, cls=None):
    c = f' class="{cls}"' if cls else ''
    out = [f'<table{c}>', '<tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr>']
    out += ['<tr>' + ''.join(f'<td>{x}</td>' for x in r) + '</tr>' for r in rows]
    return '\n'.join(out + ['</table>'])


def b_section(sid):
    """Inner HTML of a section of the second PDF, without its heading."""
    m = re.search(rf'<section id="{sid}">\n<h3[^>]*>.*?</h3>\n(.*?)</section>', B, re.S)
    return clean_b(m.group(1).strip())


def b_chapter_intro(cid):
    m = re.search(rf'<section class="chapter" id="{cid}">\n<h2[^>]*>.*?</h2>\n(.*?)(?=<section|</section>)', B, re.S)
    return clean_b(m.group(1).strip())


def clean_b(s):
    """The second PDF writes formulas in ASCII: 1/N^2, lambda, N_x, +/-."""
    s = re.sub(r'<figure .*?</figure>\n?', '', s, flags=re.S)
    s = re.sub(r'<p data-p="\d+">[a-z][^<]{0,80}</p>\n?', '', s)        # caption tails cut off by the figure crop
    s = re.sub(r'\^(\d)', r'<sup>\1</sup>', s)
    s = s.replace('lambda', 'λ').replace('+/-', '±').replace('N_x', 'N<sub>x</sub>')
    s = re.sub(r'(\d) x (\d)', r'\1 × \2', s)
    s = re.sub(r'micrometers?\b', 'µm', s)
    return s


def sec(sid, num, title, body, level=3):
    return f'<section id="{sid}">\n<h{level}><span class="num">{num}</span>{title}</h{level}>\n{body}\n</section>'


def h4(title, body):
    return f'<h4>{title}</h4>\n{body}'


# --- opening: subtitle and the two intro paragraphs came out as h4 (larger type than the body) ---------
sub(r'<h4 data-p="1">(How field of view, focus.*?)</h4>', r'<p data-p="1"><i>\1</i></p>')
sub(r'<h4 data-p="1">(A camera does not record the world\..*?)</h4>', r'<p data-p="1">\1</p>')
sub(r'<h4 data-p="1">(This chapter builds the optics.*?)</h4>', r'<p data-p="1">\1</p>')

lit('how to calibrate</li></ul><p>them.</p>', 'how to calibrate them.</li></ul>')
lit('By similar triangles in Figure 1.5, (1.6)</p>', 'By similar triangles in Figure 1.5:</p>')
lit('and the sensor sits at distance <i>v</i>, then (1.8)</p>', 'and the sensor sits at distance <i>v</i>, then</p>')

# --- figures: crop exactly to the embedded artwork (several crops swallowed an equation or a table) ------
FIGS = {'1-1': (2, (80, 94, 515, 285)), '1-2': (3, (80, 73, 515, 239)), '1-3': (4, (75, 73, 520, 288)),
        '1-4': (5, (71, 73, 524, 242)), '1-5': (6, (75, 233, 520, 567)), '1-6': (7, (89, 238, 506, 452)),
        '1-7': (9, (71, 73, 524, 233)), '1-8': (10, (71, 73, 524, 253)), '1-9': (11, (71, 73, 524, 263)),
        '1-10': (12, (75, 124, 520, 298)), '1-11': (13, (80, 73, 515, 233)), '1-12': (14, (71, 256, 524, 449)),
        '1-13': (15, (71, 73, 524, 202)), '1-14': (15, (71, 362, 524, 543))}
for n, (pno, rect) in FIGS.items():
    fixlib.crop(d, pno, rect, f'{IMG}/f-{n}.png')
    r = fitz.Rect(rect)
    sub(rf'(id="f-{n}" class="pdf-fig"><img src="\.\./img/optics-a/f-{n}\.png") width="\d+" height="\d+"',
        rf'\1 width="{round(r.width * 1.333)}" height="{round(r.height * 1.333)}"')
# the end of the figure 1.11 caption landed in a paragraph
sub(r'(</figcaption></figure>)\n<p data-p="13">(stretches it \(pincushion\)\. Dashed outline: the undistorted frame\.)</p>',
    r'\1', flags=re.S)
sub(r'(Negative <i>k</i><sub>1</sub> compresses the periphery \(barrel\); positive <i>k</i><sub>1</sub>)\s*</figcaption>',
    r'\1 stretches it (pincushion). Dashed outline: the undistorted frame.</figcaption>')

# --- equations (images in the PDF) -------------------------------------------------------------------
EQ = {
    '1.1': r'x = f\,\frac{X}{Z}, \qquad y = f\,\frac{Y}{Z}',
    '1.2': r'\frac{1}{f} = \frac{1}{u} + \frac{1}{v}',
    '1.3': r'm = \frac{h_{\text{image}}}{H_{\text{object}}} = -\frac{v}{u}',
    '1.4': r'v = \frac{f\,u}{u - f}, \qquad \Delta = v - f = \frac{f^2}{u - f}',
    '1.5': r'\mathrm{HFOV} = 2\arctan\Big(\frac{w}{2f}\Big)',
    '1.6': r'W = w\,\frac{u}{v} \approx \frac{w\,Z}{f} \qquad (Z \gg f)',
    '1.7': r'f_x = \frac{f}{p_x} = \frac{W_{\text{px}}/2}{\tan(\mathrm{HFOV}/2)}',
    '1.8': r"c = D\,\frac{|v' - v|}{v'}",
    '1.9': r'c(u) = \frac{f^2}{N\,(s - f)} \cdot \frac{|u - s|}{u}',
    '1.10': r'H = \frac{f^2}{N\,c_{\max}} + f',
    '1.11': r'D_{\text{near}} = \frac{s\,(H - f)}{H + s - 2f}, \qquad D_{\text{far}} = \frac{s\,(H - f)}{H - s} \quad (s < H)',
    '1.12': r'\Delta = t\,\Big(1 - \frac{1}{n}\Big)',
    '1.13': r'x_d = x\,(1 + k_1 r^2 + k_2 r^4 + k_3 r^6), \qquad r^2 = x^2 + y^2',
    '1.14': r'r = f\,g(\theta)',
    '1.15': r"\rho(\theta) = \frac{f}{p}\,g'(\theta) \quad [\text{pixels per radian}]",
    '1.16': r'\theta_d = \theta\,(1 + k_1\theta^2 + k_2\theta^4 + k_3\theta^6 + k_4\theta^8)',
}
# numbered ones that kept their "(1.x)" paragraph: drop the image before it (if any) and the number
for n in ('1.1', '1.3', '1.4', '1.7', '1.9', '1.10', '1.11', '1.13', '1.15', '1.16'):
    sub(rf'<figure data-p="\d+" id="f-p\d+-\d+" class="pdf-fig">[^\n]*</figure>\n<p data-p="\d+">\({re.escape(n)}\)</p>',
        lambda m, n=n: eq(EQ[n], n))
for n in ('1.2', '1.12', '1.14'):            # image lost or inside a figure: only the number is left
    sub(rf'<p data-p="\d+">\({re.escape(n)}\)</p>', lambda m, n=n: eq(EQ[n], n))
# 1.12 sits after figure 1.10 in the PDF but belongs to the paragraph above it
# 1.5 was inside the figure 1.5 crop; 1.6 has no number paragraph; 1.8 was lost
sub(r'(<figure data-p="6" id="f-1-5")', lambda m: eq(EQ['1.5'], '1.5') + '\n' + m.group(1))
sub(r'<figure data-p="7" id="f-p7-6" class="pdf-fig">[^\n]*</figure>', lambda m: eq(EQ['1.6'], '1.6'))
sub(r'(<p data-p="9">Similar triangles in the light cone give the blur diameter directly\..*?</p>)',
    lambda m: m.group(1) + '\n' + eq(EQ['1.8'], '1.8'))

# --- tables drawn with filled rows -------------------------------------------------------------------
t11 = table(['Format', 'Width × height (mm)', 'Diagonal (mm)', 'Crop factor', 'Typical use'], [
    ['Full frame', '36 × 24', '43.3', '1.00', 'professional photography, cinema'],
    ['APS-C', '23.5 × 15.6', '28.2', '1.53', 'mirrorless and DSLR cameras'],
    ['1 inch', '13.2 × 8.8', '15.9', '2.73', 'industrial machine vision, premium compacts'],
    ['1/2.3 inch', '6.17 × 4.55', '7.7', '5.64', 'compact and action cameras, drones'],
    ['1/2.8 inch', '5.57 × 3.13', '6.4', '6.77', 'security, automotive and robotics cameras']])
cut('<div data-p="3" class="box note"><span class="box-title">Diagonal</span>', 'id="f-p3-3" class="pdf-fig">', t11 + '\n')
sub(r'^[^\n]*</figure>\n(<p data-p="3">Sensor formats are named)', r'\1', flags=re.M)

t12 = table(['Focal length', '1/2.8" (5.57 mm)', '1" (13.2 mm)', 'APS-C (23.5 mm)', 'Full frame (36 mm)'], [
    ['2.8 mm', '89.7°', '134.0°', '153.2°', '162.3°'], ['4 mm', '69.7°', '117.6°', '142.4°', '154.9°'],
    ['8 mm', '38.4°', '79.0°', '111.5°', '132.1°'], ['16 mm', '19.7°', '44.8°', '72.6°', '96.7°'],
    ['25 mm', '12.7°', '29.6°', '50.3°', '71.5°'], ['50 mm', '6.4°', '15.0°', '26.4°', '39.6°'],
    ['100 mm', '3.2°', '7.6°', '13.4°', '20.4°']])
sub(r'<div data-p="7" class="box note"><span class="box-title">Focal length</span>.*?</div>\n', lambda m: t12 + '\n')
# the HFOV table of page 7 belongs after the FOV paragraph of page 6; its caption is already there

lit('<b>Table 1.3</b> Depth of field for a 25 mm lens, <i>c</i><sub>max</sub> = 4.8 µm (two 2.4 µm pixels), focused at <i>s</i> = 5 m. <b>f-number</b>',
    '<b>Table 1.3</b> Depth of field for a 25 mm lens, <i>c</i><sub>max</sub> = 4.8 µm (two 2.4 µm pixels), focused at <i>s</i> = 5 m.')
lit('<tr><th></th><th>Hyperfocal <i>H</i></th>', '<tr><th>f-number</th><th>Hyperfocal <i>H</i></th>')
drop_fig('f-p10-11')

t15 = table(['Lens type', 'Circle radius (mm)', '<i>f</i> (mm)', 'HFOV', 'VFOV', 'DFOV'], [
    ['Circular', '12.0', '7.6', '180°', '180°', '180°'], ['Diagonal', '21.6', '13.8', '150°', '100°', '180°'],
    ['Wide-circle', '18.0', '11.5', '180°', '120°', '180°']])
cut('<div data-p="15" class="box note"><span class="box-title">Lens type</span>', 'id="f-p15-13" class="pdf-fig">', t15 + '\n')
sub(r'^[^\n]*</figure>\n(<p data-p="15">When reading a datasheet)', r'\1', flags=re.M)

# --- unique paragraphs of the second PDF placed in the matching base sections -------------------------
sub(r'(\n</section>\n<section id="s-1-5">)',
    lambda m: '\n' + h4('ROI and digital crop', b_section('s-2-3')) + m.group(1))
sub(r'(<h4 data-p="11"><span class="num">1\.5\.4</span>)',
    lambda m: h4('Depth of field and magnification', b_section('s-5-3')) + '\n' + m.group(1))
sub(r'(\n</section>\n<section id="s-1-7">)',
    lambda m: '\n' + h4('Calibration is configuration-specific', b_section('s-8-2')) + m.group(1))
sub(r'(<div data-p="12" class="box practice"><span class="box-title">ENGINEERING NOTE: MEASURING FOCUS)',
    lambda m: m.group(1))   # (anchor check only)

# --- end of the base chapter: summary, key equations, exercises, reading move to their own chapters ----
i = S.index('<section id="s-1-9">')
summary = re.search(r'<section id="s-1-9">\n<h3[^>]*>.*?</h3>\n(<p[^>]*>A camera maps rays.*?</p>\n<ul[^>]*>.*?</ul>)', S, re.S).group(1)
S = S[:i] + '</section>\n'     # closes ch-1 (the rest is rebuilt below)

# --- chapter 2 and 3 from the second PDF -----------------------------------------------------------------
ch2 = [
    '<section class="chapter" id="ch-2">',
    '<h2><span class="num">2</span>Real lenses: aperture, aberrations and resolution</h2>',
    '<p><i>Chapter 1 treated the lens as one thin, perfect element. Real lenses admit a finite cone of light, '
    'bend colours differently, blur off-axis points, and feed a sampled sensor. These effects decide how much detail '
    'actually survives.</i></p>',
    sec('s-2-1', '2.1', 'Aperture and f-number',
        b_chapter_intro('ch-4') + '\n' + eq(r'N = \frac{f}{D}') + '\n' +
        h4('Exposure scaling', b_section('s-4-1')) + '\n' +
        h4('Diffraction', b_section('s-4-2').replace('<p data-p="8">At wavelength', eq(r'd_{\text{Airy}} \approx 2.44\,\lambda\,N') + '\n<p data-p="8">At wavelength', 1))),
    sec('s-2-2', '2.2', 'What is inside a real lens?',
        b_chapter_intro('ch-6') + '\n' + h4('Principal planes and effective focal length', b_section('s-6-1')) + '\n' +
        h4('Image circle', b_section('s-6-2'))),
    sec('s-2-3', '2.3', 'Aberrations: why real lenses are not ideal',
        '<p>Aberrations are failure modes of the ideal mapping, each with its own signature. They usually vary with '
        'field position, aperture, wavelength and focus distance, which is why a lens can be excellent in the centre '
        'and soft in the corners.</p>\n' +
        '\n'.join(h4(t, b_section(s)) for t, s in (('Spherical aberration', 's-7-1'), ('Chromatic aberration', 's-7-2'),
                                                    ('Coma and astigmatism', 's-7-3'), ('Field curvature', 's-7-4'),
                                                    ('Vignetting', 's-7-5')))),
    sec('s-2-4', '2.4', 'Resolution: optics and pixels form one system',
        b_chapter_intro('ch-9') + '\n' +
        '\n'.join(h4(t, b_section(s)) for t, s in (('Pixel pitch and object-space sampling', 's-9-1'), ('Nyquist frequency', 's-9-2'),
                                                    ('Modulation transfer function (MTF)', 's-9-3'),
                                                    ('Diffraction versus aberrations: an optimum aperture', 's-9-4')))),
    '</section>']

PERSPECTIVE = '''<figure class="paper" id="f-3-1">
<svg viewBox="0 0 640 210" role="img" aria-label="Two set-ups with the same framing of the near object: a close camera with a wide lens sees the far object much smaller; a distant camera with a long lens sees both at similar size">
<g transform="translate(10,20)">
<text class="svg-text" x="0" y="0">Camera close, wide lens</text>
<circle cx="10" cy="95" r="5" fill="currentColor" class="svg-text"/>
<line class="svg-line" x1="70" y1="55" x2="70" y2="135"/><line x1="230" y1="55" x2="230" y2="135" stroke="#d9822b" stroke-width="2"/>
<path class="svg-accent" d="M10 95 L70 55 M10 95 L70 135"/><path d="M10 95 L230 55 M10 95 L230 135" stroke="#d9822b" fill="none" stroke-dasharray="4 3"/>
<text class="svg-small" x="52" y="155">near</text><text class="svg-small" x="215" y="155">far</text>
<text class="svg-small" x="0" y="180">far object looks 3.7× smaller than the near one</text>
</g>
<g transform="translate(330,20)">
<text class="svg-text" x="0" y="0">Camera farther back, longer lens</text>
<circle cx="10" cy="95" r="5" fill="currentColor" class="svg-text"/>
<line class="svg-line" x1="150" y1="55" x2="150" y2="135"/><line x1="290" y1="55" x2="290" y2="135" stroke="#d9822b" stroke-width="2"/>
<path class="svg-accent" d="M10 95 L150 55 M10 95 L150 135"/><path d="M10 95 L290 55 M10 95 L290 135" stroke="#d9822b" fill="none" stroke-dasharray="4 3"/>
<text class="svg-small" x="132" y="155">near</text><text class="svg-small" x="275" y="155">far</text>
<text class="svg-small" x="0" y="180">same objects, now only 2× apart in size</text>
</g>
</svg>
<figcaption><b>Figure 3.1</b> Perspective is the ratio of distances from the camera to the objects. Moving the camera back makes near and far objects similar in size; the longer lens only restores the framing.</figcaption>
</figure>'''

TELECENTRIC = '''<figure class="paper" id="f-3-2">
<svg viewBox="0 0 640 200" role="img" aria-label="Entocentric lens: chief rays meet at the lens centre, so a nearer object images larger. Object-space telecentric lens: chief rays run parallel to the axis, so the image size does not change with distance">
<g transform="translate(10,20)">
<text class="svg-text" x="0" y="0">Conventional (entocentric)</text>
<line class="svg-muted" x1="0" y1="95" x2="300" y2="95"/>
<line class="svg-line" x1="40" y1="65" x2="40" y2="125"/><line x1="90" y1="65" x2="90" y2="125" stroke="#d9822b" stroke-width="2"/>
<line class="svg-line" x1="190" y1="45" x2="190" y2="145"/>
<path class="svg-accent" d="M40 65 L190 95 L280 112 M90 65 L190 95 L280 125" fill="none"/>
<line class="svg-line" x1="280" y1="40" x2="280" y2="150"/>
<text class="svg-small" x="170" y="165">lens</text><text class="svg-small" x="262" y="165">sensor</text>
<text class="svg-small" x="0" y="165">same size, two depths</text>
</g>
<g transform="translate(330,20)">
<text class="svg-text" x="0" y="0">Object-space telecentric</text>
<line class="svg-muted" x1="0" y1="95" x2="300" y2="95"/>
<line class="svg-line" x1="40" y1="65" x2="40" y2="125"/><line x1="90" y1="65" x2="90" y2="125" stroke="#d9822b" stroke-width="2"/>
<line class="svg-line" x1="160" y1="35" x2="160" y2="155"/><line class="svg-line" x1="230" y1="85" x2="230" y2="105"/>
<path class="svg-accent" d="M20 65 L160 65 L230 95 L285 118" fill="none"/>
<line class="svg-line" x1="285" y1="40" x2="285" y2="150"/>
<text class="svg-small" x="140" y="172">large front lens</text><text class="svg-small" x="208" y="125">stop at focus</text>
<text class="svg-small" x="0" y="165">same image size at both depths</text>
</g>
</svg>
<figcaption><b>Figure 3.2</b> In a conventional lens the chief rays meet at the centre of projection, so magnification changes with distance. A telecentric design puts the stop at the focal point: chief rays are parallel to the axis in object space and magnification stays constant over its telecentric range.</figcaption>
</figure>'''

steps = re.search(r'<table data-p="16">\n<tr><th>Step</th>.*?</table>', B, re.S).group(0)
steps = re.sub(r'<td>(\d+)\. ', r'<td><b>\1.</b> ', steps).replace('e xperimentall y', 'experimentally').replace('distortion /telecentricity', 'distortion / telecentricity')
steps = steps.replace('Use f approximately Z S / W as a starting point.', r'Use \(f \approx Z\,S/W\) as a starting point.')

ex = re.sub(r'<div data-p="17" class="formula">f approximately 600 mm.*?</div>', lambda m: eq(r'f \approx \frac{Z\,S}{W} = \frac{600\ \text{mm} \times 12.3\ \text{mm}}{400\ \text{mm}} = 18.45\ \text{mm}'), b_section('s-13-2'))
ex = ex.replace('Using f approximately Z S/W:', r'Using \(f \approx Z\,S/W\) (working distance × sensor width / field width):')
assert 'formula' not in ex, ex

ch3 = [
    '<section class="chapter" id="ch-3">',
    '<h2><span class="num">3</span>Geometry choices for measurement</h2>',
    '<p><i>Where the camera stands, what kind of lens it carries, and how one goes from a requirement to a lens.</i></p>',
    sec('s-3-1', '3.1', 'Perspective, camera position and focal length', b_chapter_intro('ch-10') + '\n' + PERSPECTIVE),
    sec('s-3-2', '3.2', 'Telecentric lenses for measurement', b_chapter_intro('ch-11') + '\n' + TELECENTRIC),
    sec('s-3-3', '3.3', 'Worked design example: an inspection camera',
        b_chapter_intro('ch-13') + '\n' + h4('Sampling requirement', b_section('s-13-1')) + '\n' +
        h4('Focal length estimate', ex) + '\n' + h4('Depth of field and aperture', b_section('s-13-3')) + '\n' +
        h4('Calibration', b_section('s-13-4'))),
    sec('s-3-4', '3.4', 'Lens selection as a checklist',
        '<p>Section 1.8 gave the workflow in seven steps. The same process as a checklist, each step with the question it '
        'answers and what it fixes in the design:</p>\n' + steps),
    '</section>']

# --- cheat sheet: summary, mental model, formula reference ----------------------------------------------
F = [('Perspective projection', r'x = fX/Z,\;\; y = fY/Z', '1.1'), ('Thin lens', r'1/f = 1/u + 1/v', '1.2'),
     ('Magnification', r'm = -v/u', '1.3'), ('Focus extension', r'\Delta = f^2/(u - f)', '1.4'),
     ('Horizontal FOV', r'2\arctan(w/2f)', '1.5'), ('Scene footprint', r'W = w\,u/v \approx wZ/f', '1.6'),
     ('Pixel focal length', r'f_x = f/p', '1.7'), ('Blur circle', r"c = D\,|v' - v|/v'", '1.8'),
     ('Hyperfocal distance', r'H = f^2/(N c) + f', '1.10'),
     ('Depth of field limits', r's(H - f)/(H + s - 2f),\;\; s(H - f)/(H - s)', '1.11'),
     ('Glass focus shift', r'\Delta = t\,(1 - 1/n)', '1.12'), ('General projection', r'r = f\,g(\theta)', '1.14'),
     ('Pixel density', r"\rho = (f/p)\,g'(\theta)", '1.15'),
     ('f-number', r'N = f/D', '2.1'), ('Exposure', r'\propto 1/N^2', '2.1'),
     ('Airy disc diameter', r'd \approx 2.44\,\lambda N', '2.1'),
     ('Object-space sampling', r'W/N_x \text{ per pixel}', '2.4'), ('Sensor Nyquist', r'\nu_N = 1/(2p)', '2.4')]
formulas = ('<table class="formulas">\n<tr><th>Quantity</th><th>Formula</th><th>See</th></tr>\n' +
            '\n'.join(f'<tr><td>{a}</td><td>\\({b}\\)</td><td>{"Eq. " if "." in c and c.startswith("1.") else "§"}{c}</td></tr>' for a, b, c in F) +
            '\n</table>')
model = re.search(r'<p data-p="18">When reasoning about a camera.*?</p>\n((?:<p data-p="18">.*?</p>\n){6})(<p data-p="18">Once these questions.*?</p>)', B, re.S)
qs = re.findall(r'<p data-p="18">(.*?)</p>', model.group(1))
qs = [re.sub(r'^(.*?\?)', r'<b>\1</b>', q) for q in qs]
cheat = [
    '<section class="chapter" id="ch-cheat">',
    '<h2><span class="num">4</span>Summary and formula reference</h2>',
    sec('s-4-1', '4.1', 'Summary', summary),
    sec('s-4-2', '4.2', 'A compact mental model',
        '<p>When reasoning about a camera, separate the problem into six questions:</p>\n<ol>' +
        ''.join(f'<li>{q}</li>' for q in qs) + '</ol>\n' + model.group(2)),
    sec('s-4-3', '4.3', 'Formula reference', formulas),
    '</section>']

# --- questions: misconceptions and the exercises with their answers ----------------------------------------
mis = re.search(r'<table data-p="18">\n<tr><th>Misconception</th>.*?</table>', B, re.S).group(0)
EX = [('A 1 inch sensor (13.2 mm wide) is paired with a 25 mm lens. What is the horizontal FOV, and how wide a scene does it cover at 10 m?',
       'HFOV = 2 arctan(13.2/50) = 29.6°; footprint at 10 m ≈ 13.2 · 10 / 0.025 = 5.28 m (more precisely <i>w u</i>/<i>v</i>, which differs by 0.25%).'),
      ('A 25 mm lens is focused first at infinity and then at 1 m. How far must it move? What happens to the horizontal FOV?',
       r'\(\Delta = 25^2/975 = 0.64\) mm. The image distance becomes 25.64 mm, so the HFOV falls from 29.6° to 28.9° (focus breathing).'),
      ('For the 3.71 mm lens of Worked example 2 at <i>f</i>/2.8 instead of <i>f</i>/2.0, what are the hyperfocal distance and the near limit when focusing at that distance?',
       r'\(H = 3.71^2/(2.8 \cdot 0.0058) + 3.71 = 852\) mm; focusing there gives a near limit of 426 mm.'),
      ('An equidistant fisheye has <i>f</i> = 1.2 mm and <i>p</i> = 2.0 µm. How many pixels does a 90° ray lie from the image centre, and how many pixels per degree does the lens deliver?',
       r'\(r = f\theta/p = 600 \cdot \pi/2 = 942\) pixels; density \(= 600 \cdot \pi/180 = 10.5\) pixels per degree.'),
      ('Show that, for a rectilinear lens, the radial magnification at 60° from the axis is four times that on the axis.',
       r'\(dr/d\theta = f/\cos^2\theta\); at 60° \(\cos^2\theta = 0.25\), so the magnification is \(4f\).')]
interview = [
    '<section class="chapter interview" id="ch-interview">',
    '<h2><span class="num">5</span>Questions, misconceptions and exercises</h2>',
    sec('s-5-1', '5.1', 'Common misconceptions', mis),
    sec('s-5-2', '5.2', 'Exercises',
        '<p>Work them on paper first; open a question for the answer.</p>\n' +
        '\n'.join(f'<details><summary><span>{q}</span></summary><div class="answer"><p>{a}</p></div></details>' for q, a in EX)),
    '</section>']

reading = [
    '<section class="chapter" id="ch-reading">',
    '<h2><span class="num">6</span>Further reading</h2>',
    '<ul>',
    '<li>E. Hecht, <i>Optics</i>, Pearson. A thorough treatment of geometrical and wave optics.</li>',
    '<li>W. J. Smith, <i>Modern Optical Engineering</i>, McGraw-Hill. Lens design practice, aberrations and MTF.</li>',
    '<li>R. Kingslake and R. B. Johnson, <i>Lens Design Fundamentals</i>, Academic Press. How compound lenses are built and why.</li>',
    '<li>R. Hartley and A. Zisserman, <i>Multiple View Geometry in Computer Vision</i>, Cambridge University Press. The pinhole model and calibration.</li>',
    '<li>J. Kannala and S. S. Brandt, "A generic camera model and calibration method for conventional, wide-angle, and fish-eye lenses," <i>IEEE Transactions on Pattern Analysis and Machine Intelligence</i>, 2006.</li>',
    '<li>D. Scaramuzza, A. Martinelli and R. Siegwart, "A toolbox for easily calibrating omnidirectional cameras," <i>IROS</i>, 2006.</li>',
    '<li>C. Mei and P. Rives, "Single view point omnidirectional camera calibration from planar grids," <i>ICRA</i>, 2007.</li>',
    '<li>V. Usenko, N. Demmel and D. Cremers, "The double sphere camera model," <i>3DV</i>, 2018.</li>',
    '<li>Machine-vision lens and sensor application notes from lens and camera manufacturers: real MTF curves, distortion plots and chief-ray-angle limits.</li>',
    '</ul>',
    '<p>The formulas here are first-order engineering models. Real lens data, mechanical drawings, MTF curves, distortion plots, chief-ray-angle constraints, spectral response and production tolerances should be checked when designing a final system.</p>',
    '</section>']

S += '\n'.join(ch2 + ch3 + cheat + interview + reading) + '\n</main>\n</div>\n</body>\n</html>\n'
S = S.replace('../img/optics-a/', '../img/optics/')
S = S.replace('Converted from Chapter_1_Light_Lenses_and_the_Sensor_Plane.pdf.',
              'Converted from Chapter_1_Light_Lenses_and_the_Sensor_Plane.pdf (chapter 1) and camera_optics_book_chapter.pdf (chapters 2–3, parts of 4–5).')

for left in ('id="f-p', 'todo-crop', '<pre data-p', 'class="formula"', '">(1.'):
    if left in S:
        print('  ! still contains', left, S.count(left))
finalize.finalize(S, SLUG, img_src=IMG)
