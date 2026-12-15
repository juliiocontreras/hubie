import {catalog} from './catalog.mjs';
import {quoteToolAddon, VAT_RATE} from './billing-domain.mjs';
import {executeSql} from '../database.mjs';
// Añadir herramientas por cuenta propia (Julio 2026-12-15). Solo owner/admin
// de la propia empresa; el monto siempre sale del catálogo en servidor.
// Madre sigue activando/desactivando gratis desde la ficha (admin).
const rows = r => r?.rows?.map(row => row.map(x => x?.value ?? null)) ?? [];
const db = deps => ({sql: deps?.executeSql ?? executeSql});

export async function listEnabledToolIds(organizationId, deps = {}) {
 const r = await db(deps).sql(
  'SELECT tool_id FROM tenant_tools WHERE organization_id=? AND enabled=1', [organizationId]);
 return rows(r).map(row => row[0]);
}

// Tools de pago del catálogo con su precio de configuración + IVA y si la
// empresa ya la tiene activa. Las incluidas (precio 0) no se venden.
export async function listToolAddons(organizationId, deps = {}) {
 const enabled = new Set(await listEnabledToolIds(organizationId, deps));
 return catalog.tools.filter(t => t.price > 0).map(t => {
  const q = quoteToolAddon(t.id);
  return {
   id: t.id, name: t.name, description: t.description ?? '', group: t.group ?? '',
   priceCents: q.setupSubtotalCents, vatCents: q.setupVatCents, totalCents: q.setupTotalCents,
   vatRate: VAT_RATE, enabled: enabled.has(t.id)
  };
 });
}

// Valida rol, tool y que no esté ya activa; devuelve la cotización lista
// para crear la sesión de Stripe y la orden. No cobra nada.
export async function prepareToolPurchase({organizationId, role, toolId}, deps = {}) {
 if (!['owner', 'admin'].includes(role)) throw Error('Forbidden');
 const quote = quoteToolAddon(toolId);
 const enabled = await listEnabledToolIds(organizationId, deps);
 if (enabled.includes(quote.toolId)) throw Error('Tool already active');
 return quote;
}
