// QA 24/7: recorre las vistas del panel Madre y los módulos del PWA cliente.
// Uso: node scripts/qa_nav_24_7.mjs [base_url]
// Por defecto prueba el build del repo en local (python3 -m http.server 8765).
import { chromium } from 'playwright';

const BASE = process.argv[2] || 'http://127.0.0.1:8765';
const BASE_APP = process.argv[3] || BASE;
const VISTAS_MADRE = ['overview', 'companies', 'notifications', 'billing', 'create', 'detail', 'catalog', 'audit', 'appearance'];
// En el PWA cliente cada módulo es un botón de navegación con este texto.
const MODULOS_APP = ['Vista general', 'Clientes', 'CRM', 'Agenda', 'Inventario', 'Cotizaciones', 'Catálogo', 'Expedientes', 'Control de gastos'];

const browser = await chromium.launch({ args: ['--no-sandbox'] });

async function recorrer(path, pasos, etiqueta, base = BASE) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  const page = await ctx.newPage();
  const errores = [];
  page.on('console', m => { if (m.type() === 'error') errores.push('console: ' + m.text().slice(0, 200)); });
  page.on('pageerror', e => errores.push('pageerror: ' + e.message.slice(0, 200)));
  const resp = await page.goto(`${base}${path}`, { waitUntil: 'networkidle', timeout: 30000 }).catch(() => null);
  await page.waitForTimeout(2500);

  const out = [];
  for (const p of pasos) {
    const clicked = await page.evaluate((finder) => {
      const el = eval(finder);
      if (!el) return false;
      el.click();
      return true;
    }, p.finder);
    await page.waitForTimeout(1200);
    const state = await page.evaluate(() => ({
      visible: (document.body.innerText || '').length > 50,
      texto: (document.body.innerText || '').length,
    }));
    out.push({ etiqueta: p.etiqueta, clicked, ...state });
  }
  await ctx.close();
  return { etiqueta, path, status: resp?.status() ?? null, recorrido: out, errores: errores.slice(0, 10) };
}

const madre = await recorrer('/madre/app.html?demo=1',
  VISTAS_MADRE.map(v => ({ etiqueta: v, finder: `document.querySelector('[data-view="${v}"]')` })), 'Madre');

const app = await recorrer('/app/?demo=1',
  MODULOS_APP.map(m => ({ etiqueta: m, finder: `(() => { const el = [...document.querySelectorAll('nav button, nav a')].find(e => (e.textContent || '').trim().startsWith(${JSON.stringify(m)})); return el || null; })()` })), 'App', BASE_APP);

const okMadre = madre.status === 200 && madre.recorrido.every(r => r.clicked && r.visible) && madre.errores.length === 0;
const okApp = app.status === 200 && app.recorrido.every(r => r.clicked && r.visible) && app.errores.length === 0;

console.log(JSON.stringify({ ok: okMadre && okApp, base: BASE, madre, app }, null, 2));
await browser.close();