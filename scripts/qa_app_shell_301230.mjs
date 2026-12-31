import { chromium } from "playwright";
const browser = await chromium.launch({ headless: true });
const ctx = await browser.newContext();
const page = await ctx.newPage();
const errors = [];
page.on("pageerror", e => errors.push(e.message.slice(0, 200)));
page.on("console", m => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
const resp = await page.goto("http://127.0.0.1:8765/app/index.html", { waitUntil: "load", timeout: 20000 });
await page.waitForTimeout(2000);
console.log(JSON.stringify({
  status: resp && resp.status(),
  title: await page.title(),
  h1: (await page.locator("h1").first().textContent().catch(() => "")) || "",
  errors: [...new Set(errors)].slice(0, 5),
  text: (await page.locator("body").innerText().catch(() => "")).slice(0, 300),
}, null, 2));
await browser.close();