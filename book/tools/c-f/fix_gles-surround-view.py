import re, sys
sys.path.insert(0, '/tmp/claude-0/work/tools')
from fix_lib import sub_block, add_interview, details

path = sys.argv[1]
s = open(path).read()

P = r'(?:(?!</p>).)*'

def split_items(t):
    # split on '; ' outside parentheses
    out, depth, cur = [], 0, ''
    i = 0
    while i < len(t):
        c = t[i]
        if c == '(': depth += 1
        elif c == ')': depth = max(0, depth - 1)
        if c == ';' and depth == 0 and (i + 1 == len(t) or t[i + 1] == ' '):
            out.append(cur.strip()); cur = ''
        else:
            cur += c
        i += 1
    if cur.strip(): out.append(cur.strip())
    return [x for x in out if x]

def to_ul(body):
    items = split_items(body)
    if items and items[-1].endswith('.') and not any('. ' in re.sub('<[^>]+>', '', x) for x in items):
        items[-1] = items[-1][:-1]
    return '<ul>\n' + ''.join('<li>%s</li>\n' % x for x in items) + '</ul>'

# 1. "Lead-in:" paragraph followed by a semicolon-collapsed list (possibly continued
#    in the next paragraph when the first one ends with ';').
def lists(m):
    lead, body = m.group(1), m.group(2)
    return '<p>%s:</p>\n%s' % (lead, to_ul(body))
n0 = s.count('<ul>')
s = re.sub(r'<p>(%s):</p>\s*<p>(%s;\s*)</p>\s*<p>(%s)</p>' % (P, P, P),
           lambda m: '<p>%s:</p>\n<p>%s %s</p>' % (m.group(1), m.group(2).strip(), m.group(3)), s)
s = re.sub(r'<p>(%s):</p>\s*<p>(%s;%s)</p>' % (P, P, P), lists, s)
print('semicolon lists:', s.count('<ul>') - n0)

# 2. A bullet list whose remaining items lost their bullets after a page break.
def ulcont(m):
    items = re.findall(r'<p>(%s)</p>' % P, m.group(2))
    return m.group(1) + ''.join('<li>%s</li>\n' % x for x in items) + '</ul>\n'
s = re.sub(r'(<ul>\n(?:<li>(?:(?!</li>).)*</li>\n)+)</ul>\s*((?:<p>(?:<strong>[^<]+</strong>: |[A-Za-z][A-Za-z0-9_/ .()+-]{1,80} - )%s</p>\s*)+)' % P,
           ulcont, s)

# 3. A semicolon list that continued in the next paragraph after a page break.
def tail(m):
    body = m.group(2)
    items = split_items(body)
    plain = re.sub('<[^>]+>', '', body)
    if '. ' in plain or any(len(re.sub('<[^>]+>', '', x).split()) > 10 for x in items):
        return m.group(0)
    print('  list tail:', plain[:80])
    return m.group(1) + to_ul(body)[5:]
while True:
    t = re.sub(r'(<ul>\n(?:<li>(?:(?!</li>).)*</li>\n)+)</ul>\s*<p>(%s;%s)</p>' % (P, P), tail, s)
    if t == s: break
    s = t
# 4. Symptom lists in chapter 17 have no lead-in line
def symptoms(sid, n):
    global s
    m = re.search(r'(<section id="%s">\s*<h3>.*?</h3>\s*)((?:<p>%s</p>\s*){%d})' % (sid, P, n), s, re.S)
    body = ' '.join(re.findall(r'<p>(%s)</p>' % P, m.group(2)))
    s = s[:m.start(2)] + to_ul(body) + '\n' + s[m.end(2):]
symptoms('s-17-1', 2); symptoms('s-17-2', 1); symptoms('s-17-4', 2)

# list items keep no trailing semicolons; a closing full stop goes when the items are fragments
s = re.sub(r';\s*</li>', '</li>', s)
def lastdot(m):
    items = re.findall(r'<li>((?:(?!</li>).)*)</li>', m.group(0))
    if len(items) > 1 and not items[-2].endswith('.') and items[-1].endswith('.') and '. ' not in items[-1]:
        return m.group(0)[:m.group(0).rfind('.</li>')] + '</li>\n</ul>'
    return m.group(0)
s = re.sub(r'<ul>\n(?:<li>(?:(?!</li>).)*</li>\n)+</ul>', lastdot, s)

open(path, 'w').write(s)

# 5. Cross-references to the concept chapter (camera-gpu-display) instead of repeating it
s = open(path).read()
CGD = 'camera-gpu-display.html'
XREF = {
    'ch-1': [('s-5-2', 'the graphics pipeline in one picture'), ('s-5-4', 'immediate-mode versus tile-based GPUs')],
    'ch-2': [('ch-6', 'OpenGL ES, EGL and Vulkan'), ('ch-8', 'Linux, Wayland and NullWS')],
    'ch-5': [('ch-4', 'memory, DMA and zero-copy')],
    'ch-6': [('s-9-3', 'fences'), ('s-9-4', 'queues, buffer counts and latency')],
    'ch-7': [('s-2-5', 'pixel formats, stride and memory layout')],
    'ch-8': [('s-6-3', 'EGLImage, the zero-copy path into the GPU')],
    'ch-14': [('ch-7', 'the display path'), ('ch-8', 'Wayland and running without a window system')],
    'ch-16': [('s-10-2', 'symptom atlas'), ('s-10-3', 'black-screen triage')],
    'ch-21': [('ch-11', 'platform specifics side by side')],
}
for ch, refs in XREF.items():
    links = ', '.join('<a href="%s#%s">%s</a>' % (CGD, r, t) for r, t in refs)
    line = '<p class="see"><em>Background:</em> the concepts behind this chapter are explained in <a href="%s">Camera, ISP, GPU and display</a>: %s. This chapter is the hands-on side.</p>\n' % (CGD, links)
    s = sub_block(s, r'(<section class="chapter" id="%s">\s*<h2>.*?</h2>\s*)' % ch, lambda m: m.group(1) + line)
s = sub_block(s, r'(<section class="chapter" id="ch-0">\s*<h2>.*?</h2>\s*)',
              lambda m: m.group(1) + '<p class="see"><em>Companion chapter:</em> <a href="%s">Camera, ISP, GPU and display</a> explains the camera, GPU and display pipeline as concepts. This chapter assumes those ideas and goes into the API calls, memory layouts and numbers you need to build a surround view. Where both cover the same ground, this one links back rather than repeating the explanation.</p>\n' % CGD)

# 5b. Figure 5 swallowed the code block above it
from fix_lib import recrop
import json
PDF = json.load(open(sys.path[0] + '/cfg.json'))['gles']['pdf']
s = recrop(s, path, PDF, 19, (55, 265, 535, 469), 'f-5')
s = sub_block(s, r'(<p>Then:</p>\s*)(<figure id="f-5")', lambda m: m.group(1) + '<pre><code>camBase(i)   = i * cameraBytes\nY_offset(i)  = camBase(i)\nUV_offset(i) = camBase(i) + strideY*H</code></pre>\n' + m.group(2))

# 6. Interview questions (none in the source PDF; written from this chapter)
def a(*ps):
    return ''.join('<p>%s</p>' % p for p in ps)
def L(sid, t):
    return '<a href="#%s">%s</a>' % (sid, t)
concepts = [
 ('What is the difference between an EGL context, an EGL surface and a framebuffer?',
  a('The <b>context</b> holds GLES state and owns GPU objects. The <b>surface</b> is a destination EGL provides, usually a native window or a pbuffer. The <b>framebuffer</b> is what GLES actually renders into: the default framebuffer is backed by the current surface, an FBO is one the application creates for offscreen work.',
    'It matters when the screen is black: the cause can be in any of the three, or below them in the compositor or the KMS plane. See %s.' % L('s-2-2', '2.2')), 'Basics'),
 ('Why can a camera frame reach the GPU without a copy, and what does the GPU still need besides the buffer?',
  a('The capture driver exports the frame as a DMA-BUF file descriptor; EGL imports it as an EGLImage and GLES binds that image to a texture. The pixels never pass through the CPU.',
    'The fd alone does not describe the image. The importer also needs width and height, FourCC, plane count, per-plane offset and pitch, the format modifier (tiling or compression), colour space and range, chroma siting, and a synchronisation rule. Guess any of these and the image can look almost right while being wrong. See %s and %s.' % (L('s-5-2', '5.2'), L('ch-8', 'chapter 8'))), 'Basics'),
 ('Why should the EGLImage be created once per buffer slot rather than once per frame?',
  a('Capture reuses a fixed pool of allocations. Creating the EGLImage and texture wrapper for each slot at start-up and only selecting the right one per frame removes per-frame CPU work and avoids fragmenting driver resources. Key the cache by the allocation’s identity, not by the fd number, because fds can be closed and reused. See %s and %s.' % (L('s-8-2', '8.2'), L('s-23-2', '23.2'))), 'Deep'),
 ('Four NV16 cameras share one allocation. Why not import it as one EGLImage with eight planes?',
  a('An EGLImage describes one logical image in one format; the dma-buf import path carries the planes of that format (up to four with the modifiers extension). It is not a container for four unrelated images. Import each camera as its own two-plane image with its own offsets and pitches into the shared buffer. See %s.' % L('s-9-2', '9.2')), 'Deep'),
 ('Mesh-based or LUT-based remap for a surround view: which would you choose?',
  a('A <b>mesh</b> stores the precomputed source UV per vertex and lets the rasteriser interpolate: little runtime maths and low bandwidth, but linear interpolation inside a triangle only approximates the lens, so tessellate more where distortion curves strongly.',
    'A <b>LUT</b> stores a source UV per output pixel: exact at LUT resolution and simple geometry, but an extra texture read per pixel, more memory and bandwidth, and care with precision. For a static calibration a dense enough mesh is usually cheaper. Measure on the target. See %s and %s.' % (L('s-10-3', '10.3'), L('s-10-4', '10.4'))), 'Deep'),
 ('Why does a flat or bowl-shaped surround view show double images of nearby objects at the seams?',
  a('The projection assumes every point lies on the chosen surface. A pedestrian, pole or car does not, and two cameras see it from different positions, so it lands in two places or gets stretched. A bowl moves the problem further out but does not reconstruct depth. Blending cannot hide it, and it cannot hide a bad calibration either. See %s and %s.' % (L('s-10-7', '10.7'), L('s-10-6', '10.6'))), 'Basics'),
 ('Why are extra full-screen render passes expensive on an embedded GPU even when the shaders are trivial?',
  a('Every intermediate that is written to DRAM and read back costs bandwidth that the CPU, ISP, display and accelerators share. One 1920×1080 RGBA8 image is about 7.9 MiB; writing and reading it once at 60 FPS is close to 1 GiB/s before blending or MSAA. On tile-based GPUs, work within one render pass can stay on chip, but a separate FBO pass forces a store. Clearing at the start and invalidating dead attachments at the end tells the driver what it may skip. See %s and %s.' % (L('s-11-2', '11.2'), L('s-4-5', '4.5'))), 'Deep'),
]
debugging = [
 ('A race disappears when you add glFinish(). What do you do?',
  a('Treat it as proof of a synchronisation or lifetime bug, not as the fix. glFinish() stalls the CPU until all GPU work is done, which serialises the pipeline and can drop the frame rate sharply. Find the resource whose ownership is unclear and put a fence on that buffer or frame: producer signals “write complete”, consumer waits on it and signals “read complete” before the slot returns to the pool. See %s and %s.' % (L('s-6-4', '6.4'), L('s-6-3', '6.3'))), 'Debug'),
 ('The camera image is split diagonally on screen. What is the first thing you check?',
  a('Pitch. The address of a pixel is base + y × pitch + x × bytes per sample, and rows are often padded to an alignment, so pitch is not width. Compare the stride the producer reports with the one you used. If the image is instead scrambled in blocks, suspect a tiled buffer imported as linear: a missing format modifier. See %s, %s and %s.' % (L('s-5-3', '5.3'), L('s-5-4', '5.4'), L('ch-25', 'chapter 25'))), 'Debug'),
 ('The geometry is right but the colours are washed out or shifted. What are the candidates?',
  a('NV16 tells you the memory layout, not the colour meaning. Check U/V order (NV16 against NV61), full against limited range, the BT.601 against BT.709 matrix, whether the driver already converts when you sample through an external texture, the sRGB transfer, and chroma siting. A generated colour-bar frame with known RGB values settles it quickly. See %s and %s.' % (L('s-7-2', '7.2'), L('s-16-5', '16.5'))), 'Debug'),
 ('The average GPU time is 15 ms at 60 Hz, yet the view looks like 30 FPS. Why?',
  a('Averages hide the tail. Any frame that misses a vblank stays on screen for another 16.7 ms, so occasional spikes produce a 30 FPS cadence. Record P50, P95, P99 and the maximum frame time and count missed presents. Periodic spikes usually come from allocation, shader compilation, DVFS or thermal effects, or other CPU work. See %s and %s.' % (L('s-14-4', '14.4'), L('s-15-1', '15.1'))), 'Debug'),
 ('How do you tell whether the renderer is CPU-bound, fragment-bound or sync-bound?',
  a('Render the same scene at 1920×1080, 1280×720 and 960×540. If GPU time falls roughly with pixel count, fragment work or bandwidth dominates. If it hardly changes, look at the CPU, geometry or synchronisation: a render thread near 100%% with many small draws points to the driver; the CPU waiting on fences and gaps between GPU passes point to synchronisation. Time GPU passes with asynchronous timer queries read a few frames later, never with glFinish(). See %s and %s.' % (L('ch-17', 'chapter 17'), L('s-15-3', '15.3'))), 'Debug'),
 ('The FPS is fine but the person driving says the view lags behind reality. What is going on?',
  a('The queue is too deep. Every buffered frame adds a frame period of latency without changing the frame rate. Carry a frame ID and timestamps from capture through ISP, GPU submit, GPU done and page flip, and measure capture-to-display latency, ideally validated once with an LED and a high-speed camera. See %s.' % L('s-15-5', '15.5')), 'Debug'),
]
platform = [
 ('Would you ship OpenGL ES in a safety-relevant surround view?',
  a('That is a system-safety decision, not a preference. A general GLES driver and Linux graphics stack may not meet the project’s safety requirements; NVIDIA’s current DRIVE guidance recommends Vulkan SC for production graphics and positions GLES for development and prototyping. Other vendors ship their own qualified components. Keep the renderer behind a platform abstraction so the API choice stays replaceable. See %s and %s.' % (L('s-29-4', '29.4'), L('ch-22', 'chapter 22'))), 'Deep'),
 ('Weston or direct DRM/KMS for the display path?',
  a('Weston gives window management, several clients and overlays with little effort, at the cost of a compositor in the path. Direct KMS gives control of page flips, vblank and planes and removes that overhead, but mode setting, hotplug, plane constraints, synchronisation and recovery become your code. Hardware overlay planes can put the camera on screen without GPU composition, if the plane supports the format and scaling. See %s.' % L('ch-14', 'chapter 14')), 'Deep'),
]
s = add_interview(s, [('Concepts', concepts), ('Debugging', debugging), ('Platform choices', platform)],
                  intro='The source guide has no question section. These questions were written for this book from the chapter itself; each answer links to the section that explains it in depth.')
open(path, 'w').write(s)
