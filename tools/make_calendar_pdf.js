const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { pathToFileURL } = require('url');
const root = path.resolve(__dirname, '..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'data.json'), 'utf8'));
const start = new Date(data.updatedAt);
// The publication date is in Japan time, including when the script runs elsewhere.
const parts = new Intl.DateTimeFormat('en-US', {timeZone: 'Asia/Tokyo', year:'numeric', month:'numeric'}).formatToParts(start);
const year = Number(parts.find(p => p.type === 'year').value);
const month = Number(parts.find(p => p.type === 'month').value);
(async () => {
  let browser;
  try {
    browser = await chromium.launch({headless:true, args:['--single-process', '--no-zygote']});
    const page = await browser.newPage();
    for (let i = 0; i < 6; i++) {
      const d = new Date(Date.UTC(year, month - 1 + i, 1));
      const key = `${d.getUTCFullYear()}-${String(d.getUTCMonth()+1).padStart(2,'0')}`;
      await page.goto(pathToFileURL(path.join(root, 'calendar', key + '.html')).href, {waitUntil:'networkidle'});
      await page.pdf({path:path.join(root, 'calendar', key + '.pdf'), format:'A4', landscape:true, printBackground:true});
      console.log(`${key}.pdf を作成しました`);
    }
  } finally { if (browser) await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
