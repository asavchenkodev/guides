"""Hand fixes for the Mathematics chapter after a page-by-page review against the PDF."""
import sys, re, html
sys.path.insert(0, '/tmp/claude-0/w/fix')
import pymupdf as fitz, fixlib, finalize

SLUG = 'mathematics'
PDF = '/mnt/project-files/guides/Mathematics_for_Automotive_Camera_Systems.pdf'
IMG = f'/tmp/claude-0/w/out/img/{SLUG}'
d = fitz.open(PDF)
L = open(f'/tmp/claude-0/w/out/ch/{SLUG}.html').read().split('\n')

def find(pat, start=0):
    for i in range(start, len(L)):
        if re.search(pat, re.sub(r'</?su[bp]>', '', L[i])):   # anchors were written before sub/sup detection
            return i
    raise SystemExit(f'not found: {pat}')

def rl(start, end, new, keep_end=False):
    """Replace lines from the first match of start to the next match of end (inclusive)."""
    i = find(start); j = find(end, i)
    L[i:j + (0 if keep_end else 1)] = [new] if new is not None else []

def sub(pat, new, count=1):
    s = '\n'.join(L)
    n = len(re.findall(pat, s))
    assert n >= 1, pat
    s = re.sub(pat, new, s, count=count)
    L[:] = s.split('\n')

def fig(pno, rect, name, alt, cap=None, fid=None):
    w, h = fixlib.crop(d, pno, rect, f'{IMG}/{name}.png')
    r = fitz.Rect(rect)
    c = f'<figcaption>{cap}</figcaption>' if cap else ''
    i = f' id="{fid}"' if fid else ''
    return (f'<figure{i} class="pdf-fig"><img src="../img/{SLUG}/{name}.png" width="{round(r.width * 1.333)}" '
            f'height="{round(r.height * 1.333)}" loading="lazy" alt="{html.escape(alt, quote=True)}">{c}</figure>')

def eq(tex):
    return f'<div class="eq">\\[ {tex} \\]</div>'

# --- ch 1, p3: the pipeline stages and the five ideas are HTML cards in the source ----------------
legend = ('<p class="pill-legend">Pill colours: <span class="pill la">linear algebra</span><span class="pill geo">geometry</span>'
          '<span class="pill calc">calculus</span><span class="pill prob">probability</span><span class="pill opt">optimization</span>'
          '<span class="pill sig">signal processing</span><span class="pill num">numerics</span></p>')
rl(r'id="f-p3-1"', r'<p data-p="3"><b>numerics</b></p>', fixlib.cards(d, 3, (45, 245, 550, 395), cls='cards tight') + '\n' + legend)
rl(r'id="f-p3-5"', r'safety arguments all depend on it\.</p>', fixlib.cards(d, 3, (45, 595, 550, 740), cls='cards ideas'))

# --- ch 2, p6-7: the factorisation table continues on page 7 ----------------------------------------
i = find(r'<figure data-p="7" class="todo-crop"'); del L[i]
i = find(r'<h4 data-p="7">Structure and cost</h4>')
j = find(r'</table>', i)
rows = L[i + 2:j]
del L[i + 1:j + 1]
k = find(r'<td>Accurate least squares, orthonormalising bases</td>')
L[k + 1:k + 1] = rows

# --- ch 5 ---------------------------------------------------------------------------------------------
rl(r'<table data-p="12">', r'</table>', fig(12, (50, 224, 546, 266), 'f-5-0',
   'The chain of coordinate frames: world/odometry, vehicle (ISO 8855), camera (optical), normalised image plane, pixel'))
rl(r'<p data-p="13">K = \[ fx s cx', r'means "equal up to scale"</p>',
   eq(r'K = \begin{bmatrix} f_x & s & c_x \\ 0 & f_y & c_y \\ 0 & 0 & 1 \end{bmatrix}, \qquad p \sim K\,[R \mid t]\,P') +
   r'<p class="eq-note">\(f_x, f_y\): focal length in pixels · \(c_x, c_y\): principal point · \(s\): skew (zero for modern sensors) · \(\sim\) means "equal up to scale"</p>')
rl(r'<p data-p="14">H = K \[r1 r2 t\]</p>', r'</p>', eq(r'H = K\,[\,r_1 \;\; r_2 \;\; t\,]'))

# --- ch 6 ---------------------------------------------------------------------------------------------
rl(r'<p data-p="16">q = \( cos', r'its conjugate q\*</p>',
   eq(r'q = \Big(\cos\tfrac{\theta}{2},\; \sin\tfrac{\theta}{2}\,n_x,\; \sin\tfrac{\theta}{2}\,n_y,\; \sin\tfrac{\theta}{2}\,n_z\Big), \qquad |q| = 1') +
   '<p class="eq-note">Rotate a vector: \\(v^{\\prime} = q \\otimes (0, v) \\otimes q^{*}\\) · compose: \\(q_{\\text{total}} = q_2 \\otimes q_1\\) · inverse of a unit quaternion = its conjugate \\(q^{*}\\)</p>')

# --- ch 7, p19: the Sobel kernels ----------------------------------------------------------------------
rl(r'<pre data-p="19" data-src="122.6', r'<p data-p="19">Sobel Gx: horizontal change</p>',
   '<div class="kernels">'
   r'<div>\[ \begin{bmatrix} -1 & 0 & +1 \\ -2 & 0 & +2 \\ -1 & 0 & +1 \end{bmatrix} \]<span>Sobel \(G_x\): horizontal change</span></div>'
   r'<div>\[ \begin{bmatrix} -1 & -2 & -1 \\ 0 & 0 & 0 \\ +1 & +2 & +1 \end{bmatrix} \]<span>Sobel \(G_y\): vertical change</span></div>'
   '</div>')
sub(r'(direction of a parking line\.) Sobel G<sub>y</sub>: vertical change', r'\1')
sub(r'Gradient magnitude √\(G<sub>x</sub>²\+G<sub>y</sub>²\) gives edge strength; atan2\(G<sub>y</sub>, G<sub>x</sub>\) gives edge orientation',
    r'Gradient magnitude \\(\\sqrt{G_x^2+G_y^2}\\) gives edge strength; \\(\\operatorname{atan2}(G_y, G_x)\\) gives edge orientation')

# --- ch 8 ---------------------------------------------------------------------------------------------
rl(r'<p data-p="22">P\(state \| data\)', r'posterior = likelihood × prior / evidence</p>',
   eq(r'P(\text{state} \mid \text{data}) = \frac{P(\text{data} \mid \text{state})\; P(\text{state})}{P(\text{data})}') +
   '<p class="eq-note">posterior = likelihood × prior / evidence</p>')
rl(r'<div data-p="23" class="box note"><span class="box-title">Predict', r'<p data-p="23">⇄ every frame</p>',
   '<div class="two">'
   r'<div class="box why"><span class="box-title">Predict (motion model)</span><p>Move the state forward with physics: \(x = Fx\). Uncertainty grows: \(P = FPF^{\top} + Q\). \(Q\) = how much we distrust the motion model (unexpected acceleration, turning).</p></div>'
   r'<div class="box talk"><span class="box-title">Update (measurement)</span><p>Compare prediction with measurement: innovation \(y = z - Hx\). Gain \(K = PH^{\top}(HPH^{\top} + R)^{-1}\). Correct: \(x \mathrel{+}= Ky\), \(P = (I - KH)P\). \(R\) = measurement noise.</p></div>'
   '</div>\n<p class="eq-note">⇄ every frame</p>')
rl(r'<p data-p="24">N = log\(1 − p\)', r'</p>', eq(r'N = \frac{\log(1 - p)}{\log\big(1 - (1 - \varepsilon)^{s}\big)}'))

# --- ch 10, p29: the convolution kernels ---------------------------------------------------------------
rl(r'<pre data-p="29" data-src="82.8', r'multiplies per pixel\. Laplacian \(2nd derivative\)</p>',
   '<div class="kernels">'
   r'<div>\[ \tfrac{1}{16}\begin{bmatrix} 1 & 2 & 1 \\ 2 & 4 & 2 \\ 1 & 2 & 1 \end{bmatrix} \]<span>Gaussian blur (÷ 16)</span></div>'
   r'<div>\[ \begin{bmatrix} 0 & -1 & 0 \\ -1 & 5 & -1 \\ 0 & -1 & 0 \end{bmatrix} \]<span>Sharpen</span></div>'
   r'<div>\[ \begin{bmatrix} 0 & 1 & 0 \\ 1 & -4 & 1 \\ 0 & 1 & 0 \end{bmatrix} \]<span>Laplacian (2nd derivative)</span></div>'
   '</div>\n'
   r'<p><b>Separability:</b> the Gaussian kernel is an outer product \([1\;2\;1]^{\top}\,[1\;2\;1]\), so it can be applied as a vertical then a horizontal 1D pass. A 7×7 filter drops from 49 to 14 multiplies per pixel.</p>')

# --- ch 10, p31: the ISP stages -------------------------------------------------------------------------
rl(r'id="f-p31-8"', r'<p data-p="31"><b>local operators 3×3 matrix median LUT gain map</b></p>',
   fixlib.cards(d, 31, (40, 40, 560, 260), cls='cards tight'))

# --- ch 11, p33: floating-point formats --------------------------------------------------------------------
ys = [l for l in fixlib.lines(d, 33, (0, 200, 600, 400)) if l['t'].startswith('A floating-point number')]
rl(r'<p data-p="33">ε ≈ 2\.2×10−16', r'<p data-p="33">max 65 504: overflows easily</p>',
   fig(33, (48, 200, 545, ys[0]['y0'] - 4), 'f-11-0',
       'Bit layouts: float64 (sign, exponent 11, mantissa 52; ε ≈ 2.2e-16, range to 1e308), float32 (8, 23; ε ≈ 1.2e-7, range to 3.4e38), '
       'bfloat16 (8, 7; ε ≈ 7.8e-3, float32 range), float16 (5, 10; ε ≈ 9.8e-4, max 65 504)'))

# --- ch 12, p36: the toolchain ------------------------------------------------------------------------------
rl(r'id="f-p36-14"', r'<p data-p="36">HIL tests vs reference\.</p>', fixlib.cards(d, 36, (40, 100, 560, 300)))

# --- ch 12, p37-38: "The rest of the stack" table starts at the foot of page 37 ---------------------------
i = find(r'<p data-p="37"><b>Tool</b></p>')
j = find(r'<p data-p="3[78]"><code>calib3d</code>', i)
opencv = re.sub(r'^<p[^>]*>|</p>$', '', L[j])
k = find(r'<table data-p="38">', j)
L[k] = L[k] + '\n<tr><th>Tool</th><th>What it provides</th></tr>\n<tr><td><b>OpenCV</b></td><td>' + opencv + '</td></tr>'
del L[i:j + 1]

# --- ch 13, p39: the pixel's journey as numbered steps ----------------------------------------------------------
i = find(r'<p data-p="39">A pixel\'s journey</p>'); del L[i]
dots = [r for r in fixlib.card_rects(d, 39, (40, 100, 560, 800), min_w=10, min_h=10) if r.width < 30]
items = []
for k, r in enumerate(dots):
    y1 = dots[k + 1].y0 - 3 if k + 1 < len(dots) else 672
    c = fixlib.card_html(d, 39, (r.x1 + 4, r.y0 - 4, 546, y1))
    items.append('<li>' + c[len('<div class="card">'):-len('</div>')] + '</li>')
rl(r'<h4 data-p="39">Photons become numbers', r'<div data-p="39" class="box note"><p>A path planner', '<ol class="steps">' + ''.join(items) + '</ol>')
sub(r'<div data-p="39" class="box note"><span class="box-title">THE LESSON', '<div data-p="39" class="box why"><span class="box-title">THE LESSON')

# --- ch 14: one-sentence explanations as cards, formula sheet with real formulas, glossary ----------------------
i = find(r'<h3 data-p="41">One-sentence explanations</h3>')
j = find(r'<span class="box-title">Quantization</span>', i)
cards = []
for line in L[i + 1:j + 1]:
    m = re.search(r'<span class="box-title">(.*?)</span><p>(.*?)</p>', line)
    cards.append(f'<div class="card"><b>{m.group(1)}</b><p>{m.group(2)}</p></div>')
L[i + 1:j + 1] = ['<div class="cards">' + ''.join(cards) + '</div>']
sub(r'lose about log<sub>10</sub>κ digits', r'lose about \\(\\log_{10}\\kappa\\) digits')

F = [
    ('Pinhole projection', r'p \sim K\,[R \mid t]\,P,\quad u = f_x X/Z + c_x,\quad v = f_y Y/Z + c_y'),
    ('Rigid transform and inverse', r'T = \begin{bmatrix} R & t \\ 0 & 1 \end{bmatrix},\quad T^{-1} = \begin{bmatrix} R^{\top} & -R^{\top}t \\ 0 & 1 \end{bmatrix}'),
    ('Ground-plane homography', r'H = K\,[\,r_1 \;\; r_2 \;\; t\,] \quad (\text{plane } Z = 0)'),
    ('Fisheye (Kannala–Brandt)', r'r = f\,(\theta + k_1\theta^3 + k_2\theta^5 + k_3\theta^7 + k_4\theta^9)'),
    ('Quaternion from axis–angle', r'q = (\cos\tfrac{\theta}{2},\; n\sin\tfrac{\theta}{2});\quad q \text{ and } -q \text{ equal}'),
    ('Nearest rotation', r'R = U\,\operatorname{diag}\big(1, 1, \det(UV^{\top})\big)\,V^{\top}'),
    ('Least squares (normal eq.)', r'A^{\top}A\,x = A^{\top}b \quad (\text{prefer QR for accuracy})'),
    ('Levenberg–Marquardt step', r'(J^{\top}J + \lambda I)\,\delta = -J^{\top}r'),
    ('Covariance propagation', r'\Sigma_{\text{out}} \approx J\,\Sigma_{\text{in}}\,J^{\top}'),
    ('Kalman predict / update', r'x = Fx,\; P = FPF^{\top} + Q;\quad K = PH^{\top}(HPH^{\top} + R)^{-1},\; x \mathrel{+}= K(z - Hx),\; P = (I - KH)P'),
    ('Fusing two Gaussians (1D)', r'\frac{1}{\sigma^2} = \frac{1}{\sigma_1^2} + \frac{1}{\sigma_2^2},\quad \mu = \sigma^2\Big(\frac{\mu_1}{\sigma_1^2} + \frac{\mu_2}{\sigma_2^2}\Big)'),
    ('Mahalanobis gate', r'y^{\top}S^{-1}y < \chi^2 \quad (\text{2D: } 5.99 \text{ at } 95\%,\; 9.21 \text{ at } 99\%)'),
    ('RANSAC iterations', r'N = \frac{\log(1 - p)}{\log\big(1 - (1 - \varepsilon)^{s}\big)}'),
    ('Shot-noise SNR', r'\mathrm{SNR} = \frac{S}{\sqrt{S + \sigma_{\text{read}}^2}}'),
    ('Nyquist', r'f_{\text{sample}} > 2 f_{\max}'),
    ('Rule of three', r'0 \text{ failures in } n \text{ trials} \Rightarrow \text{rate} < 3/n \text{ at } 95\% \text{ confidence}'),
    ('Digits lost', r'\approx \log_{10}\kappa,\quad \kappa = \sigma_{\max}/\sigma_{\min}'),
    ('Affine quantization', r'x \approx \text{scale}\cdot(q - \text{zero\_point})'),
]
tab = ('<table class="formulas">\n<tr><th>What</th><th>Formula</th></tr>\n' +
       '\n'.join(f'<tr><td>{html.escape(a)}</td><td>\\({b}\\)</td></tr>' for a, b in F) + '\n</table>')
rl(r'<table data-p="41">', r'id="f-p42-20"', tab)
i = find(r'<h3 data-p="42">Glossary</h3>')
j = find(r'</table>', i)
rows = re.findall(r'<tr><td><b>(.*?)</b></td><td>(.*?)</td></tr>', '\n'.join(L[i:j + 1]))
L[i + 1:j + 1] = ['<dl class="glossary">\n' + '\n'.join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in rows) + '\n</dl>']
print('glossary terms', len(rows))

s = '\n'.join(L)
for left in ('f-p', 'todo-crop', '<pre data-p'):
    if left in s:
        print('  ! still contains', left, s.count(left))
finalize.finalize(s, SLUG)
