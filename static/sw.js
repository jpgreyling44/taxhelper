const CACHE_NAME = 'taxhelper-v1';

// Assets to pre-cache on install
const PRECACHE_URLS = [
  '/',
  '/static/style.css',
  '/static/manifest.json',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png',
  '/welcome',
];

// Install: pre-cache core assets
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      return cache.addAll(PRECACHE_URLS);
    })
  );
  self.skipWaiting();
});

// Activate: clean old caches
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => {
      return Promise.all(
        keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k))
      );
    })
  );
  self.clients.claim();
});

// Fetch: network-first, fallback to cache
self.addEventListener('fetch', event => {
  // Skip non-GET and API calls
  if (event.request.method !== 'GET') return;

  // Network-first strategy for pages, cache-first for static assets
  const url = new URL(event.request.url);

  if (url.pathname.startsWith('/static/')) {
    // Cache-first for static assets
    event.respondWith(
      caches.match(event.request).then(cached => cached || fetchAndCache(event.request))
    );
  } else {
    // Network-first for everything else (pages, API)
    event.respondWith(
      fetch(event.request)
        .then(response => {
          // Cache successful responses
          if (response.status === 200) {
            const clone = response.clone();
            caches.open(CACHE_NAME).then(cache => cache.put(event.request, clone));
          }
          return response;
        })
        .catch(() => {
          // Offline: serve cached version
          return caches.match(event.request).then(cached => {
            if (cached) return cached;
            // If page not cached, show offline page
            if (event.request.mode === 'navigate') {
              return new Response(
                '<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Offline — TaxHelper</title><style>body{background:#0f1117;color:#e1e4e8;font-family:sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;text-align:center;padding:2rem}div{max-width:400px}h1{color:#58a6ff}.muted{color:#8b949e}</style></head><body><div><h1>📊</h1><h2>You\'re Offline</h2><p class="muted">TaxHelper needs a network connection. Check your connection and try again.</p></div></body></html>',
                { headers: { 'Content-Type': 'text/html;charset=UTF-8' } }
              );
            }
            return new Response('Offline', { status: 503 });
          });
        })
    );
  }
});

function fetchAndCache(request) {
  return fetch(request).then(response => {
    if (response.status === 200) {
      const clone = response.clone();
      caches.open(CACHE_NAME).then(cache => cache.put(request, clone));
    }
    return response;
  });
}
