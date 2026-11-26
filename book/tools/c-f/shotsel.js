// usage: node shotsel.js file.html outprefix sel1 sel2 ...   (screenshots each matched element)
const { chromium } = require('playwright');
(async () => {
  const [file, pre, ...sels] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1100, height: 1300 } });
  await p.goto('file://' + require('path').resolve(file)); await p.waitForTimeout(400);
  let i = 0;
  for (const s of sels) {
    const el = await p.$(s); if (!el) { console.log('missing', s); continue; }
    await el.screenshot({ path: `${pre}-${i++}.png` });
  }
  await b.close();
})();
