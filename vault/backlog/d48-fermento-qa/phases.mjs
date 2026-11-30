// Opening phases on desktop (cache off, emulated 40 Mbps): when the counter first moves, when it reaches 48, when the
// scroll is released, plus the frame rate the page actually ran at. Median of N runs per URL, interleaved.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const [, , A, B, N = '5'] = process.argv;
const browser = await chromium.launch({ executablePath: exe });
async function run(url) {
  const ctx = await browser.newContext({ viewport: { width: 1456, height: 840 } });
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 30, downloadThroughput: 40e6 / 8, uploadThroughput: 10e6 / 8 });
  await page.addInitScript(() => {
    const m = (window.__ph = { first: 0, full: 0, frames: 0 });
    const tick = () => {
      m.frames++;
      const t = document.querySelector('.loader__num')?.textContent;
      if (t && t !== '0' && !m.first) m.first = performance.now();
      if (t === '48' && !m.full) m.full = performance.now();
      if (document.body && !document.body.classList.contains('is-loading') && m.full) { m.release = performance.now(); return; }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
  await page.goto(url, { waitUntil: 'commit' });
  await page.waitForFunction(() => window.__ph?.release, null, { timeout: 60000, polling: 50 });
  const r = await page.evaluate(() => window.__ph);
  await ctx.close();
  return { first: Math.round(r.first), full: Math.round(r.full), release: Math.round(r.release), fps: Math.round(r.frames / (r.release / 1000)) };
}
const med = (a, k) => a.map((x) => x[k]).sort((x, y) => x - y)[Math.floor(a.length / 2)];
const res = { A: [], B: [] };
for (let i = 0; i < +N; i++) { res.A.push(await run(A)); res.B.push(await run(B)); }
for (const k of ['A', 'B']) console.log(k, ['first', 'full', 'release', 'fps'].map((x) => `${x} ${med(res[k], x)}`).join(' · '));
await browser.close();
