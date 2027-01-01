// Verifica que la presentación se abre sin errores de consola y contiene el contenido clave.
import { chromium } from 'playwright';
import { pathToFileURL } from 'node:url';

const file = pathToFileURL(process.argv[2] || 'presentaciones/2026-12-31_2145_hubie-ppa.html').href;
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
await page.goto(file, { waitUntil: 'load' });
const txt = await page.evaluate(() => document.body.innerText);
const checks = {
  titulo: txt.includes('PPA Audit Report'),
  problemas: txt.includes('Problemas encontrados'),
  optimizaciones: txt.includes('Optimizaciones realizadas'),
  metricas: txt.includes('Métricas de mejora'),
  despliegue: txt.includes('Opciones de despliegue'),
  opcionA: txt.includes('A)'),
  ahorro: txt.includes('129,791'),
  cards: (await page.locator('.card').count()) >= 4,
  sinErrores: errors.length === 0,
};
console.log(JSON.stringify(checks, null, 1));
console.log('errores consola:', errors.length ? errors : 'ninguno');
await browser.close();