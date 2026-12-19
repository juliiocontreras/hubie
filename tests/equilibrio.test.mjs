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
