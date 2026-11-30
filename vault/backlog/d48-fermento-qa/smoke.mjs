// Deploy smoke (HR-2/HR-8): against a given base URL, every language page loads with no JS errors, the scroll film
// reaches the order card, and every outbound link on the page (order/reserve/menu rows, reserve link, maps, Instagram)
// answers. Exit 1 on any failure.
import { chromium } from 'playwright-core';
const exe = 'C:/Users/User/AppData/Local/ms-playwright/chromium-1255/chrome-win64/chrome.exe';
const base = process.argv[2].replace(/\/$/, '');
// optional host pin (local DNS cache still negative right after a new record): PIN="host ip"
const args = process.env.PIN ? [`--host-resolver-rules=MAP ${process.env.PIN}`] : [];
const browser = await chromium.launch({ executablePath: exe, args });
let fail = 0;
const out = [];
const external = new Set();
for (const path of ['/', '/en/', '/it/']) {
  const page = await browser.newPage({ viewport: { width: 1456, height: 840 } });
  const errs = [];
  page.on('pageerror', (e) => errs.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  const res = await page.goto(base + path, { waitUntil: 'networkidle', timeout: 45000 });
  await page.waitForTimeout(4000);
  for (let i = 0; i < 40; i++) { await page.mouse.wheel(0, 400); await page.waitForTimeout(90); }
  await page.waitForTimeout(2500);
  const st = await page.evaluate(() => ({
    lang: document.documentElement.lang, robots: document.querySelector('meta[name=robots]')?.content,
    word: document.querySelector('.word .sr-only')?.textContent,
    hrefs: [...document.querySelectorAll('a[href^="http"]')].map((a) => a.href),
  }));
  st.hrefs.forEach((h) => external.add(h));
  const ok = res.status() === 200 && errs.length === 0 && st.word === 'Regina Margherita';
  if (!ok) fail++;
  out.push({ path, status: res.status(), ...st, hrefs: st.hrefs.length, errs, ok });
  await page.close();
}
for (const h of external) {
  let status = 0;
  try { const r = await fetch(h, { redirect: 'follow' }); status = r.status; } catch (e) { status = String(e.message); }
  // Instagram and Google Maps refuse bots with 4xx/429 at times; they are external brand links, reported, not gated
  const gated = !/instagram\.com|google\.com\/maps/.test(h);
  const ok = status === 200 || !gated;
  if (!ok) fail++;
  out.push({ link: h, status, gated, ok });
}
const rp = await browser.newPage();
const robots = await rp.goto(base + '/robots.txt').then((r) => r.text()).catch(() => '');
await rp.close();
if (!robots.includes('Disallow: /')) { fail++; out.push({ robots: 'missing Disallow' }); }
console.log(JSON.stringify(out, null, 1));
console.log(fail ? `SMOKE FAIL (${fail})` : 'SMOKE PASS');
await browser.close();
process.exit(fail ? 1 : 0);
