import { chromium } from "playwright";

const BASE = "http://127.0.0.1:8765/";
const pages = [
  "index.html",
  "madre/app.html",
  "precios.html",
  "suite.html",
  "contacto.html",
];

const browser = await chromium.launch({ headless: true });
const results = [];
for (const p of pages) {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 } });
  const page = await ctx.newPage();
  const errors = [];
  const failed = [];
  page.on("console", m => { if (m.type() === "error") errors.push(m.text().replace(/\n/g, " ").slice(0, 240)); });
  page.on("pageerror", e => errors.push("PAGEERROR: " + e.message.slice(0, 240)));
  page.on("requestfailed", r => {
    const u = r.url();
    if (!u.startsWith("data:")) failed.push(u.slice(0, 160) + " :: " + (r.failure()?.errorText || ""));
  });
  let status = null;
  try {
    const resp = await page.goto(BASE + p, { waitUntil: "load", timeout: 20000 });
    status = resp ? resp.status() : "none";
    await page.waitForTimeout(2000);
  } catch (e) {
    errors.push("GOTO: " + e.message.slice(0, 240));
  }
  results.push({
    page: p,
    status,
    title: (await page.title().catch(() => "")) || "",
    consoleErrors: [...new Set(errors)].slice(0, 6),
    failedRequests: [...new Set(failed)].slice(0, 6),
    h1: (await page.locator("h1").first().textContent().catch(() => "")) || "",
  });
  await ctx.close();
}
await browser.close();
console.log(JSON.stringify(results, null, 2));