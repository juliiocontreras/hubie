import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });

async function mobileCheck(url, label) {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message.slice(0, 200)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 150)); });
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 }).catch(() => null);
  await page.waitForTimeout(3000);
  const data = await page.evaluate(() => ({
    scrollW: document.documentElement.scrollWidth,
    innerW: window.innerWidth,
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    navVisible: !!document.querySelector('nav, [class*="nav"]'),
    bodyTextLen: (document.body.innerText || '').length,
  }));
  console.log(`--- ${label} ---`);
  console.log('status:', resp ? resp.status() : 'NAVFAIL', JSON.stringify(data), 'errors:', JSON.stringify(errors.slice(0, 5)));
  await page.close();
}

await mobileCheck('http://localhost:8787/madre/app.html?demo=1', 'madre demo movil');
await mobileCheck('http://localhost:8787/app/index.html', 'app movil');
await mobileCheck('http://localhost:8787/', 'index movil');
await browser.close();