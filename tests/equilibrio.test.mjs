// Equilibrio visual del texto (2026-12-19, Julio: «no hay un balance
// o equilibrio visual del texto»): escala corta, apoyo ligero y
// tarjetas al tamaño de su contenido en la Vista general fusionada.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('equilibrio: escala corta y texto de apoyo ligero',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('EQUILIBRIO VISUAL'));
 assert.ok(pass.length>0,'existe la sección de equilibrio');
 assert.match(pass,/\.page-head h1\{font-size:clamp\(27px,2\.4vw,34px\)/,
  'título contenido, no cartel');
 assert.match(pass,/\.help,\.subline\{font-weight:400\}/,
  'el apoyo no compite en negrita con el título');
 assert.match(pass,/\.stat\{min-height:0/,'KPI sin altura muerta');
 assert.match(pass,/\.stat-number\{font-size:27px/,'número KPI en escala');
});

test('equilibrio: dashboard repartido en dos columnas',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('EQUILIBRIO VISUAL'));
 assert.match(pass,/#home-dashboard\{display:grid;grid-template-columns:1fr 1fr/,
  'Meta y Tienda lado a lado, no rectángulos a todo ancho');
 assert.match(pass,/#home-dashboard>\.stack\{[^}]*grid-template-columns:1fr 1fr/,
  'serie semanal en dos columnas, no muro de filas');
 assert.match(pass,/#home-dashboard>\.cards \.stat:last-child\{grid-column:1\/-1\}/,
  'en móvil el séptimo KPI cierra la rejilla sin hueco');
});

test('equilibrio móvil: tarjetas al tamaño de su texto, solo bajo 760px',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('EQUILIBRIO MÓVIL'));
 assert.ok(pass.length>0,'existe la sección de equilibrio móvil');
 assert.match(pass,/@media\(max-width:760px\)/,'solo móvil, escritorio intacto');
 assert.match(pass,/#home-dashboard \.stat-label\{margin:0/,
  'KPI sin márgenes de párrafo que inflen la tarjeta');
 assert.match(pass,/\.module-grid\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)/,
  'módulos en dos columnas en móvil');
 assert.match(pass,/#home-dashboard>\.stack \.line\+\.line\{border-top/,
  'serie semanal como filas con divisor, no píldoras');
});

test('equilibrio formularios T007: KPI compactos y fila de campo alineada',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('FORMULARIOS PERSONALIZADOS T007'));
 assert.ok(pass.length>0,'existe la sección de formularios');
 assert.match(pass,/\.forms-stats\{grid-template-columns:repeat\(auto-fit,minmax\(150px,210px\)\)/,
  'KPI al tamaño de su contenido, no mitades vacías');
 assert.match(pass,/\.forms-field-row\{display:grid;grid-template-columns:minmax\(0,1\.4fr\) 170px/,
  'etiqueta, tipo, opciones, obligatorio y quitar en una línea');
 assert.match(pass,/\.forms-add-field,\.forms-save,\.forms-send\{justify-self:start/,
  'botones sin estirar a todo ancho en escritorio');
 assert.match(pass,/\.forms-answer\{display:grid;grid-template-columns:1fr 1fr/,
  'respuestas en dos columnas parejas');
 const js=await read('assets/operational-forms.js');
 assert.match(js,/forms-field-row/,'la fila del constructor lleva su clase');
 assert.match(js,/' formulario':' formularios'/,'conteo en singular cuando es uno');
});

test('arranque de texto: página alineada con el interior de las tarjetas',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('ARRANQUE DE TEXTO'));
 assert.ok(pass.length>0,'existe la sección de arranque');
 assert.match(pass,/:root\{--page-text-inset:18px\}/,'respiro de tarjeta en escritorio');
 assert.match(pass,/\.page-head\{padding-left:var\(--page-text-inset\)\}/,
  'eyebrow, H1 y subtítulo arrancan con el texto interior');
 assert.match(pass,/\.topline \.breadcrumb\{padding-left:var\(--page-text-inset\)\}/,
  'breadcrumb en la misma línea');
 assert.match(pass,/@media\(max-width:760px\)\{\s*:root\{--page-text-inset:16px\}/,
  'en móvil el respiro es el padding móvil de tarjeta');
});
