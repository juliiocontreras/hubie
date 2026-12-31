import { chromium } from "playwright";
const BASE = "http://localhost:10000";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
await page.goto(BASE + "/app/?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
await page.waitForTimeout(4000);
const out = {};

// 1) vuelta a Vista general
await page.locator('#tools-nav .nav-item[data-tool="T013"]:visible').click();
await page.waitForTimeout(900);
await page.locator("[data-home]").click();
await page.waitForTimeout(700);
out.homeBack = await page.evaluate(() => ({
  homeVisible: !document.querySelector("#home")?.hidden,
  moduleHidden: document.querySelector("#module")?.hidden,
  addRecordHidden: document.querySelector("#add-record")?.hidden,
}));

// 2) validación de formulario vacío en cotizaciones
await page.locator('#tools-nav .nav-item[data-tool="T013"]:visible').click();
await page.waitForTimeout(900);
await page.getByRole("button", { name: "Crear cotización" }).first().click();
await page.waitForTimeout(700);
await page.getByRole("button", { name: "Crear cotización" }).last().click();
await page.waitForTimeout(800);
out.emptySubmit = await page.evaluate(() => ({
  titleInvalid: document.querySelector("#op-quote-title")?.validity?.valid,
  clientNameInvalid: document.querySelector("#op-quote-client-name")?.validity?.valid,
  message: document.querySelector("#module-message")?.textContent?.trim().slice(0, 200),
  count: document.querySelector("#record-count")?.textContent?.trim(),
}));

// 3) crear con datos para confirmar que el flujo sigue funcionando
await page.fill("#op-quote-title", "QA flujo 30/12");
await page.selectOption("#op-quote-client", { index: 1 });
await page.fill("#op-quote-client-name", "Cliente QA flujo");
await page.getByRole("button", { name: "Agregar partida" }).first().click();
await page.waitForTimeout(400);
await page.locator("#module input[required]").nth(2).fill("Servicio");
await page.locator("#module input[required]").nth(3).fill("1");
await page.locator("#module input[required]").nth(4).fill("250");
await page.getByRole("button", { name: "Crear cotización" }).last().click();
await page.waitForTimeout(2000);
out.created = await page.evaluate(() => ({
  count: document.querySelector("#record-count")?.textContent?.trim(),
  feedback: document.querySelector("#feedback")?.textContent?.trim(),
  hasTitle: document.querySelector("#module")?.innerText?.includes("QA flujo 30/12"),
}));

// 4) madre: navegar entre vistas
const page2 = await browser.newPage();
const err2 = [];
page2.on("pageerror", (e) => err2.push(e.message));
await page2.goto(BASE + "/madre/app.html?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
await page2.waitForTimeout(3500);
await page2.locator('[data-view="companies"]').first().click();
await page2.waitForTimeout(700);
await page2.locator('[data-view="overview"]').first().click();
await page2.waitForTimeout(700);
out.madreBack = await page2.evaluate(() => ({
  overviewVisible: !document.querySelector("#view-overview")?.hidden,
  companiesHidden: document.querySelector("#view-companies")?.hidden,
}));
out.madreErrors = err2.slice(0, 5);

console.log(JSON.stringify(out, null, 2));
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();