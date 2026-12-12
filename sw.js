// নতুন সংস্করণ আগে নেটওয়ার্ক থেকে আনে, না পেলে (অফলাইনে) জমানো কপি দেখায়
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const same = new URL(req.url).origin === location.origin;
  e.respondWith(
    fetch(req, same ? { cache: "no-cache" } : undefined)
      .then(res => {
        if (same && res.ok){
          const copy = res.clone();
          caches.open("lc").then(c => c.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() => caches.match(req))
  );
});
