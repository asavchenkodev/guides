#!/usr/bin/env python3
"""Real-image figures for ch/optics.html (image thread, 2026-11-14).

Writes insert blocks into ./insert/ (picked up by ../apply.py optics):
  3-fisheye-photo.html  Figure 1.15  comma10k wide (fisheye) vs narrow camera, same instant   after f-1-14
  4-lens-inside.html    Figure 2.1   schematic of a wide-angle M12 lens (architecture drawing)  append s-2-2
  5-flare-ghosts.html   Figure 2.2   real sun flare + ghosts on the comma10k wide camera        append s-2-3
Coordinates of the sun / ghosts were measured on the full-resolution source (1928 x 1208):
sun ~(740,180) (blurred-luminance peak 709,133; disc partly behind the tree top), green ghost (860,417),
orange ghost streak centre (1220,1083), image centre (964,604). Angles from the centre: 62.2, 60.9, 61.9 deg.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
INK, MUTED, ACC, RED = '#1d232b', '#5d6672', '#2f6fb0', '#c4473a'
CREDIT_C10K = ('<span class="g-credit">Images: <a href="https://github.com/commaai/comma10k">comma10k dataset</a>, '
               'comma.ai, MIT licence; %s</span>')


def halo(x, y, s, size=11, anchor='start', fill=INK, weight='normal'):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" '
            f'stroke="#fff" stroke-width="3" stroke-linejoin="round" paint-order="stroke">{s}</text>')


def txt(x, y, s, size=11, anchor='start', fill=INK, weight='normal'):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{s}</text>'


# ---------------------------------------------------------------- Figure 1.15: fisheye vs narrow camera
def fig_fisheye():
    # HTML grid instead of one SVG so the two photos stack on a phone instead of shrinking side by side
    cell = ('<div><div style="font-size:.85rem;font-weight:600;margin:0 0 .3rem">%s</div>'
            '<img src="../img/optics/%s" width="900" height="564" loading="lazy" alt="%s" '
            'style="display:block;width:100%%;height:auto;border-radius:4px"></div>')
    s = ['<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.8rem">',
         cell % ('Wide road camera (fisheye-type lens)', 'tunnel-wide.jpg',
                 'Road tunnel through a fisheye-type wide camera: curved wall seams, black corners, darker rim'),
         cell % ('Narrow road camera, same instant', 'tunnel-narrow.jpg',
                 'The same tunnel through the narrow camera: straight wall seams, much smaller field of view'),
         '</div>']
    cap = ('<figcaption><b>Figure 1.15</b> One moment in a road tunnel, recorded by two cameras of the same '
           'dashcam unit behind the windscreen. The first view comes from the wide camera, a fisheye-type lens: its wall seams are '
           'straight in the world but bend more the farther they run from the image centre, while the lane line '
           'heading for the vanishing point, nearly a radial line, stays almost straight (Section 1.7.3). The black '
           'corners lie outside the image circle, which is about as wide as the sensor and taller than it, so the '
           'top and bottom are cut: a case between the circular and the wide-circle fisheye of Figure 1.14. '
           'Brightness also falls off towards the rim (vignetting, Section 2.3). The second view comes from the narrow camera, a '
           'near-rectilinear lens of about 40° horizontal field of view (openpilot lists a pixel focal length of '
           '2648 px for its 1928 px width, Equation 1.7). Its seams are straight, and the whole frame shows only a '
           'small central part of the wide view at much higher pixels per degree (Section 1.7.5). openpilot\'s own '
           'source remarks that the single focal length it lists for the wide camera is probably wrong because '
           'magnification is not consistent across the frame: a fisheye cannot be described by one pinhole focal '
           'length, which is why it needs the angle-based model of Section 1.7.6.'
           + CREDIT_C10K % 'pair 00010 of the imgs2 set, downscaled.' + '</figcaption>')
    return '<!-- after: f-1-14 -->\n<figure id="f-fisheye-photo">' + ''.join(s) + cap + '</figure>\n'


# ---------------------------------------------------------------- Figure 2.1: inside a wide-angle M12 lens
def fig_lens():
    ay = 120                                            # optical axis
    glass = 'fill="#dce8f4" stroke="#2f6fb0" stroke-width="1.2"'
    plastic = 'fill="#e6f1e6" stroke="#3f8f4a" stroke-width="1.2"'
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 282" role="img" '
         'aria-label="Schematic cross-section of a wide-angle M12 camera lens: front negative menisci, positive element, '
         'aperture stop, cemented doublet, asphere, IR-cut filter, sensor cover glass and sensor, with the rear '
         'principal plane behind the last element" font-family="-apple-system, Segoe UI, Roboto, Arial, sans-serif">']
    # holder and PCB
    s.append('<path d="M232 24 H352 M232 216 H352" stroke="#8a8f98" stroke-width="2" fill="none"/>')
    s.append('<rect x="352" y="14" width="8" height="212" fill="#3f7a4a" opacity=".85"/>')
    s.append(txt(356, 10, 'PCB', 10, 'middle', MUTED))
    # barrel with thread zig-zag where it sits in the holder
    s.append('<path d="M44 32 H294 M44 208 H294 M44 32 V48 M44 208 V192" stroke="#5d6672" stroke-width="2" fill="none"/>')
    zz = ' '.join(f'L{x} {28 if i % 2 else 32}' for i, x in enumerate(range(236, 294, 4)))
    zz2 = ' '.join(f'L{x} {212 if i % 2 else 208}' for i, x in enumerate(range(236, 294, 4)))
    s.append(f'<path d="M232 32 {zz}" stroke="#5d6672" stroke-width="1" fill="none"/>')
    s.append(f'<path d="M232 208 {zz2}" stroke="#5d6672" stroke-width="1" fill="none"/>')
    s.append(txt(120, 26, 'lens barrel', 10, 'middle', MUTED))
    s.append(txt(262, 18, 'M12 × 0.5 thread in holder', 10, 'middle', MUTED))
    s.append(f'<path d="M346 216 l6 0 l0 -6 z" fill="{RED}" opacity=".8"/>')
    # axis
    s.append(f'<line x1="20" y1="{ay}" x2="372" y2="{ay}" stroke="{MUTED}" stroke-width=".8" stroke-dasharray="6 3 1 3"/>')
    # elements
    s.append(f'<path d="M66 40 Q36 120 66 200 L78 180 Q30 120 78 60 Z" {glass}/>')                # 1 front meniscus
    s.append(f'<path d="M108 62 Q88 120 108 178 L116 166 Q90 120 116 74 Z" {glass}/>')            # 2 second meniscus
    s.append(f'<path d="M150 82 Q128 120 150 158 L166 158 Q188 120 166 82 Z" {glass}/>')           # 3 positive
    s.append(f'<path d="M190 52 V94 M190 146 V188" stroke="{INK}" stroke-width="3"/>')            # 4 stop
    s.append(f'<path d="M212 86 Q196 120 212 154 L228 154 Q236 120 228 86 Z" {glass}/>')           # 5a doublet +
    s.append('<path d="M228 86 Q236 120 228 154 L242 156 Q238 120 242 84 Z" '
             'fill="#c7d9ee" stroke="#2f6fb0" stroke-width="1.2"/>')                               # 5b doublet -
    s.append(f'<path d="M264 80 Q250 100 256 120 Q250 140 264 160 L280 164 Q292 120 280 76 Z" {plastic}/>')  # 6 asphere
    s.append('<rect x="304" y="72" width="5" height="96" fill="#f3e3c3" stroke="#b7790f" stroke-width="1"/>')  # 7 IR
    s.append('<rect x="331" y="80" width="4" height="80" fill="#eef1f4" stroke="#5d6672" stroke-width="1"/>')  # 8 cover
    s.append(f'<rect x="338" y="82" width="6" height="76" fill="{INK}"/>')                           # 9 sensor
    # rear principal plane H' (behind the glass: retrofocus)
    s.append(f'<line x1="318" y1="58" x2="318" y2="182" stroke="{RED}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    s.append(txt(318, 52, 'H′', 12, 'middle', RED, '600'))
    # number badges
    for n, x in enumerate([60, 104, 157, 190, 228, 272, 306, 326, 346], 1):
        s.append(f'<circle cx="{x}" cy="236" r="7.5" fill="#fff" stroke="{INK}" stroke-width="1"/>')
        s.append(txt(x, 239.5, str(n), 10, 'middle', INK, '600'))
    # dimension lines: EFL from H' to sensor, BFL from last surface to sensor
    def dim(x1, x2, y, label):
        return (f'<path d="M{x1} {y-4} V{y+4} M{x2} {y-4} V{y+4} M{x1} {y} H{x2}" stroke="{INK}" stroke-width="1"/>'
                + txt((x1 + x2) / 2, y - 4, label, 10, 'middle', INK))
    s.append(dim(318, 338, 258, 'EFL'))
    s.append(dim(287, 338, 276, 'back focal length'))
    # legend
    leg = ['Front negative meniscus',
           'Second negative meniscus',
           'Positive element',
           'Aperture stop (f-number)',
           'Cemented doublet (colour)',
           'Asphere, often moulded plastic',
           'IR-cut filter',
           'Sensor cover glass',
           'Image sensor on the PCB']
    for i, t in enumerate(leg):
        y = 44 + i * 19
        s.append(f'<circle cx="392" cy="{y-4}" r="7" fill="#fff" stroke="{INK}" stroke-width="1"/>')
        s.append(txt(392, y - 0.5, str(i + 1), 9.5, 'middle', INK, '600'))
        s.append(txt(405, y, t, 10.5))
    y = 44 + 9 * 19 + 6
    s.append(f'<path d="M386 {y-4} l6 0 l0 -6 z" fill="{RED}" opacity=".8"/>')
    s.append(txt(405, y, 'Glue after active alignment', 10.5))
    s.append(f'<line x1="388" y1="{y+15}" x2="396" y2="{y+15}" stroke="{RED}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    s.append(txt(405, y + 19, 'H′: rear principal plane', 10.5))
    s.append('</svg>')
    cap = ('<figcaption><b>Figure 2.1</b> Inside a wide-angle M12 lens of the kind used in vehicle and robot cameras '
           '(schematic: element count and shapes are typical, not a real prescription). The strongly curved negative '
           'front group accepts rays from far off axis and hands them on at gentler angles; the positive groups '
           'behind the aperture stop form the image, and the cemented doublet pairs two glasses so their colour '
           'errors cancel (Section 2.3). This negative-then-positive layout is a <i>retrofocus</i> design: the rear '
           'principal plane H′ lies behind the last element, so the back focal length, from the last glass surface '
           'to the sensor, is longer than the effective focal length. That gap is what leaves room for the IR-cut '
           'filter and the sensor cover glass (whose focus shift is Equation 1.12), and it is why the lens-to-sensor '
           'distance on a drawing is not the focal length. In production the barrel is screwed into the holder, '
           'focused against a target and glued.</figcaption>')
    return '<!-- append: s-2-2 -->\n<figure class="paper" id="f-2-1">' + ''.join(s) + cap + '</figure>\n'


# ---------------------------------------------------------------- Figure 2.2: flare and ghosts (real)
def fig_flare():
    k = 600 / 1928                                   # full-res source -> svg units
    W, H = 600, 1208 * k
    P = lambda x, y: (round(x * k, 1), round(y * k, 1))
    c, sun, g1, g2 = P(964, 604), P(740, 180), P(860, 417), P(1220, 1083)
    dx, dy = c[0] - sun[0], c[1] - sun[1]
    a = (round(sun[0] - .25 * dx, 1), round(sun[1] - .25 * dy, 1))
    b = (round(c[0] + 1.75 * dx, 1), round(c[1] + 1.75 * dy, 1))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.1f}" role="img" '
         'aria-label="Wide fisheye-type camera looking towards a low sun: veiling glare, two ghosts on the line '
         'through the sun and the image centre, and a windscreen reflection" '
         'font-family="-apple-system, Segoe UI, Roboto, Arial, sans-serif">']
    s.append(f'<image href="../img/optics/sun-ghosts.jpg" x="0" y="0" width="{W}" height="{H:.1f}"/>')
    s.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#fff" stroke-width="3" opacity=".7"/>')
    s.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{RED}" stroke-width="1.4" stroke-dasharray="6 4"/>')
    s.append(f'<circle cx="{sun[0]}" cy="{sun[1]}" r="13" fill="none" stroke="{RED}" stroke-width="1.6"/>')
    s.append(f'<path d="M{c[0]-7} {c[1]} H{c[0]+7} M{c[0]} {c[1]-7} V{c[1]+7}" stroke="#fff" stroke-width="4"/>')
    s.append(f'<path d="M{c[0]-7} {c[1]} H{c[0]+7} M{c[0]} {c[1]-7} V{c[1]+7}" stroke="{RED}" stroke-width="1.8"/>')
    s.append(f'<circle cx="{g1[0]}" cy="{g1[1]}" r="9" fill="none" stroke="{RED}" stroke-width="1.6"/>')
    s.append(f'<circle cx="{g2[0]}" cy="{g2[1]}" r="17" fill="none" stroke="{RED}" stroke-width="1.6"/>')
    s.append(halo(sun[0] - 18, sun[1] - 14, 'sun (clipped) and veiling glare', 14, 'end', weight='600'))
    s.append(halo(g1[0] + 14, g1[1] + 4, 'ghost 1', 14, weight='600'))
    s.append(halo(c[0] + 12, c[1] + 16, 'image centre ≈ optical axis', 14, weight='600'))
    s.append(halo(g2[0] + 22, g2[1] + 4, 'ghost 2', 14, weight='600'))
    s.append(halo(30, 112, 'dashboard reflected in the', 13))
    s.append(halo(30, 128, 'windscreen: not the lens', 13))
    s.append('</svg>')
    cap = ('<figcaption><b>Figure 2.2</b> Flare on the wide camera of Figure 1.15, driving towards a low sun. The '
           'haze around the sun is veiling glare: scattered light that lifts the dark tones and lowers contrast over '
           'a large part of the frame. The two small coloured blobs are ghosts, out-of-focus images of the sun formed '
           'by double reflections between lens surfaces. Both lie on the line through the sun and the image centre '
           '(measured directions from the centre: sun 62°, ghosts 61° and 62°), one between them and one on the '
           'opposite side, as rotational symmetry predicts. The large grey shapes in the upper left are the '
           'dashboard reflected in the windscreen, a reminder that not every artefact comes from the lens.'
           + CREDIT_C10K % 'image 00200_e of the imgs2 set, downscaled; markings added.' + '</figcaption>')
    text = ('<h4 id="s-2-3-flare">Flare and ghosts</h4>\n'
            '<p>Some image defects do not come from the imaging mapping at all but from stray light. Every glass–air '
            'surface reflects a little light: about 4 % for uncoated glass of index 1.5, typically well under 1 % with '
            'an anti-reflection coating. Light reflected twice, once backwards and once forwards again, reaches the '
            'sensor as a ghost, an out-of-focus image of a bright source, often tinted by the coatings and shaped by '
            'the aperture. Light scattered by the barrel wall, edges, dust and the coatings adds veiling glare, a haze '
            'that lowers contrast around the source. In a rotationally symmetric lens a ghost always lies on the line '
            'through the source and the optical centre (Figure 2.2), which is how ghosts are told apart from real '
            'objects. For a vehicle camera this matters because a low sun or oncoming headlights can produce blobs a '
            'detector may take for lights or objects; coatings, blackened barrels and baffles reduce it, and '
            'validation sweeps a bright source across the field to measure what is left.</p>\n')
    return ('<!-- append: s-2-3 -->\n<div id="optics-flare">' + text + '<figure class="paper" id="f-2-2">'
            + ''.join(s) + cap + '</figure></div>\n')


if __name__ == '__main__':
    out = HERE / 'insert'
    (out / '3-fisheye-photo.html').write_text(fig_fisheye(), encoding='utf-8')
    (out / '4-lens-inside.html').write_text(fig_lens(), encoding='utf-8')
    (out / '5-flare-ghosts.html').write_text(fig_flare(), encoding='utf-8')
    print('wrote 3 insert blocks')
