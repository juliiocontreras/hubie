// QA recurrente: recorre las 41 herramientas de la PWA cliente en demo y
// verifica que cada una abre su módulo sin errores de consola.
import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
page.on('pageerror', e => errors.push('pageerror: ' + e.message));

const out = { ok: true, total: 0, failures: [], errors: [] };
const check = (name, cond, extra = {}) => {
  out.checks = out.checks || [];
  out.checks.push({ name, ok: !!cond, ...extra });
  if (!cond) out.ok = false;
};

try {
  await page.goto(base + '/app/?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(1800);
  const cards = await page.locator('#module-cards .module-card').count();
  out.total = cards;
  check('41 herramientas en el dashboard', cards === 41, { cards });

  for (let i = 0; i < cards; i++) {
    const label = await page.locator('#module-cards .module-card').nth(i).innerText();
    const name = label.split('\n')[0].trim();
    await page.locator('#module-cards .module-card').nth(i).click();
    await page.waitForTimeout(700);
    const state = await page.evaluate(() => ({
      moduleVisible: !document.querySelector('#module')?.hidden,
      notificationsVisible: !document.querySelector('#notifications-view')?.hidden,
      count: document.querySelector('#record-count')?.textContent?.trim() || '',
      message: document.querySelector('#module-message')?.textContent?.trim().slice(0, 160) || '',
      feedback: document.querySelector('#feedback')?.textContent?.trim().slice(0, 160) || '',
      heading: document.querySelector('#page-heading')?.textContent?.trim() || '',
    }));
    const ok = state.moduleVisible || state.notificationsVisible;
    if (!ok) {
      out.failures.push({ index: i, name, state });
      check(`módulo ${i + 1} ${name} abre`, false, state);
    } else {
      check(`módulo ${i + 1} ${name} abre`, true, { count: state.count, heading: state.heading });
    }
    // volver al dashboard para el siguiente
    await page.click('[data-home]');
    await page.waitForTimeout(250);
  }

  check('sin errores de consola al recorrer módulos', errors.length === 0, { errors: errors.slice(0, 10) });
} catch (e) {
  out.ok = false;
  out.exception = e.message;
} finally {
  await browser.close();
}
console.log(JSON.stringify(out, null, 2));