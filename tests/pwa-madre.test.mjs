import test from 'node:test';
import assert from 'node:assert/strict';
import { catalog, getSuite, getTool, normalizeTenantInput, resolveEnabledTools, validateRecord } from '../platform/catalog.mjs';

test('la PWA Madre conserva las 30 Tools originales y añade encuesta, capacitaciones y las 9 tools Odoo con los precios aprobados por Julio el 2026-12-13', () => {
 assert.equal(catalog.suites.length, 10);
 assert.equal(catalog.tools.length, 41);
 assert.equal(catalog.tools.filter(t=>!['T021','T022','T023','T024','T025','T026','T027','T028','T029','T030','T031'].includes(t.id)).length,30);
 assert.equal(getTool('T021').price,2100);
 assert.equal(getTool('T021').pricing,undefined);
 assert.equal(getTool('T022').price,4900);
 assert.equal(getTool('T022').pricing,undefined);
 assert.equal(getTool('T022').name,'Capacitaciones');
 assert.equal(getTool('T022').group,'Recursos Humanos');
 for(const [id,name,group,price] of [['T023','Contabilidad','Finanzas',6100],['T024','Pedidos de venta','Finanzas',4300],['T025','Proyectos','Operación',3500],['T026','Empleados','Recursos Humanos',2800],['T027','Asistencia y vacaciones','Recursos Humanos',3500],['T028','Mesa de ayuda','Operación',3500],['T029','Marketing','Marketing',4300],['T030','Punto de venta','Finanzas',4900],['T031','Nómina','Recursos Humanos',4900]]){
  assert.equal(getTool(id).price,price);
  assert.equal(getTool(id).pricing,undefined);
  assert.equal(getTool(id).name,name);
  assert.equal(getTool(id).group,group);
 }
 assert.equal(getSuite('S001').price, 9900);
 assert.equal(getTool('T015').price, 6100);
 assert.equal(catalog.rules.monthlyPlatformFee, 949); // Cobro Stripe 2026-11-13: $949 MXN/mes parejo, 10 suites.
});

test('cada empresa hereda las tools Core y puede personalizar herramientas opcionales', () => {
 const input = normalizeTenantInput({ name:'Empresa Uno', slug:'empresa-uno', suiteId:'S001', toolIds:['C001','T004','T015'], primaryColor:'#cc3344' });
 assert.equal(input.name,'Empresa Uno');
 const states=resolveEnabledTools(input.toolIds);
 assert.equal(states.find(x=>x.toolId==='T015').enabled, 1);
 assert.equal(states.find(x=>x.toolId==='C002').enabled, 0);
 assert.equal(states.length, catalog.tools.length);
});

test('la activación automática utiliza el Core si no se envían herramientas personalizadas', () => {
 const input=normalizeTenantInput({name:'Empresa Dos',slug:'empresa-dos',suiteId:'S002'});
 assert.equal(input.toolIds.length, 10);
 assert.ok(input.toolIds.includes('C001'));
 assert.ok(!input.toolIds.includes('T015'));
});

test('se rechazan ids desconocidos, nombres y colores inválidos', () => {
 assert.throws(()=>normalizeTenantInput({name:'X',slug:'x',suiteId:'S001'}),/Invalid tenant data/);
 assert.throws(()=>normalizeTenantInput({name:'Empresa Tres',slug:'empresa-tres',suiteId:'S999'}),/Invalid tenant data/);
 assert.throws(()=>normalizeTenantInput({name:'Empresa Tres',slug:'empresa-tres',suiteId:'S001',toolIds:['T999']}),/Invalid tenant data/);
 assert.throws(()=>normalizeTenantInput({name:'Empresa Tres',slug:'empresa-tres',suiteId:'S001',primaryColor:'red'}),/Invalid tenant data/);
});

test('los registros operativos no aceptan claves ni tamaños arbitrarios', () => {
 const clean=validateRecord({title:'  Cliente A  ',status:'active',fields:{email:'a@ejemplo.com',telefono:'8441234567'}});
 assert.equal(clean.title,'Cliente A');
 assert.equal(clean.fields.email,'a@ejemplo.com');
 assert.throws(()=>validateRecord({title:'',fields:{}}),/Invalid record/);
 assert.throws(()=>validateRecord({title:'Cliente',fields:{'__proto__':'x',nested:{foo:'bar'}}}),/Invalid record/);
});
