// QA recurrente PWA Madre (/madre/app.html?demo=1): los 9 paneles del nav,
// catálogo, auditoría, apariencia, empresas y cobros. Solo demo.
import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
page.on('pageerror', e => errors.push('pageerror: ' + e.message));
page.on('requestfailed', r => errors.push('requestfailed: ' + r.url() + ' ' + (r.failure()?.errorText || '')));

const out = { ok: true, checks: [], errors: [] };
const check = (name, cond, extra = {}) => {
  out.checks.push({ name, ok: !!cond, ...extra });
  if (!cond) out.ok = false;
};
const visible = sel => page.locator(sel).first().isVisible().catch(() => false);
const hidden = sel => page.locator(sel).first().isHidden().catch(() => false);

try {
  const resp = await page.goto(base + '/madre/app.html?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(1800);
  check('HTTP 200', resp?.status() === 200, { status: resp?.status() });

  const nav = await page.evaluate(() => [...document.querySelectorAll('[data-view]')].map(b => b.dataset.view));
  const views = await page.evaluate(() => [...document.querySelectorAll('[id^="view-"]')].map(e => e.id.replace('view-', '')));
  check('nav con 9 paneles', new Set(nav).size === 9, { nav: [...new Set(nav)] });
  check('todos los paneles tienen sección', nav.every(v => views.includes(v)), { nav: [...new Set(nav)], views });

  // Paneles principales
  const expected = {
    overview: '#view-overview',
    companies: '#view-companies',
    notifications: '#view-notifications',
    billing: '#view-billing',
    create: '#view-create',
    catalog: '#view-catalog',
    audit: '#view-audit',
    detail: '#view-detail',
    appearance: '#view-appearance',
  };
  for (const [name, sel] of Object.entries(expected)) {
    await page.click(`[data-view="${name}"]`);
    await page.waitForTimeout(name === 'audit' ? 1200 : 700);
    check(`panel ${name} visible`, await visible(sel) && await hidden('#view-overview') || name === 'overview', { sel });
  }

  // Catálogo: 10 suites y 41 tools
  await page.click('[data-view="catalog"]');
  await page.waitForTimeout(1200);
  const catalog = await page.evaluate(() => ({
    suites: document.querySelectorAll('#catalog-suites [class*="suite"], #catalog-suites .card, #catalog-suites > *').length,
    toolInputs: document.querySelectorAll('#catalog-tools input[type=checkbox]').length,
    text: document.querySelector('#catalog-suites')?.innerText?.trim().slice(0, 200) || '',
  }));
  check('catálogo con 10 Suites', catalog.suites >= 10, catalog);
  check('catálogo con 41 Tools', catalog.toolInputs === 41, catalog);

  // Auditoría: filas/filtros
  await page.click('[data-view="audit"]');
  await page.waitForTimeout(1200);
  const audit = await page.evaluate(() => ({
    rows: document.querySelectorAll('#audit-list [class*="row"], #audit-list .audit-row, #audit-list > *').length,
    text: document.querySelector('#audit-list')?.innerText?.trim().slice(0, 200) || '',
  }));
  check('auditoría renderiza actividad', audit.rows > 0, audit);

  // Apariencia: controles de fondo
  await page.click('[data-view="appearance"]');
  await page.waitForTimeout(1000);
  const appearance = await page.evaluate(() => ({
    text: document.querySelector('#platform-appearance')?.innerText?.trim().slice(0, 200) || '',
    controls: document.querySelectorAll('#platform-appearance input, #platform-appearance button').length,
  }));
  check('apariencia renderiza controles', appearance.controls > 0, appearance);

  // Empresas: filas y búsqueda
  await page.click('[data-view="companies"]');
  await page.waitForTimeout(1000);
  const companies = await page.evaluate(() => ({
    rows: document.querySelectorAll('#companies > *').length,
    text: document.querySelector('#companies')?.innerText?.trim().slice(0, 160) || '',
  }));
  check('empresas renderiza registros', companies.rows > 0, companies);

  // Cobros: resumen y filas
  await page.click('[data-view="billing"]');
  await page.waitForTimeout(1200);
  const billing = await page.evaluate(() => ({
    summary: document.querySelector('#billing-summary')?.textContent?.trim() || '',
    rows: document.querySelectorAll('#billing-companies > *').length,
  }));
  check('cobros renderiza resumen y filas', !!billing.summary && billing.rows > 0, billing);

  // Notificaciones: contador
  await page.click('[data-view="notifications"]');
  await page.waitForTimeout(1200);
  const notifications = await page.evaluate(() => ({
    pill: document.querySelector('#admin-notifications-pill')?.textContent?.trim() || '',
    children: document.querySelectorAll('#admin-notifications > *').length,
  }));
  check('notificaciones renderiza contador', !!notifications.pill, notifications);

  // Sin errores JS
  check('sin errores de consola', errors.length === 0, { errors: errors.slice(0, 8) });

  // Móvil: menú y navegación entre paneles
  const m = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mp = await m.newPage();
  const mErrors = [];
  mp.on('pageerror', e => mErrors.push(e.message));
  await mp.goto(base + '/madre/app.html?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await mp.waitForTimeout(1500);
  await mp.click('#sidebar-toggle');
  await mp.waitForTimeout(300);
  const opened = await mp.evaluate(() => ({
    open: document.documentElement.classList.contains('mobile-nav-open'),
    expanded: document.querySelector('#sidebar-toggle')?.getAttribute('aria-expanded'),
  }));
  check('móvil Madre abre menú con estado', opened.open && opened.expanded === 'true', opened);
  await mp.click('[data-view="catalog"]');
  await mp.waitForTimeout(1000);
  const mobileNav = await mp.evaluate(() => ({
    closed: !document.documentElement.classList.contains('mobile-nav-open'),
    catalogVisible: !document.querySelector('#view-catalog')?.hidden,
  }));
  check('móvil Madre navega y cierra menú', mobileNav.closed && mobileNav.catalogVisible, mobileNav);
  check('sin errores en móvil Madre', mErrors.length === 0, { errors: mErrors.slice(0, 5) });
  await m.close();

  out.nav = [...new Set(nav)];
  out.views = views;
  out.catalog = catalog;
  out.audit = audit;
  out.appearance = appearance;
  out.companies = companies;
  out.billing = billing;
  out.notifications = notifications;
} catch (e) {
  out.ok = false;
  out.exception = e.message;
} finally {
  await browser.close();
}
console.log(JSON.stringify(out, null, 2));