import { chromium } from 'playwright';

const BASE = process.env.BASE || 'http://localhost:8765';
const VIEWS = ['overview', 'companies', 'notifications', 'billing', 'create', 'catalog', 'detail', 'appearance', 'audit'];

const errors = [];
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

page.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('requestfailed', r => { if (!r.url().includes('favicon')) errors.push(`requestfailed: ${r.url()} ${r.failure()?.errorText}`); });

await page.goto(`${BASE}/madre/app.html?demo=1`, { waitUntil: 'networkidle' });
await page.waitForTimeout(2500);

const loginVisible = await page.locator('#login, .login-page').first().isVisible().catch(() => false);
console.log('login visible al cargar:', loginVisible);

const results = [];
for (const v of VIEWS) {
  const btn = page.locator(`[data-view="${v}"]`).first();
  const count = await btn.count();
  if (count === 0) { results.push({ view: v, estado: 'SIN BOTÓN' }); continue; }
  await btn.click();
  await page.waitForTimeout(900);
  const section = page.locator(`#view-${v}`).first();
  const visible = await section.isVisible().catch(() => false);
  const text = (await section.innerText().catch(() => '')).replace(/\s+/g, ' ').trim();
  results.push({ view: v, estado: visible ? 'visible' : 'NO VISIBLE', chars: text.length, sample: text.slice(0, 90) });
}

console.log('\n=== VISTAS madre (demo) ===');
for (const r of results) console.log(JSON.stringify(r));

console.log('\n=== ERRORES JS/RED ===');
console.log(errors.length ? errors.slice(0, 20).join('\n') : 'ninguno');

await browser.close();