/* Hubie shared navigation — one source of truth for all public pages.
   Mismo markup que el header inyectado por el servidor (server.mjs /
   worker/src/enhance.mjs): logo oficial, menús agrupados con submenús
   e iconos SVG de línea. Si cambias uno, cambia el otro. */
(()=>{'use strict';
const header=document.querySelector('header.site-header');if(!header)return;
const chevron='<svg class="hubie-chevron" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';
const menuIcon='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
header.innerHTML='<div class="container nav"><a href="/index.html" class="hubie-brand" aria-label="Hubie, inicio"><picture><source srcset="/assets/hubie-logo-official.webp" type="image/webp"><img src="/assets/hubie-logo-official.png" alt="Hubie" width="176" height="46" decoding="async"></picture></a>'
+'<button class="hubie-menu-toggle" type="button" aria-expanded="false" aria-controls="hubie-main-nav" aria-label="Abrir menú">'+menuIcon+' <span>Menú</span></button>'
+'<nav id="hubie-main-nav" class="hubie-navigation" aria-label="Navegación principal">'
+'<a href="/index.html">Inicio</a>'
+'<details><summary>Suites'+chevron+'</summary><div class="hubie-submenu"><a href="/suite.html">Explorar Suites</a><a href="/suite.html">Beauty · Health · Realty · Commerce · Food · Office · Jobs · Pet · Academy · Events</a></div></details>'
+'<details><summary>Tools'+chevron+'</summary><div class="hubie-submenu"><a href="/tools.html">Explorar herramientas</a><a href="/tools.html#crm">CRM y clientes</a><a href="/tools.html#inventario">Inventario</a><a href="/tools.html#agenda">Agenda</a></div></details>'
+'<details><summary>Soluciones'+chevron+'</summary><div class="hubie-submenu"><a href="/servicios.html">Servicios profesionales</a><a href="/shop.html">Hubie Shop</a></div></details>'
+'<a href="/precios.html">Cotizador</a><a href="/contacto.html">Contacto</a>'
+'</nav><a href="/contacto.html" class="btn btn--primary btn--sm hubie-header-cta">Solicitar información</a></div>';
const toggle=header.querySelector('.hubie-menu-toggle'),nav=header.querySelector('.hubie-navigation');
const groups=Array.from(nav.querySelectorAll('details'));
function closeMenu(){
 nav.classList.remove('is-open');
 toggle.setAttribute('aria-expanded','false');
 toggle.setAttribute('aria-label','Abrir menú');
 groups.forEach(group=>{group.open=false;});
}
toggle.addEventListener('click',()=>{
 const next=!nav.classList.contains('is-open');
 if(!next){closeMenu();return;}
 nav.classList.add('is-open');
 toggle.setAttribute('aria-expanded','true');
 toggle.setAttribute('aria-label','Cerrar menú');
});
groups.forEach(group=>group.addEventListener('toggle',()=>{
 if(group.open)groups.forEach(other=>{if(other!==group)other.open=false;});
}));
document.addEventListener('pointerdown',event=>{
 if(!event.target.closest('.site-header'))closeMenu();
 else if(!event.target.closest('.hubie-navigation details'))groups.forEach(group=>{group.open=false;});
});
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'){closeMenu();toggle.focus();}
});
nav.querySelectorAll('a').forEach(link=>link.addEventListener('click',closeMenu));
window.addEventListener('resize',()=>{if(window.innerWidth>1050)closeMenu();});
})();
