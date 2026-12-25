// QA recurrente PWA cliente (/app/?demo=1): dashboard, navegación por herramientas,
// formulario de registro, módulos de cuenta y búsqueda. Solo demo, sin datos reales.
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
let afterCreate = null;
const check = (name, cond, extra = {}) => {
  out.checks.push({ name, ok: !!cond, ...extra });
  if (!cond) out.ok = false;
};
const visible = sel => page.locator(sel).first().isVisible().catch(() => false);
const hidden = sel => page.locator(sel).first().isHidden().catch(() => false);

try {
  const resp = await page.goto(base + '/app/?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(1800);
  check('HTTP 200', resp?.status() === 200, { status: resp?.status() });

  const initial = await page.evaluate(() => ({
    consoleVisible: !document.querySelector('#console')?.hidden,
    loginHidden: document.querySelector('#login')?.hidden,
    tools: document.querySelector('#count-tools')?.textContent?.trim(),
    role: document.querySelector('#count-role')?.textContent?.trim(),
    suite: document.querySelector('#count-suite')?.textContent?.trim(),
    cards: document.querySelectorAll('#module-cards .module-card').length,
    navTools: document.querySelectorAll('#tools-nav [data-tool]').length,
    h1: document.querySelector('#page-heading')?.textContent?.trim(),
    feedback: document.querySelector('#feedback')?.textContent?.trim(),
  }));
  check('panel cargado (sin login)', initial.consoleVisible && initial.loginHidden, initial);
  check('contador de tools', initial.tools === '41', { tools: initial.tools });
  check('rol owner', /Propietario|owner/i.test(initial.role), { role: initial.role });
  check('Suite demo', /Commerce Suite|Comercio/i.test(initial.suite), { suite: initial.suite });
  check('tarjetas de módulo = tools activas', initial.cards === Number(initial.tools), { cards: initial.cards, tools: initial.tools });
  check('nav de herramientas completa', initial.navTools === Number(initial.tools), { navTools: initial.navTools, tools: initial.tools });
  check('sin errores de carga', errors.length === 0, { errors: errors.slice(0, 5) });

  // --- C001 Clientes: formulario real de alta
  await page.locator('#module-cards .module-card').first().click();
  await page.waitForTimeout(2500);
  check('módulo Clientes abierto', await visible('#module') && await hidden('#home'), {});
  const c001 = await page.evaluate(() => ({
    count: document.querySelector('#record-count')?.textContent?.trim(),
    addVisible: !document.querySelector('#add-record')?.hidden,
    createButtons: [...document.querySelectorAll('#module button')].map(b => b.textContent.trim()).filter(Boolean),
  }));
  const createClient = page.locator('form').filter({ has: page.locator('#op-client-name') })
    .getByRole('button', { name: 'Guardar cliente', exact: true });
  check('módulo Clientes abre el formulario de alta',
    c001.addVisible || (await page.locator('#op-client-name').count()) > 0,
    { count: c001.count, addVisible: c001.addVisible, createButtons: c001.createButtons.slice(0, 20) });

  if (await createClient.count()) {
    await page.fill('#op-client-name', 'Cliente QA 25/12');
    await page.fill('#op-client-email', 'cliente.qa@ejemplo.invalid');
    await createClient.click();
    await page.waitForTimeout(1500);
    const after = await page.evaluate(() => ({
      feedback: document.querySelector('#feedback')?.textContent?.trim(),
      count: document.querySelector('#record-count')?.textContent?.trim(),
      hasRow: /Cliente QA 25\/12/.test(document.querySelector('#record-list')?.innerText || ''),
    }));
    check('alta de cliente persistida y visible', after.hasRow && /guardad|ok|listo|creado/i.test(after.feedback + after.count), after);
    afterCreate = after;
  }

  // --- T013 Cotizaciones: formulario real con partida
  await page.click('[data-home]');
  await page.waitForTimeout(600);
  const cot = page.locator('#module-cards .module-card', { hasText: 'Cotizaciones' }).first();
  if (await cot.count()) {
    await cot.click();
    await page.waitForTimeout(2500);
    const t013 = await page.evaluate(() => ({
      count: document.querySelector('#record-count')?.textContent?.trim(),
      buttons: [...document.querySelectorAll('#module button')].map(b => b.textContent.trim()).filter(Boolean),
    }));
    check('módulo Cotizaciones carga y tiene acción de creación',
      t013.buttons.some(t => /crear cotización|agregar partida/i.test(t)),
      { count: t013.count, buttons: t013.buttons.filter(t => /cotiz|partida|registro/i.test(t)).slice(0, 20) });

    const createQuote = page.getByRole('button', { name: /Crear cotización/ }).first();
    if (await createQuote.count()) {
      await createQuote.click();
      await page.waitForTimeout(600);
      const form = await page.evaluate(() => ({
        titleRequired: document.querySelector('#op-quote-title')?.required,
        clientRequired: document.querySelector('#op-quote-client-name')?.required,
        conceptRequired: [...document.querySelectorAll('input[placeholder="Concepto"]')].some(i => i.required),
      }));
      check('formulario de cotización con campos requeridos',
        form.titleRequired && form.clientRequired, form);
      if (form.titleRequired && form.clientRequired) {
        await page.fill('#op-quote-title', 'Cotización QA 25/12');
        await page.fill('#op-quote-client-name', 'Cliente QA 25/12');
        if (!(await page.locator('input[placeholder="Concepto"]').count())) {
          // sin fila, se agrega una
          const addPart = page.getByRole('button', { name: 'Agregar partida', exact: true });
          if (await addPart.count()) await addPart.first().click();
          await page.waitForTimeout(400);
        }
        const concept = page.locator('input[placeholder="Concepto"]').last();
        if (await concept.count()) {
          await concept.fill('Servicio de prueba');
          const qty = page.locator('input[placeholder="Cant."]').last();
          const price = page.locator('input[placeholder="Precio MXN"]').last();
          if (await qty.count()) await qty.fill('1');
          if (await price.count()) await price.fill('100');
        }
        await page.locator('form').filter({ has: page.locator('#op-quote-title') })
          .getByRole('button', { name: 'Crear cotización', exact: true }).click();
        await page.waitForTimeout(1800);
        const after = await page.evaluate(() => ({
          feedback: document.querySelector('#feedback')?.textContent?.trim(),
          count: document.querySelector('#record-count')?.textContent?.trim(),
          hasRow: /Cotización QA 25\/12/.test(document.querySelector('#record-list')?.innerText || ''),
        }));
        check('alta de cotización persistida y visible', after.hasRow && /guardad|ok|listo|creado/i.test(after.feedback + after.count), after);
        afterCreate = after;
      }
    }
  } else {
    check('módulo Cotizaciones existe en el catálogo', false, {});
  }

  // --- C010 Notificaciones es vista propia
    await page.click('[data-home]');
    await page.waitForTimeout(800);
    const c010 = page.locator('#module-cards .module-card', { hasText: 'Notificaciones' }).first();
  if (await c010.count()) {
    await c010.click();
    await page.waitForTimeout(1200);
    check('Notificaciones abre su vista', await visible('#notifications-view') && await hidden('#module'), {});
  }

  // --- Módulos de cuenta
  for (const [name, sel] of [['billing', '#billing-nav'], ['team', '#team-nav'], ['history', '#history-nav'], ['appearance', '#appearance-nav'], ['migration', '#migration-nav']]) {
    await page.click(sel);
    await page.waitForTimeout(700);
    const id = { billing: 'billing', team: 'team', history: 'history', appearance: 'appearance', migration: 'migration' }[name];
    check(`módulo ${name} abierto`, await visible('#' + id) && await hidden('#home'), {});
  }
  check('sin errores tras módulos de cuenta', errors.length === 0, { errors: errors.slice(0, 8) });

  // --- Búsqueda global
  await page.click('[data-home]');
  await page.waitForTimeout(500);
  await page.fill('#global-search-input', 'Cliente QA');
  await page.waitForTimeout(1500);
  const search = await page.evaluate(() => ({
    visible: !document.querySelector('#global-search-results')?.hidden,
    count: document.querySelectorAll('#global-search-results [data-search-item], #global-search-results button, #global-search-results a').length,
    text: document.querySelector('#global-search-results')?.innerText?.trim().slice(0, 300) || '',
  }));
  check('búsqueda global encuentra la empresa demo', search.visible && search.count > 0, search);

  // --- Móvil: menú lateral y cierre
  const m = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mp = await m.newPage();
  const mErrors = [];
  mp.on('pageerror', e => mErrors.push(e.message));
  await mp.goto(base + '/app/?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await mp.waitForTimeout(1500);
  await mp.click('#sidebar-toggle');
  await mp.waitForTimeout(300);
  const opened = await mp.evaluate(() => ({
    open: document.documentElement.classList.contains('mobile-nav-open'),
    expanded: document.querySelector('#sidebar-toggle')?.getAttribute('aria-expanded'),
  }));
  check('móvil abre menú con estado', opened.open && opened.expanded === 'true', opened);
    const navClient = mp.locator('.sidebar button', { hasText: 'Clientes' }).first();
    if (await navClient.count()) {
      await navClient.click();
      await mp.waitForTimeout(1200);
      const closed = await mp.evaluate(() => !document.documentElement.classList.contains('mobile-nav-open'));
      check('móvil cierra menú al navegar', closed, {});
      check('móvil abre el módulo elegido', await mp.locator('#module').isVisible().catch(() => false), {});
    }
  check('sin errores en móvil', mErrors.length === 0, { errors: mErrors.slice(0, 5) });
  await m.close();

  out.initial = initial;
  out.c001 = c001;
  out.afterCreate = afterCreate;
  out.search = search;
} catch (e) {
  out.ok = false;
  out.exception = e.message;
} finally {
  await browser.close();
}
console.log(JSON.stringify(out, null, 2));