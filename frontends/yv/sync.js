/* Optional "Sign in with YouVersion" for Open Scripture Systems (Kentaro, board card yv-signin, 2026-12-15: option B).
 *
 * What it does: a reader who chooses to sign in keeps their progress and settings (Gospelingo lessons, Open Word
 * workspace, reader options, language and text size) on every device. Nothing changes for anyone who does not sign in:
 * the site keeps working from local storage alone, as before.
 *
 * How: the YouVersion OAuth flow for a public client with PKCE (developers.youversion.com/sign-in-apis.md), scope
 * "openid" only, so no name, email or YouVersion data is asked for; the id_token's claims are checked here (issuer,
 * audience, expiry, nonce); its signature is checked by the progress store, not in the browser. Progress goes to a small store keyed by the YouVersion user id
 * (workers/ows-sync/), only when SYNC_URL below is set; until then signing in only proves who the reader is.
 *
 * Behind a flag while it is new: the button shows only after a visit with ?signin=1 (?signin=0 turns it off again).
 * The app key is the OAuth client_id; it is read at run time from yv/config.js, which the deploy fills from the repo
 * secret, never from this file. No Bible text passes through here.
 */
(function () {
  'use strict';
  if (window.OWSSignin) return;

  var API = 'https://api.youversion.com';
  var ISSUER = API + '/auth/token';
  // The progress store (workers/ows-sync/worker.js). Empty until the Worker is deployed: then sign-in works and nothing syncs.
  var SYNC_URL = '';
  // The local storage keys that hold a reader's own progress and settings. Review and checking pages are left out.
  var SYNC_KEYS = ['ows-learn', 'ows-lang', 'ows-text', 'ww-state', 'reader-opts', 'reader-at', 'pw-psg', 'pc-psg'];
  var FLAG = 'ows-signin', SESSION = 'ows-yv-session', BASE = 'ows-yv-base', PENDING = 'ows-yv-pending';

  var WORDS = {
    en: { signin: 'Sign in with YouVersion to keep your progress on every device', nav: 'Sign in', navin: 'Signed in',
          signedin: 'Signed in with YouVersion. Your progress is kept with your account.', signout: 'Sign out', erase: 'Delete my saved progress',
          working: 'Finishing sign-in…', failed: 'Sign-in did not finish. Nothing was changed on this device.', back: 'Go back',
          notset: 'Sign-in is not set up on this copy of the site.', erased: 'Your saved progress was deleted from the store.' },
    ja: { signin: 'YouVersion でサインインすると、どの端末でも進み具合が続きます', nav: 'サインイン', navin: 'サインイン済み',
          signedin: 'YouVersion でサインインしています。進み具合はアカウントに保存されます。', signout: 'サインアウト', erase: '保存した進み具合を削除する',
          working: 'サインインを完了しています…', failed: 'サインインが完了しませんでした。この端末では何も変わっていません。', back: '戻る',
          notset: 'このサイトではサインインが設定されていません。', erased: '保存した進み具合を削除しました。' },
    es: { signin: 'Inicia sesión con YouVersion para conservar tu progreso en todos tus dispositivos', nav: 'Iniciar sesión', navin: 'Sesión iniciada',
          signedin: 'Sesión iniciada con YouVersion. Tu progreso se guarda con tu cuenta.', signout: 'Cerrar sesión', erase: 'Borrar mi progreso guardado',
          working: 'Terminando el inicio de sesión…', failed: 'El inicio de sesión no terminó. No se cambió nada en este dispositivo.', back: 'Volver',
          notset: 'El inicio de sesión no está configurado en esta copia del sitio.', erased: 'Se borró tu progreso guardado.' },
    zh: { signin: '使用 YouVersion 登录，在每台设备上保留你的进度', nav: '登录', navin: '已登录',
          signedin: '已使用 YouVersion 登录。你的进度会保存在你的帐户中。', signout: '退出登录', erase: '删除我保存的进度',
          working: '正在完成登录…', failed: '登录未完成。此设备上没有任何更改。', back: '返回',
          notset: '此网站副本未设置登录。', erased: '已删除你保存的进度。' }
  };
  function t(k) { var l = (document.documentElement.lang || 'en').slice(0, 2); return (WORDS[l] || WORDS.en)[k]; }

  // The site root: the live site at /, the staging copy at /staging/. The callback addresses registered in the
  // YouVersion portal are <root>auth/ for both.
  function root() { return location.origin + (/^\/staging\//.test(location.pathname) ? '/staging/' : '/'); }
  function redirectUri() { return root() + 'auth/'; }

  function store(k, v) { try { if (v === undefined) localStorage.removeItem(k); else localStorage.setItem(k, typeof v === 'string' ? v : JSON.stringify(v)); } catch (e) { /* private mode: nothing kept */ } }
  function read(k) { try { var s = localStorage.getItem(k); return s && s.charAt(0) === '{' ? JSON.parse(s) : s; } catch (e) { return null; } }

  function enabled() {
    try {
      var q = new URLSearchParams(location.search).get('signin');
      if (q === '1') localStorage.setItem(FLAG, '1');
      if (q === '0') localStorage.removeItem(FLAG);
      return localStorage.getItem(FLAG) === '1';
    } catch (e) { return false; }
  }

  function b64url(buf) {
    var b = new Uint8Array(buf), s = '';
    for (var i = 0; i < b.length; i++) s += String.fromCharCode(b[i]);
    return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function unb64url(s) {
    s = s.replace(/-/g, '+').replace(/_/g, '/'); while (s.length % 4) s += '=';
    var bin = atob(s), out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  function random(n) { return b64url(crypto.getRandomValues(new Uint8Array(n))); }

  // The app key (OAuth client_id) from yv/config.js, which the deploy fills; loaded only when it is needed.
  function appKey() {
    function have() { try { return window.YV && window.YV.provider && window.YV.provider().key; } catch (e) { return null; } }
    if (have()) return Promise.resolve(have());
    window.YV = window.YV || {};
    return new Promise(function (ok, no) {
      var s = document.createElement('script');
      s.src = root() + 'yv/config.js';
      s.onload = function () { var k = have(); if (k) ok(k); else no(new Error('notset')); };
      s.onerror = function () { no(new Error('notset')); };
      document.head.appendChild(s);
    });
  }

  // OpenID Connect id_token check (sign-in-apis.md, "Validate the ID token").
  function verifyIdToken(jwt, clientId, nonce) {
    // The browser cannot read YouVersion's JWKS (no CORS header, checked 2026-12-16), so the signature is not checked
    // here. The token came straight from the token endpoint over TLS (OpenID Connect Core 3.1.3.7, step 6), and the
    // progress store checks the signature itself before it reads or writes anything (workers/ows-sync/worker.js).
    var parts = (jwt || '').split('.');
    if (parts.length !== 3) return Promise.reject(new Error('E-TOKEN'));
    var claims;
    try { claims = JSON.parse(new TextDecoder().decode(unb64url(parts[1]))); } catch (e) { return Promise.reject(new Error('E-TOKEN')); }
    var aud = [].concat(claims.aud || []), now = Date.now() / 1000;
    if (claims.iss !== ISSUER) return Promise.reject(new Error('E-ISSUER'));
    if (aud.indexOf(clientId) < 0 || (aud.length > 1 && claims.azp && claims.azp !== clientId)) return Promise.reject(new Error('E-AUDIENCE'));
    if (!(claims.exp > now - 60)) return Promise.reject(new Error('E-EXPIRED'));
    if (nonce !== undefined && claims.nonce !== nonce) return Promise.reject(new Error('E-NONCE'));
    if (!(claims.sub || claims.yvp_id)) return Promise.reject(new Error('E-SUB'));
    return Promise.resolve(claims);
  }

  function start() {
    return appKey().then(function (clientId) {
      var verifier = random(32), state = random(16), nonce = random(16);
      return crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)).then(function (hash) {
        sessionStorage.setItem(PENDING, JSON.stringify({ verifier: verifier, state: state, nonce: nonce, back: location.href }));
        location.assign(API + '/auth/authorize?' + new URLSearchParams({
          response_type: 'code', client_id: clientId, redirect_uri: redirectUri(), scope: 'openid',
          nonce: nonce, state: state, code_challenge: b64url(hash), code_challenge_method: 'S256'
        }));
      });
    });
  }

  function tokenRequest(body) {
    return fetch(API + '/auth/token', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(body) })
      .then(function (r) { if (!r.ok) throw new Error('E-EXCHANGE-' + r.status); return r.json(); });
  }

  // The page at <root>auth/ is loaded twice (sign-in-apis.md, "Copy-paste callback handler"): first with state only,
  // which is replayed to /auth/callback as a top-level navigation; then with code and state, which is exchanged.
  function callback(say) {
    var p = new URLSearchParams(location.search), pend = null;
    try { pend = JSON.parse(sessionStorage.getItem(PENDING) || 'null'); } catch (e) { pend = null; }
    if (!pend || !p.get('state') || p.get('state') !== pend.state) return Promise.reject(new Error('E-STATE'));
    if (p.get('error')) return Promise.reject(new Error('E-DENIED'));
    if (!p.get('code')) { location.assign(API + '/auth/callback?state=' + encodeURIComponent(pend.state)); return Promise.resolve('replay'); }
    say(t('working'));
    return appKey().then(function (clientId) {
      return tokenRequest({ grant_type: 'authorization_code', code: p.get('code'), redirect_uri: redirectUri(), client_id: clientId, code_verifier: pend.verifier })
        .then(function (tok) {
          return verifyIdToken(tok.id_token, clientId, pend.nonce).then(function (claims) {
            store(SESSION, { sub: claims.sub || claims.yvp_id, id_token: tok.id_token, exp: claims.exp, refresh_token: tok.refresh_token || '' });
            sessionStorage.removeItem(PENDING);
            return sync().catch(function () { /* progress stays local; the next visit tries again */ });
          });
        });
    }).then(function () {
      var back = pend.back && pend.back.indexOf(root()) === 0 && pend.back.indexOf(root() + 'auth/') !== 0 ? pend.back : root();
      location.replace(back);
      return 'done';
    });
  }

  // A fresh id_token for the store, by refresh token when the old one has expired.
  function idToken() {
    var s = read(SESSION);
    if (!s || !s.id_token) return Promise.reject(new Error('signed out'));
    if (s.exp > Date.now() / 1000 + 60) return Promise.resolve(s.id_token);
    if (!s.refresh_token) return Promise.reject(new Error('expired'));
    return appKey().then(function (clientId) {
      return tokenRequest({ grant_type: 'refresh_token', refresh_token: s.refresh_token, client_id: clientId }).then(function (tok) {
        return verifyIdToken(tok.id_token, clientId).then(function (claims) {
          store(SESSION, { sub: s.sub, id_token: tok.id_token, exp: claims.exp, refresh_token: tok.refresh_token || s.refresh_token });
          return tok.id_token;
        });
      });
    });
  }

  function localState() { var out = {}; SYNC_KEYS.forEach(function (k) { try { var v = localStorage.getItem(k); if (v !== null) out[k] = v; } catch (e) { /* none */ } }); return out; }

  // Three-way merge per key: base is what this device last agreed with the store. A key this device has not changed
  // since then takes the stored value; a key changed here keeps the local value (it is the newer edit).
  function merge(local, base, remote) {
    var out = {}, k;
    for (k in local) out[k] = local[k];
    for (k in remote) {
      if (!(k in local) || local[k] === base[k]) out[k] = remote[k];
    }
    return out;
  }

  function sync() {
    if (!SYNC_URL) return Promise.resolve('no store');
    return idToken().then(function (jwt) {
      var auth = { Authorization: 'Bearer ' + jwt };
      return fetch(SYNC_URL + '/v1/state', { headers: auth }).then(function (r) {
        if (r.status === 404) return { keys: {} };
        if (!r.ok) throw new Error('store ' + r.status);
        return r.json();
      }).then(function (remote) {
        var local = localState(), merged = merge(local, read(BASE) || {}, (remote && remote.keys) || {});
        Object.keys(merged).forEach(function (k) { if (local[k] !== merged[k]) { try { localStorage.setItem(k, merged[k]); } catch (e) { /* full */ } } });
        if (JSON.stringify(merged) === JSON.stringify((remote && remote.keys) || {})) { store(BASE, merged); return 'same'; }
        return fetch(SYNC_URL + '/v1/state', { method: 'PUT', headers: Object.assign({ 'Content-Type': 'application/json' }, auth), body: JSON.stringify({ v: 1, keys: merged }), keepalive: true })
          .then(function (r) { if (!r.ok) throw new Error('store ' + r.status); store(BASE, merged); return 'saved'; });
      });
    });
  }

  function signOut() { store(SESSION); store(BASE); }
  function erase() {
    return idToken().then(function (jwt) {
      return SYNC_URL ? fetch(SYNC_URL + '/v1/state', { method: 'DELETE', headers: { Authorization: 'Bearer ' + jwt } }) : null;
    }).then(function () { signOut(); });
  }

  // The sign-in line: the button for a reader who is signed out, the state and two plain choices for one who is in.
  // One item at the right end of the site's nav line, in the same style as its neighbours (Kentaro, 2026-12-16: "This
  // needs to be in the Open Scripture Systems beta products, tools, projects, join us line"). Signed out it starts the
  // sign-in; signed in it opens a small menu with Sign out and Delete my saved progress. A page without the nav line
  // shows nothing; its progress still syncs.
  function draw() {
    if (!enabled() || /\/auth\/$/.test(location.pathname)) return;
    var links = document.querySelector('.a2links');
    if (links && !links.querySelector('.a2sign')) {
      var wrap = document.createElement('span'); wrap.className = 'a2sign'; wrap.style.cssText = 'position:relative;display:inline-flex';
      // The menu rows look like the language menu's rows, under their own class: the language menu's script owns .owslang-btn.
      var css = document.createElement('style');
      css.textContent = '.a2sign-btn{display:flex;align-items:center;width:100%;min-height:var(--tap);padding:0 var(--sp-3);margin:0;border:0;border-radius:var(--r-sm);font:600 15px/1.2 var(--body);color:var(--ink);background:transparent;cursor:pointer;text-align:start;white-space:nowrap}' +
        '.a2sign-btn:hover{background:var(--accent-soft)}.a2sign-btn:focus-visible{outline:var(--focus-width) solid var(--focus);outline-offset:var(--focus-offset)}' +
        'html.owsja .a2sign-btn{font-family:var(--body),var(--ja-sans)}';
      document.head.appendChild(css);
      // Where the nav line is too narrow for one more item (Japanese on a phone), the item takes the right end of the next row.
      var place = function () { wrap.style.marginLeft = ''; if (links.firstElementChild && wrap.offsetTop > links.firstElementChild.offsetTop + 4) wrap.style.marginLeft = 'auto'; };
      var a = document.createElement('a'); a.href = '#signin'; a.setAttribute('role', 'button');
      var menu = document.createElement('ul'); menu.className = 'owslang-menu'; menu.id = 'a2sign-menu'; menu.hidden = true;
      var close = function () { menu.hidden = true; a.setAttribute('aria-expanded', 'false'); };
      var open = function () {
        var left = wrap.getBoundingClientRect().left < window.innerWidth / 2;
        menu.style.left = left ? '0' : 'auto'; menu.style.right = left ? 'auto' : '0';
        menu.hidden = false; a.setAttribute('aria-expanded', 'true');
      };
      var line = function (text) { var li = document.createElement('li'); li.setAttribute('role', 'status'); li.style.cssText = 'padding:8px 12px;max-width:17em;white-space:normal'; li.textContent = text; return li; };
      var item = function (key, act) {
        var li = document.createElement('li'), b = document.createElement('button');
        b.type = 'button'; b.className = 'a2sign-btn'; b.textContent = t(key); b.onclick = act; li.appendChild(b); return li;
      };
      var paint = function (note) {
        var s = read(SESSION), inn = !!(s && s.sub);
        a.textContent = t(inn ? 'navin' : 'nav'); a.title = t(inn ? 'signedin' : 'signin'); place();
        a.setAttribute('aria-haspopup', 'true'); a.setAttribute('aria-controls', menu.id); a.setAttribute('aria-expanded', 'false');
        menu.innerHTML = ''; menu.hidden = true;
        if (note) menu.appendChild(line(note));
        if (inn) {
          menu.appendChild(item('signout', function () { signOut(); paint(); }));
          menu.appendChild(item('erase', function () { erase().then(function () { paint(t('erased')); open(); }, function () { paint(t('failed')); open(); }); }));
        }
      };
      a.onclick = function (e) {
        e.preventDefault();
        if (menu.children.length && !menu.hidden) return close();
        if (read(SESSION)) return open();
        start().catch(function (err) { paint(err.message === 'notset' ? t('notset') : t('failed')); open(); });
      };
      document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) close(); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !menu.hidden) { close(); a.focus(); } });
      wrap.appendChild(a); wrap.appendChild(menu); links.appendChild(wrap);
      paint(); place();
      window.addEventListener('resize', place);
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(place);
    }
    if (read(SESSION)) {
      sync().catch(function () { /* stays local */ });
      document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') sync().catch(function () { /* next time */ }); });
    }
  }

  window.OWSSignin = { start: start, callback: callback, sync: sync, signOut: signOut, enabled: enabled, _merge: merge, _verify: verifyIdToken, redirectUri: redirectUri, SYNC_KEYS: SYNC_KEYS };

  function run() {
    if (/\/auth\/$/.test(location.pathname)) {
      var msg = document.getElementById('authmsg');
      var say = function (s) { if (msg) msg.textContent = s; };
      callback(say).catch(function (e) {
        sessionStorage.removeItem(PENDING);
        say(e.message === 'notset' ? t('notset') : t('failed') + (/^E-[A-Z0-9-]+$/.test(e.message) ? ' (' + e.message + ')' : ''));
        var a = document.getElementById('authback'); if (a) { a.hidden = false; a.textContent = t('back'); }
      });
      return;
    }
    draw();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
