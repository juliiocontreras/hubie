import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const root = new URL('../', import.meta.url);
const read = path => readFile(new URL(path, root));
const readText = async path => (await read(path)).toString('utf8');
const implementation = await import('../assets/pwa-install.js').catch(() => ({}));
const setupPwaInstall = implementation.setupPwaInstall ?? (() => {});

function createHarness({platform = 'desktop', standalone = false} = {}) {
 const makeElement = () => ({
  hidden: false,
  open: false,
  listeners: {},
  addEventListener(type, callback) { this.listeners[type] = callback; },
  async click() { return this.listeners.click?.(); },
  showModal() { this.open = true; },
  close() { this.open = false; }
 });
 const buttons = [makeElement(), makeElement()];
 const elements = {
  'pwa-install-dialog': makeElement(),
  'pwa-install-ios': makeElement(),
  'pwa-install-android': makeElement(),
  'pwa-install-desktop': makeElement()
 };
 const document = {
  querySelectorAll(selector) { return selector === '[data-pwa-install]' ? buttons : []; },
  getElementById(id) { return elements[id] ?? null; }
 };
 const listeners = {};
 const window = {
  matchMedia: () => ({matches: standalone}),
  addEventListener(type, callback) { listeners[type] = callback; },
  emit(type, event) { return listeners[type]?.(event); }
 };
 const navigator = platform === 'ios'
  ? {userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)', platform: 'iPhone', maxTouchPoints: 1}
  : platform === 'android'
   ? {userAgent: 'Mozilla/5.0 (Linux; Android 15)', platform: 'Linux armv8l', maxTouchPoints: 1}
   : {userAgent: 'Mozilla/5.0 (X11; Linux x86_64)', platform: 'Linux x86_64', maxTouchPoints: 0};
 return {buttons, elements, window, document, navigator};
}

test('el manifiesto incluye iconos PNG instalables de 192 y 512 px, con 512 maskable', async () => {
 const manifest = JSON.parse(await readText('app/manifest.webmanifest'));
 const expected = [
  {name: 'pwa-icon-192.png', size: 192, purpose: 'any'},
  {name: 'pwa-icon-512.png', size: 512, purpose: 'any maskable'}
 ];
 for (const icon of expected) {
  const entry = manifest.icons.find(item => item.src === `/assets/${icon.name}`);
  assert.ok(entry, `falta ${icon.name} en el manifiesto`);
  assert.equal(entry.sizes, `${icon.size}x${icon.size}`);
  assert.equal(entry.type, 'image/png');
  assert.equal(entry.purpose, icon.purpose);
  const png = await read(`assets/${icon.name}`);
  assert.deepEqual([...png.subarray(0, 8)], [137, 80, 78, 71, 13, 10, 26, 10]);
  assert.equal(png.readUInt32BE(16), icon.size);
  assert.equal(png.readUInt32BE(20), icon.size);
 }
});

test('el app shell declara el acceso de instalación, la guía accesible y metadatos Apple', async () => {
 const html = await readText('app/index.html');
 assert.match(html, /apple-touch-icon/);
 assert.match(html, /apple-mobile-web-app-capable/);
 assert.match(html, /data-pwa-install/);
 assert.match(html, /id="pwa-install-dialog"/);
 assert.match(html, /id="pwa-install-ios"/);
 assert.match(html, /id="pwa-install-android"/);
 assert.match(html, /id="pwa-install-desktop"/);
 assert.match(html, /\/assets\/pwa-install\.js/);
});

test('el service worker cachea el flujo de instalación y los iconos en una caché nueva', async () => {
 const sw = await readText('app/sw.js');
 assert.match(sw, /hubie-client-pwa-surveys-v5/);
 for (const path of ['/assets/pwa-install.js', '/assets/pwa-icon-192.png', '/assets/pwa-icon-512.png', '/assets/apple-touch-icon.png']) {
  assert.ok(sw.includes(path), `falta precache de ${path}`);
 }
});

test('el Worker publica una copia idéntica del app shell, manifiesto, service worker e iconos', async () => {
 for (const path of [
  'app/index.html', 'app/manifest.webmanifest', 'app/sw.js',
  'assets/pwa-install.js', 'assets/pwa-icon-192.png', 'assets/pwa-icon-512.png', 'assets/apple-touch-icon.png'
 ]) {
  const source = await read(path).catch(() => null);
  assert.ok(source, `falta el recurso fuente: ${path}`);
  const published = await read(`worker/public/${path}`).catch(() => null);
  assert.ok(published, `falta el recurso publicado en Cloudflare: ${path}`);
  assert.deepEqual(source, published, `copia Cloudflare desactualizada: ${path}`);
 }
});

test('iOS sin prompt nativo abre instrucciones manuales de Añadir a inicio', async () => {
 const harness = createHarness({platform: 'ios'});
 setupPwaInstall(harness);
 await harness.buttons[0].click();
 assert.equal(harness.elements['pwa-install-dialog'].open, true);
 assert.equal(harness.elements['pwa-install-ios'].hidden, false);
 assert.equal(harness.elements['pwa-install-android'].hidden, true);
 assert.equal(harness.elements['pwa-install-desktop'].hidden, true);
});

test('el prompt nativo se invoca y la CTA se oculta tras instalar', async () => {
 const harness = createHarness({platform: 'android'});
 setupPwaInstall(harness);
 let prompted = 0;
 let prevented = false;
 harness.window.emit('beforeinstallprompt', {
  preventDefault() { prevented = true; },
  async prompt() { prompted++; },
  userChoice: Promise.resolve({outcome: 'accepted'})
 });
 await harness.buttons[0].click();
 assert.equal(prevented, true);
 assert.equal(prompted, 1);
 assert.deepEqual(harness.buttons.map(button => button.hidden), [true, true]);
});

test('la CTA no aparece cuando la PWA ya está en modo standalone', () => {
 const harness = createHarness({standalone: true});
 setupPwaInstall(harness);
 assert.deepEqual(harness.buttons.map(button => button.hidden), [true, true]);
});
