import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const read = (p) => readFile(new URL(p, import.meta.url), 'utf8');
const readJson = async (p) => JSON.parse(await read(p));

const iconsFor = async (manifest) => {
  const m = await readJson(manifest);
  assert.ok(Array.isArray(m.icons), `${manifest}: sin array icons`);
  return m.icons;
};

const pngSize = (buf) => {
  // IHDR: ancho y alto en bytes 16-23 (big endian)
  return {width: buf.readUInt32BE(16), height: buf.readUInt32BE(20)};
};

test('PWA: Madre y App declaran íconos 192 y 512 en PNG', async () => {
  for (const manifest of ['../madre/manifest.webmanifest', '../app/manifest.webmanifest']) {
    const icons = await iconsFor(manifest);
    const png = icons.filter(i => i.type === 'image/png');
    const sizes = png.map(i => i.sizes).sort();
    assert.deepEqual(sizes, ['192x192', '512x512'], `${manifest}: faltan íconos PNG 192/512`);
    for (const i of png) {
      assert.equal(i.purpose, 'any', `${manifest}: ${i.sizes} debe ser purpose=any`);
      assert.ok(i.src.startsWith('/assets/icon-'), `${manifest}: src inesperado ${i.src}`);
    }
  }
});

test('PWA: los archivos de ícono existen con las dimensiones declaradas', async () => {
  for (const [file, size] of [['../assets/icon-192.png', 192], ['../assets/icon-512.png', 512]]) {
    const buf = await readFile(new URL(file, import.meta.url));
    assert.deepEqual(pngSize(buf), {width: size, height: size}, `${file}: dimensiones incorrectas`);
  }
});

const precacheFiles = async (sw) => {
  const text = await read(sw);
  const match = text.match(/const FILES=\[([\s\S]*?)\];/);
  assert.ok(match, `${sw}: no se encontró el array FILES`);
  return [...match[1].matchAll(/'([^']+)'/g)].map(m => m[1]);
};

test('PWA: el precache usa WebP y los íconos PNG, y no arrastra el PNG de 207 KB', async () => {
  for (const sw of ['../madre/sw.js', '../app/sw.js']) {
    const files = await precacheFiles(sw);
    assert.ok(files.includes('/assets/hubie-logo-official.webp'), `${sw}: falta el WebP en el precache`);
    assert.ok(files.includes('/assets/icon-192.png'), `${sw}: falta icon-192 en el precache`);
    assert.ok(files.includes('/assets/icon-512.png'), `${sw}: falta icon-512 en el precache`);
    assert.ok(!files.includes('/assets/hubie-logo-official.png'), `${sw}: sigue precacheando el PNG pesado`);
  }
});

test('PWA: el cliente usa <picture> con WebP y fallback PNG', async () => {
  const html = await read('../app/index.html');
  const pictures = html.match(/<picture><source srcset="\/assets\/hubie-logo-official\.webp" type="image\/webp"><img[^>]*hubie-logo-official\.png[^>]*><\/picture>/g) || [];
  assert.equal(pictures.length, 2, 'app/index.html: se esperan 2 <picture> WebP + fallback PNG');
});

test('PWA: el backend de demo no se precachea y todos los paths existen', async () => {
  for (const sw of ['../madre/sw.js', '../app/sw.js']) {
    const files = await precacheFiles(sw);
    assert.ok(!files.includes('/assets/demo-backend.js'), `${sw}: demo-backend no debe precachearse (289 KB)`);
    assert.ok(files.some(f => f.endsWith('admin-console.js') || f.endsWith('app-console.js')), `${sw}: falta el JS principal`);
    assert.equal(new Set(files).size, files.length, `${sw}: rutas duplicadas en el precache`);
    for (const f of files) {
      const url = new URL('../' + f.replace(/^\//, ''), import.meta.url);
      await assert.doesNotReject(readFile(url), `${sw}: path inexistente en precache: ${f}`);
    }
  }
});
