import { chromium } from "playwright";
const BASE = "http://localhost:10000";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
await page.goto(BASE + "/app/?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
await page.waitForTimeout(4000);
await page.locator('#tools-nav .nav-item[data-tool="T013"]:visible').click();
await page.waitForTimeout(1200);
const info = await page.evaluate(() => {
  const b = document.querySelector("#add-record");
  const d = document.querySelector("#record-dialog");
  const r = b.getBoundingClientRect();
  const cs = getComputedStyle(b);
  return {
    exists: !!b,
    hidden: b?.hidden,
    display: cs.display, visibility: cs.visibility, opacity: cs.opacity,
    w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), bottom: Math.round(r.bottom),
    moduleVisible: !document.querySelector("#module")?.hidden,
    dialogOpen: d?.open,
    dialogHidden: d?.hidden,
    activeTool: document.querySelector("#tools-nav .nav-item.active")?.dataset.tool,
  };
});
console.log(JSON.stringify(info, null, 2));
if (info.exists && info.w > 0 && info.h > 0) {
  await page.locator("#add-record").click({ force: true });
  await page.waitForTimeout(800);
  console.log("after click dialogOpen:", await page.locator("#record-dialog").evaluate((d) => d.open));
  if (await page.locator("#record-dialog").evaluate((d) => d.open)) {
    await page.fill("#record-title", "QA 30/12 validación");
    await page.locator("#record-form button[type=submit]").click();
    await page.waitForTimeout(1500);
    console.log("records after submit:", await page.locator("#record-count").textContent());
  }
}
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();