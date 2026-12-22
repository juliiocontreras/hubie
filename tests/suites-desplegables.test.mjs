import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (p) => readFileSync(new URL('../' + p, import.meta.url), 'utf8');

test('logo público más pequeño (148 escritorio, 116 móvil)', () => {
  for (const css of ['assets/navigation.css', 'assets/styles.css']) {
    const t = read(css);
    assert.match(t, /\.hubie-brand img\{[^}]*width:148px/);
    assert.match(t, /\.hubie-brand img\{width:116px\}/);
    assert.doesNotMatch(t, /\.hubie-brand img\{[^}]*width:176px/);
  }
  assert.match(read('assets/navigation.js'), /width="148" height="39"/);
});

test('texto público nunca justificado', () => {
  assert.doesNotMatch(read('assets/styles.css'), /text-align:\s*justify/);
});

test('tools solo dentro de cada suite desplegada', () => {
  // Menú y pie sin catálogo suelto de tools
  for (const f of ['assets/navigation.js', 'server.mjs', 'worker/src/enhance.mjs']) {
    assert.doesNotMatch(read(f), /tools\.html/, f);
  }
  // tools.html redirige a Suites y sale del sitemap
  const tools = read('tools.html');
  assert.match(tools, /noindex/);
  assert.match(tools, /url=\/suite\.html/);
  assert.doesNotMatch(read('sitemap.xml'), /tools\.html/);
  // La suite desplegada lista tools con descripción y sin precio por tool
  const explorer = read('assets/suite-explorer.js');
  assert.match(explorer, /aria-expanded/);
  assert.match(explorer, /hc-suite__detail/);
  assert.match(explorer, /Incluye el Core/);
  assert.match(explorer, /Para tu giro/);
  assert.doesNotMatch(explorer, /money\(t\.price\)/);
  // Cotizador por suite: sin lista ni precios por herramienta
  assert.doesNotMatch(read('precios.html'), /Añade herramientas|tools-price|chosen-tools/);
  assert.doesNotMatch(read('assets/quote.js'), /tools-price|chosen-tools|money\(t\.price\)/);
});
