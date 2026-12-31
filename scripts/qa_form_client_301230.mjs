import { chromium } from 'playwright';

const BASE = 'http://localhost:8765';
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
page.setDefaultTimeout(8000);
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });

await page.goto(`${BASE}/app/?demo=1`, { waitUntil: 'networkidle' });
await page.waitForTimeout(2000);
await page.locator('#module-cards button').first().click();
await page.waitForTimeout(900);

const before = await page.locator('#module').innerText();
console.log('clientes antes (chars):', before.length);

// envío vacío
await page.getByRole('button', { name: 'Guardar cliente' }).first().click();
await page.waitForTimeout(600);
const emptyMsg = (await page.locator('#module').innerText()).includes('requerido') || (await page.locator('#module-message').innerText().catch(() => '')).includes('requerido');
console.log('mensaje de validación requerido tras vacío:', emptyMsg);

// rellenar y guardar
await page.locator('#op-client-name').fill('Cliente QA 30/12');
await page.locator('#op-client-email').fill('qa.301230@ejemplo.com');
await page.getByRole('button', { name: 'Guardar cliente' }).first().click();
await page.waitForTimeout(1500);

const after = await page.locator('#module').innerText();
console.log('cliente nuevo visible:', after.includes('Cliente QA 30/12'));
console.log('chars después:', after.length);
console.log('errores JS:', errors.length ? errors.slice(0, 5) : 'ninguno');

await browser.close();