/* The photo of the Feedback button: a picture of this page as the reader sees it, made in the browser.
   Loaded only when the reader ticks "Include a photo of this screen" (scripts/site_parts.py, FEEDBACK).
   It draws this page's own elements, so it cannot show another tab, window or app (the browser's screen sharing could).
   owsPhoto.take({ home, cover }) gives { url, width, height, bytes }. Nothing is sent from here. */
(function () {
  'use strict';
  var MAX_SIDE = 1600, MAX_BYTES = 1000000, WAIT = 20000;
  /* Never in the photo: this panel and its button, frames of other sites, code */
  var OUT = '.owsfb, .owsfb-btn, .owsup, iframe, script, noscript';
  /* Covered unless the reader chooses to show it: what they typed, marked or opened (their notes, a hand-in of a student) */
  var FIELDS = 'textarea, input:not([type]), input[type=text], input[type=search], input[type=email], input[type=url], input[type=tel], input[type=number], [contenteditable]:not([contenteditable=false])';
  var CSS =
    'html.ows-shot *, html.ows-shot *::before, html.ows-shot *::after { transition: none !important; animation: none !important; caret-color: transparent !important; }' +
    /* Bibles shown under licence are not copied into a photo, whatever the reader chooses */
    'html.ows-shot .yv-passage { color: transparent !important; background: GrayText !important; }' +
    'html.ows-shot .yv-passage * { visibility: hidden !important; }' +
    'html.ows-shot-cover :is(' + FIELDS + ') { color: transparent !important; -webkit-text-fill-color: transparent !important; background: GrayText !important; }' +
    'html.ows-shot-cover :is(' + FIELDS + ')::placeholder { color: transparent !important; }' +
    'html.ows-shot-cover [class*="hl-"] { background: none !important; }' +
    'html.ows-shot-cover :is(.nmark, .vcol, .vlist > *, .ghand .gans, .ghand-who, [data-private]) { visibility: hidden !important; }';

  function script(src) {
    return new Promise(function (yes, no) {
      var t = document.createElement('script');
      t.src = src; t.onload = yes; t.onerror = function () { t.remove(); no(new Error('load')); };
      document.head.appendChild(t);
    });
  }
  var lib = null;
  function library(home) {
    if (window.modernScreenshot) return Promise.resolve();
    if (!lib) lib = script(home + 'feedback-photo/modern-screenshot.js').catch(function (e) { lib = null; throw e; });
    return lib;
  }
  function frame() { return new Promise(function (go) { requestAnimationFrame(function () { requestAnimationFrame(go); }); }); }
  function late(p) {
    return Promise.race([p, new Promise(function (_, no) { setTimeout(function () { no(new Error('late')); }, WAIT); })]);
  }
  function paper() {
    var at = [document.body, document.documentElement];
    for (var i = 0; i < at.length; i++) { var c = getComputedStyle(at[i]).backgroundColor; if (c && c !== 'transparent' && c !== 'rgba(0, 0, 0, 0)') return c; }
    return '#fff';
  }
  /* The part of the page on screen. A long page holds thousands of verses, so an element that is wholly off screen keeps
     its box and gives up its contents. */
  function draw() {
    var de = document.documentElement, w = de.clientWidth, h = window.innerHeight, at = document.body.getBoundingClientRect(), off = new Map();
    function away(el) {
      if (off.has(el)) return off.get(el);
      var r = el.getBoundingClientRect(), gone = !!(r.width && r.height) && (r.bottom < 0 || r.top > h || r.right < 0 || r.left > w) && getComputedStyle(el).display !== 'inline';
      off.set(el, gone);
      return gone;
    }
    return window.modernScreenshot.domToCanvas(document.body, {
      width: w, height: h, scale: Math.min(window.devicePixelRatio || 1, 2, MAX_SIDE / Math.max(w, h)), backgroundColor: paper(), timeout: WAIT,
      style: { width: at.width + 'px', height: at.height + 'px', margin: '0', transformOrigin: '0 0', transform: 'translate(' + at.left + 'px,' + at.top + 'px)' },
      filter: function (n) {
        if (n.nodeType === 1 && n.matches(OUT)) return false;
        return !(n.parentElement && n.parentElement !== document.body && away(n.parentElement));
      },
      onCloneEachNode: function (c) {  /* the page is moved to its scrolled place, so what is fixed to the screen is moved back */
        if (c.style && c.style.position === 'fixed') c.style.translate = -at.left + 'px ' + -at.top + 'px';
      }
    });
  }
  function jpeg(canvas) {
    var q = 0.85, url, bytes;
    do { url = canvas.toDataURL('image/jpeg', q); bytes = Math.ceil((url.length - url.indexOf(',') - 1) * 3 / 4); q -= 0.15; } while (bytes > MAX_BYTES && q > 0.2);
    if (url.indexOf('data:image/jpeg') !== 0 || bytes > MAX_BYTES) throw new Error('size');
    return { url: url, width: canvas.width, height: canvas.height, bytes: bytes };
  }
  window.owsPhoto = {
    take: function (o) {
      var root = document.documentElement, css = document.createElement('style');
      css.textContent = CSS;
      return late(library(o.home).then(function () {
        document.head.appendChild(css);
        root.classList.add('ows-shot'); root.classList.toggle('ows-shot-cover', o.cover !== false);
        return frame();
      }).then(draw).then(jpeg)).finally(function () { root.classList.remove('ows-shot', 'ows-shot-cover'); css.remove(); });
    }
  };
})();
