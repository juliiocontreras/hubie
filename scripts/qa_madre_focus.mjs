// QA recurrente: gestión de foco en PWA Madre (solo demo).
// Verifica que al cambiar de vista el foco va al H1, que la búsqueda no lo
// roba, y que en móvil el menú se ciera devolviendo el foco al toggle (Escape).
// Uso: node scripts/qa_madre_focus.mjs http://127.0.0.1:8787
import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const out = { ok: true, checks: [], errors: [] };
const check = (name, cond, extra = {}) => {
  out.checks.push({ name, ok: !!cond, ...extra });
  if (!cond) out.ok = false;
};

try {
  // Escritorio: foco al H1 al cambiar de vista; la búsqueda no lo robra.
  {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    page.on('pageerror', e => out.errors.push('pageerror: ' + e.message));
    page.on('console', m => { if (m.type() === 'error') out.errors.push('console: ' + m.text()); });
    await page.goto(base + '/madre/app.html?demo=1', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1200);

    await page.locator('.sidebar [data-view="companies"]').first().focus();
    await page.keyboard.press('Enter');
    await page.waitForTimeout(400);
    const focused = await page.evaluate(() => ({
      id: document.activeElement && document.activeElement.id,
      tag: document.activeElement && document.activeElement.tagName,
      hidden: !!(document.activeElement && document.activeElement.hidden),
    }));
    check('teclado: Enter en Empresas enfoca #madre-h1', focused.id === 'madre-h1' && focused.tag === 'H1' && !focused.hidden, focused);
    check('teclado: vista companies visible', await page.locator('#view-companies').isVisible());

    await page.locator('#global-search').focus();
    await page.keyboard.type('demo');
    await page.waitForTimeout(600);
    const stillSearch = await page.evaluate(() => (document.activeElement ? document.activeElement.id : null));
    check('búsqueda: el foco se queda en #global-search', stillSearch === 'global-search');

    await ctx.close();
  }

  // Móvil: cerrar menú devuelve foco al toggle; Escape también.
  {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    const page = await ctx.newPage();
    page.on('pageerror', e => out.errors.push('pageerror: ' + e.message));
    await page.goto(base + '/madre/app.html?demo=1', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1200);

    const toggle = page.locator('#sidebar-toggle');
    await toggle.click();
    await page.waitForTimeout(200);
    check('móvil: menú se abre', await page.evaluate(() => document.documentElement.classList.contains('mobile-nav-open')));

    await page.locator('.sidebar [data-view="billing"]').first().click();
    await page.waitForTimeout(500);
    const afterNav = await page.evaluate(() => ({
      id: document.activeElement && document.activeElement.id,
      open: document.documentElement.classList.contains('mobile-nav-open'),
    }));
    check('móvil: al elegir módulo se cierra y el foco va al H1', !afterNav.open && afterNav.id === 'madre-h1', afterNav);

    await toggle.click();
    await page.waitForTimeout(200);
    await page.locator('.sidebar [data-view="catalog"]').first().focus();
    await page.keyboard.press('Escape');
    await page.waitForTimeout(200);
    const afterEsc = await page.evaluate(() => ({
      id: document.activeElement && document.activeElement.id,
      open: document.documentElement.classList.contains('mobile-nav-open'),
    }));
    check('móvil: Escape cierra y devuelve foco al toggle', !afterEsc.open && afterEsc.id === 'sidebar-toggle', afterEsc);

    await ctx.close();
  }
} catch (e) {
  out.ok = false;
  out.errors.push('excepción: ' + e.message);
}

out.checks_console = out.errors.length === 0;
console.log(JSON.stringify(out, null, 1));
await browser.close();
process.exit(out.ok && out.errors.length === 0 ? 0 : 1);