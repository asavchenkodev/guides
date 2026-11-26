"""Figures for ch/build-containers.html (inline SVG). Run through tools/write/assemble.py."""
from svglib import Svg, Timeline, C, KIND

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


def arrow(s, x1, y1, x2, y2, col='a', sw=1.0, dash=None):
    from svglib import ARROWS
    s.line(x1, y1, x2, y2, ARROWS[col], sw, arrow=col, dash=dash)


def chip(s, x, y, w, h, rows, kind='idle', size=6.2, mono=True):
    """A file/artefact: small box with monospace rows."""
    fill, stroke, tc = KIND[kind]
    s.rect(x, y, w, h, fill, stroke, rx=2, extra=' stroke-dasharray="0"')
    lh = size * 1.35
    y0 = y + h / 2 - (len(rows) - 1) * lh / 2 + size * 0.35
    for i, r in enumerate(rows):
        s.text(x + w / 2, y0 + i * lh, r, size=size, fill=tc, mono=mono)


@fig('toolchain')
def _():
    s = Svg(540, 236, 'f11', 'The toolchain: preprocessor, compiler, assembler, linker and loader')
    s.text(12, 14, 'per translation unit — runs once per changed .cpp, in parallel', size=7, weight=700, anchor='start', fill=C['teal_d'])
    y, h = 24, 62
    items = [('f', 8, 58, ['luma.cpp', '+ luma.h', '+ <vector>']),
             ('s', 80, 72, 'Preprocess', ['cpp (g++ -E)', '#include, #define,', '#if']),
             ('f', 166, 58, ['luma.ii', '~21 000', 'lines']),
             ('s', 238, 88, 'Compile', ['cc1plus / clang:', 'front end → IR →', 'optimiser → back end']),
             ('f', 340, 50, ['luma.s', 'AArch64', 'assembly']),
             ('s', 404, 60, 'Assemble', ['as', '(binutils)']),
             ('f', 478, 54, ['luma.o', 'ELF object', '+ symbols']),
             ]
    prev = None
    for it in items:
        if it[0] == 'f':
            _, x, w, rows = it
            chip(s, x, y + 10, w, h - 20, rows)
        else:
            _, x, w, title, rows = it
            s.box(x, y, w, h, title, rows, 'work', size=6.2)
        if prev is not None:
            arrow(s, prev + 1, y + h / 2, x - 2, y + h / 2)
        prev = x + w
    s.text(12, 112, 'whole program — once per build', size=7, weight=700, anchor='start', fill=C['ink'])
    s.text(352, 112, 'on the target — at every program start', size=7, weight=700, anchor='start', fill=C['violet'])
    y2 = 122
    chip(s, 8, y2, 74, 74, ['main.o', 'luma.o', 'libfoo.a', 'libstdc++.so', 'libc.so'], size=6.1)
    arrow(s, 83, y2 + 37, 96, y2 + 37)
    s.box(98, y2, 96, 74, 'Link', ['ld / lld / mold:', 'resolve symbols,', 'lay out sections,', 'patch addresses'], 'work', size=6.2)
    arrow(s, 195, y2 + 37, 208, y2 + 37)
    chip(s, 210, y2 + 12, 82, 50, ['cam_stats', 'ELF executable', 'NEEDED libs'])
    s.line(318, y2 - 18, 318, y2 + 82, C['muted'], 0.8, dash='4 3')
    s.text(334, y2 + 33, 'deploy', size=6.0, fill=C['muted'])
    arrow(s, 293, y2 + 37, 352, y2 + 37)
    s.box(354, y2, 92, 74, 'Load', ['kernel: execve,', 'map segments;', 'ld.so: libraries,', 'GOT, constructors'], 'lock', size=6.2)
    arrow(s, 447, y2 + 37, 460, y2 + 37)
    chip(s, 462, y2 + 12, 70, 50, ['process', 'running', 'main()'], kind='run')
    s.text(270, 230, 'the build system (CMake + Ninja) decides which of these commands to run; the package manager supplies the libraries', size=6.4, fill=C['muted'])
    return s.render()


@fig('elf')
def _():
    s = Svg(520, 268, 'f31', 'ELF sections (linker view) mapped to segments (loader view)')
    s.text(110, 14, 'Section headers — the linker\'s view', size=7.5, weight=700)
    s.text(420, 14, 'Program headers — the loader\'s view', size=7.5, weight=700)
    s.rect(30, 22, 160, 18, C['navy_bg'], C['ink'], rx=2)
    s.text(110, 34, 'ELF header: 7f 45 4c 46 · AArch64 · entry', size=6.2, mono=False)
    secs = [('.interp', 'R', 1), ('.dynsym .dynstr .gnu.version', 'R', 1), ('.rela.dyn .rela.plt', 'R', 1), ('.plt', 'X', 1),
            ('.text', 'X', 2), ('.rodata .eh_frame', 'R', 1),
            ('.init_array .fini_array', 'W', 1), ('.dynamic .got', 'W', 1), ('.data', 'W', 1), ('.bss (no bytes in file)', 'B', 1),
            ('.symtab .strtab', 'N', 1), ('.debug_* (with -g)', 'N', 1)]
    y = 46
    pos = []
    for name, k, hh in secs:
        hgt = 14 * hh
        kind = {'R': 'work', 'X': 'run', 'W': 'wait', 'B': 'wait', 'N': 'idle'}[k]
        fill, stroke, tc = KIND[kind]
        extra = ' stroke-dasharray="3 2"' if k == 'B' else ''
        s.rect(30, y, 160, hgt, fill, stroke, rx=1, extra=extra)
        s.text(110, y + hgt / 2 + 2.3, name, size=6.3, fill=tc, mono=True)
        pos.append((y, y + hgt))
        y += hgt + 1.5
    segs = [(0, 5, 'LOAD  R E', 'code + read-only data', 'run'), (6, 9, 'LOAD  RW', 'data; MemSiz > FileSiz for .bss', 'wait'),
            (10, 11, 'not loaded', 'kept for nm, gdb; removed by strip', 'idle')]
    for a, b, title, sub, kind in segs:
        y0, y1 = pos[a][0], pos[b][1]
        s.box(350, y0, 150, y1 - y0, title, [sub], kind, size=6.3)
        s.path(f'M196 {y0 + 1} H206 V{y1 - 1} H196', C['muted'], 0.9)
        arrow(s, 208, (y0 + y1) / 2, 346, (y0 + y1) / 2, 'a')
    s.text(276, pos[0][0] - 3, 'INTERP → /lib/ld-linux-aarch64.so.1', size=6.1, fill=C['violet'])
    s.text(276, pos[6][0] + 8, 'GNU_RELRO: .got etc. made read-only after relocation', size=6, fill=C['amber_d'])
    s.text(260, 262, 'legend: teal = executable, navy = read-only, amber = writable, grey = not mapped at run time', size=6.2, fill=C['muted'])
    return s.render()


@fig('resolve')
def _():
    s = Svg(540, 286, 'f32', 'Step-by-step symbol resolution by the GNU linker', svg_id='res', cls='g-dim')
    s.text(270, 13, '$ g++ main.o -lluma -lfilters -lstdc++ -lc      (inputs processed left to right)', size=7, mono=True)
    y = 24
    s.g(step='1')
    s.box(8, y, 96, 72, 'main.o', ['defines: main, frame_count', 'needs: mean_luma,', 'printf, memset,', 'operator new'], 'work', size=5.9)
    s.end()
    s.g(step='2 3')
    s.rect(112, y, 128, 72, C['grey_bg'], C['line'], rx=4)
    s.text(176, y + 10, 'libluma.a (archive)', size=6.8, weight=700)
    s.box(118, y + 16, 56, 50, 'luma.o', ['defines', 'mean_luma'], 'ok', size=5.9)
    s.box(178, y + 16, 56, 50, 'stats.o', ['defines', 'luma_hist', 'not pulled'], 'idle', size=5.9)
    s.end()
    s.g(step='3')
    s.rect(248, y, 82, 72, C['grey_bg'], C['line'], rx=4)
    s.text(289, y + 10, 'libfilters.a', size=6.8, weight=700)
    s.box(254, y + 16, 70, 50, 'blur.o', ['defines box_blur', 'nobody needs it:', 'not pulled'], 'idle', size=5.9)
    s.end()
    s.g(step='4')
    s.box(338, y, 92, 72, 'libstdc++.so', ['shared: defines', 'operator new …', 'recorded as NEEDED'], 'lock', size=5.9)
    s.box(438, y, 94, 72, 'libc.so', ['shared: defines', 'printf, memset …', 'recorded as NEEDED'], 'lock', size=5.9)
    s.end()
    # trace table
    ty = 110
    cols = [(8, 'step'), (40, 'input just read'), (180, 'defined so far'), (340, 'still undefined')]
    for x, t in cols:
        s.text(x + 2, ty, t, size=6.6, weight=700, anchor='start', fill=C['muted'])
    rows = [
        ('1', 'main.o (always whole)', 'main, frame_count', 'mean_luma, printf, memset, op new', 'work'),
        ('2', 'libluma.a → pulls luma.o', '+ mean_luma', 'printf, memset, op new', 'ok'),
        ('3', 'libfilters.a → pulls nothing', '(unchanged)', 'printf, memset, op new', 'idle'),
        ('4', 'libstdc++.so, libc.so', 'bound at run time (NEEDED)', '— empty: link succeeds', 'lock'),
    ]
    for i, (n, a, b, c, kind) in enumerate(rows):
        yy = ty + 8 + i * 26
        fill, stroke, tc = KIND[kind]
        s.g(step=n)
        s.rect(8, yy, 524, 22, fill, stroke, rx=3)
        s.text(22, yy + 14, n, size=7, weight=700, fill=tc)
        s.text(42, yy + 14, a, size=6.5, anchor='start', fill=tc)
        s.text(182, yy + 14, b, size=6.5, anchor='start', fill=tc, mono=True)
        s.text(342, yy + 14, c, size=6.5, anchor='start', fill=tc, mono=True)
        s.end()
    yy = ty + 8 + 4 * 26 + 6
    s.g(step='5')
    s.rect(8, yy, 524, 46, C['red_bg'], C['red'], rx=3)
    s.text(22, yy + 14, '5', size=7, weight=700, fill=C['red'])
    s.text(42, yy + 14, 'wrong order:  g++ -lluma main.o', size=6.6, anchor='start', fill=C['red'], mono=True)
    s.text(42, yy + 26, 'libluma.a is read while nothing is undefined → no member pulled; then main.o adds mean_luma to "undefined"', size=6.4, anchor='start', fill=C['red'])
    s.text(42, yy + 38, 'and no later input defines it →  undefined reference to `mean_luma(unsigned char const*, unsigned long)\'', size=6.4, anchor='start', fill=C['red'])
    s.end()
    return s.render()


@fig('static-shared')
def _():
    s = Svg(520, 226, 'f33', 'Static linking copies library code; shared libraries are mapped once')
    s.text(128, 13, 'Static: libluma.a copied at link time', size=7.6, weight=700)
    s.text(392, 13, 'Shared: libluma.so mapped at run time', size=7.6, weight=700)
    s.line(260, 6, 260, 220, C['line'], 0.8, dash='3 3')
    # static
    s.text(14, 32, 'disk', size=6.6, weight=700, anchor='start', fill=C['muted'])
    for i, name in enumerate(['cam_stats', 'logger']):
        x = 40 + i * 110
        s.rect(x, 24, 96, 46, C['navy_bg'], C['ink'], rx=3)
        s.text(x + 48, 35, name, size=6.6, weight=700, mono=True)
        s.box(x + 6, 40, 40, 24, None, ['own code'], 'work', size=5.8)
        s.box(x + 50, 40, 40, 24, None, ['luma copy'], 'run', size=5.8)
    s.text(14, 104, 'RAM', size=6.6, weight=700, anchor='start', fill=C['muted'])
    for i, name in enumerate(['process A', 'process B']):
        x = 40 + i * 110
        s.rect(x, 92, 96, 60, C['grey_bg'], C['line'], rx=3)
        s.text(x + 48, 103, name, size=6.4, weight=700)
        s.box(x + 6, 108, 40, 38, None, ['code', 'data'], 'work', size=5.8)
        s.box(x + 50, 108, 40, 38, None, ['luma code', 'luma data'], 'run', size=5.8)
        arrow(s, x + 48, 71, x + 48, 90)
    s.text(128, 172, 'two copies on disk and in RAM; no run-time dependency;', size=6.3, fill=C['muted'])
    s.text(128, 182, 'a fix in luma means relinking every program', size=6.3, fill=C['muted'])
    # shared
    for i, name in enumerate(['cam_stats', 'logger']):
        x = 280 + i * 80
        s.rect(x, 24, 70, 46, C['navy_bg'], C['ink'], rx=3)
        s.text(x + 35, 35, name, size=6.6, weight=700, mono=True)
        s.box(x + 6, 40, 58, 24, None, ['code + NEEDED'], 'work', size=5.6)
    chip(s, 446, 30, 66, 34, ['libluma.so.1', 'one file'], kind='run')
    arrow(s, 479, 65, 479, 81, 't')
    s.rect(290, 83, 222, 22, C['teal_bg'], C['teal'], rx=3)
    s.text(401, 97, 'physical RAM (page cache): luma code, one copy', size=6.3, fill=C['teal_d'], weight=700)
    for i, (name, addr) in enumerate([('process A', '0x7f12…'), ('process B', '0x7fa9…')]):
        x = 280 + i * 120
        s.rect(x, 124, 106, 60, C['grey_bg'], C['line'], rx=3)
        s.text(x + 53, 135, name, size=6.4, weight=700)
        s.box(x + 6, 140, 40, 38, None, ['code', 'data'], 'work', size=5.8)
        s.box(x + 50, 140, 50, 18, None, [f'luma @ {addr}'], 'run', size=5.6)
        s.box(x + 50, 160, 50, 18, None, ['luma data (own)'], 'wait', size=5.6)
        arrow(s, x + 75, 106, x + 75, 138, 't')
    s.text(392, 204, 'mapped at a different virtual address in each process', size=6.3, fill=C['muted'])
    s.text(392, 214, 'code pages shared read-only; each process has private writable data pages', size=6.3, fill=C['muted'])
    return s.render()


@fig('exec')
def _():
    s = Svg(540, 214, 'f41', 'From execve to main: kernel, dynamic loader, program')
    lanes = [('kernel', 'lock'), ('ld.so (user space)', 'run'), ('program', 'work')]
    for i, (name, _) in enumerate(lanes):
        yy = 22 + i * 62
        s.text(8, yy + 28, name, size=7, weight=700, anchor='start')
        s.line(78, yy + 26, 532, yy + 26, C['line'], 0.6, dash='2 2')
    steps = [
        (0, 80, 'execve()', ['open file,', 'check ELF header', '(AArch64?)']),
        (0, 160, 'map segments', ['LOAD → memory', 'random base (PIE)', 'map INTERP ld.so']),
        (0, 240, 'new stack', ['argv, envp,', 'auxv (entry,', 'phdr address)']),
        (1, 240, 'read DYNAMIC', ['NEEDED,', 'RUNPATH,', 'symbol tables']),
        (1, 320, 'load libraries', ['search RUNPATH,', 'ld.so.cache;', 'mmap each .so']),
        (1, 400, 'relocate', ['fill GOT, check', 'GLIBC_x versions,', 'RELRO → read-only']),
        (1, 470, 'init', ['library', 'constructors']),
        (2, 400, '_start', ['crt1.o →', '__libc_start_main']),
        (2, 470, 'main()', ['after the', 'program\'s own', 'constructors']),
    ]
    boxes = []
    for lane, x, t, rows in steps:
        w = 64 if x < 470 else 62
        yy = 22 + lane * 62 + 2
        s.box(x, yy, w, 50, t, rows, lanes[lane][1], size=5.9)
        boxes.append((lane, x, w, yy))
    def link(a, b):
        la, xa, wa, ya = boxes[a]
        lb, xb, wb, yb = boxes[b]
        if la == lb:
            arrow(s, xa + wa + 1, ya + 25, xb - 2, yb + 25)
        else:
            arrow(s, xa + wa / 2, ya + 51, xb + wb / 2 if xb != xa else xb + 10, yb - 2)
    link(0, 1); link(1, 2); link(2, 3); link(3, 4); link(4, 5); link(5, 6)
    arrow(s, 502, 22 + 62 + 53, 502, 22 + 124 - 1)
    s.text(498, 22 + 62 + 62, 'jump to entry', size=5.8, fill=C['muted'], anchor='end')
    arrow(s, 465, 22 + 124 + 27, 469, 22 + 124 + 27)
    s.text(160, 206, 'a static executable has no INTERP: the kernel jumps straight to _start and the middle lane disappears', size=6.3, fill=C['muted'])
    return s.render()


@fig('plt')
def _():
    s = Svg(520, 224, 'f42', 'A call through the PLT and GOT into a shared library')
    s.rect(10, 20, 230, 110, C['grey_bg'], C['line'], rx=4)
    s.text(125, 32, 'cam_stats (executable)', size=7.2, weight=700)
    s.box(20, 40, 100, 40, '.text (read-only)', ['bl mean_luma@plt'], 'work', size=6.2)
    s.box(132, 40, 100, 40, '.plt stub (read-only)', ['ldr x17, [GOT slot]', 'br x17'], 'work', size=6.0)
    s.box(132, 88, 100, 36, '.got slot (writable)', ['&mean_luma'], 'wait', size=6.2)
    arrow(s, 121, 60, 130, 60)
    arrow(s, 182, 81, 182, 86)
    s.rect(280, 20, 230, 110, C['grey_bg'], C['line'], rx=4)
    s.text(395, 32, 'libluma.so.1 (mapped anywhere)', size=7.2, weight=700)
    s.box(300, 44, 190, 44, '.text (read-only, shared)', ['mean_luma:  ldr w2, …  ret'], 'run', size=6.2)
    s.path('M233 106 C 260 106, 270 70, 298 66', C['teal'], 1.1, arrow='t')
    s.text(262, 112, 'jump', size=6.2, fill=C['teal_d'])
    s.box(190, 150, 150, 40, 'dynamic loader (ld.so)', ['writes the real address'], 'lock', size=6.2)
    arrow(s, 230, 150, 200, 126, 'm')
    s.text(350, 160, 'BIND_NOW (-z now): all slots at start,', size=6.3, anchor='start', fill=C['ink'])
    s.text(350, 170, 'then the GOT becomes read-only (full RELRO)', size=6.3, anchor='start', fill=C['ink'])
    s.text(350, 184, 'lazy: slot first points into ld.so, which', size=6.3, anchor='start', fill=C['ink'])
    s.text(350, 194, 'resolves on the first call and patches it', size=6.3, anchor='start', fill=C['ink'])
    s.text(260, 214, 'only the small writable GOT is patched per process; all code pages stay unmodified and shareable', size=6.4, fill=C['muted'])
    return s.render()


@fig('depgraph')
def _():
    s = Svg(520, 256, 'f51', 'Build dependency graph: click a file to see what rebuilds', svg_id='dg')
    W, H = 74, 24
    xs = [10]
    nodes = {}
    def node(key, x, y, label, kind, click=False):
        fill, stroke, tc = KIND[kind]
        cls = ' class="dg-node dg-click" style="cursor:pointer"' if click else ' class="dg-node"'
        s.raw(f'<g id="dg-{key.replace(".", "_")}" data-node="{key}"{cls}>')
        s.rect(x, y, W, H, fill, stroke, rx=3)
        s.text(x + W / 2, y + 15, label, size=6.6, mono=True, fill=tc)
        s.raw('</g>')
        nodes[key] = (x, y)
    s.text(10, 13, 'headers', size=6.6, weight=700, anchor='start', fill=C['muted'])
    s.text(110, 13, 'sources', size=6.6, weight=700, anchor='start', fill=C['muted'])
    node('config.h', xs[0], 50, 'config.h', 'work', True)
    node('luma.h', xs[0], 80, 'luma.h', 'work', True)
    srcs = ['main.cpp', 'luma.cpp', 'stats.cpp', 'test_luma.cpp']
    # sources on row 0, objects on row 1, library row 2, executables row 3
    sx = [110, 210, 310, 410]
    for i, n in enumerate(srcs):
        node(n, sx[i], 20, n, 'work', True)
        node(n.replace('.cpp', '.o'), sx[i], 118, n.replace('.cpp', '.o'), 'idle')
    node('libluma.a', 260, 172, 'libluma.a', 'idle')
    node('cam_stats', 140, 222, 'cam_stats', 'idle')
    node('test_luma', 380, 222, 'test_luma', 'idle')
    edges = [('main.cpp', 'main.o'), ('luma.cpp', 'luma.o'), ('stats.cpp', 'stats.o'), ('test_luma.cpp', 'test_luma.o'),
             ('config.h', 'main.o'), ('config.h', 'luma.o'), ('config.h', 'stats.o'), ('config.h', 'test_luma.o'),
             ('luma.h', 'main.o'), ('luma.h', 'luma.o'), ('luma.h', 'test_luma.o'),
             ('luma.o', 'libluma.a'), ('stats.o', 'libluma.a'),
             ('main.o', 'cam_stats'), ('libluma.a', 'cam_stats'), ('test_luma.o', 'test_luma'), ('libluma.a', 'test_luma')]
    out = []
    for a, b in edges:
        xa, ya = nodes[a]
        xb, yb = nodes[b]
        if a.endswith('.h'):
            x1, y1 = xa + W, ya + H / 2
            x2, y2 = xb + W / 2 - 14 + (8 if a == 'luma.h' else 0), yb
            d = f'M{x1} {y1} C {x2 - 20} {y1}, {x2} {y1 + 6}, {x2} {y2 - 1}'
        else:
            x1, y1 = xa + W / 2, ya + H
            x2, y2 = xb + W / 2, yb
            d = f'M{x1} {y1} L{x2} {y2 - 1}'
        out.append(f'<path class="dg-edge" data-from="{a}" data-to="{b}" d="{d}" stroke="{C["line"]}" stroke-width="0.9" fill="none" marker-end="url(#f51-aha)"/>')
    s.out[0:0] = out
    s.text(10, 134, 'objects', size=6.6, weight=700, anchor='start', fill=C['muted'])
    s.text(10, 188, 'library', size=6.6, weight=700, anchor='start', fill=C['muted'])
    s.text(10, 238, 'executables', size=6.6, weight=700, anchor='start', fill=C['muted'])
    return s.render()


@fig('cmake-phases')
def _():
    s = Svg(520, 166, 'f52', 'CMake configure, generate and build phases')
    chip(s, 8, 30, 80, 60, ['CMakeLists.txt', 'toolchain file', 'CMakePresets.json'], size=6.0)
    arrow(s, 89, 60, 100, 60)
    s.box(102, 22, 96, 76, 'Configure', ['run CMake language,', 'detect compiler,', 'try-compile tests,', 'find_package'], 'work', size=6.0)
    arrow(s, 199, 60, 210, 60)
    chip(s, 212, 36, 66, 48, ['CMakeCache.txt', 'answers kept', 'per build dir'], kind='wait', size=5.9)
    arrow(s, 279, 60, 290, 60)
    s.box(292, 30, 64, 60, 'Generate', ['write the', 'real build', 'files'], 'work', size=6.0)
    arrow(s, 357, 60, 368, 60)
    chip(s, 370, 40, 56, 40, ['build.ninja'], size=6.2)
    arrow(s, 427, 60, 436, 60)
    s.box(438, 22, 76, 76, 'Build', ['ninja runs', 'compiler and', 'linker for out-of-', 'date outputs only'], 'run', size=6.0)
    s.path('M476 99 C 476 135, 150 135, 150 100', C['muted'], 0.9, dash='3 2', arrow='a')
    s.text(313, 142, 'a changed CMakeLists.txt makes the build re-run configure and generate automatically', size=6.3, fill=C['muted'])
    s.text(245, 104, 'changing the compiler later has no effect:', size=6.1, fill=C['amber_d'])
    s.text(245, 113, 'delete the build directory', size=6.1, fill=C['amber_d'])
    s.text(260, 160, 'one source tree, many build directories: build-x86-debug, build-aarch64-release, build-asan …', size=6.4, fill=C['ink'])
    return s.render()


@fig('usage-req')
def _():
    s = Svg(520, 212, 'f53', 'CMake usage requirements propagate along target_link_libraries')
    def target(x, w, title, props, sub=None):
        s.rect(x, 26, w, 128, C['grey_bg'], C['ink'], rx=5)
        s.text(x + w / 2, 40, title, size=7.6, weight=700, mono=True)
        if sub:
            s.text(x + w / 2, 50, sub, size=5.9, fill=C['muted'])
        y = 58
        for vis, txt in props:
            kind = {'PUBLIC': 'run', 'PRIVATE': 'idle', 'INTERFACE': 'lock', 'GOT': 'ok'}[vis]
            fill, stroke, tc = KIND[kind]
            s.rect(x + 6, y, w - 12, 20, fill, stroke, rx=3)
            s.text(x + 10, y + 8.5, vis if vis != 'GOT' else 'inherited', size=5.4, weight=700, fill=tc, anchor='start')
            s.text(x + 10, y + 16.5, txt, size=6.0, fill=tc, anchor='start', mono=True)
            y += 23
    target(8, 140, 'opencv_core', [('INTERFACE', '-I /usr/include/opencv4'), ('INTERFACE', 'links libopencv_core.so')], 'imported target from find_package')
    target(190, 150, 'luma', [('PUBLIC', '-I src'), ('PUBLIC', 'cxx_std_17'), ('PRIVATE', '-Wall -Wextra'), ('GOT', 'opencv include + lib')])
    target(382, 130, 'cam_stats', [('GOT', '-I src'), ('GOT', 'cxx_std_17'), ('PRIVATE', 'main.cpp')])
    arrow(s, 149, 90, 188, 90, 't', 1.2)
    s.text(168, 84, 'PRIVATE', size=6, fill=C['teal_d'], weight=700)
    arrow(s, 341, 90, 380, 90, 't', 1.2)
    s.text(361, 84, 'PRIVATE', size=6, fill=C['teal_d'], weight=700)
    s.text(260, 172, 'luma links OpenCV PRIVATE: luma is compiled with OpenCV\'s include path, cam_stats is not (only the library is linked);', size=6.3, fill=C['muted'])
    s.text(260, 183, 'luma\'s PUBLIC include path and C++17 requirement reach cam_stats; its PRIVATE warning flags do not.', size=6.3, fill=C['muted'])
    s.text(260, 200, 'arrows: "target_link_libraries(consumer PRIVATE dependency)"', size=6.3, fill=C['ink'])
    return s.render()


@fig('cross')
def _():
    s = Svg(520, 236, 'f71', 'A cross toolchain: host programs plus a target sysroot')
    s.rect(8, 22, 316, 186, C['grey_bg'], C['line'], rx=5)
    s.text(168, 15, 'build machine: x86-64 Linux (workstation, CI runner, container)', size=7, weight=700)
    s.box(18, 30, 140, 96, 'toolchain programs', ['x86-64 executables:', 'aarch64-linux-gnu-g++ (driver)', 'cc1plus, as, ld (binutils),', 'objdump, readelf, strip', 'or Clang --target=aarch64…'], 'work', size=6.0)
    s.box(176, 30, 140, 96, 'sysroot = target files', ['AArch64 files, target layout:', 'usr/include  (headers)', 'lib, usr/lib: libc.so.6,', 'libstdc++.so.6, crt1.o,', 'libgcc, opencv, platform SDK'], 'run', size=6.0)
    chip(s, 18, 140, 70, 34, ['luma.cpp', 'main.cpp'])
    arrow(s, 89, 157, 112, 157)
    s.box(114, 136, 110, 42, 'g++ --sysroot=…', ['compile + link'], 'work', size=6.1)
    arrow(s, 88, 127, 130, 135, 'a')
    arrow(s, 248, 127, 210, 135, 't')
    s.text(262, 135, 'headers + libs', size=5.9, fill=C['teal_d'], anchor='start')
    arrow(s, 225, 157, 246, 157)
    chip(s, 248, 140, 72, 34, ['cam_stats', 'AArch64 ELF'], kind='run')
    s.text(168, 200, 'never: /usr/include or /usr/lib of the build machine', size=6.4, fill=C['red'], weight=700)
    s.rect(374, 22, 138, 186, C['navy_bg'], C['ink'], rx=5)
    s.text(443, 15, 'target: Arm64 ECU', size=7, weight=700)
    s.box(381, 40, 124, 78, 'root file system', ['/lib/ld-linux-aarch64.so.1', '/lib/libc.so.6', '/lib/libstdc++.so.6', '/opt/camstats/…'], 'run', size=6.0)
    s.box(381, 132, 124, 44, 'runs cam_stats', ['natively, or emulated', 'by qemu-aarch64 on x86'], 'ok', size=6.0)
    arrow(s, 321, 157, 379, 154, 't', 1.1)
    s.text(351, 148, 'deploy', size=6, fill=C['teal_d'])
    s.line(319, 70, 379, 70, C['amber'], 1.1, dash='4 3')
    s.text(351, 64, 'must match', size=5.8, fill=C['amber_d'], weight=700)
    s.text(351, 80, 'same', size=5.6, fill=C['amber_d'])
    s.text(351, 88, 'versions', size=5.6, fill=C['amber_d'])
    s.text(260, 228, 'best source of a sysroot: the SDK generated from the same Yocto/Buildroot build as the target image, or the vendor SDK (QNX SDP)', size=6.2, fill=C['muted'])
    return s.render()


@fig('journey')
def _():
    s = Svg(540, 222, 'f72', 'One source file from an edit to a running process on the target', svg_id='journey', cls='g-dim')
    s.text(12, 14, 'build machine — once per build', size=7.2, weight=700, anchor='start', fill=C['ink'])
    steps = [
        ('1', 'Configure', ['toolchain file,', 'find_package', '→ build.ninja'], 'work'),
        ('2', 'Compile', ['headers from', 'sysroot → IR →', 'AArch64 asm'], 'work'),
        ('3', 'Assemble', ['luma.cpp.o:', 'code, symbols,', 'relocations'], 'work'),
        ('4', 'Link', ['libluma.so.1 +', 'cam_stats: NEEDED,', 'RUNPATH, GOT'], 'work'),
        ('5', 'Package', ['install, strip,', 'keep debug info,', 'sign, deploy'], 'wait'),
    ]
    x, w, gap = 10, 96, 9
    for i, (n, t, rows, k) in enumerate(steps):
        xx = x + i * (w + gap)
        s.g(step=n)
        s.box(xx, 24, w, 62, f'{n} · {t}', rows, k, size=6.1)
        s.end()
        if i:
            arrow(s, xx - gap + 1, 55, xx - 2, 55)
    s.text(12, 112, 'target — at every start', size=7.2, weight=700, anchor='start', fill=C['violet'])
    steps2 = [
        ('6', 'execve (kernel)', ['check ELF: AArch64,', 'map LOAD segments,', 'map ld.so (INTERP)'], 'lock'),
        ('7', 'Loader', ['find libluma via $ORIGIN,', 'libc via ld.so.cache;', 'check GLIBC versions,', 'fill GOT, RELRO, init'], 'run'),
        ('8', '_start → main', ['constructors, main;', 'mean_luma via PLT/GOT', 'in shared code page'], 'ok'),
    ]
    xs = [10, 160, 330]
    ws = [136, 156, 136]
    for i, (n, t, rows, k) in enumerate(steps2):
        s.g(step=n)
        s.box(xs[i], 122, ws[i], 66, f'{n} · {t}', rows, k, size=6.1)
        s.end()
        if i:
            arrow(s, xs[i - 1] + ws[i - 1] + 1, 155, xs[i] - 2, 155)
    s.path(f'M{x + 4 * (w + gap) + w / 2} 87 C {x + 4 * (w + gap) + w / 2} 110, 78 100, 78 120', C['muted'], 1.0, arrow='a', dash='3 2')
    s.g(step='8')
    chip(s, 476, 136, 56, 38, ['mean luma', '128.0'], kind='ok')
    arrow(s, 467, 155, 474, 155, 'g')
    s.end()
    s.text(270, 210, 'the top row can be cached and reproduced; the bottom row happens again on every start of the program', size=6.3, fill=C['muted'])
    return s.render()


@fig('lto-pgo')
def _():
    s = Svg(520, 232, 'f81', 'Link-time optimisation and profile-guided optimisation')
    s.text(12, 14, 'LTO: optimise across files at link time', size=7.4, weight=700, anchor='start')
    chip(s, 10, 28, 52, 22, ['a.cpp'])
    chip(s, 10, 56, 52, 22, ['b.cpp'])
    arrow(s, 63, 39, 80, 39); arrow(s, 63, 67, 80, 67)
    s.box(82, 26, 70, 54, 'compile -flto', ['parse + early', 'optimisation'], 'work', size=6.0)
    arrow(s, 153, 39, 170, 39); arrow(s, 153, 67, 170, 67)
    chip(s, 172, 28, 66, 22, ['a.o: IR'], kind='wait')
    chip(s, 172, 56, 66, 22, ['b.o: IR'], kind='wait')
    arrow(s, 239, 39, 256, 50); arrow(s, 239, 67, 256, 58)
    s.box(258, 22, 150, 62, 'link: whole-program pass', ['inline across files, propagate', 'constants, drop unused code,', 'then generate machine code'], 'run', size=6.0)
    arrow(s, 409, 53, 426, 53)
    chip(s, 428, 38, 80, 30, ['cam_stats', 'smaller, faster'], kind='ok')
    s.text(258, 98, 'ThinLTO / WHOPR: same idea, parallel and incremental', size=6.2, fill=C['muted'], anchor='start')
    s.line(10, 110, 510, 110, C['line'], 0.7, dash='3 3')
    s.text(12, 128, 'PGO: measure first, then optimise for what really runs', size=7.4, weight=700, anchor='start')
    s.box(10, 140, 100, 50, '1 build', ['-fprofile-generate', '(instrumented)'], 'work', size=6.0)
    arrow(s, 111, 165, 128, 165)
    s.box(130, 140, 110, 50, '2 run', ['representative data:', 'recorded drives, replay'], 'wait', size=6.0)
    arrow(s, 241, 165, 258, 165)
    chip(s, 260, 148, 74, 34, ['profile', '(.gcda / .profdata)'], kind='wait', size=5.9)
    arrow(s, 335, 165, 352, 165)
    s.box(354, 140, 100, 50, '3 rebuild', ['-fprofile-use', 'hot inlined, cold out'], 'run', size=6.0)
    arrow(s, 455, 165, 466, 165)
    chip(s, 468, 148, 44, 34, ['faster', 'binary'], kind='ok')
    s.path('M404 191 C 404 216, 60 216, 60 192', C['muted'], 0.9, dash='3 2', arrow='a')
    s.text(232, 226, 'regenerate the profile when the code or the workload changes substantially', size=6.3, fill=C['muted'])
    return s.render()


@fig('vm-vs-container')
def _():
    s = Svg(520, 222, 'f91', 'Virtual machines versus containers')
    s.text(128, 13, 'Virtual machines', size=7.8, weight=700)
    s.text(392, 13, 'Containers', size=7.8, weight=700)
    s.line(260, 6, 260, 216, C['line'], 0.8, dash='3 3')
    s.box(10, 176, 236, 22, None, ['hardware: CPU, RAM, GPU, devices'], 'idle', size=6.5)
    s.box(10, 150, 236, 22, None, ['hypervisor (KVM, Xen, QNX hypervisor …)'], 'lock', size=6.5)
    for i in range(2):
        x = 10 + i * 122
        s.rect(x, 24, 114, 122, C['grey_bg'], C['line'], rx=4)
        s.text(x + 57, 36, f'VM {i + 1}', size=7, weight=700)
        s.box(x + 6, 42, 102, 26, None, ['application'], 'work', size=6.3)
        s.box(x + 6, 72, 102, 26, None, ['libraries, user space'], 'work', size=6.3)
        s.box(x + 6, 102, 102, 38, 'guest kernel', ['own drivers, own', 'scheduler'], 'run', size=6.0)
    s.line(10, 147.5, 246, 147.5, C['red'], 1.3, dash='5 3')
    s.text(128, 210, 'boundary: the small hypervisor interface', size=6.4, fill=C['red'])
    s.box(274, 176, 236, 22, None, ['hardware: CPU, RAM, GPU, devices'], 'idle', size=6.5)
    s.box(274, 112, 236, 60, 'one shared host kernel', ['drivers (GPU, camera, network), scheduler, memory', 'namespaces: private views · cgroups: limits', 'seccomp, capabilities: reduced system calls / rights'], 'run', size=6.0)
    for i in range(2):
        x = 274 + i * 122
        s.rect(x, 24, 114, 82, C['grey_bg'], C['line'], rx=4)
        s.text(x + 57, 36, f'container {i + 1}', size=7, weight=700)
        s.box(x + 6, 42, 102, 26, None, ['application (a process)'], 'work', size=6.2)
        s.box(x + 6, 72, 102, 28, None, ['image files: libraries,', 'no kernel'], 'work', size=6.0)
    s.line(274, 109, 510, 109, C['red'], 1.3, dash='5 3')
    s.text(392, 210, 'boundary: the whole system-call interface of one kernel', size=6.4, fill=C['red'])
    return s.render()


@fig('overlay')
def _():
    s = Svg(520, 238, 'f92', 'overlayfs: image layers, copy-up and whiteouts')
    files = ['/usr/bin/cmake', '/etc/apt/sources', '/opt/sysroot/…', '/etc/config.yaml', '/tmp/archive.tgz']
    fx = [150, 222, 294, 366, 438]
    for x, f in zip(fx, files):
        s.text(x + 30, 20, f, size=6.0, mono=True, fill=C['muted'])
    rows = [
        ('what the container sees (merged view)', 'ok', [('cmake', 'L2'), ('sources', 'L1'), ('sysroot', 'L3'), ('config (edited)', 'up'), (None, None)]),
        ('container layer — writable, private', 'wait', [None, None, None, ('config (copy)', ''), ('whiteout', '')]),
        ('layer 3: COPY sysroot   sha256:c3…', 'work', [None, None, ('sysroot', ''), None, ('archive.tgz', '')]),
        ('layer 2: apt install cmake g++   sha256:b7…', 'work', [('cmake', ''), None, None, ('config', ''), None]),
        ('layer 1: ubuntu:24.04 base   sha256:a1…', 'work', [None, ('sources', ''), None, None, None]),
    ]
    y = 28
    for i, (label, kind, cells) in enumerate(rows):
        fill, stroke, tc = KIND[kind]
        s.rect(8, y, 504, 30, fill if i else C['green_bg'], stroke, rx=3)
        s.lines(12, y + 12, [label], size=6.2, anchor='start', fill=tc, weight=700)
        for j, c in enumerate(cells):
            if not c:
                continue
            name = c[0]
            if name is None:
                s.text(fx[j] + 30, y + 19, '(hidden)', size=6, fill=C['muted'], italic=True)
                continue
            k = 'bad' if name == 'whiteout' else ('ok' if i == 0 else 'idle')
            f_, st, tcc = KIND[k]
            s.rect(fx[j], y + 7, 60, 16, f_, st, rx=2)
            s.text(fx[j] + 30, y + 18, name, size=5.8, fill=tcc, mono=True)
        y += 36
    # arrows: reads fall through, copy-up
    arrow(s, 180, 142, 180, 53, 't')
    s.text(186, 118, 'read falls through', size=5.8, anchor='start', fill=C['teal_d'])
    arrow(s, 396, 142, 396, 89, 'm')
    s.text(434, 155, 'copy-up on first write', size=5.8, anchor='start', fill=C['amber_d'])
    s.text(260, 222, 'image layers are read-only and shared by every container; the archive deleted in a later step still occupies layer 3', size=6.3, fill=C['muted'])
    s.text(260, 232, 'removing the container discards only its writable layer', size=6.3, fill=C['muted'])
    return s.render()


@fig('gpu-container')
def _():
    s = Svg(520, 240, 'f101', 'GPU access from a container: image, injected driver libraries, shared kernel driver')
    for i, (x, title) in enumerate([(8, 'container A: perception training'), (268, 'container B: inference test')]):
        s.rect(x, 18, 244, 124, C['grey_bg'], C['line'], rx=5)
        s.text(x + 122, 30, title, size=7, weight=700)
        s.box(x + 8, 36, 228, 22, None, ['application, PyTorch / TensorRT, cuDNN'], 'work', size=6.2)
        s.box(x + 8, 62, 228, 22, None, ['CUDA runtime (libcudart): from the image'], 'work', size=6.2)
        s.box(x + 8, 88, 228, 22, None, ['libcuda.so, libnvidia-ml.so, nvidia-smi: injected from host'], 'wait', size=6.0)
        s.box(x + 8, 114, 228, 22, None, ['/dev/nvidia0, /dev/nvidiactl, /dev/nvidia-uvm'], 'lock', size=6.0)
    s.box(8, 156, 504, 34, 'host kernel: nvidia.ko kernel-mode driver (one instance)', ['ioctl interface private to the driver version; schedules both containers\' work'], 'run', size=6.2)
    s.box(8, 198, 504, 22, None, ['GPU hardware: memory and scheduler shared by all (unless MIG / SR-IOV partitions it)'], 'idle', size=6.3)
    for x in (130, 390):
        arrow(s, x, 137, x, 154, 'a')
    s.text(260, 234, 'rules: user-mode driver = kernel driver version (hence injected) · CUDA runtime in the image ≤ the driver\'s maximum CUDA version', size=6.2, fill=C['ink'])
    return s.render()


@fig('ci')
def _():
    s = Svg(560, 262, 'f111', 'A multi-architecture CI pipeline from commit to promoted artifact')
    cols = [(8, 64, 'trigger'), (84, 112, 'build (matrix)'), (208, 112, 'test'), (332, 100, 'package'), (444, 108, 'publish → promote')]
    for x, w, t in cols:
        s.text(x + w / 2, 14, t, size=7.2, weight=700)
    s.box(8, 70, 64, 60, 'commit / MR', ['pipeline def.', 'in the repo'], 'work', size=6.0)
    builds = ['x86-64 Linux', 'aarch64 Linux', 'aarch64 QNX', 'x86-64 ASan / TSan']
    tests = ['host unit + component', 'QEMU aarch64 tests', 'HIL board (nightly)', 'sanitizer test runs']
    for i, b in enumerate(builds):
        y = 24 + i * 38
        s.box(84, y, 112, 32, b, ['toolchain image @digest'], 'work', size=5.8)
        arrow(s, 73, 100, 82, y + 16)
        s.box(208, y, 112, 32, tests[i], [], 'run' if i != 2 else 'lock', size=6.0)
        arrow(s, 197, y + 16, 206, y + 16)
    for i in range(4):
        arrow(s, 321, 24 + i * 38 + 16, 330, 90)
    s.box(332, 40, 100, 100, 'package', ['Conan packages,', 'image / Adaptive pkg,', 'SBOM (SPDX/CDX),', 'provenance,', 'signature'], 'wait', size=6.0)
    arrow(s, 433, 90, 442, 70)
    s.box(444, 40, 108, 46, 'registry: dev repo', ['immutable, tagged with', 'commit + pipeline ID'], 'ok', size=5.9)
    arrow(s, 498, 87, 498, 98, 'g')
    s.box(444, 100, 108, 46, 'release repo', ['promoted after approvals,', 'never rebuilt'], 'ok', size=5.9)
    s.line(8, 182, 552, 182, C['line'], 0.7, dash='3 3')
    s.text(12, 196, 'infrastructure underneath', size=6.8, weight=700, anchor='start', fill=C['muted'])
    infra = [('toolchain images', 'pinned by digest, rescanned'), ('dependency mirror', 'Conan remote, base images'),
             ('shared caches', 'ccache, Conan, layers'), ('secrets', 'signing keys: release job only'), ('runners', 'x86, Arm, GPU, HIL benches')]
    for i, (t, r) in enumerate(infra):
        s.box(8 + i * 109, 204, 104, 36, t, [r], 'idle', size=5.8)
    s.text(280, 256, 'every artifact records commit, lockfile, toolchain digest and test results; the same bits move from dev to release', size=6.3, fill=C['muted'])
    return s.render()
