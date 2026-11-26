"""Figures for the compute-shader sections (ch 20) and the Vulkan chapter (ch 35) added to gles-surround-view.
Used by make_inserts.py."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'write'))
from svglib import Svg, Timeline, C  # noqa: E402

FIGS = {}


def fig(name):
    def deco(fn):
        FIGS[name] = fn()
        return fn
    return deco


@fig('cs-dispatch')
def _():
    s = Svg(600, 215, 'f201', 'A compute dispatch: a grid of work groups covers the image; each 16 by 16 work group has 256 '
            'invocations that share on-chip memory and synchronise with barrier(); results merge into a global buffer')
    s.text(105, 14, 'glDispatchCompute(80, 45, 1)', size=6.8, weight=600, mono=True)
    gx, gy, cw = 15, 22, 18
    for i in range(10):
        for j in range(7):
            hot = (i, j) == (6, 2)
            s.rect(gx + i * cw, gy + j * cw * 0.8, cw - 2, cw * 0.8 - 2, C['teal'] if hot else C['teal_bg'], C['teal'], sw=0.5, rx=1)
    s.text(105, 145, '1280×720 frame = 80×45 work groups', size=6.2)
    s.text(105, 155, '(each covers 16×16 pixels; drawn: a corner)', size=5.8, fill=C['muted'])
    s.path('M135,57 C170,40 200,40 222,40', C['teal'], 1.0, arrow='t')
    # one work group
    s.rect(225, 22, 170, 150, C['grey_bg'], C['line'], rx=4)
    s.text(310, 34, 'one work group: 256 invocations', size=6.6, weight=600)
    for i in range(16):
        for j in range(8):
            s.rect(235 + i * 9.5, 42 + j * 6, 8, 4.6, C['paper'], C['muted'], sw=0.4, rx=0.6)
    s.text(310, 102, '… 16×16 threads, one pixel each', size=5.8, fill=C['muted'])
    s.box(240, 112, 140, 34, 'shared uint local_bins[256]', ['on-chip, visible to this group only'], kind='run', size=5.7)
    s.text(310, 160, 'barrier() → atomicAdd(local) → barrier()', size=5.9, mono=True)
    s.path('M395,129 C425,129 430,80 455,80', C['teal'], 1.0, arrow='t')
    s.box(458, 54, 130, 52, 'SSBO bins[256]', ['global memory; 1 atomicAdd per bin', 'per group, not per pixel'], kind='work', size=5.8)
    s.box(458, 124, 130, 52, 'Consumer', ['glMemoryBarrier(...) before', 'the next pass or read-back'], kind='wait', size=5.8)
    s.line(523, 106, 523, 124, C['muted'], 1.0, arrow='a')
    s.text(300, 200, '921,600 pixels → 921,600 shared-memory atomics but only 3,600 × ≤256 global ones; verified on Mesa (experiments/hist_gles.c, hist_vk.c).',
           size=5.8, fill=C['muted'])
    return s.render()


@fig('vk-objects')
def _():
    s = Svg(600, 262, 'f351', 'Map of the main Vulkan objects grouped by role, each with the OpenGL ES concept it replaces')
    cols = [
        ('Device and queues', 15, [('VkInstance', 'eglInitialize'), ('VkPhysicalDevice', 'one per GPU, query limits'),
                                   ('VkDevice', 'EGLContext (without state)'), ('VkQueue', 'the context’s hidden stream')]),
        ('Memory and resources', 160, [('VkDeviceMemory', 'driver-internal allocation'), ('VkBuffer / VkImage', 'glGenBuffers / glGenTextures'),
                                       ('VkImageView, VkSampler', 'texture params, sampler obj.'), ('YCbCr conversion', 'samplerExternalOES')]),
        ('Shaders and state', 305, [('VkShaderModule', 'SPIR-V, compiled offline'), ('VkPipeline (+cache)', 'program + all bound state'),
                                     ('Descriptor set (+layout)', 'glBindTexture / glBindBufferBase'), ('Push constants', 'glUniform*')]),
        ('Work and sync', 450, [('VkCommandBuffer', 'the GL call stream, recorded'), ('vkQueueSubmit', 'glFlush'),
                                ('VkFence / VkSemaphore', 'glFenceSync, EGL sync'), ('Pipeline barrier', 'implicit hazard tracking')]),
    ]
    for title, x, items in cols:
        s.text(x + 67, 16, title, size=6.8, weight=600)
        for i, (vk, gl) in enumerate(items):
            y = 24 + i * 52
            s.box(x, y, 135, 42, vk, ['GLES: ' + gl], kind='run' if title != 'Work and sync' else 'work', size=5.8, tsize=6.6)
            if i and title == 'Device and queues':
                s.line(x + 67, y - 10, x + 67, y, C['muted'], 0.8, arrow='a')
    s.box(160, 236, 280, 22, None, ['WSI: VkSurfaceKHR → VkSwapchainKHR replaces EGLSurface + eglSwapBuffers'], kind='wait', size=6.0)
    return s.render()


@fig('vk-frame')
def _():
    s = Svg(600, 300, 'f352', 'One rendered frame side by side: the OpenGL ES calls on the left with the work the driver does '
            'implicitly, the Vulkan calls on the right where the application does that work explicitly')
    s.text(170, 14, 'OpenGL ES 3.2 + EGL', size=7, weight=600)
    s.text(450, 14, 'Vulkan 1.3', size=7, weight=600)
    rows = [
        ('wait for a free slot', ['(implicit: driver may block in swap)'], ['vkWaitForFences(slot fence)', 'vkResetFences']),
        ('get target image', ['(implicit back buffer)'], ['vkAcquireNextImageKHR', '→ signals semaphore "acquired"']),
        ('update per-frame data', ['glBufferSubData(ubo, …)', 'driver may copy or rename buffer'], ['memcpy into this slot’s', 'mapped uniform buffer']),
        ('record the work', ['glUseProgram, glBindTexture, glDraw*', 'validated + translated on every call'], ['vkBeginCommandBuffer, vkCmdBeginRendering', 'vkCmdBindPipeline/DescriptorSets/Draw*']),
        ('hazards, layouts', ['(implicit: driver tracks them)'], ['vkCmdPipelineBarrier2', 'layout: attachment → present']),
        ('submit', ['(implicit flush)'], ['vkQueueSubmit: wait "acquired",', 'signal "rendered" + slot fence']),
        ('present', ['eglSwapBuffers'], ['vkQueuePresentKHR', 'waits for "rendered"']),
    ]
    for i, (phase, gl, vk) in enumerate(rows):
        y = 24 + i * 38
        s.text(300, y + 18, phase, size=6.2, weight=600, fill=C['muted'])
        implicit = gl[0].startswith('(')
        s.box(40, y, 220, 32, None, gl, kind='idle' if implicit else 'work', size=5.9)
        s.box(340, y, 220, 32, None, vk, kind='run', size=5.9)
    s.text(150, 296, 'grey: the driver decides when and how', size=6.0, fill=C['muted'])
    s.text(450, 296, 'teal: the application decides, once, explicitly', size=6.0, fill=C['teal_d'])
    return s.render()


@fig('vk-inflight')
def _():
    s = Svg(600, 150, 'f353', 'Two frames in flight: the CPU records frame N+1 while the GPU renders frame N; a fence per slot '
            'stops the CPU from overwriting resources the GPU still reads')
    t = Timeline(s, ['CPU record', 'GPU render', 'Display'], x0=80, y0=18, lane_h=22, gap=8, t0=0, t1=70, x1=585)
    for k, (a, b) in enumerate([(0, 5), (8, 13), (25, 30), (41, 46)]):
        t.seg(0, a, b, 'F%d' % k, 'run')
    t.seg(0, 13, 25, 'wait fence slot 0', 'wait', size=5.8)
    for k, (a, b) in enumerate([(5, 24), (24, 40), (40, 56)]):
        t.seg(1, a, b, 'F%d (slot %d)' % (k, k % 2), 'work')
    for k, (a, b) in enumerate([(33.3, 50), (50, 66.6)]):
        t.seg(2, a, b, 'F%d' % k, 'ok')
    t.arrow(1, 24, 0, 25, 'r')
    t.mark(1, 24, 'fence of slot 0 signals', C['red'], above=False, size=5.8)
    t.axis([0, 16.7, 33.3, 50, 66.7], 'ms')
    return s.render()
