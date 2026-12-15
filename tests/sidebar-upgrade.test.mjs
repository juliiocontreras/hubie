// Upgrade del panel izquierdo (2026-12-14, orden de Julio): contratos de
// estructura y estilo del sidebar compartido por PWA cliente y Madre.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');

test('sidebar: marca fija, centro desplazable y cuenta fija en cliente y Madre',async()=>{
 for(const page of ['app/index.html','madre/app.html']){
  const html=await read(page);
  for(const cls of ['sidebar-head','sidebar-scroll','sidebar-foot'])
   assert.ok(html.includes(cls),page+' sin '+cls);
  assert.ok(html.indexOf('sidebar-head')<html.indexOf('sidebar-scroll'),page+': head antes que scroll');
  assert.ok(html.indexOf('sidebar-scroll')<html.indexOf('sidebar-foot'),page+': scroll antes que foot');
 }
 const app=await read('app/index.html');
 assert.ok(!app.includes('Herramientas activas'),'etiqueta duplicada fuera');
 assert.ok(!app.includes('>Empresa</div>'),'etiqueta Empresa duplicada fuera');
 const madre=await read('madre/app.html');
 assert.ok(madre.includes('>Configuración</div>'),'Madre: segunda sección es Configuración');
});

test('sidebar: grupos sin caja, indicador activo y sin barra visible',async()=>{
 const css=await read('assets/pwa-navigation.css');
 const upgrade=css.slice(css.indexOf('SIDEBAR UPGRADE'));
 assert.match(upgrade,/\.nav-group\{border:0/,'grupo sin rectángulo con borde');
 assert.match(upgrade,/\.sidebar-scroll\{[^}]*overflow-y:auto/,'centro desplazable');
 assert.match(upgrade,/\.sidebar-scroll\{[^}]*scrollbar-width:none/,'sin barra visible');
 assert.match(upgrade,/mask-image:linear-gradient/,'desvanecido como señal de scroll');
 assert.match(upgrade,/\.nav-item\[aria-current="page"\]::before\{[^}]*linear-gradient\(180deg,var\(--brand-1\),var\(--brand-2\)\)/,
  'indicador activo con gradiente de marca');
 assert.match(upgrade,/\.nav-group\[open\]>\.nav-group-summary svg:last-child\{transform:rotate\(180deg\)\}/,
  'chevron gira 180° al abrir');
 assert.match(upgrade,/:focus-visible\{[^}]*outline:2px solid var\(--brand-2\)/,'foco visible');
 assert.match(upgrade,/@media\(prefers-reduced-motion:reduce\)/,'movimiento reducido respetado');
 assert.match(upgrade,/html\.sidebar-light \.sidebar \.brand img\.logo-official\{filter:none\}/,
  'logo oficial en tinta sobre preset claro');
});

test('sidebar: icono propio por categoría y midnight en clave de marca',async()=>{
 const js=await read('assets/app-console.js');
 assert.match(js,/groupIcons=\{'Core':'grid','Clientes':'users','Operación':'columns','Inventario':'warehouse'/);
 assert.match(js,/'Finanzas':'wallet','Analítica':'chart','Recursos Humanos':'academy','Marketing':'send'/);
 const refined=await read('assets/pwa-refined.css');
 const midnight=refined.slice(refined.indexOf('[data-sidebar-preset="midnight"]'));
 assert.ok(!midnight.slice(0,300).includes('#173b60'),'midnight ya no es azul marino');
 assert.match(midnight.slice(0,300),/#2b1d6e/,'midnight tinta con morado');
});
