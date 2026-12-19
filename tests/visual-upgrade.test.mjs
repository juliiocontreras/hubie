import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
test('navigation CSS provides reduced-motion support and ambient animation',async()=>{
 const css=await readFile('assets/navigation.css','utf8');
 assert.match(css,/@media\s*\(prefers-reduced-motion:\s*reduce\)/);
 assert.match(css,/hubie-ambient/);
});
