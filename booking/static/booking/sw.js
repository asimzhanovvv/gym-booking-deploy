/* QUAT gym service worker · Radmir (week 13)
   Pages: network first (always fresh data), if there is no internet -> the last saved copy of the page,
   and if there is none -> /offline/. So the pass with the barcode opens even without internet.
   Static files (css, icons, fonts): cache first. */
const VERSION = 'quat-v15';   // change the number when css / js change, so phones load the new files
const PRECACHE = ['/offline/', `/static/booking/app.css?v=${VERSION}`, `/static/booking/app.js?v=${VERSION}`, '/static/booking/icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION && k !== PRE_CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// week 14: pages are loaded BEFORE the tap. The free server is far away (about 0.3-0.5 s for every page), so:
//   * after a page has loaded, the tab bar quietly asks for the other tabs (message {prefetch, ttl: 45 s});
//   * when a finger touches a tab, that tab is asked at once (ttl 10 s).
// The navigation then takes the ready answer and the tab opens at once. Every answer is used ONCE and only
// while it is fresh; any form (book, cancel, pay, log in) throws all of them away, so a page never shows old data.
// Kept in memory and in the "quat-pre" cache (iPhone may stop the service worker between the taps).
const PRE = {};                                   // url -> {at, ttl, p: Promise<item|null>}
const PRE_CACHE = 'quat-pre';
function toResponse(i) {
  return new Response(i.buf.slice(0), { status: i.status, statusText: i.statusText, headers: i.headers });
}
function remember(url, ttl) {
  const old = PRE[url];
  if (old && Date.now() - old.at < old.ttl) return;
  const at = Date.now();
  const p = fetch(url, { credentials: 'include' }).then(r => {
    if (!(r.ok && !r.redirected && r.type === 'basic')) return null;
    return r.arrayBuffer().then(buf => {
      const headers = new Headers(r.headers);
      headers.set('x-pre-at', String(at)); headers.set('x-pre-ttl', String(ttl));
      const item = { buf, status: r.status, statusText: r.statusText, headers };
      caches.open(PRE_CACHE).then(c => c.put(url, toResponse(item))).catch(() => {});
      return item;
    });
  }).catch(() => null);
  PRE[url] = { at, ttl, p };
}
function clearPre() {
  Object.keys(PRE).forEach(k => delete PRE[k]);
  caches.delete(PRE_CACHE).catch(() => {});
}
function takePrefetch(url) {
  const m = PRE[url];
  delete PRE[url];
  const fromCache = caches.open(PRE_CACHE).then(c => c.match(url).then(hit => {
    c.delete(url);
    if (!hit) return null;
    return Date.now() - Number(hit.headers.get('x-pre-at')) < Number(hit.headers.get('x-pre-ttl')) ? hit : null;
  })).catch(() => null);
  if (m && Date.now() - m.at < m.ttl) return m.p.then(i => i ? toResponse(i) : fromCache);
  return fromCache;
}
self.addEventListener('message', e => {
  const d = e.data || {};
  if (d.clear) { clearPre(); return; }
  if (!d.prefetch) return;
  const full = new URL(d.prefetch, self.location.origin);
  if (full.origin !== self.location.origin || full.pathname.startsWith('/admin')) return;
  remember(full.href, Math.min(Number(d.ttl) || 10000, 60000));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') { clearPre(); return; }      // forms (book, pay) always go to the server
  const url = new URL(req.url);
  if (url.pathname.startsWith('/admin')) return;
  if (req.mode === 'navigate') {
    e.respondWith(takePrefetch(req.url).then(r => r || fetch(req)).then(res => {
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
