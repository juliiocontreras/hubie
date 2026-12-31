import { chromium } from 'playwright';

const BASE = process.env.BASE || 'http://localhost:8765';
const errors = [];
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

page.on('console', m => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
page.on('pageerror', e => errors.push(`pageerror: ${e.message}`));
page.on('requestfailed', r => { if (!r.url().includes('favicon')) errors.push(`requestfailed: ${r.url()} ${r.failure()?.errorText}`); });

await page.goto(`${BASE}/app/?demo=1`, { waitUntil: 'networkidle' });
await page.waitForTimeout(3500);

const state = await page.evaluate(() => {
  const txt = sel => (document.querySelector(sel)?.innerText || '').replace(/\s+/g, ' ').trim();
  return {
    title: document.title,
    loginVisible: !!document.querySelector('.login-page:not([hidden])'),
    consoleVisible: !!document.querySelector('#console:not([hidden])'),
    suiteName: txt('#suite-name'),
    heading: txt('#page-heading'),
    tools: document.querySelectorAll('#module-cards .module-card, #module-cards [data-tool-id]').length,
    moduleCards: document.querySelectorAll('#module-cards *').length,
    kpis: txt('#home-kpis').slice(0, 200),
    quickActions: txt('#home-quick-actions').slice(0, 200),
    navItems: document.querySelectorAll('.nav-item').length,
    toolsNav: document.querySelectorAll('#tools-nav .nav-item').length,
  };
});

console.log('=== ESTADO /app/?demo=1 ===');
console.log(JSON.stringify(state, null, 1));

// click en las primeras tarjetas de módulos y verificar cambio de vista
const cards = page.locator('#module-cards button, #module-cards .module-card, #module-cards [role="button"]');
const n = await cards.count();
console.log('\ntarjetas de módulos clicables:', n);

let clicked = 0;
for (let i = 0; i < Math.min(n, 6); i++) {
  const c = cards.nth(i);
  if (!(await c.isVisible().catch(() => false))) continue;
  await c.click().catch(() => {});
  await page.waitForTimeout(700);
  const heading = await page.locator('#page-heading').innerText().catch(() => '');
  console.log(`  click ${i + 1}: heading="${heading.slice(0, 70)}"`);
  clicked++;
}

console.log('\n=== ERRORES JS/RED ===');
console.log(errors.length ? errors.slice(0, 20).join('\n') : 'ninguno');

await browser.close();