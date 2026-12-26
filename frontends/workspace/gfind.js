/* Find by grammar, New Testament, in plain words: who acts (or is acted on), what is done, said as a statement or a command, when.
 * The reader types words of their own Bible; the panel names the Greek words behind them, says in sentences what it looks for, explains each
 * grammar term it used, and, when nothing is found, which condition to drop. The Greek search (gsearch.js) stays for those who know the forms.
 * Data: data/gram/ (scripts/workspace_gram.py): MACULA Greek (CC BY 4.0) for who does what, the workspace's own forms and word links. */
(function () {
  'use strict';
  var WS = window.WS, state = WS.state, esc = WS.esc;
  var F = {
    title: { en: 'Find by grammar', ja: '文法で探す' },
    lead: { en: 'Fill in what you know and leave the rest. Words are the words of your Bible. New Testament.', ja: '分かるところだけ入れてください。言葉は、ふだんの聖書の言葉で大丈夫です。新約聖書だけを探します。' },
    who: { en: 'Who or what', ja: '誰が・何が' }, role: { en: 'What is their part?', ja: 'その人・物の立場' }, verb: { en: 'Does what', ja: '何をする' },
    how: { en: 'Said as', ja: '言い方' }, when: { en: 'When', ja: 'いつ' }, side: { en: 'The verb', ja: '動作の向き' }, where: { en: 'Where', ja: '探す範囲' },
    any: { en: 'anything', ja: '指定しない' }, go: { en: 'Find', ja: '探す' }, clear: { en: 'Clear', ja: '消す' },
    book: { en: 'This book', ja: 'この書' }, nt: { en: 'New Testament', ja: '新約全体' }, tryThis: { en: 'Try one', ja: '例' },
    looks: { en: 'What this looks for', ja: 'いま探しているもの' }, greek: { en: '“{w}” in Greek', ja: '「{w}」のギリシア語' }, pick: { en: 'Press a word to leave it out.', ja: '押すと、その語を外します。' },
    found: { en: '{n} verses', ja: '{n}節' }, found1: { en: '1 verse', ja: '1節' }, busy: { en: 'Searching…', ja: '探しています…' }, more: { en: 'Show more', ja: 'もっと見る' },
    none: { en: 'No verse has all of this.', ja: 'すべてに合う節はありません。' }, drop: { en: 'Without “{c}”: {n}', ja: '「{c}」を外すと：{n}' },
    unknown: { en: 'The New Testament of this Bible has no single word “{w}”. Try another form or a Greek word.', ja: 'この聖書の新約に「{w}」という語は見つかりません。別の形か、ギリシア語で試してください。' },
    empty: { en: 'Fill in at least one line.', ja: '一つ以上入れてください。' }, off: { en: 'This build has no data for this search.', ja: 'このサイトには、この検索のデータがまだありません。' },
    src: { en: 'Who does what: MACULA Greek (CC BY 4.0), which also follows “he” to the person meant. That is one reading of each sentence. Forms: STEPBible TAGNT (CC BY 4.0).',
      ja: '誰が何をするか：MACULA Greek（CC BY 4.0）。「彼」が指す人までたどっています。文の読み方の一つです。語の形：STEPBible TAGNT（CC BY 4.0）。' }
  };
  /* [value, what the reader chooses, the line that says what is looked for, the grammar terms behind it] */
  var ROLE = [['s', { en: 'does it', ja: 'する側' }, { en: '{w} is the one who acts', ja: '{w}が、する側' }, { en: 'The subject: the one who acts.', ja: '主語：動作をする側。' }],
    ['o', { en: 'has it done to them', ja: 'される側' }, { en: 'something is done to {w}', ja: '{w}が、される側' }, { en: 'The object, or the subject of a passive verb.', ja: '目的語、または受動態の主語。' }],
    ['t', { en: 'is given it or told it', ja: '与えられる・告げられる側' }, { en: 'something is given or said to {w}', ja: '{w}に、与えるか告げる' }, { en: 'The indirect object: the one it is done to or for.', ja: '間接目的語：動作が向けられる相手。' }]];
  var HOW = [['indicative', { en: 'a statement or a question', ja: '述べる・問う' }], ['imperative', { en: 'a command or a request', ja: '命令・願い' }], ['subjunctive', { en: 'something that may happen', ja: '起こりうること' }],
    ['optative', { en: 'a wish, or a “might”', ja: '願い、または「〜だろうか」' }], ['participle', { en: 'a describing form (“doing”)', ja: '様子を表す形（〜している）' }], ['infinitive', { en: 'the form “to do”', ja: '「〜すること」の形' }]];
  var WHEN = [['present', { en: 'going on', ja: '続いている' }], ['aorist', { en: 'seen as one whole, mostly past', ja: 'ひとまとまり、多くは過去' }], ['imperfect', { en: 'going on in the past', ja: '過去に続いていた' }],
    ['perfect', { en: 'done, and the result remains', ja: '終わって、結果が残っている' }], ['future', { en: 'still to come', ja: 'これから' }]];
  var SIDE = [['active', { en: 'the subject does it', ja: '主語がする' }], ['passive', { en: 'it is done to the subject', ja: '主語がされる' }]];
  var SAMPLE = [{ l: { en: 'God loves', ja: '神が愛する' }, w: 'G2316', v: ['G0025', 'G5368'], q: { en: ['God', 'love'], ja: ['神', '愛する'], es: ['Dios', 'ama'], fr: ['Dieu', 'aime'], zh: ['上帝', '爱'] }, role: 's' },
    { l: { en: 'What God has done, and it remains', ja: '神がして、今も残っていること' }, w: 'G2316', q: { en: ['God', ''], ja: ['神', ''], es: ['Dios', ''], fr: ['Dieu', ''], zh: ['上帝', ''] }, role: 's', when: 'perfect' },
    { l: { en: 'Commands in this book', ja: 'この書の命令' }, how: 'imperative', where: 'book' },
    { l: { en: 'What is given or said to Peter', ja: 'ペテロに告げられたこと' }, w: 'G4074G', q: { en: ['Peter', ''], ja: ['ペテロ', ''], es: ['Pedro', ''], fr: ['Pierre', ''], zh: ['彼得', ''] }, role: 't' }];
  function L(k) { return WS.pick(F[k]); }
  function colon() { return state.lang === 'en' ? ': ' : WS.colon(); }
  function stop() { return code() === 'ja' || code() === 'zh' ? '。' : '. '; }
  function code() { return WS.enLike() ? state.lang : 'ja'; }
  function has() { return !!(WS.manifest && WS.manifest.gram); }
  function fold(s) { return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').normalize('NFC').trim(); }
  function plainGreek(s) { return fold(s).replace(/ς/g, 'σ'); }
  function verbal(s) { var f = (WS.lex[s] || {}).f || [], m = f[0] && (WS.morph[f[0]] || {}); return !!m && m.pos === 'verb'; }

  /* ---------- from the reader's word to Greek words ---------- */
  var known = {}, names = null;
  function nameList() { return names ? Promise.resolve(names) : WS.getJSON('gram/names.json').then(function (d) { return (names = d); }, function () { return (names = {}); }); }
  /* the ends a verb takes, so that "loves" finds "loved"; each language has its own */
  var ENDS = { en: /(ed|es|s|e|ing)$/, es: /(ar|er|ir|es|s|e|r)$/, fr: /(ent|er|ir|re|es|s|e|r)$/ };
  function wordList() { var c = code(); return known[c] ? Promise.resolve(known[c]) : WS.getJSON('gram/words.' + c + '.json').then(function (d) { return (known[c] = d); }, function () { return (known[c] = {}); }); }
  /* The Greek words behind one typed word, most used first; wants verbs only for the second line. A Greek word or a number is taken as it is. */
  function greekOf(q, verb) {
    q = String(q || '').trim(); var f = fold(q);
    if (!f) return Promise.resolve(null);
    var num = /^[Gg]?0*(\d{1,4})([A-Za-z]?)$/.exec(q), fits = function (s) { return !!WS.lex[s] && verbal(s) === !!verb; };
    if (num) { var want = 'G' + ('0000' + num[1]).slice(-4); return Promise.resolve(Object.keys(WS.lex).filter(function (s) { return s.indexOf(want + num[2].toUpperCase()) === 0; })); }
    if (/[Ͱ-Ͽἀ-῿]/.test(q)) return Promise.resolve(Object.keys(WS.lex).filter(function (s) { return WS.lex[s].l.split(/[,\s]+/).some(function (x) { return plainGreek(x) === plainGreek(q); }); }));
    return wordList().then(function (d) {
      var n = {}, cjk = /[぀-鿿]/.test(f), stem = verb && !cjk && ENDS[code()] ? f.replace(ENDS[code()], '') : f;
      Object.keys(d).forEach(function (w) {
        var near = w === f ? 1 : cjk ? (f.length > 1 || w.length < 5) && w.indexOf(f) === 0 ? 0.5 : 0 : verb && stem.length > 2 && w.indexOf(stem) === 0 && w.length - stem.length <= 4 ? 0.5 : 0;
        if (near) d[w].forEach(function (x) { if (fits(x[0])) n[x[0]] = (n[x[0]] || 0) + x[1] * near; });
      });
      var all = Object.keys(n).sort(function (a, b) { return n[b] - n[a]; }), top = n[all[0]] || 0;
      /* "to be" stands behind many words by accident ("was called"): only a word that mostly means it brings it */
      return all.filter(function (s) { return (s.indexOf('G1510') || s === all[0]) && n[s] >= Math.max(top * (verb ? 0.06 : 0.15), Math.min(2, top)); }).filter(function (s, i, l) { var p = (WS.morph[((WS.lex[s] || {}).f || [])[0]] || {}).pos; return verb || p === 'noun' || p === 'adjective' || (l.length === 1); }).slice(0, 8);
    }).then(function (all) {   /* a person has the other names the Greek uses too: Peter is Simon and Cephas */
      return verb ? all : nameList().then(function (d) { all.slice().forEach(function (s) { (d[s] || []).forEach(function (o) { if (WS.lex[o] && all.indexOf(o) < 0) all.push(o); }); }); return all; });
    });
  }

  /* ---------- the search ---------- */
  function first(v) { return String(v || '').replace(/\d.*$/, ''); }
  function matches(q, skip) {
    return function (g, r) {
      var m = WS.morph[g.m[r[2]]] || {}, s = g.s[r[1]];
      if (skip !== 'who' && q.gw && !(r[{ s: 3, o: 4, t: 5 }[q.role]] || []).some(function (p) { return q.gw.indexOf(g.s[p[0]]) >= 0; })) return false;
      if (skip !== 'verb' && q.gv && q.gv.indexOf(s) < 0) return false;
      if (skip !== 'how' && q.how && m.mood !== q.how) return false;
      if (skip !== 'when' && q.when && m.tense !== q.when) return false;
      if (skip !== 'side' && q.side && (q.side === 'passive' ? !/passive/.test(m.voice || '') || /deponent/.test(m.voice || '') : /passive/.test(m.voice || '') && !/deponent/.test(m.voice || ''))) return false;
      return true;
    };
  }
  function run(q) {
    var books = q.where === 'book' && WS.covers('grc') ? [state.book] : WS.manifest.order.filter(function (b) { return WS.covers('grc', b); });
    return Promise.all(books.map(function (b) { return WS.getJSON('gram/' + b + '.json'); })).then(function (all) {
      var hits = [], count = {}, conds = [['who', q.gw], ['verb', q.gv], ['how', q.how], ['when', q.when], ['side', q.side]].filter(function (c) { return c[1]; });
      function each(test, fn) { all.forEach(function (g, n) { Object.keys(g.v).forEach(function (c) { Object.keys(g.v[c]).forEach(function (v) { var rs = g.v[c][v].filter(function (r) { return test(g, r); }); if (rs.length) fn(books[n], +c, +v, rs, g); }); }); }); }
      each(matches(q), function (b, c, v, rs, g) { hits.push({ b: b, c: c, v: v, rows: rs.map(function (r) { return { i: r[0], m: g.m[r[2]], s: g.s[r[1]], who: q.gw ? r[{ s: 3, o: 4, t: 5 }[q.role]].filter(function (p) { return p[1] && q.gw.indexOf(g.s[p[0]]) >= 0; }).map(function (p) { return p[1]; }) : [] }; }) }); });
      if (!hits.length && conds.length > 1) conds.forEach(function (c) { var n = 0; each(matches(q, c[0]), function () { n++; }); count[c[0]] = n; });
      return { hits: hits, drop: count };
    });
  }

  function panel(el) {
    el.classList.add('gf');
    var q = { who: '', role: 's', verb: '', how: '', when: '', side: '', where: 'nt' }, res = null, shown = 0, turn = 0, note = '', offW = {}, offV = {}, allW = null, allV = null;
    function lineOf(list, v) { return list.filter(function (x) { return x[0] === v; })[0]; }
    /* What is looked for, one line a condition, with the grammar term and its plain meaning. */
    function lines() {
      var out = [], r = lineOf(ROLE, q.role), term = function (v) { var t = WS.grammarTerm && WS.grammarTerm(v); return WS.gram([v]) + (t ? colon() + t : ''); };
      if (q.who) out.push(['who', WS.pick(r[2]).replace('{w}', q.who), WS.pick(r[3])]);
      if (q.verb) out.push(['verb', WS.pick(F.verb) + colon() + q.verb, '']);
      if (q.how) out.push(['how', L('how') + colon() + WS.pick(lineOf(HOW, q.how)[1]), term(q.how)]);
      if (q.when) out.push(['when', L('when') + colon() + WS.pick(lineOf(WHEN, q.when)[1]), term(q.when)]);
      if (q.side) out.push(['side', WS.pick(lineOf(SIDE, q.side)[1]), term(q.side)]);
      return out;
    }
    function chips(word, all, off, k) {
      return all && all.length ? '<div class="gf-g"><p class="small">' + esc(L('greek').replace('{w}', word) + stop()) + (all.length > 1 ? esc(L('pick')) : '') + '</p><div class="chips" role="group" aria-label="' + esc(L('greek').replace('{w}', word)) + '">' + all.map(function (s) {
        return '<button type="button" data-gk="' + k + '" data-s="' + s + '" aria-pressed="' + !off[s] + '"' + (all.length < 2 ? ' disabled' : '') + '><span lang="grc">' + esc(WS.lex[s].l.split(',')[0]) + '</span> <span class="small" lang="en">' + esc(WS.lex[s].g + (all.filter(function (o) { return WS.lex[o].l === WS.lex[s].l; }).length > 1 ? ' ' + s : '')) + '</span></button>'; }).join('') + '</div></div>' : '';
    }
    function select(k, list) { return '<label><span>' + esc(L(k)) + '</span><select class="ows-select" data-q="' + k + '">' + (k === 'role' || k === 'where' ? '' : '<option value="">' + esc(L('any')) + '</option>') + list.map(function (x) { return '<option value="' + x[0] + '"' + (x[0] === q[k] ? ' selected' : '') + '>' + esc(WS.pick(x[1])) + '</option>'; }).join('') + '</select></label>'; }
    function input(k) { return '<label><span>' + esc(L(k)) + '</span><input data-q="' + k + '" autocomplete="off" autocapitalize="none" spellcheck="false" value="' + esc(q[k]) + '"></label>'; }
    function draw(focus) {
      if (!has()) { el.innerHTML = '<h2>' + esc(L('title')) + '</h2><p>' + esc(L('off')) + '</p>'; return; }
      var ls = lines();
      el.innerHTML = '<h2 tabindex="-1">' + esc(L('title')) + '</h2><p class="small">' + esc(L('lead')) + '</p><form role="search" class="gf-form">' + input('who') + select('role', ROLE) + input('verb') + select('how', HOW) + select('when', WHEN) + select('side', SIDE) +
        select('where', [['nt', F.nt], ['book', F.book]]) + '<p class="gf-b"><button type="submit" class="btn">' + esc(L('go')) + '</button><button type="button" class="btn" data-clear>' + esc(L('clear')) + '</button></p></form>' +
        '<p class="gf-try"><b>' + esc(L('tryThis')) + '</b> ' + SAMPLE.map(function (s, n) { return '<button type="button" class="btn" data-try="' + n + '">' + esc(WS.pick(s.l)) + '</button>'; }).join(' ') + '</p>' +
        '<section class="gf-out" tabindex="-1" aria-label="' + esc(L('looks')) + '">' + (note ? '<p role="status">' + esc(note) + '</p>' : '') + (res ? '<h3>' + esc(L('looks')) + '</h3><ul class="gf-l">' + ls.map(function (l) { return '<li><b>' + esc(l[1]) + '</b>' + (l[2] ? '<br><span class="small">' + esc(l[2]) + '</span>' : '') + '</li>'; }).join('') + '</ul>' +
          chips(q.who, allW, offW, 'w') + chips(q.verb, allV, offV, 'v') +
          '<p class="count" role="status"><b>' + esc(res.hits.length === 1 ? L('found1') : L('found').replace('{n}', res.hits.length)) + '</b></p>' +
          (res.hits.length ? '' : '<p>' + esc(L('none')) + '</p><ul class="gf-l">' + ls.filter(function (l) { return res.drop[l[0]] > 0; }).map(function (l) { return '<li><button type="button" class="btn" data-drop="' + l[0] + '">' + esc(L('drop').replace('{c}', l[1]).replace('{n}', res.drop[l[0]])) + '</button></li>'; }).join('') + '</ul>') +
          '<ol class="gf-r"></ol><p class="gf-more" hidden><button type="button" class="btn" data-more>' + esc(L('more')) + '</button></p>' : '') + '</section><p class="small">' + esc(L('src')) + '</p>';
      if (res) { shown = 0; page(); }
      if (focus) { var o = el.querySelector('.gf-out'); o.focus({ preventScroll: true }); o.scrollIntoView({ block: 'start' }); }
    }
    /* Twenty more verses, in the reader's own Bible with the words found marked, and the Greek form under each. */
    function page(onward) {
      var mine = turn, part = res.hits.slice(shown, shown + 20), list = el.querySelector('.gf-r'), id = WS.LT(), info = WS.manifest.texts[id];
      shown += part.length;
      part.forEach(function (h) {
        var li = document.createElement('li'); li.innerHTML = '<button type="button" class="pg-ref" data-to="' + h.b + '.' + h.c + '.' + h.v + '"><b>' + esc(WS.bookName(h.b, true) + ' ' + h.c + ':' + h.v) + '</b><span class="gf-t" lang="' + info.lang + '"></span><span class="small gf-f"></span></button>';
        list.appendChild(li);
        var at = h.b + '/' + h.c + '.json', soft = function (p) { return p.catch(function () { return null; }); };
        Promise.all([soft(WS.getJSON('t/' + id + '/' + at)), info.links ? soft(WS.getJSON(info.links.path + at)) : null, soft(WS.getJSON('t/grc/' + at))]).then(function (d) {
          if (mine !== turn || !li.isConnected) return;
          var x = d[0] && d[0].v[h.v], str = x == null ? '' : typeof x === 'string' ? x : x.map(function (p) { return p[0]; }).join(''), want = {}, on = [];
          h.rows.forEach(function (r) { want[r.i] = 1; r.who.forEach(function (i) { want[i] = 1; }); });
          ((d[1] && d[1].verses[h.v]) || []).forEach(function (l) { if (l.sp && l.g.some(function (i) { return want[i]; })) l.sp.forEach(function (p) { on.push(p); }); });
          on.sort(function (a, b) { return a[0] - b[0]; });
          var pos = 0, out = ''; on.forEach(function (p) { if (p[0] < pos) return; out += esc(str.slice(pos, p[0])) + '<mark>' + esc(str.slice(p[0], p[1])) + '</mark>'; pos = p[1]; });
          li.querySelector('.gf-t').innerHTML = out + esc(str.slice(pos));
          var gv = d[2] && d[2].verses.filter(function (y) { return y.v === h.v; })[0];
          li.querySelector('.gf-f').innerHTML = h.rows.slice(0, 3).map(function (r) {
            var w = gv && gv.w.filter(function (y) { return y.i === r.i; })[0], f = WS.morph[r.m] || {};
            return (w ? '<span lang="grc">' + esc(w.t.replace(/[,.;·]+$/, '')) + '</span> ' : '') + esc(WS.gram(['tense', 'voice', 'mood'].map(function (k) { return f[k]; }).filter(Boolean)));
          }).join('<br>');
        });
      });
      if (onward && part.length) list.children[shown - part.length].firstChild.focus();   /* before the button that was pressed goes away */
      el.querySelector('.gf-more').hidden = shown >= res.hits.length;
    }
    function read() { [].forEach.call(el.querySelectorAll('[data-q]'), function (n) { q[n.dataset.q] = n.value.trim(); }); }
    function search(keep, back) {
      var mine = ++turn; note = '';
      if (!q.who && !q.verb && !q.how && !q.when && !q.side) { res = null; note = L('empty'); return draw(); }
      var ask = keep ? Promise.resolve([allW, allV]) : Promise.all([greekOf(q.who, false), greekOf(q.verb, true)]);
      ask.then(function (g) {
        if (mine !== turn) return;
        if (!keep) { allW = g[0]; allV = g[1]; offW = {}; offV = {}; }
        var bad = q.who && !(allW && allW.length) ? q.who : q.verb && !(allV && allV.length) ? q.verb : '';
        if (bad) { res = null; note = L('unknown').replace('{w}', bad); return draw(); }
        var st = el.querySelector('.gf-out'); if (st) st.innerHTML = '<p role="status">' + esc(L('busy')) + '</p>';
        var use = function (a, off) { return a && a.filter(function (s) { return !off[s]; }); };
        return run({ gw: q.who ? use(allW, offW) : null, gv: q.verb ? use(allV, offV) : null, role: q.role, how: q.how, when: q.when, side: q.side, where: q.where }).then(function (r) { if (mine === turn) { res = r; draw(!keep); var b = back && el.querySelector(back); if (b) b.focus({ preventScroll: true }); } });
      }).catch(function () { note = L('off'); res = null; draw(); });
    }
    el.addEventListener('submit', function (ev) { ev.preventDefault(); read(); search(); });
    el.addEventListener('click', function (ev) {
      var b = ev.target.closest('button'); if (!b) return;
      if (b.dataset.to) { ev.stopPropagation(); var p = b.dataset.to.split('.'); WS.go(p[0], +p[1], +p[2]); if (WS.phone()) WS.showBible(); }
      else if (b.dataset.more !== undefined) page(true);
      else if (b.dataset.gk) { ev.stopPropagation(); var off = b.dataset.gk === 'w' ? offW : offV, all = b.dataset.gk === 'w' ? allW : allV, s = b.dataset.s; off[s] = !off[s]; if (all.every(function (x) { return off[x]; })) off[s] = false; search(true, '[data-gk="' + b.dataset.gk + '"][data-s="' + s + '"]'); }
      else if (b.dataset.drop) { q[b.dataset.drop] = ''; search(); }
      else if (b.dataset.clear !== undefined) { q = { who: '', role: 's', verb: '', how: '', when: '', side: '', where: 'nt' }; res = null; note = ''; turn++; draw(); el.querySelector('[data-q]').focus(); }
      else if (b.dataset.try) { var t = SAMPLE[+b.dataset.try], w = t.q ? t.q[code()] || t.q.en : ['', '']; q = { who: w[0], role: t.role || 's', verb: w[1], how: t.how || '', when: t.when || '', side: '', where: t.where || 'nt' }; search(); }
    });
    var lang = '';
    return { render: function () { if (lang !== state.lang || !el.firstChild) { lang = state.lang; res = null; note = ''; draw(); } } };
  }
  WS.panel({ id: 'gfind', component: 'gfind', title: F.title, group: 'study', build: panel });
})();
