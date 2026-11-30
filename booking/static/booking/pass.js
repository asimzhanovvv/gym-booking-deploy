/* Dynamic QR pass · Bakhyt (week 14)
   The phone builds a new QR code every 30 seconds:  QUAT2.<code>.<time window>.<signature>
   signature = HMAC-SHA256(seed of this member, "<time window>"), first 12 letters in base32 (same as passcode.py).
   Works without internet: the seed is in the page, the time comes from the phone (corrected by the server time).
   QR drawing: vendor/qrcode.min.js (Kazuhiko Arase, MIT). */
(function () {
  'use strict';
  var box = document.getElementById('qr');
  if (!box) return;
  var code = box.dataset.code, step = +box.dataset.step || 30, bar = document.getElementById('qrbar');
  var subtle = window.crypto && window.crypto.subtle;

  // phone clock vs server clock. A page opened from the offline copy has an old server time: then the
  // difference measured last time is used (phones keep the right time anyway, usually off by < 1 s)
  var offset = (+box.dataset.now || Date.now()) - Date.now(), KEY = 'quat-clock';
  try {
    if (Math.abs(offset) < 5 * 60 * 1000) localStorage.setItem(KEY, String(offset));
    else offset = +(localStorage.getItem(KEY) || 0);
  } catch (e) { if (Math.abs(offset) >= 5 * 60 * 1000) offset = 0; }
  function now() { return Date.now() + offset; }

  if (!subtle || !window.qrcode || !box.dataset.seed) {            // http:// without crypto: reload with the server
    setTimeout(function () { location.reload(); }, step * 1000);
    return;
  }

  function hexToBytes(hex) {
    var out = new Uint8Array(hex.length / 2);
    for (var i = 0; i < out.length; i++) out[i] = parseInt(hex.substr(i * 2, 2), 16);
    return out;
  }
  var B32 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  function base32(bytes) {
    var bits = 0, value = 0, out = '';
    for (var i = 0; i < bytes.length; i++) {
      value = (value << 8) | bytes[i]; bits += 8;
      while (bits >= 5) { out += B32[(value >>> (bits - 5)) & 31]; bits -= 5; }
    }
    if (bits > 0) out += B32[(value << (5 - bits)) & 31];
    return out;
  }
  function svg(text) {
    var q = window.qrcode(0, 'M');
    q.addData(text); q.make();
    var n = q.getModuleCount(), b = 2, size = n + b * 2, d = '';
    for (var r = 0; r < n; r++) for (var c = 0; c < n; c++) if (q.isDark(r, c)) d += 'M' + (c + b) + ' ' + (r + b) + 'h1v1h-1z';
    return '<svg class="qr" role="img" aria-label="Member QR code ' + code + '" viewBox="0 0 ' + size + ' ' + size +
      '" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges"><rect width="' + size + '" height="' + size +
      '" fill="#fff"/><path fill="#0B0B0C" d="' + d + '"/></svg>';
  }

  var keyPromise = subtle.importKey('raw', hexToBytes(box.dataset.seed), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  var shown = -1;
  function draw(w) {
    return keyPromise.then(function (key) {
      return subtle.sign('HMAC', key, new TextEncoder().encode(String(w)));
    }).then(function (sig) {
      var text = 'QUAT2.' + code + '.' + w + '.' + base32(new Uint8Array(sig)).slice(0, 12);
      box.innerHTML = svg(text);
      box.classList.remove('fresh'); void box.offsetWidth; box.classList.add('fresh');   // short flash = new code
    });
  }
  function tick() {
    var t = now() / 1000, w = Math.floor(t / step);
    if (w !== shown) { shown = w; draw(w).catch(function () {}); }
    if (bar) bar.style.transform = 'scaleX(' + (1 - (t % step) / step).toFixed(4) + ')';
  }
  tick();
  setInterval(tick, 250);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) tick(); });
})();
