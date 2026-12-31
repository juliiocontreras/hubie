import { spawn } from 'node:child_process';
import { chromium } from 'playwright';

const PORT = 8833;
const BASE = `http://localhost:${PORT}`;
const server = spawn('node', ['server.mjs'], { cwd: process.cwd(), env: { ...process.env, PORT: String(PORT) }, stdio: ['ignore', 'pipe', 'pipe'] });
let log = '';
server.stdout.on('data', d => { log += d; });
server.stderr.on('data', d => { log += d; });
const kill = () => { try { server.kill('SIGTERM'); } catch {} };

const wait = async (url, ms = 20000) => {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try { const r = await fetch(url, { signal: AbortSignal.timeout(2000) }); if (r.status < 500) return r.status; } catch {}
    await new Promise(r => setTimeout(r, 300));
  }
  return null;
};

const RUTAS = [
  ['/', 'marketing'],
  ['/madre/', 'shell Madre'],
  ['/madre/app.html?demo=1', 'shell Madre demo'],
  ['/app/', 'shell App'],
  ['/app/?demo=1', 'shell App demo'],
  ['/encuesta/', 'encuesta'],
  ['/auth/configuracion.html', 'configuración'],
  ['/admin.html', 'admin'],
  ['/portal.html', 'portal'],
  ['/robots.txt', 'robots.txt'],
  ['/sitemap.xml', 'sitemap.xml'],
  ['/madre/manifest.webmanifest', 'manifest Madre'],
  ['/app/manifest.webmanifest', 'manifest App'],
  ['/app/sw.js', 'service worker App'],
  ['/madre/sw.js', 'service worker Madre'],
  ['/assets/icon-192.png', 'icono 192'],
  ['/assets/favicon.svg', 'favicon'],
];

try {
  if (await wait(`${BASE}/madre/app.html`) !== 200) { console.log('server no arrancó:\n' + log.slice(-2000)); process.exit(1); }
  if (!log.includes(`listening on ${PORT}`)) {
    console.log('el servidor no responde como el propio proceso (posible puerto ocupado). log:\n' + log.slice(-2000));
    process.exit(1);
  }
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const errores = [];
  page.on('console', m => { if (m.type() === 'error') errores.push(`console: ${m.text()}`); });
  page.on('pageerror', e => errores.push(`pageerror: ${e.message}`));
  page.on('response', r => { if (r.status() >= 400) { try { fallosRes.push(`${r.status()} ${new URL(r.url()).pathname}`); } catch { fallosRes.push(`${r.status()} ${r.url()}`); } } });
  const fallosRes = [];

  console.log('=== RUTAS (navegador real, 1440×900) ===');
  let fallos = 0;
  const noHtml = /\.(txt|xml|webmanifest|js|png|svg|ico)$/;
  for (const [path, nombre] of RUTAS) {
    let st;
    if (noHtml.test(path)) {
      st = (await page.request.get(`${BASE}${path}`)).status();
    } else {
      const r = await page.goto(`${BASE}${path}`, { waitUntil: 'domcontentloaded', timeout: 20000 }).catch(e => ({ status: 0 }));
      st = typeof r.status === 'function' ? r.status() : r.status;
    }
    const ok = st === 200;
    if (!ok) fallos++;
    console.log(`${ok ? '200' : String(st).padEnd(4)}  ${path.padEnd(34)} ${nombre}${ok ? '' : '   <-- FALLO'}`);
  }

  await page.goto(`${BASE}/madre/app.html?demo=1`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(2500);
  const madre = await page.evaluate(() => ({
    titulo: document.title,
    vistas: document.querySelectorAll('[data-view]').length,
    paneles: document.querySelectorAll('main [class*="view"], .view-panel').length,
  }));
  console.log('\nMadre demo:', JSON.stringify(madre));

  await page.goto(`${BASE}/app/?demo=1`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(3000);
  const app = await page.evaluate(() => ({
    titulo: document.title,
    tarjetasModulo: document.querySelectorAll('#module-cards [data-tool-id], .module-card').length,
    itemsNav: document.querySelectorAll('.nav-item').length,
    loginVisible: !!document.querySelector('.login-page:not([hidden])'),
  }));
  console.log('App demo:', JSON.stringify(app));

  console.log('\n=== RESPUESTAS >=400 ===');
  const realmenteFallos = fallosRes.filter(x => !/503 \/api\/app\/organizations$/.test(x));
  if (realmenteFallos.length) console.log(realmenteFallos.slice(0, 20).join('\n'));
  else console.log('ninguna (la 503 de /api/app/organizations es el modo demo sin base de datos)');
  if (realmenteFallos.length) fallos += realmenteFallos.length;
  const unicos = [...new Set(errores)].filter(t => !/503|\/api\/app\/organizations/.test(t));
  console.log(unicos.length ? unicos.slice(0, 20).join('\n') : 'ninguno');
  if (unicos.length) fallos += unicos.length;

  await browser.close();
  console.log('\nRESULTADO:', fallos === 0 ? 'OK' : `REVISAR (${fallos})`);
  process.exitCode = fallos === 0 ? 0 : 1;
} catch (e) {
  console.log('FALLO:', e.message);
  console.log(log.slice(-2000));
  process.exitCode = 1;
} finally {
  kill();
}
