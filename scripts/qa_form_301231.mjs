import { chromium } from 'playwright';

const BASE = 'http://localhost:8787';
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errs = [];
page.on('pageerror', e => errs.push('PAGEERROR: ' + e.message));
page.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE: ' + m.text()); });

await page.goto(`${BASE}/app/?demo=1`, { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForSelector('#tools-nav .nav-item[data-tool="C001"]', { timeout: 15000 });
await page.waitForTimeout(1200);

async function abrir(id) {
  await page.evaluate(id => {
    document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; });
    document.querySelector(`#tools-nav .nav-item[data-tool="${id}"]`).click();
  }, id);
  await page.waitForTimeout(2200);
}

const out = {};

// ---------- C001: validación vacía y guardado ----------
await abrir('C001');
out.C001 = {};
// vacío real
await page.locator('#op-client-name').fill('');
await page.locator('button', { hasText: 'Guardar cliente' }).first().click().catch(() => {});
await page.waitForTimeout(600);
out.C001.vacio = {
  valido: await page.locator('#op-client-name').evaluate(el => el.validity.valid).catch(() => null),
  mensaje: await page.locator('#op-client-name').evaluate(el => el.validationMessage || '').catch(() => ''),
};
// guardado válido
await page.locator('#op-client-name').fill('Cliente QA 31/12 c2');
await page.locator('#op-client-email').fill('cliente.qa.3112b@example.invalid').catch(() => {});
await page.locator('button', { hasText: 'Guardar cliente' }).first().click().catch(() => {});
await page.waitForTimeout(2200);
out.C001.guardado = {
  aparece: (await page.locator('#record-list').innerText().catch(() => '')).includes('Cliente QA 31/12 c2'),
  feedback: (await page.locator('#feedback').innerText().catch(() => '')).trim().slice(0, 200),
};

// ---------- T013: cotización con partida ----------
await abrir('T013');
out.T013 = {};
await page.locator('#op-quote-title').fill('Cotización QA 31/12');
await page.getByRole('button', { name: 'Agregar partida', exact: true }).first().click().catch(() => {});
await page.waitForTimeout(800);
// rellenar las 3 inputs nuevas (descripción, cantidad, precio)
const nuevas = await page.locator('#module form input:visible').evaluateAll(inputs => inputs.slice(-3).map((el, i) => {
  if (i === 0) el.value = 'Servicio QA';
  if (i === 1) el.value = '1';
  if (i === 2) el.value = '1000';
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
  return { id: el.id, name: el.name, type: el.type, value: el.value };
}));
out.T013.partidas = nuevas;
// cliente externo obligatorio
await page.locator('#op-quote-client-name').fill('Cliente QA 31/12 quote').catch(() => {});
await page.getByRole('button', { name: 'Crear cotización', exact: true }).first().click().catch(() => {});
await page.waitForTimeout(2500);
out.T013.guardado = {
  aparece: (await page.locator('#record-list').innerText().catch(() => '')).includes('Cotización QA 31/12'),
  feedback: (await page.locator('#feedback').innerText().catch(() => '')).trim().slice(0, 240),
};

console.log(JSON.stringify(out, null, 2));
console.log('\nERRORES:', [...new Set(errs)].slice(0, 10));
await browser.close();
