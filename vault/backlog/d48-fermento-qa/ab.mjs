// Fair A/B: old build (A) vs new build (B), both served locally, same emulated network + CPU, runs interleaved
// A,B,A,B... so host noise hits both equally. Reports medians of: time until the opening releases the scroll,
// LCP, and KB transferred before the release.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const [, , A, B, N = '5'] = process.argv;
const browser = await chromium.launch({ executablePath: exe });
const profiles = {
  phone: { vp: { width: 390, height: 844 }, mobile: true, net: { latency: 150, downloadThroughput: 9e6 / 8, uploadThroughput: 1.5e6 / 8 }, cpu: 4 },
  desktop: { vp: { width: 1456, height: 840 }, mobile: false, net: { latency: 30, downloadThroughput: 40e6 / 8, uploadThroughput: 10e6 / 8 }, cpu: 1 },
};
const med = (a) => a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)];
async function run(url, p) {
  const ctx = await browser.newContext({ viewport: p.vp, isMobile: p.mobile, hasTouch: p.mobile });
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
  await cdp.send('Network.emulateNetworkConditions', { offline: false, ...p.net });
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: p.cpu });
  let bytes = 0;
  cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
  await page.addInitScript(() => {
    window.__lcp = 0;
    new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
  });
  const t0 = Date.now();
  await page.goto(url, { waitUntil: 'commit' });
  await page.waitForFunction(() => !document.body.classList.contains('is-loading'), null, { timeout: 90000, polling: 50 });
  const release = Date.now() - t0, kb = Math.round(bytes / 1024);
  const lcp = Math.round(await page.evaluate(() => window.__lcp));
  await ctx.close();
  return { release, lcp, kb };
}
for (const [name, p] of Object.entries(profiles)) {
  const res = { A: [], B: [] };
  for (let i = 0; i < +N; i++) { res.A.push(await run(A, p)); res.B.push(await run(B, p)); }
  const sum = (r) => ({ releaseMs: med(r.map((x) => x.release)), lcpMs: med(r.map((x) => x.lcp)), kbBeforeRelease: med(r.map((x) => x.kb)), releaseAll: r.map((x) => x.release) });
  console.log(name, 'OLD', JSON.stringify(sum(res.A)));
  console.log(name, 'NEW', JSON.stringify(sum(res.B)));
}
await browser.close();
