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
await page.fill("#op-quote-title", "QA 30/12 validación");
const clientOpts = await page.locator("#op-quote-client option").allTextContents();
console.log("client options:", clientOpts.slice(0, 5));
if (clientOpts.length > 1) await page.selectOption("#op-quote-client", { index: 1 });
await page.fill("#op-quote-client-name", "Cliente QA");
await page.getByRole("button", { name: "Agregar partida" }).first().click();
await page.waitForTimeout(500);
const lineInputs = page.locator("#module input[required]");
console.log("required inputs:", await lineInputs.count());
// descripción, cantidad, importe de la partida
await page.locator("#module input[required]").nth(2).fill("Servicio de QA");
await page.locator("#module input[required]").nth(3).fill("1");
await page.locator("#module input[required]").nth(4).fill("100");
await page.getByRole("button", { name: "Crear cotización" }).last().click();
await page.waitForTimeout(2500);
const state = await page.evaluate(() => ({
  count: document.querySelector("#record-count")?.textContent?.trim(),
  listText: document.querySelector("#record-list")?.innerText?.slice(0, 500),
  moduleText: document.querySelector("#module")?.innerText?.slice(-600),
  feedback: document.querySelector("#feedback")?.textContent?.trim(),
}));
console.log(JSON.stringify(state, null, 2));
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();