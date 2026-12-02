// Screenshots of the live viewer (or a replay file) at given seconds after load.
//   node demo/shoot.js URL OUTDIR 3,8,14 [width] [height] [dark]
const { chromium } = require('playwright');
(async () => {
  const [url, out, times, w = '1440', h = '1000', dark] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: +w, height: +h }, colorScheme: dark ? 'dark' : 'light' });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  const t0 = Date.now();
  for (const t of times.split(',').map(Number)) {
    const wait = t * 1000 - (Date.now() - t0);
    if (wait > 0) await page.waitForTimeout(wait);
    await page.screenshot({ path: `${out}/shot-${String(t).padStart(3, '0')}${dark ? '-dark' : ''}.png`, fullPage: true });
  }
  console.log(JSON.stringify({ errors }));
  await browser.close();
})();
