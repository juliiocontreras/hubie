import { chromium } from "playwright";

const BASE = "http://localhost:10000";
const out = { app: {}, madre: {} };

function summarizeErrors(errors) {
  return [...new Set(errors)].slice(0, 20);
}

const browser = await chromium.launch({ headless: true });

async function makePage() {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  const failed = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));
  page.on("requestfailed", (r) => failed.push(r.url() + " :: " + (r.failure()?.errorText || "")));
  page.on("response", (r) => { if (r.status() >= 400) failed.push(r.status() + " " + r.url()); });
  return { context, page, errors, failed };
}

// ---------- APP CLIENTE ----------
{
  const { context, page, errors, failed } = await makePage();
  await page.goto(BASE + "/app/?demo=1", { waitUntil: "networkidle" });
  await page.waitForTimeout(2500);
  const initial = await page.evaluate(() => ({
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
  }));
  out.app.initial = initial;

  const results = [];
  const visibleTools = await page.evaluate(() => [...document.querySelectorAll("#tools-nav .nav-item")]
    .filter((b) => { const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return r.width && r.height && cs.display !== "none" && cs.visibility !== "hidden"; })
    .map((b) => b.dataset.tool));
  console.log("tools visibles:", visibleTools.length, visibleTools.join(", "));
  for (const toolId of visibleTools) {
    const btn = page.locator(`#tools-nav .nav-item[data-tool="${toolId}"]:visible`).first();
    const name = (await btn.textContent()).trim();
    console.log(`tool ${visibleTools.indexOf(toolId) + 1}/${visibleTools.length}: ${name}`);
    try {
      await btn.click();
      await page.waitForTimeout(700);
      const state = await page.evaluate(() => ({
        moduleVisible: !document.querySelector("#module")?.hidden,
        records: document.querySelector("#record-count")?.textContent?.trim(),
        message: document.querySelector("#module-message")?.textContent?.trim(),
      }));
      results.push({ name, ...state });
    } catch (e) {
      results.push({ name, error: e.message.split("\n")[0] });
    }
  }

  // navegación de cuenta
  const account = [];
  for (const sel of ["#team-nav", "#history-nav", "#billing-nav", "#appearance-nav", "#migration-nav"]) {
    const el = page.locator(sel);
    if (await el.count() === 0) continue;
    if (await el.isHidden()) { account.push({ sel, skipped: "hidden" }); continue; }
    try {
      await el.click();
      await page.waitForTimeout(700);
      const visible = await page.evaluate((s) => {
        const map = {
          "#team-nav": "#team", "#history-nav": "#history", "#billing-nav": "#billing",
          "#appearance-nav": "#appearance", "#migration-nav": "#migration",
        };
        return !document.querySelector(map[s])?.hidden;
      }, sel);
      account.push({ sel, sectionVisible: visible });
    } catch (e) {
      account.push({ sel, error: e.message.split("\n")[0] });
    }
  }

  // formulario de registro
  let form = { exists: false, opened: false, saved: null };
  try {
    form.exists = await page.locator("#record-dialog").count() > 0;
    if (form.exists) {
      await page.locator("#add-record").click();
      await page.waitForTimeout(400);
      form.opened = await page.locator("#record-dialog").evaluate((d) => d.open);
      if (form.opened) {
        await page.fill("#record-title", "QA 30/12 validación");
        await page.locator("#record-form button[type=submit]").click();
        await page.waitForTimeout(1200);
        form.saved = await page.locator("#record-count").textContent();
      }
    }
  } catch (e) {
    form.error = e.message.split("\n")[0];
  }

  out.app.tools = results;
  out.app.account = account;
  out.app.form = form;
  out.app.errors = summarizeErrors(errors);
  out.app.failedRequests = [...new Set(failed)].slice(0, 30);
  await context.close();
}

// ---------- MADRE ----------
{
  const { context, page, errors, failed } = await makePage();
  await page.goto(BASE + "/madre/app.html?demo=1", { waitUntil: "networkidle" });
  await page.waitForTimeout(3000);
  const initial = await page.evaluate(() => ({
    consoleHidden: document.querySelector("#console")?.hidden ?? null,
    loginHidden: document.querySelector("#login")?.hidden ?? null,
    h1: document.querySelector("#madre-h1")?.textContent?.trim(),
    views: [...document.querySelectorAll("[data-view]")].map((b) => b.dataset.view),
  }));
  out.madre.initial = initial;

  const views = ["overview", "companies", "notifications", "billing", "create", "catalog", "audit", "detail", "appearance"];
  const results = [];
  for (const v of views) {
    console.log("madre view:", v);
    try {
      await page.locator(`[data-view="${v}"]`).first().click();
      await page.waitForTimeout(900);
      const state = await page.evaluate((v) => {
        const sec = document.querySelector("#view-" + v);
        return {
          sectionExists: !!sec,
          visible: sec ? !sec.hidden : null,
          h1: document.querySelector("#madre-h1")?.textContent?.trim().slice(0, 120),
        };
      }, v);
      results.push({ view: v, ...state });
    } catch (e) {
      results.push({ view: v, error: e.message.split("\n")[0] });
    }
  }
  out.madre.views = results;
  out.madre.errors = summarizeErrors(errors);
  out.madre.failedRequests = [...new Set(failed)].slice(0, 30);
  await context.close();
}

await browser.close();
console.log(JSON.stringify(out, null, 2));