/* Săn Huy Hiệu – keeps the game's files on the phone so it opens fast next time.
   Page itself: network first (so updates show), cached copy if offline.
   Libraries, badge data, map fonts and map pieces: cached copy first, refreshed in the background. */
const V = 'shh-v1';
const TILES = 'shh-tiles-v1';
const MAX_TILES = 600;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== V && k !== TILES).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function trim(cache) {
  const keys = await cache.keys();
  for (let i = 0; i < keys.length - MAX_TILES; i++) await cache.delete(keys[i]);
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // the page: try the network first so new versions appear
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then(r => { const c = r.clone(); caches.open(V).then(x => x.put(req, c)); return r; })
        .catch(() => caches.match(req))
    );
    return;
  }

  const isTile = url.hostname === 'tiles.openfreemap.org' && !url.pathname.startsWith('/fonts/');
  const isStatic =
    url.origin === location.origin ||
    url.hostname === 'cdn.jsdelivr.net' ||
    url.hostname === 'cdnjs.cloudflare.com' ||
    url.hostname === 'fonts.googleapis.com' ||
    url.hostname === 'fonts.gstatic.com' ||
    (url.hostname === 'tiles.openfreemap.org' && url.pathname.startsWith('/fonts/'));
  if (!isTile && !isStatic) return;

  const name = isTile ? TILES : V;
  e.respondWith(
    caches.open(name).then(async cache => {
      const hit = await cache.match(req);
      const net = fetch(req)
        .then(r => {
          if (r.ok || r.type === 'opaque') {
            cache.put(req, r.clone());
            if (isTile) trim(cache);
          }
          return r;
        })
        .catch(() => hit);
      return hit || net;
    })
  );
});
