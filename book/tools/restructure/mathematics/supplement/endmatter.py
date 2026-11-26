#!/usr/bin/env python3
"""Idempotently add the self-check questions, glossary terms and reading for chapters 14-19 to the mathematics
end-matter fragments (../interview.html, ../glossary.html, ../reading.html). Re-run safely; then gen.py and apply.py."""
import re
from pathlib import Path

D = Path(__file__).resolve().parent.parent
B, E = '<!-- sup:begin -->', '<!-- sup:end -->'


def q(text, level, ans):
    return f'<details><summary>{text}<span class="level">{level}</span></summary><div class="answer"><p>{ans}</p></div></details>'


CORE = [
    q('When is a count binomial and when is it Poisson?', 'Basic',
      'Binomial when there is a fixed, countable number of independent trials, each with the same probability: misses among 2 000 test pedestrians. Poisson when events occur at random moments in continuous time or space at a constant average rate: false alarms per hour, photons per exposure. With many trials and a small probability the binomial becomes Poisson with λ = np. The Poisson variance equals its mean, so the spread of a count is its square root.'),
    q('A detector has a false-positive probability of 1e-5 per frame. What does that mean per hour at 30 fps?', 'Basic',
      'An hour has 108 000 frames, so the expected number of false positives is 1.08 and the probability of at least one is 1 − (1 − 1e-5)^108000 = 66%. Per-frame rates that look negligible become near-certainties at frame rate, which is why requirements are stated per hour or per km and why temporal confirmation over several frames is so effective.'),
    q('What does the memoryless property of the exponential distribution mean, and when is it wrong?', 'Intermediate',
      'The probability of surviving another t hours does not depend on how long the part has already survived: a five-year-old part is as good as new. That follows from a constant failure rate and is reasonable for random failures in the middle of a product life. It is wrong for early failures and for wear-out (connectors, capacitors, sensors under heat), the two ends of the bathtub curve.'),
    q('What is the RMS of rounding error, and how does it relate to the number of bits?', 'Basic',
      'For a busy signal rounded to step Δ the error is uniform on ±Δ/2, with variance Δ²/12 and RMS about 0.29Δ. For a full-scale sine this gives an SQNR of 6.02N + 1.76 dB for N bits: each bit adds 6 dB. Smooth signals that change by less than a step produce correlated errors (banding) unless dithered.'),
    q('Define entropy, cross-entropy and KL divergence and how they relate.', 'Intermediate',
      'Entropy H(p) = −Σ p log p is the average surprise of a source. Cross-entropy H(y, p) = −Σ y log p is the average surprise when outcomes from y are judged with model p. KL divergence D(y‖p) = Σ y log(y/p) ≥ 0 is the difference, H(y, p) = H(y) + D(y‖p): the extra cost of the wrong model. Since H(y) is fixed by the data, minimising cross-entropy minimises KL.'),
    q('Compute the cross-entropy and its gradient for logits (2, 1, 0.1) when the true class is the first.', 'Intermediate',
      'Softmax gives exponentials 7.39, 2.72, 1.11, sum 11.21, so p = (0.659, 0.242, 0.099). The loss is −ln 0.659 = 0.417 nats (0.60 bits). The gradient with respect to the logits is p − y = (−0.341, 0.242, 0.099): the true logit is pushed up by its missing probability, each wrong logit down by its own probability. Had the true class been the third, the loss would be 2.32 nats.'),
    q('Why is classification trained with softmax and cross-entropy rather than squared error?', 'Intermediate',
      'With squared error on softmax outputs, the gradient contains the softmax derivative, which vanishes when the output is saturated, so a confidently wrong model learns slowest. Cross-entropy cancels that factor and leaves the gradient p − y. It is also the maximum-likelihood loss for a categorical model, as squared error is for Gaussian noise.'),
    q('How many independent test objects are needed to claim a miss rate below 1e-4 with 95% confidence?', 'Basic',
      'With zero misses, n = ln(0.05)/ln(1 − 1e-4) = 29 956, about 3/p. Allowing one miss needs 47 437, two misses 62 956 (factors 4.74 and 6.30). At 99% confidence and zero misses it is 46 050. The objects must be independent and relevant to the claim; 30 000 frames from a few drives are not.'),
    q('Which confidence interval should you use for a rate near 0% or 100%, and why?', 'Intermediate',
      'Wilson or Clopper–Pearson. The textbook Wald interval p ± 1.96√(p(1−p)/n) is symmetric and based on a normal approximation that fails near the boundary: for 199 of 200 it gives 98.5–100.5%, leaving [0, 1] and far too narrow on the low side. Clopper–Pearson inverts the binomial exactly (97.3–99.99%) and guarantees the coverage; use its one-sided form for safety bounds.'),
    q('What is McNemar\'s test and when do you use it?', 'Intermediate',
      'A test for two classifiers evaluated on the same items. Only the discordant items carry information: b items right for A only, c for B only. Under no difference they split like a fair coin, χ² = (|b − c| − 1)²/(b + c). With 40 versus 25 it gives p = 0.08, where treating the same totals as independent samples gives p = 0.29. Pairing removes the noise of which items happened to be sampled.'),
    q('What is the statistical power of a test, and why are many model comparisons underpowered?', 'Intermediate',
      'Power is the probability of detecting a real effect of a given size, 1 − β. Detecting a one-point recall gain from 95% to 96% with independent test sets of 2 000 objects has only about 34% power at α = 5%; 80% power needs about 6 700 objects per model. "No significant difference" from an underpowered test says little; pair the comparison or test more.'),
    q('What are the exponential and logarithm maps of SO(3), and why do solvers use them?', 'Advanced',
      'The exponential map turns a rotation vector ω (axis × angle, an element of the tangent space so(3)) into a rotation matrix, by the Rodrigues formula; the logarithm goes back. Solvers keep the estimate as a proper rotation, compute a small 3-vector step δ with ordinary linear algebra, and apply it as R·exp(δ^). This avoids Euler-angle singularities and quaternion normalisation and keeps the matrix orthonormal.'),
    q('Compare forward-mode and reverse-mode automatic differentiation.', 'Intermediate',
      'Forward mode carries derivatives with the values (dual numbers); one pass gives derivatives with respect to one input direction, so the cost scales with the number of inputs. Reverse mode records the graph, then propagates adjoints from the output back; one backward pass gives the gradient with respect to all inputs, so the cost scales with the number of outputs, at the price of storing intermediate values. Ceres uses forward mode (Jets) for small residual blocks; training uses reverse mode (backpropagation) for one scalar loss over millions of weights.'),
    q('What are parameter blocks, residual blocks, loss functions and manifolds in Ceres?', 'Intermediate',
      'Parameter blocks are groups of unknowns that belong together (a quaternion, a translation, a 3D point). A residual block is one error term with its cost function and the parameter blocks it depends on. A loss function (Huber, Cauchy) reduces the influence of large residuals. A manifold tells Ceres how to update a block that is not a plain vector, such as a unit quaternion (QuaternionManifold) or a block with some coordinates fixed (SubsetManifold).'),
    q('What is gauge freedom in bundle adjustment and how do you remove it?', 'Advanced',
      'Reprojection errors are unchanged if the whole scene is moved, rotated and (monocular) scaled together, so the cost has a 7-dimensional valley of equal solutions and JᵀJ is singular. Fix it by holding one camera constant and fixing the scale (one translation coordinate, a known baseline or distance), or by adding a weak prior. Otherwise the solver drifts and covariances are meaningless.'),
]

WHY = [
    q('A zero-failure campaign sized at 3/p passes a system exactly at the target only 5% of the time. Is that a flaw?', 'Why',
      'No, it is the confidence level working: if a system at the limit passed often, passing would not prove anything. The real issue is the operating characteristic: the same test fails a system three times better than the target 63% of the time. Allowing two failures and testing 6.3/p raises the pass probability of that good system to 65%.'),
    q('Why might your worst slice improve on the next evaluation even though nothing changed?', 'Why',
      'Regression to the mean. Among many slices with the same true performance, the one that measured worst was partly unlucky; a fresh sample of it will on average look normal. In simulation, the worst of 30 slices at 90% true recall measured 84.7% and re-measured 90.0%. Confirm improvements on fresh data against an untouched control.'),
    q('What happens if you average two rotation matrices element by element?', 'What if',
      'The result is not a rotation: the mean of the identity and a 90° rotation about z has determinant 0.5 and columns of length 0.71. Average on the manifold instead: interpolate along the geodesic R_a·exp(s·log(R_aᵀR_b)), or use quaternion averaging, which gives the expected 45° midpoint.'),
    q('What if you treat 20 000 frames from 100 drives as independent trials?', 'What if',
      'Misses cluster by drive, so the effective sample is much smaller: with an intra-cluster correlation of 0.039 and 200 frames per drive the design effect is 8.7 and the frames are worth about 2 300 independent ones. In simulation the naive 95% interval covered the true rate only half the time; a bootstrap over drives covered it 93% of the time.'),
    q('Why did a Huber loss fail in the bundle-adjustment experiment where a Cauchy loss succeeded?', 'Why',
      'Huber grows linearly for large residuals, so each outlier still pulls with constant force; a point with two wrong observations out of six was dragged away and the solver hit its iteration limit at 3.4 px. Cauchy is redescending: its influence falls towards zero for very large residuals, so wrong matches are effectively ignored and the scene was recovered to 0.61 px. The price is a less convex cost, so it needs a good initial guess.'),
    q('What if you check an analytic Jacobian with forward differences in single precision?', 'What if',
      'With about 7 significant digits the best step is near 1e-4 and the derivative is accurate to only three or four digits, so real bugs of a few percent are visible but small errors are not, and too small a step gives pure noise. Check in double precision with central differences and a relative error, expecting 1e-7 or better.'),
    q('Why does minimising KL(q‖p) lock onto one mode while KL(p‖q) spreads out?', 'Why',
      'KL(p‖q) weights the log-ratio by p, so it is huge wherever p has mass and q has almost none: q must cover both peaks (σ = 2.09 in the example). KL(q‖p) weights by q, so it is huge wherever q puts mass where p is empty: q avoids the valley between peaks and sits on one (σ = 0.61). Maximum likelihood is the first; variational inference uses the second.'),
    q('Why does the Schur complement make bundle adjustment fast?', 'Why',
      'In the normal equations each point couples only to the cameras that see it, so the point-point block is block-diagonal with 3×3 blocks that are trivial to invert. Eliminating the points leaves a reduced system in the camera parameters only (29 unknowns in the example, against 929 in total). The same answer came 500 times faster than a dense QR of the full Jacobian.'),
    q('What if two detectors are compared on test sets with different day/night mixes?', 'What if',
      'Simpson\'s paradox can reverse the conclusion: a model better in every slice can look worse overall if its test set contains more of the hard slice (96% vs 95% by day, 62% vs 60% at night, yet 68% vs 92% overall). Compare on the same set, report per-slice numbers, and weight slices by their frequency in the operational design domain.'),
]

GLOSS = {
    'gl-poisson-process': ('Poisson process', 'Events at random moments with a constant average rate; counts per window are Poisson, gaps are exponential.'),
    'gl-memoryless': ('Memorylessness', 'Property of the exponential distribution: the remaining lifetime does not depend on the age already reached.'),
    'gl-fit': ('FIT', 'Failures in time: failures per 10⁹ device hours, the unit of hardware failure rates.'),
    'gl-entropy': ('Entropy', 'Average surprise −Σ p log p of a random variable, in bits or nats; the limit of lossless compression.'),
    'gl-cross-entropy': ('Cross-entropy', 'Average surprise of outcomes from y under a model p; the standard classification loss, −log p of the true class.'),
    'gl-kl-divergence': ('KL divergence', 'D(p‖q) = Σ p log(p/q) ≥ 0: extra cost of using q instead of p; not symmetric.'),
    'gl-mutual-information': ('Mutual information', 'How much knowing one variable reduces uncertainty about another; zero only for independent variables.'),
    'gl-softmax': ('Softmax', 'Maps logits z to probabilities exp(z_i)/Σ exp(z_j); a temperature T divides the logits first.'),
    'gl-label-smoothing': ('Label smoothing', 'Training target that moves a little probability from the true class to the others, limiting overconfidence.'),
    'gl-confidence-interval': ('Confidence interval', 'Interval from a procedure that contains the true value in the stated fraction of repeated experiments.'),
    'gl-clopper-pearson': ('Clopper–Pearson interval', 'Exact binomial confidence interval with guaranteed coverage; standard for safety-related rates.'),
    'gl-wilson-interval': ('Wilson interval', 'Score-based binomial interval that behaves well near 0% and 100%, unlike the Wald interval.'),
    'gl-operating-characteristic': ('Operating characteristic', 'Probability that a test passes as a function of the true failure rate.'),
    'gl-power': ('Statistical power', 'Probability that a test detects a real effect of a given size, 1 − β.'),
    'gl-p-value': ('p-value', 'Probability of a result at least as extreme as the observed one if the null hypothesis were true.'),
    'gl-mcnemar': ('McNemar\'s test', 'Paired test for two classifiers on the same items, using only the items on which they disagree.'),
    'gl-design-effect': ('Design effect', 'Variance inflation 1 + (m − 1)ρ from clustered samples; divides the effective sample size.'),
    'gl-bootstrap': ('Bootstrap', 'Estimating uncertainty by resampling the independent units of the data with replacement and recomputing the metric.'),
    'gl-lie-group': ('Lie group', 'A group that is also a smooth manifold, such as SO(3) rotations or SE(3) poses.'),
    'gl-tangent-space': ('Tangent space', 'The flat vector space of small motions at a point of a manifold; where solvers take steps and covariances live.'),
    'gl-exp-map': ('Exponential map', 'Maps a tangent vector (rotation vector, twist) to a group element; the logarithm map is its inverse.'),
    'gl-se3': ('SE(3)', 'The group of rigid 3D transforms (rotation plus translation), six degrees of freedom.'),
    'gl-manifold-ceres': ('Manifold (Ceres)', 'Ceres object that defines how a parameter block is updated: QuaternionManifold, SubsetManifold and others.'),
    'gl-dual-number': ('Dual number', 'a + bε with ε² = 0; arithmetic on it propagates derivatives, the basis of forward-mode autodiff.'),
    'gl-jet': ('Jet', 'Ceres forward-mode autodiff type holding a value and N partial derivatives.'),
    'gl-reverse-mode': ('Reverse-mode autodiff', 'Records the computation and propagates adjoints from the output back; backpropagation is this.'),
    'gl-ste': ('Straight-through estimator', 'Treats a rounding or step function as the identity in the backward pass, used in quantization-aware training.'),
    'gl-gauge': ('Gauge freedom', 'Transformations of the whole solution (move, rotate, scale) that leave the cost unchanged and must be fixed.'),
    'gl-schur': ('Schur complement', 'Eliminating one block of unknowns from a linear system; in bundle adjustment, the points, leaving a camera-only system.'),
}

READ = [
    'C. E. Shannon, "A mathematical theory of communication," Bell System Technical Journal, 1948. Entropy and mutual information (Chapter 15).',
    'D. J. C. MacKay, <i>Information Theory, Inference, and Learning Algorithms</i>, Cambridge University Press, 2003 (free online). Entropy, KL divergence and their use in learning.',
    'N. Kalra and S. M. Paddock, <i>Driving to Safety: How Many Miles of Driving Would It Take to Demonstrate Autonomous Vehicle Reliability?</i>, RAND, 2016. The zero-failure arithmetic of Chapter 16.',
    'A. Agresti and B. Coull, "Approximate is better than \'exact\' for interval estimation of binomial proportions," The American Statistician, 1998. Wald, Wilson and Clopper–Pearson intervals.',
    'B. Efron and R. Tibshirani, <i>An Introduction to the Bootstrap</i>, Chapman &amp; Hall, 1993. Resampling methods for intervals.',
    'J. Solà, J. Deray and D. Atchuthan, "A micro Lie theory for state estimation in robotics," arXiv:1812.01537, 2018. The compact reference for SO(3), SE(3), exp/log, Jacobians and conventions (Chapter 17).',
    'T. D. Barfoot, <i>State Estimation for Robotics</i>, 2nd ed., Cambridge University Press, 2024. Lie groups and uncertainty on manifolds.',
    'A. G. Baydin, B. A. Pearlmutter, A. A. Radul and J. M. Siskind, "Automatic differentiation in machine learning: a survey," JMLR, 2018. Forward and reverse mode (Chapter 18).',
    'S. Agarwal, K. Mierle and the Ceres Solver team, Ceres Solver documentation, ceres-solver.org. Problem modelling, manifolds, solver options and the bundle adjustment tutorial (Chapter 19).',
    'B. Triggs, P. McLauchlan, R. Hartley and A. Fitzgibbon, "Bundle adjustment: a modern synthesis," Vision Algorithms workshop, 1999. Gauge, Schur complement and robust costs.',
    'Experiments for Chapters 14 to 19: tools/restructure/mathematics/supplement/experiments (stats_numbers.py, lie_autodiff.py, ba_scipy.py, ba_ceres.cpp with Ceres 2.2, dual.cpp, check_interactive.js) and their *_output.txt files.',
]


def strip(s):
    return re.sub(re.escape(B) + r'.*?' + re.escape(E) + r'\n?', '', s, flags=re.S)


def add_before_close(sec_html, sid, block):
    m = re.search(r'<section id="%s">' % sid, sec_html)
    # end of this subsection = first </section> after it (subsections contain no nested sections)
    i = sec_html.index('</section>', m.end())
    return sec_html[:i] + block + '\n' + sec_html[i:]


p = D / 'interview.html'
s = strip(p.read_text(encoding='utf-8'))
s = add_before_close(s, 's-q-1', B + '\n' + '\n'.join(CORE) + '\n' + E)
s = add_before_close(s, 's-q-2', B + '\n' + '\n'.join(WHY) + '\n' + E)
p.write_text(s, encoding='utf-8')

p = D / 'glossary.html'
s = p.read_text(encoding='utf-8')
pairs = re.findall(r'(<dt id="([^"]+)">(.*?)</dt><dd>.*?</dd>)', s, flags=re.S)
have = {gid for _, gid, _ in pairs}
items = [(term, full) for full, gid, term in pairs]
for gid, (term, dd) in GLOSS.items():
    if gid not in have:
        items.append((term, f'<dt id="{gid}">{term}</dt><dd>{dd}</dd>'))
items.sort(key=lambda t: re.sub(r'[^a-z0-9]', '', t[0].lower()))
a, b = s.index('<dl class="glossary">') + len('<dl class="glossary">'), s.index('</dl>')
s = s[:a] + '\n' + '\n'.join(f for _, f in items) + '\n' + s[b:]
p.write_text(s, encoding='utf-8')

p = D / 'reading.html'
s = strip(p.read_text(encoding='utf-8'))
i = s.rindex('</ul>')
s = s[:i] + B + '\n' + '\n'.join(f'<li>{r}</li>' for r in READ) + '\n' + E + '\n' + s[i:]
p.write_text(s, encoding='utf-8')
print('questions', len(CORE), '+', len(WHY), '| glossary', len(items), '| reading', len(READ))
