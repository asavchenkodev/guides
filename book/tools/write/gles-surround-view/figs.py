"""Figures of ch/gles-surround-view.html (the four figures of sections 13 and 14 are inline in src.html)."""
from pathlib import Path
from svglib import Svg, Timeline, C
HERE = Path(__file__).resolve().parent
IMG = '../img/gles-surround-view/'
FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def pic(s, x, y, w, h, name, alt=''):
    s.raw(f'<image href="{IMG}{name}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"/>')


@fig('one-frame')
def _():
    s = Svg(600, 232, 'g11', 'Four fisheye camera images on the left are turned by the GPU into one 3D view of the car on the right')
    for i, (n, l) in enumerate([('front', 'front'), ('left', 'left mirror'), ('rear', 'rear'), ('right', 'right mirror')]):
        x, y = 6 + (i % 2) * 96, 16 + (i // 2) * 92
        pic(s, x, y, 92, 73.6, f'sv-cam-{n}.jpg'); s.text(x + 46, y + 82, l, size=6.4, fill=C['muted'])
    s.text(100, 10, 'Input: 4 × 1920×1536, 30 per second', size=6.8, weight=600)
    s.line(202, 104, 236, 104, C['teal'], 1.6, arrow='t'); s.text(219, 97, 'GPU', size=7, weight=600, fill=C['teal_d'])
    pic(s, 242, 16, 352, 198, 'sv-bowl.jpg'); s.text(418, 10, 'Output: one 1920×1080 picture from a camera that does not exist', size=6.8, weight=600)
    s.text(300, 226, 'Test scene rendered for this chapter with a real OpenGL ES 3 program.', size=6, fill=C['muted'])
    return s.render()


@fig('journey')
def _():
    s = Svg(600, 176, 'g12', 'Time line of frame 1234 from exposure to the display')
    t = Timeline(s, ['Sensor', 'ISP', 'CPU', 'GPU', 'Display'], x0=62, y0=22, lane_h=20, gap=6, t0=0, t1=62)
    t.seg(0, 0, 26, 'expose and read out 1234', 'work'); t.seg(1, 4, 28, 'process rows as they arrive', 'work')
    t.seg(2, 28, 30, '', 'run'); t.seg(3, 30, 40, 'draw 1234', 'run'); t.seg(4, 43.3, 60, 'scan out 1234', 'lock')
    t.seg(4, 26.6, 43.3, 'still shows 1233', 'idle')
    s.text(t.x(31), t.y(2) + 13, 'pick frames, send orders', size=6, anchor='start', fill=C['muted'])
    t.seg(0, 33.3, 59.3, 'frame 1235', 'idle')
    for v in (26.6, 43.3, 60):
        s.line(t.x(v), 14, t.x(v), 150, C['violet'], 0.6, dash='2 2')
    s.text(t.x(43.3), 10, 'vblank', size=6.2, fill=C['violet']); s.text(t.x(26.6), 10, 'vblank', size=6.2, fill=C['violet'])
    s.text(t.x(41.6), t.y(3) + 13, 'wait', size=5.8, fill=C['amber_d'])
    t.axis([0, 10, 20, 30, 40, 50, 60], 'ms')
    return s.render()


@fig('draw')
def _():
    s = Svg(600, 208, 'g21', 'The steps of one draw call for the front camera mesh')
    X = [6, 126, 246, 366, 486]
    T = [('Buffers', ['12,221 vertices:', 'position, uv, weight', '+ index list'], 'idle'), ('Vertex shader', ['once per vertex:', 'place the point', 'on the screen'], 'run'),
         ('Rasterizer', ['fixed hardware:', 'triangle to pixels,', 'interpolate uv'], 'work'), ('Fragment shader', ['once per pixel:', 'read the camera', 'image at uv'], 'run'),
         ('Blend + write', ['fixed hardware:', 'add colour × weight', 'to the target'], 'work')]
    for x, (a, b, k) in zip(X, T):
        s.box(x, 14, 108, 58, a, b, kind=k, size=6.4)
    for x in X[:-1]:
        s.line(x + 108, 43, x + 120, 43, C['muted'], 1.1, arrow='a')
    # triangle with pixels
    s.path('M150,92 L226,104 L170,164 Z', C['teal'], 1.2, C['teal_bg'])
    for (x, y, l, dx, dy) in ((150, 92, 'uv (0.41, 0.66)', 0, -4), (226, 104, 'uv (0.44, 0.65)', 10, -4), (170, 164, 'uv (0.42, 0.70)', 0, 11)):
        s.circle(x, y, 2.4, C['red'], C['red']); s.text(x + dx, y + dy, l, size=5.8)
    s.line(238, 128, 268, 128, C['teal'], 1.2, arrow='t')
    for i in range(9):
        for j in range(8):
            cx, cy = 280 + i * 10 + 5, 90 + j * 10 + 5
            a = ((288 - 280) + 0, 0)
            p = (280 + (cx - 280), cy)
            x1, y1, x2, y2, x3, y3 = 284, 92, 366, 105, 306, 166
            d1 = (cx - x2) * (y1 - y2) - (x1 - x2) * (cy - y2); d2 = (cx - x3) * (y2 - y3) - (x2 - x3) * (cy - y3); d3 = (cx - x1) * (y3 - y1) - (x3 - x1) * (cy - y1)
            ins = not ((min(d1, d2, d3) < 0) and (max(d1, d2, d3) > 0))
            s.rect(cx - 5, cy - 5, 10, 10, C['teal'] if ins else C['paper'], C['line'], 0.4, 0)
    s.text(325, 180, 'every covered pixel gets', size=6, fill=C['muted']); s.text(325, 188, 'its own interpolated uv', size=6, fill=C['muted'])
    s.line(378, 128, 408, 128, C['teal'], 1.2, arrow='t')
    pic(s, 414, 88, 100, 80, 'sv-cam-front.jpg'); s.rect(452, 141, 9, 9, 'none', C['red'], 1.2, 0)
    s.text(464, 180, 'and one lookup in', size=6, fill=C['muted']); s.text(464, 188, 'the camera texture', size=6, fill=C['muted'])
    s.text(60, 126, 'One triangle', size=6.8, weight=600); s.text(60, 136, 'of the mesh:', size=6.8, weight=600)
    return s.render()


@fig('objects')
def _():
    s = Svg(600, 190, 'g22', 'The GLES objects of the surround view renderer and what each one holds')
    s.text(80, 12, 'Made at start-up, never changed', size=6.6, weight=600); s.text(300, 12, 'Used by every draw call', size=6.6, weight=600); s.text(520, 12, 'Where the pixels go', size=6.6, weight=600)
    s.box(8, 20, 150, 34, 'Vertex + index buffer (VBO, IBO)', ['one remap mesh per camera'], 'idle', 6)
    s.box(8, 62, 150, 34, 'Program', ['compiled and linked shaders'], 'idle', 6)
    s.box(8, 104, 150, 34, 'Vertex array (VAO)', ['how to read the vertex bytes'], 'idle', 6)
    s.box(8, 146, 150, 34, 'Textures of the car', ['paint, glass, reflections'], 'idle', 6)
    s.box(225, 72, 150, 48, 'glDrawElements', ['“draw these triangles with', 'everything that is bound now”'], 'run', 6.2)
    s.box(225, 20, 150, 34, 'Camera textures', ['one per camera slot, new pixels', ], 'wait', 6)
    s.box(225, 140, 150, 34, 'Uniform buffer (UBO)', ['view matrix, colour gains'], 'wait', 6)
    s.line(300, 54, 300, 71, C['amber'], 1.1, arrow='m'); s.line(300, 140, 300, 121, C['amber'], 1.1, arrow='m')
    for y in (37, 79, 121, 163):
        s.path(f'M158,{y} C195,{y} 190,96 223,96', C['muted'], 0.9, arrow='a')
    s.box(442, 40, 150, 44, 'Default framebuffer', ['belongs to the EGL surface:', 'the next picture for the display'], 'lock', 6)
    s.box(442, 108, 150, 44, 'Framebuffer object (FBO)', ['a texture used as a target:', 'for a pass that is read again'], 'lock', 6)
    s.path('M375,90 C410,88 405,62 440,62', C['violet'], 1.1); s.path('M375,102 C410,104 405,130 440,130', C['violet'], 1.1)
    s.text(300, 187, 'Amber: changes every frame. Grey: fixed after start-up.', size=6, fill=C['muted'])
    return s.render()


@fig('nv12')
def _():
    s = Svg(600, 214, 'g31', 'Memory layout of one NV12 frame with 1920 visible pixels per row and a pitch of 2048 bytes')
    x0, y0, w, p = 78, 24, 240, 256
    s.rect(x0, y0, w, 96, C['navy_bg'], C['ink'], rx=0); s.rect(x0 + w, y0, p - w, 96, C['grey_bg'], C['line'], rx=0)
    s.rect(x0, y0 + 96, w, 48, C['amber_bg'], C['amber'], rx=0); s.rect(x0 + w, y0 + 96, p - w, 48, C['grey_bg'], C['line'], rx=0)
    s.text(x0 + w / 2, y0 + 46, 'Y plane: brightness, 1 byte per pixel', size=7, weight=600); s.text(x0 + w / 2, y0 + 58, '1536 rows', size=6.4, fill=C['muted'])
    s.text(x0 + w / 2, y0 + 118, 'CbCr plane: colour, pairs of bytes', size=7, weight=600, fill=C['amber_d']); s.text(x0 + w / 2, y0 + 130, '768 rows, one pair for 2×2 pixels', size=6.4, fill=C['muted'])
    s.line(x0, y0 - 6, x0 + w, y0 - 6, C['ink'], 0.9, arrow='k', start_arrow=True); s.text(x0 + w / 2, y0 - 10, 'width: 1920 bytes', size=6.2)
    s.line(x0, y0 + 152, x0 + p, y0 + 152, C['red'], 0.9, arrow='r', start_arrow=True); s.text(x0 + p / 2, y0 + 161, 'pitch: 2048 bytes from one row to the next', size=6.2, fill=C['red'])
    s.text(x0 + p + 6, y0 + 70, 'padding', size=6, fill=C['muted'], anchor='start')
    s.text(x0 - 5, y0 + 6, 'offset 0', size=6, anchor='end', mono=True); s.text(x0 - 5, y0 + 102, '3,145,728', size=6, anchor='end', mono=True); s.text(x0 - 5, y0 + 144, '4,718,592', size=6, anchor='end', mono=True)
    s.text(478, 22, 'A 4×4 pixel corner', size=7, weight=600)
    for j in range(4):
        for i in range(4):
            s.rect(424 + i * 27, 30 + j * 22, 27, 22, C['navy_bg'], C['ink'], 0.5, 0); s.text(437.5 + i * 27, 44 + j * 22, f'Y{j}{i}', size=6, mono=True)
    for j in range(2):
        for i in range(2):
            s.rect(424 + i * 54, 130 + j * 22, 27, 22, C['amber_bg'], C['amber'], 0.6, 0); s.rect(451 + i * 54, 130 + j * 22, 27, 22, C['amber_bg'], C['amber'], 0.6, 0)
            s.text(437.5 + i * 54, 144 + j * 22, f'Cb{j}{i}', size=6, mono=True, fill=C['amber_d']); s.text(464.5 + i * 54, 144 + j * 22, f'Cr{j}{i}', size=6, mono=True, fill=C['amber_d'])
    s.rect(424, 30, 54, 44, 'none', C['red'], 1.6, 0); s.rect(424, 130, 54, 22, 'none', C['red'], 1.6, 0); s.path('M418,52 C402,80 402,120 418,140', C['red'], 1.0, arrow='r')
    s.text(478, 187, 'four pixels share one colour pair', size=6.2, fill=C['red'])
    s.text(130, 208, 'Y(x, y) at  y · 2048 + x', size=6.2, mono=True); s.text(400, 208, 'CbCr(x, y) at  3,145,728 + (y / 2) · 2048 + 2 · (x / 2)', size=6.2, mono=True)
    return s.render()


@fig('layouts')
def _():
    s = Svg(600, 158, 'g32', 'Three different ways to put four camera images into one memory block')
    cams = ['front', 'left', 'rear', 'right']; col = [(C['navy_bg'], C['ink']), (C['teal_bg'], C['teal']), (C['green_bg'], C['green']), (C['violet_bg'], C['violet'])]
    s.text(8, 13, 'A  camera after camera', size=7, weight=600, anchor='start')
    x = 8
    for c, (f, k) in zip(cams, col):
        s.rect(x, 20, 64, 24, f, k, rx=0); s.text(x + 32, 34, f'{c} Y', size=6.2); s.rect(x + 64, 20, 32, 24, f, k, rx=0); s.text(x + 80, 34, 'CbCr', size=6.2); x += 96
    s.text(8, 62, 'B  all Y planes, then all colour planes', size=7, weight=600, anchor='start')
    x = 8
    for c, (f, k) in zip(cams, col):
        s.rect(x, 69, 64, 24, f, k, rx=0); s.text(x + 32, 83, f'{c} Y', size=6.2); x += 64
    for c, (f, k) in zip(cams, col):
        s.rect(x, 69, 32, 24, f, k, rx=0); s.text(x + 16, 83, 'CbCr', size=6.2); x += 32
    s.text(200, 112, 'memory address →', size=6.2, fill=C['muted'])
    s.text(200, 130, 'A and B: import four images from the same block,', size=6.4); s.text(200, 140, 'each with its own offsets.', size=6.4)
    s.text(500, 13, 'C  one 2×2 picture', size=7, weight=600)
    for i, (c, (f, k)) in enumerate(zip(cams, col)):
        s.rect(430 + (i % 2) * 70, 20 + (i // 2) * 34, 70, 34, f, k, rx=0); s.text(465 + (i % 2) * 70, 39 + (i // 2) * 34, f'{c} Y', size=6.2)
        s.rect(430 + (i % 2) * 70, 88 + (i // 2) * 17, 70, 17, f, k, rx=0); s.text(465 + (i % 2) * 70, 99 + (i // 2) * 17, 'CbCr', size=6)
    s.text(500, 134, 'C: import one image and choose', size=6.4); s.text(500, 144, 'the quarter with the uv values.', size=6.4)
    return s.render()


@fig('names')
def _():
    s = Svg(600, 150, 'g41', 'One camera buffer has a different name on each level, from memory pages to a GLES texture')
    X = [6, 126, 246, 366, 486]
    T = [('Memory pages', ['where the bytes are'], 'idle', 'allocator'), ('dma-buf', ['kernel object that', 'keeps them alive'], 'work', 'Linux kernel'), ('fd = 27', ['a number for it in', 'one process'], 'work', 'process'),
         ('EGLImage', ['fd + format + pitch', '+ offset + modifier'], 'run', 'EGL'), ('Texture 14', ['what the shader', 'reads'], 'run', 'GLES')]
    for x, (a, b, k, w) in zip(X, T):
        s.box(x, 26, 108, 46, a, b, kind=k, size=6.3); s.text(x + 54, 18, w, size=6.2, fill=C['muted'])
    for x in X[:-1]:
        s.line(x + 108, 49, x + 120, 49, C['muted'], 1.1, arrow='a')
    s.text(300, 90, 'No arrow copies a pixel. Each step only adds a description.', size=7, weight=600, fill=C['teal_d'])
    s.rect(6, 100, 588, 42, C['grey_bg'], C['line'])
    s.text(16, 114, 'Start-up, once per slot:', size=6.6, weight=600, anchor='start'); s.text(120, 114, 'eglCreateImage, glGenTextures, glEGLImageTargetTexture2DOES  →  table[camera][slot] = texture', size=6.2, anchor='start', mono=True)
    s.text(16, 131, 'Every frame:', size=6.6, weight=600, anchor='start'); s.text(120, 131, 'glBindTexture(GL_TEXTURE_EXTERNAL_OES, table[camera][slot])', size=6.2, anchor='start', mono=True)
    return s.render()


@fig('states')
def _():
    s = Svg(600, 128, 'g52', 'The life cycle of a camera slot and of a display target; the GPU is the reader of one and the writer of the other')
    def loop(y, title, T, col):
        s.text(6, y + 18, title, size=6.8, weight=600, anchor='start')
        X = [92, 220, 348, 476]
        for x, (a, b, k) in zip(X, T):
            s.box(x, y, 100, 30, a, [b], kind=k, size=6)
        for x in X[:-1]:
            s.line(x + 100, y + 15, x + 126, y + 15, col, 1.1, arrow='t')
        s.path(f'M526,{y + 30} L526,{y + 40} L142,{y + 40} L142,{y + 32}', C['muted'], 0.9, arrow='a')
    loop(8, 'Camera slot', [('free', 'owner: camera', 'idle'), ('writing', 'owner: camera', 'work'), ('ready', 'owner: renderer', 'wait'), ('GPU reads', 'owner: GPU', 'run')], C['teal'])
    loop(70, 'Display target', [('free', 'owner: renderer', 'idle'), ('GPU writes', 'owner: GPU', 'run'), ('queued', 'owner: display', 'wait'), ('on screen', 'owner: display', 'lock')], C['teal'])
    s.text(334, 58, 'the fence of the draw call signals: only now is the slot free', size=6, fill=C['muted']); s.text(334, 120, 'the next flip takes effect: only now is the target free', size=6, fill=C['muted'])
    return s.render()


def dyn(w, h, fid, lab, gid, pre=None):
    s = Svg(w, h, fid, lab)
    if pre:
        pre(s)
    s.raw(f'<g id="{gid}"></g>')
    return s.render()


FIGS['ow-plot'] = dyn(600, 200, 'g51', 'Time line that shows which engine owns each camera slot and each display target', 'ow-dyn')


def _me(s):
    s.text(105, 12, 'Mesh on the ground, seen from above', size=6.8, weight=600);
    s.rect(84, 200, 42, 26, C['ink'], C['ink'], rx=5); s.text(105, 216, 'car', size=7, fill='#fff')
    pic(s, 262, 8, 325, 260, 'sv-cam-front.jpg')
    s.line(212, 120, 250, 120, C['teal'], 1.5, arrow='t'); s.text(231, 112, 'project', size=6.4, fill=C['teal_d'])
    s.text(8, 250, '● vertex: exact   ', size=6.4, anchor='start', fill=C['red']); s.text(8, 260, 'blue-green: straight lines the GPU uses', size=6.4, anchor='start', fill=C['teal_d']); s.text(8, 270, 'yellow (right): where the lines really are', size=6.4, anchor='start', fill=C['amber_d'])


FIGS['me-plot'] = dyn(600, 276, 'g61', 'The mesh on the ground and the same mesh projected into the front camera image', 'me-dyn', _me)
FIGS['po-plot'] = dyn(600, 262, 'g72', 'Top view of the car with one pole; two coloured smears show where the front and left camera paint it', 'po-dyn')


@fig('bowl-pair')
def _():
    s = Svg(600, 184, 'g73', 'The same scene on a flat surface and on a bowl surface')
    pic(s, 6, 16, 290, 163, 'sv-flat.jpg'); pic(s, 304, 16, 290, 163, 'sv-bowl.jpg')
    s.text(151, 11, 'Flat surface', size=7, weight=600); s.text(449, 11, 'Bowl surface', size=7, weight=600)
    return s.render()


@fig('passes')
def _():
    s = Svg(600, 196, 'g81', 'Two ways to order the render passes and the memory traffic of each')
    s.text(8, 14, 'Direct: everything in one pass', size=7.2, weight=600, anchor='start')
    s.box(8, 22, 98, 38, '4 camera images', ['read'], 'idle', 6.2); s.box(150, 22, 250, 38, 'One render pass', ['4 camera meshes → car → glass → lines and text'], 'run', 6.3); s.box(446, 22, 146, 38, 'Display target', ['1 write: 8.3 MB'], 'lock', 6.2)
    s.line(106, 41, 148, 41, C['muted'], 1.1, arrow='a'); s.line(400, 41, 444, 41, C['muted'], 1.1, arrow='a')
    s.text(8, 90, 'With an intermediate picture', size=7.2, weight=600, anchor='start')
    s.box(8, 98, 98, 38, '4 camera images', ['read'], 'idle', 6.2); s.box(130, 98, 96, 38, 'Pass 1', ['stitch'], 'run', 6.3); s.box(256, 98, 100, 38, 'Texture in DRAM', ['write 8.3 + read 8.3 MB'], 'wait', 5.9)
    s.box(386, 98, 86, 38, 'Pass 2', ['car, glass, lines'], 'run', 6.3); s.box(498, 98, 94, 38, 'Display target', ['1 write: 8.3 MB'], 'lock', 6.2)
    for a, b in ((106, 128), (226, 254), (356, 384), (472, 496)):
        s.line(a, 117, b, 117, C['muted'], 1.1, arrow='a')
    s.rect(8, 152, 584, 36, C['grey_bg'], C['line']); s.text(300, 166, 'One 1920×1080 RGBA8 picture = 8.3 MB. The extra write and read cost 16.6 MB per frame:', size=6.6)
    s.text(300, 179, '498 MB/s at 30 frames per second, 995 MB/s at 60.', size=6.8, weight=600, fill=C['amber_d'])
    return s.render()


@fig('pacing')
def _():
    s = Svg(600, 168, 'g91', 'Frame pacing on a 60 Hz display: 12 ms of GPU work always fits, 18 ms misses every second vblank')
    x0, sc = 84, 5.0; V = 16.667
    for k in range(7):
        s.line(x0 + k * V * sc, 12, x0 + k * V * sc, 146, C['violet'], 0.6, dash='2 2')
    s.text(x0, 9, 'vblank', size=6, fill=C['violet']); s.text(x0 + V * sc, 9, '16.7 ms', size=6, fill=C['violet']); s.text(x0 + 2 * V * sc, 9, '33.3 ms', size=6, fill=C['violet'])
    def seg(a, b, y, t, k):
        from svglib import KIND
        f, st, tx = KIND[k]; s.rect(x0 + a * sc, y, (b - a) * sc - 1, 17, f, st, 0.7, 2); s.text(x0 + (a + b) / 2 * sc, y + 11, t, size=6.2, fill=tx)
    s.text(78, 33, 'GPU 12 ms', size=6.6, anchor='end', weight=600); s.text(78, 53, 'display', size=6.4, anchor='end', fill=C['muted'])
    for k in range(6):
        seg(k * V, k * V + 12, 22, f'{k + 1}', 'run')
        if k: seg(k * V, (k + 1) * V, 42, f'shows {k}', 'ok')
    s.text(78, 91, 'GPU 18 ms', size=6.6, anchor='end', weight=600); s.text(78, 111, 'display', size=6.4, anchor='end', fill=C['muted'])
    for k in range(3):
        seg(2 * k * V, 2 * k * V + 18, 80, f'{k + 1}', 'wait')
        if k: seg(2 * k * V, 2 * (k + 1) * V, 100, f'shows {k} twice', 'bad')
    s.text(334, 71, '60 new pictures per second', size=6.4, fill=C['green_d']); s.text(334, 131, '30 new pictures per second: 1.3 ms too much costs a whole refresh', size=6.4, fill=C['red'])
    s.text(334, 160, 'Drawn for the simple case where the next frame starts only after a vblank (two targets).', size=6, fill=C['muted'])
    return s.render()


@fig('paths')
def _():
    s = Svg(600, 160, 'g92', 'Three ways for the finished picture to reach the display')
    R = [(12, 'Through a compositor', [('Surround view', 'run'), ('Weston: GPU mixes windows', 'wait'), ('Display controller', 'lock')], '+ up to one refresh (16.7 ms)', C['amber_d']),
         (62, 'Hardware plane', [('Surround view', 'run'), ('Weston: only assigns the plane', 'ok'), ('Display controller', 'lock')], 'no extra copy, plane rules apply', C['green_d']),
         (112, 'Direct DRM/KMS', [('Surround view', 'run'), ('atomic commit with a fence', 'ok'), ('Display controller', 'lock')], 'no compositor, you own the display', C['green_d'])]
    for y, t, b, n, col in R:
        s.text(6, y + 18, t, size=6.8, weight=600, anchor='start')
        for (l, k), x, w in zip(b, (104, 206, 366), (82, 138, 86)):
            s.box(x, y, w, 28, l, [], kind=k, size=5.8)
        s.line(186, y + 14, 204, y + 14, C['muted'], 1.1, arrow='a'); s.line(344, y + 14, 364, y + 14, C['muted'], 1.1, arrow='a')
        s.text(460, y + 17, n, size=6.3, anchor='start', fill=col)
    return s.render()


@fig('bottleneck')
def _():
    s = Svg(600, 214, 'g101', 'Decision tree that finds the bottleneck of the renderer with three measurements')
    def q(x, y, w, t, r): s.box(x, y, w, 36, t, r, 'work', 6.2)
    def a(x, y, w, t, r, k='run'): s.box(x, y, w, 56, t, r, k, 6.1)
    q(12, 10, 190, '1. Is the GPU time per frame high?', ['timer query, not a CPU clock'])
    q(300, 10, 200, '2. Draw at half width and half height.', ['Does the GPU time drop to about ¼?'])
    s.line(202, 28, 298, 28, C['teal'], 1.1, arrow='t'); s.text(250, 23, 'yes', size=6.4, fill=C['teal_d'])
    s.line(107, 46, 107, 78, C['muted'], 1.1, arrow='a'); s.text(114, 64, 'no', size=6.4, anchor='start')
    q(12, 80, 190, '3. Is the render thread busy or asleep?', ['CPU trace'])
    a(300, 80, 140, 'Pixels or memory', ['fewer full-screen passes,', 'cheaper shader, less overdraw,', 'smaller target'])
    a(452, 80, 140, 'Vertices or draw calls', ['simpler car model,', 'coarser mesh where', 'the error allows it'])
    s.path('M370,46 L370,78', C['teal'], 1.1, arrow='t'); s.text(376, 64, 'yes', size=6.4, anchor='start', fill=C['teal_d']); s.path('M470,46 C500,58 520,60 522,78', C['muted'], 1.1, arrow='a'); s.text(520, 62, 'no', size=6.4, anchor='start')
    a(12, 148, 140, 'Busy: driver work', ['shader compile, new objects', 'or many small draws', 'in the frame loop'])
    a(164, 148, 140, 'Asleep: waiting', ['fence, vblank, a lock,', 'or no free buffer;', 'look who holds it'], 'wait')
    s.line(70, 116, 70, 146, C['muted'], 1.1, arrow='a'); s.line(180, 116, 200, 146, C['muted'], 1.1, arrow='a')
    s.box(330, 156, 262, 42, 'All fine, but the picture is late?', ['Count the frames that wait in queues:', 'each one adds a full frame of delay.'], 'lock', 6.2)
    return s.render()


@fig('memory')
def _():
    s = Svg(600, 112, 'g102', 'Memory budget of the example renderer, in MiB')
    items = [('camera slots 4 × 18', 72.0, C['navy_bg'], C['ink']), ('3 display targets', 23.7, C['violet_bg'], C['violet']), ('depth 4×', 31.6, C['red_bg'], C['red']), ('colour 4×', 31.6, C['red_bg'], C['red']), ('car', 12, C['teal_bg'], C['teal']), ('meshes', 1.4, C['amber_bg'], C['amber'])]
    tot = sum(i[1] for i in items); x, k = 10, 580 / tot
    for n, v, f_, c in items:
        w = v * k; s.rect(x, 22, w, 34, f_, c, rx=0)
        if w > 30:
            s.text(x + w / 2, 37, n, size=6.2); s.text(x + w / 2, 47, f'{v:g}', size=6.4, weight=600)
        else:
            s.line(x + w / 2, 56, x + w / 2, 66, c, 0.8); s.text(min(x + w / 2, 575), 74, f'{n} {v:g}', size=6.2)
        x += w
    s.text(10, 14, f'About {tot:.0f} MiB if everything is really allocated', size=7, weight=600, anchor='start')
    s.text(300, 92, 'The two red parts are the 4× multisample buffers. On a tile-based GPU they can live only in on-chip memory', size=6.3, fill=C['muted']); s.text(300, 102, 'and need no DRAM at all, if they are created and discarded the right way (section 8.4).', size=6.3, fill=C['muted'])
    return s.render()


@fig('bisect')
def _():
    s = Svg(600, 150, 'g111', 'Test ladder for a black screen: from the display back to the camera')
    T = [('Clear to red', 'display, surface,', 'swap'), ('Fixed triangle', 'shader, viewport,', 'draw state'), ('Test texture', 'uv values,', 'sampler'), ('Known NV12 file', 'pitch, offsets,', 'colour matrix'), ('One live camera', 'import, fences,', 'slot table'), ('Four cameras', 'calibration,', 'weights')]
    for i, (a, b, c) in enumerate(T):
        x = 6 + i * 99
        s.box(x, 24, 90, 30, f'{i + 1}. {a}', [], 'run', 6); s.line(x + 45, 54, x + 45, 72, C['muted'], 0.9, arrow='a')
        s.rect(x, 74, 90, 34, C['grey_bg'], C['line']); s.text(x + 45, 88, b, size=6.2); s.text(x + 45, 98, c, size=6.2)
        if i < 5: s.line(x + 90, 39, x + 98, 39, C['teal'], 1.1, arrow='t')
    s.text(300, 14, 'Go right as long as the picture is correct', size=6.8, weight=600)
    s.text(300, 126, 'The first test that fails names the layer with the fault. Everything to the left of it is proven to work.', size=6.8, fill=C['red'])
    return s.render()


@fig('modules')
def _():
    s = Svg(600, 206, 'g121', 'Portable parts and platform parts of the renderer')
    s.rect(6, 6, 588, 94, C['teal_bg'], C['teal'], 0.8); s.text(16, 20, 'Portable: the same code on every car computer', size=7, weight=600, anchor='start', fill=C['teal_d'])
    for x, t, r in ((16, 'Surround renderer', ['meshes, weights, gains']), (162, '3D car + overlays', ['model, light, guide lines']), (308, 'Frame picker', ['newest complete set of 4']), (454, 'Telemetry', ['frame ids, times, drops'])):
        s.box(x, 32, 130, 36, t, r, 'idle', 6.2)
    s.text(300, 88, 'sees only:  Texture view · Fence · Size, format, colour space · Frame id and time', size=6.6, mono=False, weight=600)
    s.rect(6, 112, 588, 88, C['amber_bg'], C['amber'], 0.8); s.text(16, 126, 'Platform layer: one version per system', size=7, weight=600, anchor='start', fill=C['amber_d'])
    for x, t, r in ((16, 'Linux, open drivers', ['V4L2 · dma-buf · sync_file', 'DRM/KMS or Wayland']), (162, 'NVIDIA DRIVE', ['SIPL · NvSciBuf · NvSciSync', 'NvDisplay / DRM']), (308, 'TI Jacinto', ['OpenVX graph on R5F/C7x', 'dma-buf into PowerVR']), (454, 'Your test bench', ['frames from files', 'picture to a PNG'])):
        s.box(x, 136, 130, 52, t, r, 'idle', 6)
    for x in (81, 227, 373, 519):
        s.line(x, 112, x, 102, C['amber'], 1.1, arrow='m')
    return s.render()


FIGS['interactive-js'] = (HERE / 'interactive.js').read_text(encoding='utf-8')
