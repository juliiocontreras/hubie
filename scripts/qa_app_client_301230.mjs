import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
const failed = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message.slice(0, 300)));
page.on('requestfailed', r => failed.push(r.url() + ' :: ' + (r.failure()?.errorText || '')));

const resp = await page.goto('http://localhost:8787/app/index.html', { waitUntil: 'domcontentloaded', timeout: 20000 });
await page.waitForTimeout(4000);

const info = await page.evaluate(() => ({
  title: document.title,
  h1: (document.querySelector('h1')?.textContent || '').trim().slice(0, 100),
  text: (document.body.innerText || '').trim().slice(0, 300),
  lang: document.documentElement.lang,
  viewport: window.innerWidth + 'x' + window.innerHeight,
}));

console.log(JSON.stringify({ status: resp.status(), info, errors: errors.slice(0, 10), failed: failed.slice(0, 10) }, null, 2));
await browser.close();