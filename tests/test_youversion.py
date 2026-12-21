"""Guards for YouVersion Platform text (frontends/yv/yv.js): run-time fetch only, approved versions only, attribution
always, no app key in any file, and no AI path that can reach it. The rules come from the Platform terms and each
version's licence; yv.js lists them."""
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YV = os.path.join(ROOT, 'frontends', 'yv')
FIELDS = {'id', 'abbreviation', 'title', 'language', 'licence', 'books'}  # metadata only, never passage text
BLOCKED_LICENCES = {'Biblica'}  # Biblica needs its written approval first (Lockman is in since its URL notice, 2026-12-15)


def tracked():
    out = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split('\n')
    return [f for f in out if f and os.path.isfile(os.path.join(ROOT, f))]


def text(path):
    try:
        with open(path, encoding='utf8') as f:
            return f.read()
    except (UnicodeDecodeError, OSError):
        return ''


class YouVersionGuards(unittest.TestCase):
    def test_only_approved_versions(self):
        cfg = json.load(open(os.path.join(YV, 'versions.json'), encoding='utf8'))
        vs = cfg['versions']
        self.assertGreater(len(vs), 0)
        for v in vs:
            self.assertEqual(set(v), FIELDS, v)
            self.assertNotIn(v['licence'], BLOCKED_LICENCES, v)
            self.assertTrue(all(len(str(x)) < 200 for x in v.values()), v)
        self.assertEqual({v['id'] for v in vs} & set(cfg['excluded_ids']), set(), 'Biblica versions are left out')
        self.assertIn(83, cfg['excluded_ids'], 'the Japanese Contemporary Bible (Biblica) waits on Biblica approval')

    def test_publisher_links(self):
        """Lockman text always carries a clickable lockman.org link (its licence); Biblica gets its link when approved."""
        s = text(os.path.join(YV, 'yv.js'))
        self.assertIn("'Lockman': ['https://www.lockman.org/'", s)
        self.assertIn("'Biblica': ['https://www.biblica.com/', 'Biblica']", s)

    def test_yv_js_has_no_key_and_no_text(self):
        s = text(os.path.join(YV, 'yv.js'))
        self.assertNotRegex(s, r'X-YVP-App-Key[\'"]?\]?\s*[:=]\s*[\'"][A-Za-z0-9]', 'no key literal')
        self.assertNotRegex(s, r'app_key=[A-Za-z0-9]{8,}', 'no key literal in a URL')
        self.assertIn('YV.attribution', s)
        self.assertIn('provider: null', s, 'the public file sets no key provider')
        self.assertNotRegex(s, r"textContent\s*=\s*'[^']*(YouVersion|Bible App)", 'no YouVersion or Bible App name in text a reader sees')

    def test_no_key_literal_in_any_file(self):
        """No tracked file or built page carries a key in either form the API takes: the X-YVP-App-Key header with a
        literal value, or the fonts stylesheet URL with ?app_key=<literal>."""
        pats = [re.compile(r'X-YVP-App-Key[\'"]?\]?\s*[:=]\s*[\'"][A-Za-z0-9_-]{8,}'), re.compile(r'[?&]app_key=[A-Za-z0-9_-]{8,}')]
        files = [os.path.join(ROOT, f) for f in tracked() if f != 'tests/test_youversion.py']
        for dp, _, fs in os.walk(os.path.join(ROOT, 'site')):
            files += [os.path.join(dp, f) for f in fs if f.endswith(('.html', '.js', '.json', '.css'))]
        hits = [os.path.relpath(f, ROOT) for f in files if any(p.search(text(f)) for p in pats)]
        self.assertEqual(hits, [])

    def test_no_app_key_anywhere(self):
        """The real key, when this Mac has it in the Keychain, appears in no tracked file and nowhere in site/."""
        try:
            key = subprocess.run(['security', 'find-generic-password', '-a', 'open-scripture-systems', '-s',
                                  'youversion-platform-app-key', '-w'], capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            key = ''
        if not key:
            self.skipTest('no YouVersion key on this machine')
        files = [os.path.join(ROOT, f) for f in tracked()]
        site = os.path.join(ROOT, 'site')
        for dp, _, fs in os.walk(site):
            files += [os.path.join(dp, f) for f in fs if f.endswith(('.html', '.js', '.json', '.css', '.txt', '.xml'))]
        hits = [os.path.relpath(f, ROOT) for f in files if key in text(f)]
        self.assertEqual(hits, [], 'the YouVersion app key must not be in any file')

    def test_no_ai_path_reaches_youversion(self):
        """Nothing under mts/ (the translation system), and no file that calls a language model, mentions yv.js or the API."""
        bad = []
        for f in tracked():
            if f.startswith(('frontends/yv/', 'tests/test_youversion.py', 'scripts/yv_dev_proxy.py')) or not f.endswith(('.py', '.js', '.mjs', '.html', '.sh')):
                continue
            s = text(os.path.join(ROOT, f))
            if 'yv.js' not in s and 'api.youversion.com' not in s:
                continue
            if f.startswith('mts/') or re.search(r'anthropic|openai|ollama|embedding', s, re.I):
                bad.append(f)
        self.assertEqual(bad, [])

    def test_pages_using_yv_show_attribution(self):
        """Any page that loads yv.js draws passages through YV.render (which always adds the attribution) and never
        writes YouVersion content by hand."""
        for f in tracked():
            if f.startswith('frontends/yv/') or not f.endswith(('.html', '.js')):
                continue
            s = text(os.path.join(ROOT, f))
            if f == 'frontends/home/auth.html':
                # the sign-in return page loads yv.js only for the app key and draws no passages
                self.assertNotIn('YV.passage(', s, f)
                continue
            if 'yv.js' in s:
                self.assertIn('YV.render', s, f)
                self.assertNotIn('YV.passage(', s, f + ' must not draw passages without YV.render')

    def test_deploy_fills_the_key_only_from_the_secret(self):
        """The built config holds the placeholder, and the Pages workflow fills it from secrets.YVP_APP_KEY in the copy
        it deploys, so no commit in either repo ever holds the key."""
        import sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import ship_site
        self.assertIn('secrets.YVP_APP_KEY', ship_site.PAGES_WORKFLOW)
        self.assertIn('__OWS_YVP_APP_KEY__', ship_site.PAGES_WORKFLOW)
        self.assertIn('actions/deploy-pages', ship_site.PAGES_WORKFLOW)
        self.assertIn('OSS pages deploy', ship_site.PAGES_RUN)
        cfg = os.path.join(ROOT, 'site', 'yv', 'config.js')
        if os.path.exists(cfg):
            self.assertIn("'__OWS_YVP_APP_KEY__'", text(cfg))

    def test_no_youversion_text_in_the_build(self):
        """The built site holds no YouVersion API answer (a passage JSON has "content" next to a USFM "id" and a
        "reference"); passage text may only arrive in a reader's browser."""
        site = os.path.join(ROOT, 'site')
        if not os.path.isdir(site):
            self.skipTest('site/ not built')
        pat = re.compile(r'"id"\s*:\s*"[1-3A-Z]{3}\.\d+[^"]*"\s*,\s*"content"\s*:')
        hits = []
        for dp, _, fs in os.walk(site):
            for f in fs:
                if f.endswith('.json') and pat.search(text(os.path.join(dp, f))):
                    hits.append(os.path.relpath(os.path.join(dp, f), ROOT))
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main()
