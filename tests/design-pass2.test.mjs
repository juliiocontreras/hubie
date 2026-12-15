// Design pass 2 (2026-12-15, orden de Julio: «continua con el upgrade al
// diseño»): el contenido principal al nivel del sidebar nuevo. Contratos
// de estilo para que el pase no se revierta en silencio.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('contenido: fondo sereno sin lavado rosa y tarjetas blancas sólidas',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('DESIGN PASS 2'));
 assert.ok(pass.length>0,'existe la sección DESIGN PASS 2');
 assert.match(pass,/--bg-card:#fff/,'tarjeta blanca sólida, sin cristal pesado');
 assert.match(pass,/\.card,\.card-soft,\.stat,\.module-card[^}]*background:#fff/,
  'superficies blancas con un borde y una sombra');
 assert.match(pass,/\.workspace::before,\.workspace::after\{display:none\}/,
  'sin resplandores flotantes sobre el contenido');
});

test('contenido: encabezado de vista firme y topline en una fila',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('DESIGN PASS 2'));
 assert.match(pass,/\.page-head h1[^{]*\{font-size:clamp\(28px,2\.7vw,40px\)/,
  'H1 de vista sin tamaño de cartel');
 assert.match(pass,/\.topline\{flex-wrap:nowrap/,'topline en una fila en escritorio');
 const search=await read('assets/search.css');
 assert.match(search,/\.bell-btn>span:nth-of-type\(2\)\{display:none\}/,
  'en móvil la campana va solo con icono, sin apilar rectángulos');
});

test('contenido: KPIs sin mancha, módulos que respiran, botones pastilla 44px',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('DESIGN PASS 2'));
 assert.match(pass,/\.stat::before\{display:none\}/,'KPI sin mancha rosa');
 assert.match(pass,/\.stat-label::before\{[^}]*var\(--grad-brand\)/,
  'etiqueta KPI con tick de gradiente de marca');
 assert.match(pass,/\.module-grid\{grid-template-columns:repeat\(auto-fill,minmax\(248px,1fr\)\)/,
  'rejilla de módulos que respira');
 assert.match(pass,/\.btn\{min-height:44px/,'botón pastilla uniforme de 44px');
 assert.match(pass,/\.btn-primary\{[^}]*background:var\(--grad-brand\)/,
  'primaria con gradiente de marca (no se pierde tras la secundaria)');
});

test('contenido: primeros pasos como filas y diálogo con fondo suave',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const pass=css.slice(css.indexOf('DESIGN PASS 2'));
 assert.match(pass,/\.section \.onb-step\+.onb-step\{border-top:1px solid/,
  'pasos separados por divisor, sin cajas tintadas anidadas');
 assert.match(pass,/dialog::backdrop\{[^}]*backdrop-filter:blur\(4px\)/,
  'diálogo con fondo tinta suave desenfocado');
 assert.match(pass,/@media\(prefers-reduced-motion:reduce\)/,
  'movimiento reducido respetado en el pase');
});
