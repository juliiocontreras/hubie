// Añadir herramientas por cuenta propia (Julio 2026-12-15): monto del
// catálogo + IVA, solo owner/admin, tool activa no se vuelve a cobrar, el
// webhook activa una sola vez y el abandono (sin pago) no activa nada.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createFakeDb} from './billing-fake-db.mjs';
import {quoteToolAddon} from '../platform/billing-domain.mjs';
import {listToolAddons, prepareToolPurchase} from '../platform/tool-purchase.mjs';
import {createCheckoutOrder} from '../platform/billing-store.mjs';
import {buildToolCheckoutSessionParams, handleStripeEvent} from '../platform/billing-webhook.mjs';
import {getTool} from '../platform/catalog.mjs';
import {createDemoStore} from '../assets/demo-backend.js';
import {catalog} from '../platform/catalog.mjs';

const depsOf = fake => ({executeSql: fake.executeSql, executeBatch: fake.executeBatch});
const ORG = 'org-1';

test('quoteToolAddon: precio de catálogo + IVA 16%, sin mensualidad', () => {
 const tool = getTool('T030'); // Punto de venta $4,900
 const q = quoteToolAddon('T030');
 assert.equal(q.setupSubtotalCents, tool.price * 100);
 assert.equal(q.setupVatCents, Math.round(tool.price * 100 * 0.16));
 assert.equal(q.setupTotalCents, q.setupSubtotalCents + q.setupVatCents);
 assert.equal(q.monthlyFeeCents, 0);
 assert.equal(q.balanceCents, 0);
 assert.throws(() => quoteToolAddon('C001'), /Invalid tool/); // incluida, no se vende
 assert.throws(() => quoteToolAddon('X999'), /Invalid tool/);
});

test('prepareToolPurchase: viewer/member rechazados, activa rechazada', async () => {
 const fake = createFakeDb({tenant_tools: [{organization_id: ORG, tool_id: 'T005', enabled: 1}]});
 await assert.rejects(() => prepareToolPurchase({organizationId: ORG, role: 'viewer', toolId: 'T030'}, depsOf(fake)), /Forbidden/);
 await assert.rejects(() => prepareToolPurchase({organizationId: ORG, role: 'member', toolId: 'T030'}, depsOf(fake)), /Forbidden/);
 await assert.rejects(() => prepareToolPurchase({organizationId: ORG, role: 'owner', toolId: 'T005'}, depsOf(fake)), /Tool already active/);
 const q = await prepareToolPurchase({organizationId: ORG, role: 'admin', toolId: 'T030'}, depsOf(fake));
 assert.equal(q.toolId, 'T030');
 // Otra empresa sin la tool activa sí puede comprarla (aislamiento).
 const other = await prepareToolPurchase({organizationId: 'org-2', role: 'owner', toolId: 'T005'}, depsOf(fake));
 assert.equal(other.toolId, 'T005');
});

test('listToolAddons: solo tools de pago, con IVA y estado por empresa', async () => {
 const fake = createFakeDb({tenant_tools: [{organization_id: ORG, tool_id: 'T005', enabled: 1}]});
 const tools = await listToolAddons(ORG, depsOf(fake));
 assert.equal(tools.length, catalog.tools.filter(t => t.price > 0).length);
 assert.ok(tools.every(t => t.totalCents === t.priceCents + t.vatCents));
 assert.equal(tools.find(t => t.id === 'T005').enabled, true);
 assert.equal(tools.find(t => t.id === 'T030').enabled, false);
});

async function seedOrder(fake, {sessionId = 'cs_tool_1'} = {}) {
 const quote = {...quoteToolAddon('T030'), suiteId: 'S001', buyerUserId: 'user-1'};
 await createCheckoutOrder(
  {id: 'order-tool-1', email: 'owner@demo.mx', quote, stripeSessionId: sessionId, organizationId: ORG},
  depsOf(fake));
 return quote;
}
const paidEvent = (id, sessionId = 'cs_tool_1') => ({
 id, type: 'checkout.session.completed',
 data: {object: {id: sessionId, customer: 'cus_1', payment_status: 'paid',
  metadata: {organization_id: ORG, type: 'tool_addon', tool_id: 'T030'}}}
});

test('webhook: pago confirmado activa la tool una sola vez, con pago y auditoría', async () => {
 const fake = createFakeDb({tenant_tools: [{organization_id: ORG, tool_id: 'T030', enabled: 0}]});
 await seedOrder(fake);
 const result = await handleStripeEvent(paidEvent('evt_tool_1'), {deps: depsOf(fake)});
 assert.equal(result.activated, true);
 assert.equal(fake.tables.tenant_tools.find(t => t.tool_id === 'T030').enabled, 1);
 const payments = fake.tables.tenant_payments.filter(p => p.type === 'tool_addon');
 assert.equal(payments.length, 1);
 assert.equal(payments[0].amount_cents, quoteToolAddon('T030').setupTotalCents);
 assert.equal(payments[0].status, 'paid');
 assert.equal(fake.tables.audit_events.filter(a => a.action === 'tenant.tool_purchased').length, 1);
 assert.equal(fake.tables.billing_checkout_orders[0].status, 'converted');
 // Reintento del mismo evento: duplicado, nada se duplica.
 const again = await handleStripeEvent(paidEvent('evt_tool_1'), {deps: depsOf(fake)});
 assert.equal(again.duplicate, true);
 // Evento nuevo para la misma orden ya convertida: no reprocesa.
 const redelivered = await handleStripeEvent(paidEvent('evt_tool_2'), {deps: depsOf(fake)});
 assert.equal(redelivered.alreadyConverted, true);
 assert.equal(fake.tables.tenant_payments.filter(p => p.type === 'tool_addon').length, 1);
 assert.equal(fake.tables.audit_events.filter(a => a.action === 'tenant.tool_purchased').length, 1);
});

test('abandono: sin pago confirmado no se activa nada', async () => {
 const fake = createFakeDb({tenant_tools: [{organization_id: ORG, tool_id: 'T030', enabled: 0}]});
 await seedOrder(fake);
 // Checkout abandonado = nunca llega el evento; la tool sigue apagada.
 assert.equal(fake.tables.tenant_tools[0].enabled, 0);
 // Completado pero sin pagar (método asíncrono): tampoco activa.
 const unpaid = paidEvent('evt_tool_unpaid');
 unpaid.data.object.payment_status = 'unpaid';
 const result = await handleStripeEvent(unpaid, {deps: depsOf(fake)});
 assert.equal(result.ignored, true);
 assert.equal(fake.tables.tenant_tools[0].enabled, 0);
 assert.equal(fake.tables.tenant_payments.length, 0);
});

test('buildToolCheckoutSessionParams: payment único, monto del catálogo', () => {
 const quote = quoteToolAddon('T021'); // Encuesta $2,100 + IVA
 const params = buildToolCheckoutSessionParams(
  {quote, email: 'owner@demo.mx', organizationId: ORG, orderId: 'o1', origin: 'https://hubie.example', slug: 'mi-empresa'});
 assert.equal(params.mode, 'payment');
 assert.equal(params.line_items.length, 1);
 assert.equal(params.line_items[0].price_data.unit_amount, 210000 + 33600);
 assert.match(params.success_url, /view=billing.*tool=ok/);
 assert.match(params.cancel_url, /tool=cancelado/);
 assert.equal(params.metadata.type, 'tool_addon');
});

test('demo: available con precios y compra simulada honesta', async () => {
 const demo = createDemoStore(catalog);
 const {organizations} = await demo.request('/api/app/organizations');
 const slug = organizations[1].slug; // segunda empresa demo, sin las 41
 const {tools} = await demo.request('/api/app/' + slug + '/tools/available');
 assert.ok(tools.length > 0 && tools.every(t => t.totalCents === t.priceCents + t.vatCents));
 const inactive = tools.find(t => !t.enabled);
 assert.ok(inactive, 'la segunda empresa demo tiene tools por añadir');
 const r = await demo.request('/api/app/' + slug + '/tools/purchase',
  {method: 'POST', body: JSON.stringify({toolId: inactive.id})});
 assert.equal(r.demo, true);
 assert.match(r.message, /no se hizo ningún cargo/);
 const after = await demo.request('/api/app/' + slug + '/tools/available');
 assert.equal(after.tools.find(t => t.id === inactive.id).enabled, true);
 await assert.rejects(
  () => demo.request('/api/app/' + slug + '/tools/purchase',
   {method: 'POST', body: JSON.stringify({toolId: inactive.id})}),
  /Tool already active/);
});
