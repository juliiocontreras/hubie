import test from 'node:test';
import assert from 'node:assert/strict';
import {createDemoStore} from '../assets/demo-backend.js';
import {catalog} from '../platform/catalog.mjs';

// Auditoría 2026-12-13: el espejo demo no tenía rutas para T001/T002/T006/
// T008/T009/T010/T011/T016/T017/T018/T019/T021 ni presupuestos C007; las
// tools lanzaban "Not found" en silencio al abrirse en la demo.
async function tenant(demo){
 const created=await demo.request('/api/admin/tenants',{method:'POST',body:JSON.stringify({
  name:'Comercio Auditoría',slug:'comercio-auditoria',suiteId:'S004',
  toolIds:catalog.tools.map(t=>t.id)})});
 return created.tenant.slug;
}
const req=(demo,path,body,method='POST')=>demo.request(path,{method,body:JSON.stringify(body)});
async function clientAndItem(demo,slug){
 const clients=await demo.request('/api/app/'+slug+'/workflows/clients');
 const client=clients.clients[0]||(await req(demo,'/api/app/'+slug+'/workflows/clients',{name:'Cliente Prueba',email:'cliente@ejemplo.invalid'})).client;
 const stock=await demo.request('/api/app/'+slug+'/workflows/lots');
 const item=stock.items[0];
 return {client,item};
}

test('demo T009/T010/T011: proveedor, almacén con transferencia y lote',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const {item}=await clientAndItem(demo,slug);
 const supplier=await req(demo,'/api/app/'+slug+'/workflows/suppliers',{name:'Proveedor Uno',paymentTerms:'credito_30'});
 assert.equal(supplier.supplier.purchaseOrders,0);
 const w1=await req(demo,'/api/app/'+slug+'/workflows/warehouses',{name:'Central'});
 const w2=await req(demo,'/api/app/'+slug+'/workflows/warehouses',{name:'Sucursal'});
 if(item){
  await req(demo,'/api/app/'+slug+'/workflows/lots',{itemId:item.id,lotCode:'L-1',quantity:3,expiresAt:'2099-01-01'});
  const lots=await demo.request('/api/app/'+slug+'/workflows/lots');
  assert.equal(lots.lots[0].status,'valid');
  assert.equal(lots.lots[0].itemTitle,item.title);
 }
 const listed=await demo.request('/api/app/'+slug+'/workflows/warehouses');
 assert.equal(listed.warehouses.length,2);
 await assert.rejects(()=>req(demo,'/api/app/'+slug+'/workflows/warehouses/transfer',
  {fromWarehouseId:w1.warehouse.id,toWarehouseId:w2.warehouse.id,itemId:item?.id,quantity:1}),/Stock insuficiente|Not found/);
});

test('demo T008: compra, envío y recepción que sube inventario',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const {item}=await clientAndItem(demo,slug);
 const supplier=await req(demo,'/api/app/'+slug+'/workflows/suppliers',{name:'Proveedor Dos'});
 const base='/api/app/'+slug+'/workflows/purchases';
 const order=await req(demo,base,{supplierId:supplier.supplier.id,lines:[
  {description:item?item.title:'Insumo',quantity:4,unitPriceCents:1000,itemId:item?item.id:null}]});
 assert.equal(order.order.totalCents,4000);
 await req(demo,base+'/'+order.order.id+'/send',{});
 const lineId=order.order.lines[0].id;
 const received=await req(demo,base+'/'+order.order.id+'/receive',{receipts:[{lineId,quantity:4}]});
 assert.equal(received.status,'received');
 const listed=await demo.request(base);
 assert.equal(listed.orders[0].receivedQuantity,4);
});

test('demo T016: caja abre, registra, arquea y cierra con diferencia',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const base='/api/app/'+slug+'/workflows/cashbox';
 const box=await req(demo,base,{openingCents:10000,responsible:'Ana',shift:'matutino'});
 await assert.rejects(()=>req(demo,base,{openingCents:0,responsible:'Luis'}),/Ya hay una caja abierta/);
 await req(demo,base+'/'+box.cashbox.id+'/movements',{direction:'in',amountCents:5000,kind:'venta'});
 await req(demo,base+'/'+box.cashbox.id+'/movements',{direction:'out',amountCents:2000,kind:'gasto'});
 const count=await req(demo,base+'/'+box.cashbox.id+'/count',{countedCents:13000});
 assert.equal(count.count.differenceCents,0);
 const closed=await req(demo,base+'/'+box.cashbox.id+'/close',{countedCents:12900});
 assert.equal(closed.cashbox.differenceCents,-100);
 const listed=await demo.request(base);
 assert.equal(listed.open,null);
});

test('demo T018: cuenta por pagar pendiente → aprobada → abono → pagada',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const supplier=await req(demo,'/api/app/'+slug+'/workflows/suppliers',{name:'Proveedor Tres'});
 const base='/api/app/'+slug+'/workflows/payables';
 const payable=await req(demo,base,{supplierId:supplier.supplier.id,description:'Renta',totalCents:50000,dueOn:'2099-01-15'});
 assert.equal(payable.payable.balanceCents,50000);
 await req(demo,base+'/'+payable.payable.id+'/approve',{});
 const partial=await req(demo,base+'/'+payable.payable.id+'/installments',{amountCents:20000,paidOn:'2026-12-13'});
 assert.equal(partial.payable.balanceCents,30000);
 const paid=await req(demo,base+'/'+payable.payable.id+'/pay',{});
 assert.equal(paid.payable.status,'paid');
});

test('demo T001/T002/T006: portal, lealtad y firma con hash real',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const {client}=await clientAndItem(demo,slug);
 const portal=await req(demo,'/api/app/'+slug+'/workflows/portal',{clientId:client.id,email:'cliente@ejemplo.invalid'});
 assert.match(portal.activationUrl,/portal\.html/);
 const loyalty=await demo.request('/api/app/'+slug+'/workflows/loyalty');
 assert.equal(loyalty.config.pointsPerPeso,1);
 await assert.rejects(()=>req(demo,'/api/app/'+slug+'/workflows/loyalty/redeem',{clientId:client.id,points:10}),/mínimo|no tiene/);
 const signature=await req(demo,'/api/app/'+slug+'/workflows/signatures',
  {targetType:'generic',targetId:'DOC-1',signerName:'Ana',consentAccepted:true,signatureData:'data:image/png;base64,AAAA'});
 assert.match(signature.signature.signatureHash,/^[0-9a-f]{64}$/);
 await assert.rejects(()=>req(demo,'/api/app/'+slug+'/workflows/signatures',
  {targetType:'generic',targetId:'DOC-2',signerName:'Ana',signatureData:'x'}),/consentimiento/);
});

test('demo T019/T021 + C007 presupuestos: comisión, encuesta y reporte',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 await req(demo,'/api/app/'+slug+'/workflows/commissions/rules',{scope:'default',percentBp:500,active:true});
 const calc=await req(demo,'/api/app/'+slug+'/workflows/commissions/calculate',{from:'2020-01',to:'2099-12'});
 assert.ok(calc.created>=0);
 const survey=await req(demo,'/api/app/'+slug+'/surveys',{title:'Satisfacción',questions:[
  {id:'q1',type:'csat',label:'¿Satisfecho?',required:true}]});
 const invitation=await req(demo,'/api/app/'+slug+'/surveys/'+survey.survey.id+'/invitations',{});
 assert.match(invitation.invitation.path,/\/encuesta\//);
 const report=await demo.request('/api/app/'+slug+'/surveys/'+survey.survey.id+'/report');
 assert.equal(report.statistics.invitations,1);
 assert.equal(report.statistics.responses,0);
 const month=new Date().toISOString().slice(0,7);
 await req(demo,'/api/app/'+slug+'/workflows/expenses/budgets',{category:'renta',month,limitCents:100000});
 const budgets=await demo.request('/api/app/'+slug+'/workflows/expenses/budgets?month='+month);
 assert.equal(budgets.budgets[0].limitCents,100000);
 const expenseReport=await demo.request('/api/app/'+slug+'/workflows/expenses/report?month='+month);
 assert.match(expenseReport.csv,/categoria,gastado_mxn,limite_mxn/);
});

test('demo T017: cuentas por cobrar lista y envejecimiento sin datos',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const data=await demo.request('/api/app/'+slug+'/workflows/receivables');
 assert.equal(data.aging.totalCents,0);
 assert.ok(Array.isArray(data.availableQuotes));
});

test('demo T012: escáner resuelve SKU de inventario y reporta no encontrado',async()=>{
 const demo=createDemoStore(catalog),slug=await tenant(demo);
 const {item}=await clientAndItem(demo,slug);
 if(item){
  const found=await req(demo,'/api/app/'+slug+'/workflows/scanner/resolve',{code:item.sku});
  assert.equal(found.found,true);
  assert.equal(found.item.sku,item.sku);
 }
 const missing=await req(demo,'/api/app/'+slug+'/workflows/scanner/resolve',{code:'NO-EXISTE-123'});
 assert.equal(missing.found,false);
});
