#!/usr/bin/env node
/* Check every figure of a chapter in one pass and print a short report.

   node book/tools/write/figcheck.js <slug>          the built page ch/<slug>.html (after assemble.py + build_book.py)
   node book/tools/write/figcheck.js <slug> --figs   figs.py only, before src.html exists (interactive placeholders skipped)
   options: --out DIR (default /tmp/figcheck/<slug>), --only f-3-1,ctx (figure ids or FIGS names), --mobile (390 px wide)

   For each figure and each tab / stepper step it flags SVG labels that overlap other labels or stick out of the SVG,
   and on the page it reports JS errors, KaTeX errors, leftover <!--FIG:--> markers, broken images and horizontal
   overflow. It writes one PNG per figure state (device scale 1, captions hidden) and contact sheets OUT/sheet-N.png (each <= 1560 px)
   so all figures can be looked at in a few images read in ONE response; open a single PNG only for flagged figures.
*/
const { chromium } = require('playwright');
const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const BOOK = path.resolve(__dirname, '..', '..');
const args = process.argv.slice(2);
const slug = args.find(a => !a.startsWith('--') && !isOptVal(a));
function isOptVal(a) { const i = args.indexOf(a); return i > 0 && ['--out', '--only'].includes(args[i - 1]); }
function opt(name, def) { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : def; }
if (!slug) { console.error('usage: figcheck.js <slug> [--figs] [--out DIR] [--only ids] [--mobile]'); process.exit(2); }
const FIGS_MODE = args.includes('--figs');
const MOBILE = args.includes('--mobile');
const OUT = path.resolve(opt('--out', `/tmp/figcheck/${slug}${MOBILE ? '-m' : ''}`));
const ONLY = (opt('--only', '') || '').split(',').filter(Boolean);
fs.mkdirSync(OUT, { recursive: true });
for (const f of fs.readdirSync(OUT)) if (f.endsWith('.png')) fs.unlinkSync(path.join(OUT, f));

function figsPage() {
  const dir = path.join(BOOK, 'tools', 'write', slug);
  const py = `
import importlib.util, json, sys
sys.path.insert(0, ${JSON.stringify(path.join(BOOK, 'tools', 'write'))})
spec = importlib.util.spec_from_file_location('figs_check', ${JSON.stringify(path.join(dir, 'figs.py'))})
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print(json.dumps({k: v for k, v in m.FIGS.items() if k != 'interactive-js'}))`;
  const r = spawnSync('python3', ['-c', py], { encoding: 'utf8', maxBuffer: 1 << 28 });
  if (r.status !== 0) { console.error(r.stderr); process.exit(1); }
  const figs = JSON.parse(r.stdout);
  const css = ['guide.css', 'book.css'].map(c => `<link rel="stylesheet" href="file://${path.join(BOOK, 'assets', c)}">`).join('\n');
  const body = Object.entries(figs).map(([k, v]) =>
    `<figure class="paper" id="fig-${k}" data-name="${k}">${v}<figcaption><b>${k}</b></figcaption></figure>`).join('\n');
  const file = path.join(OUT, 'figs.html');
  fs.writeFileSync(file, `<!doctype html><html><head><meta charset="utf-8">${css}</head>
<body style="margin:16px"><div style="width:${MOBILE ? 358 : 752}px">${body}</div></body></html>`);
  return file;
}

(async () => {
  const file = FIGS_MODE ? figsPage() : path.join(BOOK, 'ch', `${slug}.html`);
  if (!fs.existsSync(file)) { console.error('missing ' + file + ' (run assemble.py and build_book.py first)'); process.exit(1); }
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: MOBILE ? { width: 390, height: 844 } : { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  const errs = [];
  page.on('pageerror', e => errs.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  await page.goto('file://' + file);
  await page.addStyleTag({ content: '*,*::before,*::after{transition:none!important;animation:none!important} figure>figcaption{display:none!important}' });
  await page.waitForTimeout(700);

  const pageInfo = await page.evaluate(() => ({
    katex: document.querySelectorAll('.katex-error').length,
    markers: (document.documentElement.innerHTML.match(/<!--FIG:[\w-]+-->/g) || []).length,
    badImg: [...document.images].filter(i => i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src')),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    emptyReadouts: [...document.querySelectorAll('[id$="-read"]')].filter(e => !e.textContent.trim()).map(e => e.id),
  }));

  // figures that contain drawings (svg/canvas/img), with their tab / stepper states
  const figs = await page.evaluate((ONLY) => {
    const out = [];
    document.querySelectorAll('figure').forEach((f, i) => {
      if (!f.querySelector('svg, canvas, img')) return;
      if (!f.id) f.id = 'figcheck-' + i;
      const name = f.dataset.name || '';
      if (ONLY.length && !ONLY.includes(f.id) && !ONLY.includes(name)) return;
      const tabs = f.querySelectorAll('.g-tablist button').length;
      // steppers that drive an svg inside this figure (they sit right after it or inside it)
      const steppers = [...document.querySelectorAll('.g-stepper')].filter(s => s.dataset.target && f.querySelector('#' + CSS.escape(s.dataset.target)));
      const steps = steppers.length ? steppers[0].querySelectorAll(':scope > .g-step').length : 0;
      out.push({ id: f.id, name, tabs, steps, stepperIdx: steppers.length ? [...document.querySelectorAll('.g-stepper')].indexOf(steppers[0]) : -1 });
    });
    return out;
  }, ONLY);

  const check = (fid) => page.evaluate((fid) => {
    const f = document.getElementById(fid);
    const vis = el => {
      for (let n = el; n && n !== f; n = n.parentElement) {
        const cs = getComputedStyle(n);
        if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false;
      }
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    };
    const issues = [];
    let minFont = 99;
    f.querySelectorAll('svg').forEach(svg => {
      if (!vis(svg)) return;
      const sr = svg.getBoundingClientRect();
      const ts = [...svg.querySelectorAll('text')].filter(t => t.textContent.trim() && vis(t))
        .map(t => ({ t: t.textContent.trim().slice(0, 40), r: t.getBoundingClientRect() }));
      ts.forEach(a => { minFont = Math.min(minFont, a.r.height); });
      for (const a of ts) {
        const out = Math.max(sr.left - a.r.left, a.r.right - sr.right, sr.top - a.r.top, a.r.bottom - sr.bottom);
        if (out > 1.5) issues.push(`clipped "${a.t}" (${out.toFixed(0)} px outside)`);
      }
      for (let i = 0; i < ts.length; i++) for (let j = i + 1; j < ts.length; j++) {
        const a = ts[i].r, b = ts[j].r;
        const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (w <= 0 || h <= 0) continue;
        const frac = (w * h) / Math.min(a.width * a.height, b.width * b.height);
        if (frac > 0.15 && h > 2) issues.push(`overlap "${ts[i].t}" / "${ts[j].t}"`);
      }
    });
    return { issues: [...new Set(issues)].slice(0, 8), minFont: minFont === 99 ? null : +minFont.toFixed(1) };
  }, fid);

  const shots = [], report = [];
  for (const fg of figs) {
    const states = [{ label: '', act: null }];
    if (fg.tabs > 1) for (let t = 1; t < fg.tabs; t++) states.push({ label: `tab ${t + 1}`, act: { tab: t } });
    if (fg.steps > 1) for (let s = 1; s < fg.steps; s++) states.push({ label: `step ${s + 1}`, act: { step: s } });
    const figIssues = [];
    let minFont = null;
    for (const st of states) {
      if (st.act) await page.evaluate(({ fid, act, si }) => {
        const f = document.getElementById(fid);
        if (act.tab !== undefined) f.querySelectorAll('.g-tablist button')[act.tab].click();
        if (act.step !== undefined) document.querySelectorAll('.g-stepper')[si].querySelectorAll('.g-step-dots button')[act.step].click();
      }, { fid: fg.id, act: st.act, si: fg.stepperIdx });
      if (st.act) await page.waitForTimeout(60);
      const r = await check(fg.id);
      if (r.minFont !== null) minFont = minFont === null ? r.minFont : Math.min(minFont, r.minFont);
      r.issues.forEach(x => figIssues.push((st.label ? st.label + ': ' : '') + x));
      const el = await page.$('#' + fg.id);
      const png = path.join(OUT, `${fg.name || fg.id}${st.label ? '-' + st.label.replace(' ', '') : ''}.png`);
      await el.scrollIntoViewIfNeeded();
      await el.screenshot({ path: png });
      shots.push({ png, title: `${fg.name || fg.id}${st.label ? ' · ' + st.label : ''}`, flagged: r.issues.length > 0 });
    }
    // reset tabs / stepper to the first state
    await page.evaluate(({ fid, si }) => {
      const f = document.getElementById(fid);
      const b = f.querySelector('.g-tablist button'); if (b) b.click();
      if (si >= 0) { const d = document.querySelectorAll('.g-stepper')[si].querySelector('.g-step-dots button'); if (d) d.click(); }
    }, { fid: fg.id, si: fg.stepperIdx });
    const tag = `${fg.name || fg.id}${states.length > 1 ? ` (${states.length} states)` : ''}`;
    report.push(figIssues.length ? `FLAG ${tag}: ${figIssues.join('; ')}` : `ok   ${tag}  min text ${minFont ?? '-'} px`);
  }

  // contact sheets: 2 columns of 760 px, each sheet at most 1560 px tall
  const sheets = [];
  {
    const COL = 760, MAXH = 1560;
    let cur = [], hcol = [0, 0];
    const flush = () => { if (cur.length) sheets.push(cur); cur = []; hcol = [0, 0]; };
    for (const s of shots) {
      const dim = await page.evaluate(src => new Promise(res => { const i = new Image(); i.onload = () => res([i.naturalWidth, i.naturalHeight]); i.src = src; }), 'file://' + s.png);
      const h = Math.round(dim[1] * Math.min(1, COL / dim[0])) + 22;
      let c = hcol[0] <= hcol[1] ? 0 : 1;
      if (hcol[c] + h > MAXH) { if (hcol[1 - c] + h <= MAXH) c = 1 - c; else { flush(); c = 0; } }
      cur.push({ ...s, col: c }); hcol[c] += h;
    }
    flush();
    for (let i = 0; i < sheets.length; i++) {
      const colHtml = c => sheets[i].filter(s => s.col === c).map(s =>
        `<div style="margin:0 0 6px"><div style="font:12px sans-serif;color:${s.flagged ? '#c4473a' : '#333'}">${s.flagged ? 'FLAG ' : ''}${s.title}</div>` +
        `<img src="file://${s.png}" style="max-width:760px;display:block"></div>`).join('');
      const html = `<html><body style="margin:4px;background:#fff;display:flex;gap:8px;align-items:flex-start">` +
        `<div style="width:760px">${colHtml(0)}</div><div style="width:760px">${colHtml(1)}</div></body></html>`;
      const hp = path.join(OUT, `sheet-${i + 1}.html`);
      fs.writeFileSync(hp, html);
      const sp = await browser.newPage({ viewport: { width: 1540, height: 400 }, deviceScaleFactor: 1 });
      await sp.goto('file://' + hp);
      await sp.waitForTimeout(150);
      await sp.screenshot({ path: path.join(OUT, `sheet-${i + 1}.png`), fullPage: true });
      await sp.close();
      fs.unlinkSync(hp);
    }
  }
  await browser.close();

  const flagged = report.filter(r => r.startsWith('FLAG')).length;
  console.log(`${slug}${FIGS_MODE ? ' (figs.py)' : ''}${MOBILE ? ' (mobile)' : ''}: ${figs.length} figures, ${shots.length} states, ${flagged} flagged`);
  report.forEach(r => console.log('  ' + r));
  if (!FIGS_MODE) {
    console.log(`page: JS errors ${errs.length}${errs.length ? ' -> ' + errs.slice(0, 3).join(' | ') : ''}; KaTeX errors ${pageInfo.katex}; ` +
      `FIG markers left ${pageInfo.markers}; broken images ${pageInfo.badImg.length}; horizontal overflow ${pageInfo.overflow > 1 ? pageInfo.overflow + ' px' : 'none'}` +
      (pageInfo.emptyReadouts.length ? `; empty readouts ${pageInfo.emptyReadouts.join(',')}` : ''));
  }
  console.log(`sheets: ${sheets.map((_, i) => path.join(OUT, `sheet-${i + 1}.png`)).join(' ')}`);
})();
