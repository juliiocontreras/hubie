// Upgrade general (2026-12-19, Julio: «dale un upgrade al diseño
// general del sitio, aplicando la corrección de las alineaciones
// de las letras»): KPI compactos en todas las tools, inset de
// página exacto sobre el texto interior y escala pública única.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('upgrade general app: KPI al tamaño de su contenido en todas las tools',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('UPGRADE GENERAL'));
 assert.ok(pass.length>0,'existe la sección de upgrade general');
 assert.match(pass,/\.stat-label\{margin:0;min-height:0\}/,
  'etiqueta KPI sin márgenes de párrafo ni altura muerta');
 assert.match(pass,/\.stat-number\{margin:auto 0 0/,
  'número KPI alineado abajo entre tarjetas');
 assert.match(pass,/:root\{--page-text-inset:23px\}/,
  'inset de página = padding de tarjeta 22 + borde');
 assert.match(pass,/\.card,\.card-soft\{padding-inline:22px\}/,
  'padding de tarjeta único para que el inset caiga exacto');
 assert.match(pass,/\.cards\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)/,
  'KPI en dos columnas en móvil, no a todo ancho');
});

test('upgrade general públicas: escala única y apoyo ligero',async()=>{
 const css=await read('assets/navigation.css');
 const pass=css.slice(css.indexOf('UPGRADE GENERAL'));
 assert.ok(pass.length>0,'existe la sección pública de upgrade general');
 assert.match(pass,/\.hero h1,\.hx-hero h1\{font-size:clamp\(34px,4\.2vw,52px\)/,
  'un solo tamaño de H1 hero en todas las públicas');
 assert.match(pass,/\.lead\{font-weight:400/,
  'el texto de apoyo no compite en negrita con el título');
});
