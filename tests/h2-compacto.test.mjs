// H2 compacto (2026-12-19, Julio: «el h2 de la pantalla es muy
// extenso y esta muy separado»): un paso menos de tamaño, medida
// corta y separación cercana a su contenido, públicas y app.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('h2 compacto públicas: tamaño, medida y separación',async()=>{
 const css=await read('assets/navigation.css');
 const pass=css.slice(css.indexOf('H2 COMPACTO'));
 assert.ok(pass.length>0,'existe la sección H2 compacto pública');
 assert.match(pass,/font-size:clamp\(23px,2\.4vw,30px\)/,
  'H2 público 30/23px, no 38/26');
 assert.match(pass,/max-width:28ch/,
  'medida corta: el H2 no se extiende a todo lo ancho');
 assert.match(pass,/section\{padding:48px 0\}/,
  'secciones 48px, no 72px de separación');
 assert.match(pass,/\.section-head\{max-width:600px;margin-bottom:24px\}/,
  'encabezado pegado a su contenido');
 assert.match(pass,/section\{padding:36px 0\}/,
  'en móvil secciones 36px, no 52px');
});

test('h2 compacto app/Madre: sección cercana a su contenido',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('H2 COMPACTO'));
 assert.ok(pass.length>0,'existe la sección H2 compacto de app');
 assert.match(pass,/\.section>h2,\.section \.card-title h2\{font-size:18px/,
  'H2 de sección 18px');
 assert.match(pass,/\.section\{margin-top:14px;gap:10px\}/,
  'secciones acercadas a su contenido');
 assert.match(pass,/h2\{font-size:clamp\(18px,1\.4vw,20px\);line-height:1\.25/,
  'H2 genérico sin interlineado enorme');
});
