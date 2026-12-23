// Armonización de públicas con el inicio nuevo (2026-12-23).
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=f=>readFileSync(new URL('../'+f,import.meta.url),'utf8');
const pages=['suite','precios','servicios','productos','shop','contacto','cotizacion','odoo-saltillo','gestion-recursos-saltillo','odoo-multitenant','ia-para-empresas','marca'];
test('todas las públicas cargan la capa de armonización',()=>{
 for(const p of pages) assert.ok(read(p+'.html').includes('/assets/public.css'),p);
 const css=read('assets/public.css');
 assert.match(css,/--purple:#6d1df2/);
 assert.match(css,/\.h1-accent\{[^}]*color:var\(--purple\)/);
 assert.doesNotMatch(css,/text-align:\s*justify/);
});
test('pie lavanda compartido igual que el inicio en server y worker',()=>{
 for(const f of ['server.mjs','worker/src/enhance.mjs']){
  const s=read(f);
  assert.ok(s.includes('hubie-site-footer hm-foot'),f);
  assert.ok(s.includes('Tu negocio, organizado.'),f);
  assert.ok(s.includes('© 2026 Hubie'),f);
  assert.doesNotMatch(s,/>Blog<|Centro de ayuda/);
 }
 assert.match(read('assets/navigation.css'),/\.hubie-site-footer\.hm-foot\{background:#f1eafd/);
});
test('fotos del inicio reutilizadas donde aportan',()=>{
 const expected={servicios:'home-marca.jpg',shop:'home-comercio.jpg',contacto:'home-soporte.jpg','odoo-saltillo':'home-hero.jpg','gestion-recursos-saltillo':'home-industrial.jpg','odoo-multitenant':'home-implementacion.jpg','ia-para-empresas':'home-soporte.jpg'};
 for(const [p,img] of Object.entries(expected)) assert.ok(read(p+'.html').includes('pb-photo')&&read(p+'.html').includes(img),p);
});
test('cotizador actualiza la Suite al cambiar el radio',()=>{
 assert.match(read('assets/quote.js'),/\$\('suites'\)\.addEventListener\('change'/);
});
