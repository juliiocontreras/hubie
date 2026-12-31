import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
await page.goto('http://localhost:8787/app/?demo=1', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(3000);

// expandir grupos y clickear Clientes
await page.evaluate(() => {
  document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; });
});
await page.waitForTimeout(300);
const el = page.locator('#tools-nav .nav-item[data-tool="C001"]').first();
console.log('C001 count', await el.count(), 'visible', await el.isVisible().catch(() => false));
if (await el.isVisible().catch(() => false)) {
  await el.click();
  await page.waitForTimeout(1500);
  const state = await page.evaluate(() => ({
    h2s: [...document.querySelectorAll('#module h2')].map(h => h.textContent.trim()).slice(0, 20),
    tabs: [...document.querySelectorAll('#module [role="tab"], #module .tab, #module .tabs button')].map(e => e.textContent.trim()).slice(0, 20),
    rows: document.querySelectorAll('#record-list .record-row, #record-list tr, #record-list li').length,
    html: (document.getElementById('module')?.innerHTML || '').slice(0, 1500),
  }));
  console.log(JSON.stringify(state, null, 2));
}
console.log('errors', errors.slice(0, 10));
await browser.close();