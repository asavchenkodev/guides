"""Hand fixes for the Classic CV chapter after a page-by-page review against the PDF.

The handbook typesets every display equation as an image; they are rewritten here in LaTeX, and the inline
symbols that lost their sub/superscripts in the text layer are restored.
"""
import sys, re, html
sys.path.insert(0, '/tmp/claude-0/w/fix')
import pymupdf as fitz, fixlib, finalize

SLUG = 'classic-cv'
PDF = '/mnt/project-files/guides/Classic_CV_Automotive_Handbook.pdf'
IMG = f'/tmp/claude-0/w/out/img/{SLUG}'
d = fitz.open(PDF)
S = open(f'/tmp/claude-0/w/out/ch/{SLUG}.html').read()


def sub(pat, new, count=1, flags=0):
    global S
    n = len(re.findall(pat, S, flags))
    assert n >= 1, pat
    S = re.sub(pat, new, S, count=count, flags=flags)


def lit(old, new, count=1):
    global S
    assert old in S, old
    S = S.replace(old, new, count)


def eq(tex):
    return f'<div class="eq">\\[ {tex} \\]</div>'


def eq_img(fid, tex):
    """Replace an uncaptioned equation image by LaTeX."""
    sub(rf'<figure data-p="\d+" id="{fid}" class="pdf-fig">.*?</figure>', lambda m: eq(tex))


def before(fid, new):
    global S
    k = S.index(f' id="{fid}" class="pdf-fig"')
    k = S.rindex('<figure', 0, k)
    S = S[:k] + new + '\n' + S[k:]


def recrop(fid, pno, rect):
    """Crop a captioned figure again, without the equation image the PDF placed above it."""
    fixlib.crop(d, pno, rect, f'{IMG}/{fid}.png')
    r = fitz.Rect(rect)
    sub(rf'(id="{fid}" class="pdf-fig"><img src="\.\./img/{SLUG}/{fid}\.png") width="\d+" height="\d+"',
        rf'\1 width="{round(r.width * 1.333)}" height="{round(r.height * 1.333)}"')


# --- display equations ---------------------------------------------------------------------------------
eq_img('f-p7-1', r'u = f_x\,\frac{X}{Z} + c_x, \qquad v = f_y\,\frac{Y}{Z} + c_y')
eq_img('f-p8-2', r'\lambda \begin{pmatrix} u \\ v \\ 1 \end{pmatrix} = '
       r'\underbrace{\begin{pmatrix} f_x & s & c_x \\ 0 & f_y & c_y \\ 0 & 0 & 1 \end{pmatrix}}_{K\ (\text{intrinsics})}'
       r'\underbrace{[\,R \;\; t\,]}_{\text{extrinsics}} \begin{pmatrix} X_w \\ Y_w \\ Z_w \\ 1 \end{pmatrix}, \qquad P = K\,[R \mid t]')
recrop('f-2-3', 9, (71, 506, 524, 629))
before('f-2-3', eq(r'r^2 = x^2 + y^2, \qquad x_d = x\,(1 + k_1 r^2 + k_2 r^4 + k_3 r^6) + 2p_1 xy + p_2\,(r^2 + 2x^2)'))
eq_img('f-p15-3', r'\lambda \begin{pmatrix} u \\ v \\ 1 \end{pmatrix} = K\,[\,r_1 \;\; r_2 \;\; t\,] \begin{pmatrix} X \\ Y \\ 1 \end{pmatrix} '
       r'= H \begin{pmatrix} X \\ Y \\ 1 \end{pmatrix}')
eq_img('f-p15-4', r'h_1^{\top} B\, h_2 = 0, \qquad h_1^{\top} B\, h_1 = h_2^{\top} B\, h_2, \qquad B = K^{-\top} K^{-1}')
eq_img('f-p16-5', r'\min_{K,\,d,\,\{R_i, t_i\}} \sum_{i=1}^{N_{\text{img}}} \sum_{j=1}^{N_{\text{pts}}} \big\| x_{ij} - \pi(K, d, R_i, t_i, X_j) \big\|^2')
eq_img('f-p18-6', r'd = \frac{h}{\tan\alpha} \quad\Rightarrow\quad \delta d \approx \frac{d^2 + h^2}{h}\,\delta\alpha \approx \frac{d^2}{h}\,\delta\alpha')
eq_img('f-p21-8', r'\min_{\{R_c, t_c\}_{c=1..4},\ \{T_k\}} \sum_{c} \sum_{k \in \text{vis}(c)} \sum_{j} '
       r'\rho\Big( \big\| x_{ckj} - \pi_c\big(R_c\,(T_k X_j) + t_c\big) \big\|^2 \Big) + \sum_k \big\| T_k \ominus T_k^{\text{survey}} \big\|^2_{\Sigma_k}')
eq_img('f-p23-9', r'M = \sum_{(x,y) \in W} w(x,y) \begin{pmatrix} I_x^2 & I_x I_y \\ I_x I_y & I_y^2 \end{pmatrix}, \qquad '
       r'R_{\text{Harris}} = \det M - k\,(\operatorname{tr} M)^2, \qquad R_{\text{Shi-Tomasi}} = \min(\lambda_1, \lambda_2)')
eq_img('f-p27-10', r"H = K' \Big( R - \frac{t\,n^{\top}}{d} \Big) K^{-1}")
eq_img('f-p28-11', r'\hat{x}_2^{\top} E\, \hat{x}_1 = 0, \quad E = [t]_{\times} R \qquad\qquad x_2^{\top} F\, x_1 = 0, \quad F = K_2^{-\top} E\, K_1^{-1}')
eq_img('f-p30-12', r'N = \frac{\log(1 - p)}{\log(1 - w^s)}')
eq_img('f-p31-13', r'\min_x \tfrac{1}{2} \sum_i \| r_i(x) \|^2 \quad\Rightarrow\quad \big(J^{\top}J + \mu\,\operatorname{diag}(J^{\top}J)\big)\,\Delta x = -J^{\top} r')
eq_img('f-p34-14', r'I_x\, u + I_y\, v + I_t = 0')
eq_img('f-p34-15', r'\underbrace{\begin{pmatrix} \sum I_x^2 & \sum I_x I_y \\ \sum I_x I_y & \sum I_y^2 \end{pmatrix}}_{M\ (\text{structure tensor})} '
       r'\begin{pmatrix} u \\ v \end{pmatrix} = -\begin{pmatrix} \sum I_x I_t \\ \sum I_y I_t \end{pmatrix}')
eq_img('f-p38-16', r'\min_{\{R_i, t_i\},\, \{X_j\}} \sum_{(i,j) \in \text{obs}} \rho\Big( \big\| x_{ij} - \pi(K, R_i X_j + t_i) \big\|^2_{\Sigma_{ij}} \Big)')
recrop('f-14-1', 40, (71, 305, 524, 471))
before('f-14-1', eq(r'Z = \frac{f\,b}{d} \quad\Rightarrow\quad \delta Z = \frac{Z^2}{f\,b}\,\delta d'))
eq_img('f-p40-17', r'L_r(p,d) = C(p,d) + \min\Big( L_r(p-r, d),\; L_r(p-r, d \pm 1) + P_1,\; \min_k L_r(p-r, k) + P_2 \Big) - \min_k L_r(p-r, k)')
recrop('f-15-1', 42, (71, 442, 524, 607))
before('f-15-1', eq(
    r'\begin{aligned} \text{Predict:}\quad & x^- = Fx, \qquad P^- = FPF^{\top} + Q \\ '
    r'\text{Update:}\quad & S = HP^-H^{\top} + R, \qquad K = P^-H^{\top}S^{-1} \\ '
    r'& x = x^- + K\,(z - Hx^-), \qquad P = (I - KH)\,P^- \end{aligned}'))

# --- p18: the pitch-error table was drawn half as text, half as an image --------------------------------
sub(r'<div data-p="18" class="box note"><span class="box-title">Pitch error</span>.*?id="f-p18-7".*?</figure>',
    lambda m: '<table class="rows">\n<tr><th>Pitch error</th><th>d = 3 m, h = 1.0 m (SVM)</th><th>d = 10 m, h = 1.2 m</th>'
              '<th>d = 20 m, h = 1.2 m</th><th>d = 50 m, h = 1.2 m</th></tr>\n'
              '<tr><th scope="row">0.1°</th><td>1.7 cm</td><td>15 cm</td><td>58 cm</td><td>3.6 m</td></tr>\n'
              '<tr><th scope="row">0.5°</th><td>9 cm</td><td>74 cm</td><td>2.9 m</td><td>18 m</td></tr>\n</table>', flags=re.S)

# --- inline symbols (sub/superscripts come from the converter; these are written as math) --------------------------------------------------
sub(r'along the ray of x1 all project', r'along the ray of \\(x_1\\) all project')   # caption (the alt text keeps plain x1)
lit('<p data-p="28">[t]× is', r'<p data-p="28">\([t]_{\times}\) is')
lit('Jacobian J = ∂r/∂x', r'Jacobian \(J = \partial r/\partial x\)')
lit('as R ← exp([δθ]×)R', r'as \(R \leftarrow \exp([\delta\theta]_{\times})\,R\)')
lit('small penalty P1 (slanted', r'small penalty \(P_1\) (slanted')
lit('large penalty P2 (object', r'large penalty \(P_2\) (object')

# --- ch 18: cheat sheet; its "questions you will be asked" become interview cards --------------------
lit('<section class="chapter" id="ch-18">', '<section class="chapter" id="ch-cheat">')
i = S.index('<section id="s-18-3">'); j = S.index('</section>', i)
qa = re.findall(r'<h4 data-p="\d+">"?(.*?)"?</h4>\n<p data-p="\d+">(.*?)</p>', S[i:j])
assert len(qa) == 5, qa
block = ('<section class="interview" id="s-18-3">\n<h3><span class="num">18.3</span>Common questions</h3>\n' +
         '\n'.join(f'<details><summary>{q}</summary><div class="answer"><p>{a}</p></div></details>' for q, a in qa) + '\n')
S = S[:i] + block + S[j:]

for left in ('f-p', 'todo-crop', '<pre data-p'):
    if left in S:
        print('  ! still contains', left, S.count(left))
finalize.finalize(S, SLUG)
