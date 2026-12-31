import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

// El editor de apariencia genera dos selects (fondo del dashboard y del
// panel lateral). Antes el <label> no tenía for/id, así que los selects
// quedaban sin nombre accesible. Este test fija la corrección y que ambas
// copias (servidor y worker) no se desincronizan.
test('editor de apariencia: selects con label asociado en las dos copias', async () => {
  const [editor, worker] = await Promise.all([
    readFile('assets/appearance-ui.js', 'utf8'),
    readFile('worker/public/assets/appearance-ui.js', 'utf8'),
  ]);
  assert.equal(editor, worker, 'assets/ y worker/public/assets/ deben ser idénticas');
  assert.match(editor, /input\.id=id;tag\.htmlFor=id/);
  assert.match(editor, /presetId=0/);
});