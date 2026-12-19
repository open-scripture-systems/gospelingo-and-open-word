/* Verse card: one verse cut into pieces for a learner of Bible Japanese. Each row is a piece of the Kougo-yaku
 * verse as it stands, how it is read aloud, a plain English meaning, and the Greek or Hebrew word behind it (a
 * press opens the word study that already exists). Under it, a short list of words to learn and one note on what
 * a Japanese listener hears. The cards are hand-made (cards.json, next to this file); a card no person has signed
 * is shown as a draft. Only a few verses have a card: on any other verse the panel lists the ones that do. */
(function () {
  var state = WS.state, esc = WS.esc;
  var C = {
    title: { en: 'Verse card', ja: '節カード' },
    lead: { en: 'One verse, piece by piece. Read each piece aloud, then the whole verse.', ja: '一つの節を、区切って読みます。区切りごとに声に出して読み、最後に節全体を読みます。' },
    ja: { en: 'Japanese', ja: '日本語' }, yomi: { en: 'Reading', ja: '読み' }, en: { en: 'Meaning', ja: '意味（英語）' }, orig: { en: 'Word behind it', ja: '原語' },
    words: { en: 'Words to learn', ja: '覚える言葉' }, hear: { en: 'What a Japanese listener hears', ja: '日本語で聞くと' },
    none: { en: 'This verse has no card yet. Verses with a card:', ja: 'この節のカードはまだありません。カードのある節：' },
    off: { en: 'The verse cards could not be loaded.', ja: '節カードを読み込めませんでした。' },
    draft: { en: 'The pieces, readings and meanings on this card are open to correction and feedback.', ja: 'このカードの区切り、読み、意味について、訂正とご意見をいつでも歓迎します。' },
    checked: { en: 'Checked by', ja: '確認した人' },
    src: { en: 'Japanese: Kougo-yaku (public domain), wording unchanged. Readings and meanings were written for this card; the meanings are plain glosses, not a translation. Words behind the pieces: SBLGNT with STEPBible TAGNT, or STEPBible TAHOT (CC BY 4.0).',
      ja: '日本語：口語訳（パブリックドメイン）、本文は変えていません。読みと意味はこのカードのために書いたもので、意味は訳ではなく簡単な語釈です。原語：SBLGNT と STEPBible TAGNT、または STEPBible TAHOT（CC BY 4.0）。' }
  };
  function L(k) { return WS.pick(C[k]); }
  var cards = null, byRef = {}, job = null;
  function load() {
    if (!job) job = fetch('cards.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) { cards = d.cards || []; cards.forEach(function (c) { byRef[c.ref] = c; }); }, function () { cards = null; });
    return job;
  }
  function refName(ref) {
    var p = ref.split('.'), b = (WS.manifest.books || {})[p[0]] || {};
    return (WS.enLike() && b.en ? WS.bookName(p[0]) : b.ja || b.en || p[0]) + ' ' + p[1] + ':' + p[2];
  }
  /* The Greek or Hebrew words behind one piece, as buttons; '' when the piece has none or the text is not loaded. */
  function origHTML(card, piece) {
    var v = +card.ref.split('.')[2], greek = WS.covers('grc'), x = WS.verse(greek ? 'grc' : 'hbo', v);
    if (!x || !x.w || !piece.o.length) return '';
    return piece.o.map(function (n) {
      var w = x.w.filter(function (y) { return (greek ? y.i : y.n) === n; })[0];
      if (!w) return '';
      var gloss = greek ? ((WS.lex || {})[w.s] || {}).g : w.g;
      return '<button type="button" class="ows-chip vc-o" ' + (greek ? 'data-gi="' + n + '" data-gs="' : 'data-hs="') + esc(w.s) + '">' +
        '<span class="w" lang="' + (greek ? 'grc' : 'hbo') + '">' + esc(w.t) + '</span><span class="g" lang="en">' + esc(gloss || '') + '</span></button>';
    }).join(' ');
  }
  function cardHTML(card) {
    /* one row a piece: the reading over the Japanese (as furigana sits), then the meaning with the words behind it */
    var rows = card.pieces.map(function (p) {
      var o = origHTML(card, p);
      return '<li><div class="vc-j"><span class="vc-yomi" lang="ja">' + esc(p.yomi) + '</span><span class="t-ja vc-ja" lang="ja">' + esc(p.ja) + '</span></div>' +
        '<div class="vc-m"><span class="vc-en" lang="en">' + esc(p.en) + '</span>' + (o ? '<span class="vc-os">' + o + '</span>' : '') + '</div></li>';
    }).join('');
    var words = (card.words || []).map(function (w) {
      return '<li><span class="vc-w" lang="ja">' + esc(w.ja) + '</span> <span class="vc-yomi" lang="ja">' + esc(w.yomi) + '</span> <span lang="en">' + esc(w.en) + '</span></li>';
    }).join('');
    var hear = card.hear ? WS.pick(card.hear) : '';
    return (card.checked_by ? '<p class="small">' + esc(L('checked') + ': ' + card.checked_by) + '</p>' : '<div class="ows-draft" role="note"><p>' + esc(L('draft')) + '</p></div>') +
      '<p class="small">' + esc(L('lead')) + '</p>' +
      '<p class="small vc-cols"><span>' + esc(L('yomi') + ' / ' + L('ja')) + '</span><span>' + esc(L('en') + ' / ' + L('orig')) + '</span></p><ol class="vc-rows">' + rows + '</ol>' +
      (words ? '<h3>' + esc(L('words')) + '</h3><ul class="vc-words">' + words + '</ul>' : '') +
      (hear ? '<h3>' + esc(L('hear')) + '</h3><div class="ows-note"><p>' + esc(hear) + '</p></div>' : '') +
      '<p class="small">' + esc(L('src')) + '</p>';
  }
  function panel(el) {
    el.classList.add('vc');
    el.addEventListener('click', function (ev) {
      var go = ev.target.closest('[data-vgo]'), g = ev.target.closest('[data-gi]'), h = ev.target.closest('.vc-o[data-hs]');
      if (go) { var p = go.dataset.vgo.split('.'); WS.go(p[0], +p[1], +p[2]); return; }
      if (g) { WS.selectWord(state.v, +g.dataset.gi, g.dataset.gs); return; }
      if (h) {   /* the same steps the Hebrew panel takes when a word is pressed */
        WS.hsel = h.dataset.hs;
        var hp = WS.ensurePanel('hword'); if (hp) hp.api.setActive();
        window.dispatchEvent(new Event('ows-hword'));
      }
    });
    return {
      ready: load,
      texts: function () { return WS.covers('grc') ? ['grc'] : WS.covers('hbo') ? ['hbo'] : []; },
      paint: function () { if (this._k !== state.book + '.' + state.ch + '.' + state.v) this.render(); },
      render: function () {
        var ref = state.book + '.' + state.ch + '.' + state.v, card = byRef[ref];
        this._k = ref;
        var head = '<h2>' + esc(L('title') + ' · ' + WS.bookName() + ' ' + state.ch + ':' + state.v) + '</h2>';
        if (!cards) { el.innerHTML = head + '<p>' + esc(L('off')) + '</p>'; return; }
        if (card) { el.innerHTML = head + cardHTML(card); return; }
        el.innerHTML = head + '<p>' + esc(L('none')) + '</p><p class="vc-list">' + cards.map(function (c) {
          return '<button type="button" class="btn" data-vgo="' + esc(c.ref) + '">' + esc(refName(c.ref)) + '</button>';
        }).join(' ') + '</p>';
      }
    };
  }
  WS.panel({ id: 'vcard', component: 'vcard', title: { en: 'Verse card', ja: '節カード' }, group: 'study', build: panel });
})();
