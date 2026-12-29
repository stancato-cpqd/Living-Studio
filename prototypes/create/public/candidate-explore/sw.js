// Each preview has an immutable, browser-local namespace. Never request
// candidate JSON from the network, or fall back to another candidate.
self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url);
 const scope=new URL(self.registration.scope);
 if(url.origin!==scope.origin||event.request.method!=='GET'||!url.pathname.startsWith(scope.pathname))return;
 const relative=url.pathname.slice(scope.pathname.length);
 const match=relative.match(/^preview\/([a-f0-9-]{36})\/(.+)$/);
 if(!match)return;
 const path=match[2];
 // Do not propagate the shared asset response URL: module import.meta.url
 // and CSS relative references must remain inside the preview namespace.
 const shared=async path=>{
  const response=await fetch(new URL(path,scope),{redirect:'error'});
  return new Response(response.body,{status:response.status,statusText:response.statusText,headers:response.headers});
 };
 const missing=()=>new Response('Prévia local indisponível. Gere novamente no Create.',{status:404});
 if(path.startsWith('process-data/')){
  event.respondWith(caches.open('living-studio-explore-candidates-v2').then(cache=>cache.match(event.request)).then(hit=>hit||missing()));
 }else if(path.startsWith('processes/static/')||/^(?:explore-(?:2d|3d|classic)\.html|runtime-[a-z-]+\.mjs|candidate-banner\.js|favicon\.png)$/.test(path)){
  event.respondWith(shared(path));
 }else if(path==='index.html'){
  event.respondWith(shared('candidate-home.html'));
 }else{
  event.respondWith(missing());
 }
});
