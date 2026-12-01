/* QUAT gym service worker · Radmir (week 13)
   Pages: network first (always fresh data), if there is no internet -> the last saved copy of the page,
   and if there is none -> /offline/. So the pass with the barcode opens even without internet.
   Static files (css, icons, fonts): cache first. */
const VERSION = 'quat-v12';   // change the number when css / js change, so phones load the new files
const PRECACHE = ['/offline/', `/static/booking/app.css?v=${VERSION}`, `/static/booking/app.js?v=${VERSION}`, '/static/booking/icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;                       // forms (book, pay) always go to the server
  const url = new URL(req.url);
  if (url.pathname.startsWith('/admin')) return;
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(res => {
      const copy = res.clone();
      if (res.ok) caches.open(VERSION).then(c => c.put(req, copy));
      return res;
    }).catch(() => caches.match(req).then(hit => hit || caches.match('/offline/'))));
    return;
  }
  if (url.pathname.startsWith('/static/') || url.hostname.includes('fonts.g')) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
      const copy = res.clone();
      caches.open(VERSION).then(c => c.put(req, copy));
      return res;
    })));
  }
});
