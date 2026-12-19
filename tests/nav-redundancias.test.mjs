import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// Contrato de navegación sin redundancias (auditoría 2026-12-19): cada
// destino tiene una sola puerta. Si un destino ya vive en la topline, el
// encabezado o Mi cuenta, no se repite en el sidebar ni en tarjetas.
const read=rel=>readFileSync(new URL('../'+rel,import.meta.url),'utf8');
const appHtml=read('app/index.html');
const appConsole=read('assets/app-console.js');
const onboarding=read('assets/onboarding.js');
const madreHtml=read('madre/app.html');
const adminConsole=read('assets/admin-console.js');
const catalog=read('assets/catalog.json');
const madreSidebar=madreHtml.slice(madreHtml.indexOf('<aside'),madreHtml.indexOf('</aside>'));

test('cliente: C010 solo en la campana y C009 fuera del nav para owner/admin',()=>{
 // El filtro de navegación excluye C010 siempre y C009 solo a owner/admin
 // (member/viewer lo conservan si lo tienen autorizado).
 assert.match(appConsole,/const navTools=\(\)=>config\.tools\.filter\(t=>t\.id!=='C010'&&t\.id!=='C008'&&!\(t\.id==='C009'&&\['owner','admin'\]\.includes\(config\.tenant\.role\)\)\)/);
 // Sidebar (destacados y grupos) y tarjetas «Mis herramientas» usan el filtro.
 assert.equal(appConsole.split('navTools()').length-1,3,'tarjetas + destacados + grupos');
 assert.doesNotMatch(appConsole,/for\(const tool of config\.tools\)/);
 // Ninguna sale del catálogo: solo de la navegación.
 assert.match(catalog,/"id": "C009"/);
 assert.match(catalog,/"id": "C010"/);
 // La campana es la única puerta y se marca activa en su vista.
 assert.match(appHtml,/id="notifications-bell"/);
 assert.match(appConsole,/\$\('notifications-bell'\)\.setAttribute\('aria-current','page'\)/);
 assert.match(appConsole,/\$\('notifications-bell'\)\?\.removeAttribute\('aria-current'\)/);
 // Mi cuenta → Equipo sigue siendo la puerta de owner/admin.
 assert.match(appHtml,/id="team-nav"/);
});

test('cliente: sin Acciones rápidas; quedan insights y Mis herramientas',()=>{
 assert.doesNotMatch(appHtml,/Acciones rápidas|home-quick-actions/);
 assert.doesNotMatch(appConsole,/home-quick-actions/);
 assert.match(appHtml,/id="home-dashboard"/);
 assert.match(appHtml,/id="module-cards"/);
 assert.match(appHtml,/Mis herramientas/);
});

test('cliente: Guía de primer uso navega a Vista general antes del scroll',()=>{
 assert.match(onboarding,/createTextNode\('Guía de primer uso'\)/);
 assert.doesNotMatch(onboarding,/createTextNode\('Soporte'\)/);
 const click=onboarding.slice(onboarding.indexOf('supportBtn.onclick'));
 assert.ok(click.indexOf('showHome?.()')<click.indexOf('card.scrollIntoView'),'primero Vista general, luego scroll');
 assert.match(appConsole,/mountOnboardingGuide\(\{[^}]*showHome:home\}\)/);
});

test('cliente y Madre: el logo navega sin recargar',()=>{
 assert.match(appConsole,/querySelector\('\.sidebar \.brand'\)\.addEventListener\('click',ev=>\{ev\.preventDefault\(\);if\(config\)home\(\);\}\)/);
 assert.match(adminConsole,/querySelector\('\.sidebar \.brand'\)\?\.addEventListener\('click',ev=>\{ev\.preventDefault\(\);closeMobileNav\(\);screen\('overview'\);\}\)/);
 // Sin reescritura del href en demo: ya no hay recarga que conservar.
 assert.doesNotMatch(appConsole,/\.brand'\)\.href=/);
 assert.doesNotMatch(adminConsole,/\.brand'\)\.href=/);
});

test('cliente: el buscador local se etiqueta como filtro de la lista',()=>{
 assert.match(appHtml,/id="record-search" class="search" aria-label="Filtrar en esta lista" placeholder="Filtrar en esta lista"/);
 // El global sigue siendo el de buscar en la empresa (aria-label);
 // el placeholder se acortó para no truncarse en móvil (equilibrio).
 assert.match(appHtml,/id="global-search-input"[^>]*placeholder="Buscar…" aria-label="Buscar en mi empresa"/);
});

test('Madre: crear empresa sin entrada en el sidebar ni botón en el Resumen',()=>{
 assert.doesNotMatch(madreSidebar,/data-view="create"/);
 assert.doesNotMatch(madreHtml,/Crear Suite de cliente<\/button>/);
 assert.doesNotMatch(madreHtml,/premium-action-panel/);
 // Quedan el CTA del encabezado, «Nueva empresa» en Empresas y los tiles
 // de Suite con preselección.
 assert.match(madreHtml,/id="create-company-cta" data-view="create">Crear nueva empresa/);
 assert.match(madreHtml,/data-view="create">Nueva empresa/);
 assert.match(adminConsole,/\$\('create-suite'\)\.value=item\.id;screen\('create'\)/);
 // Dentro de la propia vista Crear, el CTA del encabezado se oculta.
 assert.match(adminConsole,/createCta\.hidden=view==='create'/);
});

test('Madre: un solo buscador, el de la topline',()=>{
 assert.doesNotMatch(madreHtml,/filter-companies/);
 assert.doesNotMatch(adminConsole,/filter-companies/);
 assert.match(madreHtml,/id="global-search"/);
 // El filtro local y el estado vacío leen/limpian el buscador de la topline.
 assert.match(adminConsole,/const q=\$\('global-search'\)\.value\.toLowerCase\(\)\.trim\(\);/);
 assert.equal(adminConsole.split("$('global-search').value='';filterCompanies();").length-1,2,'ambos estados vacíos limpian la topline');
});

test('Madre: Resumen sin Gestionar ni Personalizar fondos duplicados',()=>{
 assert.doesNotMatch(madreHtml,/>Gestionar /);
 assert.doesNotMatch(madreHtml,/Personalizar fondos/);
 // Quedan «Ver catálogo» en Plantillas, Catálogo y Apariencia en el sidebar.
 assert.match(madreHtml,/data-view="catalog">Ver catálogo/);
 assert.match(madreSidebar,/data-view="catalog"/);
 assert.match(madreSidebar,/data-view="appearance"/);
});

test('Madre: Configurar cliente fuera del sidebar; se entra tocando una empresa',()=>{
 assert.doesNotMatch(madreSidebar,/data-view="detail"/);
 assert.doesNotMatch(madreHtml,/Configurar cliente<\/button>/);
 // La vista detalle sigue existiendo y se alcanza desde la lista.
 assert.match(madreHtml,/id="view-detail"/);
 assert.match(adminConsole,/btn\.addEventListener\('click',\(\)=>openDetail\(t\.id\)\)/);
 // Lo que no se toca: Abrir PWA genérico y de ficha, Ver todas.
 assert.match(madreSidebar,/Abrir PWA de cliente/);
 assert.match(madreHtml,/id="detail-open"/);
 assert.match(madreHtml,/data-view="companies">Ver todas/);
});
