"""Page visits are counted with Cloudflare Web Analytics (Kentaro, 2026-12-15: free, no cookies, no banner), and the
pages say so. The copy and the beacon go out together: a release whose pages say visits are counted must carry the
beacon, so this fails while frontends/analytics.json has no site token."""
import json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import site_parts  # noqa: E402

SITE = os.path.join(ROOT, 'site')


class Analytics(unittest.TestCase):
    def test_the_pages_that_say_visits_are_counted_carry_the_token(self):
        self.assertIn('Cloudflare Web Analytics', site_parts.NO_DATA)
        self.assertTrue(site_parts.analytics_token(), 'the footer says visits are counted: put the Cloudflare site token in '
                        'frontends/analytics.json (Web Analytics > Manage site) before this ships')

    def test_the_beacon_goes_once_before_the_end_of_a_page_and_never_on_a_redirect(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, 'a', 'index.html')
            stub = os.path.join(tmp, 'b', 'index.html')
            os.makedirs(os.path.dirname(page)); os.makedirs(os.path.dirname(stub))
            open(page, 'w').write('<!doctype html><html><head></head><body><p>x</p></body></html>')
            bare = os.path.join(tmp, 'c', 'index.html'); os.makedirs(os.path.dirname(bare))
            open(bare, 'w').write('<!doctype html><html lang="en"><title>c</title><p>no closing tags')
            open(stub, 'w').write('<!doctype html><html><head><script>location.replace("../a/")</script></head><body></body></html>')
            yv = os.path.join(tmp, 'reader', 'index.html'); os.makedirs(os.path.dirname(yv))
            open(yv, 'w').write('<!doctype html><html><head><script src="../yv/yv.js"></script></head><body><p>x</p></body></html>')
            real = site_parts.analytics_token
            site_parts.analytics_token = lambda: 'abc123'
            try:
                self.assertEqual(site_parts.add_beacon(tmp), 2)
                self.assertEqual(site_parts.add_beacon(tmp), 0)  # a second build pass adds nothing
            finally:
                site_parts.analytics_token = real
            s = open(page).read()
            self.assertEqual(s.count('static.cloudflareinsights.com/beacon.min.js'), 1)
            self.assertIn('data-cf-beacon=\'{"token": "abc123"}\'></script>\n</body>', s)
            self.assertNotIn('cloudflareinsights', open(stub).read())
            self.assertEqual(open(bare).read().count('beacon.min.js'), 1)
            self.assertNotIn('cloudflareinsights', open(yv).read())  # no analytics where YouVersion text is shown

    @unittest.skipUnless(os.path.isdir(SITE), 'needs the built site (make pages)')
    def test_every_page_a_person_reads_has_the_beacon_once(self):
        if not site_parts.analytics_token():
            self.skipTest('no site token yet')
        missing = []
        for d, _, files in os.walk(SITE):
            for name in files:
                if name.endswith('.html'):
                    s = open(os.path.join(d, name), encoding='utf8').read()
                    if '<html' in s[:500].lower() and not ('location.replace(' in s[:3000] and len(s) < 4000) and site_parts.YV_SCRIPT not in s and s.count('beacon.min.js') != 1:
                        missing.append(os.path.relpath(os.path.join(d, name), SITE))
        self.assertFalse(missing, missing[:10])
        reader = open(os.path.join(SITE, 'reader', 'index.html'), encoding='utf8').read()
        self.assertNotIn('beacon.min.js', reader)

    def test_no_page_still_says_there_is_no_analytics(self):
        old = ('no analytics', 'sin analíticas', '没有统计分析', "pas de mesure d'audience", 'アクセス解析もありません', 'no tracking of its own')
        found = []
        for d in ('frontends', 'scripts'):
            for base, _, files in os.walk(os.path.join(ROOT, d)):
                for name in files:
                    if name.endswith(('.html', '.json', '.py', '.js')):
                        s = open(os.path.join(base, name), encoding='utf8', errors='ignore').read()
                        found += ['%s: %s' % (name, o) for o in old if o in s]
        self.assertFalse(found, found)


if __name__ == '__main__':
    unittest.main()
