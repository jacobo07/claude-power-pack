// First visit (cache off), phone profile: when each resource finishes vs when the opening releases the scroll.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const [, , url, prof = 'phone'] = process.argv;
const P = {
  phone: { vp: { width: 390, height: 844 }, mobile: true, net: { latency: 150, downloadThroughput: 9e6 / 8, uploadThroughput: 1.5e6 / 8 }, cpu: 4 },
  desktop: { vp: { width: 1456, height: 840 }, mobile: false, net: { latency: 30, downloadThroughput: 40e6 / 8, uploadThroughput: 10e6 / 8 }, cpu: 1 },
}[prof];
const browser = await chromium.launch({ executablePath: exe });
const ctx = await browser.newContext({ viewport: P.vp, isMobile: P.mobile, hasTouch: P.mobile, deviceScaleFactor: P.mobile ? 3 : 1 });
const page = await ctx.newPage();
const cdp = await ctx.newCDPSession(page);
await cdp.send('Network.enable');
await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
await cdp.send('Network.emulateNetworkConditions', { offline: false, ...P.net });
await cdp.send('Emulation.setCPUThrottlingRate', { rate: P.cpu });
await page.goto(url, { waitUntil: 'commit' });
await page.waitForFunction(() => !document.body.classList.contains('is-loading'), null, { timeout: 90000, polling: 50 });
const r = await page.evaluate(() => ({
  release: Math.round(performance.now()),
  html: Math.round(performance.getEntriesByType('navigation')[0].responseEnd),
  res: performance.getEntriesByType('resource').map((e) => ({ n: e.name.split('/').pop(), start: Math.round(e.startTime), end: Math.round(e.responseEnd), kb: Math.round(e.transferSize / 1024) })),
  hero: document.querySelector('.pz__whole').currentSrc.split('/').pop(),
}));
console.log(`html done ${r.html} ms · release ${r.release} ms · hero file ${r.hero}`);
r.res.filter((x) => x.end <= r.release).sort((a, b) => a.end - b.end).forEach((x) => console.log(`${String(x.start).padStart(5)} → ${String(x.end).padStart(5)} ms  ${String(x.kb).padStart(4)} KB  ${x.n}`));
await browser.close();
