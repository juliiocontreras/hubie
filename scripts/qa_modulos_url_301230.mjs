import { chromium } from 'playwright';

const BASE = 'http://localhost:8787/app/?demo=1';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();

await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(2500);
await page.evaluate(() => document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; }));
await page.waitForTimeout(300);
const tools = await page.evaluate(() => [...document.querySelectorAll('#tools-nav .nav-item[data-tool]')].map(e => ({ id: e.dataset.tool, label: e.textContent.trim().slice(0, 60) })));
console.log('tools en demo:', tools.length);

const results = [];
for (const t of tools) {
  const errors = [];
  const p = await ctx.newPage();
  p.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
  p.on('pageerror', e => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
  let status = 0;
  try {
    const resp = await p.goto(`${BASE}&tool=${t.id}`, { waitUntil: 'domcontentloaded', timeout: 15000 });
    status = resp.status();
  } catch (e) { errors.push('GOTO: ' + e.message.slice(0, 200)); }
  await p.waitForTimeout(1800);
  const state = await p.evaluate(() => ({
    moduleHidden: document.getElementById('module')?.hidden !== false,
    h2s: [...document.querySelectorAll('#module h2')].map(h => h.textContent.trim()).filter(Boolean).slice(0, 4),
    text: (document.getElementById('module')?.innerText || '').trim().slice(0, 200),
    count: document.getElementById('record-count')?.textContent?.trim() || '',
  })).catch(e => ({ evalError: e.message.slice(0, 200) }));
  results.push({ id: t.id, label: t.label, status, errors: errors.slice(0, 3), ...state });
  await p.close();
}
await browser.close();
const ok = results.filter(r => r.status === 200 && !r.moduleHidden && (r.h2s.length || r.text.length)).length;
console.log('RESULT json');
console.log(JSON.stringify({ total: results.length, ok, bad: results.filter(r => !(r.status === 200 && !r.moduleHidden && (r.h2s.length || r.text.length))), errors: results.filter(r => r.errors?.length) }, null, 2));