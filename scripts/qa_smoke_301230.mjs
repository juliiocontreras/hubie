import { chromium } from "playwright";
const BASE = "http://localhost:10000";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
const failed = [];
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));
page.on("response", (r) => { if (r.status() >= 400) failed.push(r.status() + " " + r.url()); });
console.log("goto app...");
await page.goto(BASE + "/app/?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
console.log("loaded, waiting...");
await page.waitForTimeout(6000);
console.log(JSON.stringify(await page.evaluate(() => ({
  consoleHidden: document.querySelector("#console")?.hidden ?? null,
  loginHidden: document.querySelector("#login")?.hidden ?? null,
  homeVisible: !document.querySelector("#home")?.hidden,
  counts: {
    tools: document.querySelector("#count-tools")?.textContent?.trim(),
    role: document.querySelector("#count-role")?.textContent?.trim(),
    suite: document.querySelector("#count-suite")?.textContent?.trim(),
  },
  toolNav: [...document.querySelectorAll("#tools-nav .nav-item")].map((b) => b.textContent.trim()),
  accountNav: ["#team-nav", "#history-nav", "#billing-nav", "#appearance-nav", "#migration-nav"]
    .filter((s) => document.querySelector(s))
    .map((s) => ({ sel: s, hidden: document.querySelector(s).hidden, text: document.querySelector(s).textContent.trim() })),
})), null, 2));
console.log("ERRORS:", errors.slice(0, 10));
console.log("FAILED:", failed.slice(0, 20));
await browser.close();