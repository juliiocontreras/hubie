import { chromium } from 'playwright';

const BASE = 'http://localhost:8787';
const browser = await chromium.launch({ headless: true });
const out = { madre: [], app: [], errores: [] };

async function newPage() {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERROR: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE: ' + m.text()); });
  return { ctx, page, errs };
}

// ---------- MADRE ----------
{
  const { ctx, page, errs } = await newPage();
  const resp = await page.goto(`${BASE}/madre/app.html?demo=1`, { waitUntil: 'domcontentloaded', timeout: 20000 }).catch(e => ({ status: 0, failed: e.message }));
  await page.waitForTimeout(1500);
  const views = await page.evaluate(() => [...document.querySelectorAll('.sidebar [data-view]')].map(b => b.dataset.view));
  out.madre.push({ url: '/madre/app.html?demo=1', status: resp.status || 0, views });
  for (const v of [...new Set(views)]) {
    await page.locator(`.sidebar [data-view="${v}"]`).first().click({ timeout: 4000 }).catch(e => errs.push('click ' + v + ': ' + e.message));
    await page.waitForTimeout(500);
    const state = await page.evaluate(v => {
      const sec = document.querySelector('#view-' + v);
      const h1 = document.querySelector('#madre-h1');
      return {
        visible: sec ? !sec.hidden : null,
        h1: h1 ? h1.textContent.trim().replace(/\s+/g, ' ').slice(0, 100) : null,
        textLen: sec ? (sec.innerText || '').length : 0,
        active: document.querySelector('.sidebar [aria-current="page"]')?.dataset.view || null,
      };
    }, v);
    out.madre.push({ view: v, ...state });
  }
  out.errores.push(...errs);
  await ctx.close();
}

// ---------- APP (módulos dinámicos) ----------
{
  const { ctx, page, errs } = await newPage();
  const resp = await page.goto(`${BASE}/app/?demo=1`, { waitUntil: 'domcontentloaded', timeout: 20000 }).catch(e => ({ status: 0, failed: e.message }));
  await page.waitForTimeout(1500);
  await page.evaluate(() => document.querySelectorAll('#tools-nav details.nav-group').forEach(d => { d.open = true; }));
  const tools = await page.evaluate(() => [...document.querySelectorAll('#tools-nav .nav-item[data-tool]')].map(b => ({ id: b.dataset.tool, label: b.textContent.trim().replace(/\s+/g, ' ').slice(0, 60) })));
  out.app.push({ url: '/app/?demo=1', status: resp.status || 0, toolCount: tools.length });
  for (const t of tools) {
    await page.locator(`#tools-nav .nav-item[data-tool="${t.id}"]`).first().evaluate(el => el.click()).catch(e => errs.push('click ' + t.id + ': ' + e.message));
    await page.waitForTimeout(350);
    const state = await page.evaluate(id => {
      const mod = document.getElementById('module');
      const note = document.getElementById('notifications-view');
      const h2 = mod ? mod.querySelector('h2') : null;
      const msg = document.getElementById('module-message');
      return {
        moduleVisible: mod ? !mod.hidden : null,
        notificationsVisible: note ? !note.hidden : null,
        textLen: mod ? (mod.innerText || '').length : 0,
        noteTextLen: note ? (note.innerText || '').length : 0,
        h2: h2 ? h2.textContent.trim().replace(/\s+/g, ' ').slice(0, 100) : null,
        msg: msg ? msg.textContent.trim().replace(/\s+/g, ' ').slice(0, 140) : '',
        records: document.querySelectorAll('#record-list .record-row, #record-list tr, #record-list li').length,
      };
    }, t.id);
    out.app.push({ tool: t.id, label: t.label, ...state });
  }
  out.errores.push(...errs);
  await ctx.close();
}

await browser.close();
const badMadre = out.madre.filter(r => r.view && (r.visible !== true || !r.h1 || r.textLen < 50));
const badApp = out.app.filter(r => r.tool && ((r.moduleVisible !== true && r.notificationsVisible !== true) || (r.moduleVisible ? r.textLen < 100 : r.noteTextLen < 200)));
out.resumen = { madre: { total: out.madre.length - 1, problemas: badMadre.length }, app: { tools: out.app.length - 1, problemas: badApp.length }, errores: [...new Set(out.errores)].slice(0, 20) };
console.log(JSON.stringify(out, null, 2));
