// Load timing of the page as a visitor feels it: LCP and the moment the opening releases the scroll (body loses
// .is-loading), plus bytes transferred until then. Profiles: phone (Fast 4G ~9 Mbps/150 ms RTT, CPU x4) and
// desktop (~40 Mbps). Cold cache, 3 runs each, median reported.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const url = process.argv[2];
const args = process.env.PIN ? [`--host-resolver-rules=MAP ${process.env.PIN}`] : [];
const browser = await chromium.launch({ executablePath: exe, args });
const profiles = {
  phone: { vp: { width: 390, height: 844 }, mobile: true, net: { latency: 150, downloadThroughput: 9e6 / 8, uploadThroughput: 1.5e6 / 8 }, cpu: 4 },
  desktop: { vp: { width: 1456, height: 840 }, mobile: false, net: { latency: 30, downloadThroughput: 40e6 / 8, uploadThroughput: 10e6 / 8 }, cpu: 1 },
};
const med = (a) => a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)];
for (const [name, p] of Object.entries(profiles)) {
  const runs = [];
  for (let i = 0; i < 3; i++) {
    const ctx = await browser.newContext({ viewport: p.vp, isMobile: p.mobile, hasTouch: p.mobile });
    const page = await ctx.newPage();
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    await cdp.send('Network.emulateNetworkConditions', { offline: false, ...p.net });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: p.cpu });
    let bytes = 0, released = false, bytesAtRelease = 0;
    cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
    await page.addInitScript(() => {
      window.__lcp = 0;
      new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__lcp = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
    });
    const t0 = Date.now();
    await page.goto(url, { waitUntil: 'commit' });
    await page.waitForFunction(() => !document.body.classList.contains('is-loading'), null, { timeout: 90000, polling: 50 });
    const releaseMs = Date.now() - t0;
    bytesAtRelease = bytes;
    await page.waitForLoadState('networkidle').catch(() => {});
    const lcp = await page.evaluate(() => Math.round(window.__lcp));
    runs.push({ releaseMs, lcp, kbAtRelease: Math.round(bytesAtRelease / 1024), kbTotal: Math.round(bytes / 1024) });
    await ctx.close();
  }
  console.log(name, JSON.stringify({ median: { releaseMs: med(runs.map((r) => r.releaseMs)), lcp: med(runs.map((r) => r.lcp)), kbAtRelease: med(runs.map((r) => r.kbAtRelease)), kbTotal: med(runs.map((r) => r.kbTotal)) }, runs }));
}
await browser.close();
