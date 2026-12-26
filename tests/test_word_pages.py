"""The Open Concordance (words/): its data is the workspace's word links turned round, so a rendering must stand in its verse
where the file says, every word has an address with a preview, and the page finds a word however it is typed."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import word_pages as wp  # noqa: E402

SITE = os.path.join(ROOT, 'site', 'words')
DATA = os.path.join(SITE, 'data')
TEXTS = os.path.join(ROOT, 'site', 'workspace', 'data', 't')
BUILT = os.path.exists(os.path.join(DATA, 'about.json'))


def load(*path):
    with open(os.path.join(*path), encoding='utf8') as f:
        return json.load(f)


class Rules(unittest.TestCase):
    def test_extended_numbers_join_the_plain_one(self):
        self.assertEqual([wp.number(s) for s in ('H2617A', 'G0026', 'H9005', '', None)], ['H2617', 'G26', None, None, None])

    def test_latin_letters(self):
        for greek, latin in (('ἀγάπη', 'agapē'), ('ἁμαρτία', 'hamartia'), ('ἄγγελος', 'angelos'), ('πνεῦμα', 'pneuma'), ('ῥῆμα', 'rhēma')):
            self.assertEqual(wp.latin(greek), latin)

    def test_a_rendering_loses_the_small_words_at_its_ends_only(self):
        self.assertEqual(wp.trimmed('en', 'of the love'), 'love')
        self.assertEqual(wp.trimmed('en', 'house of God'), 'house of God')
        self.assertEqual(wp.trimmed('en', 'to the'), 'to the')  # nothing else would be left
        self.assertEqual(wp.trimmed('ja', '愛'), '愛')

    def test_the_bible_of_a_testament(self):
        """The first by preference, unless a later one has half as many links again."""
        self.assertEqual(wp.pick([('jpnm', 48207), ('kougo', 89106)]), 'kougo')
        self.assertEqual(wp.pick([('jpnm', 172858), ('kougo', 0)]), 'jpnm')
        self.assertEqual(wp.pick([('ccb', 29300), ('cmn', 35596)]), 'ccb')
        self.assertIsNone(wp.pick([('kougo', 0)]))
        self.assertEqual(wp.bibles({'bible': {'G': 'A', 'H': 'A'}}), 'A')
        self.assertEqual(wp.bibles({'bible': {'G': 'A', 'H': 'B'}}), 'A (New Testament), B (Old Testament)')

    def test_ten_words_a_file(self):
        self.assertEqual([wp.shard(n) for n in ('G5', 'G26', 'H2617')], ['G000', 'G002', 'H261'])


@unittest.skipUnless(BUILT, 'needs the built site')
class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.about = load(DATA, 'about.json')['languages']
        cls.index = load(DATA, 'index.json')

    def word(self, n):
        return load(DATA, wp.shard(n) + '.json')[n]

    def test_a_rendering_stands_where_the_file_says(self):
        for n in ('G26', 'G5485', 'H2617', 'H7965', 'H3068'):
            e, chapters = self.word(n), {}
            for a in self.about:
                for at, rank, spans, *own in e['in'].get(a['code'], {'places': []})['places']:
                    book, ch, v = e['verses'][at].split('.')
                    key = (a['text'][n[0]], book, ch)
                    if key not in chapters:
                        chapters[key] = load(TEXTS, a['text'][n[0]], book, ch + '.json')['v']
                    verse = wp.plain(chapters[key][str(own[0]) if own else v])
                    cut = [verse[s:t] for s, t in zip(spans[::2], spans[1::2])]
                    self.assertTrue(all(cut), (n, a['code'], e['verses'][at]))
                    shown = ('…' if a['code'] in wp.UNSPACED else ' … ').join(cut)
                    self.assertEqual(wp.trimmed(a['code'], shown).lower(), e['in'][a['code']]['words'][rank][0].lower(), (n, e['verses'][at]))

    def test_counts_agree(self):
        for n in ('G26', 'H7965'):
            for t in self.word(n)['in'].values():
                self.assertEqual(sum(c for _, c in t['words']), len(t['places']))
                self.assertTrue(all(w.strip() for w, _ in t['words']))

    def test_links_that_are_not_for_reuse_are_not_given_out(self):
        """SOURCES.md: the Kougo-yaku links are a draft, not for reuse until a person has read them. These files are for reuse."""
        self.assertNotIn('kougo', [t for a in self.about for t in a['text'].values()])

    def test_love_leads_to_agape(self):
        for code, word in (('en', 'love'), ('ja', '愛'), ('es', 'amor'), ('zh', '爱'), ('fr', 'amour')):
            self.assertIn('G26', load(DATA, 'find-%s.json' % code)[word], code)
        self.assertIn('G26', load(DATA, 'forms-g.json')[wp.fold('ἀγάπῃ')])

    def test_every_word_has_an_address_with_a_preview(self):
        self.assertGreater(len(self.index), 13000)
        for n in [r[0] for r in self.index]:
            self.assertTrue(os.path.exists(os.path.join(SITE, n + '.html')), n)
        with open(os.path.join(SITE, 'G26.html'), encoding='utf8') as f:
            s = f.read()
        self.assertIn('<link rel="canonical" href="https://open-scripture-systems.github.io/words/G26">', s)
        self.assertIn('og:title" content="%s (agapē), love: G26' % self.word('G26')['word'], s)
        self.assertIn('og:image', s)

    def test_a_licence_and_a_credit_for_every_language(self):
        with open(os.path.join(DATA, 'LICENSE.txt'), encoding='utf8') as f:
            text = f.read()
        for a in self.about:
            self.assertRegex(text, r'(?m)^  %s  ' % a['code'])

    def test_the_guide_says_what_the_build_holds(self):
        with open(os.path.join(ROOT, 'docs', 'CONCORDANCE.md'), encoding='utf8') as f:
            guide = f.read()
        for a in self.about:
            self.assertIn('| %s | %s | %s | %s | %s |' % (a['english'], wp.bibles(a), *(format(a[k], ',') for k in ('links', 'greek', 'hebrew'))), guide,
                          'the links changed: put the rows of python3 scripts/word_pages.py --coverage into docs/CONCORDANCE.md')


@unittest.skipUnless(BUILT, 'needs the built site')
class Page(unittest.TestCase):
    """The page in a real browser, on a phone."""
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest('no Playwright')
        import functools
        import http.server
        import threading

        class Pages(http.server.SimpleHTTPRequestHandler):  # GitHub Pages answers /words/G26 with G26.html
            def translate_path(self, path):
                f = super().translate_path(path)
                return f + '.html' if not os.path.exists(f) and os.path.exists(f + '.html') else f

            def log_message(self, *a):
                pass

        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Pages, directory=os.path.join(ROOT, 'site')))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.at = 'http://127.0.0.1:%d/words/' % cls.server.server_port
        cls.play = sync_playwright().start()
        try:
            cls.browser = cls.play.chromium.launch(args=['--mute-audio'])
        except Exception as e:  # noqa: BLE001 (another Playwright version's browser will do)
            import pathlib
            shells = sorted(pathlib.Path.home().glob('Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell'))
            if not shells:
                cls.play.stop()
                cls.server.shutdown()
                cls.server.server_close()
                raise unittest.SkipTest('no browser: %s' % str(e)[:80])
            cls.browser = cls.play.chromium.launch(executable_path=str(shells[-1]), args=['--mute-audio'])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.play.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.page = self.browser.new_page(viewport={'width': 375, 'height': 812})
        self.errors = []
        self.page.route(re.compile('cloudflareinsights'), lambda r: r.abort())  # a test is no visitor
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))

    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors, [])

    def see(self, number):
        self.page.wait_for_function("n => document.querySelector('#name .oc-num')?.textContent === n", arg=number)

    def test_the_shared_address_opens_the_word_and_stays(self):
        self.page.goto(self.at + 'H7965')
        self.see('H7965')
        self.assertEqual(self.page.url, self.at + 'H7965')
        self.page.reload()
        self.see('H7965')

    def test_every_way_to_type_a_word(self):
        self.page.goto(self.at)
        self.see('G26')
        for typed, number in (('G5485', 'G5485'), ('χάριτος', 'G5485'), ('חסד', 'H2617'), ('agape', 'G26'), ('hesed', 'H2617'),
                              ('grace', 'G5485'), ('愛', 'G26'), ('paz', 'G1515'), ('h2617a', 'H2617'), ('grace of God', 'G5485')):
            with self.subTest(typed=typed):
                self.page.fill('#q', typed)
                self.page.wait_for_function("n => [...document.querySelectorAll('#hits li')].some(l => l.dataset.w === n)", arg=number)
                self.page.fill('#q', '')

    def test_keyboard_and_back(self):
        self.page.goto(self.at)
        self.see('G26')
        self.page.focus('#q')
        self.page.keyboard.type('G5485')
        self.page.wait_for_selector('#hits li')
        self.page.keyboard.press('ArrowDown')
        self.assertEqual(self.page.get_attribute('#q', 'aria-activedescendant'), 'hit0')
        self.page.keyboard.press('Enter')
        self.see('G5485')
        self.assertEqual(self.page.evaluate('document.activeElement.id'), 'name')
        self.page.go_back()
        self.see('G26')

    def test_a_rendering_narrows_the_verses_and_marks_the_word(self):
        self.page.goto(self.at + 'G26')
        self.see('G26')
        self.page.click('#says button[data-l="es"][data-i="0"]')
        self.page.wait_for_selector('#list mark')
        e = load(DATA, 'G002.json')['G26']['in']['es']
        verses = len({p[0] for p in e['places'] if p[1] == 0})
        self.assertIn('of %d verses' % verses, self.page.inner_text('#shown'))
        self.assertEqual(self.page.inner_text('#list mark >> nth=0').lower().split()[-1], 'amor')

    def test_the_bible_is_named_at_the_count_the_verse_and_the_find(self):
        ja = next(a for a in load(DATA, 'about.json')['languages'] if a['code'] == 'ja')
        for word, typed in (('G26', '愛'), ('H2617', '慈しみ')):
            name = ja['bible'][word[0]]
            self.page.goto(self.at + word)
            self.see(word)
            self.assertEqual(self.page.inner_text('#says li:has(#l-ja) h3 small >> nth=0'), name)
            self.assertIn(name, self.page.inner_text('#one dt:lang(ja)'))
            self.assertIn(name, self.page.text_content('#bible option[value="ja"]'))
            self.page.fill('#q', typed)
            self.page.wait_for_selector('#hits li[data-w="%s"] .why' % word)
            self.assertIn(name, self.page.inner_text('#hits li[data-w="%s"] .why' % word))

    def test_a_number_that_is_no_word_and_a_lost_connection(self):
        self.page.goto(self.at + '?w=G9999')
        self.page.wait_for_function("document.getElementById('found').textContent.includes('G9999')")
        self.see('G26')
        self.page.route('**/words/data/H*', lambda r: r.abort())
        self.page.click('#tries a[data-w="H2617"]')
        self.page.wait_for_selector('#trouble button')
        self.page.unroute('**/words/data/H*')
        self.page.click('#trouble button')
        self.see('H2617')
        self.assertEqual(self.page.inner_text('#trouble').strip(), '')

    def test_other_languages_and_no_sideways_scroll(self):
        for code, name in (('ja', 'オープン・コンコルダンス'), ('es', 'Concordancia abierta'), ('zh', '开放经文汇编'), ('fr', 'Concordance ouverte')):
            self.page.goto(self.at + 'G26?lang=' + code)
            self.see('G26')
            self.page.wait_for_function("n => document.querySelector('.wrap h1').textContent === n", arg=name)
            self.assertIn('lang=' + code, self.page.get_attribute('#oneref a', 'href'))
            self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 375, code)
        self.page.set_viewport_size({'width': 320, 'height': 700})
        self.page.goto(self.at + 'G26?lang=en&text=large')
        self.see('G26')
        self.page.wait_for_selector('#list mark')
        self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 320, 'larger text')


if __name__ == '__main__':
    unittest.main()
