/* The Gospels side by side: the passage in view and the passages the Berean Bible prints under its heading, in columns, in the reader's own Bible.
 * The verse in view is marked, and with it the verses the UBS Parallel Passages Database lists as having similar wording. The page does not say that
 * two passages tell one event: the source only sets them beside each other. Data: scripts/workspace_gospels.py; texts and places: WS.sides (quotes.js). */
(function () {
  'use strict';
  var WS = window.WS, state = WS.state, esc = WS.esc, S = WS.sides, G4 = ['Mat', 'Mrk', 'Luk', 'Jhn'];
  var G = {
    title: { en: 'Gospels side by side', ja: '福音書を並べて読む' },
    how: { en: 'The Berean Bible names these passages together under its heading. They may tell the same event, a similar one, or only share a theme.', ja: 'ベレア聖書が、見出しの下にこれらの箇所を一緒に挙げています。同じ出来事のこともあれば、似た出来事や、同じテーマだけのこともあります。' },
    pick: { en: 'Beside it', ja: '並べる福音書' },
    mark: { en: 'Marked: the verse you are on, and the verses UBS lists as having similar wording.', ja: '印：今いる節と、UBS が似た言い方の節として挙げている節。' },
    mark1: { en: 'Marked: the verse you are on. UBS lists no verse with similar wording in these passages.', ja: '印：今いる節。この中に、UBS が似た言い方として挙げている節はありません。' },
    alone: { en: 'The Berean Bible names no passage of another Gospel under this heading.', ja: 'ベレア聖書は、この見出しの下に、ほかの福音書の箇所を挙げていません。' },
    same: { en: 'Similar wording elsewhere in the Gospels', ja: '福音書のほかの箇所にある似た言い方' }, by: { en: 'Named by UBS Parallel Passages for {r}.', ja: '{r}について UBS Parallel Passages が挙げている箇所です。' },
    under: { en: 'Also under this heading', ja: 'この見出しの下にある、ほかの箇所' },
    here: { en: 'In this chapter', ja: 'この章' }, all: { en: 'Every heading', ja: '見出しの一覧' },
    start: { en: 'Choose a passage in one of the four Gospels.', ja: '四つの福音書から箇所を選んでください。' },
    in: { en: 'In the other Gospels', ja: 'ほかの福音書' }, sides: { en: 'Read them side by side', ja: '並べて読む' },
    off: { en: 'This build has no data for this panel.', ja: 'このサイトには、このパネルのデータがまだありません。' },
    src: { en: 'Which passages belong together: the headings of the Berean Standard Bible (public domain). Verses with similar wording: UBS Parallel Passage Database, © 2023 United Bible Societies (CC BY-SA 4.0).',
      ja: 'どの箇所を並べるか：Berean Standard Bible の見出し（パブリックドメイン）。似た言い方の節：UBS Parallel Passage Database、© 2023 United Bible Societies（CC BY-SA 4.0）。' }
  };
  function L(k) { return WS.pick(G[k]); }
  function has() { return !!WS.manifest.gospels; }
  function inside(p, c, v) { return (p[1] < c || p[1] === c && p[2] <= v) && (p[3] > c || p[3] === c && p[4] >= v); }
  function name(p) { return S.rangeName.apply(null, p); }
  function lead(a, b) { return G4.filter(function (x) { return x === a || x === b; })[0]; }   /* the left one of the two that a narrow screen shows */
  function to(p) { return p.slice(0, 3).join('.'); }
  function load() {   /* the sections, and the headings of the reader's own Bible when it prints any */
    var T = S.mainText(), own = WS.manifest.gospels.heads.indexOf(T) >= 0;
    return Promise.all([WS.getJSON('gospels/gospels.json'), own ? S.quiet(WS.getJSON('gospels/heads.' + T + '.json')) : null, S.quiet(WS.getJSON('quotes/gospels.json'))]).then(function (r) {
      return { all: r[0].sections, own: r[1], lang: own && r[1] ? WS.textInfo(T).lang : 'en', same: r[2] || [] };
    });
  }
  /* The heading of a section: the reader's own Bible's when it prints one at the same verse, else the Berean Bible's in English. */
  function head(d, s) {
    var h = d.own && (d.own[s[0]] || []).filter(function (x) { return x[0] === s[1] && x[1] === s[2]; })[0];
    return h ? { t: h[2], l: d.lang } : { t: s[5], l: 'en' };
  }
  function headHTML(d, s) { var h = head(d, s); return '<span lang="' + h.l + '">' + esc(h.t) + '</span>'; }
  function sectionAt(d, b, c, v) { return d.all.filter(function (s) { return s[0] === b && inside(s, c, v); })[0]; }
  function others(s) { return s[6].filter(function (p) { return p[0] !== s[0]; }); }
  /* The columns: this section and the places of the other Gospels under its heading, always in the order Matthew, Mark, Luke, John. */
  function columns(s) { return G4.map(function (b) { return { b: b, places: b === s[0] ? [s.slice(0, 5)] : s[6].filter(function (p) { return p[0] === b; }) }; }).filter(function (x) { return x.places.length; }); }
  function sameAs(d, b, c, v) {
    var out = [], seen = {};
    d.same.forEach(function (g) {
      if (!g.some(function (p) { return p[0] === b && p[1] === c && p[2] <= v && v <= p[3]; })) return;
      g.forEach(function (p) { var k = p.join('.'); if (!seen[k] && !(p[0] === b && p[1] === c && p[2] <= v && v <= p[3])) { seen[k] = 1; out.push(p); } });
    });
    return out;
  }

  function panel(el) {
    el.classList.add('gs');
    var turn = 0, shown = '', set = '', beside = '', focus = '';
    function line(d, s) {
      var o = others(s);
      return '<li><button type="button" class="gs-line" data-ggo="' + to(s) + '"><b>' + esc(name(s.slice(0, 5))) + '</b> ' + headHTML(d, s) + (o.length ? '<span class="small">' + esc(o.map(name).join(' · ')) + '</span>' : '') + '</button></li>';
    }
    function draw(force) {
      if (!el.offsetParent) { shown = ''; return; }
      var key = [state.book, state.ch, state.v, state.lang, S.mainText()].join('|');
      if (key === shown && !force) return;
      shown = key;
      var mine = ++turn, b = state.book, c = state.ch, v = state.v;
      if (!has()) { el.innerHTML = '<h2>' + esc(L('title')) + '</h2><p>' + esc(L('off')) + '</p>'; return; }
      load().then(function (d) {
        if (mine !== turn) return null;
        var s = G4.indexOf(b) >= 0 && sectionAt(d, b, c, v), cols = s ? columns(s) : [];
        return Promise.all(cols.map(function (x) { return Promise.all(x.places.map(function (p) { return S.passage(p[0], S.span.apply(null, p)); })); })).then(function (texts) { if (mine === turn) show(d, s, cols, texts, b, c, v); });
      }).catch(function () { if (mine === turn) el.innerHTML = '<h2>' + esc(L('title')) + '</h2><p>' + esc(L('off')) + '</p>'; });
    }
    function show(d, s, cols, texts, b, c, v) {
      var same = s ? sameAs(d, b, c, v) : [], many = cols.length > 1, now = s ? to(s) : b, old = el.scrollTop, stay = now === set;
      function isOn(p) { return cols.some(function (x) { return x.places.some(function (q) { return q[0] === p[0] && inside(q, p[1], p[2]); }); }); }
      var inCols = same.filter(isOn), out = same.filter(function (p) { return !isOn(p); });
      if (!cols.some(function (x) { return x.b === beside && x.b !== b; })) beside = (cols.filter(function (x) { return x.b !== b; })[0] || {}).b || '';
      function marked(p, x) { return p[0] === b && x[0] === c && x[1] === v ? ' class="on"' : inCols.some(function (q) { return q[0] === p[0] && q[1] === x[0] && q[2] <= x[1] && x[1] <= q[3]; }) ? ' class="like"' : ''; }
      var h = '<h2 tabindex="-1">' + esc(L('title') + (s ? ' · ' + WS.bookName() + ' ' + c + ':' + v : '')) + '</h2>';
      if (s) {
        h += '<p class="gs-t">' + headHTML(d, s) + '</p>' + (many ? '' : '<p>' + esc(L('alone')) + '</p>');
        if (many) h += (cols.length > 2 ? '<div class="gs-pick" role="group" aria-label="' + esc(L('pick')) + '">' + cols.filter(function (x) { return x.b !== b; }).map(function (x) { return '<button type="button" class="btn" data-beside="' + x.b + '" aria-pressed="' + (x.b === beside) + '">' + esc(WS.bookName(x.b, true)) + '</button>'; }).join('') + '</div>' : '') +
          '<div class="gs-cols n' + cols.length + '">' + cols.map(function (x, n) {
            return '<section class="gs-c' + (x.b === b ? ' base' : x.b === beside ? ' beside' : '') + (lead(b, beside) === x.b ? ' lead' : '') + '" data-b="' + x.b + '">' + x.places.map(function (p, k) {
              var t = texts[n][k];
              return '<h3>' + esc(name(p)) + '</h3><div class="' + WS.textClass(t.id) + '" lang="' + t.lang + '">' + t.verses.filter(function (y) { return y[2]; }).map(function (y) {
                return '<p' + marked(p, y) + '><button type="button" class="gs-v" data-ggo="' + p[0] + '.' + y[0] + '.' + y[1] + '" aria-label="' + esc(WS.bookName(p[0], true) + ' ' + y[0] + ':' + y[1]) + '">' + y[1] + '</button> ' + esc(y[2]) + '</p>'; }).join('') + '</div>';
            }).join('') + '</section>'; }).join('') + '</div>' +
          '<p class="small">' + esc(L(inCols.length ? 'mark' : 'mark1')) + '</p><p class="small">' + esc(L('how')) + '</p>';
        if (out.length) h += '<h3>' + esc(L('same')) + '</h3><p class="small">' + esc(L('by').replace('{r}', name([b, c, v, c, v]))) + '</p><p class="gs-refs">' + out.map(function (p) { return '<button type="button" class="btn" data-ggo="' + to(p) + '">' + esc(name([p[0], p[1], p[2], p[1], p[3]])) + '</button>'; }).join('') + '</p>';
        var more = s[7].concat(s[6].filter(function (p) { return p[0] === s[0]; }));
        if (more.length) h += '<h3>' + esc(L('under')) + '</h3><p class="gs-refs">' + more.map(function (p) { return '<button type="button" class="btn" data-ggo="' + to(p) + '">' + esc(name(p)) + '</button>'; }).join('') + '</p>';
        var rest = d.all.filter(function (x) { return x !== s && x[0] === b && x[1] <= c && c <= x[3]; });
        if (rest.length) h += '<h3>' + esc(L('here')) + '</h3><ul class="gs-l">' + rest.map(function (x) { return line(d, x); }).join('') + '</ul>';
      } else h += '<p>' + esc(L('start')) + '</p>';
      h += '<h3>' + esc(L('all')) + '</h3>' + G4.map(function (x) { return '<details class="ows-more" data-gbook="' + x + '"><summary>' + esc(WS.bookName(x)) + '<span class="ows-count">' + d.all.filter(function (y) { return y[0] === x; }).length + '</span></summary><div class="mbody"></div></details>'; }).join('') +
        '<p class="small">' + esc(L('src')) + '</p>';
      el.innerHTML = h; set = now;
      el.scrollTop = stay ? old : 0;
      var on = stay && !focus && el.querySelector('.gs-c p.on');   /* another verse of the same passage was tapped in the Bible: bring it into view */
      if (on) { var a = on.getBoundingClientRect(), z = el.getBoundingClientRect(); if (a.top < z.top) el.scrollTop += a.top - z.top - 8; else if (a.bottom > z.bottom) el.scrollTop += a.bottom - z.bottom + 8; }
      if (focus) { var f = focus === 'h' ? el.querySelector('h2') : el.querySelector('.gs-c [data-ggo="' + focus + '"]') || el.querySelector('h2'); focus = ''; f.focus({ preventScroll: stay }); }
    }
    el.addEventListener('toggle', function (ev) {
      var x = ev.target, b = x.dataset && x.dataset.gbook, box = b && x.querySelector('.mbody');
      if (!b || !x.open || box.firstChild) return;
      load().then(function (d) { box.innerHTML = '<ul class="gs-l">' + d.all.filter(function (s) { return s[0] === b; }).map(function (s) { return line(d, s); }).join('') + '</ul>'; });
    }, true);
    var seen = window.IntersectionObserver && new IntersectionObserver(function (x) { if (x.some(function (i) { return i.isIntersecting; }) && !shown) draw(); });
    if (seen) seen.observe(el);
    el.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-beside]'), g = ev.target.closest('[data-ggo]');
      if (b) {
        beside = b.dataset.beside;
        [].forEach.call(el.querySelectorAll('[data-beside]'), function (x) { x.setAttribute('aria-pressed', x === b); });
        [].forEach.call(el.querySelectorAll('.gs-c'), function (x) { x.classList.toggle('beside', x.dataset.b === beside); x.classList.toggle('lead', x.dataset.b === lead(state.book, beside)); });
      } else if (g) {
        ev.stopPropagation();
        var p = g.dataset.ggo.split('.'); focus = g.classList.contains('gs-v') ? g.dataset.ggo : 'h';
        if (g.classList.contains('gs-v') && p[0] !== state.book) beside = state.book;   /* on a narrow screen the two columns stay as they are */
        if (p[0] === state.book && +p[1] === state.ch && +p[2] === state.v) draw(true); else WS.go(p[0], +p[1], +p[2]);
      }
    });
    return { underWords: true, texts: function () { return []; }, render: function () { draw(true); }, paint: function () { draw(); }, dispose: function () { if (seen) seen.disconnect(); } };
  }
  /* For the Passage guide: the places in the other Gospels for the verse in view. */
  WS.gospels = { at: function () { return !has() || G4.indexOf(state.book) < 0 ? Promise.resolve(null) : load().then(function (d) { var s = sectionAt(d, state.book, state.ch, state.v), o = s ? others(s) : []; return o.length ? { d: d, s: s, places: o } : null; }, function () { return null; }); },
    html: function (x) { return '<section><h3>' + esc(L('in')) + '</h3><p>' + headHTML(x.d, x.s) + '</p><p class="gs-refs">' + x.places.map(function (p) { return '<button type="button" class="btn" data-pggo="' + to(p) + '">' + esc(name(p)) + '</button>'; }).join('') + '</p><button type="button" class="btn" data-pg="gospels">' + esc(L('sides')) + '</button></section>'; } };
  WS.panel({ id: 'gospels', component: 'gospels', title: G.title, group: 'study', build: panel });
})();
