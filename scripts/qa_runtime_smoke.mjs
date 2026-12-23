// Smoke runtime de las dos PWAs en producción (modo demo, sin login real).
// Falla si la página devuelve otra cosa que 200 o emite errores de consola,
// errores no capturados o peticiones fallidas. Ejecutado por qa_monitor.py.
import { chromium } from 'playwright';

const urls = [
  'https://hubie-api.juliiocontreras.workers.dev/madre/app.html?demo=1',
  'https://hubie-api.juliiocontreras.workers.dev/app/?demo=1',
];

const browser = await chromium.launch({ args: ['--no-sandbox'] });
const results = [];

for (const url of urls) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('requestfailed', r => errors.push('requestfailed: ' + r.url() + ' ' + (r.failure()?.errorText || '')));
  const resp = await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(2500);
  const info = await page.evaluate(() => {
    const q = s => document.querySelector(s);
    return {
      title: document.title,
      h1: q('h1')?.innerText?.trim().slice(0, 120) || null,
      loginVisible: q('#login') ? !q('#login').hidden : null,
      consoleVisible: q('#console') ? !q('#console').hidden : null,
      inputs: document.querySelectorAll('input').length,
      buttons: document.querySelectorAll('button').length,
      links: document.querySelectorAll('a').length,
      demoBanner: q('#demo-banner') ? !q('#demo-banner').hidden : null,
      bodyTextLength: document.body.innerText.length,
      lang: document.documentElement.lang,
      hasSkipLink: !!document.querySelector('a.skip-link'),
    };
  });
  results.push({ url, status: resp?.status(), ...info, errors: errors.slice(0, 10) });
  await ctx.close();
}

await browser.close();
const fallos = results.filter(r => r.errors?.length || r.status !== 200).map(r => `${r.url}: ${(r.errors || []).join(' | ') || 'HTTP ' + r.status}`);
console.log(JSON.stringify({
  ok: results.length === 2 && fallos.length === 0,
  puntos: results,
  fallos,
}, null, 2));