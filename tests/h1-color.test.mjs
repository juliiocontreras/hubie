// Palabra clave del H1 en color de marca (2026-12-19, Julio).
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const read=p=>readFile(new URL('../'+p,import.meta.url),'utf8');
const PAGES=['index.html','precios.html','suite.html','servicios.html','productos.html','tools.html','contacto.html','shop.html','gestion-recursos-saltillo.html','ia-para-empresas.html','odoo-multitenant.html','odoo-saltillo.html','portal.html'];
test('cada H1 público lleva una sola palabra en h1-accent',async()=>{
 for(const page of PAGES){
  const html=await read(page);
  const h1=html.match(/<h1[^>]*>(.*?)<\/h1>/s)?.[1]||'';
  assert.equal((h1.match(/h1-accent/g)||[]).length,1,page);
 }
 const marca=await read('marca.html');
 assert.match(marca,/<span class="grad">empresas\.<\/span>/);
});
test('h1-accent usa el gradiente firma y en app el color de suite',async()=>{
 assert.match(await read('assets/styles.css'),/h1 \.h1-accent\{background:var\(--grad-brand/);
 assert.match(await read('assets/pwa-navigation.css'),/\.page-head h1 \.h1-accent\{[^}]*color:var\(--brand-1,#7c5cfc\)!important/);
 assert.match(await read('assets/app-console.js'),/s\.className='h1-accent'/);
});
