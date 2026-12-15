import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {normalizeBrandColors,splitAppearanceBody,brandColorDefaults,assertOwnAppearanceAllowed,suiteColorFields} from '../platform/appearance.mjs';
import {createDemoStore} from '../assets/demo-backend.js';
import {catalog} from '../platform/catalog.mjs';

// Orden de Julio (2026-12-15): desde Madre personalizar los colores de cada
// suite. Los colores de marca ya existían (tenant_settings) pero apenas se
// aplicaban; ahora alimentan --brand-1/--brand-2 en la PWA cliente.

test('colores de marca: hex válido se normaliza, inválido se rechaza',()=>{
 assert.deepEqual(brandColorDefaults,{primaryColor:'#7c5cfc',secondaryColor:'#ec4899'});
 assert.deepEqual(normalizeBrandColors({primaryColor:'#0E7A5F'}),{primaryColor:'#0e7a5f'});
 assert.deepEqual(normalizeBrandColors({}),{});
 assert.throws(()=>normalizeBrandColors({primaryColor:'rojo'}),/Invalid appearance/);
 assert.throws(()=>normalizeBrandColors({secondaryColor:'#12345'}),/Invalid appearance/);
 assert.throws(()=>normalizeBrandColors({primaryColor:'url(https://example.com)'}),/Invalid appearance/);
 const {appearance,brand}=splitAppearanceBody({dashboardPreset:'pearl',primaryColor:'#112233',secondaryColor:'#445566'});
 assert.deepEqual(appearance,{dashboardPreset:'pearl'});
 assert.deepEqual(brand,{primaryColor:'#112233',secondaryColor:'#445566'});
 assert.throws(()=>splitAppearanceBody({primaryColor:'expression(alert(1))'}),/Invalid appearance/);
});

test('demo: Madre cambia los colores de una suite sin tocar a la otra',async()=>{
 const demo=createDemoStore(catalog);
 const {tenants}=await demo.request('/api/admin/tenants');
 const [a,b]=tenants;
 const beforeB=await demo.request('/api/admin/tenants/'+b.id+'/appearance');
 const saved=await demo.request('/api/admin/tenants/'+a.id+'/appearance',{method:'PUT',body:JSON.stringify({
  dashboardPreset:'hubie',sidebarPreset:'midnight',dashboardColor:'#f6f7fb',sidebarColor:'#16123a',
  primaryColor:'#0E7A5F',secondaryColor:'#F2A007'})});
 assert.equal(saved.primaryColor,'#0e7a5f');
 assert.equal(saved.secondaryColor,'#f2a007');
 const readBack=await demo.request('/api/admin/tenants/'+a.id+'/appearance');
 assert.equal(readBack.primaryColor,'#0e7a5f');
 // La suite de esa empresa los recibe en su config; la otra no cambia.
 const configA=await demo.request('/api/app/'+a.slug+'/config');
 assert.equal(configA.tenant.primaryColor,'#0e7a5f');
 assert.equal(configA.tenant.secondaryColor,'#f2a007');
 const afterB=await demo.request('/api/admin/tenants/'+b.id+'/appearance');
 assert.equal(afterB.primaryColor,beforeB.primaryColor);
 assert.equal(afterB.secondaryColor,beforeB.secondaryColor);
 // Hex inválido: rechazado y sin mutar lo guardado.
 await assert.rejects(()=>demo.request('/api/admin/tenants/'+a.id+'/appearance',{method:'PUT',body:JSON.stringify({
  dashboardPreset:'hubie',sidebarPreset:'midnight',dashboardColor:'#f6f7fb',sidebarColor:'#16123a',
  primaryColor:'verde'})}),/Invalid appearance/);
 assert.equal((await demo.request('/api/admin/tenants/'+a.id+'/appearance')).primaryColor,'#0e7a5f');
});

// Decisión de Julio (2026-12-15): solo Madre manda en los colores. La empresa
// conserva su foto de fondo, pero su endpoint rechaza colores y presets.
test('solo Madre manda: la empresa no puede cambiar colores ni preset por su endpoint',async()=>{
 assert.deepEqual([...suiteColorFields].sort(),['dashboardColor','dashboardPreset','primaryColor','secondaryColor','sidebarColor','sidebarPreset']);
 assert.deepEqual(assertOwnAppearanceAllowed({}),{});
 for(const field of suiteColorFields)
  assert.throws(()=>assertOwnAppearanceAllowed({[field]:'#123abc'}),/Forbidden/,field);
 assert.throws(()=>assertOwnAppearanceAllowed({otraCosa:1}),/Invalid appearance/);

 const demo=createDemoStore(catalog);
 const {tenants}=await demo.request('/api/admin/tenants');
 const [a]=tenants;
 await demo.request('/api/admin/tenants/'+a.id+'/appearance',{method:'PUT',body:JSON.stringify({
  dashboardPreset:'hubie',sidebarPreset:'midnight',dashboardColor:'#f6f7fb',sidebarColor:'#16123a',
  primaryColor:'#0e7a5f',secondaryColor:'#f2a007'})});
 // Payload directo con todo: rechazado y sin mutar lo que puso Madre.
 await assert.rejects(()=>demo.request('/api/app/'+a.slug+'/appearance',{method:'PUT',body:JSON.stringify({
  dashboardPreset:'pearl',sidebarPreset:'graphite',dashboardColor:'#fff4ed',sidebarColor:'#ccd6e8',
  primaryColor:'#123abc',secondaryColor:'#def012'})}),/Forbidden/);
 // Cada campo por separado también.
 for(const field of suiteColorFields)
  await assert.rejects(()=>demo.request('/api/app/'+a.slug+'/appearance',{method:'PUT',
   body:JSON.stringify({[field]:field.endsWith('Preset')?'pearl':'#123abc'})}),/Forbidden/,field);
 const config=await demo.request('/api/app/'+a.slug+'/config');
 assert.equal(config.tenant.primaryColor,'#0e7a5f');
 assert.equal(config.tenant.secondaryColor,'#f2a007');
 assert.equal(config.appearance.dashboardPreset,'hubie');
 assert.equal(config.appearance.sidebarPreset,'midnight');
 // Sin campos de color: devuelve lo vigente, sin escribir.
 const own=await demo.request('/api/app/'+a.slug+'/appearance',{method:'PUT',body:JSON.stringify({})});
 assert.equal(own.primaryColor,'#0e7a5f');
 // Su foto de fondo sí: subir y quitar por el endpoint de media.
 const png='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=';
 const uploaded=await demo.request('/api/app/'+a.slug+'/media/dashboard',{method:'POST',
  body:JSON.stringify({mime:'image/png',data:png,filename:'fondo.png'})});
 assert.match(uploaded.backgrounds.dashboard,/^data:image\/png;base64,/);
 const removed=await demo.request('/api/app/'+a.slug+'/media/dashboard',{method:'DELETE'});
 assert.equal(removed.backgrounds.dashboard,null);
 // Y Madre sigue pudiendo todo.
 const madre=await demo.request('/api/admin/tenants/'+a.id+'/appearance',{method:'PUT',body:JSON.stringify({
  dashboardPreset:'pearl',sidebarPreset:'graphite',dashboardColor:'#fff4ed',sidebarColor:'#ccd6e8',
  primaryColor:'#123abc',secondaryColor:'#def012'})});
 assert.equal(madre.primaryColor,'#123abc');
 assert.equal(madre.appearance.dashboardPreset,'pearl');
});

test('endpoint admin de colores: solo superadmin, GET y PUT, en servidor y Worker',async()=>{
 for(const file of ['server.mjs','worker/src/index.js']){
  const code=await readFile(file,'utf8');
  assert.match(code,/adminAppearancePath[\s\S]{0,400}getTenantAppearanceAdmin\(adminAppearancePath\[1\]\)/,file);
  assert.match(code,/setTenantAppearance\(adminAppearancePath\[1\],body,actor\)[^}]*\{admin:true,methods:\['GET','PUT'\]\}/,file);
  assert.match(code,/setOwnTenantAppearance\(token,ownAppearancePath\[1\],body\)/,file);
 }
 const store=await readFile('platform/appearance-store.mjs','utf8');
 assert.match(store,/UPDATE tenant_settings SET primary_color=\?,secondary_color=\?/);
 assert.match(store,/appearance\.tenant_updated/,'auditoría del cambio de colores');
 assert.match(store,/requireTenantSession\(token,tenant\.id,\['owner','admin'\]\)/,'la propia empresa: solo owner/admin');
 assert.match(store,/assertOwnAppearanceAllowed\(input\?\? \{\}\)|assertOwnAppearanceAllowed\(input/,'endpoint propio rechaza colores');
});

test('UI: sección Colores de la suite en la ficha y variables de marca en la PWA',async()=>{
 const admin=await readFile('assets/admin-console.js','utf8');
 assert.match(admin,/title:'Colores de la suite'/);
 assert.match(admin,/brand:\{primaryColor:t\.primaryColor,secondaryColor:t\.secondaryColor\}/);
 const madre=await readFile('madre/app.html','utf8');
 assert.ok(madre.indexOf('id="tenant-appearance"')<madre.indexOf('Activar / desactivar herramientas'),
  'la sección de colores va antes que herramientas, no enterrada al final');
 const detailForm=madre.slice(madre.indexOf('id="detail-form"'),madre.indexOf('id="tenant-appearance"'));
 assert.doesNotMatch(detailForm,/name="primaryColor"/,'sin campos de color duplicados en la ficha');
 const app=await readFile('assets/app-console.js','utf8');
 assert.match(app,/applyBrandColors\(config\.tenant\.primaryColor,config\.tenant\.secondaryColor\)/);
 // Cliente sin colores: solo fondos/foto, con el texto discreto.
 assert.match(app,/photosOnly:true/);
 assert.match(app,/title:'Fondos de tu Suite'/);
 assert.match(app,/Los colores de tu suite los define tu proveedor/);
 assert.doesNotMatch(app,/Colores de tu Suite/);
 assert.doesNotMatch(app,/\/appearance','PUT'/,'la vista cliente ya no guarda colores');
 const refined=await readFile('assets/pwa-refined.css','utf8');
 assert.match(refined,/--brand-1:#7c5cfc/);
 assert.match(refined,/--brand-2:#ec4899/);
 assert.match(refined,/\.theme-mini-button\{[^}]*var\(--brand-1\)/,'vista previa con botón primario');
 const editor=await readFile('assets/appearance-ui.js','utf8');
 assert.match(editor,/Color principal de la suite/);
 assert.match(editor,/applyBrandColors\(pc\.value,sec\.value,preview\)/,'vista previa en vivo');
 assert.match(editor,/if\(photosOnly\)form\.append\(header,photosPanel,preview,message\)/,'photosOnly sin campos ni guardar');
});
