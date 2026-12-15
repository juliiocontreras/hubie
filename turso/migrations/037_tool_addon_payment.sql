-- 037: compra de herramienta adicional por cuenta propia (Julio 2026-12-15).
-- tenant_payments.type gana 'tool_addon' (pago único de configuración de una
-- tool comprada desde la suite). SQLite no puede ampliar un CHECK: se
-- recrea la tabla conservando filas e índices. Aditiva en datos.
CREATE TABLE tenant_payments_new(
 organization_id TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
 id TEXT NOT NULL,
 type TEXT NOT NULL CHECK(type IN ('deposit','balance','monthly','tool_addon')),
 amount_cents INTEGER NOT NULL CHECK(amount_cents>=0),
 currency TEXT NOT NULL DEFAULT 'MXN',
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','paid','failed','refunded')),
 stripe_payment_intent_id TEXT,
 stripe_invoice_id TEXT,
 stripe_checkout_session_id TEXT,
 installments_total INTEGER NOT NULL DEFAULT 1 CHECK(installments_total BETWEEN 1 AND 6),
 installment_number INTEGER NOT NULL DEFAULT 1 CHECK(installment_number BETWEEN 1 AND 6),
 due_at TEXT,
 paid_at TEXT,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(organization_id,id)
);
INSERT INTO tenant_payments_new(organization_id,id,type,amount_cents,currency,status,stripe_payment_intent_id,stripe_invoice_id,stripe_checkout_session_id,installments_total,installment_number,due_at,paid_at,created_at)
 SELECT organization_id,id,type,amount_cents,currency,status,stripe_payment_intent_id,stripe_invoice_id,stripe_checkout_session_id,installments_total,installment_number,due_at,paid_at,created_at FROM tenant_payments;
DROP TABLE tenant_payments;
ALTER TABLE tenant_payments_new RENAME TO tenant_payments;
CREATE INDEX IF NOT EXISTS idx_payments_tenant_type ON tenant_payments(organization_id,type,status);
CREATE UNIQUE INDEX IF NOT EXISTS idx_payments_stripe_invoice ON tenant_payments(stripe_invoice_id) WHERE stripe_invoice_id IS NOT NULL;
