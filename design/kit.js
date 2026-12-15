/* Open Scripture Systems interaction kit (design/components.md, "Interaction kit"). One small script, put inline on every
   built page by scripts/site_parts.py (KIT_JS), so that every page can have parts that answer the reader without writing
   its own script for the common ones. A page opts in with a data attribute; nothing happens to a page that has none.

   Rules, the same as design/motion.css: the page is whole without this script (nothing is hidden until a script shows it,
   except the panels of tabs, which this script hides itself); with less motion asked for, nothing moves; only transform
   and opacity animate; no label is written here (labels are in the page, in each language, so the language layer
   translates them like any other text).

   Built on the platform and published patterns, not a library: IntersectionObserver, the WAI-ARIA Authoring Practices
   tabs pattern (https://www.w3.org/WAI/ARIA/apg/patterns/tabs/), and requestAnimationFrame. */
(function () {
  var doc = document, root = doc.documentElement;
  var calm = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  var each = function (sel, fn, top) { [].forEach.call((top || doc).querySelectorAll(sel), fn); };
  var OWS = window.OWS = window.OWS || {};
  /* The page's language: en, ja, es, zh or fr (the language script sets html.owsja and the lang attribute). */
  OWS.lang = function () { return root.classList.contains('owsja') ? 'ja' : ((root.getAttribute('lang') || 'en').slice(0, 2)); };
  OWS.calm = calm;
  /* One call per frame for scroll and resize work. */
  OWS.onScroll = function (fn) {
    var tick = false, run = function () { tick = false; fn(); };
    var ask = function () { if (!tick) { tick = true; requestAnimationFrame(run); } };
    addEventListener('scroll', ask, { passive: true }); addEventListener('resize', ask); run();
  };

  /* Rise: a part below the first screen rises once as it comes into view (motion.css, .ows-rise-in). Opt in with
     data-ows-rise; the parts listed in RISE are the ones the shared components always had. */
  var RISE = '[data-ows-rise], .ows-page .wrap > section:not(.ows-band), .ows-page .wrap > h2, .ows-cards > li, .ows-product, .ows-cols > li, .ows-index > li, .ows-il, .ows-tracks > li, .ows-feature, .tool, .lc-list > li';
  function rise() {
    if (calm || !('IntersectionObserver' in window)) return;
    var fold = window.innerHeight, seen = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('ows-rise-in'); seen.unobserve(e.target); } });
    }, { threshold: 0 });
    each(RISE, function (el) { if (el.getBoundingClientRect().top > fold) seen.observe(el); });
  }

  /* Progress: --ows-progress goes from 0 as the element's top enters the bottom of the screen to 1 as its top reaches
     the top third. A page styles anything from it. With less motion asked for it stays at 1 (the finished state). */
  function progress() {
    var els = doc.querySelectorAll('[data-ows-progress]');
    if (!els.length) return;
    if (calm) { each('[data-ows-progress]', function (el) { el.style.setProperty('--ows-progress', '1'); }); return; }
    OWS.onScroll(function () {
      var h = window.innerHeight;
      [].forEach.call(els, function (el) {
        var t = el.getBoundingClientRect().top, p = Math.max(0, Math.min(1, (h - t) / (h * 0.7)));
        el.style.setProperty('--ows-progress', p.toFixed(3));
      });
    });
  }

  /* Loop with pause: motion longer than five seconds has a pause button (WCAG 2.2.2). The button names the loop it
     controls (data-ows-pause="#id"); it shows only when the loop can move. The loop gets .is-paused while the button is
     pressed and .is-away while it is off screen; motion.css pauses it in both. The button holds both labels as
     .ows-on (shown while it moves) and .ows-off (shown while paused). */
  function loops() {
    each('[data-ows-pause]', function (btn) {
      var loop = doc.querySelector(btn.getAttribute('data-ows-pause'));
      if (!loop || calm) return;
      btn.hidden = false;
      btn.addEventListener('click', function () {
        var on = btn.getAttribute('aria-pressed') !== 'true';
        btn.setAttribute('aria-pressed', String(on)); loop.classList.toggle('is-paused', on);
      });
    });
    if ('IntersectionObserver' in window) each('[data-ows-loop]', function (loop) {
      new IntersectionObserver(function (es) { loop.classList.toggle('is-away', !es[0].isIntersecting); }).observe(loop);
    });
  }

  /* Pick and explain: press one item of a group; it is marked, the items with the same key are marked .is-same, and the
     group fires "ows-pick" ({item, key, count}) for the page to write the explanation in its [data-ows-out] region. */
  function picks() {
    each('[data-ows-pick]', function (group) {
      var out = group.querySelector('[data-ows-out]');
      if (out) { out.setAttribute('aria-live', 'polite'); if (!out.getAttribute('role')) out.setAttribute('role', 'status'); }
      each('[data-ows-key]', function (b) { if (!b.hasAttribute('aria-pressed')) b.setAttribute('aria-pressed', 'false'); }, group);
      group.addEventListener('click', function (e) {
        var b = e.target.closest && e.target.closest('[data-ows-key]');
        if (!b || !group.contains(b)) return;
        var key = b.getAttribute('data-ows-key'), n = 0;
        each('[data-ows-key]', function (w) {
          var same = w.getAttribute('data-ows-key') === key;
          if (same) n++;
          w.setAttribute('aria-pressed', String(w === b)); w.classList.toggle('is-same', same && w !== b);
        }, group);
        group.dispatchEvent(new CustomEvent('ows-pick', { detail: { item: b, key: key, count: n, out: out } }));
      });
    });
  }

  /* Tabs (WAI-ARIA APG, automatic activation): arrows, Home and End move between tabs; one panel shows; an address that
     ends in a panel's #id opens its tab. Without this script every panel shows, one after another. */
  function tabs() {
    each('[data-ows-tabs]', function (box) {
      var list = box.querySelector('[role="tablist"]'), ts = list ? [].slice.call(list.querySelectorAll('[role="tab"]')) : [];
      if (!ts.length) return;
      function show(t, focus) {
        ts.forEach(function (x) {
          var on = x === t, p = doc.getElementById(x.getAttribute('aria-controls'));
          x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
          if (p) p.hidden = !on;
        });
        if (focus) t.focus();
      }
      list.addEventListener('click', function (e) { var t = e.target.closest('[role="tab"]'); if (t) show(t); });
      list.addEventListener('keydown', function (e) {
        var i = ts.indexOf(doc.activeElement), j = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: ts.length - 1 }[e.key];
        if (i < 0 || j === undefined) return;
        e.preventDefault(); show(ts[(j + ts.length) % ts.length], true);
      });
      var hash = location.hash.slice(1), first = ts.filter(function (t) { return t.getAttribute('aria-controls') === hash; })[0];
      show(first || ts.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0] || ts[0]);
    });
  }

  /* Filter: a search box hides the children of the list it names whose text does not hold every typed word. A
     [data-ows-count] in the same form or label says how many show. */
  function filters() {
    each('[data-ows-filter]', function (box) {
      var list = doc.querySelector(box.getAttribute('data-ows-filter'));
      if (!list) return;
      var scope = box.closest('form, label, [data-ows-filter-box]') || box.parentNode, count = scope.querySelector('[data-ows-count]');
      function run() {
        var words = box.value.toLowerCase().split(/\s+/).filter(Boolean), n = 0;
        [].forEach.call(list.children, function (li) {
          var t = li.textContent.toLowerCase(), ok = words.every(function (w) { return t.indexOf(w) >= 0; });
          li.hidden = !ok; if (ok) n++;
        });
        if (count) count.textContent = String(n);
      }
      box.addEventListener('input', run);
      if (box.form) box.form.addEventListener('submit', function (e) { e.preventDefault(); });
      run();
    });
  }

  function start() { rise(); progress(); loops(); picks(); tabs(); filters(); }
  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', start); else start();
})();
