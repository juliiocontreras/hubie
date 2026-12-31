import { chromium } from "playwright";
const BASE = "http://localhost:10000";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const errors = [];
const requests = [];
page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
page.on("request", (r) => { if (r.method() !== "GET" && r.url().includes("/api/")) requests.push(r.method() + " " + r.url().replace(BASE, "")); });
await page.goto(BASE + "/app/?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
await page.waitForTimeout(4000);
await page.locator('#tools-nav .nav-item[data-tool="T013"]:visible').click();
await page.waitForTimeout(900);
await page.getByRole("button", { name: "Crear cotización" }).first().click();
await page.waitForTimeout(700);
const before = await page.evaluate(() => {
  const form = document.querySelector("#module form");
  const btn = [...document.querySelectorAll("#module button")].find((b) => b.textContent.trim() === "Crear cotización");
  return {
    formExists: !!form,
    formTag: form?.tagName,
    formNoValidate: form?.noValidate,
    titleRequired: document.querySelector("#op-quote-title")?.required,
    titleType: document.querySelector("#op-quote-title")?.type,
    btnType: btn?.type,
    btnDisabled: btn?.disabled,
    btnInForm: btn ? form?.contains(btn) : null,
    feedback: document.querySelector("#feedback")?.textContent?.trim(),
  };
});
console.log("BEFORE", JSON.stringify(before, null, 2));
await page.getByRole("button", { name: "Crear cotización" }).last().click();
await page.waitForTimeout(1200);
const after = await page.evaluate(() => ({
  feedback: document.querySelector("#feedback")?.textContent?.trim(),
  message: document.querySelector("#module-message")?.textContent?.trim().slice(0, 300),
  count: document.querySelector("#record-count")?.textContent?.trim(),
  titleValid: document.querySelector("#op-quote-title")?.validity?.valid,
  titleValidationMessage: document.querySelector("#op-quote-title")?.validationMessage,
  dialogOpen: document.querySelector("dialog[open]") !== null,
}));
console.log("AFTER", JSON.stringify(after, null, 2));
console.log("POST requests:", requests);
console.log("ERRORS:", errors.slice(0, 10));
await browser.close();