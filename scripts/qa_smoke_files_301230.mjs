import { chromium } from "playwright";
import path from "node:path";

const ROOT = "C:/Users/julii/hubie";
const pages = [
  "file://" + path.join(ROOT, "index.html"),
  "file://" + path.join(ROOT, "madre/app.html"),
  "file://" + path.join(ROOT, "precios.html"),
];

const browser = await chromium.launch({ headless: true });
const results = [];
for (const url of pages) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  const failed = [];
  page.on("console", m => { if (m.type() === "error") errors.push(m.text().slice(0, 300)); });
  page.on("pageerror", e => errors.push("PAGEERROR: " + e.message.slice(0, 300)));
  page.on("requestfailed", r => failed.push(r.url().slice(0, 200) + " :: " + (r.failure()?.errorText || "")));
  let status = null;
  try {
    const resp = await page.goto(url, { waitUntil: "load", timeout: 20000 });
    status = resp ? resp.status() : "none";
    await page.waitForTimeout(2500);
  } catch (e) {
    errors.push("GOTO: " + e.message.slice(0, 300));
  }
  results.push({
    url,
    status,
    title: await page.title().catch(() => ""),
    consoleErrors: [...new Set(errors)],
    failedRequests: [...new Set(failed)].slice(0, 10),
    h1: await page.locator("h1").first().textContent().catch(() => ""),
  });
  await ctx.close();
}
await browser.close();
console.log(JSON.stringify(results, null, 2));