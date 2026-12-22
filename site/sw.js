// Service worker: keeps a copy of the page and the last data, so the site
// still opens with weak or no signal (e.g. in the pool's changing room).
//
// Strategy for every request: "network first, cache as fallback".
//  - Try the network (max NETWORK_TIMEOUT_MS), save a copy, return it.
//  - If the network fails or is too slow, return the saved copy and mark it
//    with the header "X-From-Cache: 1" so the page can say "offline data".
// Fresh data matters more than speed here, which is why it is not cache-first.

const CACHE = "wolne-tory-v1";   // bump the number when the file list changes
const NETWORK_TIMEOUT_MS = 5000;

// The page itself, so it opens offline even before any data was fetched.
const SHELL = [
  "./",
  "./index.html",
  "./style.css",
  "./app.js",
  "./manifest.webmanifest",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon.png",
];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)));
  self.skipWaiting();             // use the new version straight away
});

self.addEventListener("activate", event => {
  // Delete caches from older versions.
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function withTimeout(promise, ms) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("timeout")), ms);
    promise.then(r => { clearTimeout(timer); resolve(r); },
                 e => { clearTimeout(timer); reject(e); });
  });
}

async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    const response = await withTimeout(fetch(request), NETWORK_TIMEOUT_MS);
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch (err) {
    const cached = await cache.match(request, { ignoreSearch: true });
    if (!cached) throw err;
    // Copy the saved response and add a marker header for the page.
    const headers = new Headers(cached.headers);
    headers.set("X-From-Cache", "1");
    return new Response(await cached.blob(), { status: cached.status, headers });
  }
}

self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  // Only our own files; links to pool websites, maps etc. go straight out.
  if (event.request.method !== "GET" || url.origin !== self.location.origin) return;
  event.respondWith(networkFirst(event.request));
});
