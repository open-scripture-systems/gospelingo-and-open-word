/* More ways to practice what a lesson taught, for the learning app (index.html). scripts/learn_pack.py puts this
   file into the page, so it works offline with it and asks nothing of any server.

     #practice            the lessons done, to choose from
     #practice/<lesson>   the three ways for one lesson
     #pairs/<lesson>      find the pairs: a word and its meaning, checked the moment both are tapped
     #memory/<lesson>     from memory: the verse with half its parts hidden, then the other half, then all of them
     #friend/<lesson>     with a friend: two people and one screen; one reads, the other answers from memory
     #say/<lesson>        say each part after the voice, and hear yourself if you like
     #story/<unit>        the verses of a unit that follow one another, read as one, then put in order
     #listen/<lesson>     hear each part before you see it; without a voice, or with the sound off, read it before you see what it means
     #next                two or three verses, each the next one of its passage, that fit what the learner knows, to choose the next one from
   It also holds the parts put in order of every lesson (sorter), the way out of a question that comes back (out), and the cover
   over a new word for a learner who asked to hear it first (ear).

   Why these: pairs is recall with an answer at once. From memory takes the help away step by step (Fiechter and Benjamin 2018,
   "Diminishing-cues retrieval practice"); hiding one half and then the other is the "Alternating" blanks of Verse Mastery
   (src/blanks.js, MIT), here with the parts of a verse in place of words, because Japanese and
   Chinese have no spaces. With a friend is speaking to a person, who is not a machine.

   Hearing before seeing is offered, not set: studies find that the written form helps some learners and disturbs others
   (Hayes-Harb and Barrios 2021, a review), so the learner decides. Choosing the next verse gives a real choice of few things
   (Patall, Cooper and Robinson 2008).

   Nothing is counted against anybody: no time, no points, no winner. The words of a verse are shown as its Bible has
   them; hiding a part never changes it. Only a verse said from memory is kept, on the review ladder of the app, under
   "memory:<lesson>", so it can be offered again another day. A sound comes only from a tap. The microphone is asked for only
   when "Record yourself" is tapped; a recording stays in this page, is never sent, and is dropped when the learner leaves. */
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
    say: ['Say it after the voice', '声のあとに言う'], sayD: ['Part by part, then all of it. Hear yourself if you like.', '少しずつ、最後に全体を。自分の声も聞けます。'],
    story: ['Straight through', '通して読む'], storyD: ['Read the verses one after another, then put them in order.', '聖句を続けて読み、そのあと正しい順に並べます。'],
    listen: ['Hear it first', 'まず聞く'], listenD: ['Hear each part before you see it. Without sound, read it before you see what it means.', '見る前に、一つずつ聞きます。音を出せないときは、意味を見る前に読みます。'],
    lHear: ['Listen. What do you hear? {n} of {all}', '聞きましょう。何と聞こえますか？ {all}のうち{n}'], lRead: ['Read it aloud. What does it mean? {n} of {all}', '声に出して読みましょう。どういう意味ですか？ {all}のうち{n}'],
    lHide: ['The words are hidden until you show them.', 'ことばは、見るまで隠れています。'], lHideM: ['The meaning is hidden until you show it.', '意味は、見るまで隠れています。'],
    lWords: ['Show the words', 'ことばを見る'], lQuiet: ['No sound now: show the words', '音を出せない：ことばを見る'], lLoud: ['Use the sound', '音を使う'], lEnd: ['You went through every part', '全部の部分を練習しました'],
    ear: ['Hear new words before I see them', '新しいことばは、見る前に聞く'], earShow: ['Show the word', 'ことばを見る'],
    pick: ['Choose the next verse', '次の聖句を選ぶ'], pickT: ['Choose your next verse', '次の聖句を選びましょう'], pickD: ['These fit what you know now. You can come back to the others.', '今分かることばに合う聖句です。ほかの聖句は、あとで学べます。'],
    pickFirst: ['Next in order', '順番どおり'], pickN: ['New words: {n}. Words in it you have met: {k}.', '新しいことば：{n}。もう出会ったことば：{k}。'],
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
    together: ['Now read the verse together', '最後に、聖句を一緒に読みましょう'], fEnd: ['You did it together', '二人でできました'], turn: ['Turn {n} of {all}', '{all}回のうち{n}回目'],
    keep: ['The marked parts are right and stay. Put the others in the empty places.', '印のついた部分は合っています。残りを空いたところに入れましょう。'], place: ['Empty place {n}', '空いたところ{n}'],
    out: ['Skip this one for now', '今はこれをとばす'],
    s0: ['Say it once, as well as you can', 'まず一度、言ってみましょう'], sPart: ['Listen, then say it: {n} of {all}', '聞いてから言いましょう：{all}のうち{n}'], sPartNo: ['Say it aloud: {n} of {all}', '声に出して言いましょう：{all}のうち{n}'],
    s9: ['Now say all of it again', 'もう一度、全体を言いましょう'], sEnd: ['You went through every part', '全部の部分を練習しました'], sFirst: ['Your first recording', '最初の録音'], sNow: ['Your last recording', '今の録音'],
    t0: ['Read it straight through', '通して読む'], t0d: ['These verses follow one another in the Bible.', 'この聖句は、聖書の中で続いています。'], t1: ['Put the verses in order', '聖句を正しい順に並べる'], toOrder: ['Put them in order', '並べてみる'],
    check: ['Check', '確かめる'], t2: ['All of it. Read it aloud.', '全体です。声に出して読みましょう。'], seeMean: ['Show the meaning', '意味を見る'], noMean: ['Hide the meaning', '意味を隠す']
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
  function passage(n) {  /* the verses of a unit that follow one another in one chapter: the longest row of them, three at least (unit 1 takes its verses from different books) */
    var best = [], row = [], last = null;
    A.DATA.reading.forEach(function (r) {
      if (r.unit !== n) return;
      var p = r.ref.split('.'), next = last && last[0] === p[0] && last[1] === p[1] && +p[2] === +last[2] + 1;
      row = next ? row.concat([r]) : [r]; last = p;
      if (row.length > best.length) best = row;
    });
    return best.length > 2 ? best : [];
  }
  function toldBy(n) { var p = passage(n); return p.length > 0 && p.every(function (r) { return P.done[r.id]; }); }  /* every verse of it has been learned */
  function storyOf(x) { return x.r && x.r.unit && toldBy(x.r.unit) && passage(x.r.unit).some(function (r) { return r.id === x.id; }) ? x.r.unit : 0; }
  function talks(x) { return x.L ? A.DATA.conversations.filter(function (c) { return c.lesson === x.L.id; }) : []; }
  function ways(x) {
    return [pairSet(x).length > 2 ? 'pairs' : '', 'listen', 'say', whole(x) ? 'memory' : '', cards(x).length > 1 ? 'friend' : ''].filter(Boolean);
  }
  function memoryDue(id) { var s = P.items['memory:' + id]; return !!s && s.due <= Date.now(); }

  /* ---------- the screen around each of them ---------- */
  var tapes = [], turnOf = 0;  /* the recordings of the screen "say": dropped when it is left */
  function drop() { turnOf++; C.hush(); tapes.forEach(function (u) { URL.revokeObjectURL(u); }); tapes = []; }
  window.addEventListener('hashchange', drop);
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
    }).join('') + (storyOf(x) ? row('#story/' + storyOf(x), T('story') + ': ' + A.unitTitle(storyOf(x)), T('storyD'), '', false) : '') + '</ul>');
  }
  function stories() { var out = []; A.DATA.reading.forEach(function (r) { if (r.unit && out.indexOf(r.unit) < 0 && toldBy(r.unit)) out.push(r.unit); }); return out; }
  function list() {
    A.onScript(null);
    var done = A.DATA.reading.concat(A.DATA.speaking).filter(function (o) { return P.done[o.id]; }).map(function (o) { return lesson(o.id); }).filter(function (x) { return ways(x).length; });
    done.sort(function (a, b) { return memoryDue(b.id) - memoryDue(a.id); });  /* a verse whose day has come stands first */
    page(['#home', A.T('home')], '<h2>' + T('list') + '</h2><p>' + T(done.length ? 'listD' : 'listNone') + '</p>' + (done.length ? '<ul class="ows-steps">' + stories().map(function (n) { return row('#story/' + n, T('story') + ': ' + A.unitTitle(n), T('storyD'), '', false); }).join('') + done.map(function (x) {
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
        '<div class="lr-card lr-verse">' + A.verseLabel(v) + '<div class="lr-memory" role="group" aria-label="' + T('verse') + '"' + A.dir() + '>' + v.pieces.map(function (p, i) {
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

  /* ---------- parts put in order, in every lesson and in the story. A wrong order does not start again: the parts that stand
     right to one another stay, each in its own place, and the others go back beside the empty places. "Show the answer" ends it. */
  function rightOnes(want, got) {  /* the longest row of parts that are in the right order: for each part of the answer, which of the learner's parts it is, or -1 */
    var n = want.length, m = got.length, d = [], i, j, out = want.map(function () { return -1; });
    for (i = n; i >= 0; i--) { d[i] = []; for (j = m; j >= 0; j--) d[i][j] = i === n || j === m ? 0 : want[i] === got[j] ? d[i + 1][j + 1] + 1 : Math.max(d[i + 1][j], d[i][j + 1]); }
    for (i = 0, j = 0; i < n && j < m;) { if (want[i] === got[j]) out[i++] = j++; else if (d[i + 1][j] >= d[i][j + 1]) i++; else j++; }
    return out;
  }
  function sorter(el, ctl, tiles, go, wide) {
    var want = tiles.map(function (t) { return t.t; }), mixed = A.shuffle(tiles), fixing = false, shown = false, dir = A.dir(), box = document.createElement('div');
    if (mixed.length > 1 && mixed.every(function (t, i) { return t.t === want[i]; })) mixed.reverse();
    if (wide) box.className = 'lp-wide';
    box.innerHTML = '<div class="ows-tiles ows-tiles-answer" id="lr-ans" role="group" aria-label="' + A.T('yourAnswer') + '"' + dir + '></div><p class="lr-pairs-say" id="lp-keep" role="status"></p><div class="lr-say" id="lp-answer"></div><div class="ows-tiles" id="lr-pool" role="group" aria-label="' + A.T('pool') + '"' + dir + '>' +
      mixed.map(function (t) { return '<button type="button" class="ows-tile" data-t="' + esc(t.t) + '">' + (typeof t.h === 'function' ? t.h() : t.h) + '</button>'; }).join('') + '</div>';
    el.appendChild(box);
    var ans = box.querySelector('#lr-ans'), pool = box.querySelector('#lr-pool');
    function gap() { var g = document.createElement('span'); g.className = 'lp-gap'; g.setAttribute('role', 'img'); return g; }
    function count() { [].forEach.call(ans.children, function (c, i) { if (c.className === 'lp-gap') c.setAttribute('aria-label', T('place', { n: i + 1 })); }); ctl.ready(pool.children.length === 0); }
    function got() { return [].slice.call(ans.querySelectorAll('.ows-tile')); }
    function text(b) { return b.getAttribute('data-t'); }
    function right() { var g = got().map(text); return g.length === want.length && g.every(function (v, i) { return v === want[i]; }); }
    box.addEventListener('click', function (e) {
      var t = e.target.closest && e.target.closest('.ows-tile'), free;
      if (!t || ctl.done() || t.classList.contains('is-kept')) return;
      if (t.parentNode === pool) { free = ans.querySelector('.lp-gap'); if (free) ans.replaceChild(t, free); else ans.appendChild(t); }
      else { if (fixing) ans.insertBefore(gap(), t); pool.appendChild(t); }
      count(); t.focus();
    });
    return {
      check: function () { return !shown && right(); },
      fix: function () {  /* true when it was wrong and the learner goes on with it */
        if (shown || right()) return false;
        var mine = got(), at = fixing ? want.map(function (w, i) { return text(mine[i]) === w ? i : -1; }) : rightOnes(want, mine.map(text));
        fixing = true; ans.textContent = '';
        at.forEach(function (j) { if (j < 0) return ans.appendChild(gap()); mine[j].classList.add('is-kept'); mine[j].setAttribute('aria-disabled', 'true'); ans.appendChild(mine[j]); });
        A.shuffle(mine.filter(function (b, j) { return at.indexOf(j) < 0; })).forEach(function (b) { pool.appendChild(b); });
        box.querySelector('#lp-keep').textContent = T('keep');
        if (!document.getElementById('lp-show')) {
          box.querySelector('#lp-answer').innerHTML = btn('lp-show', T('show'));
          on('lp-show', function () { shown = true; ctl.ready(true); document.getElementById(go).click(); box.querySelector('#lp-answer').textContent = ''; });
        }
        count(); pool.firstChild.focus({ preventScroll: true }); box.scrollIntoView({ block: 'nearest' });
        return true;
      }
    };
  }

  /* ---------- say each part after the voice ---------- */
  function say(x) {
    var v = whole(x) ? x.v : null, parts = v ? v.pieces.map(function (p) { return { x: p, en: p.meaning }; }) : items(x).map(function (it) { return { x: it.x, en: it.en }; }), k = v ? -1 : 0, tape = {};
    drop(); A.tick(true);
    function record(as) {  /* the recorder of the lessons (common.js); nothing where the browser has none */
      var mine = turnOf;
      var r = C.recorder({ onRecorded: function () {
        var u = r.querySelector('audio').src;
        if (mine !== turnOf) return URL.revokeObjectURL(u);  /* the learner has left */
        tapes.push(u); if (as) { tape[as] = u; voices(); }
      } });
      if (r) document.getElementById('lp-rec').appendChild(r);
    }
    function voices() {  /* the first time and now, one over the other; the last recording can arrive after its screen is gone */
      var box = document.getElementById('lp-voices');
      if (box) box.innerHTML = tape.first && tape.now ? ['first', 'now'].map(function (w) { var t = T(w === 'first' ? 'sFirst' : 'sNow'); return '<p class="lr-rec"><span class="lr-small">' + t + '</span><audio controls aria-label="' + t + '" src="' + esc(tape[w]) + '"></audio></p>'; }).join('') : '';
    }
    function draw() {
      var all = k < 0 || k === parts.length, p = parts[k], has = A.vc.has();
      page(up(x), all ? '<h2 class="lr-q">' + T(k < 0 ? 's0' : 's9') + '</h2><div class="lr-card lr-verse">' + A.verseLabel(v) + A.jp(v.whole, 'lg') + C.sayButtons(A.vc, v.text) + A.wholeEn(v) + '</div><div id="lp-rec"></div>'
        : '<h2 class="lr-q">' + T(has ? 'sPart' : 'sPartNo', { n: k + 1, all: parts.length }) + '</h2><div class="lr-card' + (v ? ' lr-verse' : '') + '">' + A.jp(p.x, 'xl') + (p.en ? '<p class="lr-en" ' + mean + '>' + esc(p.en) + '</p>' : '') + C.sayButtons(A.vc, p.x.text) + '</div><div id="lp-rec"></div>',
        btn('lp-go', T('next'), true), true);
      record(all ? (k < 0 ? 'first' : 'now') : '');
      on('lp-go', function () { C.hush(); A.tick(); k++; if (k < parts.length || (v && k === parts.length)) draw(); else end(); });
    }
    function end() {
      kept(); A.onScript(null);
      page(up(x), '<h2>' + T('sEnd') + '</h2>' + (v ? '<div class="lr-card lr-verse">' + A.verseLabel(v) + A.jp(v.whole, 'lg') + C.sayButtons(A.vc, v.text) + A.wholeEn(v) + '</div>' : '') + '<div id="lp-voices"></div><div class="lr-act lr-say">' + btn('lp-again', T('once')) + '</div>' + others(x, 'say'));
      voices();
      on('lp-again', function () { say(x); });
    }
    A.onScript(draw);
    draw();
  }

  /* ---------- a unit read straight through, then put in order ---------- */
  function story(n) {
    var vs = passage(n).map(function (r) { return A.VERSES[r.ref]; }), k = 0, open = false;
    if (!vs.length) return list();
    A.tick(true);
    function english(v) { return '<div class="lp-mean' + (open ? '' : ' lp-off') + '">' + A.wholeEn(v) + '</div>'; }
    function told() { return vs.map(function (v) { return '<div class="lr-card lr-verse">' + A.verseLabel(v) + A.jp(v.whole, 'lg') + C.sayButtons(A.vc, v.text) + english(v) + '</div>'; }).join(''); }
    function draw() {
      var s = null, title = '<h2 class="lr-q">' + (k === 1 ? T('t1') : k ? T('t2') : T('t0') + ': ' + A.unitTitle(n)) + '</h2>', back = ['#practice', T('list')];
      page(back, title + (k ? '' : '<p class="lr-step">' + T('t0d') + '</p>') + '<div id="lp-body">' + (k === 1 ? '' : told()) + '</div>' +
        (k < 2 ? '' : '<div class="lr-act lr-say">' + btn('lp-again', T('once')) + '<a class="ows-btn" href="#reading">' + A.T('backTo') + '</a></div>'), k < 2 ? btn('lp-go', T(k ? 'check' : 'toOrder'), true) : '', true, btn('lp-mean', T(open ? 'noMean' : 'seeMean')));
      if (k === 1) {
        document.getElementById('lp-go').disabled = true;
        s = sorter(document.getElementById('lp-body'), { done: function () { return false; }, ready: function (r) { document.getElementById('lp-go').disabled = !r; } }, vs.map(function (v) { return { t: v.text, h: '<span>' + A.jp(v.whole, 'md') + english(v) + '</span>' }; }), 'lp-go', true);
      }
      document.getElementById('lp-mean').setAttribute('aria-pressed', String(open));
      on('lp-mean', function () {
        open = !open; this.textContent = T(open ? 'noMean' : 'seeMean'); this.setAttribute('aria-pressed', String(open));
        [].forEach.call(app.querySelectorAll('.lp-mean'), function (e) { e.classList.toggle('lp-off', !open); });
      });
      on('lp-go', function () { if (s && s.fix()) return; A.tick(); k++; if (k === 2) { kept(); open = true; } draw(); });
      on('lp-again', function () { story(n); });
    }
    A.onScript(draw);
    draw();
  }

  /* ---------- hear it first: each part is heard, thought about, then seen with its meaning. A learner without a voice on the
     device, or who has the sound off now, reads each part and thinks of its meaning before it is shown: the same way, to the same end. ---------- */
  var quiet = false;  /* "No sound now", until the page is left */
  function parted(x) { return whole(x) ? x.v.pieces.map(function (p) { return { x: p, en: p.meaning }; }) : items(x).map(function (it) { return { x: it.x, en: it.en }; }); }
  function listen(x) {
    var v = whole(x) ? x.v : null, parts = parted(x), all = parts.length + (v ? 1 : 0), k = 0, open = false;
    A.tick(true);
    function draw() {
      var last = k === parts.length, p = last ? { x: v.whole } : parts[k], ears = A.vc.has() && !quiet, seen = open || !ears;
      var text = seen ? A.jp(p.x, last ? 'lg' : 'xl') : '', meaning = open ? (last ? A.wholeEn(v) : p.en ? '<p class="lr-en" ' + mean + '>' + esc(p.en) + '</p>' : '') : '';
      page(up(x), '<h2 class="lr-q">' + T(ears ? 'lHear' : 'lRead', { n: k + 1, all: all }) + '</h2><div class="lr-card' + (v ? ' lr-verse' : '') + '" id="lp-card">' + (last && open ? A.verseLabel(v) : '') + text + meaning +
        (open ? '' : '<p class="lp-cover">' + T(ears ? 'lHide' : 'lHideM') + '</p>') + (ears ? C.sayButtons(A.vc, last ? v.text : p.x.text) : '') + '</div>',
        btn('lp-go', T(open ? 'next' : ears ? 'lWords' : 'seeMean'), true), seen, A.vc.has() && !(open && ears) ? btn('lp-quiet', T(quiet ? 'lLoud' : 'lQuiet')) : '');
      on('lp-go', function () {
        A.tick();
        if (!open) { open = true; draw(); return; }
        open = false; k++; if (k < all) draw(); else end();
      });
      on('lp-quiet', function () { quiet = !quiet; draw(); });
    }
    function end() {
      kept(); A.onScript(null);
      page(up(x), '<h2>' + T('lEnd') + '</h2>' + (v ? '<div class="lr-card lr-verse">' + A.verseLabel(v) + A.jp(v.whole, 'lg') + C.sayButtons(A.vc, v.text) + A.wholeEn(v) + '</div>' : '') + '<div class="lr-act lr-say">' + btn('lp-again', T('once')) + '</div>' + others(x, 'listen'));
      on('lp-again', function () { listen(x); });
    }
    A.onScript(draw);
    draw();
  }

  /* ---------- the next verse, chosen by the learner. The verse that comes next in order stands first; beside it, one or two others
     that ask for the fewest words the learner has not met. A passage keeps its order: of each unit only its next verse is offered
     (John 1:2 says "he" of the one John 1:1 names). Hand-cut lessons (R1 to R8) build on one another, so there is no choice
     before they are done. ---------- */
  function known() {  /* the words met so far, each as it is written */
    var out = {};
    Object.keys(A.ITEMS).forEach(function (id) { var it = A.ITEMS[id]; if (it.word && (A.met(it) || (it.group && P.done[it.group]))) out[it.x.text.toLowerCase()] = 1; });
    A.DATA.reading.forEach(function (r) { if (P.done[r.id]) items(lesson(r.id)).forEach(function (it) { out[it.x.text.toLowerCase()] = 1; }); });
    return out;
  }
  function stands(text, w) {  /* the word stands in the verse as a word; one character of Chinese or Japanese alone says too little */
    if (!/[\u3040-\u30ff\u3400-\u9fff]/.test(w)) return new RegExp('(^|[^\\p{L}\\p{M}])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^\\p{L}\\p{M}])', 'u').test(text);
    return w.length > 1 && text.indexOf(w) >= 0;
  }
  function options() {
    var todo = A.DATA.reading.filter(function (r) { return !P.done[r.id]; }), have = known(), first = A.nextLesson(), all;
    if (todo.length < 2 || todo.some(function (r) { return !!r.words; })) return [];
    all = todo.map(function (r, i) {
      var x = lesson(r.id), text = x.v.text.toLowerCase(), own = {}, fresh = 0, old = 0, early = 0;
      items(x).forEach(function (it) { own[it.x.text.toLowerCase()] = 1; });
      Object.keys(own).forEach(function (w) { if (have[w]) old++; else fresh++; });
      Object.keys(have).forEach(function (w) { if (!own[w] && stands(text, w)) old++; });
      todo.forEach(function (o) { if (o.id !== r.id) items(lesson(o.id)).forEach(function (it) { var w = it.x.text.toLowerCase(); if (!have[w] && !own[w] && stands(text, w)) { own[w] = 1; early++; } }); });  /* a word that another verse teaches */
      return { r: r, x: x, at: i, fresh: fresh, old: old, cost: fresh + early };
    });
    var one = all.filter(function (o) { return first && first.href === '#lesson/' + o.r.id; })[0] || all[0];
    var seen = {}; seen[one.r.unit] = 1;
    all = all.filter(function (o) { if (o === one || seen[o.r.unit]) return false; seen[o.r.unit] = 1; return true; });
    return [one].concat(all.sort(function (a, b) { return a.cost - b.cost || b.old - a.old || a.at - b.at; }).slice(0, 2));
  }
  function next() {
    var list = options();
    A.onScript(null);
    if (list.length < 2) return location.replace('#reading');  /* nothing to choose: in place of this address, so Back does not lead here again */
    page(['#home', A.T('home')], '<h2>' + T('pickT') + '</h2><p>' + T('pickD') + '</p><ul class="ows-steps" id="lp-next">' + list.map(function (o, i) {
      return row('#lesson/' + esc(o.r.id), esc(name(o.x)), esc(B(o.r.why)) + '<br>' + T('pickN', { n: o.fresh, k: o.old }) + (i ? '' : '<br><b>' + T('pickFirst') + '</b>'), '', false);
    }).join('') + '</ul><p><a class="lr-link" href="#reading">' + A.T('backTo') + '</a></p>');
  }

  var SCREENS = { practice: choose, pairs: pairs, listen: listen, say: say, memory: memory, friend: friend };
  return {
    sorter: sorter,
    ear: function (el, go) {  /* on the card of a new word: a switch, off until the learner turns it on; then the word waits behind a cover */
      var card = el.querySelector('.lr-card'), shown = 0, box, cover;
      if (!card || !A.vc.has() || !P.setup) return;  /* no voice on this device: the card is as it was */
      box = document.createElement('div'); box.className = 'lp-ear';
      box.innerHTML = btn('lp-ear', T('ear')); card.parentNode.insertBefore(box, card.nextSibling);
      var sw = box.firstChild, rest = [].filter.call(card.children, function (c) { return !c.classList.contains('lr-say'); }), label = go.textContent;
      cover = document.createElement('p'); cover.className = 'lp-cover'; cover.textContent = T('lHide'); cover.hidden = true; card.insertBefore(cover, card.firstChild);
      function set(on) { rest.forEach(function (c) { c.classList.toggle('lp-off', on); }); cover.hidden = !on; go.textContent = on ? T('earShow') : label; }
      function paint() { sw.setAttribute('aria-pressed', String(!!P.setup.ear)); set(!!P.setup.ear); }
      sw.addEventListener('click', function () { P.setup.ear = !P.setup.ear; A.save(); paint(); });
      go.addEventListener('click', function (e) {  /* the first tap shows the word, the next one goes on; two quick taps count as one */
        if (cover.hidden && !(shown && e.isTrusted && performance.now() - shown < 450)) return;
        e.stopImmediatePropagation();
        if (cover.hidden) return;
        shown = performance.now(); set(false);
        card.setAttribute('tabindex', '-1'); card.focus({ preventScroll: true });
      });
      paint();
    },
    pick: function () { return Object.keys(P.done).length && options().length > 1 ? '<a class="ows-btn" href="#next">' + T('pick') + '</a>' : ''; },
    out: function (leave) {  /* under a question that comes back: nobody has to answer it before they may go on */
      var act = app.querySelector('.lr-go'), box = document.createElement('div');
      box.className = 'lr-say'; box.innerHTML = btn('lp-out', T('out'));
      act.parentNode.insertBefore(box, act.nextSibling);
      on('lp-out', leave);
    },
    route: function (h) {  /* true when the address is one of these screens; a lesson that is not in this course leads to the list */
      var m = /^(practice|pairs|listen|say|memory|friend|story|next)(?:\/(.+))?$/.exec(h), x = m && m[2] ? lesson(m[2]) : null;
      if (!m) return false;
      credit = A.UR || !(x && x.L) ? A.creditLine() : '';
      if (m[1] === 'next') next(); else if (m[1] === 'story') story(+m[2]); else if (x && ways(x).length) SCREENS[m[1]](x); else list();
      return true;
    },
    offer: function (id) {  /* at the end of a lesson, above its last row of buttons */
      var x = lesson(id), w = x ? ways(x) : [], acts = app.querySelectorAll('.lr-act'), last = acts[acts.length - 1], box = document.createElement('div');
      C.hush();
      var after = document.getElementById('lr-next-lesson'), other = x && x.r ? this.pick() : '';
      if (after && other) after.insertAdjacentHTML('afterend', other);
      if (!w.length || !last) return;
      box.id = 'lp-offer';
      box.innerHTML = '<h3>' + T('more') + '</h3><div class="lr-say">' + w.map(function (k) { return '<a class="ows-btn" href="#' + k + '/' + esc(id) + '">' + T(k) + '</a>'; }).join('') + (storyOf(x) ? '<a class="ows-btn" href="#story/' + storyOf(x) + '">' + T('story') + '</a>' : '') + '</div>';
      last.parentNode.insertBefore(box, last);
    },
    home: function () {  /* on the home, once a lesson is done */
      var ids = A.DATA.reading.concat(A.DATA.speaking).filter(function (o) { return P.done[o.id]; }).map(function (o) { return o.id; }), due = ids.filter(memoryDue)[0];
      return !ids.length ? '' : '<div class="lr-say">' + (due ? '<a class="ows-btn" href="#memory/' + esc(due) + '">' + T('again') + ': ' + esc(name(lesson(due))) + '</a>' : '') + '<a class="ows-btn" id="lp-home" href="#practice">' + T('list') + '</a></div>';
    }
  };
};
