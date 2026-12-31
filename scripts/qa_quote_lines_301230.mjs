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
await page.getByRole("button", { name: "Crear cotización" }).first().click();
await page.waitForTimeout(800);
await page.getByRole("button", { name: "Agregar partida" }).first().click();
await page.waitForTimeout(800);
const info = await page.evaluate(() => {
  const inputs = [...document.querySelectorAll("#module input, #module select, #module textarea")]
    .filter((el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width && r.height && cs.display !== "none" && cs.visibility !== "hidden"; })
    .map((el) => ({ tag: el.tagName, name: el.name, id: el.id, type: el.type, value: el.value, required: el.required }));
  return { inputs, form: document.querySelector("#module")?.innerText?.slice(-1200) };
});
console.log(JSON.stringify(info, null, 2));
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();