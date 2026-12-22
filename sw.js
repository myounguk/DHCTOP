/* DHC TOP 원우회 앱 서비스 워커
   - 앱 페이지(index.html)는 항상 네트워크 우선(network-first): 온라인이면 최신 버전을 먼저 받습니다.
   - 외부 요청(Firebase RTDB, Firebase SDK, CDN 등)은 가로채지 않고 그대로 통과시킵니다(캐시 안 함).
   - 같은 출처의 정적 파일만 캐시해 두었다가 오프라인일 때 대체로 엽니다.
   - skipWaiting + clients.claim 으로 새 버전이 즉시 적용됩니다. */
var CACHE_NAME = 'dhctop-v7';
var PRECACHE = [
  './',
  './index.html',
  './manifest.json',
  './dhc.png',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(function (cache) {
        return cache.addAll(PRECACHE).catch(function () {
          return cache.add('./index.html').catch(function () {});
        });
      })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) { return k !== CACHE_NAME; })
          .map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;

  var url;
  try { url = new URL(req.url); } catch (err) { return; }

  // 외부(교차 출처) 요청 — Firebase RTDB·인증·CDN 등은 캐시하지 않고 그대로 통과
  if (url.origin !== self.location.origin) return;

  // 같은 출처: 네트워크 우선(항상 최신), 실패 시 캐시로 대체
  event.respondWith(
    fetch(req)
      .then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE_NAME).then(function (cache) { cache.put(req, copy); }).catch(function () {});
        }
        return res;
      })
      .catch(function () {
        return caches.match(req).then(function (hit) {
          return hit || caches.match('./index.html') || caches.match('./');
        });
      })
  );
});
