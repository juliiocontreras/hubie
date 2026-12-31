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
await page.waitForTimeout(1500);
const info = await page.evaluate(() => {
  const btns = [...document.querySelectorAll("#module button, #module a, #module [role=button]")]
    .map((b) => ({ text: (b.textContent || "").trim().replace(/\s+/g, " ").slice(0, 80), tag: b.tagName, hidden: b.hidden }))
    .filter((b) => b.text && /nueva|crear|agregar|generar/i.test(b.text))
    .slice(0, 20);
  return {
    addRecordHidden: document.querySelector("#add-record")?.hidden,
    moduleButtons: btns,
    dialogExists: !!document.querySelector("#record-dialog"),
    dialogDisplay: getComputedStyle(document.querySelector("#record-dialog")).display,
  };
});
console.log(JSON.stringify(info, null, 2));
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();