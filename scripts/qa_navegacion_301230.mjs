import { chromium } from 'playwright';

const APP = 'http://localhost:8787/app/?demo=1';
const MADRE = 'http://localhost:8787/madre/app.html?demo=1';

const browser = await chromium.launch({ headless: true });

async function checkApp() {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  await page.goto(APP, { waitUntil: 'domcontentloaded', timeout: 20000 });
  await page.waitForTimeout(2500);
  const initial = await page.evaluate(() => ({
    title: document.title,
    nav: document.querySelectorAll('#tools-nav .nav-item').length,
    h2: document.querySelectorAll('h2').length,
  }));
  await page.evaluate(() => {
    document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; });
  });
  await page.waitForTimeout(300);
  const clicked = [];
  const tools = await page.$$('#tools-nav .nav-item[data-tool]');
  for (const el of tools) {
    const id = await el.getAttribute('data-tool');
    const label = (await el.textContent()).trim().slice(0, 60);
    const t0 = Date.now();
    await el.click().catch(() => {});
    await page.waitForTimeout(350);
    const state = await page.evaluate(() => ({
      moduleHidden: document.getElementById('module')?.hidden !== false,
      rows: document.querySelectorAll('#record-list .record-row, #record-list tr, #record-list li').length,
      message: (document.getElementById('module-message')?.textContent || '').trim().slice(0, 120),
      h2: (document.querySelector('#module h2')?.textContent || '').trim().slice(0, 80),
    })).catch(e => ({ evalError: e.message }));
    clicked.push({ id, label, ms: Date.now() - t0, ...state });
    console.log('OK', id, JSON.stringify(state));
  }
  await ctx.close();
  return { initial, clicked, errors: errors.slice(0, 15) };
}

async function checkMadre() {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  await page.goto(MADRE, { waitUntil: 'domcontentloaded', timeout: 20000 });
  await page.waitForTimeout(2500);
  const initial = await page.evaluate(() => ({
    title: document.title,
    nav: [...document.querySelectorAll('[data-view]')].filter(e => e.tagName === 'BUTTON').map(e => e.dataset.view),
    body: (document.body.innerText || '').slice(0, 300),
  }));
  const clicked = [];
  for (const v of ['overview', 'companies', 'catalog', 'billing', 'audit', 'notifications', 'appearance', 'create', 'detail']) {
    const btn = page.locator(`[data-view="${v}"]`).first();
    if (!(await btn.count())) { clicked.push({ view: v, exists: false }); continue; }
    await btn.click().catch(() => {});
    await page.waitForTimeout(600);
    const state = await page.evaluate(v => {
      const visible = [...document.querySelectorAll('section')].filter(s => !s.hidden);
      return {
        visibleIds: visible.map(s => s.id || s.className).slice(0, 6),
        h2: visible.map(s => (s.querySelector('h2')?.textContent || '').trim().slice(0, 80)).slice(0, 3),
      };
    }, v).catch(e => ({ evalError: e.message }));
    clicked.push({ view: v, ...state });
  }
  await ctx.close();
  return { initial, clicked, errors: errors.slice(0, 15) };
}

const app = await checkApp();
const madre = await checkMadre();
await browser.close();
console.log(JSON.stringify({ app, madre }, null, 2));