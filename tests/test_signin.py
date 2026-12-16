"""The optional Sign in with YouVersion (frontends/yv/sync.js, frontends/home/auth.html, workers/ows-sync/worker.js).

Kentaro chose it on 2026-12-15 (board card yv-signin, option B): sign in only to keep progress across devices; the site
works the same without it. These tests hold the promises: openid scope only, PKCE, the registered callback addresses,
off until ?signin=1, no app key in the source, no visit counter on the auth page, and an id_token check that rejects a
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
    def test_the_preview_flag_does_nothing_on_the_live_site(self):
        # Kentaro, 2026-12-16: a remembered ?signin=1 showed an unapproved banner on his ordinary visit of the live home page.
        s = open(SYNC, encoding='utf8').read()
        body = s[s.index('function enabled()'):s.index('function enabled()') + 200]
        self.assertIn('if (!preview()) return false;', body)
        self.assertLess(body.index('if (!preview()) return false;'), body.index('localStorage'))
        self.assertIn("/^\\/staging\\//.test(location.pathname)", s)
        self.assertNotIn("className = 'ows-signin'", s)

    def test_sign_in_is_one_nav_item_and_not_a_banner(self):
        # Kentaro, 2026-12-16: "This needs to be in the Open Scripture Systems beta products, tools, projects, join us line."
        s = open(SYNC, encoding='utf8').read()
        self.assertIn("document.querySelector('.a2links')", s)
        self.assertNotIn("className = 'ows-signin'", s)
        self.assertNotIn('ows-btn-main', s)
        self.assertNotIn('optional:', s)
        for lang in ('en', 'ja', 'es', 'zh'):
            self.assertRegex(s, lang + r": \{ signin: [^\n]+ nav: '[^']+', navin: '[^']+'")
        self.assertIn("if (!enabled() ||", s)  # nothing is drawn without the ?signin=1 flag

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

    def test_off_until_asked(self):
        s = text(SYNC)
        self.assertIn("get('signin')", s)
        self.assertIn("!enabled()", s)

    def test_no_key_or_secret_in_source(self):
        for p in (SYNC, WORKER, os.path.join(ROOT, 'workers', 'ows-sync', 'wrangler.toml.example')):
            s = text(p)
            self.assertIsNone(re.search(r'[A-Za-z0-9]{32,}', s), p)
            self.assertNotIn('client_secret', s)
        self.assertIn("SYNC_URL = ''", text(SYNC))  # no store until the Worker is deployed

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
        body = re.search(r'(function merge\(local, base, remote\) \{.*?\n  \})', s, re.S).group(1)
        out = self.node(body + """
const r = [
  merge({a: '1', b: 'new here'}, {a: '1', b: 'old'}, {a: '2', b: 'old', c: '3'}),  // a: unchanged here, takes remote; b: edited here, kept; c: only remote
  merge({}, {}, {x: 'y'}),
  merge({x: 'mine'}, {}, {})];
console.log(JSON.stringify(r));
""")
        self.assertEqual(out, [{'a': '2', 'b': 'new here', 'c': '3'}, {'x': 'y'}, {'x': 'mine'}])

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


if __name__ == '__main__':
    unittest.main()
