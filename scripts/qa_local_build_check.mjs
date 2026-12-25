import { chromium } from 'playwright';

const base = process.env.BASE || 'http://localhost:8899';
const urls = [`${base}/madre/app.html?demo=1`, `${base}/app/?demo=1`];
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const results = [];

for (const url of urls) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('requestfailed', r => errors.push('requestfailed: ' + r.url() + ' ' + (r.failure()?.errorText || '')));
  let status = null;
  try {
    const resp = await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
    status = resp?.status();
  } catch (e) {
    errors.push('goto: ' + e.message);
  }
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
      demoBanner: q('#demo-banner') ? !q('#demo-banner').hidden : null,
      bodyTextLength: document.body.innerText.length,
      lang: document.documentElement.lang,
      hasSkipLink: !!document.querySelector('a.skip-link'),
      mainId: q('main')?.id || null,
      overflowX: document.documentElement.scrollWidth > window.innerWidth + 1,
    };
  });
  results.push({ url, status, ...info, errors: errors.slice(0, 10) });
  await ctx.close();
}
await browser.close();
console.log(JSON.stringify({ ok: results.every(r => r.status === 200 && r.errors.length === 0), puntos: results }, null, 1));