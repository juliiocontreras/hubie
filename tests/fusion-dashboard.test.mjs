import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// Fusión Vista general + C008 Dashboard (Julio 2026-12-19): una sola vista
// de inicio; C008 sale de la navegación pero sigue en el catálogo (Core
// incluido, $0) para Madre y permisos. La demo conserva las 41 tools
// habilitadas; visibles en tarjetas quedan 38 (sin C008, C010 ni C009 para owner).
const read=rel=>readFileSync(new URL('../'+rel,import.meta.url),'utf8');
const appHtml=read('app/index.html');
const appConsole=read('assets/app-console.js');
const dashboard=read('assets/operational-dashboard.js');
const catalog=JSON.parse(read('assets/catalog.json'));

test('C008 sigue en catálogo como Core incluido sin precio',()=>{
 const c008=catalog.tools.find(t=>t.id==='C008');
 assert.ok(c008,'C008 no se borra del catálogo');
 assert.equal(c008.included,true);
 assert.equal(c008.price,0);
 assert.equal(catalog.tools.length,41,'la demo sigue con 41 tools habilitadas');
});

test('C008 fuera de sidebar y tarjetas; su contenido vive en Vista general',()=>{
 assert.match(appConsole,/t\.id!=='C008'/);
 assert.match(appHtml,/id="home-dashboard-section"/);
 assert.match(appHtml,/id="home-dashboard"/);
 assert.doesNotMatch(appHtml,/id="home-kpis"/,'sin KPI duplicados del dashboard');
 assert.match(appConsole,/renderDashboard\(\{config:current,api,write,notice,host:dashHost/);
 // Si Madre desactivó C008 para la empresa, el bloque no se muestra.
 assert.match(appConsole,/config\.tools\.some\(t=>t\.id==='C008'\)/);
 assert.match(appConsole,/dashSection\.hidden=true/);
});

test('enlaces viejos a C008 aterrizan en la vista fusionada',()=>{
 assert.match(appConsole,/if\(id==='C008'\)return home\(\);/);
 assert.match(appConsole,/deepTool&&config\.tools\.some\(t=>t\.id===deepTool\)/);
});

test('renderDashboard acepta host del inicio y conserva modo módulo',()=>{
 assert.match(dashboard,/const host=ctx\.host\|\|document\.getElementById\('record-list'\)/);
 assert.match(dashboard,/ctx\.search\?\./);
});
