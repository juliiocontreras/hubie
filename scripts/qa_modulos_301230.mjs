import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
const resp = await page.goto('http://localhost:8787/app/?demo=1', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(3000);

const labels = await page.evaluate(() =>
  [...document.querySelectorAll('#tools-nav .nav-item[data-tool]')].map(e => ({ id: e.dataset.tool, label: e.textContent.trim().slice(0, 40), visible: !e.offsetParent }))
);
console.log('nav count', labels.length, 'first', labels.slice(0, 12));

for (const target of ['C001', 'C002', 'C003', 'C004', 'T001', 'T002']) {
  const el = page.locator(`#tools-nav .nav-item[data-tool="${target}"]`).first();
  if (!(await el.count())) { console.log(target, 'NO EXISTE'); continue; }
  const t0 = Date.now();
  await el.click().catch(e => console.log(target, 'click err', e.message));
  await page.waitForTimeout(1200);
  const state = await page.evaluate(() => ({
    moduleHidden: document.getElementById('module')?.hidden !== false,
    h2: (document.querySelector('#module h2')?.textContent || '').trim().slice(0, 100),
    msg: (document.getElementById('module-message')?.textContent || '').trim().slice(0, 200),
    rows: document.querySelectorAll('#record-list .record-row, #record-list tr, #record-list li').length,
    count: document.getElementById('record-count')?.textContent?.trim(),
    active: document.querySelector('#tools-nav .nav-item.active')?.dataset.tool || document.querySelector('#tools-nav .nav-item[aria-current="page"]')?.dataset.tool || null,
  }));
  console.log(target, Date.now() - t0 + 'ms', JSON.stringify(state));
}
console.log('errors', errors.slice(0, 10));
await browser.close();