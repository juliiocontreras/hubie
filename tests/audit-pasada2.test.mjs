// Pasada 2 de la auditoría 2026-12-13: menores que quedaron anotados.
// T005 Kanban sin CSS de columnas ni feedback; T030 existencias en
// pantalla sin bajar tras vender; T031 KPI sin refrescar al crear periodo;
// Madre con estados inconsistentes, códigos crudos y H1 repetido.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createDemoStore} from '../assets/demo-backend.js';
import {catalog} from '../platform/catalog.mjs';

test('T005 Kanban: columnas con CSS propio, feedback y fuente legible',async()=>{
 const src=await readFile('assets/kanban-p2.js','utf8');
 assert.match(src,/\.kanban-columns\{display:flex/);
 assert.match(src,/scrollbar-width:none/);
 assert.match(src,/ctx\.notice\('Tablero «'\+name\+'» creado\.'\)/);
 assert.match(src,/SOURCE_LABELS/);
 assert.doesNotMatch(src,/'Fuente: '\+b\.sourceToolId/);
 assert.match(src,/Ver tableros/);
 assert.match(src,/Sin tarjetas/);
});

test('T030 POS: tras cobrar se recarga el catálogo (existencias al día)',async()=>{
 const src=await readFile('assets/operational-pos.js','utf8');
 const pay=src.slice(src.indexOf("ctx.notice('Venta '"));
 assert.match(pay,/await loadCatalog\(\);await loadDashboard\(\);/);
});

test('T031 Nómina: crear periodo refresca el KPI del tablero',async()=>{
 const src=await readFile('assets/operational-payroll.js','utf8');
 assert.match(src,/ctx\.notice\('Periodo creado\.'\);periodForm\.reset\(\);await loadPeriods\(\);await loadDashboard\(\);/);
});

test('Madre: una sola fuente de etiquetas, sin códigos crudos, H1 por vista',async()=>{
 const src=await readFile('assets/admin-console.js','utf8');
 const html=await readFile('madre/app.html','utf8');
 assert.match(src,/function tenantStatusPill/);
 assert.match(src,/function billingPill/);
 assert.match(src,/'Cobro: '\+label/);
 assert.match(src,/roleLabel\(m\.role\)/);
 assert.doesNotMatch(src,/node\('small',m\.role\+/);
 assert.doesNotMatch(src,/' · '\+t\.suiteId\)/);
 assert.doesNotMatch(src,/'Suite '\+o\.suiteId/);
 for(const view of ['overview','companies','notifications','billing','create','catalog','audit','detail','appearance'])
  assert.match(src,new RegExp(view+":\\['HUBIE MADRE|"+view+":\\['PANEL ADMINISTRATIVO"));
 assert.match(html,/id="madre-h1"/);
 assert.match(html,/id="madre-eyebrow"/);
 assert.match(html,/id="madre-subline"/);
});

test('demo Kanban: detalle con nombre y tarjetas, mover y agregar fase persisten',async()=>{
 const demo=createDemoStore(catalog);
 const base='/api/app/comercio-demo/workflows/kanban';
 const {boards}=await demo.request(base);
 assert.ok(boards.length>=1);
 const detail=await demo.request(base+'/'+boards[0].id);
 assert.equal(detail.board.name,boards[0].name);
 assert.ok(detail.cards.length>=3,'la vitrina enseña tarjetas');
 const card=detail.cards[0];
 const target=detail.board.phases.find(p=>p.id!==card.phaseId);
 await demo.request(base+'/'+boards[0].id+'/cards/'+card.id+'/move',
  {method:'PATCH',body:JSON.stringify({phaseId:target.id})});
 const after=await demo.request(base+'/'+boards[0].id);
 assert.equal(after.cards.find(c=>c.id===card.id).phaseId,target.id);
 await demo.request(base+'/'+boards[0].id+'/phases',
  {method:'POST',body:JSON.stringify({title:'En revisión'})});
 const withPhase=await demo.request(base+'/'+boards[0].id);
 assert.ok(withPhase.board.phases.some(p=>p.title==='En revisión'));
});

test('demo: el estado de cobro dice lo mismo en Cobros, buscador y suscripción',async()=>{
 const demo=createDemoStore(catalog);
 const billing=await demo.request('/api/admin/billing');
 const search=await demo.request('/api/admin/tenants/search?q=comercio');
 const status=await demo.request('/api/billing/status');
 assert.ok(billing.tenants.length>0);
 assert.ok(search.tenants.length>0);
 for(const t of billing.tenants){
  const found=search.tenants.find(x=>x.id===t.id);
  if(found){
   assert.equal(found.billingStatus,t.billingStatus);
   assert.equal(found.billingStatusLabel,t.billingStatusLabel);
  }
 }
 assert.equal(status.effectiveStatus,billing.tenants[0].billingStatus);
 assert.equal(status.statusLabel,billing.tenants[0].billingStatusLabel);
});
