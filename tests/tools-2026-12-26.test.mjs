import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = p => readFileSync(new URL('../' + p, import.meta.url), 'utf8');

// Auditoría funcional 2026-12-26: los formularios de Portal, Lotes,
// Comisiones, Lealtad y Firmas no capturaban errores de la API: un envío
// vacío o inválido quedaba como promesa rechazada sin mensaje al usuario.
test('formularios p2 avisan el error en vez de fallar en silencio', () => {
  for (const [file, aviso] of [
    ['assets/portal-p2.js', 'No se pudo crear el acceso'],
    ['assets/lots-p2.js', 'No se pudo registrar el lote'],
    ['assets/commissions-p2.js', 'No se pudo crear la regla'],
    ['assets/loyalty-p2.js', 'No se pudieron guardar las reglas'],
    ['assets/signatures-p2.js', 'No se pudo guardar la firma'],
  ]) {
    const src = read(file);
    assert.match(src, /catch\(e\)\{ctx\.notice\(/, file + ' captura y avisa');
    assert.ok(src.includes(aviso), file + ' trae el aviso: ' + aviso);
  }
});

test('sin nombres internos de tablas en texto visible de tools', () => {
  for (const file of ['assets/lots-p2.js', 'assets/loyalty-p2.js']) {
    assert.doesNotMatch(read(file), /tenant_(notifications|collections)/, file);
  }
});
