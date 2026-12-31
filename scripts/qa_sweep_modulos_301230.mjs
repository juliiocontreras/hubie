import { chromium } from 'playwright';

const BASE = 'http://localhost:8787/app/?demo=1';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(2500);
const tools = await page.evaluate(() =>
  [...document.querySelectorAll('#tools-nav .nav-item[data-tool]')].map(e => ({ id: e.dataset.tool, label: e.textContent.trim().slice(0, 50) }))
);
console.log('tools:', tools.length);

const results = [];
for (const t of tools) {
  const errors = [];
  const p = await ctx.newPage();
  p.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
  p.on('pageerror', e => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
  let status = 0;
  try {
    const resp = await p.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 15000 });
    status = resp.status();
  } catch (e) { errors.push('GOTO: ' + e.message.slice(0, 200)); }
  await p.waitForTimeout(2200);
  const clicked = await p.evaluate(id => {
    document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; });
    const el = document.querySelector(`#tools-nav .nav-item[data-tool="${id}"]`);
    if (!el) return { ok: false, reason: 'sin elemento' };
    el.click();
    return { ok: true };
  }, t.id).catch(e => ({ ok: false, reason: 'EVAL: ' + e.message.slice(0, 200) }));
  await p.waitForTimeout(1600);
  const state = await p.evaluate(() => ({
    moduleHidden: document.getElementById('module')?.hidden !== false,
    h2s: [...document.querySelectorAll('#module h2')].map(h => h.textContent.trim()).filter(Boolean).slice(0, 3),
    text: (document.getElementById('module')?.innerText || '').trim().slice(0, 160),
    count: document.getElementById('record-count')?.textContent?.trim() || '',
  })).catch(e => ({ evalError: e.message.slice(0, 200) }));
  results.push({ id: t.id, label: t.label, status, clicked, errors: errors.slice(0, 2), ...state });
  await p.close();
  console.log('done', t.id, JSON.stringify({ moduleHidden: state.moduleHidden, h2s: state.h2s, text: state.text.slice(0, 60) }));
}
await browser.close();
const bad = results.filter(r => !(r.status === 200 && r.clicked?.ok && r.moduleHidden === false));
console.log('RESUMEN', JSON.stringify({ total: results.length, ok: results.length - bad.length, bad: bad.map(b => ({ id: b.id, label: b.label, status: b.status, clicked: b.clicked, moduleHidden: b.moduleHidden, h2s: b.h2s, text: b.text, errors: b.errors })) }, null, 2));