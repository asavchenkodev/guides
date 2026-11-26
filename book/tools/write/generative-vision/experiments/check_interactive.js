// Numbers quoted in Sections 4.5 and 7.3. Run: node book/tools/write/generative-vision/experiments/check_interactive.js
const M = require('../interactive.js');
const f = s => `in=${(100*s.inClass).toFixed(0)}% off=${(100*s.offData).toFixed(0)}% spread=${s.spread.toFixed(2)}`;
for (const sampler of ['ddim', 'ddpm', 'flow'])
  for (const steps of [1, 2, 3, 5, 10, 20, 50, 100]) console.log(sampler, 'uncond', steps, f(M.sample({ steps, w: 1, cls: '', sampler, n: 400, seed: 11 }).stats));
for (const w of [0, 1, 2, 3, 5, 7.5]) console.log('ddim 50 steps class A w=' + w, f(M.sample({ steps: 50, w, cls: 'A', sampler: 'ddim', n: 400, seed: 11 }).stats));
for (const w of [1, 3, 7.5]) console.log('ddim 50 steps class B w=' + w, f(M.sample({ steps: 50, w, cls: 'B', sampler: 'ddim', n: 400, seed: 11 }).stats));
for (const d of ['a4', 'phone', 'desk']) for (const m of ['fix336', 'fix448', 'anyres', 'tiles448', 'native']) {
  const r = M.vlmInput(d, m, 1280); console.log(d, m, Math.round(r.w) + 'x' + Math.round(r.h), 'tokens', r.tokens, 'font', r.font.toFixed(1), r.label); }
for (const b of [256, 1280, 4096, 16384]) { const r = M.vlmInput('a4', 'native', b); console.log('a4 native budget', b, Math.round(r.w) + 'x' + Math.round(r.h), r.tokens, r.font.toFixed(1)); }
