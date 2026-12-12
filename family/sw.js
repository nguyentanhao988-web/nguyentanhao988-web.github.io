// Family GPS: cache map tiles (cache-first) and the app shell (network-first) for fast reopening.
const TILES = 'fg-tiles-v1', SHELL = 'fg-shell-v5', MAX = 3000;
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k !== TILES && k !== SHELL) await caches.delete(k);
  await self.clients.claim();
})()));
async function trim() { const c = await caches.open(TILES), k = await c.keys(); if (k.length > MAX) for (const r of k.slice(0, k.length - MAX)) await c.delete(r) }
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  if (u.hostname === 'cyberjapandata.gsi.go.jp' || u.hostname === 'gsi-cyberjapan.github.io' || u.hostname === 'tile.openstreetmap.org') {
    e.respondWith((async () => {
      const c = await caches.open(TILES), hit = await c.match(e.request);
      if (hit) return hit;
      const r = await fetch(e.request);
      if (r.ok) { c.put(e.request, r.clone()); if (Math.random() < .02) trim() }
      return r;
    })());
    return;
  }
  if (u.origin === location.origin) {
    e.respondWith((async () => {
      try { const r = await fetch(e.request); if (r.ok) (await caches.open(SHELL)).put(e.request, r.clone()); return r }
      catch (er) { const hit = await caches.match(e.request); if (hit) return hit; throw er }
    })());
  }
});
