"""Idempotently add the supplement's self-check questions, glossary terms and reading entries to the
camera-pipeline restructure fragments (interview.html, glossary.html, reading.html)."""
import re
from pathlib import Path
D = Path(__file__).resolve().parents[1]


def qa(q, level, a):
    return f'<details><summary>{q}<span class="level">{level}</span></summary><div class="answer"><p>{a}</p></div></details>'


Q1 = [
    qa('What is CIE XYZ, and why is it the reference for every other colour space?', 'Basic',
       'XYZ are the tristimulus values obtained by weighting a spectrum with the CIE 1931 colour matching functions, which were derived from human colour-matching experiments. Two stimuli with equal XYZ match for the standard observer, and Y is luminance. sRGB, BT.709, BT.2020, CIELAB and display colour are all defined by fixed transforms from XYZ, so it is the common ground on which camera colour, display colour and colour measurement meet.'),
    qa('What does a colour correction matrix do, and where in the pipeline does it sit?', 'Basic',
       'After white balance it maps the sensor\'s own white-balanced RGB onto standard primaries (for example linear sRGB) with a 3 × 3 matrix. It sits in linear light, before the transfer function, because it models a mixing of channels that is only valid on linear values. It is fitted on a chart such as the ColorChecker, with rows summing to one so that white stays white; on the simulated camera it reduces the mean ΔE00 from 7.5 to 2.4.'),
    qa('Why can no 3 × 3 matrix make a camera see colour exactly like a person?', 'Intermediate',
       'Because the camera\'s spectral sensitivities are not a linear combination of the eye\'s colour matching functions (the Luther condition is not met). Spectra that match for the eye can then differ for the camera and vice versa (sensor metamerism), so any matrix is a best fit for a set of reference colours and a given light, with a residual error.'),
    qa('Why is a transfer function such as sRGB applied before storing 8-bit images?', 'Basic',
       'Lightness perception is roughly a cube root of luminance, but a linear code spends half its values on the brightest stop. The transfer function expands the shadows and compresses the highlights before quantisation, so 8 bits give steps that are nearly invisible everywhere. At 1 % grey an 8-bit linear step is about 2.7 L* units, an 8-bit sRGB step about 0.5.'),
    qa('What is the difference between luma and luminance, and between limited and full range?', 'Intermediate',
       'Luminance Y is a linear-light quantity from XYZ; luma Y′ is a weighted sum of gamma-encoded R′G′B′ with the coefficients of BT.601, BT.709 or BT.2020. Limited (video) range puts 8-bit black at 16 and white at 235 (chroma 16 to 240); full range uses 0 to 255. The matrix and the range are metadata that must travel with a YUV buffer, or the consumer decodes washed-out or clipped and slightly hue-shifted colours.'),
    qa('How many electrons does a pixel collect from a grey object at 1 lux?', 'Intermediate',
       'Follow the light: sensor-plane illuminance is about scene lux × reflectance × lens transmission / (4N²), 1.6 % of the scene at f/1.6 with an 18 % grey object. Daylight delivers about 10 850 photons/s/µm² per lux, and a green pixel with peak QE 0.6 converts about 2 330 of them. A 3 µm pixel at 33 ms then collects about 11 electrons, an SNR of 2.8 with 2 e⁻ read noise; about 10 lux are needed for SNR 10.'),
    qa('Which image-quality properties are measured for an automotive camera, and how is the testing different from consumer cameras?', 'Intermediate',
       'Tone response, noise and SNR curve with dynamic range, sharpness (slanted-edge SFR), texture, colour accuracy and white balance, uniformity, flare, LED flicker and contrast detection probability. Automotive tests cover the whole HDR range including SNR dips, the full temperature range, behaviour over time (flicker, exposure and white-balance stability), and are judged against what perception needs; IEEE Std 2020-2024 defines the automotive-specific metrics.'),
    qa('What is measured on every camera module at the end of line, and where is it stored?', 'Basic',
       'Identity and link, focus (SFR in centre and corners), dark frames for black level and hot pixels, flat fields under two or three lights for the shading table and the R/G and B/G ratios, and for geometric cameras the intrinsics. The results go into a versioned record with a CRC in the module\'s EEPROM or the sensor\'s OTP, are read back and verified with a corrected capture, and every measurement is uploaded for traceability.'),
    qa('How does the software apply stored white-balance ratios?', 'Advanced',
       'The AWB still estimates the light and looks up the golden gains for it. Each gain is multiplied by the ratio of the golden to the unit\'s R/G or B/G measured under the calibration lights, interpolated along colour temperature between them. In the simulation this makes a unit practically identical to golden under the calibration lights (0.3 ΔE00 at the 95th percentile), but a spiky fluorescent light between two broadband calibration lights is only partly corrected unless it is calibrated as a third light.'),
]
Q2 = [
    qa('Why does a CCM that improves colour accuracy make low-light images worse?', 'Why',
       'Its large diagonal and negative off-diagonal terms subtract channel overlap, and each output channel adds the independent noise of three inputs: a row like (1.92, −0.72, −0.20) has a noise gain of about 2.1. In good light the colour gain is worth it; at high gain the same matrix multiplies chroma noise, so ISPs blend towards a weaker matrix or lower saturation as gain rises.'),
    qa('What if a network trained on linear RGB is fed sRGB-encoded images?', 'What if',
       'Every value except black and white moves: mid-grey 0.18 becomes 0.46, shadows are lifted strongly and contrast ratios change. The network sees a systematic distribution shift, typically losing accuracy in dark scenes, without any error message. The cure is to specify linear or encoded, the curve, the bit depth, the colour space and range of every perception input, and to keep training and deployment pipelines identical.'),
    qa('Why are datasheet SNR1 values of two sensors often not comparable?', 'Why',
       'Vendors use different conditions: sensor-plane versus scene illuminance (about a factor of 60 at f/1.6 with grey), white versus grey objects, exposure times, light spectra and sometimes noise reduction. Comparison requires the same definition, ideally EMVA 1288 for the bare sensor and the same camera-level measurement for the module.'),
    qa('Why calibrate every unit instead of tightening the part tolerances?', 'Why',
       'Filter, IR-cut and lens tolerances that are cheap to manufacture already give a few percent of colour-ratio spread; in the simulation a ±6 % R/G limit has a Cpk of 0.56 and would reject 9.4 % of modules. A few seconds of measurement and a software correction remove most of the spread and let the specification apply to the calibrated result instead of the raw part.'),
    qa('What if the calibration record is missing or corrupt in a car?', 'What if',
       'The camera must still work: the software falls back to golden values, sets a diagnostic trouble code and tells perception and calibration monitors that this camera is uncalibrated, so they can widen tolerances or degrade features. Blocking the stream would turn a small colour error into a lost rear-view or surround-view function.'),
    qa('Why must the golden sample sit near the centre of the production distribution, and what if a station\'s light source drifts?', 'What if',
       'All corrections are measured relative to the golden sample, so a golden unit at the edge of the distribution makes every correction larger and pushes some units beyond plausibility limits. A drifting station lamp calibrates every unit consistently to the wrong target; only correlation with reference modules across stations and periodic spectrometer checks reveal it, which is why both are part of the production control plan.'),
]

GLOSS = [
    ('gl-cie-xyz', 'CIE XYZ', 'Tristimulus values from the CIE 1931 colour matching functions; Y is luminance. The reference for all colour spaces.'),
    ('gl-chromaticity', 'Chromaticity (xy)', 'Colour without brightness: x = X/(X+Y+Z), y = Y/(X+Y+Z); plotted in the chromaticity diagram.'),
    ('gl-gamut', 'Gamut', 'The set of colours a colour space or device can represent; for three primaries, a triangle in the xy diagram.'),
    ('gl-metamerism', 'Metamerism', 'Different spectra that produce the same colour response; sensor metamerism means the camera and the eye disagree about which spectra match.'),
    ('gl-luther-condition', 'Luther condition', 'Camera sensitivities that are a linear combination of the eye\'s colour matching functions; met by no real sensor, so a CCM is always an approximation.'),
    ('gl-cielab', 'CIELAB / ΔE00', 'Roughly perceptually uniform colour space (L*, a*, b*); ΔE00 (CIEDE2000) is the standard colour-difference formula, about 1 near the visibility threshold.'),
    ('gl-transfer-function', 'Transfer function (OETF/EOTF)', 'Curve between linear light and code values: sRGB, BT.709, PQ, HLG. An encoding contract, not a tone-mapping choice.'),
    ('gl-luma', 'Luma (Y′)', 'Weighted sum of gamma-encoded R′G′B′ (BT.601/709/2020 coefficients); not the same as luminance Y.'),
    ('gl-limited-range', 'Limited / full range', '8-bit Y′CbCr coding with Y in 16–235 and C in 16–240 (limited) or 0–255 (full); must match between producer and consumer.'),
    ('gl-eol', 'EOL calibration', 'Per-unit measurement at the end of a production line; for camera modules black level, defects, shading, white-balance ratios, focus and intrinsics.'),
    ('gl-golden-sample', 'Golden sample', 'Reference module near the centre of the production distribution; tuning is done on it and per-unit data are stored relative to it.'),
    ('gl-otp', 'OTP / module EEPROM', 'Non-volatile memory in the sensor (one-time programmable) or on the module that carries the per-unit calibration record.'),
    ('gl-cpk', 'Cpk', 'Process capability: distance from the process mean to the nearer specification limit in units of three standard deviations; 1.33 or more is a common target.'),
    ('gl-flat-field', 'Flat field', 'Image of a uniform light source; used to measure shading, white-balance ratios and weak pixels.'),
]

READ = [
    'IEC 61966-2-1 (sRGB), ITU-R BT.601, BT.709, BT.2020 and BT.2100 (PQ, HLG): the definitions of the colour spaces, matrices, ranges and transfer functions used in Chapter 4.',
    'C. Poynton, <i>Digital Video and HD: Algorithms and Interfaces</i>, Morgan Kaufmann. Luma versus luminance, ranges, chroma subsampling and transfer functions explained carefully.',
    'R. W. G. Hunt and M. R. Pointer, <i>Measuring Colour</i>, Wiley. CIE colorimetry, CIELAB and colour-difference formulae.',
    'ISO 12233 (SFR), ISO 14524 (OECF), ISO 15739 (noise), ISO 17321-1 (colour characterisation), ISO 17957 (shading), ISO 18844 (flare), ISO 19567-2 (texture): the camera image-quality measurement standards behind Section 10.',
    'IEEE Std 2020-2024, Standard for Automotive System Image Quality: flicker, contrast detection probability and other automotive metrics.',
    'TI E2E forum thread 1508326, "TDA4AEN-Q1: OTP calibration for AWB/LSC" (2025): TI states that per-unit OTP calibration is not part of its SDK.',
    'Experiments for Chapters 3.5, 4.3–4.5 and 14: tools/restructure/camera-pipeline/supplement/experiments (cp_numbers.py: CCM fit and ΔE, code values per stop, photons per lux and SNR, unit-spread Monte Carlo with two- and three-light ratios, shading spread; check_interactive.js for Figure 3.4).',
]

MARK = 'Why can no 3 × 3 matrix make a camera'


def patch_interview():
    p = D / 'interview.html'
    s = p.read_text(encoding='utf-8')
    if MARK in s:
        return
    i = s.index('<section id="s-q-2">')
    j = s.rindex('</section>', 0, i)
    s = s[:j] + '\n'.join(Q1) + '\n' + s[j:]
    i = s.index('<section id="s-q-2">')
    j = s.index('</section>', i)
    s = s[:j] + '\n'.join(Q2) + '\n' + s[j:]
    p.write_text(s, encoding='utf-8')


def patch_glossary():
    p = D / 'glossary.html'
    s = p.read_text(encoding='utf-8')
    items = re.findall(r'<dt id="([^"]+)">(.*?)</dt><dd>(.*?)</dd>', s, flags=re.S)
    have = {i[0] for i in items}
    items += [g for g in GLOSS if g[0] not in have]
    items.sort(key=lambda t: re.sub(r'<[^>]+>', '', t[1]).lower())
    body = '\n'.join(f'<dt id="{a}">{b}</dt><dd>{c}</dd>' for a, b, c in items)
    s = re.sub(r'(<dl class="glossary">\n?).*?(\n?</dl>)', lambda m: m.group(1) + body + m.group(2), s, flags=re.S)
    p.write_text(s, encoding='utf-8')


def patch_reading():
    p = D / 'reading.html'
    s = p.read_text(encoding='utf-8')
    if 'IEC 61966-2-1' in s:
        return
    i = s.rindex('</ul>')
    s = s[:i] + ''.join(f'<li>{r}</li>\n' for r in READ) + s[i:]
    p.write_text(s, encoding='utf-8')


patch_interview(); patch_glossary(); patch_reading()
print('end matter patched')
