/* Word menu: clicking a Greek word still opens Word Study, and a small card now shows next to the word with its
 * form, lemma, Strong's number and the parsing spelled out, plus a few actions. Right-click (or a long press on a
 * phone) shows the card without moving Word Study. A linked word of the Chinese or Spanish Bible opens the card of the Greek
 * or Hebrew word behind it, over the text the reader is in; a linked Japanese word does the same on a phone, where one tile
 * shows at a time. Escape, the close button or a click elsewhere closes it, and the text is where it was.
 * All data comes from the workspace's own files (SBLGNT with TAGNT, TAHOT); nothing new is fetched. */
(function () {
  var state = WS.state, esc = WS.esc, card = null, back = null;  /* back: undoes the scroll the phone sheet made */
  var M = {
    hstudy: { en: 'Hebrew Word Study', ja: 'ヘブライ語の語句研究' },
    lemma: { en: 'Lemma', ja: '見出し語' }, parse: { en: 'Parsing', ja: '解析' }, gloss: { en: 'Gloss', ja: '語釈' },
    study: { en: 'Word Study', ja: '語句研究' }, lex: { en: 'Lexicon', ja: '辞書' }, note: { en: 'Note on this verse', ja: 'この節にメモ' }, use: { en: 'Word use', ja: '使われ方' },
    say: { en: 'Read aloud', ja: '読み' }, sayNote: { en: 'Erasmian, a guide only', ja: 'エラスムス式の目安' },
    copy: { en: 'Copy', ja: 'コピー' }, copied: { en: 'Copied.', ja: 'コピーしました。' }, close: { en: 'Close', ja: '閉じる' }
  };
  function L(k) { return WS.pick(M[k]); }
  function find(v, i, id) {
    var gv = WS.verse(id || 'grc', v);
    return gv && gv.w ? gv.w.filter(function (w) { return (w.i || w.n) === i; })[0] : null;
  }
  function parse(code) {
    var f = (WS.morph || {})[code] || {};
    return WS.gram(['pos', 'tense', 'voice', 'mood', 'person', 'case', 'number', 'gender'].map(function (k) { return f[k]; }).filter(Boolean));
  }
  /* katakana and Latin letters for reading aloud, with a note that it is one way of many */
  function reading(t) {
    if (!WS.kana) return '';
    var k = WS.kana(t), note = ' <span class="small">(' + esc(L('sayNote')) + ')</span>';
    return WS.enLike() ? '<span lang="en">' + esc(k.en) + '</span>' + note : esc(k.ja) + ' · <span lang="en">' + esc(k.en) + '</span>' + note;
  }
  WS.reading = reading;
  function close() { if (card) { card.remove(); card = null; back = null; } }
  var keyed = null;  /* the word whose card was opened from the keyboard: Escape and the close button lead back to it */
  function closeBack() { var b = back, k = keyed; keyed = null; close(); if (b) b(); if (k && k.isConnected) k.focus({ preventScroll: true }); }
  function open(el) { var s = (el.closest('.pane[data-set]') || { dataset: {} }).dataset.set || 'A'; WS.use(s, function () { openIn(el, s); }); }
  function openIn(el, set) {
    close();
    var v = +el.dataset.v, i = +el.dataset.i, heb = el.dataset.to === 'hbo', w = find(v, i, el.dataset.to);
    if (!w || !w.s) return;
    var lx = (WS.lex || {})[w.s] || {}, ref = WS.bookName() + ' ' + state.ch + ':' + (el.dataset.at || v);
    /* a link can stand for several Greek words: all are named, and the card describes the one it opens on */
    var linked = el.matches('.jl') ? el.dataset.g.split(' ').map(function (g) { return find(v, +g.split(':')[1], el.dataset.to); }).filter(Boolean) : [];
    card = document.createElement('div');
    card.className = 'wmenu'; card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', w.t);
    /* a linked word: the reader's own word first, under the name of its language */
    var from = el.dataset.in ? WS.textInfo(el.dataset.in).lang : linked.length ? 'ja' : '';
    var mine = from ? '<dt>' + esc(WS.pick(WS.T['lang_' + from])) + '</dt><dd lang="' + from + '">' + esc(WS.jaFor(v, i, el.dataset.in)) + '</dd>' : '';
    card.innerHTML = '<div class="wm-h"><b lang="' + (heb ? 'hbo' : 'grc') + '">' + esc(linked.length ? linked.map(function (x) { return x.t; }).join(' ') : w.t) + '</b> <span class="small">' + esc(ref) + '</span>' +
      '<button class="wm-x" data-m="x" aria-label="' + esc(L('close')) + '">×</button></div>' +
      (heb ? '<dl>' + mine + '<dt>' + esc(L('say')) + '</dt><dd lang="en">' + esc(w.x) + '</dd><dt>' + esc(L('gloss')) + '</dt><dd lang="en">' + esc(w.g) + ' <span class="small">(' + esc(w.s) + ')</span></dd></dl>' +
        '<div class="wm-a"><button class="btn" data-m="hstudy">' + esc(L('hstudy')) + '</button>' + (set === 'A' ? '<button class="btn" data-m="note">' + esc(L('note')) + '</button>' : '') + '</div>' :
      '<dl>' + mine + '<dt>' + esc(L('say')) + '</dt><dd>' + reading(w.t) + '</dd>' +
      '<dt>' + esc(L('lemma')) + '</dt><dd><span lang="grc">' + esc(lx.l || '') + '</span> · ' + esc(w.s) + '</dd>' +
      '<dt>' + esc(L('parse')) + '</dt><dd>' + esc(parse(w.m) || w.m) + ' <span class="small">(' + esc(w.m) + ')</span></dd>' +
      '<dt>' + esc(L('gloss')) + '</dt><dd lang="en">' + esc((w.g || lx.g || '').replace(/[,.;:·]+$/, '')) + '</dd></dl>' +
      '<div class="wm-a"><button class="btn" data-m="study">' + esc(L('study')) + '</button><button class="btn" data-m="lex">' + esc(L('lex')) + '</button>' +
      '<button class="btn" data-m="use">' + esc(L('use')) + '</button>' + (set === 'A' ? '<button class="btn" data-m="note">' + esc(L('note')) + '</button>' : '') + '<button class="btn" data-m="copy">' + esc(L('copy')) + '</button></div>') +
      '<p class="small wm-msg" role="status"></p>';
    document.body.appendChild(card);
    /* a name: the first button leads to the page of that person or place */
    var mineCard = card;
    if (WS.who && WS.who.has()) WS.who.named(state.book, state.ch, v, w.s).then(function (n) {
      if (!n || card !== mineCard) return;
      var b = document.createElement('button');
      b.className = 'btn wm-who'; b.dataset.m = 'who'; b.dataset.id = n.id; b.textContent = WS.who.about(n.names);
      card.querySelector('.wm-a').insertAdjacentElement('afterbegin', b);
    }, function () { /* no names in this build */ });
    if (WS.phone()) {
      /* phone: the card is a sheet at the bottom (app.css), and the tapped word is brought above it if it would hide */
      card.classList.add('wm-sheet');
      var pr = el.getBoundingClientRect(), over = pr.bottom - (window.innerHeight - card.offsetHeight - 12), sc = el.closest('.pane');
      if (over > 0 && sc) { var was = sc.scrollTop; sc.scrollTop += over; back = function () { sc.scrollTop = was; }; }
    } else {
    var r = el.getBoundingClientRect(), cw = Math.min(320, window.innerWidth - 16);
    card.style.width = cw + 'px';
    card.style.left = Math.max(8, Math.min(window.innerWidth - cw - 8, r.left)) + 'px';
    var top = r.bottom + 6;
    if (top + card.offsetHeight > window.innerHeight - 8) top = Math.max(8, r.top - card.offsetHeight - 6);
    card.style.top = top + 'px';
    }
    card.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-m]'); if (!b) return;
      var k = b.dataset.m;
      if (k === 'x') return closeBack();
      if (k === 'who') { close(); return WS.who.show(b.dataset.id); }
      WS.use(set, function () { act(k); });
    });
    function act(k) {
      if (k === 'hstudy') { WS.selectHebrew(v, i, w.s, null, false, +el.dataset.at); return close(); }
      if (k === 'study') { WS.selectWord(v, i, w.s); var p = WS.ensurePanel('word'); if (p) p.api.setActive(); return close(); }
      if (k === 'lex') { WS.selectWord(v, i, w.s); var q = WS.ensurePanel('lexicon'); if (q) q.api.setActive(); return close(); }
      if (k === 'use') { WS.selectWord(v, i, w.s); var u = WS.ensurePanel('usage'); if (u) u.api.setActive(); return close(); }
      if (k === 'note') { WS.selectVerse(+el.dataset.at || v); var n = WS.ensurePanel('notes'); if (n) n.api.setActive(); return close(); }
      if (k === 'copy') {
        var txt = w.t + ' (' + (lx.l || '') + ', ' + w.s + ', ' + (parse(w.m) || w.m) + ') ' + ref;
        var done = function () { card.querySelector('.wm-msg').textContent = L('copied'); };
        try { navigator.clipboard.writeText(txt).then(done, function () { prompt('', txt); }); } catch (e) { done(); }
      }
    }
  }
  function word(t) { return t && t.closest && t.closest('.iw[data-s], .gw[data-s], .jl[data-to]' + (WS.phone() ? ', .jl[data-s]' : '')); }
  // after the workspace's own click handler has selected the word
  document.addEventListener('click', function (ev) {
    if (card && !card.contains(ev.target)) close();
    var el = word(ev.target); if (el) {
      var keys = ev.detail === 0 && document.activeElement === el;   /* a click made by Enter or Space */
      setTimeout(function () { open(el); keyed = keys && card ? el : null; if (keyed) card.querySelector('.wm-a button').focus({ preventScroll: true }); }, 0);
    }
  });
  document.addEventListener('keydown', function (ev) {
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.matches && ev.target.matches('.jl[role="button"]')) { ev.preventDefault(); ev.target.click(); }
  });
  document.addEventListener('contextmenu', function (ev) { var el = word(ev.target); if (el) { ev.preventDefault(); open(el); } });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') closeBack(); });
  window.addEventListener('resize', close);
  WS.on(function (kind) { if (kind === 'chapter' || kind === 'lang') close(); });
})();
