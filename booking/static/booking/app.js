/* QUAT gym · app behaviour · Radmir (week 13)
   1. service worker (PWA)          2. Liquid Glass tab bar: tap, or hold and drag the lens to another tab
   3. dropdown menus (language, account)   4. feels like an app: no pinch zoom, no double tap zoom,
   no keyboard popping up by itself (autofocus only with a mouse, e.g. the barcode field at the desk)
   week 14: 5. theme dark / light / system without reloading   6. every <select> becomes our glass dropdown */
(function () {
  'use strict';

  if ('serviceWorker' in navigator) {
    addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); });
  }

  /* week 14: open tabs at once. The server is far away (0.3-0.5 s a page), so the service worker loads the
     other tabs while the member looks at this one, and the tab under the finger as soon as it is touched.
     sw.js keeps every answer only for a short time and throws all of them away after any form. */
  function warm(href, ttl) {
    var sw = navigator.serviceWorker && navigator.serviceWorker.controller;
    if (!sw || !href || href === location.href) return;
    sw.postMessage({ prefetch: href, ttl: ttl || 10000 });
  }
  window.quatWarm = warm;
  var conn = navigator.connection;
  if (!(conn && (conn.saveData || /2g/.test(conn.effectiveType || '')))) {
    addEventListener('load', function () {
      setTimeout(function () {
        var idle = window.requestIdleCallback || function (f) { return setTimeout(f, 1); };
        idle(function () {
          var seen = {};
          document.querySelectorAll('.tabbar a, .deskbar a').forEach(function (a) {
            if (!seen[a.href] && !a.classList.contains('on')) { seen[a.href] = 1; warm(a.href, 45000); }
          });
        });
      }, 1200);
    });
  }
  document.querySelectorAll('.deskbar a').forEach(function (a) {          // computer: on mouse hover
    var t = 0;
    a.addEventListener('mouseenter', function () { t = setTimeout(function () { warm(a.href, 15000); }, 60); });
    a.addEventListener('mouseleave', function () { clearTimeout(t); });
  });

  /* ---------- 2. tab bar with a draggable glass lens (phones and tablets) ----------
     week 14: smooth on phones. The sizes are measured once when the finger touches the bar, the lens moves
     with translate3d once per frame (requestAnimationFrame) and without CSS transition while dragging,
     the spring animation is used only when the finger is released. */
  var bar = document.querySelector('.tabbar');
  if (bar && getComputedStyle(bar).display !== 'none') {
    var lens = bar.querySelector('.lens');
    var tabs = Array.prototype.slice.call(bar.querySelectorAll('a'));
    var current = bar.querySelector('a.on');
    var drag = null, frame = 0, geo = null;

    function measure() {
      var b = bar.getBoundingClientRect();
      geo = { left: b.left, width: b.width, w: tabs.length ? b.width / tabs.length : 0,
              tabs: tabs.map(function (a) { var r = a.getBoundingClientRect(); return { a: a, l: r.left, r: r.right }; }) };
    }
    function moveTo(left) {
      lens.style.transform = 'translate3d(' + left + 'px,0,0)';
    }
    function tint(el) { lens.classList.toggle('accent', !!(el && el.classList.contains('main'))); }
    function leftFor(el) {
      for (var i = 0; i < geo.tabs.length; i++) if (geo.tabs[i].a === el) {
        var t = geo.tabs[i]; return t.l - geo.left + (t.r - t.l - geo.w) / 2;
      }
      return 0;
    }
    function place(el) {
      measure();
      if (!el) { lens.style.opacity = 0; return; }
      lens.style.opacity = 1;
      lens.style.width = geo.w + 'px';
      moveTo(leftFor(el));
      tint(el);
    }
    function follow(x) {                           // finger position -> lens, clamped to the bar
      moveTo(Math.min(Math.max(x - geo.left - geo.w / 2, 6), geo.width - geo.w - 6));
    }
    function tabAt(x) {
      for (var i = 0; i < geo.tabs.length; i++) if (x >= geo.tabs[i].l && x <= geo.tabs[i].r) return geo.tabs[i].a;
      return null;
    }
    var hovered = null, preTimer = 0;
    function prefetch(a) {                         // start loading the page before the finger is released
      if (a && a !== current) warm(a.href, 10000);
    }
    function hover(t) {
      if (t === hovered) return;
      if (hovered) hovered.classList.remove('hover');
      if (t) t.classList.add('hover');
      hovered = t;
      tint(t || current);
      clearTimeout(preTimer);                      // sliding: only the tab the finger stays on is loaded
      if (t && drag) preTimer = setTimeout(function () { prefetch(t); }, 140);
    }

    bar.classList.add('no-anim');
    place(current);
    requestAnimationFrame(function () { bar.classList.remove('no-anim'); });
    addEventListener('resize', function () { place(current); });

    bar.addEventListener('dragstart', function (e) { e.preventDefault(); });   // a link must not be dragged away
    bar.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      measure();
      lens.style.opacity = 1;
      lens.style.width = geo.w + 'px';
      drag = { x0: e.clientX, x: e.clientX, moved: false };
      try { bar.setPointerCapture(e.pointerId); } catch (err) {}
      bar.classList.add('pressing', 'dragging');
      follow(e.clientX);
      hover(tabAt(e.clientX));
      prefetch(tabAt(e.clientX));                  // a tap: loading starts on touch, not on release
    });
    bar.addEventListener('pointermove', function (e) {
      if (!drag) return;
      drag.x = e.clientX;
      if (Math.abs(e.clientX - drag.x0) > 6) drag.moved = true;
      if (!frame) frame = requestAnimationFrame(function () {
        frame = 0;
        if (!drag) return;
        follow(drag.x);
        hover(tabAt(drag.x));
      });
    });
    function end(e, cancel) {
      if (!drag) return;
      if (frame) { cancelAnimationFrame(frame); frame = 0; }
      var t = cancel ? null : tabAt(e.clientX);
      bar.classList.remove('dragging', 'pressing');  // spring transition comes back for the last move
      hover(null);
      drag = null;
      if (t && t !== current) {
        moveTo(leftFor(t)); tint(t);
        tabs.forEach(function (a) { a.classList.toggle('on', a === t); });
        current = t;
        prefetch(t);
        document.documentElement.classList.add('leaving');          // thin loading line at the top
        location.href = t.href;                    // at once: the lens keeps moving while the page loads
      } else if (current) {
        moveTo(leftFor(current)); tint(current);
      }
    }
    var first = current;                           // back with the swipe: the page comes from memory,
    addEventListener('pageshow', function (e) {    // so put the lens back on the tab of this page
      if (!e.persisted) return;
      document.documentElement.classList.remove('leaving');
      current = first;
      tabs.forEach(function (a) { a.classList.toggle('on', a === first); });
      bar.classList.add('no-anim'); place(first);
      requestAnimationFrame(function () { bar.classList.remove('no-anim'); });
    });
    bar.addEventListener('pointerup', function (e) { end(e, false); });
    bar.addEventListener('pointercancel', function (e) { end(e, true); });
    // pointer events already navigate; the normal click stays for the keyboard (Enter on a focused tab)
    bar.addEventListener('click', function (e) { if (e.detail > 0) e.preventDefault(); });
  }

  /* ---------- 3. dropdown menus ---------- */
  var menus = Array.prototype.slice.call(document.querySelectorAll('details.menu'));
  menus.forEach(function (m) {
    m.addEventListener('toggle', function () {
      if (m.open) menus.forEach(function (o) { if (o !== m) o.open = false; });
    });
  });
  document.addEventListener('click', function (e) {
    menus.forEach(function (m) { if (m.open && !m.contains(e.target)) m.open = false; });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') menus.forEach(function (m) { m.open = false; });
  });

  /* ---------- 4. app feeling ---------- */
  ['gesturestart', 'gesturechange'].forEach(function (ev) {          // iOS pinch zoom
    document.addEventListener(ev, function (e) { e.preventDefault(); }, { passive: false });
  });
  // week 14: no more non-passive touchmove / touchend listeners on the whole page: they made the phone wait for
  // JavaScript on every scroll. Pinch and double tap zoom are blocked by CSS (touch-action: pan-y on body).

  /* ---------- 5. theme ---------- */
  var root = document.documentElement;
  var sysLight = matchMedia('(prefers-color-scheme: light)');
  function applyTheme(mode) {
    var real = mode === 'auto' ? (sysLight.matches ? 'light' : 'dark') : mode;
    root.classList.add('theming');
    root.dataset.mode = mode;
    root.dataset.theme = real;
    var meta = document.querySelector('meta[name=theme-color]');
    if (meta) meta.content = real === 'light' ? '#F4F2EE' : '#0B0B0C';
    setTimeout(function () { root.classList.remove('theming'); }, 300);
  }
  document.querySelectorAll('[data-theme-set]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      var mode = a.dataset.themeSet;
      document.cookie = 'theme=' + mode + ';path=/;max-age=31536000;samesite=lax';
      applyTheme(mode);
      document.querySelectorAll('[data-theme-set]').forEach(function (b) { b.classList.toggle('on', b === a); });
      var menu = a.closest('details'); if (menu) menu.open = false;
    });
  });
  var onSys = function () { if (root.dataset.mode === 'auto') applyTheme('auto'); };
  if (sysLight.addEventListener) sysLight.addEventListener('change', onSys); else if (sysLight.addListener) sysLight.addListener(onSys);

  /* ---------- 6. our dropdown instead of the system <select> ---------- */
  function dropdown(sel) {
    if (sel.dataset.native !== undefined || sel.multiple || sel.closest('.dd')) return;
    var box = document.createElement('div');
    box.className = 'dd';
    sel.parentNode.insertBefore(box, sel);
    box.appendChild(sel);
    sel.tabIndex = -1;
    sel.setAttribute('aria-hidden', 'true');
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ddbtn';
    btn.setAttribute('aria-haspopup', 'listbox');
    btn.setAttribute('aria-expanded', 'false');
    var label = sel.closest('label');
    if (label && label.firstChild && label.firstChild.nodeType === 3) btn.setAttribute('aria-label', label.firstChild.textContent.trim());
    btn.innerHTML = '<span></span><svg class="chev" width="16" height="16" aria-hidden="true"><use href="#i-chev"/></svg>';
    var list = document.createElement('div');
    list.className = 'pop glass ddlist';
    list.setAttribute('role', 'listbox');
    list.hidden = true;
    box.appendChild(btn);
    box.appendChild(list);
    function sync() {
      var o = sel.options[sel.selectedIndex];
      btn.firstChild.textContent = o ? o.textContent : '';
      btn.classList.toggle('empty', !o || o.value === '');
    }
    function build() {
      list.innerHTML = '';
      Array.prototype.forEach.call(sel.options, function (o, i) {
        var a = document.createElement('a');
        a.href = '#';
        a.setAttribute('role', 'option');
        a.dataset.i = i;
        a.className = i === sel.selectedIndex ? 'on' : '';
        a.innerHTML = '<span class="nt"></span><i aria-hidden="true">✓</i>';
        a.firstChild.textContent = o.textContent;
        list.appendChild(a);
      });
    }
    function open(v) {
      if (v) { build(); closeAll(box); }
      list.hidden = !v;
      box.classList.toggle('open', v);
      btn.setAttribute('aria-expanded', v ? 'true' : 'false');
      if (v) { var on = list.querySelector('.on') || list.firstChild; if (on) on.focus(); }
    }
    function choose(i) {
      sel.selectedIndex = i;
      sel.dispatchEvent(new Event('change', { bubbles: true }));
      sync(); open(false); btn.focus();
    }
    btn.addEventListener('click', function () { open(list.hidden); });
    list.addEventListener('click', function (e) {
      var a = e.target.closest('a'); if (!a) return;
      e.preventDefault(); choose(+a.dataset.i);
    });
    list.addEventListener('keydown', function (e) {
      var items = Array.prototype.slice.call(list.children), k = items.indexOf(document.activeElement);
      if (e.key === 'ArrowDown') { e.preventDefault(); (items[k + 1] || items[0]).focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); (items[k - 1] || items[items.length - 1]).focus(); }
      else if (e.key === 'Escape') { open(false); btn.focus(); }
    });
    btn.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); open(true); }
    });
    sel.addEventListener('change', sync);
    box._close = function () { open(false); };
    sync();
  }
  function closeAll(except) {
    document.querySelectorAll('.dd.open').forEach(function (d) { if (d !== except && d._close) d._close(); });
  }
  document.querySelectorAll('select').forEach(dropdown);
  document.addEventListener('click', function (e) { if (!e.target.closest('.dd')) closeAll(null); });
  window.quatDropdown = dropdown;                      // pages that add a <select> later can call it

  if (matchMedia('(pointer: fine)').matches) {                       // keyboard opens only on a computer
    var f = document.querySelector('[data-autofocus-desktop]');
    if (f) f.focus();
  }
})();
