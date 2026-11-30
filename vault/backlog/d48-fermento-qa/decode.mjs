// Decode cost of the hero pizza, AVIF vs WebP, at CPU 1x and 4x: median of 5 decode() calls on fresh Image objects.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const base = process.argv[2];
const browser = await chromium.launch({ executablePath: exe });
for (const cpu of [1, 4]) {
  const page = await browser.newPage();
  const cdp = await page.context().newCDPSession(page);
  await page.goto(base + 'favicon.svg');
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: cpu });
  for (const f of ['pizza-margherita.webp', 'pizza-margherita.avif']) {
    const ms = await page.evaluate(async (u) => {
      await fetch(u); // warm the HTTP cache so only decoding is timed
      const t = [];
      for (let i = 0; i < 5; i++) {
        const img = new Image(); img.src = u + '?n=' + i;
        await fetch(img.src);
        const t0 = performance.now(); await img.decode(); t.push(performance.now() - t0);
      }
      return t.sort((a, b) => a - b)[2];
    }, base + 'img/' + f);
    console.log(`cpu ${cpu}x  ${f}  decode ${Math.round(ms)} ms`);
  }
  await page.close();
}
await browser.close();
