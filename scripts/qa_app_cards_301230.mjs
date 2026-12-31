import { chromium } from 'playwright';

const BASE = process.env.BASE || 'http://localhost:8765';
const errors = [];
const browser = await chromium.launch({ headless: true });

const probe = await browser.newPage({ viewport: { width: 1440, height: 900 } });
probe.setDefaultTimeout(8000);
await probe.goto(`${BASE}/app/?demo=1`, { waitUntil: 'networkidle' });
await probe.waitForTimeout(2000);
const labels = await probe.locator('#module-cards button').evaluateAll(els =>
  els.map(e => (e.innerText || '').replace(/\s+/g, ' ').trim().replace(/\s+(Core|premium|incluido).*$/, '').slice(0, 40))
);
const n = labels.length;
console.log('módulos:', n);
await probe.close();

const rows = [];
for (let i = 0; i < n; i++) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(8000);
  page.on('pageerror', e => errors.push(`${i + 1}: ${e.message}`));
  try {
    await page.goto(`${BASE}/app/?demo=1`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(1500);
    await page.locator('#module-cards button').nth(i).click({ force: true, timeout: 5000 });
    await page.waitForTimeout(700);
    const heading = ((await page.locator('#page-heading').innerText().catch(() => '')) || '').replace(/\s+/g, ' ').trim().slice(0, 45);
    const moduleVisible = (await page.locator('#module:not([hidden])').isVisible().catch(() => false)) || (await page.locator('#notifications-view:not([hidden])').isVisible().catch(() => false));
    const contentLen = await page.evaluate(() => {
      const el = document.querySelector('#module:not([hidden])') || document.querySelector('#notifications-view:not([hidden])');
      return ((el?.innerText || '') || '').replace(/\s+/g, ' ').trim().length;
    });
    rows.push({ i: i + 1, label: labels[i], heading, moduleVisible, contentLen });
    console.log(`${String(i + 1).padStart(2)}/${n} | ${labels[i].padEnd(28)} -> ${(heading || '(sin heading)').padEnd(34)} | modulo=${moduleVisible} | chars=${contentLen}`);
  } catch (e) {
    rows.push({ i: i + 1, label: labels[i], error: String(e).slice(0, 100) });
    console.log(`${String(i + 1).padStart(2)}/${n} ERROR | ${labels[i]} | ${String(e).slice(0, 90)}`);
  } finally {
    await page.close();
  }
}

const bad = rows.filter(r => !r.heading || !r.moduleVisible || r.contentLen < 10 || r.error);
console.log(`\nfallos/render vacío: ${bad.length}/${rows.length}`);
for (const b of bad) console.log('  -', JSON.stringify(b));
console.log('ERRORES JS/RED:', errors.length ? errors.slice(0, 20).join(' | ') : 'ninguno');

await browser.close();