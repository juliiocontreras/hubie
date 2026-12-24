// Integración Hubie ↔ Hubie Commerce: firmas HMAC, token de enlace y
// sincronización de ventas, con stores falsos (sin tocar Turso).
import test from 'node:test';
import assert from 'node:assert/strict';
import {signLinkMessage,verifyLinkSignature,makeLinkToken,verifyLinkToken,
 exVatUnitPriceCents,quoteTitleForOrder,syncCommerceSale} from '../platform/commerce-link.mjs';

const SECRET='test-link-secret-solo-pruebas';

function makeFakes({toolsDisabled=false,existingQuote=null}={}){
 const calls=[];
 const clientsByEmail=new Map();
 const fakes={
  calls,
  resolveTenant:async slug=>slug==='empresa-demo'?{id:'org-1',slug,name:'Empresa Demo'}:null,
  getTenantOwner:async ()=>({userId:'owner-1',email:'dueno@demo.mx'}),
  createSession:async ()=>({token:'service-token-1'}),
  createClient:async (token,slug,input)=>{
   calls.push(['createClient',input.email]);
   if(toolsDisabled)throw Error('Tool disabled');
   if(clientsByEmail.has(input.email))throw Error('Duplicate client email');
   const id='client-'+(clientsByEmail.size+1);
   clientsByEmail.set(input.email,id);
   return {client:{id,...input}};
  },
  findClientByEmail:async (orgId,email)=>clientsByEmail.get(email)||null,
  createQuote:async (token,slug,input)=>{
   calls.push(['createQuote',input.title]);
   if(toolsDisabled)throw Error('Tool disabled');
   return {quote:{id:'quote-1',...input,status:'draft'}};
  },
  setQuoteStatus:async (token,slug,id,next)=>{calls.push(['setQuoteStatus',next]);return {ok:true,status:next};},
  createOrder:async (token,slug,input)=>{
   calls.push(['createOrder',input.quoteId]);
   if(toolsDisabled)throw Error('Tool disabled');
   return {order:{id:'order-1',folio:1,totalCents:1160,status:'borrador'}};
  },
  setOrderStatus:async (token,slug,id,input)=>{calls.push(['setOrderStatus',input.status]);return {ok:true};},
  createOrderPayment:async (token,slug,id,input)=>{
   calls.push(['createOrderPayment',input.amountCents,input.method]);
   return {payment:{id:'pay-1',...input}};
  },
  findQuoteByTitle:async ()=>existingQuote,
  findOrderByQuote:async ()=>existingQuote?{id:'order-1',folio:1,totalCents:1160,status:'confirmado'}:null,
 };
 return fakes;
}

const saleInput={
 companySlug:'empresa-demo',
 order:{
  number:'KING-000123',totalCents:11600,paidAt:'2026-12-03',
  customer:{name:'Cliente Prueba',email:'cliente@prueba.mx',phone:'8441234567'},
  items:[{name:'Caja 12x12',qty:10,unitPriceCents:1160,lineCents:11600}],
 },
};

test('firma HMAC: verifica, rechaza firma alterada, cuerpo alterado y replay viejo',()=>{
 const ts=String(Math.floor(Date.now()/1000));
 const body=JSON.stringify({companySlug:'empresa-demo'});
 const sig=signLinkMessage(SECRET,ts,'POST','/api/commerce/sync',body);
 assert.equal(verifyLinkSignature(SECRET,{timestamp:ts,method:'POST',path:'/api/commerce/sync',body,signature:sig}),true);
 assert.equal(verifyLinkSignature(SECRET,{timestamp:ts,method:'POST',path:'/api/commerce/sync',body,signature:'0'.repeat(64)}),false);
 assert.equal(verifyLinkSignature(SECRET,{timestamp:ts,method:'POST',path:'/api/commerce/sync',body:body+'x',signature:sig}),false);
 assert.equal(verifyLinkSignature(SECRET,{timestamp:String(Math.floor(Date.now()/1000)-3600),method:'POST',path:'/api/commerce/sync',body,signature:signLinkMessage(SECRET,String(Math.floor(Date.now()/1000)-3600),'POST','/api/commerce/sync',body)}),false);
 assert.equal(verifyLinkSignature('',{timestamp:ts,method:'POST',path:'/api/commerce/sync',body,signature:sig}),false);
});

test('token de enlace: se verifica, rechaza alterado y expirado',()=>{
 const token=makeLinkToken(SECRET,'empresa-demo');
 assert.deepEqual(verifyLinkToken(SECRET,token),{companySlug:'empresa-demo'});
 assert.equal(verifyLinkToken(SECRET,token.slice(0,-2)+'00'),null);
 assert.equal(verifyLinkToken(SECRET,makeLinkToken(SECRET,'empresa-demo',-10)),null);
 assert.equal(verifyLinkToken('otro-secreto',token),null);
});

// Contrato de TTL: a 599s el token sigue válido; a 601s debe rechazarse.
// Nota: el cambio 78528cd (exp*1000 vs exp<Date.now()/1000) es equivalente;
// este test cubre el comportamiento, no ese commit en particular.
test('token de enlace: cumple el TTL (599s válido / 601s expirado)',()=>{
 const token=makeLinkToken(SECRET,'empresa-demo',600);
 const realNow=Date.now;
 try{
  Date.now=()=>realNow()+599_000;
  assert.deepEqual(verifyLinkToken(SECRET,token),{companySlug:'empresa-demo'});
  Date.now=()=>realNow()+601_000;
  assert.equal(verifyLinkToken(SECRET,token),null);
 }finally{
  Date.now=realNow;
 }
});

test('precios sin IVA: 1160 con IVA -> 1000 sin IVA; título del pedido',()=>{
 assert.equal(exVatUnitPriceCents(1160),1000);
 assert.equal(exVatUnitPriceCents(100),86);
 assert.equal(exVatUnitPriceCents(0),0);
 assert.equal(quoteTitleForOrder('KING-000123'),'Pedido KING-000123 · Hubie Commerce');
});

test('sync: cliente nuevo + cotización aceptada + pedido confirmado + cobro',async()=>{
 const fakes=makeFakes();
 const result=await syncCommerceSale(saleInput,fakes);
 assert.equal(result.existing,false);
 assert.equal(result.quoteId,'quote-1');
 assert.equal(result.orderId,'order-1');
 assert.equal(result.orderFolio,1);
 assert.equal(result.totalCents,1160);
 assert.equal(result.commerceTotalCents,11600);
 assert.deepEqual(fakes.calls,[
  ['createClient','cliente@prueba.mx'],
  ['createQuote','Pedido KING-000123 · Hubie Commerce'],
  ['setQuoteStatus','accepted'],
  ['createOrder','quote-1'],
  ['setOrderStatus','confirmado'],
  ['createOrderPayment',1160,'tarjeta'],
 ]);
});

test('sync: cliente duplicado por correo reutiliza el existente',async()=>{
 const fakes=makeFakes();
 await syncCommerceSale(saleInput,fakes);
 // Segundo pedido del mismo cliente: createClient duplica y se reutiliza.
 const again=await syncCommerceSale({...saleInput,order:{...saleInput.order,number:'KING-000124'}},fakes);
 assert.equal(again.clientId,'client-1');
 assert.equal(again.existing,false);
});

test('sync: mismo pedido no se registra dos veces (idempotencia por título)',async()=>{
 const fakes=makeFakes({existingQuote:'quote-1'});
 const result=await syncCommerceSale(saleInput,fakes);
 assert.equal(result.existing,true);
 assert.equal(result.orderId,'order-1');
 assert.equal(fakes.calls.length,1); // solo createClient; no cotización nueva
});

test('sync: empresa inexistente -> Not found; pedido inválido -> Invalid order',async()=>{
 const fakes=makeFakes();
 await assert.rejects(syncCommerceSale({...saleInput,companySlug:'no-existe'},fakes),/Not found/);
 await assert.rejects(syncCommerceSale({...saleInput,order:{...saleInput.order,items:[]}},fakes),/Invalid order/);
 await assert.rejects(syncCommerceSale({...saleInput,order:{...saleInput.order,totalCents:0}},fakes),/Invalid order/);
});

test('sync: herramienta desactivada en Hubie -> Tool disabled (queda pendiente en Commerce)',async()=>{
 const fakes=makeFakes({toolsDisabled:true});
 await assert.rejects(syncCommerceSale(saleInput,fakes),/Tool disabled/);
});

test('sync: sin correo del cliente la venta queda sin cliente ligado',async()=>{
 const fakes=makeFakes();
 const result=await syncCommerceSale({...saleInput,order:{...saleInput.order,customer:{name:'Mostrador',email:'',phone:''}}},fakes);
 assert.equal(result.clientId,null);
 assert.equal(result.existing,false);
 assert.ok(!fakes.calls.some(c=>c[0]==='createClient'));
});
