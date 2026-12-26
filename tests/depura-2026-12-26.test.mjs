import test from 'node:test';
import assert from 'node:assert/strict';
import {access, readFile} from 'node:fs/promises';

// Depuración 2026-12-26: lo borrado no vuelve y las capas públicas
// no traen clases de generaciones anteriores (hx-*, orbit, pillar…).
const GONE = [
 'assets/experience.css',
 'assets/scene-branding.svg',
 'assets/scene-marketing.svg',
 'assets/scene-tools.svg',
 'assets/hubie-product-preview.svg'
];
test('archivos sin referencias eliminados', async () => {
 for (const f of GONE) await assert.rejects(access(f), f + ' no debe existir');
});
test('capas públicas sin clases muertas', async () => {
 for (const f of ['assets/public.css','assets/estandar.css','assets/navigation.css','assets/compact.css','assets/styles.css']) {
  const css = await readFile(f, 'utf8');
  assert.doesNotMatch(css, /\.hx-|\.hubie-experience|\.orbit|\.pillar|\.branch-card|\.laptop|\.hc-home-visual|\.hc-image-story/, f);
 }
});
