/* The Old Testament in the New: for the verse in view, the two verses side by side, in both directions. What a pair is called
 * (quotation, shared wording, compare) comes from two sources made by people, and each card names them: the UBS Parallel Passages
 * Database (CC BY-SA 4.0) and the footnotes of the Berean Standard Bible (public domain). Data: data/quotes/ (scripts/workspace_quotes.py).
 * WS.sides, the text of a passage in the reader's own Bible, is here for other panels that set passages side by side. */
(function () {
  'use strict';
  var WS = window.WS, state = WS.state, esc = WS.esc;
  var Q = {
    title: { en: 'Old Testament in the New', ja: '新約の中の旧約' },
    q: { en: 'Quotation', ja: '引用' }, w: { en: 'Similar wording', ja: '似た言い方' }, c: { en: 'Compare', ja: '参照' },
    qHow: { en: 'The New Testament takes up the words of this verse: the footnote of the Berean Bible names the place under words it prints as quoted, or both sources name it.', ja: '新約がこの節の言葉を取り入れています。ベレア聖書の脚注が、引用として印刷した言葉の出どころに挙げているか、二つの資料がどちらも挙げている箇所です。' },
    wHow: { en: 'One of the two sources names this verse, or one names it and the other only says “See”.', ja: '二つの資料の一方だけが挙げている箇所、または一方が挙げ、もう一方は「See（参照）」とだけ書いている箇所です。' },
    cHow: { en: 'The footnote of the Berean Bible says “See”. It can be an allusion, an event, or a word that is explained there.', ja: 'ベレア聖書の脚注が「See（参照）」としている箇所です。それとなく触れた言葉、出来事、説明のある語などです。' },
    what: { en: 'What the labels mean', ja: '表示の意味' },
    named: { en: 'Named by', ja: '挙げている資料' }, both: { en: 'UBS Parallel Passages and the Berean Bible', ja: 'UBS Parallel Passages と ベレア聖書' }, ubs: { en: 'UBS Parallel Passages', ja: 'UBS Parallel Passages' }, bsb: { en: 'the Berean Bible', ja: 'ベレア聖書' },
    note: { en: 'Footnote', ja: '脚注' },
    ot: { en: 'Old Testament', ja: '旧約' }, nt: { en: 'New Testament', ja: '新約' },
    none: { en: 'The two sources name nothing for this verse.', ja: '二つの資料は、この節には何も挙げていません。' },
    noneCh: { en: 'The two sources name nothing for this chapter.', ja: '二つの資料は、この章には何も挙げていません。' },
    here: { en: 'In this chapter', ja: 'この章' }, all: { en: 'Every book of the New Testament', ja: '新約の書ごとの一覧' },
    more: { en: 'The passage goes on to {r}.', ja: '箇所は{r}まで続きます。' }, off: { en: 'This build has no data for this panel.', ja: 'このサイトには、このパネルのデータがまだありません。' },
    src: { en: 'Which verses belong together: UBS Parallel Passage Database, © 2023 United Bible Societies (CC BY-SA 4.0), and the footnotes of the Berean Standard Bible (public domain).',
      ja: 'どの節を並べるか：UBS Parallel Passage Database、© 2023 United Bible Societies（CC BY-SA 4.0）、Berean Standard Bible の脚注（パブリックドメイン）。' }
  };
  function L(k) { return WS.pick(Q[k]); }
  function colon() { return WS.siteLang() === 'en' ? ': ' : WS.colon(); }
  function quiet(p) { return p.then(function (d) { return d; }, function () { return null; }); }

  /* ---------- passages side by side ---------- */
  function mainText() { return WS.readIn() || WS.own() || (WS.manifest.texts.jpnm ? 'jpnm' : WS.ja()); }
  function plain(x) { return x == null ? '' : typeof x === 'string' ? x : x.map(function (s) { return s[0]; }).join(''); }
  function last(b, c) { return +WS.manifest.books[b].verses[c] || 0; }
  /* The verses [[chapter, verse], ...] from c:v to c2:v2. */
  function span(b, c, v, c2, v2) { var out = []; for (; c <= c2; c++, v = 1) for (; v <= (c === c2 ? v2 : last(b, c)); v++) out.push([c, v]); return out; }
  function rangeName(b, c, v, c2, v2) { return WS.bookName(b, true) + ' ' + c + ':' + v + (c2 !== c ? '-' + c2 + ':' + v2 : v2 !== v ? '-' + v2 : ''); }
  /* Places in the data are in the verse numbers of the English Bibles. The French Bible counts some chapters another way (the title of a psalm is a
   * verse); its word links carry the other number, so they say which of its verses is meant. maps[text/book/chapter] = { English verse: [its verses] }. */
  var maps = {};
  function key(b, c) { return mainText() + '/' + b + '/' + c; }
  function chapterMap(b, c) {
    var T = mainText(), i = WS.manifest.texts[T], k = key(b, c);
    if (maps[k]) return Promise.resolve(maps[k]);
    if (!i || !i.links || !WS.covers(T, b)) return Promise.resolve(null);
    return quiet(WS.getJSON('who/numbers.json')).then(function (n) {
      if (((n || {})[T] || []).indexOf(b + '/' + c) < 0) return null;
      return quiet(WS.getJSON(i.links.path + b + '/' + c + '.json')).then(function (d) {
        var m = maps[k] = {};
        Object.keys(d && d.verses || {}).forEach(function (v) {
          var n = {}, top; d.verses[v].forEach(function (l) { var o = l.ov || +v; n[o] = (n[o] || 0) + 1; if (!top || n[o] > n[top]) top = o; });
          if (top) (m[top] = m[top] || []).push(+v);
        });
        return m;
      });
    });
  }
  /* Reads what loc() needs for these places [book, chapter, verse, last chapter, last verse]. */
  function ready(list) { var seen = {}; return Promise.all(list.map(function (p) { return Promise.all([p[1], p[3]].map(function (c) { var k = key(p[0], c); if (seen[k]) return null; seen[k] = 1; return chapterMap(p[0], c); })); })); }
  /* A place in the numbers of the reader's own Bible. The same place when it counts as the English does, or has nothing for it. */
  function loc(p) {
    var a = maps[key(p[0], p[1])], z = maps[key(p[0], p[3])], x = a && a[p[2]], y = z && z[p[4]];
    return [p[0], p[1], x ? x[0] : p[2], p[3], y ? y[y.length - 1] : p[4]];
  }
  /* Verses [[chapter, verse], ...] (English numbers) in the reader's own Bible: { id, lang, verses: [[chapter, verse, text], ...] }; in English, with its name, when that Bible has no such book or verse. */
  function passage(b, list) {
    var T = mainText(), chs = list.map(function (x) { return x[0]; }).filter(function (c, n, a) { return a.indexOf(c) === n; });
    function read(id, places) {
      return Promise.all(chs.map(function (c) { return quiet(WS.getJSON('t/' + id + '/' + b + '/' + c + '.json')); })).then(function (d) {
        var by = {}; chs.forEach(function (c, i) { by[c] = d[i] && d[i].v || {}; });
        return { id: id, lang: WS.textInfo(id).lang, verses: places.map(function (x) {
          var t = by[x[0]], v = x[1];
          if (!t[v] && Object.keys(t).some(function (n) { return +n > v; })) while (v > 1 && !t[v]) v--;   /* printed together with the verse before it (2:26-27) */
          return [x[0], v, plain(t[v])]; }) };
      });
    }
    if (!WS.covers(T, b)) return read('bsb', list);
    return ready(chs.map(function (c) { return [b, c, 1, c, 1]; })).then(function () {
      var own = [], gap = false;
      list.forEach(function (x) { var m = maps[key(b, x[0])]; if (!m) own.push(x); else if (m[x[1]]) m[x[1]].forEach(function (v) { own.push([x[0], v]); }); else gap = true; });
      return gap ? read('bsb', list) : read(T, own).then(function (t) { return t.verses.some(function (x) { return x[2]; }) ? t : read('bsb', list); });
    });
  }
  /* The number of the English Bibles for the verse in view. */
  function englishVerse() {
    return chapterMap(state.book, state.ch).then(function (m) {
      return m && +Object.keys(m).filter(function (n) { return m[n].indexOf(state.v) >= 0; })[0] || state.v;
    });
  }
  WS.sides = { passage: passage, span: span, rangeName: rangeName, last: last, loc: loc, ready: ready, englishVerse: englishVerse, mainText: mainText, quiet: quiet };

  /* ---------- the panel ---------- */
  function has() { return !!WS.manifest.quotes; }
  function data() { return WS.getJSON('quotes/quotes.json'); }
  function isNT(b) { return WS.covers('grc', b); }
  function within(p, c, v) { return (p[1] < c || p[1] === c && p[2] <= v) && (p[3] > c || p[3] === c && p[4] >= v); }
  function ntOf(r) { return [r[0], r[1], r[2], r[1], r[3]]; }
  function otOf(r) { return r.slice(4, 9); }
  function name(p) { return rangeName.apply(null, loc(p)); }
  function to(p) { return loc(p).slice(0, 3).join('.'); }
  function placesOf(rows) { return [].concat.apply([], rows.map(function (r) { return [ntOf(r), otOf(r)]; })); }
  var RANK = { q: 0, w: 1, c: 2 };
  function rowsAt(d, b, c, v) {   /* the rows on one verse, or with v = 0 on a chapter: the clearest kind first */
    var side = isNT(b) ? ntOf : otOf;
    return d.rows.filter(function (r) { var p = side(r); return p[0] === b && (v ? within(p, c, v) : p[1] <= c && c <= p[3]); }).sort(function (x, y) { return RANK[x[9]] - RANK[y[9]]; });
  }
  function kind(k) { return '<span class="qt-k k-' + k + '">' + esc(L(k)) + '</span>'; }

  function panel(el) {
    el.classList.add('qt');
    var turn = 0, shown = '', focus = false;
    function card(r, d) {
      var note = r[11] >= 0 ? d.notes[r[11]] : '';
      return '<li class="qt-c"><p class="qt-h">' + kind(r[9]) + '</p><div class="qt-two">' + [['ot', otOf(r)], ['nt', ntOf(r)]].map(function (s) {
        return '<div class="qt-s" data-side="' + s[1].join('.') + '"><p class="small">' + esc(L(s[0])) + '</p><button type="button" class="qt-ref" data-qgo="' + to(s[1]) + '">' + esc(name(s[1])) + '</button><div class="qt-t"></div></div>'; }).join('') + '</div>' +
        '<p class="small">' + esc(L('named') + colon() + L(r[10] && note ? 'both' : r[10] ? 'ubs' : 'bsb')) + '</p>' + (note ? '<p class="small">' + esc(L('note') + colon()) + '<span lang="en">' + esc(note) + '</span></p>' : '') + '</li>';
    }
    function line(r) { return '<li><button type="button" class="qt-line" data-qgo="' + to(isNT(state.book) ? ntOf(r) : otOf(r)) + '"><b>' + esc(name(ntOf(r))) + '</b> <span>' + esc(name(otOf(r))) + '</span> ' + kind(r[9]) + '</button></li>'; }
    /* the texts of the cards; a long passage gives its first verses */
    function fill(root, mine) {
      [].forEach.call(root.querySelectorAll('.qt-s'), function (n) {
        var p = n.dataset.side.split('.').map(function (x, i) { return i ? +x : x; }), list = span.apply(null, p), cut = list.slice(0, 4);
        passage(p[0], cut).then(function (t) {
          if (mine !== turn || !n.isConnected) return;
          n.querySelector('.qt-t').innerHTML = '<div class="' + WS.textClass(t.id) + '" lang="' + t.lang + '">' + t.verses.map(function (x) { return '<p>' + (t.verses.length > 1 ? '<span class="vn">' + x[1] + '</span> ' : '') + esc(x[2]) + '</p>'; }).join('') + '</div>' +
            (t.id !== mainText() ? '<p class="small">' + esc(WS.textShort(t.id)) + '</p>' : '') +
            (list.length > cut.length ? '<p class="small">' + esc(L('more').replace('{r}', p[3] === p[1] ? loc(p)[4] : p[3] + ':' + loc(p)[4])) + '</p>' : '');
        });
      });
    }
    function draw(force) {
      if (!el.offsetParent) { shown = ''; return; }
      var key = [state.book, state.ch, state.v, state.lang, mainText()].join('|');
      if (key === shown && !force) return;
      shown = key;
      var mine = ++turn, b = state.book, ch = state.ch, v = state.v, title = L('title') + ' · ' + WS.bookName() + ' ' + ch + ':' + v;
      if (!has()) { el.innerHTML = '<h2>' + esc(L('title')) + '</h2><p>' + esc(L('off')) + '</p>'; return; }
      Promise.all([data(), englishVerse()]).then(function (got) {
        return ready(placesOf(rowsAt(got[0], b, ch, 0))).then(function () { return got; });
      }).then(function (got) {
        if (mine !== turn) return;
        var d = got[0], on = rowsAt(d, b, ch, got[1]), rest = rowsAt(d, b, ch, 0).filter(function (r) { return on.indexOf(r) < 0; });
        rest.sort(function (x, y) { var s = isNT(b) ? ntOf : otOf, p = s(x), q = s(y); return p[1] - q[1] || p[2] - q[2]; });
        var books = WS.manifest.order.filter(isNT);
        el.innerHTML = '<h2 tabindex="-1">' + esc(title) + '</h2>' + (on.length ? '<ul class="qt-l">' + on.map(function (r) { return card(r, d); }).join('') + '</ul>' : '<p>' + esc(L(rest.length ? 'none' : 'noneCh')) + '</p>') +
          (rest.length ? '<h3>' + esc(L('here')) + ' <span class="small">' + rest.length + '</span></h3><ul class="qt-ls">' + rest.map(line).join('') + '</ul>' : '') +
          '<details class="ows-more"><summary>' + esc(L('what')) + '</summary><div class="mbody"><dl class="qt-d">' + ['q', 'w', 'c'].map(function (k) { return '<dt>' + kind(k) + '</dt><dd>' + esc(L(k + 'How')) + '</dd>'; }).join('') + '</dl></div></details>' +
          '<h3>' + esc(L('all')) + '</h3>' + books.map(function (x) {
            var n = d.rows.filter(function (r) { return r[0] === x; }).length;
            return n ? '<details class="ows-more" data-qbook="' + x + '"><summary>' + esc(WS.bookName(x)) + '<span class="ows-count">' + n + '</span></summary><div class="mbody"></div></details>' : ''; }).join('') +
          '<p class="small">' + esc(L('src')) + '</p>';
        fill(el, mine);
        if (focus) { focus = false; el.scrollTop = 0; el.querySelector('h2').focus({ preventScroll: true }); }
      }).catch(function () { el.innerHTML = '<h2>' + esc(title) + '</h2><p>' + esc(L('off')) + '</p>'; });
    }
    /* one book of the list, written when it is opened */
    el.addEventListener('toggle', function (ev) {
      var x = ev.target, b = x.dataset && x.dataset.qbook, box = b && x.querySelector('.mbody');
      if (!b || !x.open || box.firstChild) return;
      data().then(function (d) { var rows = d.rows.filter(function (r) { return r[0] === b; }); return ready(placesOf(rows)).then(function () { return rows; }); }).then(function (rows) { box.innerHTML = '<ul class="qt-ls">' + rows.map(function (r) { return line(r).replace(/data-qgo="[^"]*"/, 'data-qgo="' + to(ntOf(r)) + '"'); }).join('') + '</ul>'; });
    }, true);
    var seen = window.IntersectionObserver && new IntersectionObserver(function (x) { if (x.some(function (i) { return i.isIntersecting; }) && !shown) draw(); });
    if (seen) seen.observe(el);
    el.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-qgo]'); if (!b) return;
      ev.stopPropagation();
      var p = b.dataset.qgo.split('.'); focus = true;
      if (p[0] === state.book && +p[1] === state.ch && +p[2] === state.v) draw(true); else WS.go(p[0], +p[1], +p[2]);
    });
    return { underWords: true, texts: function () { return []; }, render: function () { draw(true); }, paint: function () { draw(); }, dispose: function () { if (seen) seen.disconnect(); } };
  }
  /* For the Passage guide: the first rows of the verse in view, and how many there are. */
  WS.quotes = { at: function () { return !has() ? Promise.resolve([]) : Promise.all([data(), englishVerse()]).then(function (g) { var rows = rowsAt(g[0], state.book, state.ch, g[1]); return ready(placesOf(rows)).then(function () { return rows; }); }).then(null, function () { return []; }); },
    line: function (r) { var o = isNT(state.book) ? otOf(r) : ntOf(r); return '<li><button type="button" class="qt-line" data-pggo="' + to(o) + '"><b>' + esc(name(o)) + '</b> ' + kind(r[9]) + '</button></li>'; } };
  WS.panel({ id: 'quotes', component: 'quotes', title: Q.title, group: 'study', build: panel });
})();
