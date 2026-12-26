/* The device's own voice for the pages that read aloud: the lessons (frontends/learn, put before common.js by scripts/learn_pack.py)
   and the Bible of Open Word (frontends/workspace/voice.js points here; listen.js uses it). First written for the lesson player,
   frontends/gospel-japanese/index.html. */
window.owsVoice = (function () {
  'use strict';
  /* ---------- the device's own voice (Web Speech API); the pages work without one. A page with two languages (the
     verifier page with Urdu items) makes a second voice with a scope: that voice answers only the buttons that carry
     data-voice with its scope, and the first voice only the buttons that carry none. ---------- */
  function voice(speech, onChange, scope) {
    scope = scope || '';
    var mine = function (b) { return (b.getAttribute('data-voice') || '') === scope; };
    var turn = 0, keep = null, v = null, synth = speech ? window.speechSynthesis : null, RX = new RegExp('^' + String(speech || 'x').split('-')[0] + '(-|_|$)', 'i'), told = false;
    function tell() { [].forEach.call(document.querySelectorAll('[data-say]'), function (b) { if (mine(b)) b.disabled = !v; }); if (onChange) onChange(!!v, told); }
    function pick() {
      if (!synth) return;
      var vs = synth.getVoices().filter(function (x) { return RX.test(x.lang); });
      var full = vs.filter(function (x) { return x.lang.replace('_', '-').toLowerCase() === String(speech).toLowerCase(); });   /* zh-CN before zh-HK */
      if (full.length) vs = full;
      v = vs.filter(function (x) { return x.localService; })[0] || vs[0] || null;
      if (v || synth.getVoices().length) told = true;
      tell();
    }
    if (synth) {
      pick();
      if (synth.addEventListener) synth.addEventListener('voiceschanged', pick);
      setTimeout(function () { if (!v) { pick(); told = true; tell(); } }, 1500);
    } else { told = true; setTimeout(tell, 0); }
    /* say: { rate: 1.2, done: called when the text has been said to its end, not when it was stopped; fail: called when the device cannot say it } */
    function speak(text, slow, say) {
      var mineTurn = ++turn, done = function () { if (say && say.done && mineTurn === turn) say.done(); }, fail = function () { if (say && say.fail && mineTurn === turn) say.fail(); };
      if (navigator.webdriver) { (window.__spoken = window.__spoken || []).push({ text: text, lang: speech, done: done }); return; }  /* a browser driven by a test never speaks; a person's browser is not affected */
      if (!synth || !v) return fail();
      synth.cancel();
      var u = new SpeechSynthesisUtterance(text); u.lang = speech; u.voice = v; u.rate = say && say.rate || (slow ? 0.6 : 0.9);
      u.onend = done; u.onerror = fail; keep = u;   /* kept, or Chrome may drop it and never say that it has ended */
      synth.speak(u);
    }
    function stop() { turn++; if (synth && !navigator.webdriver) synth.cancel(); }
    document.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-say]');
      if (b && !b.disabled && mine(b)) speak(b.getAttribute('data-say'), b.hasAttribute('data-slow'));
    });
    return { speak: speak, stop: stop, known: function () { return told; }, has: function () { return !!v; }, on: !!speech, scope: scope };
  }
  return voice;
})();
