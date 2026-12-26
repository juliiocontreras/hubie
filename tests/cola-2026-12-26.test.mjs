import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const pages=['index','suite','precios','servicios','productos','shop','contacto','odoo-saltillo','gestion-recursos-saltillo','odoo-multitenant','ia-para-empresas','marca'];
test('públicas con canonical, Open Graph y descripción',()=>{
  for(const p of pages){const s=readFileSync(p+'.html','utf8');
    assert.match(s,/rel="canonical"/,p); assert.match(s,/property="og:title"/,p);
    assert.match(s,/property="og:image"/,p); assert.match(s,/name="description"/,p);}
});
test('cotización transaccional noindex y fuera del sitemap',()=>{
  assert.match(readFileSync('cotizacion.html','utf8'),/name="robots" content="noindex"/);
  const sm=readFileSync('sitemap.xml','utf8');
  assert.ok(!sm.includes('cotizacion.html')); assert.ok(sm.includes('shop.html')); assert.ok(sm.includes('marca.html'));
  assert.ok(!sm.includes('tools.html'));
});
test('foco visible AA en capas públicas',()=>{
  for(const f of ['assets/home.css','assets/public.css','assets/estandar.css'])
    assert.match(readFileSync(f,'utf8'),/:focus-visible\{outline:3px solid #7c5cfc/,f);
});
