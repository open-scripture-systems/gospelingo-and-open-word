/* Listen: the Bible of a tile read aloud by the device's own voice, verse by verse, from the reader's verse to the end of the book.
 * The verse being read is the verse in view, so every other tile follows; a tap on another verse goes on from there. Nothing is
 * recorded, downloaded or sent by this page: the voice belongs to the reader's device (frontends/learn/voice.js, shared with the
 * lessons). A text that carries readings (furigana) is read by them. Greek and Hebrew are left out: device voices speak the languages
 * of today. */
(function () {
  'use strict';
  var WS = window.WS, state = WS.state, esc = WS.esc;
  var P = {
    listen: { en: 'Listen', ja: '聞く' }, bar: { en: 'Reading aloud', ja: '読み上げ' }, pause: { en: 'Pause', ja: '一時停止' }, play: { en: 'Go on', ja: '続ける' },
    back: { en: 'Previous verse', ja: '前の節' }, next: { en: 'Next verse', ja: '次の節' }, stop: { en: 'Stop reading aloud', ja: '読み上げを終わる' },
    failed: { en: 'The voice of this device stopped. Press Listen to try again.', ja: '端末の声が止まりました。もう一度「聞く」を押してください。' },
    speed: { en: 'Speed', ja: '速さ' }, none: { en: 'This device has no voice for this language. You can add one in the settings of the device, under speech.', ja: 'この端末には、この言語の声が入っていません。端末の設定の「読み上げ」で追加できます。' }
  };
  var CODE = {}, RATES = [0.7, 0.85, 1, 1.25, 1.5];
  'en-US ja-JP es-ES zh-CN fr-FR ur-PK'.split(' ').forEach(function (c) { CODE[c.slice(0, 2)] = c; });
  function L(k) { return WS.pick(P[k]); }
  var bar = document.getElementById('listen'), voices = {}, on = null, paused = false, mine = false;   /* on: { id, book, ch, v } */
  function lang(id) { var i = WS.textInfo(id); return i && i.lang; }
  function voice(id) { var l = lang(id); return voices[l] || (voices[l] = window.owsVoice(CODE[l], null, 'listen-' + l)); }
  function can(id) { return !!CODE[lang(id)] && WS.covers(id) && WS.setOf(id) === 'A'; }
  function button(id) {
    if (!window.owsVoice || !can(id)) return '';
    voice(id);   /* the list of voices comes late in some browsers: asked for now, it is there at the press */
    return '<button type="button" class="btn lis-b" data-listen="' + id + '"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false"><path d="M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/></svg><span>' + esc(L('listen')) + '</span></button>';
  }
  /* The verse as the voice should say it: a reading over the word is what is said; marks of the page are not. */
  function words(id, v) {
    var x = WS.verse(id, v); if (x == null) return '';
    var s = typeof x === 'string' ? x : x.map(function (p) { return p[1] || p[0]; }).join('');
    return s.replace(/[\[\]{}〔〕⟦⟧¶*†‡]/g, ' ').replace(/\s+/g, ' ').trim();
  }
  function rate() { var r = WS.store.get('ws.listen.rate', 1); return RATES.indexOf(r) >= 0 ? r : 1; }
  function move(fn) { mine = true; try { fn(); } finally { mine = false; } }
  function say(d) {   /* d: the way the reader is going, so that a number without a verse is passed in that way */
    if (!on) return;
    var here = on, t = words(on.id, on.v);
    if (!t) return step(d || 1);                       /* a number this Bible has no verse for */
    move(function () { WS.selectVerse(on.v); });
    draw(); see();
    voice(on.id).speak(t, false, { rate: rate(), done: function () { if (on === here && !paused) step(1); }, fail: function () { if (on === here) { stop(); WS.say(L('failed')); } } });
  }
  /* One verse on or back; past the end of the chapter the next one of the same book. */
  function step(d) {
    if (!on) return;
    var v = on.v + d, last = WS.lastVerse();
    if (v >= 1 && v <= last) { on = { id: on.id, book: on.book, ch: on.ch, v: v }; return paused ? show(d) : say(d); }
    var ch = on.ch + (v < 1 ? -1 : 1);
    if (ch < 1 || ch > WS.manifest.books[on.book].chapters) return d > 0 ? stop() : undefined;
    var id = on.id, to = d > 0 ? 1 : WS.manifest.books[on.book].verses[ch];
    on = { id: id, book: on.book, ch: ch, v: to };
    var want = on;
    move(function () { WS.go(on.book, ch, to); });
    WS.load([id]).then(function () { if (on !== want) return; if (paused) show(d); else say(d); }, stop);
  }
  function show(d) { if (!words(on.id, on.v)) return step(d); move(function () { WS.selectVerse(on.v); }); draw(); see(); }
  /* the verse being read stays in view: the button that starts it stands at the top of the chapter, and the bar takes a line of the page */
  function see() {
    var id = on.id, v = on.v;
    requestAnimationFrame(function () {
      var n = [].slice.call(document.querySelectorAll('.vs[data-text="' + id + '"][data-verse="' + v + '"]')).filter(function (x) { return x.offsetParent; })[0], p = n && n.closest('.pane'); if (!p) return;
      var a = n.getBoundingClientRect(), r = p.getBoundingClientRect();
      if (a.top < r.top || a.bottom > r.bottom) p.scrollTop += a.top - r.top - Math.max(0, (r.height - a.height) / 3);
    });
  }
  function start(id) {
    var vc = voice(id);
    if (!vc.has() && !navigator.webdriver) { WS.say(L('none')); return; }
    on = { id: id, book: state.book, ch: state.ch, v: state.v || 1 }; paused = false;
    if (WS.dock.getPanel(id) && !WS.dock.getPanel(id).api.isVisible) WS.showBible();   /* started from the Passage guide on a phone */
    say();
    var b = bar.querySelector('[data-l="play"]'); if (b) b.focus({ preventScroll: true });
  }
  function stop() {
    if (!on) return;
    var id = on.id, had = bar.contains(document.activeElement);
    voice(id).stop(); on = null; paused = false; draw();
    var b = had && document.querySelector('[data-listen="' + id + '"]'); if (b) b.focus();
  }
  var ICON = { back: 'M17 6l-7 6 7 6zM7 6v12', next: 'M7 6l7 6-7 6zM17 6v12', pause: 'M8 6v12M16 6v12', play: 'M8 5l11 7-11 7z', stop: 'M6 6l12 12M18 6L6 18' };
  function ic(k, act) { return '<button type="button" class="icon" data-l="' + act + '" aria-label="' + esc(L(k)) + '" title="' + esc(L(k)) + '"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path d="' + ICON[k] + '"/></svg></button>'; }
  function draw() {
    if (!on) { bar.hidden = true; bar.innerHTML = ''; return; }
    var had = bar.contains(document.activeElement) && document.activeElement.dataset.l;
    bar.hidden = false; bar.setAttribute('aria-label', L('bar'));
    bar.innerHTML = ic('back', 'back') + ic(paused ? 'play' : 'pause', 'play') + ic('next', 'next') +
      '<b class="lis-r">' + esc(WS.bookName(on.book, true) + ' ' + on.ch + ':' + on.v) + '</b>' +
      '<label class="lis-s"><span>' + esc(L('speed')) + '</span><select class="ows-select" data-l="rate">' + RATES.map(function (r) { return '<option value="' + r + '"' + (r === rate() ? ' selected' : '') + '>' + String(r).replace('.', state.lang === 'es' || state.lang === 'fr' ? ',' : '.') + '×</option>'; }).join('') + '</select></label>' + ic('stop', 'stop');
    var back = had && bar.querySelector('[data-l="' + had + '"]'); if (back) back.focus();
  }
  bar.addEventListener('click', function (ev) {
    var b = ev.target.closest('button[data-l]'); if (!b || !on) return;
    var k = b.dataset.l;
    if (k === 'stop') return stop();
    if (k === 'back') return step(-1);
    if (k === 'next') return step(1);
    paused = !paused;   /* a pause starts the verse again: some phones cannot take up a voice in the middle */
    if (paused) { voice(on.id).stop(); draw(); } else say();
  });
  bar.addEventListener('change', function (ev) { if (ev.target.dataset.l === 'rate') { WS.store.set('ws.listen.rate', +ev.target.value); if (on && !paused) say(); } });
  document.addEventListener('click', function (ev) { var b = ev.target.closest && ev.target.closest('[data-listen]'); if (b) start(b.dataset.listen); });
  /* the reader goes somewhere else while it reads: go on from there; the text is gone or another language's: stop */
  WS.on(function (kind, origin, from) {
    if (!on || mine || (from || 'A') !== 'A') return;
    if (kind === 'lang') { draw(); return; }
    if (kind === 'verse' || kind === 'word') { if (state.v !== on.v) { on = { id: on.id, book: state.book, ch: state.ch, v: state.v }; if (paused) draw(); else say(); } }
    else if (kind === 'chapter') {
      var id = on.id, want = on = { id: id, book: state.book, ch: state.ch, v: state.v || 1 };
      if (!WS.covers(id)) return stop();
      voice(id).stop();
      WS.load([id]).then(function () { if (on === want) { if (paused) draw(); else say(); } }, stop);
    }
  });
  /* the Bible being read is closed, or another one took its place: the voice stops with it. A change of layout takes the tiles down and
   * puts them up again, so the question is asked when that is done. */
  WS.ready.push(function () { WS.dock.onDidRemovePanel(function () { setTimeout(function () { if (on && !WS.dock.getPanel(on.id)) stop(); }, 0); }); });
  window.addEventListener('resize', function () { if (on) see(); });
  window.addEventListener('pagehide', stop);
  WS.listen = { button: button, start: start, stop: stop, now: function () { return on; } };
})();
