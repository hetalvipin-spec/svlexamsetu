const CACHE_NAME = "examsetu-v3";
const ASSETS = [
  "/",
  "/index.html",
  "/privacy-policy.html",
  "/css/styles.css",
  "/js/i18n.js",
  "/js/api.js",
  "/js/components.js",
  "/js/app.js",
  "/assets/icon.svg",
  "/manifest.json"
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS)));
});

self.addEventListener("fetch", (event) => {
  if (event.request.url.includes("/api/")) return;
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
