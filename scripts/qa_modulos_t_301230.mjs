import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
await page.goto('http://localhost:8787/app/?demo=1', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(3000);
await page.evaluate(() => document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; }));
await page.waitForTimeout(300);

const info = await page.evaluate(() => {
  const items = [...document.querySelectorAll('#tools-nav .nav-item[data-tool]')];
  return items.map(e => ({ id: e.dataset.tool, label: e.textContent.trim().slice(0, 50) }));
});
console.log('nav', info.length);
console.log(info.filter(x => ['T004','T005','T006','T007','T008'].includes(x.id)));

for (const id of ['T005', 'T006', 'T007']) {
  const el = page.locator(`#tools-nav .nav-item[data-tool="${id}"]`).first();
  if (!(await el.count())) { console.log(id, 'no existe'); continue; }
  await el.click().catch(e => console.log(id, 'click err', e.message.slice(0, 100)));
  await page.waitForTimeout(2000);
  const state = await page.evaluate(() => ({
    moduleHidden: document.getElementById('module')?.hidden !== false,
    text: (document.getElementById('module')?.innerText || '').slice(0, 800),
    active: document.querySelector('#tools-nav .nav-item.active')?.dataset.tool || null,
  }));
  console.log('==', id, JSON.stringify(state, null, 2));
}
console.log('errors', errors.slice(0, 10));
await browser.close();