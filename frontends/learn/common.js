/* Shared by the learning app (index.html) and its verifier page (check.html). scripts/learn_pack.py puts this file into
   both pages. It holds what both need: the language of the screens and its strings, the state label, the device voice
   (the same Web Speech code as the lesson player, frontends/gospel-japanese/index.html), the recorder, and the way a text
   is sent through the site's own feedback form (site_parts.FEEDBACK, window.owsFeedback).

   The language of the screens. English and Japanese are written in the pages themselves, as tables of
   ['English', 'Japanese'] pairs. Every other language is one file beside the app, ui-<code>.json (Spanish es, Chinese zh,
   French fr): "ui" holds, for each pair of the tables by its name (index:stepOf, check:v.natural, common:listen), the
   English, the translation and the part of the app; "data" holds the lines of the courses' own data ({en, ja} objects),
   English to translation. A line the file does not have is shown in English. The language is read from ?lang=<code>,
   then from a review set made for one language (?set=ui-es), then from the site's own choice (html.owsja, html lang,
   the stored ows-lang). mts/review_sets.py checks the files against the tables. */
window.owsLearn = (function () {
  'use strict';
  var root = document.documentElement, CODES = ['en', 'ja', 'es', 'zh', 'fr'], FILED = ['es', 'zh', 'fr'];
  function code(x) { x = String(x || '').toLowerCase().split(/[-_]/)[0]; return CODES.indexOf(x) >= 0 ? x : ''; }
  var stored = ''; try { stored = code(sessionStorage.getItem('ows-lang') || localStorage.getItem('ows-lang')); } catch (e) {}
  var LANG = code((/[?&]lang=([A-Za-z_-]+)/.exec(location.search) || [])[1]) || code((/[?&]set=(?:ui|site)-([a-z]+)\b/.exec(location.search) || [])[1]) ||
             (root.classList.contains('owsja') ? 'ja' : '') || (code(root.lang) !== 'en' ? code(root.lang) : '') || stored || 'en';
  var JA = LANG === 'ja', U = null;  /* U: the strings file of the language, once it is loaded */
  var S = {
    draft: ['Draft', '下書き'], open: ['Open to correction', '訂正歓迎'], review: ['In review', '確認中'], checked: ['Checked by a person', '人が確認済み'],
    listen: ['Listen', '聞く'], slow: ['Slowly', 'ゆっくり'],
    rec: ['Record yourself', '自分の声を録音する'], stop: ['Stop recording', '録音を止める'], again: ['Record again', 'もう一度録音する'],
    recording: ['Recording. Read it aloud, then stop.', '録音中です。声に出して読み、終わったら止めてください。'],
    recKept: ['Your recording stays on this device, in this page only. It is gone when you leave the page. Nothing is uploaded.', '録音はこの端末のこのページの中だけにあり、ページを離れると消えます。どこにも送信されません。'],
    recNo: ['The microphone could not be used. Check that this page is allowed to use it.', 'マイクを使えませんでした。このページにマイクの使用が許可されているか確かめてください。'],
    yours: ['Your recording', 'あなたの録音'], saveFile: ['Save the recording as a file', '録音をファイルとして保存する'],
    sentPanel: ['The feedback form is open with your text in it. Read it, then press Send there.', 'ご意見フォームに文面を入れて開きました。確かめてから、フォームの「送信」を押してください。'],
    copied: ['The feedback form is not connected in this copy of the site, so nothing was sent. Your text was copied; it is also in the box below.', 'このサイトの写しにはご意見フォームがつながっていないため、送信されていません。文面をコピーしました。下の枠にもあります。'],
    notCopied: ['The feedback form is not connected in this copy of the site, so nothing was sent. Your text is in the box below; copy it from there.', 'このサイトの写しにはご意見フォームがつながっていないため、送信されていません。文面は下の枠にあります。そこからコピーしてください。'],
    yourText: ['Your text', 'あなたの文面'],
    kept: ['Copied. Nothing was sent. Your text is also in the box below.', 'コピーしました。何も送信されていません。下の枠にも文面があります。'],
    notKept: ['Nothing was sent. Your text is in the box below; copy it from there.', '何も送信されていません。文面は下の枠にあります。そこからコピーしてください。']
  };
  function put(s, vars) { return vars && s.indexOf('{') >= 0 ? s.replace(/\{(\w+)\}/g, function (m, k) { return vars[k] != null ? vars[k] : m; }) : s; }
  /* A page's own T from its table of pairs: T(name), or T(name, {N: ...}, group) for a line with {N} in it or a pair
     inside a group (v: { natural: [...] }). always: the words every line of the page may hold ({N}: the language taught). */
  function table(file, pairs, always) {
    return function (k, vars, group) {
      var u = U && U.ui[file + ':' + (group ? group + '.' : '') + k], p = (group ? (pairs[group] || {})[k] : pairs[k]) || ['', ''];
      return put(u && u[1] ? u[1] : p[JA ? 1 : 0], vars || always);
    };
  }
  var T = table('common', S);
  /* A line of a course's data, {en, ja}: in the language of the screens where the data or the strings file has it (a Bible
     reference by the name of its book), else in English. said(o) is the language of what B(o) gives, for lang="". */
  function line(e) {
    var d = U ? U.data : null, m;
    if (!d || e == null) return null;
    if (d[e]) return d[e];
    m = /^(.+?) (\d+(?::[\d-]+)?)$/.exec(e);
    return m && d[m[1]] ? d[m[1]] + ' ' + m[2] : null;
  }
  function B(o) { if (!o) return ''; if (o[LANG] != null) return o[LANG]; var t = line(o.en); return t != null ? t : o.en == null ? '' : o.en; }
  function said(o) { return o && (o[LANG] != null || line(o.en) != null) ? LANG : 'en'; }
  /* The strings file of a language, read once: a promise of the file, or of null where there is none. */
  var files = {};
  function strings(base, c) {
    if (FILED.indexOf(c) < 0 || !window.fetch) return Promise.resolve(null);
    if (!files[c]) files[c] = fetch(base + 'ui-' + c + '.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.ui || !d.data) return null;
      var app = document.querySelector('[data-app]'), name = app ? app.getAttribute('data-app') : '', rx = new RegExp('__' + 'NAME' + '__', 'g');
      Object.keys(d.ui).forEach(function (k) { d.ui[k][1] = d.ui[k][1].replace(rx, name); });  /* the app's name is written in one place (scripts/learn_pack.py) */
      return d;
    }, function () { return null; });
    return files[c];
  }
  /* Run a page once its language is ready. English and Japanese run at once. Another language waits for its file (four
     seconds at most; without it the page runs in English), then the fixed lines of the page that carry data-ui take
     their translation. base: where the files are from this page ('./' in /learn/, '../' in /learn/check/). */
  function ready(base, run) {
    if (FILED.indexOf(LANG) < 0) return run();
    var was = root.lang, done = false;
    function go(d) {
      if (done) return;
      done = true;
      if (d) {
        U = d; root.lang = LANG;
        [].forEach.call(document.querySelectorAll('[data-ui]'), function (el) { var u = d.ui[el.getAttribute('data-ui')]; if (u && u[1]) { el.innerHTML = u[1]; el.lang = LANG; } });
      } else root.lang = was;
      root.classList.remove('lr-wait');
      run();
    }
    root.classList.add('lr-wait');  /* the page's own style hides its column until then, so no English shows first */
    setTimeout(go, 4000);
    strings(base, LANG).then(go);
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function stateLabel(st) {
    var k = st === 'checked' || st === 'review' || st === 'open' ? st : 'draft';
    return '<span class="ows-state' + (k === 'draft' || k === 'open' ? '' : ' ows-state-' + k) + '">' + T(k) + '</span>';
  }

  /* ---------- the device's own voice (Web Speech API); the pages work without one. A page with two languages (the
     verifier page with Urdu items) makes a second voice with a scope: that voice answers only the buttons that carry
     data-voice with its scope, and the first voice only the buttons that carry none. ---------- */
  function voice(speech, onChange, scope) {
    scope = scope || '';
    var mine = function (b) { return (b.getAttribute('data-voice') || '') === scope; };
    var v = null, synth = speech ? window.speechSynthesis : null, RX = new RegExp('^' + String(speech || 'x').split('-')[0] + '(-|_|$)', 'i'), told = false;
    function tell() { [].forEach.call(document.querySelectorAll('[data-say]'), function (b) { if (mine(b)) b.disabled = !v; }); if (onChange) onChange(!!v, told); }
    function pick() {
      if (!synth) return;
      var vs = synth.getVoices().filter(function (x) { return RX.test(x.lang); });
      v = vs.filter(function (x) { return x.localService; })[0] || vs[0] || null;
      if (v || synth.getVoices().length) told = true;
      tell();
    }
    if (synth) {
      pick();
      if (synth.addEventListener) synth.addEventListener('voiceschanged', pick);
      setTimeout(function () { if (!v) { pick(); told = true; tell(); } }, 1500);
    } else { told = true; setTimeout(tell, 0); }
    function speak(text, slow) {
      if (navigator.webdriver) { (window.__spoken = window.__spoken || []).push({ text: text, lang: speech }); return; }  /* a browser driven by a test never speaks; a person's browser is not affected */
      if (!synth || !v) return;
      synth.cancel();
      var u = new SpeechSynthesisUtterance(text); u.lang = speech; u.voice = v; u.rate = slow ? 0.6 : 0.9;
      synth.speak(u);
    }
    document.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-say]');
      if (b && !b.disabled && mine(b)) speak(b.getAttribute('data-say'), b.hasAttribute('data-slow'));
    });
    return { speak: speak, has: function () { return !!v; }, on: !!speech, scope: scope };
  }
  function sayButtons(vc, text) {
    if (!vc.on) return '';
    var d = esc(text) + (vc.scope ? '" data-voice="' + esc(vc.scope) : ''), off = vc.has() ? '' : ' disabled';
    return '<div class="lr-say"><button type="button" class="ows-btn" data-say="' + d + '"' + off + '>' + T('listen') + '</button>' +
           '<button type="button" class="ows-btn" data-say="' + d + '" data-slow="1"' + off + '>' + T('slow') + '</button></div>';
  }

  /* ---------- record yourself and play it back (MediaRecorder). In memory only; null where the browser cannot ---------- */
  var live = null;  /* the recording that runs now; hush() ends it, so the microphone is never left on behind a screen that is gone */
  var turn = 0;  /* counts up when a screen ends: a microphone that is allowed only after that is put off at once */
  function hush() { turn++; if (live && live.state === 'recording') live.stop(); live = null; }
  function canRecord() { return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.MediaRecorder); }
  function recorder(opts) {
    opts = opts || {};
    if (!canRecord()) return null;
    var box = document.createElement('div'), rec = null, chunks = [], url = '', asking = false;
    box.className = 'lr-rec';
    box.innerHTML = '<div class="lr-say"><button type="button" class="ows-btn" data-rec aria-pressed="false">' + T('rec') + '</button></div>' +
      '<p class="lr-small" data-rec-status role="status">' + T('recKept') + '</p>' +
      '<p hidden data-rec-out><span class="lr-small">' + T('yours') + '</span><audio controls></audio></p>' +
      (opts.save ? '<p hidden data-rec-save><a class="ows-btn" download>' + T('saveFile') + '</a></p>' : '');
    var btn = box.querySelector('[data-rec]'), status = box.querySelector('[data-rec-status]'), out = box.querySelector('[data-rec-out]'),
        audio = box.querySelector('audio'), save = box.querySelector('[data-rec-save]');
    btn.addEventListener('click', function () {
      if (rec && rec.state === 'recording') { rec.stop(); return; }
      if (asking) return;  /* a second tap while the browser still asks would open a second microphone that nothing puts off */
      hush(); asking = true;
      var mine = turn;
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        asking = false;
        if (mine !== turn || !box.isConnected) { stream.getTracks().forEach(function (t) { t.stop(); }); return; }  /* the learner went on before the browser had asked */
        chunks = [];
        try { rec = live = new MediaRecorder(stream); } catch (e) { stream.getTracks().forEach(function (t) { t.stop(); }); status.textContent = T('recNo'); return; }
        rec.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
        rec.onstop = function () {
          stream.getTracks().forEach(function (t) { t.stop(); });
          var type = rec.mimeType || 'audio/webm', blob = new Blob(chunks, { type: type });
          if (url) URL.revokeObjectURL(url);
          url = URL.createObjectURL(blob);
          audio.src = url; out.hidden = false;
          if (save) {
            var a = save.querySelector('a');
            a.href = url; a.setAttribute('download', (opts.name || 'recording') + (/mp4|aac/.test(type) ? '.m4a' : /ogg/.test(type) ? '.ogg' : '.webm'));
            save.hidden = false;
          }
          btn.textContent = T('again'); btn.setAttribute('aria-pressed', 'false'); status.textContent = T('recKept');
          if (opts.onRecorded) opts.onRecorded();
        };
        rec.start();
        btn.textContent = T('stop'); btn.setAttribute('aria-pressed', 'true'); status.textContent = T('recording');
      }, function () { asking = false; status.textContent = T('recNo'); });
    });
    return box;
  }

  /* ---------- send a text through the site's feedback form. The form's own panel opens with the text in it, so the
     reader sees what goes, and where, before pressing Send. A copy of the site with no form connected has no panel:
     the text is then copied and shown, and the page says that nothing was sent. ---------- */
  function send(text, out) {
    if (typeof window.owsFeedback === 'function') {
      window.owsFeedback(text);
      if (out) out.innerHTML = '<p role="status">' + T('sentPanel') + '</p>';
      return 'panel';
    }
    keep(text, out, 'copied', 'notCopied');
    return 'copy';
  }
  /* ---------- copy a text and show it, sending nothing: the way that needs no form and no sign-in at all ---------- */
  function keep(text, out, ok, no) {
    function show(done) {
      if (!out) return;
      out.innerHTML = '<p role="status">' + T(done ? ok : no) + '</p><label class="lr-small" for="lr-copy">' + T('yourText') + '</label><textarea id="lr-copy" class="lr-text" readonly rows="6"></textarea>';
      out.querySelector('textarea').value = text;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(function () { show(true); }, function () { show(false); });
    else show(false);
  }
  function copy(text, out) { keep(text, out, 'kept', 'notKept'); return 'copy'; }
  /* ---------- the address of the verifier's Google Form (frontends/learn/check.json), with the item and its language filled
     in. v is {form, entry, lang}: the viewform address and the names of two of its questions (entry.123456). An address that
     is not a Google Form gives '' (the form is not open); a question name that is not entry.<digits> is left out. ---------- */
  function formHref(v, id, lang) {
    var form = v && /^https:\/\/docs\.google\.com\/forms\//.test(v.form || '') ? v.form : '', q = [];
    if (!form) return '';
    function add(entry, value) { if (/^entry\.\d+$/.test(entry || '') && value) q.push(encodeURIComponent(entry) + '=' + encodeURIComponent(value)); }
    add(v.entry, id); add(v.lang, lang);
    return q.length ? form + (form.indexOf('?') < 0 ? '?' : '&') + 'usp=pp_url&' + q.join('&') : form;
  }

  return { JA: JA, LANG: LANG, FILED: FILED, T: T, B: B, said: said, table: table, strings: strings, ready: ready, own: function () { return U; }, esc: esc, stateLabel: stateLabel, voice: voice, sayButtons: sayButtons, canRecord: canRecord, recorder: recorder, hush: hush, send: send, copy: copy, formHref: formHref };
})();
