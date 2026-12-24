// UX móvil, búsqueda sin resultados y accesibilidad básica de la PWA Madre.
// Uso: node scripts/qa_local_ui.mjs [baseUrl]
import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const results = {};
const failures = [];

async function newPage(viewport) {
  const ctx = await browser.newContext({ viewport });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(base + '/madre/app.html?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(1200);
  return { ctx, page, errors };
}

// --- Móvil: menú lateral, cierre al navegar y Escape.
{
  const { ctx, page, errors } = await newPage({ width: 390, height: 844 });
  try {
    await page.click('#sidebar-toggle');
    await page.waitForTimeout(250);
    const opened = await page.evaluate(() => ({
      open: document.documentElement.classList.contains('mobile-nav-open'),
      expanded: document.querySelector('#sidebar-toggle')?.getAttribute('aria-expanded'),
      label: document.querySelector('#sidebar-toggle')?.textContent?.trim(),
    }));
    if (!opened.open || opened.expanded !== 'true' || !/Cerrar/.test(opened.label)) {
      failures.push('mobile: no se abrió el menú con estado/etiqueta correctos');
    }

    await page.click('[data-view="catalog"]');
    await page.waitForTimeout(500);
    const navigated = await page.evaluate(() => ({
      catalogVisible: !document.querySelector('#view-catalog').hidden,
      closed: !document.documentElement.classList.contains('mobile-nav-open'),
      expanded: document.querySelector('#sidebar-toggle')?.getAttribute('aria-expanded'),
      label: document.querySelector('#sidebar-toggle')?.textContent?.trim(),
    }));
    if (!navigated.catalogVisible || !navigated.closed || navigated.expanded !== 'false' || !/men/i.test(navigated.label)) {
      failures.push('mobile: la navegación no cerró el menú o no cambió de vista');
      results.mobileNav = navigated;
    }

    await page.click('#sidebar-toggle');
    await page.waitForTimeout(200);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(250);
    const esc = await page.evaluate(() => !document.documentElement.classList.contains('mobile-nav-open'));
    if (!esc) failures.push('mobile: Escape no cerró el menú');
  } catch (e) {
    failures.push('mobile: excepción ' + e.message);
  }
  results.mobile = { errors: errors.slice(0, 5) };
  await ctx.close();
}

// --- Escritorio: búsqueda sin resultados y estado vacío accionable.
{
  const { ctx, page, errors } = await newPage({ width: 1280, height: 900 });
  try {
    await page.fill('#global-search', 'zzz-no-existe');
    await page.waitForTimeout(1400);
    const empty = await page.evaluate(() => ({
      visible: !document.querySelector('#view-companies').hidden,
      text: document.querySelector('#companies')?.innerText || '',
      hasClear: !!document.querySelector('#companies button'),
    }));
    if (!empty.visible || !empty.text.includes('No se encontraron empresas') || !empty.hasClear) {
      failures.push('search: no mostró el estado vacío con acción');
    }
    if (empty.hasClear) await page.click('#companies button');
    await page.waitForTimeout(400);
    const cleared = await page.evaluate(() => ({
      query: document.querySelector('#filter-companies')?.value,
      rows: document.querySelectorAll('#companies .company, #companies .aurora-row').length,
    }));
    if (cleared.query !== '' || cleared.rows === 0) failures.push('search: limpiar no restableció el filtro');
    results.search = { empty: { hasClear: empty.hasClear }, cleared };
  } catch (e) {
    failures.push('search: excepción ' + e.message);
  }
  results.desktopErrors = errors.slice(0, 5);
  await ctx.close();
}

// --- Accesibilidad básica: nombres accesibles, labels, alt e IDs duplicados.
{
  const { ctx, page, errors } = await newPage({ width: 1280, height: 900 });
  try {
    const a11y = await page.evaluate(() => {
      const name = el => {
        const txt = (el.textContent || '').trim();
        if (txt) return txt;
        return el.getAttribute('aria-label') || el.getAttribute('title') || '';
      };
      const buttons = [...document.querySelectorAll('button')].filter(b => b.offsetParent !== null || b.getClientRects().length);
      const inputs = [...document.querySelectorAll('input, select, textarea')].filter(el => el.offsetParent !== null || el.getClientRects().length);
      const imgs = [...document.querySelectorAll('img')];
      const ids = [...document.querySelectorAll('[id]')].map(el => el.id);
      return {
        buttonsWithoutName: buttons.filter(b => !name(b)).map(b => b.outerHTML.slice(0, 160)),
        inputsWithoutLabel: inputs.filter(el => {
          if (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby')) return false;
          if (el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"`)) return false;
          return !el.closest('label');
        }).map(el => el.outerHTML.slice(0, 160)),
        imgsWithoutAlt: imgs.filter(i => !i.hasAttribute('alt')).map(i => i.src),
        duplicateIds: ids.filter((id, i) => ids.indexOf(id) !== i),
        fallbackVisible: (() => {
          const el = document.querySelector('#boot-fallback');
          if (!el) return false;
          const r = el.getBoundingClientRect();
          return !el.hidden && r.width > 0 && r.height > 0 && getComputedStyle(el).display !== 'none';
        })(),
      };
    });
    if (a11y.buttonsWithoutName.length) failures.push('a11y: botones sin nombre: ' + a11y.buttonsWithoutName.length);
    if (a11y.inputsWithoutLabel.length) failures.push('a11y: campos sin label: ' + a11y.inputsWithoutLabel.length);
    if (a11y.imgsWithoutAlt.length) failures.push('a11y: imágenes sin alt: ' + a11y.imgsWithoutAlt.length);
    if (a11y.duplicateIds.length) failures.push('a11y: IDs duplicados: ' + a11y.duplicateIds.length);
    if (a11y.fallbackVisible) failures.push('a11y: fallback visible en carga normal');
    results.a11y = {
      buttonsWithoutName: a11y.buttonsWithoutName.length,
      inputsWithoutLabel: a11y.inputsWithoutLabel.length,
      imgsWithoutAlt: a11y.imgsWithoutAlt.length,
      duplicateIds: a11y.duplicateIds.length,
      fallbackVisible: a11y.fallbackVisible,
    };
  } catch (e) {
    failures.push('a11y: excepción ' + e.message);
  }
  results.a11yErrors = errors.slice(0, 5);
  await ctx.close();
}

await browser.close();
console.log(JSON.stringify({ ok: failures.length === 0, failures, results }, null, 2));
if (failures.length) process.exitCode = 1;
