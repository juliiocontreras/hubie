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

// abrir el módulo Clientes
await page.locator('#module-cards button').first().click();
await page.waitForTimeout(700);

console.log('botón Nuevo registro visible:', await page.locator('#add-record').isVisible().catch(() => false));

// 1) envío vacío: debe bloquearse (required)
await page.locator('#add-record').click();
await page.waitForTimeout(500);
const dialogOpen = await page.locator('#record-dialog').evaluate(d => d.open).catch(() => false);
console.log('diálogo abierto:', dialogOpen);

// validación nativa: submit vacío
await page.locator('#record-form button[type="submit"]').click().catch(() => {});
await page.waitForTimeout(400);
const titleValid = await page.locator('#record-title').evaluate(el => el.validity.valid);
console.log('título inválido al vacío (debe ser true):', titleValid);
const msgEmpty = (await page.locator('#feedback').innerText().catch(() => '')).trim();
console.log('feedback tras vacío:', JSON.stringify(msgEmpty.slice(0, 120)));

// 2) rellenar y guardar
await page.locator('#record-title').fill('Cliente QA 30/12');
await page.locator('#record-form button[type="submit"]').click().catch(() => {});
await page.waitForTimeout(1200);
const listText = (await page.locator('#record-list').innerText().catch(() => '')).replace(/\s+/g, ' ');
console.log('registro guardado visible:', listText.includes('Cliente QA 30/12'));
console.log('feedback final:', JSON.stringify((await page.locator('#feedback').innerText().catch(() => '')).trim().slice(0, 160)));

console.log('\nERRORES JS:', errors.length ? errors.slice(0, 10) : 'ninguno');
await browser.close();