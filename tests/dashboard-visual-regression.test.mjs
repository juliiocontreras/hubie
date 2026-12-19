import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const madre=readFileSync(new URL('../madre/app.html',import.meta.url),'utf8');
const suite=readFileSync(new URL('../app/index.html',import.meta.url),'utf8');
const madreSW=readFileSync(new URL('../madre/sw.js',import.meta.url),'utf8');
const clientSW=readFileSync(new URL('../app/sw.js',import.meta.url),'utf8');

test('Madre renders actual premium dashboard sections, not the old marketing-style hero',()=>{
 assert.match(madre,/Bienvenido a Hubie Madre/);
 assert.match(madre,/id="madre-suite-distribution"/);
 // El panel de acción del Resumen se retiró (duplicaba Apariencia del
 // sidebar y Crear del encabezado): no debe volver.
 assert.doesNotMatch(madre,/id="madre-theme-quick"/);
 assert.doesNotMatch(madre,/premium-action-panel/);
 assert.doesNotMatch(madre,/Una sola plataforma\.\s*<br>Infinitas configuraciones/);
});
test('client dashboard gives CRM data visualization and own actual KPI cards without generic old hero',()=>{
 assert.match(suite,/id="home-pipeline-chart"/);
 assert.match(suite,/id="home-dashboard"/);
 // «Acciones rápidas» se retiró: prometía crear y solo abría el módulo,
 // duplicando sidebar, insights y «Mis herramientas».
 assert.doesNotMatch(suite,/id="home-quick-actions"/);
 assert.doesNotMatch(suite,/Acciones rápidas/);
 assert.match(suite,/Mis herramientas/);
 assert.doesNotMatch(suite,/La operación de tu empresa en un solo lugar\./);
});
test('both service workers allow fresh page navigations and versioned styles',()=>{
 for(const source of [madreSW,clientSW]){
  assert.match(source,/e\.request\.mode==='navigate'/);
  assert.match(source,/pwa-(?:premium-v2|surveys-v4)/);
 }
});
