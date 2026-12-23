"""The optional Sign in with YouVersion (frontends/yv/sync.js, frontends/home/auth.html, workers/ows-sync/worker.js).

Kentaro chose it on 2026-12-15 (board card yv-signin, option B): sign in only to keep progress across devices; the site
works the same without it. These tests hold the promises: openid scope only, PKCE, the registered callback addresses,
no app key in the source, no visit counter on the auth page, and an id_token check that rejects a
wrong issuer, audience, signature or nonce.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYNC = os.path.join(ROOT, 'frontends', 'yv', 'sync.js')
WORKER = os.path.join(ROOT, 'workers', 'ows-sync', 'worker.js')
SITE = os.path.join(ROOT, 'site')
NODE = shutil.which('node')


def text(p):
    with open(p, encoding='utf8') as f:
        return f.read()


class Source(unittest.TestCase):
    def test_sign_in_is_on_for_every_visitor(self):
        # Kentaro, 2026-12-23 (board card oss-site-19, A): "turn it on for the live site". No flag and no staging-only gate is left.
        s = text(SYNC)
        for gone in ('preview()', 'enabled()', "get('signin')", 'ows-signin'):
            self.assertNotIn(gone, s)

    def test_sign_in_is_one_nav_item_and_not_a_banner(self):
        # Kentaro, 2026-12-16: "This needs to be in the Open Scripture Systems beta products, tools, projects, join us line."
        s = open(SYNC, encoding='utf8').read()
        self.assertIn("document.querySelector('.a2links')", s)
        self.assertNotIn("className = 'ows-signin'", s)
        self.assertNotIn('ows-btn-main', s)
        self.assertNotIn('optional:', s)
        for lang in ('en', 'ja', 'es', 'zh'):
            self.assertRegex(s, lang + r": \{ signin: [^\n]+ nav: '[^']+', navin: '[^']+'")

    def test_the_browser_checks_claims_and_does_not_fetch_the_jwks(self):
        s = open(SYNC, encoding='utf8').read()
        self.assertNotIn('jwks.json', s)  # YouVersion's JWKS sends no CORS header; the progress store checks the signature
        for need in ("claims.iss !== ISSUER", "E-AUDIENCE", "E-EXPIRED", "E-NONCE", "E-STATE", "E-EXCHANGE-"):
            self.assertIn(need, s)

    def test_sign_in_explains_itself_first(self):
        """Kentaro, 2026-12-16: "How do I know that everything is saved? ... What exactly are we saving". The nav item
        opens the page that says what is saved before anyone goes to YouVersion, and the signed-in menu starts with
        the state right now, which never says "saved" while there is no store to save to."""
        s = text(SYNC)
        self.assertIn("location.assign(root() + 'signin/')", s)
        self.assertIn("menu.appendChild(line(note || status() || t('signin')))", s)
        self.assertIn("if (!SYNC_URL) return t('off');", s)
        page = text(os.path.join(ROOT, 'frontends', 'home', 'signin.html'))
        for k in ('h', 'lede', 'savedh', 's1', 's2', 's3', 's4', 'noth', 'n1', 'n2', 'n3', 'del', 'go', 'back'):
            self.assertIn('data-si="%s"' % k, page)
        self.assertLess(page.index('id="si-go"'), page.index('<h2'), 'the one action comes before the lists')
        for lang in ('en', 'ja', 'es', 'zh'):
            block = s[s.index('    %s: { signin:' % lang):]
            block = block[:block.index('goback:') + 8]
            for k in ('off:', 'on:', 'pre:', 's1:', 's4:', 'n1:', 'n3:', 'dele:', 'go:', 'goback:'):
                self.assertIn(k, block, '%s lacks %s' % (lang, k))

    def test_openid_scope_only_and_pkce(self):
        s = text(SYNC)
        self.assertIn("scope: 'openid'", s)
        for other in ('profile', 'email', 'read_notes', 'write_notes', 'requested_permissions', 'highlights'):
            self.assertNotIn("'%s'" % other, s, other)
        self.assertIn("code_challenge_method: 'S256'", s)
        self.assertIn("'SHA-256'", s)

    def test_callback_addresses_match_the_portal(self):
        """The YouVersion portal holds <site>/auth/ and <site>/staging/auth/ (set 2026-12-15)."""
        s = text(SYNC)
        self.assertIn("return root() + 'auth/'", s)
        self.assertIn("'/staging/'", s)

    def test_the_page_says_what_is_stored(self):
        """Each saved key has its words on the sign-in page: the notes in Gospelingo are named, and the Study Workspace, whose
        keys (ws.*) are not saved, is not."""
        s = text(SYNC)
        keys = json.loads(re.search(r'SYNC_KEYS = (\[[^\]]*\])', s).group(1).replace("'", '"'))
        self.assertFalse([k for k in keys if k.startswith('ws.')])
        page = text(os.path.join(ROOT, 'frontends', 'home', 'signin.html'))
        self.assertIn('the notes you write in them', page)
        self.assertIn('Word Wheel', page)
        self.assertNotIn('workspace', page)
        self.assertEqual(s.count(' gone: "'), 5)  # en, ja, es, zh, fr

    def test_no_key_or_secret_in_source(self):
        for p in (SYNC, WORKER, os.path.join(ROOT, 'workers', 'ows-sync', 'wrangler.toml.example')):
            s = text(p)
            self.assertIsNone(re.search(r'[A-Za-z0-9]{32,}', s), p)
            self.assertNotIn('client_secret', s)
        self.assertIn("SYNC_URL = 'https://ows-sync.open-scripture-systems.workers.dev'", text(SYNC))  # the deployed Worker

    def test_only_own_progress_is_synced(self):
        s = text(SYNC)
        keys = json.loads(re.search(r'SYNC_KEYS = (\[[^\]]*\])', s).group(1).replace("'", '"'))
        self.assertIn('ows-learn', keys)
        self.assertFalse([k for k in keys if 'review' in k or 'check' in k], keys)

    def test_worker_checks_the_token(self):
        s = text(WORKER)
        for need in ("claims.iss !== ISSUER", "aud.includes(appKey)", "head.alg !== 'RS256'", 'claims.exp', 'MAX_BYTES'):
            self.assertIn(need, s)
        self.assertIn("const ORIGINS = ['https://open-scripture-systems.github.io']", s)


@unittest.skipUnless(os.path.exists(os.path.join(SITE, 'auth', 'index.html')), 'site/ not built')
class Built(unittest.TestCase):
    def test_auth_page(self):
        s = text(os.path.join(SITE, 'auth', 'index.html'))
        self.assertIn('yv/yv.js', s)  # so site_parts.add_beacon leaves it alone: its address carries sign-in codes
        self.assertNotIn('cloudflareinsights', s)
        self.assertIn('noindex', s)
        self.assertIn('yv/sync.js', s)
        self.assertTrue(os.path.exists(os.path.join(SITE, 'yv', 'sync.js')))

    def test_signin_page(self):
        s = text(os.path.join(SITE, 'signin', 'index.html'))
        self.assertIn('noindex', s)
        self.assertIn('id="si-go"', s)
        self.assertIn('id="si-status"', s)
        self.assertEqual(s.count('yv/sync.js'), 1)

    def test_every_page_has_the_script_once(self):
        s = text(os.path.join(SITE, 'index.html'))
        self.assertEqual(s.count('yv/sync.js'), 1)


@unittest.skipUnless(NODE, 'node not installed')
class Logic(unittest.TestCase):
    def node(self, src):
        d = tempfile.mkdtemp()
        try:
            shutil.copy(WORKER, os.path.join(d, 'worker.mjs'))
            with open(os.path.join(d, 't.mjs'), 'w') as f:
                f.write(src)
            r = subprocess.run([NODE, os.path.join(d, 't.mjs')], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            return json.loads(r.stdout)
        finally:
            shutil.rmtree(d)

    def test_merge(self):
        s = text(SYNC).replace('\n', '\n')
        body = re.search(r'(function merge\(local, base, remote\) \{.*?\n  function mergeLearn\(.*?\n  \})', s, re.S).group(1)
        out = self.node(body + """
const r = [
  merge({a: '1', b: 'new here'}, {a: '1', b: 'old'}, {a: '2', b: 'old', c: '3'}),  // a: unchanged here, takes remote; b: edited here, kept; c: only remote
  merge({}, {}, {x: 'y'}),
  merge({x: 'mine'}, {}, {})];
console.log(JSON.stringify(r));
""")
        self.assertEqual(out, [{'a': '2', 'b': 'new here', 'c': '3'}, {'x': 'y'}, {'x': 'mine'}])

    def test_second_device_keeps_the_first_devices_progress(self):
        # Device A saved its lessons and reader place. Device B is a new browser that wrote its own defaults on its
        # first visit, then signs in: its first sync has no base, so the store wins and A's progress survives.
        s = text(SYNC)
        body = re.search(r'(function merge\(local, base, remote\) \{.*?\n  function mergeLearn\(.*?\n  \})', s, re.S).group(1)
        out = self.node(body + """
const saved = {'ows-learn': 'A lessons', 'reader-at': 'Jhn.3', 'ows-lang': 'ja'};
const b = merge({'ows-lang': 'en', 'reader-at': 'Jhn.1', 'reader-opts': 'defaults'}, null, saved);
const b2 = merge(b, b, Object.assign({}, b, {'ows-learn': 'A lessons, one more'}));  // later: A adds a lesson
console.log(JSON.stringify([b, b2]));
""")
        self.assertEqual(out[0], {'ows-learn': 'A lessons', 'reader-at': 'Jhn.3', 'ows-lang': 'ja', 'reader-opts': 'defaults'})
        self.assertEqual(out[1]['ows-learn'], 'A lessons, one more')

    def test_lessons_from_both_devices_are_joined(self):
        # Kentaro, 2026-12-18 ("Build it"): on first sign-in, local Gospelingo progress joins the account's, newer wins per lesson.
        s = text(SYNC)
        body = re.search(r'(function merge\(local, base, remote\) \{.*?\n  function mergeLearn\(.*?\n  \})', s, re.S).group(1)
        out = self.node(body + """
const here = {v: 1, setup: {from: 'en'}, done: {r1: true}, items: {w1: {step: 1, due: 100}, w2: {step: 2, due: 500, f: {lr: 400}}}, days: {d1: 1}, notes: {n1: 'here'}};
const saved = {v: 1, setup: {from: 'ja'}, done: {r2: true}, items: {w1: {step: 3, due: 300}, w2: {step: 0, due: 900, f: {lr: 200}}}, days: {d2: 1}, notes: {n1: 'saved', n2: 's'}};
const first = JSON.parse(merge({'ows-learn': JSON.stringify(here)}, null, {'ows-learn': JSON.stringify(saved)})['ows-learn']);
const base = {'ows-learn': JSON.stringify({v: 1, done: {}, items: {}, days: {}, notes: {}})};
const later = JSON.parse(merge({'ows-learn': JSON.stringify(here)}, base, {'ows-learn': JSON.stringify(saved)})['ows-learn']);
console.log(JSON.stringify([first, later]));
""")
        first, later = out
        for o in (first, later):
            self.assertEqual(o['done'], {'r1': True, 'r2': True})  # a lesson done on either device stays done
            self.assertEqual(o['items']['w1']['step'], 3)  # the later due date wins
            self.assertEqual(o['items']['w2']['step'], 2)  # the later review time wins
        self.assertEqual(first['days'], {'d1': 1, 'd2': 1})
        self.assertEqual((first['setup']['from'], first['notes']['n1']), ('ja', 'saved'))  # first sync: the store's settings
        self.assertEqual((later['setup']['from'], later['notes']['n1']), ('en', 'here'))  # later: this device's edit

    def test_a_deletion_on_one_device_holds_on_the_others(self):
        # Device B saved before; the record was then deleted on device A. B's next visit must not send its copy back.
        # A device that never saved (no base) starts a record as before.
        out = self.node(r"""
import fs from 'node:fs';
const src = fs.readFileSync(%s, 'utf8');
async function visit(base) {
  const kept = { 'ows-learn': 'L', 'ows-yv-session': JSON.stringify({ sub: 'u', id_token: 'x.y.z', exp: Date.now() / 1000 + 600 }) }, calls = [];
  if (base) kept['ows-yv-base'] = JSON.stringify(base);
  const localStorage = { getItem: (k) => k in kept ? kept[k] : null, setItem: (k, v) => { kept[k] = String(v); }, removeItem: (k) => { delete kept[k]; } };
  const window = {}, document = { readyState: 'loading', addEventListener() {}, documentElement: { lang: 'en' } };
  const fetch = async (u, o) => { calls.push(o.method || 'GET'); return o.method === 'PUT' ? { ok: true, status: 204 } : { ok: false, status: 404 }; };
  new Function('window', 'document', 'localStorage', 'fetch', 'location', src)(window, document, localStorage, fetch, { pathname: '/learn/', origin: 'https://x' });
  const run = () => window.OWSSignin.sync().then((r) => r.how, (e) => e.message);
  const first = await run();
  const after = { first, calls: calls.slice(), session: 'ows-yv-session' in kept, learn: kept['ows-learn'], err: kept['ows-yv-saveerr'] || null };
  await run();
  return { ...after, err2: kept['ows-yv-saveerr'] || null, calls2: calls.length };
}
console.log(JSON.stringify([await visit({ 'ows-learn': 'L' }), await visit(null)]));
""" % json.dumps(SYNC))
        deleted, new = out
        self.assertEqual((deleted['first'], deleted['calls'], deleted['session'], deleted['learn']), ('gone', ['GET'], False, 'L'))
        self.assertEqual((deleted['err'], deleted['err2'], deleted['calls2']), ('gone', 'gone', 1))
        self.assertEqual((new['first'], new['calls'], new['session']), ('saved', ['GET', 'PUT'], True))

    def test_token_check(self):
        out = self.node("""
import { verify } from './worker.mjs';
const b64 = (u8) => Buffer.from(u8).toString('base64url');
const kp = await crypto.subtle.generateKey({name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1,0,1]), hash: 'SHA-256'}, true, ['sign', 'verify']);
const pub = await crypto.subtle.exportKey('jwk', kp.publicKey);
globalThis.fetch = async () => ({ ok: true, json: async () => ({ keys: [{ ...pub, kid: 'k1' }] }) });
async function token(claims, kid = 'k1', key = kp.privateKey) {
  const h = b64(Buffer.from(JSON.stringify({alg: 'RS256', kid}))), p = b64(Buffer.from(JSON.stringify(claims)));
  const sig = await crypto.subtle.sign('RSASSA-PKCS1-v1_5', key, new TextEncoder().encode(h + '.' + p));
  return h + '.' + p + '.' + b64(new Uint8Array(sig));
}
const now = Math.floor(Date.now() / 1000), good = { iss: 'https://api.youversion.com/auth/token', aud: 'APP', sub: 'u1', exp: now + 600 };
const other = await crypto.subtle.generateKey({name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1,0,1]), hash: 'SHA-256'}, true, ['sign', 'verify']);
const cases = {
  good: await token(good), issuer: await token({...good, iss: 'https://evil.example'}), audience: await token({...good, aud: 'OTHER'}),
  expired: await token({...good, exp: now - 3600}), signature: await token(good, 'k1', other.privateKey), kid: await token(good, 'k2') };
const out = {};
for (const [k, t] of Object.entries(cases)) { try { out[k] = (await verify(t, 'APP')).sub; } catch (e) { out[k] = 'rejected:' + e.message; } }
console.log(JSON.stringify(out));
""")
        self.assertEqual(out, {'good': 'u1', 'issuer': 'rejected:issuer', 'audience': 'rejected:audience', 'expired': 'rejected:expired',
                               'signature': 'rejected:signature', 'kid': 'rejected:kid'})


    def test_store_round_trip(self):
        # The Worker's fetch with an in-memory D1 and a stubbed JWKS fetch: a forged or expired token gets 401, PUT
        # then GET gives the record back, keys outside the saved list and non-string values are refused, DELETE removes
        # it, and two readers never see each other's record.
        out = self.node("""
import worker from './worker.mjs';
const b64 = (u8) => Buffer.from(u8).toString('base64url');
const gen = () => crypto.subtle.generateKey({name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1,0,1]), hash: 'SHA-256'}, true, ['sign', 'verify']);
const kp = await gen(), other = await gen();
const pub = await crypto.subtle.exportKey('jwk', kp.publicKey);
globalThis.fetch = async () => ({ ok: true, json: async () => ({ keys: [{ ...pub, kid: 'k1' }] }) });
async function token(claims, key = kp.privateKey) {
  const h = b64(Buffer.from(JSON.stringify({alg: 'RS256', kid: 'k1'}))), p = b64(Buffer.from(JSON.stringify(claims)));
  const sig = await crypto.subtle.sign('RSASSA-PKCS1-v1_5', key, new TextEncoder().encode(h + '.' + p));
  return h + '.' + p + '.' + b64(new Uint8Array(sig));
}
const rows = new Map();
const DB = { prepare(sql) { return { bind(...a) { return {
  first: async () => rows.has(a[0]) ? { body: rows.get(a[0]) } : null,
  run: async () => { if (/^INSERT/.test(sql)) rows.set(a[0], a[1]); else if (/^DELETE/.test(sql)) rows.delete(a[0]); return {}; } }; } }; } };
const env = { APP_KEY: 'APP', DB };
const now = Math.floor(Date.now() / 1000), base = { iss: 'https://api.youversion.com/auth/token', aud: 'APP', exp: now + 600 };
const A = await token({ ...base, sub: 'a', yvp_id: 'a' }), B = await token({ ...base, sub: 'b', yvp_id: 'b' });
const call = async (method, tok, body) => { const r = await worker.fetch(new Request('https://x.workers.dev/v1/state', { method, headers: { Authorization: 'Bearer ' + tok, Origin: 'https://open-scripture-systems.github.io', 'Content-Type': 'application/json' }, body }), env); return [r.status, method === 'GET' && r.status === 200 ? (await r.json()).keys : null]; };
const out = {
  forged: (await call('GET', await token({ ...base, sub: 'a' }, other.privateKey)))[0],
  expired: (await call('GET', await token({ ...base, sub: 'a', exp: now - 3600 })))[0],
  none: (await call('GET', A))[0],
  put: (await call('PUT', A, JSON.stringify({ v: 1, keys: { 'ows-learn': 'L', 'reader-at': 'Jhn.3' } })))[0],
  get: await call('GET', A),
  other_reader: (await call('GET', B))[0],
  unknown_key: (await call('PUT', A, JSON.stringify({ v: 1, keys: { 'secret': 'x' } })))[0],
  not_string: (await call('PUT', A, JSON.stringify({ v: 1, keys: { 'ows-learn': 5 } })))[0],
  del: (await call('DELETE', A))[0],
  after_delete: (await call('GET', A))[0] };
console.log(JSON.stringify(out));
""")
        self.assertEqual(out, {'forged': 401, 'expired': 401, 'none': 404, 'put': 204, 'get': [200, {'ows-learn': 'L', 'reader-at': 'Jhn.3'}],
                               'other_reader': 404, 'unknown_key': 400, 'not_string': 400, 'del': 204, 'after_delete': 404})

    def test_store_and_page_list_the_same_keys(self):
        w = re.search(r"const KEYS = (\[[^\]]*\])", text(WORKER)).group(1)
        c = re.search(r"var SYNC_KEYS = (\[[^\]]*\])", text(SYNC)).group(1)
        self.assertEqual(json.loads(w.replace("'", '"')), json.loads(c.replace("'", '"')))

if __name__ == '__main__':
    unittest.main()
