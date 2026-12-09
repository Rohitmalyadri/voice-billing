self.addEventListener('install', event =>
  event.waitUntil(
    caches
      .open('voice-billing-v2')
      .then(cache =>
        cache.addAll(['/static/style.css', '/static/print.css', '/static/app.js', '/static/settings.js'])
      )
  )
);
self.addEventListener('fetch', event => {
  if (event.request.method === 'GET' && event.request.url.includes('/static/')) {
    event.respondWith(caches.match(event.request).then(hit => hit || fetch(event.request)));
  }
});
