(()=>{'use strict';const grid=document.getElementById('suite-catalog');if(!grid)return;const core=document.getElementById('core-list');const sector=document.getElementById('sector-preview');const specs={Beauty:{desc:'Organiza citas, clientes y servicios en una experiencia unificada.',features:['Clientes','Agenda','Catálogo'],color:'#b14f98',audience:'Para salones, barberías, spas y estudios de uñas.',scene:'scene-beauty',toolIds:["T001", "T002", "T021", "T014"]},Health:{desc:'Coordina atención, expedientes y agenda desde un solo lugar.',features:['Expedientes','Agenda','Clientes'],color:'#159a9c',audience:'Para clínicas, consultorios y terapeutas.',scene:'scene-health',toolIds:["T001", "T007", "T014", "T021"]},Realty:{desc:'Centraliza prospectos, inmuebles y seguimiento comercial.',features:['CRM','Clientes','Expedientes'],color:'#6773d5',audience:'Para inmobiliarias y asesores.',scene:'scene-realty',toolIds:["T013", "T007", "T006", "T029"]},Commerce:{desc:'Conecta tu catálogo, inventario y relación con clientes.',features:['Catálogo','Inventario','Clientes'],color:'#158ac4',audience:'Para tiendas y comercio en general.',scene:'scene-commerce',toolIds:["T030", "T024", "T008", "T010"]},Food:{desc:'Gestiona información de clientes, catálogo y gastos.',features:['Catálogo','Gastos','Dashboard'],color:'#d78c2b',audience:'Para restaurantes, cafeterías y cocinas.',scene:'scene-food',toolIds:["T030", "T011", "T008", "T016"]},Office:{desc:'Mantén ordenados tus proyectos, clientes y actividades.',features:['CRM','Agenda','Dashboard'],color:'#4579c5',audience:'Para oficinas, despachos y servicios.',scene:'scene-office',toolIds:["T025", "T004", "T013", "T023"]},Jobs:{desc:'Organiza contactos, expedientes y seguimiento de procesos.',features:['CRM','Expedientes','Clientes'],color:'#c96d56',audience:'Para reclutamiento y recursos humanos.',scene:'scene-jobs',toolIds:["T026", "T027", "T007", "T022"]},Pet:{desc:'Coordina citas, clientes y servicios para el cuidado animal.',features:['Clientes','Agenda','Catálogo'],color:'#43a978',audience:'Para veterinarias, estética y cuidado animal.',scene:'scene-pet',toolIds:["T001", "T002", "T014", "T021"]},Academy:{desc:'Centraliza registros, expedientes y actividades.',features:['Expedientes','Agenda','Clientes'],color:'#8864bd',audience:'Para escuelas, cursos y academias.',scene:'scene-academy',toolIds:["T022", "T007", "T014", "T001"]},Events:{desc:'Da seguimiento a clientes, agenda y control operativo.',features:['CRM','Agenda','Gastos'],color:'#298fa5',audience:'Para organizadores de eventos y salones.',scene:'scene-events',toolIds:["T013", "T003", "T014", "T029"]}};const vectors={"Beauty":"<path d=\"M12 3c-1 5-4 8-9 9 5 1 8 4 9 9 1-5 4-8 9-9-5-1-8-4-9-9Z\"/>","Health":"<path d=\"M9 3h6v6h6v6h-6v6H9v-6H3V9h6z\"/>","Realty":"<path d=\"m3 11 9-8 9 8v10H3z\"/><path d=\"M9 21v-7h6v7\"/>","Commerce":"<path d=\"M4 9h16l-1 12H5L4 9Z\"/><path d=\"M9 9V7a3 3 0 0 1 6 0v2\"/>","Food":"<path d=\"M4 3v7a3 3 0 0 0 6 0V3M7 3v18M17 21V3c-4 3-4 9 0 11h3\"/>","Office":"<rect x=\"4\" y=\"3\" width=\"16\" height=\"18\" rx=\"2\"/><path d=\"M9 7h2m3 0h2M9 11h2m3 0h2M9 15h6M10 21v-3h4v3\"/>","Jobs":"<rect x=\"3\" y=\"7\" width=\"18\" height=\"14\" rx=\"2\"/><path d=\"M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13c6 4 12 4 18 0\"/>","Pet":"<circle cx=\"7\" cy=\"7\" r=\"1.5\"/><circle cx=\"12\" cy=\"5\" r=\"1.5\"/><circle cx=\"17\" cy=\"7\" r=\"1.5\"/><circle cx=\"20\" cy=\"11\" r=\"1.5\"/><path d=\"M12 12c-3 0-7 4-7 7 0 2 2 3 4 2 2-1 4-1 6 0 2 1 4 0 4-2 0-3-4-7-7-7Z\"/>","Academy":"<path d=\"m2 9 10-5 10 5-10 5L2 9ZM6 12v6c4 3 8 3 12 0v-6M22 9v8\"/>","Events":"<rect x=\"3\" y=\"5\" width=\"18\" height=\"16\" rx=\"2\"/><path d=\"M7 3v4m10-4v4M3 10h18m-12 4h2m3 0h2m-7 4h2\"/>"};const iconSvg=name=>'<svg class="hc-sector-glyph" viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(vectors[name]||vectors.Office)+'</svg>';const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));const money=n=>new Intl.NumberFormat('es-MX',{style:'currency',currency:'MXN',maximumFractionDigits:0}).format(n);const chevron='<svg class="hc-suite__chev" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>';
let catalog=null;
function pick(s,open=true){
 const name=s.name.replace('Hubie ','').replace(' Suite','');const spec=specs[name]||specs.Office;
 sector.style.setProperty('--sector-color',spec.color);
 document.getElementById('sector-label').textContent=name+' Suite';
 document.getElementById('sector-name').textContent=name+' Suite';
 document.getElementById('sector-icon').innerHTML=iconSvg(name);
 document.getElementById('sector-description').textContent=spec.desc;
 ['one','two','three'].forEach((k,i)=>document.getElementById('sector-feature-'+k).textContent=spec.features[i]);
 document.getElementById('sector-price').textContent='Desde '+money(s.price)+' MXN + IVA';
 document.getElementById('sector-cta').href='/precios.html?suite='+encodeURIComponent(s.id);
 grid.querySelectorAll('[data-suite]').forEach(card=>{
   const current=card.dataset.suite===s.id;
   const isOpen=current&&open;
   card.classList.toggle('is-selected',current);
   card.classList.toggle('is-open',isOpen);
   const head=card.querySelector('.hc-suite__head');
   if(head)head.setAttribute('aria-expanded',String(isOpen));
   const detail=card.querySelector('.hc-suite__detail');
   if(detail)detail.setAttribute('aria-hidden',String(!isOpen));
 });
}
async function init(){try{
 const res=await fetch('/assets/catalog.json');if(!res.ok)throw Error('catalog');
 const data=await res.json();catalog=data;
 if(!Array.isArray(data.suites)||!Array.isArray(data.tools))throw Error('catalog');
 const byId=Object.fromEntries(data.tools.map(t=>[t.id,t]));
 const coreTools=data.tools.filter(t=>t.included&&!['C008','C009','C010'].includes(t.id));
 grid.innerHTML=data.suites.map(s=>{
  const name=s.name.replace('Hubie ','').replace(' Suite','');const spec=specs[name]||specs.Office;
  const giro=(spec.toolIds||[]).map(id=>byId[id]).filter(Boolean);
  const toolLine=t=>'<li><b>'+esc(t.name)+'</b> — '+esc(t.description||'')+'</li>';
  return '<article class="hc-suite" data-suite="'+esc(s.id)+'" style="--suite-bg:'+spec.color+'20;--suite-accent:'+spec.color+'">'
  +'<button type="button" class="hc-suite__head" aria-expanded="false" aria-controls="suite-detail-'+esc(s.id)+'">'
  +'<span class="hc-suite__icon" aria-hidden="true">'+iconSvg(name)+'</span><b>'+esc(name)+'</b>'
  +'<span class="hc-suite__more">Ver qué incluye '+chevron+'</span></button>'
  +'<div class="hc-suite__detail" id="suite-detail-'+esc(s.id)+'" role="region" aria-label="Descripción de la Suite '+esc(name)+'" aria-hidden="true"><div class="hc-suite__detail-in"><div class="hc-suite__detail-body">'
  +(spec.scene?'<img src="/assets/'+spec.scene+'.svg" width="560" height="470" loading="lazy" alt="Ilustración conceptual de Hubie '+esc(name)+'">':'')
  +'<p>'+esc(spec.desc)+'</p>'
  +(spec.audience?'<p class="hc-suite__for">'+esc(spec.audience)+'</p>':'')
  +'<p class="hc-suite__for"><b>Incluye el Core:</b></p><ul class="hc-suite__tools">'+coreTools.map(toolLine).join('')+'</ul>'
  +(giro.length?'<p class="hc-suite__for"><b>Para tu giro:</b></p><ul class="hc-suite__tools">'+giro.map(toolLine).join('')+'</ul>':'')
  +'<p class="hc-suite__price">Configuración desde '+money(s.price)+' MXN + IVA<small>Mensualidad de plataforma $949 MXN/mes + IVA. Se cotiza por Suite, sin precios por herramienta.</small></p>'
  +'<a class="hc-cta" href="/precios.html?suite='+encodeURIComponent(s.id)+'">Cotizar esta Suite</a>'
  +'</div></div></div></article>'}).join('');
 core.innerHTML=data.tools.filter(t=>t.included).map(t=>'<span class="hc-pill"><i><svg class="hubie-arrow" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></i>'+esc(t.name)+'</span>').join('');
 grid.addEventListener('click',e=>{
   const head=e.target.closest('.hc-suite__head');if(!head)return;
   const card=head.closest('[data-suite]');
   const selected=data.suites.find(s=>s.id===card.dataset.suite);if(!selected)return;
   const wasOpen=card.classList.contains('is-open');
   pick(selected,!wasOpen);
 });
 const requested=new URLSearchParams(location.search).get('suite');
 pick(data.suites.find(s=>s.id===requested)||data.suites[0],Boolean(requested));
}catch{grid.textContent='No pudimos cargar las Suites. Consulta el cotizador.'}}
init()})();