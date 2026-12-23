// Estándar del inicio en el resto de públicas (Julio, 2026-12-23:
// «Esta es la mas acertada»). Sin blob, sin inglés, sin hero enorme.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=f=>readFileSync(new URL('../'+f,import.meta.url),'utf8');
const pages=['suite','precios','productos','shop','cotizacion','odoo-saltillo','gestion-recursos-saltillo','odoo-multitenant','ia-para-empresas','marca'];
test('las 10 públicas cargan la capa del estándar del inicio',()=>{
 for(const p of pages){
  const s=read(p+'.html');
  assert.ok(s.includes('/assets/estandar.css'),p);
  assert.ok(s.includes('<body class="std">'),p);
  assert.doesNotMatch(s,/hx-orb|INTEGRAL BUSINESS|LET'S CONNECT|HUBIE \/ SHOP|Powered by/,p);
 }
 const css=read('assets/estandar.css');
 assert.doesNotMatch(css,/text-align:\s*justify/);
 assert.match(css,/body\.std \.hc-quote__summary\{background:linear-gradient\(120deg,var\(--lav\)/);
 assert.match(css,/body\.std \.hero\{margin:0;border:0/);
});
test('shop rehecha como servicios, foto sin duplicar',()=>{
 const s=read('shop.html');
 assert.ok(s.includes('class="hm pg"'));
 assert.equal((s.match(/home-comercio\.jpg/g)||[]).length,1);
 for(const t of ['Etiquetas y ribbons','Papelería y oficina','Empaque y envíos','Tecnología']) assert.ok(s.includes(t),t);
 assert.doesNotMatch(s,/⌘/);
});
test('suite y precios con foto real, cotizador intacto',()=>{
 assert.ok(read('suite.html').includes('home-hero.jpg'));
 const p=read('precios.html');
 assert.ok(p.includes('home-comercio.jpg'));
 for(const t of ['id="suites"','id="checkout-pay"','id="total"']) assert.ok(p.includes(t),t);
});
test('cotización privada con salida si el enlace no es válido',()=>{
 const s=read('cotizacion.html');
 assert.ok(s.includes('Cotiza tu Hubie'));
 assert.ok(s.includes('hubie-logo-official.png'));
});
