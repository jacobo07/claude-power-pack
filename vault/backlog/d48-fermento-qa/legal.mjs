// Render the restaurant's public site and list links whose text or URL looks legal (aviso, privacidad, cookies, términos).
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const browser = await chromium.launch({ executablePath: exe });
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
await page.goto('https://www.reginamargherita.es/', { waitUntil: 'networkidle', timeout: 45000 });
await page.waitForTimeout(3000);
const r = await page.evaluate(() => {
  const all = [...document.querySelectorAll('a[href]')].map((a) => ({ t: a.textContent.trim().replace(/\s+/g, ' ').slice(0, 60), h: a.href }));
  const legal = all.filter((l) => /aviso|legal|privac|cookie|t[ée]rmin|condici/i.test(l.t + ' ' + l.h));
  return { title: document.title, links: all.length, legal, sample: all.slice(-15), bodyLen: document.body.innerText.length };
});
console.log(JSON.stringify(r, null, 1));
await browser.close();
