"""The interest form of the Join page (frontends/home/join.html, #form; 2026-12-28) and the language of a plain address.

The form is short: name, email, what a person would like to help with, what they would like to do and why, who they
know here or how they found the group, and a link if they have one. The answers go as one note to the store of the Feedback button. In these tests nothing leaves the machine:
the address of the store is answered by the test itself."""
import functools
import http.server
import json
import os
import re
import sys
import threading
import unittest
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import site_parts  # noqa: E402

try:
    import quiet_browser
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

CODES = ('ja', 'es', 'zh', 'fr')


def source():
    with open(os.path.join(ROOT, 'frontends', 'home', 'join.html'), encoding='utf8') as f:
        return f.read()


class Source(unittest.TestCase):
    def test_it_asks_six_things_and_no_more(self):
        s = source()
        names = list(dict.fromkeys(re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="(\w+)"', s)))
        self.assertEqual(names, ['name', 'email', 'help_with', 'what_and_why', 'found_us', 'link', 'website'])  # website: the field no person sees
        self.assertEqual(names[:6] + ['page_lang'], list(site_parts.INTEREST_FIELDS))
        self.assertEqual(re.findall(r'name="help_with" value="(\w+)"', s), ['design', 'code', 'languages', 'testing', 'other'])
        self.assertIn('id="in-send">I\'m interested</button>', s)

    def test_it_says_what_it_is_and_promises_nothing(self):
        form = source().split('<h2 id="form">', 1)[1].split('<h2 id="feedback">', 1)[0]
        self.assertIn('This is volunteer work, and it is not paid.', form)
        self.assertIn('They are read privately by the project lead and are not published.', form)
        self.assertIn('People are chosen after a call and start with one small task. Sending this form does not promise a role.', form)
        self.assertLess(form.index('could put you or anyone else in danger'), form.index('<form'))
        for word in ('intern', 'spot', 'within', 'days', 'soon', 'church', 'faith', 'Apply'):
            self.assertNotIn(word, form, word)

    def test_every_string_has_all_five_languages(self):
        s = source()
        form = s.split('<h2 id="form">', 1)[1].split('<h2 id="feedback">', 1)[0]
        form = re.sub(r'<p class="in-web".*?</p>', '', form)
        shown = {re.sub(r'\s+', ' ', t).strip() for t in re.findall(r'>([^<>]+)<', '>' + form + '<')} - {''}
        said = set(re.findall(r"(?:mark\(.*?, |textContent = )'([^']+)'\)?", s[s.index('<script>'):]))
        self.assertGreaterEqual(len(said), 7)
        for code in CODES:
            text = site_parts.strings(code)['text']
            for k in shown | said:
                self.assertTrue(text.get(k), (code, k))

    def test_a_wrong_store_stops_the_build(self):
        good = site_parts.feedback_config()
        self.assertEqual(site_parts.interest_store(good)['page'], 'join')
        for bad in (dict(good, endpoint=''), dict(good, endpoint='https://example.org/'), dict(good, fields={})):
            self.assertRaises(AssertionError, site_parts.interest_store, bad)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128


@unittest.skipUnless(os.path.isfile(os.path.join(SITE, 'index.html')) and sync_playwright, 'the site or Playwright is not here')
class InABrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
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

    def context(self):
        c = self.browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        self.addCleanup(c.close)
        self.sent = []

        def store(route):
            self.sent.append(urllib.parse.parse_qs(route.request.post_data or ''))
            route.fulfill(status=200, body='')
        c.route('https://**/*', lambda r: r.abort())
        c.route('https://docs.google.com/**', store)
        return c

    @staticmethod
    def lang(page):
        page.wait_for_function("() => { const c = document.documentElement.classList; return !c.contains('owstr') || c.contains('owstr-ready'); }")
        return page.evaluate('document.documentElement.lang')

    def test_an_empty_form_is_not_sent_and_says_what_is_missing(self):
        p = self.context().new_page()
        p.goto(self.url + 'join/#form')
        p.click('#in-send')
        self.assertEqual(p.locator('#in-form .ows-error').count(), 5)
        self.assertEqual(p.evaluate('document.activeElement.id'), 'in-name')
        self.assertEqual(self.sent, [])

    def test_the_answers_go_as_one_note(self):
        p = self.context().new_page()
        p.goto(self.url + 'join/?lang=es#form')
        self.assertEqual(self.lang(p), 'es')
        self.assertEqual(p.inner_text('#in-send'), 'Me interesa')
        p.fill('#in-name', 'Test Person')
        p.fill('#in-email', 'test@example.org')
        p.check('input[value="design"]')
        p.check('input[value="testing"]')
        p.fill('#in-why', 'I like clear pages.')
        p.fill('#in-found', 'A friend')
        p.fill('#in-link', 'example.org/me')
        p.click('#in-send')
        p.wait_for_selector('#in-done:visible')
        self.assertFalse(p.is_visible('#in-form'))
        self.assertEqual(len(self.sent), 1)
        f = site_parts.feedback_config()['fields']
        self.assertEqual(self.sent[0][f['message']][0], 'Interest form\nname: Test Person\nemail: test@example.org\nhelp_with: design, testing\n'
                         'what_and_why: I like clear pages.\nfound_us: A friend\nlink: https://example.org/me\npage_lang: es')
        self.assertEqual((self.sent[0][f['page']], self.sent[0][f['lang']], self.sent[0][f['contact']]), (['join'], ['es'], ['test@example.org']))

    def test_the_old_address_leads_to_the_form(self):
        p = self.context().new_page()
        for old, want in (('join/apply/', 'join/#form'), ('ja/join/apply/', 'join/?lang=ja#form')):
            p.goto(self.url + old)
            p.wait_for_url(self.url + want)

    def test_an_address_with_a_language_counts_for_the_visit_only(self):
        c = self.context()
        for folder in ('', 'workspace/', 'learn/', 'gospel-japanese/'):
            p = c.new_page()
            p.goto(self.url + folder + '?lang=fr')
            self.assertEqual(self.lang(p), 'fr', folder)
            p.goto(self.url + 'join/')           # the next page of the visit
            self.assertEqual(self.lang(p), 'fr', folder)
            self.assertEqual(p.get_attribute('link[rel="canonical"]', 'href'), site_parts.SITE_URL + 'join/')  # what a browser shares
            self.assertEqual(p.get_attribute('meta[property="og:title"]', 'content'), 'Join us | Open Scripture Systems')
            p.close()
            for plain in ('', folder):           # a new visit to the plain address
                q = c.new_page()
                q.goto(self.url + plain)
                self.assertEqual(self.lang(q), 'en', (folder, plain))
                q.close()
        p = c.new_page()
        p.goto(self.url + 'join/?lang=ja')
        self.assertEqual(self.lang(p), 'ja')
        self.assertEqual(p.get_attribute('link[rel="canonical"]', 'href'), site_parts.SITE_URL + 'join/?lang=ja')

    def test_a_language_picked_in_the_menu_is_kept(self):
        c = self.context()
        p = c.new_page()
        p.goto(self.url + 'join/')
        p.click('.owsglobe')
        p.click('.owslang-btn[data-lang="es"]')
        p.wait_for_url('**/join/?lang=es')
        p.close()
        q = c.new_page()
        q.goto(self.url)
        self.assertEqual(self.lang(q), 'es')


if __name__ == '__main__':
    unittest.main()
