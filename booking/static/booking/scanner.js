/* QR scanner with the camera · Bakhyt (week 14), used by the front desk (/desk/) and the turnstile (/gate/)
   Chrome / Android: the built-in BarcodeDetector. iPhone / Safari: jsQR (static/booking/vendor/jsQR.min.js, Apache 2.0),
   loaded only when needed. The camera works only on https:// or on localhost.
   QuatScanner(video, onCode(text), onError(message)) -> {stop()} */
(function () {
  'use strict';
  var jsqrLoading = null;
  function loadJsQR() {
    if (window.jsQR) return Promise.resolve();
    if (!jsqrLoading) jsqrLoading = new Promise(function (ok, fail) {
      var s = document.createElement('script');
      s.src = '/static/booking/vendor/jsQR.min.js';
      s.onload = ok; s.onerror = fail;
      document.head.appendChild(s);
    });
    return jsqrLoading;
  }

  window.QuatScanner = function (video, onCode, onError) {
    var stream = null, stopped = false, detector = null, canvas = null, ctx = null, timer = 0;
    function fail(msg) { if (!stopped && onError) onError(msg); }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      fail(location.protocol === 'https:' ? 'This browser has no camera access' : 'The camera works only on https://');
      return { stop: function () {} };
    }
    navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 } }, audio: false })
      .then(function (s) {
        if (stopped) { s.getTracks().forEach(function (t) { t.stop(); }); return; }
        stream = s;
        video.srcObject = s;
        video.setAttribute('playsinline', '');
        return video.play();
      })
      .then(function () {
        if (stopped) return;
        if ('BarcodeDetector' in window) {
          return BarcodeDetector.getSupportedFormats().then(function (f) {
            if (f.indexOf('qr_code') >= 0) detector = new BarcodeDetector({ formats: ['qr_code'] });
          }).catch(function () {});
        }
      })
      .then(function () {
        if (stopped) return;
        if (!detector) return loadJsQR();
      })
      .then(function () { if (!stopped) loop(); })
      .catch(function (e) {
        fail(e && e.name === 'NotAllowedError' ? 'Allow the camera in the browser settings' : 'Camera is not available');
      });

    function loop() {
      if (stopped) return;
      if (video.readyState < 2) { timer = setTimeout(loop, 150); return; }
      if (detector) {
        detector.detect(video).then(function (codes) {
          if (codes.length && codes[0].rawValue) found(codes[0].rawValue); else next();
        }).catch(next);
      } else {
        if (!canvas) { canvas = document.createElement('canvas'); ctx = canvas.getContext('2d', { willReadFrequently: true }); }
        var w = video.videoWidth, h = video.videoHeight, k = Math.min(1, 640 / Math.max(w, h));
        canvas.width = Math.round(w * k); canvas.height = Math.round(h * k);
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        var img = ctx.getImageData(0, 0, canvas.width, canvas.height);
        var code = window.jsQR(img.data, img.width, img.height, { inversionAttempts: 'dontInvert' });
        if (code && code.data) found(code.data); else next();
      }
    }
    function next() { timer = setTimeout(loop, 120); }
    var last = '', lastAt = 0;
    function found(text) {
      var now = Date.now();
      if (text === last && now - lastAt < 4000) { next(); return; }   // the same pass held in front of the camera
      last = text; lastAt = now;
      if (navigator.vibrate) navigator.vibrate(40);
      var aim = video.parentNode && video.parentNode.querySelector('.aim');   // frame turns green for a moment
      if (aim) { aim.classList.remove('hit'); void aim.offsetWidth; aim.classList.add('hit');
        setTimeout(function () { aim.classList.remove('hit'); }, 700); }
      onCode(text);
      next();
    }
    return {
      stop: function () {
        stopped = true; clearTimeout(timer);
        if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
        video.srcObject = null;
      }
    };
  };
})();
