// usage: node shot.js file.html outprefix [n] [width]
const { chromium } = require('playwright');
(async () => {
  const [file, pre, n = '6', w = '1100'] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: +w, height: 1300 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + require('path').resolve(file)); await p.waitForTimeout(500);
  const H = await p.evaluate(() => document.body.scrollHeight);
  for (let i = 0; i < +n; i++) { const y = Math.round(H * i / +n); await p.evaluate(y => window.scrollTo(0, y), y); await p.waitForTimeout(150); await p.screenshot({ path: `${pre}-${i}.png` }); }
  console.log('height', H, 'errors', errs.slice(0, 5));
  await b.close();
})();
