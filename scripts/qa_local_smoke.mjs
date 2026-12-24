// Smoke local/pre-deploy de la PWA Madre en modo demo (sin login real).
// Uso: node scripts/qa_local_smoke.mjs [baseUrl]
// Verifica que el panel cargue, que el fallback de arranque no quede visible
// y que un fallo opcional de /api/admin/appearance no bloquee la interfaz.
import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const url = base + '/madre/app.html?demo=1';
const browser = await chromium.launch({ args: ['--no-sandbox'] });

async function run(name, { js = true, blockConsole = false } = {}) {
  const ctx = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    javaScriptEnabled: js,
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('requestfailed', r => errors.push('requestfailed: ' + r.url() + ' ' + (r.failure()?.errorText || '')));
  if (blockConsole) await page.route('**/assets/admin-console.js', r => r.abort());
  const resp = await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(2500);

  const info = js
    ? await page.evaluate(() => {
        const vis = sel => {
          const el = document.querySelector(sel);
          if (!el) return null;
          const r = el.getBoundingClientRect();
          const cs = getComputedStyle(el);
          return !el.hidden && r.width > 0 && r.height > 0 && cs.display !== 'none';
        };
        return {
          console: vis('#console'),
          login: vis('#login'),
          fallback: vis('#boot-fallback'),
          h1: document.querySelector('#madre-h1')?.innerText?.trim().slice(0, 90) || null,
          feedback: document.querySelector('#feedback')?.innerText?.trim().slice(0, 160) || '',
          stats: {
            companies: document.querySelector('#stat-companies')?.textContent?.trim(),
            suites: document.querySelector('#stat-suites')?.textContent?.trim(),
            tools: document.querySelector('#stat-tools')?.textContent?.trim(),
            core: document.querySelector('#stat-core')?.textContent?.trim(),
          },
          companiesRendered: document.querySelectorAll('#companies .company, #overview-companies .company').length,
          catalogCards: document.querySelectorAll('#catalog-suites .module-card').length,
          toolInputs: document.querySelectorAll('#create-tools input[type=checkbox]').length,
          bodyLength: document.body.innerText.length,
        };
      })
    : {
        fallbackVisible: await page.locator('#boot-fallback').isVisible().catch(() => null),
        // <noscript> no es un elemento renderizable: se detecta por el texto del body.
        noscriptVisible: (await page.locator('body').innerText().catch(() => '')).includes('necesita JavaScript'),
        bodyText: (await page.locator('body').innerText().catch(() => '')).slice(0, 300),
      };

  const result = { name, status: resp?.status(), ...info, errors: errors.slice(0, 8) };
  await ctx.close();
  return result;
}

const results = [
  await run('normal', { js: true }),
  await run('sin-console-js', { js: true, blockConsole: true }),
  await run('sin-javascript', { js: false }),
];
const checks = {
  normal: r => r.console === true && r.fallback === false,
  'sin-console-js': r => r.fallback === true && r.console === false && r.login === false,
  'sin-javascript': r => r.fallbackVisible === false && String(r.bodyText).includes('necesita JavaScript'),
};
const failures = results.filter(r => !checks[r.name](r)).map(r => r.name);
await browser.close();
console.log(JSON.stringify({
  ok: failures.length === 0 && results.every(r => r.status === 200),
  failures,
  results,
}, null, 2));
if (failures.length) process.exitCode = 1;
