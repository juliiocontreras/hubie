// Flujos críticos de la PWA Madre en modo demo (sin login, sin datos reales).
// Uso: node scripts/qa_local_flows.mjs [baseUrl]
import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
page.on('pageerror', e => errors.push('pageerror: ' + e.message));
page.on('requestfailed', r => errors.push('requestfailed: ' + r.url() + ' ' + (r.failure()?.errorText || '')));

const results = {};
try {
  const resp = await page.goto(base + '/madre/app.html?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  results.status = resp?.status();
  await page.waitForTimeout(1200);

  // 1) Vista Crear: catálogo y herramientas cargados.
  await page.click('[data-view="create"]');
  await page.waitForTimeout(300);
  results.createView = await page.evaluate(() => ({
    visible: !document.querySelector('#view-create').hidden,
    suiteOptions: document.querySelectorAll('#create-suite option').length,
    toolInputs: document.querySelectorAll('#create-tools input[type=checkbox]').length,
  }));

  // 2) Validación nativa con formulario vacío.
  await page.click('#create-form button[type=submit]');
  await page.waitForTimeout(300);
  results.emptySubmit = await page.evaluate(() => ({
    nameInvalid: !document.querySelector('#create-name').validity.valid,
    slugInvalid: !document.querySelector('#create-slug').validity.valid,
    feedback: document.querySelector('#feedback').textContent,
  }));

  // 3) Crear empresa con datos ficticios.
  await page.fill('#create-name', 'Empresa Test PPA');
  await page.waitForTimeout(150);
  results.slug = await page.inputValue('#create-slug');
  const unchecked = '#create-tools input[type=checkbox]:not(:checked)';
  await page.locator('#create-tools details').evaluateAll(ds => ds.forEach(d => { d.open = true; }));
  await page.waitForTimeout(200);
  if (await page.locator(unchecked).count()) await page.check(unchecked);
  await page.click('#create-form button[type=submit]');
  await page.waitForTimeout(2500);
  results.afterCreate = await page.evaluate(() => ({
    heading: document.querySelector('#detail-heading')?.textContent,
    feedback: document.querySelector('#feedback')?.textContent,
    companies: document.querySelector('#stat-companies')?.textContent,
    members: document.querySelectorAll('#members .line').length,
    toolsTotal: document.querySelector('#detail-tools-total')?.textContent,
  }));

  // 4) Búsqueda global (nombre + servidor).
  await page.fill('#global-search', 'Empresa Test');
  await page.waitForTimeout(1400);
  results.search = await page.evaluate(() => ({
    companiesVisible: !document.querySelector('#view-companies').hidden,
    rows: document.querySelectorAll('#companies .aurora-row, #companies .company').length,
    text: document.querySelector('#companies')?.innerText?.slice(0, 220) || '',
  }));

  // 5) Abrir una empresa y alternar una Tool.
  await page.click('#companies button').catch(() => {});
  await page.waitForTimeout(1800);
  results.detail = await page.evaluate(() => ({
    heading: document.querySelector('#detail-heading')?.textContent,
    toolsTotal: document.querySelector('#detail-tools-total')?.textContent,
    toolInputs: document.querySelectorAll('#detail-tools input[type=checkbox]').length,
  }));
  const beforeToggle = await page.evaluate(() => {
    const input = document.querySelector('#detail-tools input[type=checkbox]');
    return input ? { checked: input.checked, disabled: input.disabled } : null;
  });
  if (beforeToggle && !beforeToggle.disabled) {
    if (beforeToggle.checked) await page.uncheck('#detail-tools input[type=checkbox]');
    else await page.check('#detail-tools input[type=checkbox]');
    await page.waitForTimeout(1500);
    results.toggle = await page.evaluate(() => ({
      total: document.querySelector('#detail-tools-total')?.textContent,
      feedback: document.querySelector('#feedback')?.textContent,
    }));
  } else {
    results.toggle = { skipped: true, reason: beforeToggle };
  }

  // 6) Vistas de cobros y notificaciones.
  await page.click('[data-view="billing"]');
  await page.waitForTimeout(1200);
  results.billing = await page.evaluate(() => ({
    visible: !document.querySelector('#view-billing').hidden,
    summary: document.querySelector('#billing-summary')?.textContent,
    rows: document.querySelectorAll('#billing-companies > *').length,
  }));
  await page.click('[data-view="notifications"]');
  await page.waitForTimeout(1200);
  results.notifications = await page.evaluate(() => ({
    visible: !document.querySelector('#view-notifications').hidden,
    pill: document.querySelector('#admin-notifications-pill')?.textContent,
    children: document.querySelectorAll('#admin-notifications > *').length,
  }));
} catch (e) {
  results.error = e.message;
}
await browser.close();
console.log(JSON.stringify({ ok: !results.error && errors.length === 0, results, errors: errors.slice(0, 10) }, null, 2));
if (results.error || errors.length) process.exitCode = 1;
