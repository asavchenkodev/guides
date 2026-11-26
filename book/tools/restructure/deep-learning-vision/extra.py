import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply import cut


def patch(html):
    html, _ = cut(html, 's-0-x3')      # "How to read this guide" wrapper
    # untitled summary box directly under a chapter heading becomes the chapter lead
    html = re.sub(r'(</h2>\s*)<div class="box note"><p>(.*?)</p></div>', r'\1<p class="lead">\2</p>', html, flags=re.S)
    html = html.replace('This chapter condenses the guide into', 'This section condenses the chapter into')
    return html


# ---- 2026-11-13 extension (Sections 4.5, 5.7, 9.3, 10.5, 15.4, 15.5; inserts from tools/write/deep-learning-vision)
GLOSSARY_ADDED = [
    ('gl-self-supervised-learning', 'Self-supervised learning', 'Pretraining on unlabelled data with a task whose answer is in the data itself (matching views, matching a teacher, reconstructing hidden patches).'),
    ('gl-infonce', 'InfoNCE (NT-Xent)', 'Contrastive loss: pick the partner view of each sample among all views in the batch; chance level is log(2N − 1).'),
    ('gl-collapse', 'Collapse (representation)', 'Failure of self-supervised training in which every input maps to the same output; prevented by negatives, centring and sharpening, or asymmetric designs.'),
    ('gl-mae', 'MAE (masked autoencoder)', 'Self-supervised ViT pretraining that hides 75 % of patches and reconstructs their pixels with a light decoder.'),
    ('gl-linear-probe', 'Linear probe', 'Evaluation of frozen features by training only a linear classifier on top of them.'),
    ('gl-soft-nms', 'Soft-NMS', 'NMS variant that multiplies the scores of overlapping boxes by a decaying factor instead of deleting them.'),
    ('gl-detection-calibration', 'Detection calibration', 'Agreement between detector scores and the observed fraction of correct boxes, measured after NMS at a stated IoU threshold, per class and slice.'),
    ('gl-keypoint-heatmap', 'Keypoint heatmap', 'Per-keypoint output map trained to show a Gaussian blob at the point; decoded by a refined peak search.'),
    ('gl-oks', 'OKS (object keypoint similarity)', 'Keypoint counterpart of IoU: errors normalised by object scale and a per-keypoint tolerance.'),
    ('gl-grad-cam', 'Grad-CAM', 'Class-specific heatmap from last-stage feature maps weighted by their average gradients, followed by ReLU.'),
    ('gl-integrated-gradients', 'Integrated Gradients', 'Attribution that integrates input gradients along a path from a baseline image; attributions sum to the output difference.'),
    ('gl-shortcut-learning', 'Shortcut learning', 'A model relying on an accidental cue that correlates with the label in training data (a logo, a corner mark, background).'),
    ('gl-adversarial-example', 'Adversarial example', 'Input changed by an optimised, usually tiny perturbation that makes the model wrong.'),
    ('gl-fgsm-pgd', 'FGSM / PGD', 'Gradient attacks: one step along the sign of the input gradient (FGSM), or many projected small steps (PGD).'),
    ('gl-adversarial-training', 'Adversarial training', 'Training on adversarial examples generated on the fly; the defence that has held up, at a cost in compute and clean accuracy.'),
]
LINKS_ADDED = [
    ('Variants such as <i>Soft-NMS</i> (decay scores instead of deleting) and class-aware or distance-aware thresholds mitigate this.',
     ' Section 5.7 compares them.'),
    ('No labels needed — perfect for the huge amount of unlabelled fleet video in automotive.', ' Section 4.5 explains how these methods work.'),
    ('but are not a safety argument by themselves.', ' Section 15.4 shows what they can and cannot show.'),
    ('still requires assessing manipulation threats to sensors and models.', ' Section 15.5 explains the attacks and defences.'),
]


def patch_added(html):
    html = html.replace('<meta name="guide-version" content="2026-10-29">', '<meta name="guide-version" content="2026-11-13">')
    for old, add in LINKS_ADDED:
        if old in html and old + add not in html:
            html = html.replace(old, old + add, 1)
    i = html.find('id="ch-glossary"')
    if i < 0:
        return html
    a = html.index('<dl class="glossary">', i); b = html.index('</dl>', a)
    body = html[a + len('<dl class="glossary">'):b]
    items = re.findall(r'(<dt\b[^>]*>(.*?)</dt>\s*<dd>.*?</dd>)', body, flags=re.S)
    have = set(re.findall(r'<dt id="([^"]+)"', body))
    for gid, term, dd in GLOSSARY_ADDED:
        if gid not in have:
            items.append((f'<dt id="{gid}">{term}</dt><dd>{dd}</dd>', term))
    items.sort(key=lambda t: re.sub(r'<[^>]+>', '', t[1]).lower())
    return html[:a] + '<dl class="glossary">\n' + '\n'.join(t[0] for t in items) + '\n' + html[b:]


_patch_orig = patch


def patch(html):  # noqa: F811
    return patch_added(_patch_orig(html))
