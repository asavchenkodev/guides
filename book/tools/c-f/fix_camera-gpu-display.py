#!/usr/bin/env python3
"""Hand fixes for camera-gpu-display.html (run after fix_common.py)."""
import html, re, sys
sys.path.insert(0, sys.path[0])
from fix_lib import *

path = sys.argv[1]
s = open(path).read()

# leftover chapter keyword pills (the rest were dropped as navigation)
s = s.replace('<p><strong>QNX Screen, Android</strong></p>\n', '').replace('<p><strong>frame-rate cadence</strong></p>\n', '')

# 6.2 EGL objects: grid came out garbled -> list (PDF p.24)
s = sub_block(s, r'<div class="cards"><div class="card"><p><strong>EGLDisplay</strong>.*?</div></div>', '''<ul>
<li><strong>EGLDisplay</strong> — a connection to the native platform (a Wayland connection, a GBM device, an EGLDevice). Obtained with <code>eglGetPlatformDisplay</code> and initialised with <code>eglInitialize</code>.</li>
<li><strong>EGLConfig</strong> — the pixel format you want for rendering: bits per colour channel, alpha, depth buffer, MSAA. Chosen with <code>eglChooseConfig</code>.</li>
<li><strong>EGLSurface</strong> — where rendering goes: a window surface backed by a chain of buffers the platform will display, or an off-screen pbuffer. Many camera apps render into their own framebuffer objects instead.</li>
<li><strong>EGLContext</strong> — the GLES state: bound objects, shaders, settings. It is current on exactly one thread at a time (<code>eglMakeCurrent</code>), a frequent source of multi-threading bugs.</li>
</ul>''')

# 10.2 symptom atlas: four text-only grids -> one grid with the cropped images
atlas = [
    ('Reference', 'Correct decode: NV12, BT.709, full range, real stride.'),
    ('Solid green', 'Buffer all zeros — never written (capture not started, wrong buffer index, fence ignored). YUV(0,0,0) is green.'),
    ('Diagonal shear', 'Wrong stride / pitch: each row starts a little off. Check pitch vs width and alignment.'),
    ('Red ↔ blue in colours, sky orange', 'U and V swapped: NV12 read as NV21 (or UYVY vs VYUY).'),
    ('Red car turns blue', 'RGB channel order swapped: RGBA vs BGRA, or ABGR fourcc confusion (DRM vs GL naming).'),
    ('Two small copies, wrong colours', 'Wrong bytes per pixel: 2-byte UYVY interpreted as 4-byte RGBA.'),
    ('Scrambled blocks', 'Tiled or compressed buffer read as linear: modifier lost or ignored on import.'),
    ('Washed out, grey blacks', 'Limited-range data (16–235) decoded as full range.'),
    ('Crushed blacks, clipped highlights', 'Full-range data decoded as limited range.'),
    ('Slightly wrong reds and greens', 'Matrix mismatch: BT.709 data decoded with BT.601 (or vice versa).'),
    ('Too dark, too saturated', 'Gamma applied twice (sRGB texture on already gamma-encoded data, or ISP + shader both).'),
    ('Horizontal break when moving', 'Tearing: flip outside vblank, single buffering, or writing a buffer still being scanned.'),
]
w, h = img_size('atlas-1.jpg', path)
cards = ''.join(
    '<div class="card"><img src="../img/camera-gpu-display/atlas-%d.jpg" width="%d" height="%d" alt="%s" loading="lazy"><b>%s</b><p>%s</p></div>'
    % (i + 1, w, h, t, t, d) for i, (t, d) in enumerate(atlas))
s = sub_block(s, r'<div class="cards"><div class="card"><b>Reference Correct decode.*?Horizontal break when moving</strong>.*?</div></div>',
              '<div class="cards atlas">' + cards + '</div>')

# drop the empty 4th column of the "symptom over time" table
s = drop_empty_cols(s, 'SYMPTOM OVER TIME')

# 10.5: labels lifted out of figure 10.3 + full-size crop
s = sub_block(s, r'<p><strong>Reading one photo</strong></p>\s*<div class="cards">.*?ECU pipeline</b></div></div>\s*', '')
w, h = img_size('f-10-3.png', path)
s = re.sub(r'(f-10-3\.png" )width="\d+" height="\d+"', r'\1width="%d" height="%d"' % (w, h), s)

# 13.1 KPI tiles -> table (PDF p.49)
kpi = [('≤ 2 s', 'power-on / reverse to first rear image (FMVSS 111)'),
       ('100–150 ms', 'typical glass-to-glass target for surround view; ~200 ms ceiling for mirror replacement'),
       ('30 / 60', 'camera fps / display Hz, with an integer ratio for smooth cadence'),
       ('0', 'dropped or repeated frames per hour in steady state — measured, not assumed'),
       ('&lt; 60–70%', 'DRAM bandwidth utilisation at peak load, leaving headroom for bursts'),
       ('&lt; 70%', 'GPU busy time per frame, measured at the thermally throttled clock'),
       ('p99', 'report frame time and latency as distributions (p50/p99/max), never averages only'),
       ('FTTI', 'time to detect a frozen/stale image and reach the safe state')]
s = sub_block(s, r'<div class="cards"><div class="card"><b>≤ 2 s</b>.*?</div></div>',
              '<table class="rows"><tbody>' + ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % r for r in kpi) + '</tbody></table>')

# 13.3: the last two cards were emitted twice
s = sub_block(s, r'(SAFETY AND VALIDATION</b><ul>.*?</ul></div></div>)\s*<div class="cards"><div class="card"><b>SAFETY AND VALIDATION</b>.*?</ul></div></div>', r'\1')

# 13.5 glossary (4-column table) -> dl.glossary
s = table_to_glossary(s, 's-13-5')

# 13.2 thirty-second explanations and 13.4 myths -> interview chapter; renumber what stays in chapter 13
m2, m4 = section(s, 's-13-2'), section(s, 's-13-4')
expl = re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', m2.group(0), re.S)
myths = re.findall(r'<tr><td>(.*?)</td><td>(.*?)</td></tr>', m4.group(0), re.S)
s = s.replace(m2.group(0), '', 1).replace(m4.group(0), '', 1)
for old, new in (('13.3', '13.2'), ('13.5', '13.3')):
    s = s.replace('<section id="s-%s">' % old.replace('.', '-'), '<section id="s-%s">' % new.replace('.', '-'))
    s = s.replace('<span class="num">%s</span>' % old, '<span class="num">%s</span>' % new)
def plain(t):
    return re.sub(r'</?strong>', '', t).strip()
QX = {'Pipeline': 'How does a camera frame get from the sensor to the display?',
      'SerDes & CSI-2': 'Why do automotive cameras need a SerDes link, and what does CSI-2 add?',
      'ISP': 'What does the ISP do?',
      'DMA & zero-copy': 'What do DMA and zero-copy mean in a camera pipeline?',
      'GPU': 'What does the GPU do in surround view?',
      'GLES & EGL': 'What is the difference between OpenGL ES and EGL?',
      'Display': 'How does the display controller show frames without tearing?',
      'Wayland vs NullWS': 'When would you use a Wayland compositor, and when render directly to the display?',
      'Async & fences': 'How do pipeline stages hand buffers to each other, and what decides latency?',
      'Safety': 'What is the main safety risk of a camera display, and how is it caught?'}
def myth_q(q):
    q = re.sub(r'^\s*["“]\s*|\s*["”]\s*$', '', q.strip())
    return '“%s” True or false?' % q
s = add_interview(s, [
    ('Explain it in thirty seconds', [(QX.get(html.unescape(plain(t)), 'Explain %s in thirty seconds.' % plain(t)), '<p>%s</p>' % a.strip(), 'Explain') for t, a in expl]),
    ('Myths and realities', [(myth_q(q), '<p>False. %s</p>' % a.strip(), 'Myth') for q, a in myths])],
    intro='Short spoken answers for reviews and customer meetings. Each one fits in about thirty seconds; the chapters above hold the detail.',
    before=r'</main>')

open(path, 'w').write(s)
print('fixed', path)

# captions that overflowed into body paragraphs
s = open(path).read()
s = set_caption(s, 'f-2-4', '. A fixed pool of buffers circulates between driver and application. Buffers are allocated once at start-up; nothing is allocated per frame. With <code>V4L2_MEMORY_DMABUF</code> the buffers can be allocated elsewhere (by the GPU, the display or a heap) and only their file descriptors circulate — the basis of zero-copy (chapter 4).', ['start-up; nothing'])
s = set_caption(s, 'f-7-4', '. Framebuffers wrap memory, planes read framebuffers, a CRTC blends planes and generates timing, encoders, bridges and connectors carry the signal out. <code>modetest</code> (libdrm) lists all of them and their properties on any Linux system.', ['timing, encoders'])
s = set_caption(s, 'f-8-3', '. The rendering code is identical in both cases (chapter 6); what differs is who owns the display and what happens inside <code>eglSwapBuffers</code>.', ['the display and what'])
open(path, 'w').write(s)
