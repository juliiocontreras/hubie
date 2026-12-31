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
await page.waitForTimeout(1200);
const info = await page.evaluate(() => {
  const dialog = document.querySelector("#record-dialog");
  // el formulario operativo puede ser un <form> o un panel; buscamos inputs visibles
  const inputs = [...document.querySelectorAll("#module input, #module select, #module textarea")]
    .filter((el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width && r.height && cs.display !== "none" && cs.visibility !== "hidden"; })
    .map((el) => ({ tag: el.tagName, name: el.name, id: el.id, type: el.type, label: (el.labels?.[0]?.textContent || el.getAttribute("aria-label") || "").trim().slice(0, 80), required: el.required }));
  const modal = document.querySelector("dialog[open]");
  return {
    modalOpen: !!modal,
    modalTag: modal?.tagName,
    dialogTitle: modal?.querySelector("h2")?.textContent?.trim(),
    inputs: inputs.slice(0, 30),
    bodyText: document.querySelector("#module")?.innerText?.slice(-800),
  };
});
console.log(JSON.stringify(info, null, 2));
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();