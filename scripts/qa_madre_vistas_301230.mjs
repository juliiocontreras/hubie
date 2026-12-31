import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
await page.goto('http://localhost:8787/madre/app.html?demo=1', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(3000);

const views = ['overview', 'companies', 'notifications', 'billing', 'create', 'catalog', 'audit', 'detail', 'appearance'];
const out = [];
for (const v of views) {
  const btn = page.locator(`nav button[data-view="${v}"]`).first();
  if (!(await btn.count())) { out.push({ view: v, exists: false }); continue; }
  await btn.click().catch(() => {});
  await page.waitForTimeout(600);
  const state = await page.evaluate(() => {
    const visible = [...document.querySelectorAll('section')].filter(s => !s.hidden);
    return {
      visibleIds: visible.map(s => s.id || s.className).slice(0, 4),
      h2: visible.map(s => (s.querySelector('h2')?.textContent || '').trim().slice(0, 90)).slice(0, 3),
      text: (document.body.innerText || '').trim().slice(0, 120),
    };
  });
  out.push({ view: v, ...state });
}
console.log(JSON.stringify({ out, errors: errors.slice(0, 10) }, null, 2));
await browser.close();