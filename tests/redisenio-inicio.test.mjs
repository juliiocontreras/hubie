// Rediseño del inicio según referencia de Julio (2026-12-22).
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
test('inicio sigue la referencia: hero, módulos, sectores, FAQ y CTA',()=>{
 for(const s of ['Las herramientas que tu empresa necesita','en un solo lugar','Una plataforma','Módulos','Soluciones por','Implementación','Preguntas','Hecho en','Guías y','Servicios para tu','¿Listo para conocer','$949 MXN/mes + IVA','Ver las 10 suites'])
  assert.ok(html.includes(s),s);
 assert.doesNotMatch(html,/Herramientas<\/a>|>Blog<|Centro de ayuda/);
 for(const s of ['Commerce Suite','Food Suite','Beauty · Health · Realty','Pedidos de venta','Contabilidad','Suite configurada','Datos importados por CSV','Equipo invitado por correo','$9,900 base + IVA','no sube por usuario','Tu negocio, organizado']) assert.ok(html.includes(s),s);
 assert.doesNotMatch(html,/Norte Industrial|Grupo Álamo|> Industrial<|> Comercio<|capacitamos a tu equipo|Tu equipo en/);
 assert.match(html,/© 2026 Hubie/);
});
test('fotos del inicio existen',()=>{
 for(const f of ['home-hero.jpg','home-implementacion.jpg','home-soporte.jpg','home-comercio.jpg','home-industrial.jpg','home-marca.jpg'])
  assert.ok(existsSync(new URL('../assets/'+f,import.meta.url)),f);
});
