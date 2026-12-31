import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
await page.goto('http://localhost:8787/app/?demo=1', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; }));
await page.waitForTimeout(300);
await page.evaluate(() => document.querySelector('#tools-nav .nav-item[data-tool="C001"]')?.click());
await page.waitForTimeout(1800);

const info = await page.evaluate(() => {
  const form = document.querySelector('#module form');
  if (!form) return { hasForm: false };
  const inputs = [...form.querySelectorAll('input,select,textarea')].map(i => ({ name: i.name, id: i.id, type: i.type, required: i.required }));
  const btn = form.querySelector('button[type="submit"], input[type="submit"]');
  return { hasForm: true, inputs, submit: btn ? { text: btn.textContent.trim().slice(0, 80), type: btn.type } : null };
});
console.log('FORM', JSON.stringify(info, null, 2));

if (info.hasForm) {
  const name = 'QA Demo ' + Date.now();
  await page.evaluate(() => {
    const set = (el, v) => { el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); };
    const n = document.querySelector('#op-client-name') || document.querySelector('input[name="client-name"]');
    if (n) set(n, 'QA Demo ' + Date.now());
    const e = document.querySelector('#op-client-email') || document.querySelector('input[name="client-email"]');
    if (e) set(e, 'qa.demo@ejemplo.com');
    const p = document.querySelector('#op-client-phone') || document.querySelector('input[name="client-phone"]');
    if (p) set(p, '5512345678');
  });
  await page.waitForTimeout(400);
  const submitted = await page.evaluate(() => {
    const form = document.querySelector('#module form');
    if (!form) return false;
    const btn = form.querySelector('button[type="submit"], input[type="submit"]');
    if (btn) { btn.click(); return true; }
    form.requestSubmit();
    return true;
  });
  await page.waitForTimeout(2500);
  const after = await page.evaluate(() => ({
    count: document.getElementById('record-count')?.textContent?.trim() || '',
    text: (document.getElementById('module')?.innerText || '').slice(0, 500),
  }));
  console.log('SUBMIT', submitted, JSON.stringify(after));
}
console.log('ERRORS', JSON.stringify(errors.slice(0, 10)));
await browser.close();