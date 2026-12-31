import { chromium } from 'playwright';

const urls = [
  'http://localhost:8787/madre/app.html',
  'http://localhost:8787/app/?demo=1',
];

const browser = await chromium.launch({ headless: true });
const results = [];
for (const url of urls) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, ignoreHTTPSErrors: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  const resp = await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 }).catch(e => ({ status: 0, failed: e.message }));
  await page.waitForTimeout(2500);
  const info = await page.evaluate(() => ({
    title: document.title,
    bodyText: (document.body.innerText || '').slice(0, 400),
    navItems: [...document.querySelectorAll('button.nav-item, a.nav-item')].map(e => e.dataset.view || e.textContent.trim().slice(0, 50)),
        h2s: [...document.querySelectorAll('h2')].map(h => h.textContent.trim()).slice(0, 40),
        demoBanner: !document.getElementById('demo-banner')?.hidden,
    hiddenSections: [...document.querySelectorAll('section')].filter(s => s.hidden).length,
    visibleSections: [...document.querySelectorAll('section')].filter(s => !s.hidden).length,
  })).catch(e => ({ evalError: e.message }));
  results.push({ url, status: resp.status || 0, title: info.title, errors: errors.slice(0, 10), info });
  await ctx.close();
}
await browser.close();
console.log(JSON.stringify(results, null, 2));