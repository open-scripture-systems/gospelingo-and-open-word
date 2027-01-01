"""The Screen Guide (screen-guide/), a tool since 2026-12-14: its data, built from bench/screen/data/, keeps every season and
scene, quotes no dialogue, and the page says in every language that it is not affiliated with the makers."""
import html, json, os, re, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import export_screen_guide  # noqa: E402


class ScreenGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.idx = export_screen_guide.build(cls.dir.name)
        cls.works = {w['id']: w for w in cls.idx['works']}

    def season(self, work, n):
        return json.load(open(os.path.join(self.dir.name, '%s-s%d.json' % (work, n)), encoding='utf8'))

    def test_every_season_and_scene(self):  # the counts of the page Kentaro approved on 2026-11-25
        chosen = [(s['season'], s['scenes']) for s in self.works['the-chosen']['seasons']]
        self.assertEqual(chosen, [(1, 57), (2, 57), (3, 48), (4, 53), (5, 49), (6, 23)])
        t = self.season('testament', 1)
        self.assertEqual(sum(len(e['scenes']) for e in t['episodes'] if e['episode'] > 0), 63)
        self.assertEqual([len(e['scenes']) for e in t['episodes'] if e['episode'] == 0], [3])

    def test_scenes_are_complete_in_both_languages(self):
        for w in self.idx['works']:
            for s in w['seasons']:
                for e in self.season(w['id'], s['season'])['episodes']:
                    for sc in e['scenes']:
                        self.assertIn(sc['label'], export_screen_guide.LABELS)
                        self.assertTrue(sc['description'] and sc['description_ja'], sc['id'])
                        self.assertEqual(bool(sc.get('note')), bool(sc.get('note_ja')), sc['id'])
                        self.assertTrue(sc['sources'], sc['id'])

    def test_jesus_words_in_public_domain_text(self):  # no copyrighted translation (ESV, 新改訳) is copied
        for w in self.idx['works']:
            for s in w['seasons']:
                for e in self.season(w['id'], s['season'])['episodes']:
                    for sc in e['scenes']:
                        for j in sc.get('jesus', []):
                            if j.get('ref'):
                                self.assertEqual(j.get('text'), 'bsb/jpnm', (sc['id'], j['ref']))
                            else:
                                self.assertEqual(j['kind'], 'invented', sc['id'])
                                self.assertLess(len(j['saying'].split()), 25, sc['id'])  # a short summary of an added line

    def sayings(self):
        for w in self.idx['works']:
            for s in w['seasons']:
                for e in self.season(w['id'], s['season'])['episodes']:
                    for sc in e['scenes']:
                        for j in sc.get('jesus') or []:
                            if j.get('ref'):
                                yield sc['id'], j

    @staticmethod
    def opened_twice(text, pairs):
        """The opening marks that come again while the same mark is still open: a closing mark was dropped between."""
        bad = []
        for opening, closing in pairs:
            is_open = False
            for ch in text:
                if ch == opening:
                    if is_open:
                        bad.append(opening)
                    is_open = True
                elif ch == closing:
                    is_open = False
        return bad

    def test_no_saying_has_lost_a_closing_quotation_mark(self):
        """2026-12-14: 115 sayings showed "\u201cDo not be afraid, Jesus said to Simon. \u201cFrom now on ..." (Luke 5:10),
        because the text came from a table without the closing marks. Marks are balanced as far as a passage can be:
        a passage cut after three verses, or taken from the middle of a speech, may open or close one mark alone, so
        the rule is that no mark opens again while it is still open. Japanese: \u300c\u300d and \u300e\u300f."""
        en, ja = [('\u201c', '\u201d')], [('\u300c', '\u300d'), ('\u300e', '\u300f')]
        self.assertEqual(self.opened_twice('\u201cDo not be afraid, Jesus said. \u201cFrom now on', en), ['\u201c'])
        n = 0
        for sid, j in self.sayings():
            n += 1
            self.assertEqual(self.opened_twice(j['saying'], en), [], (sid, j['ref']))
            self.assertEqual(self.opened_twice(j['saying_ja'], ja), [], (sid, j['ref']))
            self.assertEqual(j['saying'], j['saying'].strip(), (sid, j['ref']))
        self.assertGreater(n, 200)

    @unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'data', 'raw', 'bsb', 'bsb.txt')), 'the BSB (data/raw/bsb/bsb.txt) is not on this machine')
    def test_english_sayings_are_the_berean_text_mark_for_mark(self):
        verses = export_screen_guide.verse_texts(None, only='bsb')['bsb']
        self.assertEqual(verses['Mat.9.9'], 'As Jesus went on from there, He saw a man named Matthew sitting at the tax '
                         'booth. \u201cFollow Me,\u201d He told him, and Matthew got up and followed Him.')
        for sid, j in self.sayings():
            self.assertEqual(j['saying'], export_screen_guide.passage(j['ref'], verses), (sid, j['ref']))

    def test_nothing_private_or_unfit(self):
        text = ''.join(open(os.path.join(self.dir.name, n), encoding='utf8').read() for n in os.listdir(self.dir.name))
        for bad in ('\u2014', 'K20', 'K5', 'built_by', 'drafter_suggests', 'claude-master-index'):
            self.assertNotIn(bad, text)

    def test_an_added_line_is_summarized_never_quoted(self):
        # 2026-12-14: published as a tool. No dialogue from the series: a line the series adds is told in our words.
        for w in self.idx['works']:
            for s in w['seasons']:
                for e in self.season(w['id'], s['season'])['episodes']:
                    for sc in e['scenes']:
                        for j in sc.get('jesus', []):
                            if not j.get('ref'):
                                self.assertRegex(j['saying'], r'^(Tells|Asks|Says|Answers|Comforts|Apologises) ', sc['id'])
                                self.assertNotIn('get used to different', j['saying'])

    def test_page_is_a_tool_and_says_whose_it_is_not(self):
        page = open(os.path.join(ROOT, 'frontends', 'home', 'screen-guide.html'), encoding='utf8').read()
        body = page.split('<div class="wrap">', 1)[1]
        # the line is in the page itself, before the scenes, and names the rights holders of both series
        line = body[body.index('id="unaffiliated"'):body.index('id="work"')]
        for name in ('not affiliated with, endorsed by or sponsored by', 'The Chosen', '5&amp;2 Studios', 'Come and See Foundation', 'Angel Studios', 'Roarlight'):
            self.assertIn(name, line)
        for bad in ('\u2014', '\u2013', 'Under construction', 'ows-label-draft', 'ows-label-beta', '<img', '<video', '<picture'):
            self.assertNotIn(bad, page, bad)
        # a tool at its own address, not in the Lab: one card on the Tools page, none on Projects or the home page
        home = os.path.join(ROOT, 'frontends', 'home')
        self.assertEqual(open(os.path.join(home, 'tools.html'), encoding='utf8').read().count('href="../screen-guide/"'), 1)
        for other in ('projects.html', 'group.html', 'lab.html'):
            self.assertNotIn('screen-guide', open(os.path.join(home, other), encoding='utf8').read(), other)
        links = json.load(open(os.path.join(ROOT, 'links.json'), encoding='utf8'))
        for p in ('screen-guide/', 'ja/screen-guide/', 'es/screen-guide/', 'zh/screen-guide/', 'fr/screen-guide/'):
            self.assertIn(p, links['permanent'])

    def test_the_line_and_the_frame_are_in_every_language(self):
        page = open(os.path.join(ROOT, 'frontends', 'home', 'screen-guide.html'), encoding='utf8').read()
        line = re.search(r'id="unaffiliated"><p>(.*?)</p>', page).group(1).replace('&amp;', '&')
        about = page[page.index('<div id="about">'):page.index('id="credits"')]
        frame = [line, 'Screen Guide', 'What the labels mean', 'From the Bible', 'Invented'] + [html.unescape(t) for t in re.findall(r'<(?:p|h2)>(.*?)</(?:p|h2)>', about)]
        self.assertEqual(len(frame), 13)
        for w in self.idx['works']:  # who makes each series: the page says what the data says
            self.assertIn('<span>%s</span>' % html.escape(w['makers'], quote=False), page, w['id'])
        for code in ('ja', 'es', 'zh', 'fr'):
            d = json.load(open(os.path.join(ROOT, 'frontends', 'i18n', code + '.json'), encoding='utf8'))
            for en in frame:
                self.assertTrue(d['text'].get(en), (code, en[:50]))
            for name in ('5&2 Studios', 'Come and See Foundation', 'Angel Studios', 'Roarlight'):
                self.assertIn(name, d['text'][line], (code, name))


if __name__ == '__main__':
    unittest.main()
