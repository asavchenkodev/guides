"""Integrate chapter 12 (ml1-3.html) and its end matter into src.html. Idempotent: does nothing if ch-ml exists."""
import re
from pathlib import Path
H = Path(__file__).resolve().parent
src = (H / 'src.html').read_text(encoding='utf-8')
if 'id="ch-ml"' in src:
    raise SystemExit('already integrated')
body = ''.join((H / f'ml{i}.html').read_text(encoding='utf-8') for i in (1, 2, 3))
def rep(a, b, s, n=1):
    assert s.count(a) == n, (a, s.count(a)); return s.replace(a, b)
src = rep('<section class="chapter" id="ch-cheat">', body + '\n<section class="chapter" id="ch-cheat">', src)
src = rep('<h2><span class="num">12</span>Cheat sheet</h2>', '<h2><span class="num">13</span>Cheat sheet</h2>', src)
src = rep('<h3><span class="num">12.1</span>Numbers worth remembering</h3>', '<h3><span class="num">13.1</span>Numbers worth remembering</h3>', src)
src = rep('<h3><span class="num">12.2</span>One sentence each</h3>', '<h3><span class="num">13.2</span>One sentence each</h3>', src)
rows = [
 ('ISO/PAS 8800 clauses', '6.7 cause-and-effect chain, 8 assurance argument, 9 AI safety requirements, 10 measures, 11 data life cycle, 12 V&amp;V, 13 safety analysis, 14 operation, 15 tools'),
 ('Zero misses, 95% confidence', 'show recall ≥ 95%: 59 instances; ≥ 97%: 99 instances'),
 ('Instances to show 95% at 95% confidence', 'true recall 99% → about 95, 98% → about 155, 97% → about 315'),
 ('Bursty misses (3 of 5, 24 frames, 90% per frame)', 'independent: about 4 × 10⁻¹² unconfirmed; bursts of 10 frames: 1.4%'),
 ('Exposure to see a 20% regression (80% power)', '2 events per 1000 km: about 160,000 km per version; 1 per million km: about 320 million km'),
]
tr = ''.join(f'<tr><th scope="row">{a}</th><td>{b}</td></tr>\n' for a, b in rows)
i = src.find('id="s-12-1"'); j = src.find('</tbody>', i)
src = src[:j] + tr + src[j:]
cards = [
 ('AI safety requirements', 'Measurable, per slice, at the level the vehicle sees (tracks within a time budget), with thresholds derived from the system target, not borrowed metrics like mAP.'),
 ('Data as a product', 'Input space with attribute ranges, dataset requirements written before collection, verification against them and validation that they were the right ones.'),
 ('Cause-and-effect chain', 'Root cause, output insufficiency, effect at the vehicle; the architecture sits between the last two and decides which insufficiencies matter.'),
 ('Not shown is not fails', 'A slice with a good measurement and too few instances needs data, a slice whose measurement misses needs a better model or a restriction.'),
 ('Assurance deficit', 'A named gap in the argument with its bounded effect and handling; an argument without any on a first release usually means nobody looked.'),
 ('Learned doer, engineered checker', 'The end-to-end model proposes; a rule-based, ASIL-rated checker with independent perception bounds what reaches the actuators.'),
 ('Release gates', 'Cheap checks first, fleet last; each gate compares with the previous release, and severe events are argued through bounds, scenarios and leading indicators.'),
 ('Staged rollout', 'Employees, early access, growing fleet share, with stop criteria fixed before each stage and a tested over-the-air rollback.'),
]
cd = ''.join(f'<div><h4>{a}</h4><p>{b}</p></div>\n' for a, b in cards)
i = src.find('<div class="cheatsheet">'); j = src.find('</section>', i); k = src.rfind('</div>', i, j)
src = src[:k] + cd + src[k:]
def q(summary, level, *paras):
    return (f'<details><summary>{summary}<span class="level">{level}</span></summary><div class="answer">'
            + ''.join(f'<p>{p}</p>' for p in paras) + '</div></details>\n')
q1 = ''.join([
 q('Why is "mAP ≥ 0.9 on the test set" not a usable AI safety requirement for a pedestrian detector?', 'Basic',
   'It averages over confidence thresholds the system never uses, over all distances and conditions, and measures box overlap in the image instead of the errors the vehicle cares about: whether a pedestrian is confirmed in time, and how far off the lateral position is. A good average can hide a slice in which the detector fails, and a threshold on it cannot be traced to the SOTIF target. Requirements should be at the level the system consumes (confirmed tracks within a time budget), per slice of the input space, with thresholds derived from the system target. mAP can still be a training metric, if its relation to the requirements is justified.'),
 q('How is a track-level requirement for the detector derived from the AEB?', 'Intermediate',
   'Start from the hardest scenario of the acceptance criterion, a child stepping out at 50 km/h. The decision element needs a confirmed track at a time to collision of about 1.6 s; the child is half visible from about 2.4 s; that leaves 0.8 s, 24 frames at 30 fps, for a three-of-five confirmation rule. The requirement is then: a confirmed track within 0.8 s of first visibility for at least 95% of instances in every slice, with 95% confidence. The confirmation rule and the time budget are part of its context, so changing either is a change to the requirement.'),
 q('Why can two detectors with the same per-frame recall differ by orders of magnitude at track level?', 'Advanced',
   'Because confirmation needs several hits within a window, and what matters is whether misses come alone or in runs. With 90% per-frame recall, independent misses leave a pedestrian unconfirmed after 24 frames with a probability of about 4 × 10⁻¹²; misses in bursts of ten frames, from occlusion, backlight or a hard pose, give 1.4%. Real misses are bursty because their causes persist, so the evidence must come from sequence-level evaluation with the real tracker, not from per-frame numbers multiplied as if independent.'),
 q('What is the difference between dataset verification and dataset validation?', 'Intermediate',
   'Verification checks the data set against its written requirements: enough instances per slice, label error rates within limits, no leakage between training and test, attributes tagged. Validation asks whether those requirements were the right ones: whether the test set represents what the fleet meets, for example by comparing attribute distributions with field data, and whether triggering conditions are missing. A data set can pass verification and fail validation, exactly like software that meets a wrong specification.'),
 q('A slice has 117 of 120 pedestrians confirmed in time and the requirement is 95% shown with 95% confidence. Does it pass?', 'Intermediate',
   'No, it is "not shown". The measured recall is 97.5%, but the one-sided 95% Clopper–Pearson lower bound with 120 instances is about 93.7%, below 95%. The model may well be good enough; the evidence is not. The fix is more data in that slice, a few hundred instances at this level of performance, and until then the deficit is named in the assurance argument with an interim measure, such as reduced authority in that condition.'),
 q('What are the three parts of the ISO/PAS 8800 cause-and-effect chain, and why separate them?', 'Basic',
   'Root cause (data, labels, model, deployment), output insufficiency (missed or late track, ghost, position error, over-confidence) and effect at the vehicle. Separating them shows that several causes produce the same output error, so one fix rarely closes it, and that the effect depends on the architecture: a ghost that would be dangerous in a camera-only system is vetoed by radar confirmation in the AEB, while a missed pedestrian goes straight into the SOTIF budget.'),
 q('What does a safety envelope checker for an end-to-end planner check, and what can it not check?', 'Intermediate',
   'It checks what can be written down and computed cheaply: physical feasibility and comfort limits, staying in the drivable area, the RSS safe distance to every object of an independent object list over the trajectory, and hard traffic rules. It cannot judge decisions that break no rule, such as not yielding to a pedestrian who is about to cross but is still outside the safe distance. Those residual errors are argued statistically through the release gates.'),
 q('Why can fleet statistics not show that a new end-to-end release is no worse for collisions?', 'Advanced',
   'Because collisions are too rare. At about one per million kilometres, detecting a 20% regression with 80% power needs roughly 320 million kilometres per version, far more than any release cycle allows. Frequent events such as guardrail interventions need about 160,000 km for the same comparison. The severe-event argument therefore rests on the guardrail bound, scenario-based closed-loop testing concentrated on dangerous situations, and leading indicators whose link to severe events is argued and monitored.'),
])
q2 = ''.join([
 q('Why must the safety checker have its own perception?', 'Intermediate',
   'If it used the model\'s camera perception, a scene that fools the cameras would fool both the doer and the checker: a common triggering condition, the SOTIF form of a common-cause failure. Radar with a separately trained detector, or lidar, gives the checker an independent view, and its object list gets its own requirements and argument.'),
 q('Why do end-to-end driving systems ship at level 2 first?', 'Intermediate',
   'At level 2 the supervising driver, kept attentive by driver monitoring, makes many hazards controllable, so the statistical part of the argument does not have to bound everything. The guardrail bounds unsafe commands, the gates show non-regression on frequent indicators, and the driver covers what remains. The supervised fleet also produces the data that later releases and higher levels will need.'),
 q('What if the wheelchair and pram slice cannot be filled with enough real recordings?', 'Intermediate',
   'Options, in combination: targeted collection with staged scenes on test tracks and public roads, synthetic or augmented data with the synthetic-to-real gap measured, merging the slice with a neighbour if the analysis shows the network treats them alike, and a restriction or extra architectural measure while the gap exists. What is not acceptable is dropping the slice or quoting its 100% point estimate; the gap is an assurance deficit and is handled as one.'),
 q('What if guardrail interventions rise by 30% in shadow mode but no incident happens?', 'Intermediate',
   'That is a regression. Each intervention is a proposal the checker had to stop, and in shadow mode the candidate did not act, so the absence of incidents says nothing. The gate fails, the would-be interventions are clustered by scenario and root cause, and the candidate goes back to training or analysis.'),
 q('What if the team retrains the detector only to fix the occluded-pedestrian slice?', 'Intermediate',
   'It is still a new model. Every slice can change, so the full evidence of Section 12.6 is regenerated: all slices with bounds, robustness, int8 equivalence and integration timing, with the frozen regression slices checked for non-regression. The assurance argument gets a new version, and the update goes through software update management under UN R156. Automating the evidence pipeline is what keeps this affordable.'),
])
for sid, add in (('s-q-1', q1), ('s-q-2', q2)):
    i = src.find(f'id="{sid}"'); j = src.find('</section>', i)
    src = src[:j] + add + src[j:]
gl = [
 ('gl-ai-safety-requirement', 'AI safety requirement', 'A safety requirement on an AI component, refined until it is measurable on the model, for example track-level recall per slice within a time budget (ISO/PAS 8800 clause 9).'),
 ('gl-assurance-argument', 'Assurance argument', 'The structured argument, with evidence, that an AI system meets its safety requirements in its context (ISO/PAS 8800 clause 8); part of the safety case.'),
 ('gl-assurance-deficit', 'Assurance deficit', 'A known gap in an assurance argument, such as a slice that cannot yet be shown, stated with its effect and how it is handled.'),
 ('gl-clopper-pearson', 'Clopper–Pearson bound', 'Exact confidence bound for a binomial proportion; used to state with given confidence that a recall is above a threshold.'),
 ('gl-dataset-requirement', 'Dataset requirement', 'A requirement on a data set (coverage, label accuracy, independence, traceability) written before collection and verified like any other requirement.'),
 ('gl-e2e-model', 'End-to-end driving model', 'A learned model that maps sensor input directly to a trajectory or control commands, without hand-written interfaces between perception, prediction and planning.'),
 ('gl-input-space', 'Input space', 'The refinement of the ODD for an AI component: the attributes of its inputs and their ranges, which define the slices for data and evidence.'),
 ('gl-leading-indicator', 'Leading indicator', 'A frequent, measurable event (intervention, takeover, near-collision) used as evidence about rare severe events; UL 4600 calls such measures safety performance indicators.'),
 ('gl-output-insufficiency', 'Output insufficiency', 'An error in an AI component\'s output, such as a missed or late track, a ghost or a position error; the middle link of the cause-and-effect chain.'),
 ('gl-release-gate', 'Release gate', 'A check a candidate must pass before the next, more exposed stage of testing or rollout, typically compared with the previous release.'),
 ('gl-safety-envelope', 'Safety envelope checker', 'A rule-based component that tests every trajectory proposed by a planner against limits, drivable area, safe distances and hard rules, and triggers the fallback when one fails.'),
 ('gl-staged-rollout', 'Staged rollout', 'Releasing an update to employees, then early users, then growing shares of the fleet, with stop criteria fixed in advance and a tested rollback.'),
]
for gid, term, dd in gl:
    entry = f'<dt id="{gid}">{term}</dt><dd>{dd}</dd>\n'
    gi = src.find('id="ch-glossary"'); ge = src.find('</dl>', gi)
    pos = ge
    for m in re.finditer(r'<dt id="[^"]+">([^<]+)</dt>', src[gi:ge]):
        if m.group(1).lower() > term.lower():
            pos = gi + m.start(); break
    src = src[:pos] + entry + src[pos:]
reading = [
 'ISO/PAS 8800:2024, Road vehicles — Safety and artificial intelligence: clauses 8 (assurance arguments), 9 (AI safety requirements), 11 (dataset life cycle), 12 (verification and validation), 13 (safety analysis), 14 (operation); Annex B (example argument), Annex E (STPA example).',
 'BSI, use-case report on applying PD ISO/PAS 8800 to a machine-learned traffic-sign detector (requirements, data requirements, robustness and a staged argument; a public worked example).',
 'Hawkins et al., <i>Guidance on the Assurance of Machine Learning in Autonomous Systems (AMLAS)</i>, University of York (2021): a staged assurance-argument method for ML components.',
 'UL 4600, Standard for Safety for the Evaluation of Autonomous Products: safety cases, safety performance indicators and field feedback.',
 'Shalev-Shwartz, Shammah and Shashua, "On a formal model of safe and scalable self-driving cars" (2017): Responsibility-Sensitive Safety.',
 'Ames et al., "Control barrier functions: theory and applications" (European Control Conference, 2019): safety filters.',
 'Clopper and Pearson, "The use of confidence or fiducial limits illustrated in the case of the binomial", <i>Biometrika</i> 26 (1934).',
 'Nissan and Wayve, press release of 10 December 2025 on the next-generation ProPILOT (global.nissannews.com).',
]
reading.append('Experiments for Chapter 12: tools/write/functional-safety/experiments (check_ml.js: track confirmation with bursty misses, cross-checked by Monte Carlo, and release-gate exposure; slices.py: per-slice Clopper–Pearson bounds and test-set sizes).')
ri = src.find('id="ch-reading"'); rx = src.find('</ul>', ri)
assert rx > 0
src = src[:rx] + ''.join(f'<li>{r}</li>\n' for r in reading) + src[rx:]
(H / 'src.html').write_text(src, encoding='utf-8')
print('integrated')
