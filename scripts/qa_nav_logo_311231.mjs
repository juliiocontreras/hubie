// Verifica en navegador real qué variantes del logo se descargan y si el header
// inyectado por JS usa <picture>. Solo lectura: no modifica nada.
import { chromium } from 'playwright';

const BASE = process.env.BASE || 'http://127.0.0.1:10000';
const urls = process.argv.slice(2).length ? process.argv.slice(2) : ['/index.html', '/precios.html', '/app/', '/madre/app.html'];

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();

const hits = [];
page.on('response', (r) => {
  const u = r.url();
  if (u.includes('hubie-logo-official')) hits.push({ url: u.split('?')[0], status: r.status() });
});

for (const path of urls) {
  hits.length = 0;
  let error = null;
  try {
    const res = await page.goto(BASE + path, { waitUntil: 'networkidle', timeout: 20000 });
    if (!res || !res.ok()) error = `HTTP ${res && res.status()}`;
  } catch (e) {
    error = String(e.message).slice(0, 200);
  }
  const info = await page.evaluate(() => {
    const img = document.querySelector('header .hubie-brand img, header img#brand-logo, .brand img');
    if (!img) return { found: false };
    return {
      found: true,
      src: img.getAttribute('src'),
      currentSrc: img.currentSrc,
      w: img.naturalWidth,
      h: img.naturalHeight,
      alt: img.getAttribute('alt'),
      picture: !!img.closest('picture'),
      headerChildren: document.querySelector('header') ? document.querySelector('header').children.length : 0,
    };
  });
  console.log(`\n== ${path} == ${error || 'OK ' + (await page.title())}`);
  console.log('logo:', JSON.stringify(info));
  console.log('descargas logo:', JSON.stringify(hits));
}

await browser.close();