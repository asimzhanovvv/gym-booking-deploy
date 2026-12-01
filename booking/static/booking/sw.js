/* QUAT gym service worker · Radmir (week 13)
   Pages: network first (always fresh data), if there is no internet -> the last saved copy of the page,
   and if there is none -> /offline/. So the pass with the barcode opens even without internet.
   Static files (css, icons, fonts): cache first. */
const VERSION = 'quat-v13';   // change the number when css / js change, so phones load the new files
const PRECACHE = ['/offline/', `/static/booking/app.css?v=${VERSION}`, `/static/booking/app.js?v=${VERSION}`, '/static/booking/icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// week 14: the tab bar asks to load a page as soon as the finger touches a tab (message {prefetch: url}).
// When the finger is released, the navigation takes this answer instead of starting a new request,
// so the slow free server has already been working while the finger was on the screen.
const PRE = {};                                   // url -> {at: time, res: Promise<Response|null>}
const PRE_TTL = 10000;
self.addEventListener('message', e => {
  const url = e.data && e.data.prefetch;
  if (!url) return;
  const full = new URL(url, self.location.origin);
  if (full.origin !== self.location.origin) return;
  const old = PRE[full.href];
  if (old && Date.now() - old.at < PRE_TTL) return;
  PRE[full.href] = { at: Date.now(), res: fetch(full.href, { credentials: 'include' })
    .then(r => (r.ok && !r.redirected && r.type === 'basic') ? r : null).catch(() => null) };
});
function takePrefetch(url) {
  const p = PRE[url];
  delete PRE[url];
  return p && Date.now() - p.at < PRE_TTL ? p.res : null;
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;                       // forms (book, pay) always go to the server
  const url = new URL(req.url);
  if (url.pathname.startsWith('/admin')) return;
  if (req.mode === 'navigate') {
    const early = takePrefetch(req.url);
    const net = early ? early.then(r => r || fetch(req)) : fetch(req);
    e.respondWith(net.then(res => {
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
