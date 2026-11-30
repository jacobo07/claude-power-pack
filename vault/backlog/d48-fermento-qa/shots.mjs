// Bounded QA run: screenshots at each scene mark + console errors + fast-scroll final state.
import { chromium } from 'playwright-core';
const [, , url, outDir, label, w, h, mobile] = process.argv;
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const browser = await chromium.launch({ executablePath: exe, args: ['--disable-gpu-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: +w, height: +h }, isMobile: mobile === '1', hasTouch: mobile === '1', deviceScaleFactor: 1 });
const page = await ctx.newPage();
const errs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errs.push(`${m.type()}: ${m.text()}`); });
page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
await page.waitForTimeout(800);
await page.screenshot({ path: `${outDir}/${label}-00-loader.jpg`, quality: 70 });
await page.waitForTimeout(3500);
await page.screenshot({ path: `${outDir}/${label}-01-hero.jpg`, quality: 70 });
const marks = [['02-cut', 1.4], ['03-margherita', 2.2], ['04-marinara', 2.95], ['05-hamegg', 5.2], ['06-oven', 7.5], ['07-dough', 9.2], ['08-box', 10.5], ['09-order', 11.8], ['10-footer', 13.5]];
for (const [name, s] of marks) {
  // scroll gently in steps so marks fire in order, as a person would
  const target = Math.round(s * +h);
  for (let i = 0; i < 12; i++) {
    const y = await page.evaluate(() => window.scrollY);
    if (Math.abs(y - target) < 10) break;
    await page.mouse.wheel(0, Math.max(-400, Math.min(400, target - y)));
    await page.waitForTimeout(140);
  }
  await page.waitForTimeout(2200);
  await page.screenshot({ path: `${outDir}/${label}-${name}.jpg`, quality: 70 });
}
// fast sweep back to top and down to the menu: no stray text
for (let i = 0; i < 20; i++) { await page.mouse.wheel(0, -1200); await page.waitForTimeout(80); }
await page.waitForTimeout(2500);
await page.screenshot({ path: `${outDir}/${label}-11-fast-back-top.jpg`, quality: 70 });
console.log(JSON.stringify({ label, errors: errs, scrollY: await page.evaluate(() => window.scrollY) }));
await browser.close();
