import { chromium } from "playwright";
const BASE = "http://localhost:10000";
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
await page.goto(BASE + "/app/?demo=1", { waitUntil: "domcontentloaded", timeout: 30000 });
await page.waitForTimeout(5000);
const info = await page.evaluate(() => {
  const btns = [...document.querySelectorAll("#tools-nav .nav-item")];
  return btns.map((b) => {
    const r = b.getBoundingClientRect();
    const cs = getComputedStyle(b);
    return {
      tool: b.dataset.tool,
      text: b.textContent.trim().slice(0, 40),
      visible: !!(r.width && r.height && cs.visibility !== "hidden" && cs.display !== "none"),
      w: Math.round(r.width), h: Math.round(r.height),
      display: cs.display, hidden: b.hidden, cls: b.className,
      top: Math.round(r.top), bottom: Math.round(r.bottom),
      scrollable: (() => { let p = b.parentElement; while (p && p !== document.body) { const s = getComputedStyle(p); if (s.overflowY === "auto" || s.overflowY === "scroll") return p.id || p.className; p = p.parentElement; } return null; })(),
    };
  });
});
console.log(JSON.stringify(info, null, 2));
await browser.close();