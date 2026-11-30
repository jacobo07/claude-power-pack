// Frames of the opening at fixed times (cached load), to eyeball that the shortened intro still lands: counter, letters settle, pizza in.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const [, , url, outDir, vw = '1456', vh = '840'] = process.argv;
const browser = await chromium.launch({ executablePath: exe });
const page = await browser.newPage({ viewport: { width: +vw, height: +vh } });
await page.goto(url, { waitUntil: 'networkidle' });
await page.reload({ waitUntil: 'commit' });
const t0 = Date.now();
for (const ms of [400, 900, 1400, 2000, 3000]) {
  await page.waitForTimeout(Math.max(0, ms - (Date.now() - t0)));
  await page.screenshot({ path: `${outDir}/open-${vw}-${ms}.png` });
}
console.log('loading class at end:', await page.evaluate(() => document.body.classList.contains('is-loading')));
await browser.close();
