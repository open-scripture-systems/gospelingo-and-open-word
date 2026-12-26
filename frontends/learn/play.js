/* Three more ways to practice what a lesson taught, for the learning app (index.html). scripts/learn_pack.py puts this
   file into the page, so it works offline with it and asks nothing of any server.

     #practice            the lessons done, to choose from
     #practice/<lesson>   the three ways for one lesson
     #pairs/<lesson>      find the pairs: a word and its meaning, checked the moment both are tapped
     #memory/<lesson>     from memory: the verse with half its parts hidden, then the other half, then all of them
     #friend/<lesson>     with a friend: two people and one screen; one reads, the other answers from memory

   Why these: pairs is recall with an answer at once. From memory takes the help away step by step (Fiechter and Benjamin 2018,
   "Diminishing-cues retrieval practice"); hiding one half and then the other is the "Alternating" blanks of Verse Mastery
   (src/blanks.js, MIT), here with the parts of a verse in place of words, because Japanese and
   Chinese have no spaces. With a friend is speaking to a person, who is not a machine.

   Nothing is counted against anybody: no time, no points, no winner. The words of a verse are shown as its Bible has
   them; hiding a part never changes it. Only a verse said from memory is kept, on the review ladder of the app, under
   "memory:<lesson>", so it can be offered again another day. A sound comes only from a tap. */
window.owsLearnPlay = function (A) {
  'use strict';
  var C = A.C, esc = C.esc, B = C.B, app = A.app, P = A.P, MAX = 5, credit = '';  /* credit: the line of the Bible text, for a screen that holds it (the phrases of a speaking lesson are not Bible text) */
  var S = {
    more: ['Practice it another way', '別の練習をする'], moreD: ['Choose a way. All of them use only what you have learned.', '練習を選びましょう。どれも学んだことだけを使います。'],
    list: ['Practice what you know', '学んだことを練習する'], listD: ['Choose a lesson you have done.', '終えたレッスンを選んでください。'],
    listNone: ['Do one lesson first. Then it waits for you here.', 'まず一つレッスンをしましょう。終えたレッスンがここに並びます。'],
    pairs: ['Find the pairs', '組み合わせ'], pairsD: ['Tap a word, then what it means.', 'ことばを押して、次にその意味を押します。'],
    memory: ['From memory', '暗唱する'], memoryD: ['The verse, with more and more of it hidden.', '聖句を少しずつ隠しながら覚えます。'],
    friend: ['With a friend', '二人で'], friendD: ['Two people, one screen. One reads, the other answers.', '二人で一つの画面を見ます。一人が読み、もう一人が答えます。'],
    back: ['Other ways to practice', 'ほかの練習'], next: ['Continue', '続ける'], once: ['Once more', 'もう一度'],
    words: ['Words', 'ことば'], meanings: ['Meanings', '意味'], pair: ['Pair', '組'], not: ['Not a pair', '違う組'],
    found: ['A pair. {n} of {all} found.', '合っています。{all}組のうち{n}組。'], tryIt: ['These two are not a pair. Try another.', 'この二つは組ではありません。ほかを試しましょう。'],
    all: ['You found all the pairs.', '全部の組が見つかりました。'], look: ['These took more than one try:', '一度で合わなかったもの：'],
    onceMissed: ['Once more with these', 'これらをもう一度'],
    h0: ['Read the whole verse aloud', '聖句全体を声に出して読む'], h0d: ['Then half of it will be hidden.', '次に、半分が隠れます。'],
    h1: ['Half is hidden. Say the whole verse.', '半分を隠しました。全体を言ってみましょう。'], h2: ['Now the other half. Say the whole verse.', '今度は残りの半分です。全体を言ってみましょう。'],
    h3: ['Now say it from memory', '見ないで言ってみましょう'], peek: ['Tap a hidden part to look at it.', '隠れたところを押すと見えます。'],
    hide: ['Hide half', '半分を隠す'], other: ['Hide the other half', '残りの半分を隠す'], hideAll: ['Hide all of it', '全部を隠す'], less: ['Show more again', '一つ前に戻る'], said: ['I said it', '言えました'],
    hidden: ['Hidden part {n}. Show it.', '隠れた部分{n}。見る。'], verse: ['The verse', '聖句'],
    hEnd: ['You said the whole verse', '聖句全体を言えました'], hEndD: ['Say it again on another day. That is what makes it stay.', '別の日にもう一度言いましょう。日をおくと、長く覚えていられます。'],
    again: ['Ready to say again', 'もう一度言う時期'], bySelf: ['Said from memory', '暗唱しました'],
    f0: ['Sit together. One of you is person 1, the other is person 2. Say everything aloud. Nobody keeps score.', '並んで座り、一人が「1人目」、もう一人が「2人目」になります。すべて声に出して言います。点数はありません。'],
    f0a: ['No friend here now? Read both parts yourself.', '今は一人ですか？ 両方の役を自分で読みましょう。'],
    start: ['Start', '始める'], p1: ['Person 1', '1人目'], p2: ['Person 2', '2人目'],
    readIt: ['Read this aloud.', '声に出して読んでください。'], sayIt: ['Say this in {N}.', '{N}で言ってください。'], means: ['Say what it means.', '意味を言ってください。'], answerIt: ['Answer in {N}. Say this:', '{N}で答えてください。言うこと：'],
    show: ['Show the answer', '答えを見る'], swap: ['Now change parts', '役を交代しましょう'], swapD: ['Person 2 begins this time.', '今度は2人目から始めます。'],
    together: ['Now read the verse together', '最後に、聖句を一緒に読みましょう'], fEnd: ['You did it together', '二人でできました'], turn: ['Turn {n} of {all}', '{all}回のうち{n}回目']
  };
  var T = C.table('play', S, { N: B(A.N) });
  var mean = 'lang="' + A.ML + '" dir="auto"';

  /* ---------- what a lesson holds ---------- */
  function lesson(id) {
    var r = A.DATA.reading.filter(function (x) { return x.id === id; })[0], L = A.DATA.speaking.filter(function (x) { return x.id === id; })[0];
    return r ? { id: id, r: r, v: A.VERSES[r.ref] } : L ? { id: id, L: L } : null;
  }
  function name(x) { return x.L ? B(x.L.title) : x.r.title ? 'R' + x.r.n + ': ' + B(x.r.title) : B(x.v.reference); }
  function items(x) {  /* its words, or its phrases */
    var list = x.L ? x.L.phrases : x.r.words || x.v.words;
    return list.map(function (w) { return A.ITEMS[w.id || w]; }).filter(function (it) { return it && (x.L || it.word) && it.en; });
  }
  function wordsOf(s) { return String(s).toLowerCase().split(/[^\p{L}\p{M}]+/u).filter(function (w) { return w.length > 2 && ['the', 'and', 'los', 'las', 'del', 'que'].indexOf(w) < 0; }); }
  function alike(a, b) {  /* two that could both be right: the same word, or meanings that share a word or hold one another */
    var p = a.en.toLowerCase(), q = b.en.toLowerCase(), w = wordsOf(q);
    if (a.x.text.toLowerCase() === b.x.text.toLowerCase() || p === q || (a.x.avoid || []).indexOf(b.id) >= 0 || (b.x.avoid || []).indexOf(a.id) >= 0) return true;
    return !!a.word && !!b.word && (p.indexOf(q) >= 0 || q.indexOf(p) >= 0 || wordsOf(p).some(function (z) { return w.indexOf(z) >= 0; }));
  }
  function add(out, list) { list.forEach(function (it) { if (out.length < MAX && !out.some(function (o) { return alike(o, it); })) out.push(it); }); return out; }
  function met(x) {  /* the words or phrases of the other lessons done, the ones due first in front */
    var out = [];
    A.DATA.reading.concat(A.DATA.speaking).forEach(function (o) { var y = P.done[o.id] && o.id !== x.id && lesson(o.id); if (y && !y.L === !x.L) out = out.concat(items(y)); });
    return out.sort(function (a, b) { return ((P.items[a.id] || {}).due || 0) - ((P.items[b.id] || {}).due || 0); });
  }
  function pairSet(x, first) { return add(add(add([], first || []), A.shuffle(items(x))), met(x)); }
  function whole(x) { return !!x.r && x.v.pieces.length > 1 && (!x.r['do'] || x.r['do'].some(function (k) { return k === 'build' || k === 'aloud'; })); }  /* a lesson that puts the whole verse together */
  function cards(x) {  /* what two people ask each other: the parts of the verse, or the words where the whole verse has not come yet */
    if (x.L) return items(x).map(function (it) { return { x: it.x, en: it.en }; });
    var ps = whole(x) ? x.v.pieces.filter(function (p) { return p.meaning; }).map(function (p) { return { x: p, en: p.meaning }; }) : [];
    return ps.length > 1 ? ps : items(x).map(function (it) { return { x: it.x, en: it.en }; });
  }
  function talks(x) { return x.L ? A.DATA.conversations.filter(function (c) { return c.lesson === x.L.id; }) : []; }
  function ways(x) {
    return [pairSet(x).length > 2 ? 'pairs' : '', whole(x) ? 'memory' : '', cards(x).length > 1 ? 'friend' : ''].filter(Boolean);
  }
  function memoryDue(id) { var s = P.items['memory:' + id]; return !!s && s.due <= Date.now(); }

  /* ---------- the screen around each of them ---------- */
  function page(back, h, act, script, less) {  /* act: the button that stays in reach on a phone; less: the one that waits under it */
    app.innerHTML = '<div class="lr-bar"><a class="ows-btn" href="' + back[0] + '">' + back[1] + '</a></div>' + h + (act ? '<div class="lr-act lr-go">' + act + '</div>' : '') + (less ? '<div class="lr-say">' + less + '</div>' : '') +
      (script ? '<div class="lr-bar">' + A.scriptControl() + '</div>' : '') + credit;
    A.focusTop();
    if (window.innerWidth <= 600) app.scrollIntoView({ block: 'start' });  /* on a phone the game, not the page's title, is on the screen */
  }
  function btn(id, text, main) { return '<button type="button" class="ows-btn' + (main ? ' ows-btn-main' : '') + '" id="' + id + '">' + text + '</button>'; }
  function on(id, fn) { var b = document.getElementById(id); if (b) b.addEventListener('click', fn); }
  function hear(x) { if (A.vc.has()) A.vc.speak(x.text); }
  function kept() { A.tick(); P.days[A.dayKey(new Date())] = 1; A.save(); }
  function others(x, not) {  /* at the end: the other ways, and the way back */
    return '<div class="lr-act lr-say">' + ways(x).filter(function (w) { return w !== not; }).map(function (w) { return '<a class="ows-btn" href="#' + w + '/' + esc(x.id) + '">' + T(w) + '</a>'; }).join('') +
      '<a class="ows-btn" href="#' + (x.L ? 'speaking' : 'reading') + '">' + A.T('backTo') + '</a></div>';
  }
  function up(x) { return ['#practice/' + esc(x.id), T('back')]; }
  function row(href, title, sub, word, due) {
    return '<li><a class="ows-step' + (due ? ' is-due' : word ? ' is-done' : '') + '" href="' + href + '"><span class="ows-step-mark" aria-hidden="true"></span><span class="ows-step-text"><b>' + title + '</b><span>' + sub + '</span></span>' +
      (word ? '<span class="ows-step-word">' + word + '</span>' : '') + '</a></li>';
  }

  function choose(x) {
    A.onScript(null);
    page(['#practice', T('list')], '<h2>' + T('more') + ': ' + esc(name(x)) + '</h2><p>' + T('moreD') + '</p><ul class="ows-steps">' + ways(x).map(function (w) {
      var due = w === 'memory' && memoryDue(x.id);
      return row('#' + w + '/' + esc(x.id), T(w), T(w + 'D'), due ? T('again') : w === 'memory' && P.items['memory:' + x.id] ? T('bySelf') : '', due);
    }).join('') + '</ul>');
  }
  function list() {
    A.onScript(null);
    var done = A.DATA.reading.concat(A.DATA.speaking).filter(function (o) { return P.done[o.id]; }).map(function (o) { return lesson(o.id); }).filter(function (x) { return ways(x).length; });
    done.sort(function (a, b) { return memoryDue(b.id) - memoryDue(a.id); });  /* a verse whose day has come stands first */
    page(['#home', A.T('home')], '<h2>' + T('list') + '</h2><p>' + T(done.length ? 'listD' : 'listNone') + '</p>' + (done.length ? '<ul class="ows-steps">' + done.map(function (x) {
      var due = memoryDue(x.id);
      return row('#practice/' + esc(x.id), esc(name(x)), ways(x).map(function (w) { return T(w); }).join(', '), due ? T('again') : P.items['memory:' + x.id] ? T('bySelf') : '', due);
    }).join('') + '</ul>' : ''));
  }

  /* ---------- find the pairs ---------- */
  function pairs(x, first) {
    var set = pairSet(x, first), left = A.shuffle(set), right = A.shuffle(set), state = {}, n = 0, sel = null, missed = [];
    if (set.length < 3) return A.go('#practice/' + x.id);
    A.tick(true);
    function cell(it, side) {
      return '<button type="button" class="ows-choice" data-side="' + side + '" data-k="' + esc(it.id) + '" aria-pressed="false">' + (side === 'w' ? A.jp(it.x, 'md') : '<span ' + mean + '>' + esc(it.en) + '</span>') + '<span class="ows-choice-word"></span></button>';
    }
    function draw() {
      page(up(x), '<h2 class="lr-q">' + T('pairs') + '</h2><p class="lr-step">' + T('pairsD') + '</p><div class="lr-pairs"><div role="group" aria-label="' + T('words') + '">' + left.map(function (it) { return cell(it, 'w'); }).join('') +
        '</div><div role="group" aria-label="' + T('meanings') + '">' + right.map(function (it) { return cell(it, 'm'); }).join('') + '</div></div><p class="lr-pairs-say" id="lp-say" role="status"></p><div id="lp-end"></div>', '', true);
      sel = null;
      Object.keys(state).forEach(function (k) { mark(k); });
      [].forEach.call(app.querySelectorAll('.lr-pairs .ows-choice'), function (b) { b.addEventListener('click', function () { tap(b); }); });
      if (n === set.length) end(false);
    }
    function both(k) { return [].filter.call(app.querySelectorAll('.lr-pairs .ows-choice'), function (b) { return b.getAttribute('data-k') === k; }); }
    function mark(k) {
      both(k).forEach(function (b) { b.classList.add('is-right'); b.setAttribute('aria-pressed', 'false'); b.setAttribute('aria-disabled', 'true'); b.querySelector('.ows-choice-word').textContent = T('pair') + ' ' + state[k]; });
    }
    function tap(b) {
      if (b.getAttribute('aria-disabled')) return;
      [].forEach.call(app.querySelectorAll('.lr-pairs .is-wrong'), function (w) { w.classList.remove('is-wrong'); w.querySelector('.ows-choice-word').textContent = ''; });
      var k = b.getAttribute('data-k'), side = b.getAttribute('data-side'), say = document.getElementById('lp-say');
      say.textContent = '';
      if (side === 'w') hear(A.ITEMS[k].x);
      if (!sel || sel.getAttribute('data-side') === side) {  /* the first of two, or another one of the same side; the same one again lets it go */
        var same = sel === b;
        if (sel) sel.setAttribute('aria-pressed', 'false');
        sel = same ? null : b;
        if (sel) sel.setAttribute('aria-pressed', 'true');
        return;
      }
      var other = sel; sel = null; other.setAttribute('aria-pressed', 'false');
      if (other.getAttribute('data-k') === k) {
        state[k] = ++n; mark(k); say.textContent = T('found', { n: n, all: set.length });
        if (n === set.length) { kept(); end(true); }
      } else {
        [b, other].forEach(function (w) { w.classList.add('is-wrong'); w.querySelector('.ows-choice-word').textContent = T('not'); });
        var word = A.ITEMS[side === 'w' ? k : other.getAttribute('data-k')];
        if (missed.indexOf(word) < 0) missed.push(word);
        say.textContent = T('tryIt');
      }
    }
    function end(move) {
      var box = document.getElementById('lp-end');
      document.getElementById('lp-say').textContent = '';
      box.innerHTML = '<div class="ows-result is-right" tabindex="-1" id="lp-done"><p>' + T('all') + '</p>' + (missed.length ? '<p>' + T('look') + '</p>' : '') + '</div>' + (missed.length ? '<ul class="lr-pieces">' + missed.map(function (it) {
        return '<li class="lr-piece">' + A.jp(it.x, 'md') + '<span ' + mean + '>' + esc(it.en) + '</span></li>'; }).join('') + '</ul>' : '') +
        '<div class="lr-act lr-say">' + btn('lp-again', T(missed.length ? 'onceMissed' : 'once'), true) + '</div>' + others(x, 'pairs');
      on('lp-again', function () { pairs(x, missed); });
      if (move) { var d = document.getElementById('lp-done'); d.focus({ preventScroll: true }); box.scrollIntoView({ block: 'nearest' }); }
    }
    A.onScript(draw);
    draw();
  }

  /* ---------- from memory ---------- */
  function memory(x) {
    var v = x.v, level = 0, looked = false;
    if (!whole(x)) return A.go('#practice/' + x.id);
    A.tick(true);
    function gone(i) { return level === 3 || (level === 1 && i % 2 === 1) || (level === 2 && i % 2 === 0); }
    function draw() {
      page(up(x), '<h2 class="lr-q">' + T('h' + level) + '</h2><p class="lr-step">' + T(level ? 'peek' : 'h0d') + '</p>' +
        '<div class="lr-card lr-verse">' + A.verseLabel(v) + '<div class="lr-memory" role="group" aria-label="' + T('verse') + '"' + (A.rtl() ? ' dir="rtl"' : '') + '>' + v.pieces.map(function (p, i) {
          return gone(i) ? '<button type="button" class="ows-tile lr-hid" data-i="' + i + '" aria-label="' + T('hidden', { n: i + 1 }) + '"><span class="lr-hid-in">' + A.jp(p, 'md') + '</span></button>' : '<span class="lr-shown">' + A.jp(p, 'md') + '</span>';
        }).join('') + '</div>' + (level ? '' : C.sayButtons(A.vc, v.text)) + A.wholeEn(v) + '</div>',
        btn('lp-go', T(['hide', 'other', 'hideAll', 'said'][level]), true), true, level ? btn('lp-less', T('less')) : '');
      [].forEach.call(app.querySelectorAll('.lr-hid'), function (b) {
        b.addEventListener('click', function () {
          var i = +b.getAttribute('data-i'), open = b.classList.toggle('is-open');
          if (open) { b.removeAttribute('aria-label'); hear(v.pieces[i]); if (level === 3) looked = true; }
          else b.setAttribute('aria-label', T('hidden', { n: i + 1 }));
        });
      });
      on('lp-go', function () { A.tick(); if (level === 3) return end(); level++; looked = false; draw(); });
      on('lp-less', function () { A.tick(); level--; draw(); });
    }
    function end() {
      A.mark('memory:' + x.id, !looked);  /* the learner's own word for it; a verse that needed a look comes back sooner */
      kept(); A.onScript(null);
      page(up(x), '<h2>' + T('hEnd') + '</h2><div class="lr-card lr-verse">' + A.verseLabel(v) + A.jp(v.whole, 'lg') + C.sayButtons(A.vc, v.text) + A.wholeEn(v) + '</div><p>' + T('hEndD') + '</p><div class="lr-act lr-say">' + btn('lp-again', T('once')) + '</div>' + others(x, 'memory'));
      on('lp-again', function () { memory(x); });
    }
    A.onScript(draw);
    draw();
  }

  /* ---------- with a friend ---------- */
  function friend(x) {
    var turns = [], k = -1, open = false, talk = talks(x);
    /* a turn: who asks (1 or 2), what stands there, what the other one says from memory */
    if (talk.length) [1, 2].forEach(function (who) {
      if (who === 2) turns.push({ swap: true });
      talk.forEach(function (c) { for (var i = 0; i + 1 < c.turns.length; i += 2) { var a = A.PHRASE[c.turns[i][1]], b = A.PHRASE[c.turns[i + 1][1]]; turns.push({ who: who, a: a, b: b }); } });
    });
    else cards(x).forEach(function (c, i) { turns.push(x.L ? { who: i % 2 + 1, say: c } : { who: i % 2 + 1, read: c }); });
    if (whole(x)) turns.push({ all: true });
    if (turns.length < 2) return A.go('#practice/' + x.id);
    A.tick(true);
    var N = turns.filter(function (t) { return !t.swap && !t.all; }).length;
    function person(w, line, body) { return '<div class="lr-card lr-person"><p class="lr-who">' + T('p' + w) + '</p><p>' + line + '</p>' + body + '</div>'; }
    function words(p, h) { return A.jp(p, 'lg') + (h ? C.sayButtons(A.vc, p.text) : ''); }
    function meaning(s) { return '<p class="lr-en" ' + mean + '>' + esc(s) + '</p>'; }
    function draw() {
      if (k < 0) {
        page(up(x), '<h2 class="lr-q">' + T('friend') + ': ' + esc(name(x)) + '</h2><p>' + T('f0') + '</p><p class="lr-muted">' + T('f0a') + '</p>', btn('lp-go', T('start'), true));
        return on('lp-go', next);
      }
      var t = turns[k], h, answer = '', o = 3 - t.who, no = turns.slice(0, k + 1).filter(function (y) { return !y.swap && !y.all; }).length;
      if (t.swap) h = '<h2 class="lr-q">' + T('swap') + '</h2><p>' + T('swapD') + '</p>';
      else if (t.all) h = '<h2 class="lr-q">' + T('together') + '</h2><div class="lr-card lr-verse">' + A.verseLabel(x.v) + A.jp(x.v.whole, 'lg') + C.sayButtons(A.vc, x.v.text) + A.wholeEn(x.v) + '</div>';
      else {
        h = '<h2 class="lr-q">' + T('turn', { n: no, all: N }) + '</h2>';
        if (t.a) { h += person(t.who, T('readIt'), words(t.a, true) + meaning(t.a.meaning)); answer = words(t.b, true); h += person(o, T('answerIt'), meaning(t.b.meaning) + '<div id="lp-ans" role="status">' + (open ? answer : '') + '</div>'); }
        else if (t.say) { h += person(t.who, T('readIt'), meaning(t.say.en)); answer = words(t.say.x, true); h += person(o, T('sayIt'), '<div id="lp-ans" role="status">' + (open ? answer : '') + '</div>'); }
        else { h += person(t.who, T('readIt'), words(t.read.x, true)); answer = meaning(t.read.en); h += person(o, T('means'), '<div id="lp-ans" role="status">' + (open ? answer : '') + '</div>'); }
      }
      page(up(x), h, btn('lp-go', T(answer && !open ? 'show' : 'next'), true), true);
      on('lp-go', function () {
        if (!answer || open) return next();
        open = true;
        var box = document.getElementById('lp-ans'); box.innerHTML = answer;
        document.getElementById('lp-go').textContent = T('next');
        box.scrollIntoView({ block: 'nearest' });
      });
    }
    function next() {
      A.tick(); k++; open = false;
      if (k < turns.length) return draw();
      kept(); A.onScript(null);
      page(up(x), '<h2>' + T('fEnd') + '</h2>' + (x.r && whole(x) ? '<div class="lr-card lr-verse">' + A.verseLabel(x.v) + A.jp(x.v.whole, 'lg') + A.wholeEn(x.v) + '</div>' : '<ul class="lr-pieces">' + cards(x).map(function (c) {
        return '<li class="lr-piece">' + A.jp(c.x, 'md') + '<span ' + mean + '>' + esc(c.en) + '</span></li>'; }).join('') + '</ul>') + '<div class="lr-act lr-say">' + btn('lp-again', T('once')) + '</div>' + others(x, 'friend'));
      on('lp-again', function () { friend(x); });
    }
    A.onScript(draw);
    draw();
  }

  var SCREENS = { practice: choose, pairs: pairs, memory: memory, friend: friend };
  return {
    route: function (h) {  /* true when the address is one of these screens; a lesson that is not in this course leads to the list */
      var m = /^(practice|pairs|memory|friend)(?:\/(.+))?$/.exec(h), x = m && m[2] ? lesson(m[2]) : null;
      if (!m) return false;
      credit = A.UR || !(x && x.L) ? A.creditLine() : '';
      if (x && ways(x).length) SCREENS[m[1]](x); else list();
      return true;
    },
    offer: function (id) {  /* at the end of a lesson, above its last row of buttons */
      var x = lesson(id), w = x ? ways(x) : [], acts = app.querySelectorAll('.lr-act'), last = acts[acts.length - 1], box = document.createElement('div');
      if (!w.length || !last) return;
      box.id = 'lp-offer';
      box.innerHTML = '<h3>' + T('more') + '</h3><div class="lr-say">' + w.map(function (k) { return '<a class="ows-btn" href="#' + k + '/' + esc(id) + '">' + T(k) + '</a>'; }).join('') + '</div>';
      last.parentNode.insertBefore(box, last);
    },
    home: function () {  /* on the home, once a lesson is done */
      var ids = A.DATA.reading.concat(A.DATA.speaking).filter(function (o) { return P.done[o.id]; }).map(function (o) { return o.id; }), due = ids.filter(memoryDue)[0];
      return !ids.length ? '' : '<div class="lr-say">' + (due ? '<a class="ows-btn" href="#memory/' + esc(due) + '">' + T('again') + ': ' + esc(name(lesson(due))) + '</a>' : '') + '<a class="ows-btn" id="lp-home" href="#practice">' + T('list') + '</a></div>';
    }
  };
};
