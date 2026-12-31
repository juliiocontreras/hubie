import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });

async function check(url, label) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errors = [];
  const bad = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
  page.on('response', r => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url()); });
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 }).catch(e => null);
  await page.waitForTimeout(3500);
  const info = await page.evaluate(() => ({
    title: document.title,
    bodyLen: (document.body.innerText || '').length,
    h1: (document.querySelector('h1')?.textContent || '').trim().slice(0, 80),
    lang: document.documentElement.lang,
  }));
  console.log(`--- ${label} ---`);
  console.log('status:', resp ? resp.status() : 'NAVFAIL', 'title:', info.title, '| h1:', info.h1, '| lang:', info.lang, '| bodyLen:', info.bodyLen);
  console.log('errors:', JSON.stringify(errors.slice(0, 8)));
  console.log('http>=400:', JSON.stringify(bad.slice(0, 8)));
  await page.close();
}

await check('http://localhost:8787/app/index.html', 'app/index.html');
await check('http://localhost:8787/madre/app.html?demo=1', 'madre/app.html?demo=1');
await check('http://localhost:8787/madre/app.html', 'madre/app.html (sin demo)');
await browser.close();