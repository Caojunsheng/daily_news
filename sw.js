const key='morning-v2'
self.oninstall=e=>e.waitUntil(caches.open(key).then(c=>c.addAll(['./','data.json','icon.svg','app.webmanifest'])).then(()=>self.skipWaiting()))
self.onactivate=e=>e.waitUntil(self.clients.claim())
self.onfetch=e=>{
 let r=e.request
 if(r.method!='GET'||!r.url.startsWith(self.registration.scope)||r.url.includes('.mp3'))return
 e.respondWith(fetch(r).then(a=>{if(a.ok){let b=a.clone();caches.open(key).then(c=>c.put(r,b)).catch(()=>{})}return a}).catch(()=>caches.open(key).then(c=>c.match(r,{ignoreSearch:true}))))
}
