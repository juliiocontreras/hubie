// Demo honesta (Julio 2026-12-15): las empresas ficticias de Madre dicen
// «Sin suscripción», nunca fingen estar al corriente.
import test from 'node:test';
import assert from 'node:assert/strict';
import {createDemoStore} from '../assets/demo-backend.js';
import {catalog} from '../platform/catalog.mjs';

test('demo Madre: Cobros y estado propio dicen Sin suscripción', async () => {
 const demo = createDemoStore(catalog);
 const {tenants} = await demo.request('/api/admin/billing');
 assert.ok(tenants.length >= 2);
 for (const t of tenants) {
  assert.equal(t.billingStatus, 'none');
  assert.equal(t.billingStatusLabel, 'Sin suscripción');
  assert.equal(t.balancePendingCents, 0);
 }
 const status = await demo.request('/api/billing/status?slug=comercio-demo');
 assert.equal(status.effectiveStatus, 'none');
 assert.equal(status.statusLabel, 'Sin suscripción');
 assert.equal(status.nextMonthlyChargeCents, 0);
});
