import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
const resp = await page.goto('http://localhost:8787/madre/app.html?demo=1', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(4000);
const info = await page.evaluate(() => ({
  title: document.title,
  body: (document.body.innerText || '').slice(0, 500),
  visibleSections: [...document.querySelectorAll('section')].filter(s => !s.hidden).map(s => s.id || s.className),
  nav: [...document.querySelectorAll('button[data-view]')].map(b => b.dataset.view),
  h2: [...document.querySelectorAll('h2')].map(h => h.textContent.trim()).slice(0, 20),
}));
console.log(JSON.stringify({ status: resp.status(), info, errors: errors.slice(0, 10) }, null, 2));
await browser.close();