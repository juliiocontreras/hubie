import { chromium } from 'playwright';

const base = (process.argv[2] || 'http://127.0.0.1:8787').replace(/\/$/, '');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', e => errors.push(e.message()));

await page.goto(base + '/app/?demo=1', { waitUntil: 'networkidle', timeout: 30000 });
await page.waitForTimeout(1800);

const cards = await page.evaluate(() => [...document.querySelectorAll('#module-cards .module-card')].map(e => e.innerText.split('\n')[0].trim()));
console.log(JSON.stringify({ total: cards.length, cards, errors }, null, 2));
await browser.close();