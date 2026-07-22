/* Service worker for the Lassen field-trip map.
   Strategy: network-first for the page itself (so edits show up when online),
   cache-first for everything else. The heavy assets (tiles, photos, PDF) are
   cached by the "Save offline" button in index.html, not at install time. */

var SHELL_CACHE = 'lassen-shell-v1';
var PACK_CACHE = 'lassen-pack-v1';
var SHELL = [
  './',
  './index.html',
  './manifest.json',
  './vendor/leaflet/leaflet.js',
  './vendor/leaflet/leaflet.css',
  './vendor/leaflet/images/layers.png',
  './vendor/leaflet/images/layers-2x.png',
  './icons/icon-192.png',
  './icons/icon-512.png'
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(SHELL_CACHE).then(function (c) { return c.addAll(SHELL); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k !== SHELL_CACHE && k !== PACK_CACHE) return caches.delete(k);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== location.origin) return; // remote tiles etc: browser default

  if (req.mode === 'navigate') {
    // network-first so a deployed update is picked up; cache fallback offline
    e.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(SHELL_CACHE).then(function (c) { c.put('./index.html', copy); });
        return res;
      }).catch(function () {
        return caches.match('./index.html');
      })
    );
    return;
  }

  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res.ok) {
          var copy = res.clone();
          caches.open(PACK_CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      });
    })
  );
});
