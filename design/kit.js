/* Open Scripture Systems interaction kit (design/components.md, "Interaction kit"). One small script, put inline on every
   built page by scripts/site_parts.py (KIT_JS), so that every page can have parts that answer the reader without writing
   its own script for the common ones. A page opts in with a data attribute; nothing happens to a page that has none.

   Rules, the same as design/motion.css: the page is whole without this script (nothing is hidden until a script shows it,
   except the panels of tabs, which this script hides itself); with less motion asked for, nothing moves; only transform
   and opacity animate; no label is written here (labels are in the page, in each language, so the language layer
   translates them like any other text).

   Built on the platform and published patterns, not a library: IntersectionObserver, the WAI-ARIA Authoring Practices
   tabs pattern (https://www.w3.org/WAI/ARIA/apg/patterns/tabs/), View Transitions and requestAnimationFrame. The verse
   peek and the tool head come from the study pages (2026-12-15). */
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
  var seen = null;
  function watch(el) { if (seen && el.getBoundingClientRect().top > window.innerHeight) seen.observe(el); }
  /* OWS.rise(el): a part a page adds after it opens rises too (the parts marked data-ows-rise that are added later are
     picked up on their own). */
  OWS.rise = function (el) { if (el && el.nodeType === 1) watch(el); };
  function rise() {
    if (calm || !('IntersectionObserver' in window)) return;
    seen = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('ows-rise-in'); seen.unobserve(e.target); } });
    }, { threshold: 0 });
    each(RISE, watch);
    if ('MutationObserver' in window) new MutationObserver(function (ms) {
      ms.forEach(function (m) { [].forEach.call(m.addedNodes, function (n) {
        if (n.nodeType !== 1) return;
        if (n.hasAttribute('data-ows-rise')) watch(n);
        each('[data-ows-rise]', watch, n);
      }); });
    }).observe(doc.body, { childList: true, subtree: true });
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
     group fires "ows-pick" ({item, key, count, out}) for the page to write the explanation in its [data-ows-out] region.
     One listener on the document, so a group a page builds later works the same. */
  function prepare(group) {
    if (group.__owsPick) return;
    group.__owsPick = true;
    var out = group.querySelector('[data-ows-out]');
    if (out) { out.setAttribute('aria-live', 'polite'); if (!out.getAttribute('role')) out.setAttribute('role', 'status'); }
    each('[data-ows-key]', function (b) { if (!b.hasAttribute('aria-pressed')) b.setAttribute('aria-pressed', 'false'); }, group);
  }
  function picks() {
    each('[data-ows-pick]', prepare);
    doc.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-ows-pick] [data-ows-key]');
      if (!b) return;
      var group = b.closest('[data-ows-pick]'), key = b.getAttribute('data-ows-key'), n = 0;
      prepare(group);
      each('[data-ows-key]', function (w) {
        if (w.closest('[data-ows-pick]') !== group) return;
        var same = w.getAttribute('data-ows-key') === key;
        if (same) n++;
        w.setAttribute('aria-pressed', String(w === b)); w.classList.toggle('is-same', same && w !== b);
      }, group);
      group.dispatchEvent(new CustomEvent('ows-pick', { detail: { item: b, key: key, count: n, out: group.querySelector('[data-ows-out]') } }));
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

  /* Filter: a search box hides the children of the list it names whose text does not hold every typed word. A child's
     data-ows-text is matched too (a page puts other spellings there, such as a name without its accents). A
     [data-ows-count] in the same form or label says how many show. */
  function filter(box) {
    var list = doc.querySelector(box.getAttribute('data-ows-filter'));
    if (!list) return;
    var scope = box.closest('form, label, [data-ows-filter-box]') || box.parentNode, count = scope.querySelector('[data-ows-count]');
    var words = box.value.toLowerCase().split(/\s+/).filter(Boolean), n = 0;
    [].forEach.call(list.children, function (li) {
      var t = ((li.getAttribute('data-ows-text') || '') + ' ' + li.textContent).toLowerCase(), ok = words.every(function (w) { return t.indexOf(w) >= 0; });
      li.hidden = !ok; if (ok) n++;
    });
    if (count) count.textContent = String(n);
  }
  /* One listener on the document, so a search box a page adds later works the same; OWS.filter(box) runs one again
     after the page changes its list. */
  OWS.filter = function (box) { if (box) filter(box); };
  function filters() {
    each('[data-ows-filter]', filter);
    doc.addEventListener('input', function (e) { if (e.target.matches && e.target.matches('[data-ows-filter]')) filter(e.target); });
    doc.addEventListener('submit', function (e) { if (e.target.querySelector && e.target.querySelector('[data-ows-filter]')) e.preventDefault(); });
  }

  /* Swap: a change of state in a tool (a new word, chapter or order) cross-fades through the browser's own View
     Transitions. Without them, or with less motion asked for, it just changes. */
  OWS.swap = function (f) {
    if (doc.startViewTransition && !calm) { try { return doc.startViewTransition(f); } catch (e) { /* one is running */ } }
    f();
  };

  /* Peek: inside a [data-ows-peek] part, a link to a verse in the Interlinear Reader (reader/#Book.C.V) shows that verse,
     word by word, from the Reader's own data (reader/data/Book.C.json beside the link's target). A mouse shows it after a
     short wait, the keyboard while the link has focus, a finger on the first tap (a second tap follows the link). Escape,
     scrolling or a press outside closes it. OWS.peekMark names a Strong's number to mark in it. The card's words, the
     link's name and "Interlinear Reader", are translated by the language layer like any other text. */
  function peeks() {
    if (!doc.querySelector('[data-ows-peek]')) return;
    var cache = {}, card = null, at = null, hideT = 0, showT = 0, touch = false;
    function z() { return parseFloat(getComputedStyle(doc.body).zoom) || 1; }
    function esc(x) { return String(x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
    function parse(a) {
      var h = a.getAttribute('href') || '', m = h.match(/(?:^|\/)reader\/(?:\?[^#]*)?#([1-3]?[A-Za-z]{2,3})\.(\d+)\.(\d+)$/);
      if (!m) return null;
      var u = new URL(a.href, location.href);
      return { key: m[1] + '.' + m[2], v: +m[3], href: h, data: u.origin + u.pathname.replace(/[^/]*$/, '') + 'data/' + m[1] + '.' + m[2] + '.json' };
    }
    function make() {
      card = doc.createElement('div'); card.className = 'ows-peek'; card.hidden = true;
      card.setAttribute('role', 'region'); card.setAttribute('aria-live', 'polite'); card.setAttribute('aria-label', 'Verse');
      card.addEventListener('mouseenter', function () { clearTimeout(hideT); });
      card.addEventListener('mouseleave', function () { hide(200); });
      doc.body.appendChild(card);
    }
    function place(a) {
      if (matchMedia('(max-width: 700px)').matches) return;
      var k = z(), r = a.getBoundingClientRect(), w = card.offsetWidth * k, h = card.offsetHeight * k;
      var below = innerHeight - r.bottom - 20, above = r.top - 20, left = Math.min(Math.max(12, r.left), innerWidth - w - 12), top = r.bottom + 8;
      card.style.maxHeight = '';
      if (h > below) {
        if (h <= above) top = r.top - h - 8;
        else if (above > below) { card.style.maxHeight = (above / k) + 'px'; top = 12; }
        else card.style.maxHeight = (below / k) + 'px';
      }
      card.style.left = (left / k) + 'px'; card.style.top = (top / k) + 'px';
    }
    function verse(d, v) { for (var i = 0; i < d.v.length; i++) if (d.v[i][0] === v) return d.v[i]; return null; }
    /* The Reader's verse: [number, words in English order ([English, original, reading, parse, Strong's]), and, when the
       original runs in another order, that order (an index into the words, or [original, reading, parse, Strong's]). */
    function original(row) {
      if (!row[2]) return row[1].map(function (w) { return [w[1], w[0], w[4]]; });
      return row[2].map(function (x) { return typeof x === 'number' ? [row[1][x][1], row[1][x][0], row[1][x][4]] : [x[0], '', x[3]]; });
    }
    function go(t) { return '<p class="ows-peek-go" dir="ltr"><a href="' + esc(t.href) + '">Interlinear Reader</a></p>'; }
    function show(a, t) {
      if (!card) make();
      at = a; clearTimeout(hideT);
      var name = (a.textContent || '').trim();
      card.innerHTML = '<p class="ows-peek-ref">' + esc(name) + '</p>';
      card.hidden = false; place(a);
      if (!cache[t.key]) cache[t.key] = fetch(t.data).then(function (r) { if (!r.ok) throw 0; return r.json(); }).catch(function () { delete cache[t.key]; return null; });
      cache[t.key].then(function (d) {
        if (at !== a) return;
        var row = d && verse(d, t.v), ws = row && row[1];
        if (!ws) { card.innerHTML = '<p class="ows-peek-ref">' + esc(name) + '</p>' + go(t); place(a); return; }
        var heb = ws.some(function (w) { return /[֐-׿]/.test(w[1]); }), lang = heb ? 'hbo' : 'grc';
        var en = ws.map(function (w) { return w[0]; }).filter(Boolean).join(' ').replace(/\s+([,.;:!?])/g, '$1');
        var mark = String(OWS.peekMark || window.owsPeekMark || '').slice(0, 5), orig = original(row).filter(function (w) { return w[0]; });
        card.dir = heb ? 'rtl' : 'ltr';
        card.innerHTML = '<p class="ows-peek-ref" dir="ltr">' + esc(name) + '</p><p class="ows-peek-en" dir="ltr" lang="en" translate="no">' + esc(en) + '</p>' +
          '<ol class="ows-il-words" translate="no">' + orig.map(function (w) {
            return '<li><span class="ows-il-w' + (mark && String(w[2] || '').slice(0, 5) === mark ? ' is-hit' : '') + '"><span class="g" lang="' + lang + '">' + esc(w[0]) + '</span><span class="e" lang="en" dir="ltr">' + esc(w[1] || ' ') + '</span></span></li>';
          }).join('') + '</ol>' + go(t);
        place(a);
      });
    }
    function hide(ms) { clearTimeout(showT); clearTimeout(hideT); hideT = setTimeout(function () { if (card) card.hidden = true; at = null; }, ms || 0); }
    function link(e) {
      var a = e.target.closest && e.target.closest('[data-ows-peek] a[href*="reader/"]');
      return a && !(card && card.contains(a)) ? a : null;
    }
    doc.addEventListener('pointerdown', function (e) { touch = e.pointerType === 'touch'; if (card && !card.hidden && !card.contains(e.target) && !link(e)) hide(); }, true);
    doc.addEventListener('mouseover', function (e) {
      var a = link(e), t = a && parse(a); if (!t || touch) return;
      clearTimeout(hideT); clearTimeout(showT); showT = setTimeout(function () { show(a, t); }, 250);
    });
    doc.addEventListener('mouseout', function (e) { var a = link(e); if (a && (!e.relatedTarget || !card || !card.contains(e.relatedTarget))) hide(250); });
    doc.addEventListener('focusin', function (e) { var a = link(e), t = a && parse(a); if (t && a.matches(':focus-visible')) show(a, t); });
    doc.addEventListener('focusout', function (e) { if (link(e)) hide(150); });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && card && !card.hidden) hide(); });
    doc.addEventListener('click', function (e) {
      var a = link(e), t = a && parse(a); if (!t || !touch) return;
      if (at === a && card && !card.hidden) return;  // a second tap opens the Reader
      e.preventDefault(); show(a, t);
    }, true);
    addEventListener('scroll', function () { if (card && !card.hidden && !touch) hide(); }, { passive: true });
  }

  function start() { rise(); progress(); loops(); picks(); tabs(); filters(); peeks(); }
  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', start); else start();
})();
