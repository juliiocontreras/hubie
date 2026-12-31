import { chromium } from "playwright";
const BASE = "http://localhost:10000";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
const logs = [];
const net = [];
page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") logs.push(m.type() + ": " + m.text()); });
page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));
page.on("requestfinished", (r) => { if (r.url().includes("/api/")) net.push("OK " + r.status() + " " + r.url().replace(BASE, "")); });
page.on("requestfailed", (r) => net.push("FAIL " + r.url().replace(BASE, "") + " :: " + (r.failure()?.errorText || "")));
page.on("response", (r) => { if (r.status() >= 400) net.push("HTTP " + r.status() + " " + r.url().replace(BASE, "")); });

await page.goto(BASE + "/app/?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
await page.waitForTimeout(5000);
console.log("initial tools:", await page.locator("#tools-nav .nav-item").count());
const btn = page.locator("#tools-nav .nav-item", { hasText: "Programa de lealtad" }).first();
console.log("found btn:", await btn.count());
await btn.click();
console.log("clicked, waiting 15s...");
await page.waitForTimeout(15000);
console.log(JSON.stringify(await page.evaluate(() => ({
  moduleVisible: !document.querySelector("#module")?.hidden,
  records: document.querySelector("#record-count")?.textContent?.trim(),
  message: document.querySelector("#module-message")?.textContent?.trim(),
  listCount: document.querySelector("#record-list")?.children?.length,
  bodyText: document.querySelector("#module-message")?.textContent?.trim().slice(0, 300),
  activeView: document.querySelector("#module")?.hidden === false,
})), null, 2));
console.log("LOGS:", logs.slice(0, 20));
console.log("ERRORS:", errors.slice(0, 20));
console.log("NET:", net.slice(0, 60));
await browser.close();