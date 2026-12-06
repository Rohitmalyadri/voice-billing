self.addEventListener('install', event => event.waitUntil(caches.open('voice-billing-v1').then(cache => cache.addAll(['/static/style.css','/static/app.js']))));
self.addEventListener('fetch', event => { if(event.request.method === 'GET' && event.request.url.includes('/static/')) event.respondWith(caches.match(event.request).then(hit => hit || fetch(event.request))); });
