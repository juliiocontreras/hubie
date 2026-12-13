// Locally rendered, consistent line icons. No emoji placeholders or third-party CDN.
const ns='http://www.w3.org/2000/svg';
const paths={
 home:['path:M3 10.5 12 3l9 7.5','path:M5 9.5V21h14V9.5','path:M9 21v-8h6v8'],
 building:['rect:3 3 18 18 2','path:M9 21v-4h6v4','path:M7 7h.01M12 7h.01M17 7h.01M7 12h.01M12 12h.01M17 12h.01'],
 grid:['rect:3 3 7 7 1','rect:14 3 7 7 1','rect:3 14 7 7 1','rect:14 14 7 7 1'],
 users:['path:M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2','circle:9 7 4','path:M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75'],
 target:['circle:12 12 9','circle:12 12 5','circle:12 12 1'],
 calendar:['rect:3 5 18 16 2','path:M16 3v4M8 3v4M3 10h18','path:M8 15h2M14 15h2'],
 box:['path:M3 7 12 3l9 4v10l-9 4-9-4z','path:M3 7l9 5 9-5M12 12v9'],
 settings:['path:M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8','path:M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2 2-.07-.06A1.7 1.7 0 0 0 15.9 19.2L15 21h-6l-.9-1.8a1.7 1.7 0 0 0-1.83-.32l-.07.06-2-2 .06-.06A1.7 1.7 0 0 0 4.6 15L3 14v-4l1.6-1a1.7 1.7 0 0 0-.34-1.88L4.2 7.06l2-2 .07.06A1.7 1.7 0 0 0 8.1 4.8L9 3h6l.9 1.8a1.7 1.7 0 0 0 1.83.32l.07-.06 2 2-.06.06A1.7 1.7 0 0 0 19.4 9L21 10v4z'],
 palette:['path:M12 3a9 9 0 0 0-9 9 9 9 0 0 0 9 9h1.2a2.3 2.3 0 0 0 1.7-3.9 2.3 2.3 0 0 1 1.7-3.9H18a3 3 0 0 0 3-3A9 9 0 0 0 12 3z','circle:7 12 1','circle:8 8 1','circle:13 7 1','circle:17 10 1'],
 upload:['path:M12 16V3M7 8l5-5 5 5','path:M4 17v4h16v-4'],
 paperclip:['path:M8 12.5l7.1-7.1a3 3 0 0 1 4.2 4.2l-9.2 9.2a5 5 0 0 1-7.1-7.1l9.5-9.5'],
 file:['path:M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z','path:M14 2v6h6M8 13h8M8 17h6'],
 briefcase:['rect:3 7 18 14 2','path:M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18'],
 bell:['path:M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4'],
 chart:['path:M4 19V5M4 19h17','path:M8 14l4-4 4 3 4-7'],
 list:['path:M9 6h12M9 12h12M9 18h12M3 6h.01M3 12h.01M3 18h.01'],
 search:['circle:10.8 10.8 7.8','path:M16.5 16.5 21 21'],
 folder:['path:M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v10H3z'],
 money:['circle:12 12 9','path:M14.5 8.5a3 3 0 0 0-5 0c-2 3 5 3 5.5 5 1 3-4 4-6 2.5M12 5v14'],
 shield:['path:M12 2 21 6v6c0 6-4 9-9 10-5-1-9-4-9-10V6z','path:M8 12l3 3 5-6'],
 clipboard:['rect:5 4 14 18 2','rect:9 2 6 5 1','path:M9 12h6M9 16h6'],
 spark:['path:M12 2l2.6 7.4L22 12l-7.4 2.6L12 22l-2.6-7.4L2 12l7.4-2.6z'],
 plus:['path:M12 5v14M5 12h14'],
 logout:['path:M10 17l5-5-5-5M15 12H3','path:M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6'],
 chevron:['path:M6 9l6 6 6-6'],
 layers:['path:M3 9l9-6 9 6-9 6zM3 14l9 6 9-6'],
 truck:['path:M2 6h12v12H2zM14 10h4l4 4v4h-8','circle:6 19 2','circle:18 19 2'],
 receipt:['path:M4 2h16v20l-4-2-4 2-4-2-4 2zM8 7h8M8 11h8M8 15h5'],
 help:['circle:12 12 9','path:M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3','path:M12 17h.01'],
 check:['path:M20 6 9 17l-5-5'],
 clock:['circle:12 12 9','path:M12 7v5l3 2'],
 mail:['rect:2 4 20 16 2','path:M2 7l10 6L22 7'],
 send:['path:M22 2 11 13','path:M22 2 15 22l-4-9-9-4z'],
 shoppingCart:['path:M3 3h2l2.4 12.4A2 2 0 0 0 9.4 17h7.9a2 2 0 0 0 2-1.6L21 7H6','circle:10 21 1.5','circle:18 21 1.5']
};
paths.survey=['rect:4 3 16 18 2','path:M8 8h8M8 12h3M8 16h3','path:M14 14l2 2 4-5'];
paths.academy=['path:M2 9l10-5 10 5-10 5z','path:M6 11.5V16c0 1.7 2.7 3 6 3s6-1.3 6-3v-4.5','path:M22 9v5'];
paths.menu=['path:M4 7h16M4 12h16M4 17h16'];
paths.x=['path:M18 6 6 18M6 6l12 12'];
paths.arrowRight=['path:M5 12h14M13 6l6 6-6 6'];
paths.arrowUpRight=['path:M7 17L17 7M7 7h10v10'];
paths.columns=['rect:3 4 5 16 1','rect:10 4 5 10 1','rect:17 4 4 13 1'];
paths.pen=['path:M12 20h9','path:M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z'];
paths.barcode=['path:M4 5v14M8 5v14M11 5v10M15 5v14M19 5v14'];
paths.globe=['circle:12 12 9','path:M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18'];
paths.heart=['path:M12 20.5C7 16.5 3 13.3 3 9.3A4.8 4.8 0 0 1 12 6a4.8 4.8 0 0 1 9 3.3c0 4-4 7.2-9 11.2z'];
paths.percent=['path:M19 5 5 19','circle:7 7 2.5','circle:17 17 2.5'];
paths.wallet=['path:M3 7a2 2 0 0 1 2-2h13a1 1 0 0 1 1 1v2','path:M3 7v10a2 2 0 0 0 2 2h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1H5a2 2 0 0 1-2-2z','path:M16.5 14.5h.01'];
paths.warehouse=['path:M3 21V9l9-6 9 6v12','path:M7 21v-8h10v8M7 17h10'];
paths.scale=['path:M12 3v18M5 21h14','path:M12 6 6 6m6 0 6 0','path:M6 6l-2.5 6a3.5 3.5 0 0 0 5 0zM18 6l-2.5 6a3.5 3.5 0 0 0 5 0z'];
paths.award=['circle:12 9 6','path:M8.5 14 7 22l5-3 5 3-1.5-8'];
const toolIcons={
 C001:'users',C002:'target',C003:'folder',C004:'calendar',C005:'box',C006:'grid',C007:'wallet',
 C008:'chart',C009:'shield',C010:'bell',
 T001:'globe',T002:'heart',T003:'clipboard',T004:'list',T005:'columns',
 T006:'pen',T007:'file',T008:'shoppingCart',T009:'building',T010:'warehouse',
 T011:'layers',T012:'barcode',T013:'receipt',T014:'money',T015:'file',
 T016:'wallet',T017:'money',T018:'money',T019:'percent',T020:'chart',T021:'survey',T022:'academy',T023:'scale',T024:'truck',T025:'briefcase',T026:'users',T027:'clock',T028:'help',T029:'send',T030:'shoppingCart',T031:'wallet'
};
export function icon(name,size=18){
 const svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('width',String(size));svg.setAttribute('height',String(size));
 svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.8');
 svg.setAttribute('stroke-linecap','round');svg.setAttribute('stroke-linejoin','round');
 svg.setAttribute('aria-hidden','true');svg.classList.add('hubie-icon');
 for(const entry of paths[name]||paths.layers){
  const [tag,raw]=entry.split(':');let child;
  if(tag==='circle'){const [cx,cy,r]=raw.split(' ').map(Number);child=document.createElementNS(ns,'circle');for(const[k,v]of Object.entries({cx,cy,r}))child.setAttribute(k,String(v));}
  else if(tag==='rect'){const [x,y,width,height,rx]=raw.split(' ').map(Number);child=document.createElementNS(ns,'rect');for(const[k,v]of Object.entries({x,y,width,height,rx}))child.setAttribute(k,String(v));}
  else{child=document.createElementNS(ns,'path');child.setAttribute('d',raw);}
  svg.append(child);
 }
 return svg;
}
export const toolIcon=id=>icon(toolIcons[id]||'layers');
// Pastel tint per tool (visual only): one soft hue per module family, used by
// .company-icon[data-tint] in pwa-refined.css. Names follow the catalog:
// CRM purple, Agenda blue, Inventario mint, Cobros pink, Vendedores orange,
// Bots violet, Catálogos sky, Expedientes teal, Gastos amber, Reportes lavender.
const toolTints={
 C001:'crm',C002:'crm',C003:'expedientes',C004:'agenda',C005:'inventario',
 C006:'catalogos',C007:'gastos',C008:'reportes',C009:'vendedores',C010:'bots',
 T001:'crm',T002:'cobros',T003:'catalogos',T004:'agenda',T005:'reportes',
 T006:'expedientes',T007:'catalogos',T008:'inventario',T009:'vendedores',
 T010:'inventario',T011:'inventario',T012:'bots',T013:'cobros',T014:'cobros',
 T015:'gastos',T016:'gastos',T017:'cobros',T018:'gastos',T019:'vendedores',
 T020:'reportes',T021:'bots',T022:'crm',T023:'gastos',T024:'cobros',T025:'crm',T026:'crm',T027:'crm',T028:'cobros',T029:'bots',T030:'cobros',T031:'crm'
};
export const toolTint=id=>toolTints[id]||'crm';
export function decorateSidebar(sidebar){
 if(!sidebar)return;
 const mapping={overview:'home',companies:'building',create:'plus',detail:'settings',appearance:'palette',catalog:'grid'};
 for(const node of sidebar.querySelectorAll('.nav-item')){
  if(node.querySelector('svg'))continue;
  const key=node.dataset.view||node.dataset.home&&'overview';
  const type=node.id==='logout'?'logout':node.id==='appearance-nav'?'palette':mapping[key]||(node.matches('a')?'layers':'layers');
  const label=node.textContent.trim().replace(/^[^\p{L}\p{N}]+/u,'').trim();
  node.replaceChildren(icon(type),document.createTextNode(label));
 }
}
