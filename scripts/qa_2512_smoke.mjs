import { chromium } from 'playwright';

const base = 'http://127.0.0.1:8787';
const out = {};

async function run(name, url, fn) {
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', e => errors.push(e.message));
  try {
    await page.goto(base + url, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(1500);
    out[name] = await fn(page);
  } catch (e) {
    out[name] = { exception: e.message };
  }
  out[name].errors = errors.slice(0, 5);
  await browser.close();
}

await run('madre', '/madre/app.html?demo=1', async page => {
  const nav = await page.evaluate(() => [...new Set([...document.querySelectorAll('[data-view]')].map(b => b.dataset.view))]);
  const views = await page.evaluate(() => [...document.querySelectorAll('[id^="view-"]')].map(e => e.id.replace('view-', '')));
  return { nav, allViews: nav.every(v => views.includes(v)), title: await page.title() };
});

await run('app', '/app/?demo=1', async page => {
  const cards = await page.locator('#module-cards .module-card').count();
  return { cards };
});

console.log(JSON.stringify(out, null, 2));