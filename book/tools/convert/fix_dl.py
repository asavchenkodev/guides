"""Hand fixes for the Deep Learning chapter after reviewing every page against the PDF."""
import sys, re
sys.path.insert(0, '/tmp/claude-0/w/fix')
import pymupdf as fitz, fixlib, finalize

SLUG = 'deep-learning-vision'
PDF = '/mnt/project-files/guides/Deep_Learning_Vision_Architectures_Guide.pdf'
IMG = f'/tmp/claude-0/w/out/img/{SLUG}'
d = fitz.open(PDF)
s = open(f'/tmp/claude-0/w/out/ch/{SLUG}.html').read()

def sub1(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:80])
    s = s.replace(old, new)

# 3.2 attention: subscripts and the formula as math
sub1('dot product of Qi and Kj', r'dot product of \(Q_i\) and \(K_j\)')
sub1('Dividing by √d (the vector length)', r'Dividing by \(\sqrt{d}\) (the vector length)')
sub1('<p data-p="13">Attention(Q, K, V) = softmax( Q·Kᵀ / √d ) · V</p>',
     r'<div class="eq">\[ \mathrm{Attention}(Q,K,V) = \mathrm{softmax}\!\left(\frac{QK^{\top}}{\sqrt{d}}\right) V \]</div>')

# 12.2 Kalman figure: the crop lost its labels, which leaked into the text
fixlib.crop(d, 42, (55, 60, 545, 138), f'{IMG}/f-12-2.png')
s = re.sub(r'(<img src="\.\./img/deep-learning-vision/f-12-2\.png" width=")\d+(" height=")\d+', r'\g<1>653\g<2>104', s)
s = re.sub(r'\n<p data-p="42">(weight = Kalman gain \(trust in measurement vs\. model\)|detection|updated: between both, more certain'
           r'|detection updated: between both, more certain)</p>', '', s)
assert 'updated: between both' not in s

# 16.1 concept map was cut into three crops: one figure for the whole map
fixlib.crop(d, 53, (48, 222, 548, 446), f'{IMG}/f-16-1.png')
i = s.index('<figure data-p="53" id="f-16-1"'); j = s.index('what it takes to ship them.</p>', i) + len('what it takes to ship them.</p>')
s = s[:i] + ('<figure data-p="53" id="f-16-1" class="pdf-fig"><img src="../img/deep-learning-vision/f-16-1.png" width="667" height="299" '
             'loading="lazy" alt="Concept map of the guide"><figcaption><b>Figure 16.1</b> <b>Concept map of the guide.</b> '
             'Read left to right: how networks learn → what they are made of → what they predict → what it takes to ship them.'
             '</figcaption></figure>') + s[j:]

# glossary as a definition list; reading list as its own short section
s, n = finalize.glossary_dl(s, '<h2 data-p="56">Glossary</h2>', '<section id="s-16-x1">')
print('glossary terms', n)
sub1('<section id="s-16-x1">\n<h3 data-p="58">Where to go deeper</h3>', '</section>\n<section class="chapter" id="ch-reading">\n<h2>Where to go deeper</h2>')
s = s.replace('</section>\n</section>\n</main>', '</section>\n</main>')
# the cheat sheet chapter
sub1('<section class="chapter" id="ch-16">', '<section class="chapter" id="ch-cheat">')

finalize.finalize(s, SLUG)
