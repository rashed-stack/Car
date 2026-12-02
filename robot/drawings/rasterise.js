// Rasterise sheet SVGs to PNG and print the PDF with headless Chromium (Playwright).
// usage: node rasterise.js <svg dir> <png dir> <pdf path> <width px> [sheet keys...]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [svgDir, pngDir, pdfPath, wpx, ...only] = process.argv.slice(2);
  const files = fs.readdirSync(svgDir).filter(f => f.endsWith('.svg')).sort()
    .filter(f => only.length === 0 || only.some(k => f.startsWith('sheet-' + k + '-') || f.startsWith('sheet-' + k + '.')));
  const browser = await chromium.launch();
  const W = parseInt(wpx || '3000'), H = Math.round(W * 297 / 420);
  const page = await browser.newPage({ viewport: { width: W, height: H } });
  fs.mkdirSync(pngDir, { recursive: true });
  for (const f of files) {
    const svg = fs.readFileSync(path.join(svgDir, f), 'utf8').replace(/^<\?xml[^>]*>\s*/, '')
      .replace('width="420mm" height="297mm"', `width="${W}" height="${H}"`);
    await page.setContent(`<html><body style="margin:0;background:#fff">${svg}</body></html>`);
    await page.screenshot({ path: path.join(pngDir, f.replace(/\.svg$/, '.png')), clip: { x: 0, y: 0, width: W, height: H } });
    console.log('png', f);
  }
  if (pdfPath && pdfPath !== '-' && only.length === 0) {
    const pages = files.map(f => '<div class="pg">' + fs.readFileSync(path.join(svgDir, f), 'utf8').replace(/^<\?xml[^>]*>\s*/, '') + '</div>').join('\n');
    await page.setContent(`<html><head><style>@page{size:420mm 297mm;margin:0}body{margin:0}.pg{width:420mm;height:297mm;page-break-after:always;overflow:hidden}.pg:last-child{page-break-after:auto}.pg svg{display:block}</style></head><body>${pages}</body></html>`);
    await page.pdf({ path: pdfPath, width: '420mm', height: '297mm', printBackground: true, preferCSSPageSize: true });
    console.log('pdf', pdfPath, files.length, 'pages');
  }
  await browser.close();
})();
