// Servicios y Contacto rehechos en el lenguaje del inicio (2026-12-23):
// sin blob, sin inglés, compactos, formulario intacto.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=f=>readFileSync(new URL('../'+f,import.meta.url),'utf8');
test('servicios y contacto sin blob ni inglés de la referencia vieja',()=>{
 for(const p of ['servicios','contacto']){
  const s=read(p+'.html');
  assert.ok(s.includes('/assets/servicios-contacto.css'),p);
  assert.ok(s.includes('class="hm pg"'),p);
  assert.doesNotMatch(s,/hx-orb|hx-hero|hx-art|INTEGRAL BUSINESS|LET'S CONNECT|HUBIE \/ SERVICES|>create</,p);
  assert.ok(s.includes('wa.me/522291437041'),p+' WhatsApp');
 }
 const css=read('assets/servicios-contacto.css');
 assert.doesNotMatch(css,/text-align:\s*justify/);
 assert.match(css,/\.pg \.hm-btn\{box-shadow:none\}/);
});
test('servicios: diseño, marketing e insumos reales y compactos',()=>{
 const s=read('servicios.html');
 for(const t of ['Branding','Contenido','Publicidad digital','Insumos','home-marca.jpg']) assert.ok(s.includes(t),t);
 assert.equal((s.match(/home-marca\.jpg/g)||[]).length,1,'foto sin duplicar');
});
test('contacto: formulario funcional intacto y pasos 01-03',()=>{
 const s=read('contacto.html');
 for(const t of ['id="hubie-lead-form"','id="nombre"','id="negocio"','id="email"','id="tel"','id="giro"','id="mensaje"','id="ok"',"/api/leads",'01','02','03','home-soporte.jpg']) assert.ok(s.includes(t),t);
 assert.equal((s.match(/home-soporte\.jpg/g)||[]).length,1,'foto sin duplicar');
});
