// Simple caching service worker.
// Bump VERSION to force clients to drop old caches.
const VERSION = "v1";
const STATIC = `static-${VERSION}`;
const IMAGES = `images-${VERSION}`;

const PRECACHE = [
  "./",
  "./index.html",
  "./gallery.json",
  "./manifest.json",
  "./img/logo.jpg",
  "./img/inst.png",
  "./icons/icon-192.png",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(STATIC).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) =>
        Promise.all(
          keys.filter((k) => ![STATIC, IMAGES].includes(k)).map((k) => caches.delete(k))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  const isImage = /\/(thumbs|view|img|icons)\//.test(url.pathname);

  if (isImage) {
    // images: cache first (file names change when content changes)
    e.respondWith(
      caches.open(IMAGES).then(async (cache) => {
        const hit = await cache.match(req);
        if (hit) return hit;
        const res = await fetch(req);
        if (res.ok) cache.put(req, res.clone());
        return res;
      })
    );
    return;
  }

  // gallery.json: network first, so a freshly uploaded photo shows up right away
  if (url.pathname.endsWith("/gallery.json")) {
    e.respondWith(
      fetch(req, { cache: "no-cache" })
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(STATIC).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req, { ignoreSearch: true }))
    );
    return;
  }

  // html: show cached copy immediately, refresh in background
  e.respondWith(
    caches.open(STATIC).then(async (cache) => {
      const hit = await cache.match(req, { ignoreSearch: true });
      const fresh = fetch(req)
        .then((res) => {
          if (res.ok) cache.put(req, res.clone());
          return res;
        })
        .catch(() => hit);
      return hit || fresh;
    })
  );
});
