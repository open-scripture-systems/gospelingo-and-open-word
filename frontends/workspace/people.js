/* People and places, whole Bible: who and what is named in the chapter in view, and one page for each name: when they
 * lived, family, a map, every verse. A name opens from the Passage guide, from the card of a tapped word, from the search
 * box here, from a name typed in the command box, or from an address (?who=H1732).
 * Data: data/who/ (scripts/workspace_people.py): STEPBible TIPNR (CC BY 4.0), names as the reader's own Bible prints them.
 * The map is drawn here from Natural Earth (public domain): no tiles, no request to anyone. */
(function () {
  'use strict';
  var WS = window.WS, state = WS.state, esc = WS.esc;
  var P = {
    title: { en: 'People and places', ja: '人物と地名' },
    find: { en: 'Find a person or place', ja: '人物・地名を探す' },
    none: { en: 'No name found for', ja: '見つかりません：' },
    here: { en: 'Named in this chapter', ja: 'この章に出てくる名前' }, nobody: { en: 'No person or place is named in this chapter.', ja: 'この章に人名や地名は出てきません。' },
    people: { en: 'People', ja: '人物' }, places: { en: 'Places', ja: '地名' }, things: { en: 'Other names', ja: 'そのほかの名前' },
    back: { en: 'Names in this chapter', ja: 'この章の名前' },
    also: { en: 'Also called', ja: '別の呼び名' }, orig: { en: 'In the original', ja: '原語' },
    family: { en: 'Family', ja: '家族' }, parents: { en: 'Parents', ja: '親' }, siblings: { en: 'Brothers and sisters', ja: '兄弟姉妹' },
    partners: { en: 'Married to', ja: '配偶者' }, children: { en: 'Children', ja: '子' },
    map: { en: 'On the map', ja: '地図' }, near: { en: 'The exact spot is not known; the dot is near it.', ja: '正確な場所は分かっていません。点はその近くです。' },
    verses: { en: 'Every verse', ja: '出てくる節' }, count: { en: '{n} verses, first in {r}', ja: '{n}節、最初は{r}' }, count1: { en: 'One verse: {r}', ja: '1節だけ：{r}' },
    folk: { en: 'These verses count the people named after him too.', ja: 'この人の名で呼ばれる民を指す節も含みます。' },
    link: { en: 'Copy a link to this page', ja: 'このページへのリンクをコピー' }, linked: { en: 'Link copied.', ja: 'リンクをコピーしました。' },
    more: { en: 'Show all', ja: 'すべて表示' },
    off: { en: 'The names could not be loaded.', ja: '名前を読み込めませんでした。' },
    src: { en: 'Names, verses, family and coordinates: STEPBible TIPNR (CC BY 4.0). Map: Natural Earth (public domain).', ja: '名前、節、家族、座標：STEPBible TIPNR（CC BY 4.0）。地図：Natural Earth（パブリックドメイン）。' },
    tribe: { en: 'Tribe of {t}', ja: '{t}族' }, about: { en: 'About {n}', ja: '{n}について' }, dots: { en: 'Map: {n}', ja: '地図：{n}' }
  };
  var KIND = {
    man: { en: 'Man', ja: '男性' }, woman: { en: 'Woman', ja: '女性' }, group: { en: 'Group of people', ja: '集団' }, place: { en: 'Place', ja: '地名' },
    time: { en: 'Month or feast', ja: '月・祭り' }, music: { en: 'Term in the Psalms', ja: '詩篇の用語' }, star: { en: 'Stars', ja: '星' }, god: { en: 'God of the nations', ja: '諸国の神' },
    language: { en: 'Language', ja: '言語' }, other: { en: 'Name', ja: '名前' }
  };
  var ROLE = {
    'High Priest': { en: 'High priest', ja: '大祭司' }, King: { en: 'King', ja: '王' }, Queen: { en: 'Queen', ja: '王妃' }, Prophetess: { en: 'Prophetess', ja: '女預言者' },
    Prophet: { en: 'Prophet', ja: '預言者' }, Priest: { en: 'Priest', ja: '祭司' }, Levite: { en: 'Levite', ja: 'レビ人' }, Judge: { en: 'Judge', ja: '士師' }, Apostle: { en: 'Apostle', ja: '使徒' },
    Pharaoh: { en: 'Pharaoh', ja: 'ファラオ' }, Emperor: { en: 'Emperor', ja: '皇帝' }, Tetrarch: { en: 'Tetrarch', ja: '領主' }, Governor: { en: 'Governor', ja: '総督' },
    Singer: { en: 'Singer', ja: '歌うたい' }, Warrior: { en: 'Warrior', ja: '勇士' }, Prince: { en: 'Prince', ja: '君' }
  };
  var TIME = {
    flood: { en: 'before the flood', ja: '洪水の前' }, patriarchs: { en: 'time of the patriarchs', ja: '族長の時代' }, exodus: { en: 'time of the exodus', ja: '出エジプトの時代' },
    judges: { en: 'before the kings', ja: '王国の前' }, united: { en: 'time of Saul, David and Solomon', ja: 'サウル、ダビデ、ソロモンの時代' }, divided: { en: 'time of the two kingdoms', ja: '南北王国の時代' },
    exile: { en: 'exile and return', ja: '捕囚と帰還の時代' }, nt: { en: 'time of the New Testament', ja: '新約の時代' }
  };
  var TRIBE = { Judah: 'H3063G', Levi: 'H3878', Benjamin: 'H1144G', Asher: 'H0836G', Simeon: 'H8095G', Manasseh: 'H4519G', Gad: 'H1410G', Reuben: 'H7205', Ephraim: 'H0669G',
    Issachar: 'H3485G', Naphtali: 'H5321', Zebulun: 'H2074', Dan: 'H1835G' };
  function L(k) { return WS.pick(P[k]); }
  function code() { return WS.enLike() ? state.lang : 'ja'; }
  /* A name in the reader's language, as { t, lang }: English where that language has none. */
  function nm(names) { var c = code(), one = function (x) { return Array.isArray(x) ? x[0] : x; }; return one(names[c]) ? { t: one(names[c]), lang: c } : { t: one(names.en), lang: 'en' }; }
  function nameHTML(names) { var n = nm(names); return '<span' + (n.lang === code() ? '' : ' lang="en"') + '>' + esc(n.t) + '</span>'; }
  function sep() { return state.lang === 'ja' || state.lang === 'both' ? '・' : ' · '; }

  /* ---------- the names of a chapter ---------- */
  function has() { return !!(WS.manifest && WS.manifest.who); }
  function book(b) { return has() ? WS.getJSON('who/b/' + b + '.json') : Promise.resolve({ e: [], v: {} }); }
  /* The names of one verse (or of the chapter, v = 0), each once: { id, kind, n, role, time, tribe, names, at, form } */
  function rows(d, ch, v) {
    var c = d.v[ch] || {}, seen = {}, out = [];
    (v ? [v] : Object.keys(c)).forEach(function (k) {
      (c[k] || []).forEach(function (x) {
        var e = d.e[x[0]];
        if (seen[e[0]]) { if (!v) seen[e[0]].here++; return; }
        out.push(seen[e[0]] = { id: e[0], kind: e[1], n: e[2], role: e[3], time: e[4], tribe: e[5], names: e[6][x[1]][1], num: e[6][x[1]][0], at: e[7], here: 1 });
      });
    });
    return out;
  }
  /* Who the word with this Strong's number names in this verse, or null; null too when the verse names two of that name
   * (the two called James in Acts 1:13): the word alone does not say which one was tapped. */
  function named(b, ch, v, strong) {
    return book(b).then(function (d) {
      var all = ((d.v[ch] || {})[v] || []).map(function (x) { var e = d.e[x[0]]; return { id: e[0], num: e[6][x[1]][0], names: e[6][x[1]][1] }; });
      var hits = all.filter(function (x) { return x.num.slice(0, 5) === String(strong).slice(0, 5); }), same = hits.filter(function (x) { return x.num === strong; });
      if (same.length === 1 && String(strong).length > 5) hits = same;
      return hits.length && hits.every(function (x) { return x.id === hits[0].id; }) ? hits[0] : null;
    });
  }
  function factText(k, role, time) {
    return [role ? WS.pick(ROLE[role]) : WS.pick(KIND[k]), time ? WS.pick(TIME[time]) : ''].filter(Boolean).join(sep());
  }
  function chip(r) {
    return '<li><button type="button" class="ows-chip pp-chip" data-who="' + esc(r.id) + '"><span class="pp-k k-' + (r.kind === 'place' ? 'place' : r.kind === 'man' || r.kind === 'woman' ? 'person' : 'other') + '" aria-hidden="true"></span>' + nameHTML(r.names) + '</button></li>';
  }
  function chips(list) { return list.length ? '<ul class="ows-chips pp-chips">' + list.map(chip).join('') + '</ul>' : ''; }

  /* ---------- the map ---------- */
  /* points: [{ id, names, at: [lat, lon], main }]. Drawn to the width of its box; every dot is also a button in the list beside it,
   * so the picture is one image for a screen reader, named after its places. */
  function mapInto(box, points) {
    points = points.filter(function (p) { return p.at; });
    if (!points.length) { box.hidden = true; return Promise.resolve(); }
    return WS.getJSON('who/map.json').then(function (m) {
      if (!box.isConnected) return;
      var W = Math.max(260, Math.min(640, box.clientWidth || 320)), H = Math.round(W * 0.72);
      var la = points.map(function (p) { return p.at[0]; }), lo = points.map(function (p) { return p.at[1]; });
      var a0 = Math.min.apply(null, la), a1 = Math.max.apply(null, la), o0 = Math.min.apply(null, lo), o1 = Math.max.apply(null, lo);
      var mid = (a0 + a1) / 2, k = Math.cos(mid * Math.PI / 180), pad = 1.24, span = Math.max((o1 - o0) * k / W, (a1 - a0) / H, 2.6 / H) * pad;
      var x = function (o) { return W / 2 + (o - (o0 + o1) / 2) * k / span; }, y = function (a) { return H / 2 - (a - mid) / span; };
      var west = (o0 + o1) / 2 - W / 2 * span / k, east = (o0 + o1) / 2 + W / 2 * span / k, south = mid - H / 2 * span, north = mid + H / 2 * span;
      var fine = west >= 31 && east <= 39.5 && south >= 28 && north <= 37;
      var path = function (rings, close) {
        return (rings || []).map(function (r) {
          var i, d = '', X0 = 1e9, X1 = -1e9, Y0 = 1e9, Y1 = -1e9;
          for (i = 0; i < r.length; i += 2) { var px = x(r[i] / 100), py = y(r[i + 1] / 100); X0 = Math.min(X0, px); X1 = Math.max(X1, px); Y0 = Math.min(Y0, py); Y1 = Math.max(Y1, py); d += (i ? 'L' : 'M') + px.toFixed(1) + ' ' + py.toFixed(1); }
          return X1 < 0 || X0 > W || Y1 < 0 || Y0 > H ? '' : d + (close ? 'Z' : '');
        }).join('');
      };
      var boxes = points.map(function (p) { return [x(p.at[1]) - 6, y(p.at[0]) - 6, x(p.at[1]) + 6, y(p.at[0]) + 6]; }), labels = '';
      points.slice().sort(function (a, b) { return (b.main ? 1 : 0) - (a.main ? 1 : 0); }).forEach(function (p) {
        var n = nm(p.names).t, w = 0, i, X = x(p.at[1]), Y = y(p.at[0]);
        for (i = 0; i < n.length; i++) w += n.charCodeAt(i) > 0x2e80 ? 13.5 : 7.6;
        [[9, 4, 'start'], [-9, 4, 'end'], [0, -11, 'middle'], [0, 21, 'middle']].some(function (o) {
          var left = X + o[0] - (o[2] === 'end' ? w : o[2] === 'middle' ? w / 2 : 0), b = [left, Y + o[1] - 12, left + w, Y + o[1] + 4];
          if (b[0] < 2 || b[2] > W - 2 || b[1] < 2 || b[3] > H - 2 || boxes.some(function (q) { return b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1] && !(q[2] - q[0] === 12 && Math.abs((q[0] + q[2]) / 2 - X) < 0.1 && Math.abs((q[1] + q[3]) / 2 - Y) < 0.1); })) return false;
          boxes.push(b);
          labels += '<text x="' + (X + o[0]).toFixed(1) + '" y="' + (Y + o[1]).toFixed(1) + '" text-anchor="' + o[2] + '"' + (p.main ? ' class="me"' : '') + '>' + esc(n) + '</text>';
          return true;
        });
      });
      var label = L('dots').replace('{n}', points.map(function (p) { return nm(p.names).t; }).join(', '));
      box.innerHTML = '<svg class="pp-map" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(label) + '">' +
        '<rect class="sea" width="' + W + '" height="' + H + '"/><path class="land" d="' + path(fine && m.nearLand ? m.nearLand : m.land, true) + '"/><path class="lake" d="' + path(m.lakes, true) + '"/><path class="river" d="' + path(m.rivers) + '"/>' +
        points.map(function (p) { return '<circle cx="' + x(p.at[1]).toFixed(1) + '" cy="' + y(p.at[0]).toFixed(1) + '" r="' + (p.main ? 6 : 4.5) + '"' + (p.main ? ' class="me"' : '') + '/>'; }).join('') + labels + '</svg>';
    }).catch(function () { box.hidden = true; });
  }

  /* ---------- the panel ---------- */
  var sel = null, index = null, redraws = [];
  function refText(r) { var p = String(r).split('.'); return WS.bookName(p[0], true) + ' ' + p[1] + ':' + p[2]; }
  function front() { var p = WS.dock && WS.dock.getPanel('people'); return p && p.api.isVisible ? p : null; }
  /* The name whose page is in view, for the browser's history. */
  function now() { return sel && front() ? sel : null; }
  /* Open the page of one name. */
  function show(id, still) {
    if (!still && now() !== id) WS.newSpot(null, id);
    sel = id;
    var p = WS.ensurePanel('people'); if (p) p.api.setActive();
    redraws.forEach(function (f) { f(!still); });
  }
  function fold(s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim(); }
  function loadIndex() { return index ? Promise.resolve(index) : has() ? WS.getJSON('who/index.json').then(function (d) { return (index = d); }) : Promise.reject(new Error('who')); }
  function search(q) {
    var f = fold(q);
    return loadIndex().then(function (all) {
      if (!f) return [];
      var c = code(), first = [], then = [];
      all.forEach(function (r) {
        var ns = (r[6][c] || []).concat(c === 'en' ? [] : r[6].en || []).map(fold), hit = ns.some(function (n) { return n === f; }) ? 0 : ns.some(function (n) { return n.indexOf(f) === 0; }) ? 1 : ns.some(function (n) { return f.length > 1 && n.indexOf(f) > 0; }) ? 2 : -1;
        if (hit === 0) first.push(r); else if (hit > 0) then.push([hit, r]);
      });
      return first.concat(then.sort(function (a, b) { return a[0] - b[0]; }).map(function (x) { return x[1]; }));
    });
  }
  function resultHTML(r) {
    return '<li><button type="button" class="pp-row" data-who="' + esc(r[0]) + '"><b>' + nameHTML(r[6]) + '</b><span class="small">' + esc(factText(r[1], r[3], r[4]) + sep() + refText(r[5])) + '</span></button></li>';
  }

  function panel(el) {
    el.classList.add('pp');
    var turn = 0, q = '';
    function shell(body) {
      el.innerHTML = '<h2 tabindex="-1">' + esc(L('title')) + '</h2><form class="pp-find" role="search"><label for="ppFind">' + esc(L('find')) + '</label>' +
        '<input id="ppFind" type="search" autocomplete="off" spellcheck="false" value="' + esc(q) + '"></form><div class="pp-out" role="status"></div><div class="pp-body">' + body + '</div>';
    }
    function results(all) {
      var out = el.querySelector('.pp-out'), mine = ++turn; if (!out) return;
      el.querySelector('.pp-body').hidden = !!q.trim();
      if (!q.trim()) { out.innerHTML = ''; return; }
      search(q).then(function (r) {
        if (mine !== turn || !out.isConnected) return;
        var most = all ? 400 : 25;
        out.innerHTML = r.length ? '<ul class="pp-list">' + r.slice(0, most).map(resultHTML).join('') + '</ul>' + (r.length > most ? '<button type="button" class="btn" data-ppall>' + esc(L('more')) + ' (' + r.length + ')</button>' : '')
          : '<p>' + esc(L('none') + ' ' + q) + '</p>';
      }, function () { out.textContent = L('off'); });
    }
    function chapter() {
      var b = state.book, ch = state.ch;
      return book(b).then(function (d) {
        var all = rows(d, ch, 0).sort(function (x, y) { return y.here - x.here; });
        var by = [['people', function (r) { return r.kind === 'man' || r.kind === 'woman' || r.kind === 'group'; }], ['places', function (r) { return r.kind === 'place'; }], ['things', function (r) { return ['man', 'woman', 'group', 'place'].indexOf(r.kind) < 0; }]];
        shell('<h3>' + esc(L('here') + ': ' + WS.bookName() + ' ' + ch) + '</h3>' + (all.length ? by.map(function (g) {
          var mine = all.filter(g[1]);
          return mine.length ? '<h4>' + esc(L(g[0])) + ' <span class="small">' + mine.length + '</span></h4>' + chips(mine) + (g[0] === 'places' ? '<div class="pp-mapbox"></div>' : '') : '';
        }).join('') : '<p>' + esc(L('nobody')) + '</p>') + '<p class="small">' + esc(L('src')) + '</p>');
        var box = el.querySelector('.pp-mapbox'); if (box) mapInto(box, all.filter(function (r) { return r.kind === 'place'; }));
        if (q) results();
      });
    }
    function page(id) {
      return WS.getJSON('who/e/' + id.slice(0, 3) + '.json').then(function (shard) {
        var e = shard[id]; if (!e) throw new Error(id);
        var names = e.f[0][1], main = nm(names), firstBook = WS.manifest.order.filter(function (b) { return e.refs[b]; })[0], ch0 = Object.keys(e.refs[firstBook])[0], r0 = refText(firstBook + '.' + ch0 + '.' + e.refs[firstBook][ch0][0]);
        var also = [], seen = {}; seen[main.t] = 1;
        e.f.forEach(function (f) { var n = nm(f[1]); if (!seen[n.t]) { seen[n.t] = 1; also.push(f[1]); } });
        var facts = factText(e.k, e.role, e.time), tribe = e.tribe && TRIBE[e.tribe];
        var body = '<button type="button" class="btn pp-back" data-ppback>‹ ' + esc(L('back')) + '</button>' +
          '<h3 class="pp-name" tabindex="-1">' + nameHTML(names) + '</h3><p>' + esc(facts) + (tribe ? esc(sep()) + '<button type="button" class="pp-in" data-who="' + tribe + '">' + esc(L('tribe').replace('{t}', '\u0001')).replace('\u0001', esc(tribeName(e.tribe))) + '</button>' : '') + '</p>' +
          '<p>' + esc((e.n === 1 ? L('count1') : L('count')).replace('{n}', e.n).replace('{r}', r0)) + (e.people ? ' ' + esc(L('folk')) : '') + '</p>';
        if (also.length) body += '<p><b>' + esc(L('also')) + '</b> ' + also.map(nameHTML).join(', ') + '</p>';
        var words = e.f.map(function (f, i) { return [f[0], e.o[i]]; }).filter(function (w) { return w[1]; }).slice(0, 6);
        if (words.length) body += '<p class="pp-orig"><b>' + esc(L('orig')) + '</b> ' + words.map(function (w) {
          var g = w[0][0] === 'G' && WS.lex[w[0].slice(0, 5)], t = '<span lang="' + (w[0][0] === 'G' ? 'grc' : 'hbo') + '">' + esc(w[1]) + '</span>';
          return g ? '<button type="button" class="pp-in" data-study="' + w[0].slice(0, 5) + '">' + t + '</button>' : t;
        }).join(' ') + '</p>';
        if (e.fam) body += '<h4>' + esc(L('family')) + '</h4><dl class="pp-fam">' + ['parents', 'partners', 'siblings', 'children'].filter(function (k) { return e.fam[k]; }).map(function (k) {
          return '<dt>' + esc(L(k)) + '</dt><dd>' + chips(e.fam[k].map(function (x) { return { id: x[0], names: x[1], kind: 'man' }; })) + '</dd>'; }).join('') + '</dl>';
        if (e.at) body += '<h4>' + esc(L('map')) + '</h4><div class="pp-mapbox"></div>' + (e.near ? '<p class="small">' + esc(L('near')) + '</p>' : '');
        body += '<h4>' + esc(L('verses')) + '</h4>' + WS.manifest.order.filter(function (b) { return e.refs[b]; }).map(function (b, n, all) {
          var list = [], chs = e.refs[b]; Object.keys(chs).forEach(function (c) { chs[c].forEach(function (v) { list.push(c + ':' + v); }); });
          return '<details class="ows-more pp-bk"' + (all.length === 1 || e.n <= 12 || b === state.book ? ' open' : '') + '><summary>' + esc(WS.bookName(b)) + '<span class="ows-count">' + list.length + '</span></summary><div class="mbody pp-refs">' + list.map(function (r) {
            return '<button type="button" class="pp-ref" data-goto="' + b + '.' + r.replace(':', '.') + '" aria-label="' + esc(WS.bookName(b, true) + ' ' + r) + '">' + r + '</button>'; }).join('') + '</div></details>';
        }).join('');
        shell(body + '<p><button type="button" class="btn" data-pplink>' + esc(L('link')) + '</button></p><p class="small">' + esc(L('src')) + '</p>');
        var box = el.querySelector('.pp-mapbox');
        if (box) mapInto(box, [{ names: names, at: e.at, main: true }].concat(landmarks(e.at, id)));
        if (q) results();
      });
    }
    function draw(focus) {
      if (!el.offsetParent) { el.dataset.stale = '1'; return; }   /* behind another tab: drawn when it comes forward */
      delete el.dataset.stale;
      var id = sel, key = [id, state.book, state.ch, state.lang].join('|');
      if (id && focus) q = '';
      (id ? page(id) : chapter()).then(function () {
        if (key !== [sel, state.book, state.ch, state.lang].join('|')) return;
        if (focus) { var h = el.querySelector(id ? '.pp-name' : 'h2'); el.scrollTop = 0; if (h) h.focus({ preventScroll: true }); }
      }).catch(function () { shell('<p>' + esc(L('off')) + '</p>'); });
    }
    redraws.push(draw);
    var seenBy = window.IntersectionObserver && new IntersectionObserver(function (x) { if (x.some(function (i) { return i.isIntersecting; }) && el.dataset.stale) draw(true); });
    if (seenBy) seenBy.observe(el);
    el.addEventListener('submit', function (ev) { ev.preventDefault(); var b = el.querySelector('.pp-out [data-who]'); if (b) b.click(); });
    el.addEventListener('input', function (ev) { if (ev.target.id === 'ppFind') { q = ev.target.value; results(); } });
    el.addEventListener('click', function (ev) {
      var b = ev.target.closest('button'); if (!b) return;
      if (b.dataset.who) { q = ''; show(b.dataset.who); }
      else if (b.dataset.ppback !== undefined) { sel = null; draw(true); }
      else if (b.dataset.ppall !== undefined) results(true);
      else if (b.dataset.goto) {
        var p = b.dataset.goto.split('.');
        if (p[0] === state.book && +p[1] === state.ch) WS.newSpot([p[0], +p[1], +p[2]]);   /* another chapter is a step of its own */
        WS.go(p[0], +p[1], +p[2]); WS.focusBible();
      }
      else if (b.dataset.study) { WS.command(b.dataset.study); var w = WS.ensurePanel('word'); if (w) w.api.setActive(); }
      else if (b.dataset.pplink !== undefined) copyLink();
    });
    return {
      render: function () { if (!sel || !el.querySelector('.pp-name') || el.dataset.lang !== state.lang) draw(); el.dataset.lang = state.lang; },
      dispose: function () { redraws.splice(redraws.indexOf(draw), 1); if (seenBy) seenBy.disconnect(); }
    };
  }
  /* A few places every reader knows, so that one dot on the map says where it is. Coordinates from the same file (TIPNR). */
  var LAND = [['H3389', 'Jerusalem|Jerusalén|Jérusalem|耶路撒冷|エルサレム', [31.777, 35.235]], ['G2584', 'Capernaum|Capernaúm|Capernaüm|迦百农|カペナウム', [32.881, 35.575]],
    ['H8111', 'Samaria|Samaria|Samarie|撒玛利亚|サマリア', [32.276, 35.19]], ['G4516', 'Rome|Roma|Rome|罗马|ローマ', [41.892, 12.485]], ['H0894', 'Babylon|Babilonia|Babylone|巴比伦|バビロン', [32.543, 44.421]]]
    .map(function (p) { var o = {}; p[1].split('|').forEach(function (n, i) { o[['en', 'es', 'fr', 'zh', 'ja'][i]] = n; }); return [p[0], o, p[2]]; });
  function landmarks(at, id) {
    var far = function (p) { return Math.hypot(p[2][0] - at[0], (p[2][1] - at[1]) * 0.85); };
    var near = LAND.filter(function (p) { return p[0] !== id && far(p) > 0.05; }).sort(function (a, b) { return far(a) - far(b); });
    return near.slice(0, far(near[0]) < 2 ? 2 : 1).map(function (p) { return { id: p[0], names: p[1], at: p[2] }; });
  }
  var TRIBE_NAME = { es: { Judah: 'Judá', Levi: 'Leví', Benjamin: 'Benjamín', Asher: 'Aser', Simeon: 'Simeón', Manasseh: 'Manasés', Reuben: 'Rubén', Ephraim: 'Efraín', Issachar: 'Isacar', Naphtali: 'Neftalí', Zebulun: 'Zabulón' },
    fr: { Judah: 'Juda', Levi: 'Lévi', Asher: 'Aser', Simeon: 'Siméon', Manasseh: 'Manassé', Reuben: 'Ruben', Ephraim: 'Éphraïm', Naphtali: 'Nephthali', Zebulun: 'Zabulon' },
    zh: { Judah: '犹大', Levi: '利未', Benjamin: '便雅悯', Asher: '亚设', Simeon: '西缅', Manasseh: '玛拿西', Gad: '迦得', Reuben: '吕便', Ephraim: '以法莲', Issachar: '以萨迦', Naphtali: '拿弗他利', Zebulun: '西布伦', Dan: '但' },
    ja: { Judah: 'ユダ', Levi: 'レビ', Benjamin: 'ベニヤミン', Asher: 'アシェル', Simeon: 'シメオン', Manasseh: 'マナセ', Gad: 'ガド', Reuben: 'ルベン', Ephraim: 'エフライム', Issachar: 'イッサカル', Naphtali: 'ナフタリ', Zebulun: 'ゼブルン', Dan: 'ダン' } };
  function tribeName(t) { return (TRIBE_NAME[code()] || {})[t] || t; }
  function copyLink() {
    var url = location.origin + location.pathname + '?who=' + sel + '&lang=' + WS.siteLang(), ask = function () { window.prompt(L('link'), url); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(function () { WS.say(L('linked')); }, ask); else ask();
  }
  /* The id of the person, place or people a typed name names: its own name before another name for it, then the one named most often; or null. */
  function exact(q) {
    var f = fold(q);
    return search(q).then(function (all) {
      var hits = all.filter(function (x) { return ['man', 'woman', 'place', 'group'].indexOf(x[1]) >= 0 && Object.keys(x[6]).some(function (l) { return x[6][l].some(function (n) { return fold(n) === f; }); }); });
      var own = hits.filter(function (x) { return Object.keys(x[6]).some(function (l) { return fold(x[6][l][0]) === f; }); });   /* Rahab is the woman before she is another name for Egypt */
      return (own[0] || hits[0] || [null])[0];
    });
  }
  WS.who = { exact: exact, book: book, rows: rows, named: named, chips: chips, mapInto: mapInto, show: show, nm: nm, search: search, has: has,
    about: function (names) { return L('about').replace('{n}', nm(names).t); },
    /* from the bar: the page the reader left, or, when it is already in view, the list of this chapter's names */
    now: now,
    back: function (id) { if (id) show(id, true); else if (sel) { sel = null; redraws.forEach(function (f) { f(false); }); } },
    home: function () { if (front()) sel = null; var p = WS.ensurePanel('people'); if (p) p.api.setActive(); redraws.forEach(function (f) { f(true); }); } };
  /* ?who=H1732 opens that page once the workspace stands */
  WS.ready.push(function () {
    var m = /[?&]who=([GH]\d{4}[A-Za-z]?)(?:&|$)/.exec(location.search);
    if (m && has()) show(m[1], true);   /* the reader has just arrived: the keyboard starts at the top of the page, as on any page */
  });
  WS.panel({ id: 'people', component: 'people', title: P.title, group: 'study', build: panel });
})();
