// v12 — minlength/maxlength 2-160 en el formulario de edición del cliente:
// coincide con la validación del servidor (platform/catalog.mjs) y evita el
// error 400 después de enviar. Sin cambios de ruta ni de activos.
// v11 — el backend de demo se carga bajo demanda (?demo=1), no se precachea:
// evitaría descargar ~289 KB en cada instalación del PWA.
const CACHE='hubie-madre-pwa-premium-v12';
const FILES=['/madre/app.html','/assets/pwa-console.css','/assets/pwa-refined.css','/assets/pwa-navigation.css',
 '/assets/appearance-ui.js','/assets/media-ui.js','/assets/ui-icons.js','/assets/admin-console.js',
 '/assets/import-ui.js','/assets/notifications.js','/assets/invitations-ui.js','/assets/audit-ui.js','/assets/catalog.json','/assets/search.css','/assets/hubie-logo-official.webp','/assets/icon-192.png','/assets/icon-512.png','/assets/favicon.svg'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('hubie-madre-')&&k!==CACHE).map(k=>caches.delete(k)))));self.clients.claim();});
self.addEventListener('fetch',e=>{
 const url=new URL(e.request.url);
 if(e.request.method!=='GET'||url.origin!==self.location.origin||url.pathname.startsWith('/api/'))return;
 if(e.request.mode==='navigate'){
  e.respondWith(fetch(e.request,{cache:'no-store'}).catch(()=>caches.match('/madre/app.html')));return;
 }
 if(FILES.includes(url.pathname))
  e.respondWith(fetch(e.request,{cache:'no-store'}).then(async response=>{
   if(response.ok){const cache=await caches.open(CACHE);await cache.put(url.pathname,response.clone());}
   return response;
  }).catch(()=>caches.match(url.pathname)));
});
