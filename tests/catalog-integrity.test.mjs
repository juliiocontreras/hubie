import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const readCatalog = async () =>
  JSON.parse(await readFile(new URL('../assets/catalog.json', import.meta.url), 'utf8'));

// Falla si un id se repite dentro de una colección (dos suites/tools con la
// misma clave rompen la resolución por id en platform/catalog.mjs).
const noDuplicateIds = (items, label) => {
  const seen = new Set();
  for (const item of items) {
    assert.ok(item && typeof item.id === 'string' && item.id.length > 0, `${label}: sin id válido`);
    assert.ok(!seen.has(item.id), `${label}: id duplicado ${item.id}`);
    seen.add(item.id);
  }
};

test('catálogo: ids únicos por colección', async () => {
  const c = await readCatalog();
  for (const key of ['suites', 'tools', 'extras']) {
    assert.ok(Array.isArray(c[key]), `${key} debe ser un array`);
    noDuplicateIds(c[key], key);
  }
});

test('catálogo: precios numéricos y no negativos (quote puede ser null)', async () => {
  const c = await readCatalog();
  const check = (item, label) => {
    if (item.pricing === 'quote') {
      assert.equal(item.price, null, `${label} ${item.id} con pricing=quote debe tener price null`);
      return;
    }
    assert.equal(typeof item.price, 'number', `${label} ${item.id} price debe ser número`);
    assert.ok(item.price >= 0, `${label} ${item.id} price no puede ser negativo`);
  };
  c.suites.forEach(i => check(i, 'suite'));
  c.tools.forEach(i => check(i, 'tool'));
  c.extras.forEach(i => check(i, 'extra'));
});

test('catálogo: prefijos de id consistentes con la colección', async () => {
  const c = await readCatalog();
  const patterns = {suites: /^S\d{3}$/, tools: /^[CT]\d{3}$/, extras: /^E\d{3}$/};
  for (const [key, pattern] of Object.entries(patterns)) {
    for (const item of c[key]) assert.match(item.id, pattern, `${key}.id inválido: ${item.id}`);
  }
});

test('catálogo: reglas de cobro coherentes', async () => {
  const c = await readCatalog();
  const r = c.rules;
  assert.ok(r.depositRate > 0 && r.depositRate <= 1, 'depositRate debe estar entre 0 y 1');
  assert.ok(Number.isInteger(r.maxBalanceInstallments) && r.maxBalanceInstallments >= 1, 'maxBalanceInstallments inválido');
  assert.ok(typeof r.monthlyPlatformFee === 'number' && r.monthlyPlatformFee >= 0, 'monthlyPlatformFee inválido');
});

test('catálogo: herramientas con precio y sin precio son exhaustivas', async () => {
  const c = await readCatalog();
  const flags = c.tools.map(t => t.included);
  assert.ok(flags.some(Boolean), 'debe existir al menos una tool incluida');
  assert.ok(flags.some(v => !v), 'debe existir al menos una tool de pago');
  for (const t of c.tools) assert.equal(typeof t.included, 'boolean', `tool ${t.id} sin campo included`);
  for (const s of c.suites) assert.ok(Number.isInteger(s.users) && s.users >= 1, `suite ${s.id} users inválido`);
  for (const e of c.extras) assert.ok(['fixed', 'from', 'quote'].includes(e.pricing), `extra ${e.id} pricing inválido`);
});
