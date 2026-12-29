// Private browser-local candidate pages. Only this subdirectory is controlled.
self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 if(url.origin!==self.location.origin||event.request.method!=='GET')return;
 if(url.pathname.includes('/processes/static/')||url.pathname.endsWith('/favicon.png')||url.pathname.endsWith('/sw.js'))return;
 event.respondWith(caches.open('living-studio-explore-candidates-v1').then(cache=>cache.match(event.request)).then(hit=>hit||fetch(event.request)));
});
