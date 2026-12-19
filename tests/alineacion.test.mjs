// Pase de alineación tipográfica (2026-12-19, Julio: «ajusta y alinea
// correctamente los textos»): contratos para que no se revierta en silencio.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('alineación: KPI con etiqueta de altura fija y número tabular',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('PASE DE ALINEACIÓN'));
 assert.ok(pass.length>0,'existe la sección de alineación');
 assert.match(pass,/\.stat-label\{[^}]*min-height:32px/,
  'etiqueta KPI de dos líneas fijas: el número cae en la misma base');
 assert.match(pass,/\.stat-number\{font-variant-numeric:tabular-nums/,
  'cifras KPI tabulares');
 assert.match(pass,/th,td\{font-variant-numeric:tabular-nums/,
  'tablas con cifras tabulares');
});

test('alineación: sidebar una línea y tarjeta de módulo con categoría abajo',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('PASE DE ALINEACIÓN'));
 assert.match(pass,/\.nav-group-summary span[^{]*\{white-space:nowrap/,
  'grupo del sidebar sin salto de línea (Recursos Humanos)');
 assert.match(pass,/\.module-card small\{margin-top:auto/,
  'categoría de la tarjeta siempre en la misma línea');
 assert.match(pass,/h1,h2,h3[^{]*\{text-wrap:balance\}/,'títulos sin huérfanos');
});

test('alineación pública: párrafos parejos y botones del hero parejos',async()=>{
 const css=await read('assets/styles.css');
 const pass=css.slice(css.indexOf('Alineación tipográfica'));
 assert.ok(pass.length>0,'existe la sección pública de alineación');
 assert.match(pass,/text-align:justify;hyphens:auto/,
  'párrafos largos justificados sin pegarse a los bordes');
 assert.match(pass,/\.hero__cta \.btn\{width:100%/,
  'botones del hero del mismo ancho en móvil');
});
