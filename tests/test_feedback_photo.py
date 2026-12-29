"""The photo of the Feedback button (frontends/feedback-photo/photo.js) and the lines that go under every note.

In these tests nothing leaves the machine: the form's address and the photo's store are answered by the test itself."""
import base64
import functools
import json
import os
import re
import sys
import threading
import unittest
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
sys.path[:0] = [os.path.join(ROOT, 'scripts'), os.path.join(ROOT, 'tests')]
import site_parts  # noqa: E402
from test_join_interest import Quiet, Server, sync_playwright  # noqa: E402

PHOTO = os.path.join(ROOT, 'frontends', 'feedback-photo', 'photo.js')
STORE = 'https://photo-store.example/'


def conf(html):
    return json.loads(re.search(r'var CFG = (\{.*?\}), root', html).group(1))


class Source(unittest.TestCase):
    def test_no_store_no_photo(self):
        self.assertEqual(site_parts.feedback_config()['photo'], '')
        self.assertIs(conf(site_parts.feedback('reader'))['shot'], False)
        self.assertIs(conf(site_parts.feedback('reader', True))['shot'], True)

    def test_the_box_is_off_and_covering_is_on(self):
        self.assertIn('id="owsfb-s">', site_parts.FEEDBACK)
        self.assertIn('id="owsfb-v" checked>', site_parts.FEEDBACK)

    def test_it_draws_the_page_and_never_asks_for_the_screen(self):
        with open(PHOTO, encoding='utf8') as f:
            src = f.read()
        self.assertNotIn('getDisplayMedia', src + site_parts.FEEDBACK)
        self.assertNotIn('fetch(', src)
        for part in ('.nmark', '.vlist', 'hl-', '.gans', '.ghand-who', 'textarea', '.yv-passage'):
            self.assertIn(part, src)

    def test_the_panel_says_what_goes_with_a_note(self):
        for word in ('address', 'passage', 'screen', 'browser'):
            self.assertIn(word, site_parts.FEEDBACK_EN['priv'])


@unittest.skipUnless(os.path.isfile(os.path.join(SITE, 'feedback-photo', 'photo.js')) and sync_playwright, 'the site or Playwright is not here')
class InABrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import quiet_browser
        cls.srv = Server(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = 'http://127.0.0.1:%d/' % cls.srv.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = quiet_browser.launch(cls.pw)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()

    def open(self, path, keeps=True):
        """A page with the photo switched on, as a build with a store would have it."""
        c = self.browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        self.addCleanup(c.close)
        self.notes, self.photos, self.asked = [], [], []

        def page(route):
            r = route.fetch()
            route.fulfill(response=r, body=re.sub(r'"photo": "", "shot": \w+', '"photo": "%s", "shot": true' % STORE, r.text()))

        def note(route):
            self.notes.append(urllib.parse.parse_qs(route.request.post_data or ''))
            route.fulfill(status=200, body='')

        def photo(route):
            self.photos.append(json.loads(route.request.post_data))
            route.fulfill(status=200 if keeps else 500, headers={'access-control-allow-origin': '*'}, content_type='application/json', body='{"ok": true}' if keeps else '{}')
        c.route('https://**/*', lambda r: r.abort())
        c.route('https://docs.google.com/**', note)
        c.route(STORE + '**', photo)
        c.route(re.compile(re.escape(self.url) + r'([\w-]+/)?(\?.*)?$'), page)
        p = c.new_page()
        p.on('request', lambda r: self.asked.append(r.url))
        p.goto(self.url + path)
        p.click('.owsfb-btn')
        return p

    def message(self):
        return self.notes[0][site_parts.feedback_config()['fields']['message']][0]

    def test_a_note_without_a_photo_loads_nothing_and_keeps_private_addresses_here(self):
        p = self.open('sources/?lang=en&secret=abc#study=my-own-words')
        p.fill('#owsfb-m', 'A mistake')
        p.click('.owsfb .send')
        p.wait_for_function("() => document.querySelector('.owsfb .msg').textContent.startsWith('Sent')")
        self.assertFalse([u for u in self.asked if 'feedback-photo' in u])
        self.assertTrue(self.message().startswith('A mistake\n\n---\nAddress: ' + self.url + 'sources/?lang=en\nScreen: 390 x 844'), self.message())
        self.assertNotIn('my-own-words', self.message())
        self.assertNotIn('secret', self.message())
        self.assertEqual(self.photos, [])

    def test_the_photo_is_shown_and_can_be_removed(self):
        p = self.open('sources/')
        self.assertFalse(p.is_checked('#owsfb-s'))
        p.check('#owsfb-s')
        p.wait_for_selector('.owsfb .got img[src^="data:image/jpeg"]:visible')
        self.assertFalse(p.evaluate("document.documentElement.className.includes('ows-shot')"))
        p.click('.owsfb .drop')
        self.assertFalse(p.is_checked('#owsfb-s'))
        p.fill('#owsfb-m', 'No photo')
        p.click('.owsfb .send')
        p.wait_for_function("() => document.querySelector('.owsfb .msg').textContent.startsWith('Sent')")
        self.assertEqual(self.photos, [])
        self.assertNotIn('Photo:', self.message())

    def test_the_photo_and_the_note_carry_the_same_name(self):
        p = self.open('sources/')
        p.fill('#owsfb-m', 'See here')
        p.check('#owsfb-s')
        p.wait_for_selector('.owsfb .got img:visible')
        p.click('.owsfb .send')
        p.wait_for_function("() => document.querySelector('.owsfb .msg').textContent.startsWith('Sent')")
        self.assertEqual(len(self.photos), 1)
        self.assertRegex(self.photos[0]['id'], r'^[0-9a-f]{16}$')
        self.assertTrue(self.message().endswith('\nPhoto: ' + self.photos[0]['id']))
        raw = base64.b64decode(self.photos[0]['jpeg'])
        self.assertEqual(raw[:3], b'\xff\xd8\xff')
        self.assertLess(len(raw), 1000001)

    def test_a_photo_that_is_not_kept_is_not_called_sent(self):
        p = self.open('sources/', keeps=False)
        p.fill('#owsfb-m', 'See here')
        p.check('#owsfb-s')
        p.wait_for_selector('.owsfb .got img:visible')
        p.click('.owsfb .send')
        p.wait_for_function("() => /photo was not/.test(document.querySelector('.owsfb .msg').textContent)")
        self.assertTrue(self.message().endswith('\nPhoto: not saved'))


if __name__ == '__main__':
    unittest.main()
