// After a full scroll through the film: which margherita files did the page request? Expect the AVIF only.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const browser = await chromium.launch({ executablePath: exe });
const page = await browser.newPage({ viewport: { width: 1456, height: 840 } });
const seen = [];
page.on('request', (r) => { if (/margherita|engraving/.test(r.url())) seen.push(r.url().split('/').pop()); });
await page.goto(process.argv[2], { waitUntil: 'networkidle' });
await page.waitForTimeout(3500);
for (let i = 0; i < 60; i++) { await page.mouse.wheel(0, 400); await page.waitForTimeout(80); }
await page.waitForTimeout(2000);
console.log(JSON.stringify(seen));
await browser.close();
