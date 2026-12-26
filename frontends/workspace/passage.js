/* Passage guide: one page for the verse in view that gathers what the workspace holds on it: the verse in the reader's own
 * Bible, who and what place is named (with a map), passages readers linked to it, its main words with the Greek or Hebrew
 * behind them, a note on it when the build has a commentary, the reader's own note, and the way on to the other tools.
 * Nothing here is new data: every part opens the panel it comes from. */
(function () {
  'use strict';
  var WS = window.WS, state = WS.state, esc = WS.esc;
  var G = {
    title: { en: 'Passage guide', ja: '箇所ガイド' },
    read: { en: 'Read the chapter', ja: '章を読む' },
    named: { en: 'People and places', ja: '人物と地名' }, inChapter: { en: 'Also in this chapter', ja: 'この章のほかの名前' },
    nobody: { en: 'No name in this verse.', ja: 'この節に名前は出てきません。' },
    links: { en: 'Related passages', ja: '関連する箇所' }, allLinks: { en: 'All related passages', ja: '関連する箇所をすべて見る' },
    noLinks: { en: 'No related passages for this verse.', ja: 'この節に関連する箇所はありません。' },
    sides: { en: 'Read them side by side', ja: '並べて読む' },
    words: { en: 'Key words', ja: '大切な語' }, wordsHow: { en: 'Tap a word to study it.', ja: '語を押すと、語句研究が開きます。' }, times: { en: '{n} in the New Testament', ja: '新約に{n}回' },
    explain: { en: 'Explanation', ja: '注解' }, allNotes: { en: 'Read the commentary', ja: '注解を読む' },
    mine: { en: 'Your note', ja: '自分のメモ' }, write: { en: 'Write a note', ja: 'メモを書く' }, edit: { en: 'Change the note', ja: 'メモを直す' },
    next: { en: 'More on this passage', ja: 'さらに調べる' },
    src: { en: 'Related passages: OpenBible.info (CC BY 4.0). Names: STEPBible TIPNR (CC BY 4.0). Words: STEPBible TAGNT and TAHOT (CC BY 4.0).',
      ja: '関連する箇所：OpenBible.info（CC BY 4.0）。名前：STEPBible TIPNR（CC BY 4.0）。語：STEPBible TAGNT、TAHOT（CC BY 4.0）。' }
  };
  function L(k) { return WS.pick(G[k]); }
  function quiet(p) { return p.then(function (d) { return d; }, function () { return null; }); }
  function mainText() { return WS.readIn() || WS.own() || (WS.manifest.texts.jpnm ? 'jpnm' : WS.ja()); }
  function plain(x) { return x == null ? '' : typeof x === 'string' ? x : Array.isArray(x) ? x.map(function (s) { return s[0]; }).join('') : ''; }
  function chapterOf(id, b, c) { return WS.covers(id, b) ? quiet(WS.getJSON('t/' + id + '/' + b + '/' + c + '.json')) : Promise.resolve(null); }
  var byOsis = null;
  function code(o) {
    if (!byOsis) { byOsis = {}; Object.keys(WS.manifest.books).forEach(function (c) { byOsis[WS.manifest.books[c].osis || c] = c; byOsis[c] = byOsis[c] || c; }); Object.keys(NT).forEach(function (k) { byOsis[k] = NT[k]; }); }
    return byOsis[o];
  }
  var NT = { Matt: 'Mat', Mark: 'Mrk', Luke: 'Luk', John: 'Jhn', Acts: 'Act', '1Cor': '1Co', '2Cor': '2Co', Phil: 'Php', '1Thess': '1Th', '2Thess': '2Th', '1Tim': '1Ti', '2Tim': '2Ti',
    Titus: 'Tit', Phlm: 'Phm', '1Pet': '1Pe', '2Pet': '2Pe', '1John': '1Jn', '2John': '2Jn', '3John': '3Jn', Jude: 'Jud' };
  function parts(osis) {
    var m = /^([1-3]?[A-Za-z]+)\.(\d+)\.(\d+)(?:-[1-3]?[A-Za-z]+\.(\d+)\.(\d+))?/.exec(osis || ''), c = m && code(m[1]);
    return c ? { b: c, c: +m[2], v: +m[3], to: m[4] === m[2] ? +m[5] : +m[3], more: m[4] && m[4] !== m[2] ? m[4] + ':' + m[5] : '' } : null;
  }
  function refName(r) { return WS.bookName(r.b, true) + ' ' + r.c + ':' + r.v + (r.more ? '-' + r.more : r.to > r.v ? '-' + r.to : ''); }

  /* The verse number of the English Bibles (which the Hebrew, the names and the related passages follow) for the reader's own verse:
   * they differ where a Bible counts a psalm's title as a verse. The word links carry the other number. */
  function numbered(links, v) { var ls = links && links.verses && links.verses[v]; return ls && ls[0] && ls[0].ov || v; }
  /* The main words of the verse: nouns, verbs and adjectives, without the names (they stand above) and the commonest words; the rarer first,
   * shown in the order of the verse. */
  var DULL = { G1510: 1, G2192: 1, G4160: 1, G3004: 1, G1096: 1, G2064: 1, G0846: 1, G3956: 1, G5100: 1, G3739: 1, G4183: 1, G1473: 1, G2036: 1, G3708: 1, G0444: 1 };
  function keyWords(orig, ev, common, names) {
    var x = orig && (orig.verses || []).filter(function (y) { return y.v === ev; })[0], seen = {}, isName = {};
    if (!x || !x.w) return [];
    names.forEach(function (n) { isName[String(n.num).slice(0, 5)] = 1; });
    var all = x.w.filter(function (w) {
      if (!w.s || seen[w.s] || isName[w.s.slice(0, 5)]) return false;
      var ok = w.i ? ['noun', 'verb', 'adjective'].indexOf((WS.morph[w.m] || {}).pos) >= 0 && !DULL[w.s] && !/-P$/.test(w.m) : /(^|\/)[HA]?[NVA][a-z]/.test(w.m) && !/(^|\/)[HA]?Np/.test(w.m) && common.indexOf(w.s) < 0;
      if (ok) seen[w.s] = 1;
      return ok;
    });
    if (x.w[0] && x.w.some(function (w) { return w.i; })) all.sort(function (a, b) { return ((WS.lex[a.s] || {}).n || 0) - ((WS.lex[b.s] || {}).n || 0); });
    return all.slice(0, 6).sort(function (a, b) { return (a.i || a.n) - (b.i || b.n); });
  }
  /* The reader's own words for word i of verse ev of the original, from the links of one text. */
  function render(links, text, ev, i) {
    var out = '';
    if (links && text) Object.keys(links.verses).some(function (v) {
      return links.verses[v].some(function (l) {
        if ((l.ov || +v) !== ev || l.g.indexOf(i) < 0 || !l.sp) return false;
        var str = plain(text.v[v]);
        out = l.sp.map(function (p) { return str.slice(p[0], p[1]); }).join(' … ').replace(/^[\s,.;:“”"'¿¡]+|[\s,.;:!?“”"']+$/g, '');
        return true;
      });
    });
    return out;
  }

  function panel(el) {
    el.classList.add('pg');
    var turn = 0, shown = '', focus = false;
    function draw(force) {
      if (!el.offsetParent) { shown = ''; return; }    /* behind another tab: made when it comes forward */
      var key = [state.book, state.ch, state.v, state.lang].join('|');
      if (key === shown && !force) return;
      shown = key;
      var mine = ++turn, b = state.book, ch = state.ch, v = state.v, T = mainText(), lt = WS.LT(), info = WS.manifest.texts[lt], nt = WS.covers('grc', b), O = nt ? 'grc' : 'hbo';
      var linkFile = info && info.links && info.links.to.indexOf(O) >= 0 && WS.covers(lt, b) ? quiet(WS.getJSON(info.links.path + b + '/' + ch + '.json')) : Promise.resolve(null);
      var com = Object.keys(WS.manifest.commentaries || {}).filter(function (id) { return nt || id === 'study-notes'; })[0];   /* the older works cover the New Testament only */
      Promise.all([chapterOf(T, b, ch), linkFile, lt === T ? null : chapterOf(lt, b, ch), chapterOf(O, b, ch), quiet(WS.who.book(b)),
        window.WS_SITE ? quiet(fetch('../companion/data/' + b + '.' + ch + '.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })) : null,
        nt || !WS.who.has() ? null : quiet(WS.getJSON('who/hcommon.json')), WS.who.has() ? quiet(WS.getJSON('who/numbers.json')) : null,
        com ? quiet(WS.getJSON('c/' + com + '/' + b + '/' + ch + '.json')) : null, WS.quotes ? WS.quotes.at() : [], WS.gospels ? WS.gospels.at() : null]).then(function (r) {
        if (mine !== turn) return;
        var text = r[0], links = r[1], ltText = lt === T ? text : r[2], orig = r[3], who = r[4] || { e: [], v: {} }, xr = r[5], numbers = r[7] || {}, note = r[8];
        var ev = lt === T ? numbered(links, v) : v, ref = WS.bookName() + ' ' + ch + ':' + v, tInfo = WS.textInfo(T);
        var names = WS.who.rows(who, ch, ev), all = WS.who.rows(who, ch, 0), rest = all.filter(function (x) { return !names.some(function (n) { return n.id === x.id; }); }).sort(function (x, y) { return y.here - x.here; });
        var body = WS.verseHTML(T, v) || esc(plain(text && text.v && text.v[v]));
        var h = '<h2 tabindex="-1">' + esc(L('title') + ' · ' + ref) + '</h2>' +
          '<blockquote class="pg-verse ' + WS.textClass(T) + '" lang="' + tInfo.lang + '">' + (body ? body.replace(/ data-(v|i|g|s|in|to|at)="[^"]*"/g, '').replace(/class="jl[^"]*"/g, '').replace(/ title="[^"]*"/g, '') : esc(WS.pick(WS.T.noVerse))) + '</blockquote>' +
          '<p class="pg-under"><span class="small">' + esc(WS.textShort(T)) + '</span>' + (WS.listen && WS.dock.getPanel(T) ? WS.listen.button(T) : '') + '<button type="button" class="btn" data-pg="read">' + esc(L('read')) + '</button></p>';
        /* names */
        if (all.length) {
          h += '<section><h3>' + esc(L('named')) + '</h3>' + (names.length ? WS.who.chips(names) : '<p class="small">' + esc(L('nobody')) + '</p>') +
            (all.some(function (x) { return x.at; }) ? '<div class="pp-mapbox"></div>' : '') +
            (rest.length ? '<details class="ows-more"' + (names.length ? '' : ' open') + '><summary>' + esc(L('inChapter')) + '<span class="ows-count">' + rest.length + '</span></summary><div class="mbody">' + WS.who.chips(rest) + '</div></details>' : '') + '</section>';
        }
        /* related passages */
        var row = xr && xr.verses.filter(function (x) { return x.ref && new RegExp(':' + ev + '$').test(x.ref); })[0], xs = (row && row.xrefs || []).map(function (x) { return { p: parts(x.osis), text: x.text, ref: x.ref }; }).filter(function (x) { return x.p; });
        if (xr) h += '<section><h3>' + esc(L('links')) + '</h3>' + (xs.length ? '<ul class="pg-refs">' + xs.slice(0, 4).map(function (x, n) {
          return '<li><button type="button" class="pg-ref" data-pggo="' + x.p.b + '.' + x.p.c + '.' + x.p.v + '"><b>' + esc(refName(x.p)) + '</b><span lang="en" data-x="' + n + '">' + esc(x.text || '') + '</span></button></li>'; }).join('') + '</ul>' +
          (xs.length > 4 ? '<button type="button" class="btn" data-pg="xrefs">' + esc(L('allLinks')) + ' (' + xs.length + ')</button>' : '') : '<p class="small">' + esc(L('noLinks')) + '</p>') + '</section>';
        /* the Old Testament in the New, both ways */
        if (r[9].length) h += '<section><h3>' + esc(WS.itemName('quotes')) + '</h3><ul class="qt-ls">' + r[9].slice(0, 4).map(WS.quotes.line).join('') + '</ul><button type="button" class="btn" data-pg="quotes">' + esc(L('sides')) + (r[9].length > 4 ? ' (' + r[9].length + ')' : '') + '</button></section>';
        if (r[10]) h += WS.gospels.html(r[10]);
        /* words */
        var kw = keyWords(orig, ev, r[6] || [], all);
        if (kw.length) h += '<section><h3>' + esc(L('words')) + '</h3><p class="small">' + esc(L('wordsHow')) + '</p><ul class="pg-words">' + kw.map(function (w) {
          var own = render(links, ltText, ev, w.i || w.n), lx = WS.lex[w.s] || {}, gl = String(w.g || lx.g || '').replace(/[\[\]<>]/g, '').replace(/[,.;:·]+$/, '');
          return '<li><button type="button" class="pg-word" data-w="' + (w.i || w.n) + '" data-num="' + esc(w.s) + '"><b' + (own ? ' lang="' + WS.textInfo(lt).lang + '"' : ' lang="en"') + '>' + esc(own || gl) + '</b>' +
            '<span><span class="pg-o" lang="' + O + '">' + esc(w.t) + '</span>' + (w.x ? ' <span lang="en">' + esc(w.x) + '</span>' : '') + (own && gl && WS.siteLang() !== 'en' ? ' <span lang="en">' + esc(gl) + '</span>' : '') + (w.i && lx.n ? ' <span class="small">' + esc(L('times').replace('{n}', lx.n)) + '</span>' : '') + '</span></button></li>';
        }).join('') + '</ul></section>';
        /* the commentary, when this build has one: the notes on this verse */
        if (note && com) {
          var on = (note.notes || []).filter(function (x) { return x[0] <= ev && ev <= x[3]; }).slice(0, 2).map(function (x) { return x[1]; })
            .concat((note.v || []).filter(function (x) { return x[0] === ev; }).slice(0, 1).map(function (x) { return '<p>' + esc(x[1][0]) + '</p>'; }));
          if (on.length) h += '<section><h3>' + esc(L('explain')) + '</h3><div class="pg-note" lang="en">' + on.join('') + '</div><p class="small">' + esc(WS.pick(WS.manifest.commentaries[com])) + '</p><button type="button" class="btn" data-pg="commentary">' + esc(L('allNotes')) + '</button></section>';
        }
        var own = WS.vnote(b, ch, v);
        h += '<section><h3>' + esc(L('mine')) + '</h3>' + (own && own.text ? '<p class="pg-mine">' + esc(own.text) + '</p>' : '') + '<button type="button" class="btn" data-pg="notes">' + esc(L(own && own.text ? 'edit' : 'write')) + '</button></section>' +
          '<section><h3>' + esc(L('next')) + '</h3><p class="pg-next">' + ['parallel', nt ? 'greek' : 'hebrew', 'search', 'gfind', 'copyverses', 'guide'].filter(WS.item).map(function (id) {
            return '<button type="button" class="btn" data-pg="' + id + '">' + esc(WS.itemName(id)) + '</button>'; }).join('') + '</p></section>' +
          '<p class="small">' + esc(L('src')) + '</p>';
        el.innerHTML = h;
        if (focus) { focus = false; el.scrollTop = 0; el.querySelector('h2').focus({ preventScroll: true }); }
        var box = el.querySelector('.pp-mapbox');
        if (box) {
          var here = names.filter(function (x) { return x.at; }).map(function (x) { return { names: x.names, at: x.at, main: true }; });
          WS.who.mapInto(box, here.concat(rest.filter(function (x) { return x.at; }).slice(0, 12)));
        }
        /* the related passages in the reader's own Bible, once those chapters are here; a chapter that Bible numbers another way stays in English */
        if (tInfo.lang !== 'en') xs.slice(0, 4).forEach(function (x, n) {
          if ((numbers[T] || []).indexOf(x.p.b + '/' + x.p.c) >= 0) return;
          chapterOf(T, x.p.b, x.p.c).then(function (d) {
            var s = mine === turn && d && el.querySelector('[data-x="' + n + '"]'), t = '', k;
            if (!s) return;
            for (k = x.p.v; k <= Math.min(x.p.to, x.p.v + 3); k++) t += (t ? (/^(zh|ja)$/.test(tInfo.lang) ? '' : ' ') : '') + plain(d.v[k]);
            if (t) { s.textContent = t; s.lang = tInfo.lang; }
          });
        });
      });
    }
    var seen = window.IntersectionObserver && new IntersectionObserver(function (x) { if (x.some(function (i) { return i.isIntersecting; }) && !shown) WS.use(WS.setOf('pguide'), draw); });
    if (seen) seen.observe(el);
    el.addEventListener('click', function (ev) {
      var b = ev.target.closest('button'); if (!b) return;
      if (b.matches('.lx-ref')) { var r = b.dataset.ref.split('.'); focus = true; WS.go(r[0], +r[1], +r[2]); }
      else if (b.dataset.who) WS.who.show(b.dataset.who);
      else if (b.dataset.pggo) { var p = b.dataset.pggo.split('.'); focus = true; WS.go(p[0], +p[1], +p[2]); }
      else if (b.dataset.w) {
        if (WS.covers('grc')) { WS.selectWord(state.v, +b.dataset.w, b.dataset.num); var w = WS.ensurePanel('word'); if (w) w.api.setActive(); }
        else WS.selectHebrew(state.v, +b.dataset.w, b.dataset.num);
      } else if (b.dataset.pg === 'read') WS.showBible();
      else if (b.dataset.pg) { var q = WS.ensurePanel(b.dataset.pg); if (q) q.api.setActive(); }
    });
    return {
      underWords: true,   /* another Bible came to the front: its verse and its words */
      texts: function () { return [mainText()].filter(function (id) { return WS.covers(id); }); },
      render: function () { draw(true); },
      paint: function () { draw(); },
      dispose: function () { if (seen) seen.disconnect(); }
    };
  }
  WS.panel({ id: 'pguide', component: 'pguide', title: G.title, group: 'study', build: panel });
})();
