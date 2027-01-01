// Mide transferencia real por página (Playwright) y desglose del logo.
import { chromium } from 'playwright';

const BASE = process.env.BASE || 'http://127.0.0.1:10001';
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();

for (const p of ['/index.html', '/precios.html', '/app/', '/madre/app.html']) {
  await page.goto(BASE + p, { waitUntil: 'networkidle' });
  const m = await page.evaluate(() => {
    const entries = performance.getEntriesByType('resource');
    const byUrl = {};
    let total = 0;
    for (const e of entries) {
      const bytes = e.transferSize || 0;
      total += bytes;
      if (e.name.includes('hubie-logo-official')) byUrl[e.name.split('/').pop()] = bytes;
    }
    return {
      requests: entries.length,
      totalBytes: total,
      logo: byUrl,
      domSize: document.documentElement.outerHTML.length,
    };
  });
  console.log(`${p} — peticiones: ${m.requests} | transferencia: ${(m.totalBytes / 1024).toFixed(1)} KB | logo: ${JSON.stringify(m.logo)}`);
}

await browser.close();