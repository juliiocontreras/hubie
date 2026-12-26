// Design pass 3 (2026-12-15, orden de Julio: «Continua»): entrada,
// Mi cuenta, subtítulo propio por tool y páginas públicas al nivel
// del sidebar y el contenido nuevo. Contratos para que no se revierta.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('subtítulo propio por tool desde el catálogo, sin texto genérico',async()=>{
 const catalog=JSON.parse(await read('assets/catalog.json'));
 assert.equal(catalog.tools.length,41);
 for(const tool of catalog.tools){
  assert.ok(typeof tool.description==='string'&&tool.description.length>=20,
   tool.id+' trae descripción propia');
  assert.ok(tool.description.length<=110,tool.id+' descripción de una línea');
 }
 const descriptions=new Set(catalog.tools.map(t=>t.description));
 assert.equal(descriptions.size,41,'ninguna descripción se repite');
 const consoleJs=await read('assets/app-console.js');
 assert.match(consoleJs,/head\(tool\.name,tool\.description\|\|/,
  'el encabezado de la tool usa su descripción del catálogo');
 assert.doesNotMatch(consoleJs,/Información exclusiva de/,
  'fuera el subtítulo genérico repetido en las 41 tools');
});

test('entrada: tarjeta centrada, eyebrow en su línea y botones parejos',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('DESIGN PASS 3'));
 assert.ok(pass.length>0,'existe la sección DESIGN PASS 3');
 assert.match(pass,/\.login-page\{display:grid;place-items:center;min-height:100dvh/,
  'login centrado sobre el fondo sereno');
 assert.match(pass,/\.login-page \.eyebrow\{display:block/,
  'eyebrow en su propia línea, no pegado al logo');
 assert.match(pass,/\.login-page \.toolbar \.btn\{width:100%;min-height:50px/,
  'botones de entrada pastilla de ancho parejo');
 const invite=await read('invitacion.html');
 assert.match(invite,/pwa-navigation\.css/,'invitación en la misma familia visual');
});

test('Mi cuenta: filas con divisor y un solo ítem activo en el sidebar',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('DESIGN PASS 3'));
 assert.match(pass,/#billing-details \.aurora-row\+.aurora-row[^{]*\{[^}]*border-top:1px solid/,
  'suscripción como filas con divisor, sin rectángulos anidados');
 assert.match(pass,/input\[type=file\]::file-selector-button\{[^}]*border-radius:999px/,
  'selector de archivo en pastilla (Fondos y migración)');
 const consoleJs=await read('assets/app-console.js');
 assert.match(consoleJs,/function clearNav\(\)\{document\.querySelectorAll\('\.sidebar \[aria-current\]'\)/,
  'cada vista limpia el activo anterior antes de marcar el suyo');
 assert.ok((consoleJs.match(/clearNav\(\);/g)||[]).length>=8,
  'todas las vistas de Mi cuenta y tools limpian el activo');
});

test('públicas: fondo sereno, tarjetas sólidas y cotizador parejo',async()=>{
 const styles=await read('assets/styles.css');
 const pass=styles.slice(styles.indexOf('DESIGN PASS 3'));
 assert.ok(pass.length>0,'existe la sección DESIGN PASS 3 pública');
 assert.match(pass,/\.rama,\.svc-card,\.tool,\.step,\.form,\.mock\{[^}]*background:#fff[^}]*backdrop-filter:none/,
  'tarjetas públicas blanco sólido, sin cristal pesado');
 const compact=await read('assets/compact.css');
 const quote=compact.slice(compact.indexOf('DESIGN PASS 3'));
 assert.match(quote,/\.hc-quote__summary \.field input\{[^}]*border-radius:999px/,
  'correo del cotizador en pastilla, no input nativo');
 assert.match(quote,/\.hc-quote__summary \.hc-cta[^{]*\{width:100%/,
  'botones del resumen de ancho parejo');
 const tools=await read('tools.html');
 assert.doesNotMatch(tools,/#1769d6/,'sin enlace azul');
 assert.match(tools,/url=\/suite\.html/,
  'tools solo dentro de cada suite: tools.html redirige a Suites');
});
