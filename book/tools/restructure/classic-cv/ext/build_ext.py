#!/usr/bin/env python3
"""Extension of the imported classic-cv chapter (2026-11-13): new Chapter 18 (image processing fundamentals) and
Section 13.4 (uncertainty through a multi-view pipeline), plus cheat sheet, self-check, glossary and reading entries.

Writes restructure fragments, all idempotent:
  insert/18-ch.html   <- src-18a/b/c.html with figures (figs.py) and highlighted code, placed after ch-17
  insert/13-4.html    <- src-13-4.html, appended to ch-13
  cheat.html / interview.html / glossary.html / reading.html   entries added once (marker checks)
Then: python3 book/tools/restructure/apply.py classic-cv && python3 book/tools/build_book.py
Numbers: experiments/ops.py, experiments/timing.py, experiments/check_interactive.js (outputs alongside).
"""
import re, sys, importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
RS = HERE.parent
sys.path.insert(0, str(RS.parents[1] / 'write'))
from assemble import highlight  # noqa: E402

spec = importlib.util.spec_from_file_location('ccv_figs', HERE / 'figs.py')
figs = importlib.util.module_from_spec(spec); spec.loader.exec_module(figs)


def fill(src):
    def rep(m):
        return figs.FIGS[m.group(1)]
    out = re.sub(r'<!--FIG:([\w-]+)-->', rep, src)
    assert '<!--FIG:' not in out
    return highlight(out)


(RS / 'insert').mkdir(exist_ok=True)
ch18 = ''.join((HERE / f'src-18{p}.html').read_text(encoding='utf-8') for p in 'abc')
(RS / 'insert' / '18-ch.html').write_text('<!-- after: ch-17 -->\n' + fill(ch18).strip() + '\n', encoding='utf-8')
s134 = (HERE / 'src-13-4.html').read_text(encoding='utf-8')
(RS / 'insert' / '13-4.html').write_text('<!-- append: ch-13 -->\n' + fill(s134).strip() + '\n', encoding='utf-8')


def add_once(path, marker, anchor, block, before=True):
    t = path.read_text(encoding='utf-8')
    if marker in t:
        return
    i = t.rindex(anchor) if not before else t.index(anchor)
    t = t[:i] + block + t[i:] if before else t[:i + len(anchor)] + block + t[i + len(anchor):]
    path.write_text(t, encoding='utf-8')


# ------------------------------------------------------------------ cheat sheet: renumber 18 -> 19, add rows
cheat = RS / 'cheat.html'
t = cheat.read_text(encoding='utf-8')
t = t.replace('<h2><span class="num">18</span>', '<h2><span class="num">19</span>')
t = t.replace('id="s-18-1"', 'id="s-19-1"').replace('id="s-18-2"', 'id="s-19-2"')
t = t.replace('<span class="num">18.1</span>', '<span class="num">19.1</span>').replace('<span class="num">18.2</span>', '<span class="num">19.2</span>')
cheat.write_text(t, encoding='utf-8')
ROWS1 = [
    ('Gaussian / separable filter', 'Smooths noise at a chosen scale', 'Weighted average with weights exp(−r²/2σ²); applied as a column pass and a row pass, 2k instead of k² operations.'),
    ('Median filter', 'Removes impulses, keeps steps', 'Takes the middle value of the window; outliers are never chosen, but lines narrower than half the window vanish.'),
    ('Bilateral filter', 'Smooths but keeps edges', 'Weights neighbours by distance and by brightness similarity; impulses look like edges and survive.'),
    ('Canny', 'Thin, connected edges', 'Smooth, Sobel gradient, keep local maxima across the edge, two thresholds, follow weak edges only from strong ones.'),
    ('Otsu threshold', 'Automatic global threshold', 'Picks T that maximises the between-class variance of the histogram; fails when the classes are not the two humps.'),
    ('Adaptive threshold', 'Threshold that follows illumination', 'Compares each pixel with its local mean plus a margin; window larger than the structure.'),
    ('Top-hat', 'Thin bright structures of known width', 'Image minus its opening with an element wider than the structure; best on a bird\'s-eye view.'),
    ('Connected components', 'Pixels to objects with statistics', 'Two passes: provisional labels and union-find equivalences, then resolve; area, box, centroid, moments.'),
    ('CLAHE', 'Local contrast with bounded noise gain', 'Per-tile histogram equalisation with a clipped histogram and bilinear blending between tiles.'),
    ('Gaussian / Laplacian pyramid', 'The image at every scale', 'Blur and subsample by 2 per level (4/3 total cost); Laplacian levels hold one octave of detail and reconstruct exactly.'),
]
ROWS2 = [
    ('Separable k×k filter', '2k multiplies instead of k²: 10 vs 25 (5×5), 62 vs 961 (31×31)'),
    ('Gaussian window size', 'about 6σ + 1 pixels; binomial (1 4 6 4 1)/16 ≈ σ 1'),
    ('Streaming k×k filter', 'k − 1 line buffers on chip; 5×5 on a 1920-px 12-bit row ≈ 11 KB'),
    ('Sobel 3×3 on 8-bit input', 'range ±1020: needs signed 16-bit output'),
    ('Pyramid cost', '1 + 1/4 + 1/16 + … ≈ 4/3 of the base image'),
    ('Histogram equalisation at night', 'flat-region noise ×12 (global) vs ×2.3 (CLAHE, clip 2) in the simulated night frame'),
    ('CPU cost, 1280×720, 1 x86 thread', 'Gaussian 5×5 0.7 ms, median 5×5 1.0 ms, Canny 5.0 ms, labelling 4.1 ms, bilateral 11.5 ms'),
    ('Stereo depth 1σ (f 1200 px, b 0.3 m, σ 0.25 px)', '10 cm at 10 m, 39 cm at 20 m, 1.6 m at 40 m, 6.3 m at 80 m'),
    ('Stereo yaw calibration error 0.01°', 'disparity bias 0.21 px: depth bias 0.24 m at 20 m, 0.95 m at 40 m; does not average out'),
]
r1 = ''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>\n' for a, b, c in ROWS1)
r2 = ''.join(f'<tr><td>{a}</td><td>{b}</td></tr>\n' for a, b in ROWS2)
t = cheat.read_text(encoding='utf-8')
if 'CLAHE' not in t:
    s1 = t.index('id="s-19-1"'); e1 = t.index('</table>', s1)
    t = t[:e1] + r1 + t[e1:]
    s2 = t.index('id="s-19-2"'); e2 = t.index('</table>', s2)
    t = t[:e2] + r2 + t[e2:]
    cheat.write_text(t, encoding='utf-8')

# ------------------------------------------------------------------ self-check questions
def q(text, level, ans):
    return f'<details><summary>{text}<span class="level">{level}</span></summary><div class="answer"><p>{ans}</p></div></details>\n'

Q1 = [
    q('Why is a separable kernel cheaper, and which common kernels are separable?', 'Basic',
      'A separable kernel is the outer product of a column and a row, so filtering with it equals a vertical one-dimensional pass followed by a horizontal one: 2k operations per pixel instead of k². The Gaussian (and its binomial approximation), the box filter and the Sobel and Scharr derivative kernels are separable; a rectangular morphological element is separable in the same sense. A general kernel, a disc or a rotated line is not.'),
    q('What do a Gaussian and a median filter do to impulse noise and to edges?', 'Basic',
      'The Gaussian is linear, so an impulse is spread into a blob the size of the kernel and an edge is blurred by about the kernel width. The median sorts the window and takes the middle value, so isolated impulses are never selected and disappear, and a clean step edge stays sharp because each side holds the majority of its window. The median\'s cost is that it removes lines narrower than half the window and rounds corners.'),
    q('Walk through Canny edge detection and what each step fixes.', 'Intermediate',
      'Gaussian smoothing sets the scale and suppresses noise that derivatives would amplify. Sobel derivatives give gradient magnitude and direction. Non-maximum suppression keeps only pixels that are the maximum across the edge, turning thick responses into one-pixel lines. A double threshold separates strong, weak and rejected pixels. Hysteresis keeps weak pixels only if they connect to strong ones, so edges continue into low-contrast parts without accepting isolated texture.'),
    q('How does Otsu\'s method choose a threshold, and when does it fail?', 'Intermediate',
      'It tries every grey level T, splits the histogram into two classes and computes the between-class variance ω₀ω₁(μ₀ − μ₁)²; the T with the maximum wins, which also minimises the variance within the classes. It needs only the histogram. It fails when the histogram is not bimodal in the classes you care about: lane paint is a few percent of a road image, so Otsu separates shadow from sunlit road instead, and on an image with one class it still returns a meaningless threshold.'),
    q('What do opening and closing do, and what is a top-hat useful for?', 'Basic',
      'Opening is erosion followed by dilation: it removes anything the structuring element does not fit into (specks, thin bridges) and restores the size of what remains. Closing is dilation followed by erosion: it fills holes and gaps smaller than the element. The white top-hat, image minus its opening, keeps only bright structures narrower than the element, which makes it a size-tuned lane-marking feature that is largely insensitive to illumination.'),
    q('How does two-pass connected-component labelling work?', 'Intermediate',
      'In the first pass, row by row, each foreground pixel takes the smallest label of its already visited neighbours or a new label; where different labels meet, their equivalence is recorded in a union-find structure. The second pass replaces each provisional label with the root of its set. Area, bounding box, centroid and moment sums are accumulated along the way. Connectivity (4 or 8) is a parameter that changes the result for diagonal contacts.'),
    q('How does CLAHE differ from global histogram equalisation?', 'Intermediate',
      'Global equalisation maps grey levels through the cumulative histogram of the whole image, so the densest levels, often a dark flat region at night, get the steepest curve and the most noise gain. CLAHE equalises each tile separately, clips each tile histogram at a limit before building the mapping, which bounds the slope and therefore the noise gain, and blends neighbouring tile mappings bilinearly. In the simulated night frame, flat-region noise rose twelvefold with global equalisation and 2.3-fold with CLAHE.'),
    q('Why is an image blurred before it is subsampled in a pyramid?', 'Basic',
      'Halving the resolution halves the highest frequency the image can represent. Detail above that frequency does not disappear when pixels are dropped; it aliases into false coarser patterns, such as moiré or flickering distant markings. Low-pass filtering first removes those frequencies. A Gaussian pyramid costs about 4/3 of the base image in total.'),
    q('How does stereo depth uncertainty scale with distance, baseline and focal length?', 'Basic',
      'From Z = f b / d, the first-order depth error is σ_Z ≈ Z² σ_d / (f b): quadratic in distance, inverse in baseline and focal length. With f = 1 200 px, b = 0.3 m and 0.25 px noise per image it is about 39 cm at 20 m and 1.6 m at 40 m. The lateral error grows only linearly, so the uncertainty ellipse is long and thin along the viewing ray.'),
    q('How is the covariance of a least-squares pose obtained, and what is gauge freedom?', 'Advanced',
      'Near the optimum the covariance is approximately σ² (JᵀJ)⁻¹, the inverse Gauss-Newton Hessian scaled by the measurement noise. In multi-view problems the reconstruction can be translated, rotated and, for one camera, scaled without changing any residual; that is gauge freedom, and it makes JᵀJ singular. The gauge must be fixed (for example first camera and scale) before covariances exist, and they are then relative to that choice. For large problems the marginal covariances are computed through the Schur complement.'),
    q('Why does a k×k filter need k − 1 line buffers, and why are global operators harder in a streaming pipeline?', 'Advanced',
      'Pixels arrive row by row; to compute an output at row r the filter needs rows r − (k−1)/2 to r + (k−1)/2, so the previous k − 1 rows must be held in on-chip memory, and the output lags by a few rows without touching DDR. A global operator (histogram-based threshold, equalisation, labelling) cannot finish before the last pixel arrives, so it needs a second pass over the stored frame or uses statistics from the previous frame, as auto-exposure does.'),
]
Q2 = [
    q('Why does a bilateral filter keep hot pixels, and what does that imply for the ISP order?', 'Why',
      'The bilateral filter gives a neighbour weight only if it is similar in brightness. A hot pixel is dissimilar from all its neighbours, so it is treated like an edge and preserved: in the test crop 308 of 582 impulses survived it, against 3 after a median. Defect-pixel correction, a rank-type filter, therefore runs before the edge-preserving noise filter; reversing them leaves bright specks that later stages detect as corners or small objects.'),
    q('Why do lane detectors often use edge pairs or a top-hat instead of Canny?', 'Why',
      'A marking is a bright bar of a known width, not just any edge. Edge pairs of opposite polarity at the expected width, or a top-hat tuned to that width, reject shadow borders, cracks and tar seams that Canny reports. They are also purely local, so they stream through line buffers with fixed timing, whereas Canny\'s hysteresis is a data-dependent connectivity search that is hard to bound and to accelerate.'),
    q('What happens if a frame is downscaled by four for a network with plain linear interpolation?', 'What if',
      'Linear interpolation samples without low-pass filtering, so detail finer than the new resolution aliases: distant dashed markings, guard-rail posts and fences turn into false patterns that change from frame to frame. The network sees inputs unlike its training data, and the flicker hurts tracking. Use area interpolation, a pyramid or a hardware scaler with a proper filter.'),
    q('What happens if CLAHE is added in front of a detector that was trained without it?', 'What if',
      'The enhancement curve depends on the content of each tile, so the input distribution changes from frame to frame and differs from the training data. Detection scores can drop or fluctuate, especially at night where the noise is lifted too. Either train with exactly the same enhancement or leave contrast to the ISP\'s temporally stable tone mapping.'),
    q('Why do SLAM systems represent distant points by inverse depth?', 'Why',
      'Depth Z = f b / d is strongly non-linear at small disparity: the error distribution of Z is skewed with a long tail towards infinity, and first-order covariances become wrong (84 m Monte Carlo spread against 18 m predicted at 2.4 px disparity in the simulation). Inverse depth is proportional to disparity and therefore close to Gaussian, even for points at infinity, so filters and least-squares solvers can handle it.'),
    q('What if a 0.01° relative yaw error between stereo cameras is treated as white noise in the tracker?', 'What if',
      'The error is the same in every frame: it shifts all disparities by about 0.21 px and biases depth by 0.24 m at 20 m and almost 1 m at 40 m, always in the same direction. Averaging over frames does not remove it, so the filter becomes confident in a wrong value and its consistency tests fail. It must be modelled as a bias state, covered by a consider covariance, or removed by online calibration.'),
    q('What if a Sobel filter ported from MATLAB to OpenCV gives inverted edge signs?', 'What if',
      'MATLAB\'s conv2 computes true convolution, which flips the kernel; OpenCV\'s filter2D computes correlation, which does not. For symmetric kernels nothing changes, but for derivative kernels the sign flips, so dark-to-bright edges become bright-to-dark and polarity-based tests such as lane edge pairs fail. The fix is to flip the kernel or use the library\'s own derivative function, and to test every asymmetric kernel on a synthetic step.'),
]
inter = RS / 'interview.html'
t = inter.read_text(encoding='utf-8')
if 'separable kernel cheaper' not in t:
    a = t.index('id="s-q-1"'); e = t.index('</section>', a)
    t = t[:e] + ''.join(Q1) + t[e:]
    b = t.index('id="s-q-2"'); e = t.index('</section>', b)
    t = t[:e] + ''.join(Q2) + t[e:]
    inter.write_text(t, encoding='utf-8')

# ------------------------------------------------------------------ glossary (kept alphabetical)
GL = [
    ('gl-adaptive-threshold', 'Adaptive threshold', 'Threshold that compares each pixel with its local mean (or a weighted local statistic) plus a margin, so it follows illumination.'),
    ('gl-aliasing', 'Aliasing', 'Detail finer than the sampling grid can represent reappearing as a false, coarser pattern; prevented by low-pass filtering before subsampling.'),
    ('gl-bilateral', 'Bilateral filter', 'Edge-preserving smoother whose weights depend on spatial distance and on brightness similarity.'),
    ('gl-clahe', 'CLAHE', 'Contrast-limited adaptive histogram equalisation: per-tile equalisation with a clipped histogram and bilinear blending of tile mappings.'),
    ('gl-connected-components', 'Connected components', 'Groups of foreground pixels joined by 4- or 8-neighbour paths, labelled as separate objects with area, box and centroid.'),
    ('gl-correlation', 'Correlation vs convolution', 'Correlation slides the kernel as is; convolution flips it first. Identical for symmetric kernels, opposite sign for derivatives.'),
    ('gl-gauge', 'Gauge freedom', 'Transformations of a reconstruction (rotation, translation, scale) that change no residual; must be fixed before covariances exist.'),
    ('gl-gaussian-pyramid', 'Gaussian pyramid', 'Sequence of images, each blurred and subsampled by two from the previous one; total cost about 4/3 of the base image.'),
    ('gl-histogram-equalisation', 'Histogram equalisation', 'Grey-level mapping through the cumulative histogram that flattens the output histogram.'),
    ('gl-hysteresis', 'Hysteresis threshold', 'Two thresholds: values above the high one are accepted, values between them only if connected to accepted ones.'),
    ('gl-inverse-depth', 'Inverse depth', 'Parametrising a point by 1/Z, which is close to Gaussian under image noise even for distant points.'),
    ('gl-laplacian-pyramid', 'Laplacian pyramid', 'Band-pass decomposition: each level is a Gaussian level minus the upsampled next one; reconstructs the image exactly.'),
    ('gl-line-buffer', 'Line buffer', 'On-chip memory holding the last image rows so a k×k local operator can run on a pixel stream (k − 1 lines).'),
    ('gl-median-filter', 'Median filter', 'Rank filter that outputs the median of its window; removes impulses and keeps step edges.'),
    ('gl-nms', 'Non-maximum suppression', 'Keeping only responses that are local maxima (across an edge in Canny, among overlapping boxes in detectors).'),
    ('gl-opening', 'Opening / closing', 'Erosion then dilation (removes small bright parts) / dilation then erosion (fills small dark gaps); both keep object size.'),
    ('gl-otsu', 'Otsu\'s method', 'Global threshold that maximises the between-class variance of the grey-level histogram.'),
    ('gl-separable', 'Separable filter', 'A kernel that is the outer product of a column and a row, applied as two 1-D passes at 2k instead of k² cost.'),
    ('gl-structuring-element', 'Structuring element', 'The small shape that morphological operators fit into or around the image (square, line, disc).'),
    ('gl-top-hat', 'Top-hat transform', 'Image minus its opening (white) or closing minus image (black): keeps structures narrower than the element.'),
]
glo = RS / 'glossary.html'
t = glo.read_text(encoding='utf-8')
if 'gl-clahe' not in t:
    items = re.findall(r'<dt id="[^"]+">.*?</dd>\n?', t, flags=re.S)
    new = [f'<dt id="{i}">{n}</dt><dd>{d}</dd>\n' for i, n, d in GL]
    allitems = sorted([x if x.endswith('\n') else x + '\n' for x in items] + new,
                      key=lambda x: re.sub(r'<[^>]+>', '', re.search(r'<dt[^>]*>(.*?)</dt>', x).group(1)).lower())
    a = t.index('<dl class="glossary">') + len('<dl class="glossary">\n')
    b = t.index('</dl>')
    t = t[:a] + ''.join(allitems) + t[b:]
    glo.write_text(t, encoding='utf-8')

# ------------------------------------------------------------------ further reading
READ = [
    'J. Canny, "A computational approach to edge detection," IEEE TPAMI 1986.',
    'N. Otsu, "A threshold selection method from gray-level histograms," IEEE Trans. SMC 1979.',
    'C. Tomasi, R. Manduchi, "Bilateral filtering for gray and color images," ICCV 1998; K. He, J. Sun, X. Tang, "Guided image filtering," ECCV 2010.',
    'P. Burt, E. Adelson, "The Laplacian pyramid as a compact image code," IEEE Trans. Communications 1983.',
    'K. Zuiderveld, "Contrast limited adaptive histogram equalization," Graphics Gems IV, 1994.',
    'A. Rosenfeld, J. Pfaltz, "Sequential operations in digital picture processing," JACM 1966 (two-pass labelling).',
    'M. van Herk, "A fast algorithm for local minimum and maximum filters on rectangular and octagonal kernels," Pattern Recognition Letters 1992; J. Gil, M. Werman, IEEE TPAMI 1993.',
    'R. C. Gonzalez, R. E. Woods, <i>Digital Image Processing</i>: filters, morphology, histograms, segmentation.',
    'Khronos OpenVX 1.3 specification: the standard vision kernel list implemented by several automotive SoC vendors.',
    'J. Civera, A. Davison, J. M. M. Montiel, "Inverse depth parametrization for monocular SLAM," IEEE T-RO 2008.',
    'R. Hartley, A. Zisserman, <i>Multiple View Geometry</i>, chapter 5 (covariance propagation, gauge) and appendix 6 (sparse covariance).',
    'Experiments for Chapter 18 and Section 13.4: tools/restructure/classic-cv/ext/experiments (ops.py: every operator on the Udacity lane-finding test images, MIT licence, in ext/sources; timing.py: OpenCV timings; check_interactive.js: the models of Figures 18.2 and 13.2).',
]
rd = RS / 'reading.html'
t = rd.read_text(encoding='utf-8')
if 'Otsu' not in t:
    i = t.index('<li>In this book:')
    t = t[:i] + ''.join(f'<li>{r}</li>\n' for r in READ) + t[i:]
    rd.write_text(t, encoding='utf-8')
print('fragments written')
