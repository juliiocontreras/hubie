// Verificación específica del fallback de arranque en /app/ (PPA 27/12).
import { chromium } from 'playwright';

const base = 'http://127.0.0.1:8787';
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const out = {};

// 1) JS habilitado pero el módulo principal falla/carga: debe quedar visible el fallback.
{
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.route('**/assets/app-console.js', r => r.abort());
  await page.goto(base + '/app/?demo=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
  await page.waitForTimeout(1500);
  out.blockedModule = await page.evaluate(() => ({
    fallbackVisible: !document.querySelector('#boot-fallback')?.hidden,
    fallbackText: document.querySelector('#boot-fallback')?.textContent?.trim().slice(0, 90) || '',
    loginHidden: document.querySelector('#login')?.hidden,
  }));
  await ctx.close();
}

// 2) JavaScript deshabilitado: debe aparecer el aviso <noscript>, no la pantalla en blanco.
{
  const ctx = await browser.newContext({ javaScriptEnabled: false });
  const page = await ctx.newPage();
  await page.goto(base + '/app/?demo=1', { waitUntil: 'domcontentloaded', timeout: 30000 });
  await page.waitForTimeout(800);
  out.noJs = await page.evaluate(() => ({
    noscript: document.querySelector('.noscript')?.textContent?.trim().slice(0, 90) || '',
    fallbackHidden: document.querySelector('#boot-fallback')?.hidden,
  }));
  await ctx.close();
}

// 3) Camino normal: el fallback debe quedar oculto y el panel visible.
{
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto(base + '/app/?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
  await page.waitForTimeout(1500);
  out.normal = await page.evaluate(() => ({
    fallbackHidden: document.querySelector('#boot-fallback')?.hidden,
    consoleVisible: !document.querySelector('#console')?.hidden,
  }));
  await ctx.close();
}

await browser.close();
console.log(JSON.stringify(out, null, 2));