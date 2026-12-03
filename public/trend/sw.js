// 추세 감별사 앱: 화면은 네트워크 먼저(새 버전 바로 반영), 끊기면 저장본. 시세(/api)는 저장하지 않음.
const C='tt-v4',SHELL=['/trend/','/trend/data.json','/trend/replay.json','/trend/fund2.json','/trend/icon2-192.png','/trend/mark.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(SHELL)).catch(()=>{}));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||u.pathname.startsWith('/api/'))return;
  e.respondWith(fetch(e.request,e.request.mode==='navigate'?{cache:'no-store'}:{}).then(r=>{if(r.ok){const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true}).then(r=>r||caches.match('/trend/'))))});
