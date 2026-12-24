// Integración Hubie ↔ Hubie Commerce (enlace empresa ↔ tienda).
//
// Dos sistemas que hoy no se hablan se conectan con un secreto compartido
// (HUBIE_LINK_SECRET, el mismo valor como secreto en ambos Workers) y nada
// más: nunca se guarda ni se pide la contraseña de Hubie en Hubie Commerce,
// y nunca se escribe en Turso salvo a través de las funciones de Hubie.
//
// - Servidor a servidor (Hubie Commerce → Hubie): firma HMAC-SHA256 estilo
//   Stripe sobre `${timestamp}.${method}.${path}.${body}`, tolerancia 5 min.
// - Navegador (login compartido): Hubie emite un token de enlace de 10 min
//   (`base64url({companySlug, exp}) + '.' + HMAC`) y Hubie Commerce lo
//   canjea por su propio token de admin. El token de enlace solo dice a
//   qué empresa pertenece el usuario; la sesión de Hubie nunca sale de Hubie.
// - Venta: el pedido pagado de la tienda entra a Hubie por el camino
//   nativo (cliente C001 → cotización T013 aceptada → pedido T024
//   confirmado → cobro T014). Si la empresa no tiene activas esas
//   herramientas, la sincronización queda pendiente con el motivo, nunca
//   se inventa la venta ni se tumba el pedido.
//
// Sin dependencias de Node salvo node:crypto (disponible en Workers con
// nodejs_compat). `deps` permite probar el módulo con una base falsa.
import {createHmac,timingSafeEqual} from 'node:crypto';
import {resolveTenant} from '../tenant.mjs';
import {getTenantOwner} from './onboarding-store.mjs';
import {createSession} from '../auth.mjs';
import {createClient} from './operations-clients.mjs';
import {createQuote,setQuoteStatus} from './operations-quotes.mjs';
import {createOrder,setOrderStatus,createOrderPayment} from './sales-orders-store.mjs';
import {executeSql as realExecuteSql} from '../database.mjs';

const LINK_TTL_SECONDS=600;
const SIGNATURE_TOLERANCE_SECONDS=300;
const QUOTE_TITLE_PREFIX='Pedido ';
const QUOTE_TITLE_SUFFIX=' · Hubie Commerce';

const rowsOf=r=>r?.rows?.map(row=>row.map(c=>c?.value??null))??[];

export function linkSecret(){return String(process.env.HUBIE_LINK_SECRET||'');}

// --- Firmas HMAC (servidor a servidor) ---
export function signLinkMessage(secret,timestamp,method,path,body){
 return createHmac('sha256',secret).update(`${timestamp}.${method}.${path}.${body}`,'utf8').digest('hex');
}

export function verifyLinkSignature(secret,{timestamp,method,path,body,signature}){
 if(!secret||typeof signature!=='string')return false;
 const ts=Number(timestamp);
 if(!Number.isFinite(ts))return false;
 if(Math.abs(Date.now()/1000-ts)>SIGNATURE_TOLERANCE_SECONDS)return false;
 const expected=signLinkMessage(secret,String(timestamp),method,path,body);
 if(signature.length!==expected.length)return false;
 try{return timingSafeEqual(Buffer.from(signature,'utf8'),Buffer.from(expected,'utf8'));}
 catch{return false;}
}

// --- Token de enlace (navegador, 10 min) ---
const b64urlEncode=s=>Buffer.from(s,'utf8').toString('base64').replaceAll('+','-').replaceAll('/','_').replaceAll('=','');
const b64urlDecode=s=>Buffer.from(s.replaceAll('-','+').replaceAll('_','/'),'base64').toString('utf8');

export function makeLinkToken(secret,companySlug,ttlSeconds=LINK_TTL_SECONDS){
 const payload=b64urlEncode(JSON.stringify({c:companySlug,exp:Math.floor(Date.now()/1000)+ttlSeconds}));
 const sig=createHmac('sha256',secret).update(payload,'utf8').digest('hex');
 return `${payload}.${sig}`;
}

export function verifyLinkToken(secret,token){
 if(!secret||typeof token!=='string')return null;
 const parts=token.split('.');
 if(parts.length!==2)return null;
 const [payload,sig]=parts;
 const expected=createHmac('sha256',secret).update(payload,'utf8').digest('hex');
 if(sig.length!==expected.length)return null;
 try{if(!timingSafeEqual(Buffer.from(sig,'utf8'),Buffer.from(expected,'utf8')))return null;}catch{return null;}
 let data=null;
 try{data=JSON.parse(b64urlDecode(payload));}catch{return null;}
 if(!data||typeof data.c!=='string'||!Number.isFinite(data.exp))return null;
 if(data.exp<Date.now()/1000)return null;
 return {companySlug:data.c};
}

// --- Precios: la tienda guarda precios con IVA incluido; Hubie desglosa 16%. ---
export function exVatUnitPriceCents(priceCents){
 const n=Number(priceCents);
 if(!Number.isSafeInteger(n)||n<0)return 0;
 return Math.round(n/1.16);
}

export function quoteTitleForOrder(orderNumber){return `${QUOTE_TITLE_PREFIX}${orderNumber}${QUOTE_TITLE_SUFFIX}`;}

// --- Búsquedas directas (idempotencia y deduplicado por correo) ---
async function findClientByEmailReal(orgId,email,executeSqlFn){
 const r=await executeSqlFn('SELECT id FROM tenant_client_profiles WHERE organization_id=? AND email=? AND archived_at IS NULL',[orgId,email]);
 return rowsOf(r)[0]?.[0]||null;
}

async function findQuoteByTitleReal(orgId,title,executeSqlFn){
 const r=await executeSqlFn('SELECT id FROM tenant_quotes WHERE organization_id=? AND title=? AND archived_at IS NULL',[orgId,title]);
 return rowsOf(r)[0]?.[0]||null;
}

async function findOrderByQuoteReal(orgId,quoteId,executeSqlFn){
 const r=await executeSqlFn("SELECT id,folio,total_cents,status FROM tenant_sales_orders WHERE organization_id=? AND quote_id=? AND status!='cancelado'",[orgId,quoteId]);
 const row=rowsOf(r)[0];
 return row?{id:row[0],folio:Number(row[1]),totalCents:Number(row[2]),status:row[3]}:null;
}

const depsOf=d=>({
 resolveTenant:d?.resolveTenant||resolveTenant,
 getTenantOwner:d?.getTenantOwner||getTenantOwner,
 createSession:d?.createSession||createSession,
 createClient:d?.createClient||createClient,
 createQuote:d?.createQuote||createQuote,
 setQuoteStatus:d?.setQuoteStatus||setQuoteStatus,
 createOrder:d?.createOrder||createOrder,
 setOrderStatus:d?.setOrderStatus||setOrderStatus,
 createOrderPayment:d?.createOrderPayment||createOrderPayment,
 executeSql:d?.executeSql||realExecuteSql,
 findClientByEmail:d?.findClientByEmail||((orgId,email)=>findClientByEmailReal(orgId,email,d?.executeSql||realExecuteSql)),
 findQuoteByTitle:d?.findQuoteByTitle||((orgId,title)=>findQuoteByTitleReal(orgId,title,d?.executeSql||realExecuteSql)),
 findOrderByQuote:d?.findOrderByQuote||((orgId,quoteId)=>findOrderByQuoteReal(orgId,quoteId,d?.executeSql||realExecuteSql)),
});

function cleanStr(v,max){
 if(typeof v!=='string')return null;
 const s=v.trim();
 return s.length>0&&s.length<=max?s:null;
}

// Sincroniza un pedido pagado de Hubie Commerce a Hubie.
// input: {companySlug, order:{number, totalCents, paidAt, customer:{name,email,phone},
//   items:[{name, qty, unitPriceCents, lineCents}]}}.
// Devuelve {clientId, quoteId, orderId, orderFolio, totalCents, commerceTotalCents, existing}.
export async function syncCommerceSale(input,deps){
 const db=depsOf(deps);
 const slug=cleanStr(input?.companySlug,63);
 if(!slug||!/^[a-z0-9](?:[a-z0-9-]{1,61})[a-z0-9]$/.test(slug))throw Error('Invalid company');
 const order=input?.order||{};
 const number=cleanStr(order.number,40);
 if(!number)throw Error('Invalid order');
 const commerceTotalCents=Number(order.totalCents);
 if(!Number.isSafeInteger(commerceTotalCents)||commerceTotalCents<=0)throw Error('Invalid order');
 const items=Array.isArray(order.items)?order.items:[];
 if(!items.length||items.length>50)throw Error('Invalid order');
 const paidOn=typeof order.paidAt==='string'&&/^\d{4}-\d{2}-\d{2}/.test(order.paidAt)?order.paidAt.slice(0,10):new Date().toISOString().slice(0,10);
 const customer=order.customer||{};
 const customerName=cleanStr(customer.name,160)||'Cliente Hubie Commerce';
 const customerEmail=typeof customer.email==='string'?customer.email.trim().toLowerCase():'';
 const customerPhone=cleanStr(customer.phone,40)||'';
 const lines=items.map(it=>{
  const description=cleanStr(it?.name,300);
  const qty=Number(it?.qty);
  if(!description||!Number.isSafeInteger(qty)||qty<=0||qty>100000)throw Error('Invalid order');
  return {description,quantity:qty,unitPriceCents:exVatUnitPriceCents(it?.unitPriceCents)};
 });
 const tenant=await db.resolveTenant(slug);
 if(!tenant)throw Error('Not found');
 const owner=await db.getTenantOwner(tenant.id);
 if(!owner)throw Error('No owner');
 // Sesión de servicio del dueño, solo dentro de esta llamada: los stores
 // reutilizan su autorización normal (herramientas activas, auditoría).
 const session=await db.createSession(owner.userId,{ttlHours:1});
 const token=session.token;
 // Cliente: por correo; sin correo, la venta queda sin cliente ligado.
 let clientId=null;
 if(customerEmail){
  try{
   const created=await db.createClient(token,slug,{name:customerName,company:'',email:customerEmail,phone:customerPhone,status:'active',notes:'Cliente de Hubie Commerce'});
   clientId=created?.client?.id||null;
  }catch(error){
   if(error?.message!=='Duplicate client email')throw error;
   clientId=await db.findClientByEmail(tenant.id,customerEmail);
  }
 }
 // Idempotencia: el mismo pedido de la tienda no se registra dos veces.
 const title=quoteTitleForOrder(number);
 const existingQuoteId=await db.findQuoteByTitle(tenant.id,title);
 if(existingQuoteId){
  const existingOrder=await db.findOrderByQuote(tenant.id,existingQuoteId);
  return {clientId,quoteId:existingQuoteId,orderId:existingOrder?.id||null,orderFolio:existingOrder?.folio||null,
   totalCents:existingOrder?.totalCents||null,commerceTotalCents,existing:true};
 }
 const quote=await db.createQuote(token,slug,{
  title,clientName:customerName,clientId,
  notes:`Venta en línea Hubie Commerce · Pedido ${number} · Total tienda $${(commerceTotalCents/100).toFixed(2)} MXN`,
  vatRate:16,lines});
 const quoteId=quote?.quote?.id;
 if(!quoteId)throw Error('Invalid order');
 await db.setQuoteStatus(token,slug,quoteId,'accepted');
 const created=await db.createOrder(token,slug,{quoteId});
 const sale=created?.order;
 if(!sale?.id)throw Error('Invalid order');
 await db.setOrderStatus(token,slug,sale.id,{status:'confirmado'});
 await db.createOrderPayment(token,slug,sale.id,{
  amountCents:sale.totalCents,paidOn,method:'tarjeta',reference:number,
  notes:`Cobro Hubie Commerce · Pedido ${number}`});
 return {clientId,quoteId,orderId:sale.id,orderFolio:sale.folio,totalCents:sale.totalCents,commerceTotalCents,existing:false};
}

// Estado de la tienda para el panel de la empresa: lo pregunta a Hubie
// Commerce con la misma firma HMAC. Nunca tumba el panel: si Commerce no
// responde o no está vinculado, devuelve {linked:false}.
export async function fetchCommerceStatus({companySlug,commerceApiUrl,secret,fetchImpl}={}){
 const fetchFn=fetchImpl||globalThis.fetch;
 const base=String(commerceApiUrl||'').replace(/\/+$/,'');
 if(!base||!secret||!companySlug)return {linked:false};
 try{
  const path=`/api/link/status?company=${encodeURIComponent(companySlug)}`;
  const timestamp=String(Math.floor(Date.now()/1000));
  const signature=signLinkMessage(secret,timestamp,'GET',path,'');
  const res=await fetchFn(base+path,{method:'GET',headers:{
   'X-Hubie-Link-Timestamp':timestamp,'X-Hubie-Link-Signature':signature}});
  if(!res.ok)return {linked:false,error:`Commerce ${res.status}`};
  const data=await res.json();
  return data&&typeof data==='object'?data:{linked:false};
 }catch{
  return {linked:false,error:'Commerce no disponible'};
 }
}
