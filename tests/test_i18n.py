"""The languages of the site (design/README.md, "Languages"): English, 日本語, Español, 中文, Français.

A language is one entry in site_parts.ALL_LANGS plus its strings file, frontends/i18n/<code>.json. The build carries a
language when its file is there (site_parts.LANGS), so the tests on a strings file and on the built pages run for every
language that is in this checkout, and say so when one is still missing."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_site, i18n_tool, site_parts  # noqa: E402

BUILT = os.path.exists(os.path.join(SITE, 'index.html'))
OTHER = [c for c in site_parts.CODES if c != 'en']          # every language with a strings file
LATER = [c for c in OTHER if c != 'ja']                     # the ones added after Japanese
MISSING = [c for c, _, _ in site_parts.ALL_LANGS if c not in site_parts.CODES]


def read(*parts):
    with open(os.path.join(*parts), encoding='utf8') as f:
        return f.read()


class LanguageListTests(unittest.TestCase):
    def test_the_site_knows_five_languages_in_menu_order(self):
        self.assertEqual(site_parts.ALL_LANGS, [('en', 'English', 'EN'), ('ja', '日本語', '日本語'), ('es', 'Español', 'ES'), ('zh', '中文', '中文'), ('fr', 'Français', 'FR')])
        self.assertEqual(site_parts.LANGS[:2], site_parts.ALL_LANGS[:2])  # English and Japanese are always there
        self.assertEqual(site_parts.LANGS, [l for l in site_parts.ALL_LANGS if l[0] == 'en' or os.path.exists(os.path.join(ROOT, 'frontends', 'i18n', l[0] + '.json'))])
        for code in site_parts.DRAFT_LANGS:
            self.assertIn(code, [c for c, _, _ in site_parts.ALL_LANGS])
        self.assertNotIn('ja', site_parts.DRAFT_LANGS)
        for code, _, _ in site_parts.ALL_LANGS:
            self.assertIn(code, site_parts.OG_LOCALE)

    @unittest.skipIf(MISSING, 'no strings file yet for: %s (copy frontends/i18n/<code>.json in)' % ', '.join(MISSING))
    def test_the_menu_lists_five_languages(self):
        names = re.findall(r'<button type="button" class="owslang-btn" data-lang="(\w+)" lang="\1" aria-pressed="(?:true|false)">([^<]+)</button>', site_parts.CONTROLS)
        self.assertEqual(names, [('en', 'English'), ('ja', '日本語'), ('es', 'Español'), ('zh', '中文'), ('fr', 'Français')])

    def test_the_menu_lists_every_language_of_the_build(self):
        names = re.findall(r'<button type="button" class="owslang-btn" data-lang="(\w+)" lang="\1" aria-pressed="(?:true|false)">([^<]+)</button>', site_parts.CONTROLS)
        self.assertEqual(names, [(c, n) for c, n, _ in site_parts.LANGS])
        self.assertIn('.owslang-btn[lang="zh"] { font-family: var(--zh-sans); }', site_parts.CONTROLS_CSS)
        self.assertIn('--zh-sans: "PingFang SC"', read(ROOT, 'design', 'tokens.css'))  # Chinese is not drawn with Japanese faces
        self.assertIn('html.ows-lang-zh, html:lang(zh) {', read(ROOT, 'design', 'tokens.css'))

    def test_the_page_scripts_take_any_language_of_the_build(self):
        early, js = build_site.LANG_EARLY, build_site.LANG_JS
        self.assertNotIn('(ja|en)', early)
        self.assertTrue(early.startswith('<script>(function(){try{var L='))  # in a function: a tool page has its own top-level L
        self.assertIn('var L=' + json.dumps(OTHER, separators=(',', ':')), early)   # ?lang=<code> for every code, and only those
        self.assertIn("r.classList.add('owstr','ows-lang-'+l);if(l==='ja')r.classList.add('owsja')", early)  # a class per language; owsja stays for Japanese
        self.assertIn("r.lang=H[l]||l", early)
        self.assertIn("fetch(home + 'i18n/' + cur + '.json')", js)
        self.assertNotIn('ja.json', js)
        for code, name, short in site_parts.LANGS:
            self.assertIn('"%s": ["%s", "%s"]' % (code, name, short), js)  # the globe's label comes from LANGS
        # the Japanese suffix and punctuation are data now (the strings file, "format"), not in the script
        for hard in ("'章'", "'（$1）'", "'、'"):
            self.assertNotIn(hard, js)
        ja = site_parts.strings('ja')['format']
        self.assertEqual(ja, {'chapter': '章', 'verseSep': ':', 'parenOpen': '（', 'parenClose': '）', 'comma': '、'})
        self.assertEqual(site_parts.FORMAT_EN, {'chapter': '', 'verseSep': ':', 'parenOpen': ' (', 'parenClose': ')', 'comma': ', '})
        for k in ja:
            self.assertIn('F.' + k, js, k)

    def test_the_feedback_panel_and_updates_notice_speak_every_language_and_send_its_code(self):
        fb = site_parts.feedback('reader', True)
        self.assertIn('body.set(f.lang, lang());', fb)
        self.assertNotIn("ja() ? 'ja' : 'en'", fb)  # not a choice of two any more
        table = json.loads(fb.split('var S = ', 1)[1].split(', HTML_LANG = ', 1)[0])
        self.assertEqual(sorted(table), sorted(site_parts.FEEDBACK_EN))
        for k, row in table.items():
            self.assertEqual(row['en'], site_parts.FEEDBACK_EN[k])
            self.assertEqual(row['ja'], site_parts.strings('ja')['ui']['feedback'][k])
            for code in LATER:
                self.assertEqual(row.get(code), site_parts.strings(code).get('ui', {}).get('feedback', {}).get(k), (code, k))
        up = site_parts.updates_banner('../')
        table = json.loads(up.split('var S = ', 1)[1].split(', HTML_LANG = ', 1)[0])
        self.assertEqual(table['new']['ja'], '更新情報があります')
        self.assertIn("(l === 'en' ? '' : '?lang=' + l)", up)
        self.assertEqual(site_parts.ui_table('updates', {'label': 'Updates', 'nothing': 'x'})['nothing'], {'en': 'x'})  # English where a language has no string

    def test_a_draft_language_gets_the_draft_line_with_a_way_to_report(self):
        js = build_site.LANG_JS
        self.assertIn('"codes": %s' % json.dumps([c for c in site_parts.CODES if c in site_parts.DRAFT_LANGS]), js)
        self.assertIn("label.className = 'ows-label ows-label-draft'", js)  # the design system's own Draft label
        self.assertIn("window.owsFeedback('[' + cur + '] ' + location.pathname", js)  # the Feedback panel, with the page and the language
        css = read(ROOT, 'design', 'components.css')
        for cls in ('.ows-langdraft {', '.ows-langdraft-report {'):
            self.assertIn(cls, css)
            self.assertIn(cls, site_parts.LANGDRAFT_STYLE)
        self.assertIn('.ows-label-draft {', site_parts.LANGDRAFT_STYLE)
        self.assertEqual(site_parts.LANGDRAFT_STYLE in site_parts.CONTROLS_CSS, bool(set(site_parts.CODES) & set(site_parts.DRAFT_LANGS)))
        for doc in ('components.md', 'gallery.html'):
            self.assertIn('ows-langdraft', read(ROOT, 'design', doc))

    def test_a_page_name_title_and_description_have_one_lookup_with_english_behind(self):
        self.assertEqual(site_parts.title_in('en', 'reader', 'Interlinear Reader'), 'Interlinear Reader | Open Scripture Systems')
        self.assertEqual(site_parts.title_in('ja', 'reader', 'Interlinear Reader'), '逐語対訳リーダー | みことば工房')
        self.assertEqual(site_parts.describe_in('ja', 'reader', 'x'), site_parts.DESCRIBE_JA['reader'])
        # a language the site does not have: everything is the English
        self.assertEqual(site_parts.strings('xx'), {})
        self.assertEqual(site_parts.title_in('xx', 'join', 'Join us'), 'Join us | Open Scripture Systems')
        self.assertEqual(site_parts.title_in('xx', 'reader', 'Interlinear Reader'), 'Interlinear Reader | Open Scripture Systems')
        self.assertEqual(site_parts.describe_in('xx', 'reader', 'In English.'), 'In English.')
        self.assertEqual(site_parts.name_in('xx', 'reader', 'Interlinear Reader'), 'Interlinear Reader')
        self.assertEqual(site_parts.no_data('xx'), site_parts.NO_DATA)
        self.assertEqual(site_parts.og_alt('oss', 'xx'), site_parts.OG_ALT['oss']['en'])
        self.assertEqual(site_parts.og_image('reader', 'xx')[0], site_parts.SITE_URL + 'og-image.png')  # no card drawn: the English one
        for code in LATER:
            m = site_parts.strings(code)['meta']
            self.assertEqual(site_parts.title_in(code, '', 'x'), m['titles'][''].replace('{gospelingo}', site_parts.learn_pack.NAME))
            self.assertEqual(site_parts.title_in(code, 'reader', 'Interlinear Reader'), m['names']['reader'] + ' | ' + m['site'])
            self.assertEqual(site_parts.describe_in(code, 'reader', 'x'), m['descriptions']['reader'])
        # every folder with an English name: the template a translator works from covers them all
        en = i18n_tool.template('en')
        self.assertEqual(sorted(en), ['format', 'meta', 'ui'])
        self.assertEqual(sorted(en['meta']['descriptions']), sorted(en['meta']['names']))
        self.assertEqual(sorted(en['ui']['draft']), sorted(site_parts.DRAFT_EN))

    def test_a_strings_file_read_by_the_pages_has_no_entry_outside_its_sections(self):
        d = site_parts.tidy_strings({'text': {'a': 'b'}, 'Some English heading': '見出し', 'switch': {}})
        self.assertEqual(d['text'], {'a': 'b', 'Some English heading': '見出し'})
        self.assertEqual(d['format'], site_parts.FORMAT_EN)
        self.assertEqual([k for k in site_parts.strings('ja') if k not in site_parts.SECTIONS], [])


class StringsFileTests(unittest.TestCase):
    def test_every_strings_file_has_the_sections_and_keys_of_the_japanese_one(self):
        ja = site_parts.strings('ja')
        self.assertEqual(i18n_tool.check(os.path.join(ROOT, 'frontends', 'i18n', 'ja.json')), [])
        for code in LATER:
            d = site_parts.strings(code)
            for sec in ja:
                self.assertIn(sec, d, (code, sec))
            for sec in ('meta', 'format', 'ui'):
                self.assertIn(sec, d, (code, sec))
            for sec in ('text', 'blocks', 'books', 'bookAbbr', 'grammar', 'grammarMenu', 'pageNote'):
                self.assertEqual([k for k in ja[sec] if k not in d[sec]][:5], [], (code, sec))
            self.assertEqual([p[0] for p in ja['patterns'] if p[0] not in [q[0] for q in d['patterns']]][:5], [], code)
            self.assertEqual(i18n_tool.check(os.path.join(ROOT, 'frontends', 'i18n', code + '.json')), [], code)

    def test_the_check_names_what_a_file_lacks(self):
        import tempfile
        ja = json.loads(read(ROOT, 'frontends', 'i18n', 'ja.json'))
        bad = dict(ja, text={k: v for k, v in list(ja['text'].items())[:-3]})
        bad['blocks'] = dict(ja['blocks'])
        first = next(iter(ja['blocks']))
        bad['blocks'][first] = ja['blocks'][first] + ' <9>x</9> \u2014'
        del bad['format']
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, 'es.json')
            with open(p, 'w', encoding='utf8') as f:
                json.dump(bad, f, ensure_ascii=False)
            said = '\n'.join(i18n_tool.check(p))
        for part in ('an em dash or en dash', 'text: 3 of', 'marks [\'9\'] are not in the paragraph', 'section missing: format', 'section missing: meta', 'ui.draft.label missing', 'meta.site missing'):
            self.assertIn(part, said, part)

    def test_every_permanent_japanese_path_has_its_twin_in_each_language(self):
        """links.json: /ja/reader/ is permanent, so /es/reader/ is too once Spanish is on the site.
        `python3 scripts/i18n_tool.py links` adds them (and lists them under not_live_yet until released)."""
        L = site_parts.links()
        for code in LATER:
            want = [code + p[2:] for p in L['permanent'] if p.startswith('ja/')] + ['?lang=' + code]
            self.assertEqual([p for p in want if p not in L['permanent']], [], 'run: python3 scripts/i18n_tool.py links')


@unittest.skipUnless(BUILT, 'site/ not built; run scripts/build_site.py')
class BuiltLanguageTests(unittest.TestCase):
    PAGES = ['', 'tools', 'projects', 'screen-guide', 'join', 'read', 'why', 'sources', 'updates', 'lab', 'lab/translation-benchmark', 'lab/translation-system',
             'languages', 'lessons', 'tract', 'revival', 'reader', 'word-study', 'hebrew', 'wheel', 'compare', 'companion', 'workbench', 'lens',
             'finder', 'factbook', 'jpnm-review', 'words']

    def test_every_page_answers_at_its_language_path(self):
        for code in OTHER:
            lang = site_parts.HTML_LANG.get(code, code)
            for folder in self.PAGES:
                p = os.path.join(SITE, code, folder, 'index.html')
                self.assertTrue(os.path.exists(p), (code, folder))
                s = read(p)
                to = '../' * (folder.count('/') + 2) + folder + '/' if folder else '../'
                self.assertIn('<html lang="%s">' % lang, s, (code, folder))
                self.assertIn('location.replace("%s?lang=%s" + location.search.replace(' % (to, code), s, (code, folder))
                self.assertIn('+ location.hash)</script>', s, (code, folder))
                self.assertIn('<link rel="canonical" href="%s%s?lang=%s">' % (site_parts.SITE_URL, folder + '/' if folder else '', code), s)
                self.assertIn('<meta property="og:locale" content="%s">' % site_parts.OG_LOCALE[code], s)
                self.assertIn('<meta property="og:url" content="%s%s/%s">' % (site_parts.SITE_URL, code, folder + '/' if folder else ''), s)
                self.assertIn('<meta name="robots" content="noindex">', s)
                self.assertNotIn('\u2014', s)
        self.assertIn('<title>逐語対訳リーダー | みことば工房</title>', read(SITE, 'ja', 'reader', 'index.html'))
        self.assertIn('>日本語で開く</a>', read(SITE, 'ja', 'reader', 'index.html'))
        for code in LATER:  # the title and description of the language's own file, for a link preview that runs no script
            m, s = site_parts.strings(code)['meta'], read(SITE, code, 'reader', 'index.html')
            import html
            self.assertIn('<title>%s</title>' % html.escape(m['names']['reader'] + ' | ' + m['site']), s)
            self.assertIn('<meta property="og:description" content="%s">' % html.escape(m['descriptions']['reader']), s)
            self.assertIn('>%s</a>' % html.escape(m['open']), s)

    def test_every_page_names_every_language_and_carries_the_whole_menu(self):
        for folder in self.PAGES:
            s, url = read(SITE, folder, 'index.html'), site_parts.SITE_URL + (folder + '/' if folder else '')
            self.assertIn('<link rel="alternate" hreflang="en" href="%s">' % url, s, folder)
            self.assertIn('<link rel="alternate" hreflang="x-default" href="%s">' % url, s, folder)
            for code, name, _ in site_parts.LANGS:
                if code != 'en':
                    self.assertEqual(s.count('<link rel="alternate" hreflang="%s" href="%s?lang=%s">' % (site_parts.HTML_LANG.get(code, code), url, code)), 1, (folder, code))
                    self.assertIn('<meta property="og:locale:alternate" content="%s">' % site_parts.OG_LOCALE[code], s, (folder, code))
                self.assertEqual(s.count('data-lang="%s" lang="%s" aria-pressed="%s">%s</button>' % (code, code, str(code == 'en').lower(), name)), 1, (folder, code))
            self.assertEqual(len(re.findall(r'class="owslang-btn" data-lang="', s)), len(site_parts.LANGS), folder)
            self.assertEqual(len(re.findall(r'hreflang="', s)), len(site_parts.LANGS) + 1, folder)
            ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S).group(1))
            self.assertEqual(ld['inLanguage'], [site_parts.HTML_LANG.get(c, c) for c in site_parts.CODES], folder)
            self.assertLess(s.index("ows-lang-'+l"), s.index('<!-- ows-seo -->'), folder)  # the language is set before the title swap reads it

    def test_the_strings_of_every_language_are_served_and_the_crawl_files_list_them(self):
        sm, ll = read(SITE, 'sitemap.xml'), read(SITE, 'llms.txt')
        for code in OTHER:
            d = json.loads(read(SITE, 'i18n', code + '.json'))
            self.assertEqual([k for k in d if k not in site_parts.SECTIONS], [], code)
            self.assertEqual(len(d['books']), 66, code)
            for k in site_parts.FORMAT_EN:
                self.assertIsInstance(d['format'][k], str, (code, k))
            self.assertIn('<loc>%sreader/?lang=%s</loc>' % (site_parts.SITE_URL, code), sm)
            self.assertIn('hreflang="%s" href="%sreader/?lang=%s"/>' % (site_parts.HTML_LANG.get(code, code), site_parts.SITE_URL, code), sm)
        for code, own, _ in site_parts.LANGS:
            if code in LATER:
                self.assertIn('## %s (?lang=%s)' % (own, code), ll)
                self.assertIn('](%sreader/?lang=%s): ' % (site_parts.SITE_URL, code), ll)
        self.assertNotIn('\u2014', ll)

    def test_text_that_only_the_pages_hold_is_listed_for_the_other_languages(self):
        """The pages with English and Japanese in the page itself (.ows-en, .ows-ja): the English a Spanish, Chinese or
        French reader is shown there has no key in ja.json; i18n_tool.py extra lists it for their strings files."""
        extra = i18n_tool.extra()
        self.assertGreater(len(extra), 20)
        ja = site_parts.strings('ja')
        for e in extra:
            self.assertIn(e['section'], ('text', 'blocks'))
            self.assertNotIn(e['key'], ja[e['section']])
            if e['section'] == 'blocks':
                self.assertEqual(re.sub(r'</?\d+>', '', e['en']), e['key'])
        self.assertIn('languages', {e['page'] for e in extra})
        self.assertIn('lessons', {e['page'] for e in extra})


class Retry(unittest.TestCase):
    """A strings file that fails once is asked for once more; the page is left in English only when it fails twice."""

    def setUp(self):
        try:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
        except Exception as e:
            self.skipTest('no Playwright: %s' % e)
        self.addCleanup(self.pw.stop)
        try:
            self.browser = self.pw.chromium.launch(args=['--mute-audio'])
        except Exception:   # this Playwright's own browser is not here: the newest one that is (as in test_kit.py)
            import pathlib
            shells = sorted((pathlib.Path.home() / 'Library/Caches/ms-playwright').glob('chromium_headless_shell-*/*/chrome-headless-shell'))
            if not shells:
                self.skipTest('no browser')
            self.browser = self.pw.chromium.launch(executable_path=str(shells[-1]), args=['--mute-audio'])
        self.addCleanup(self.browser.close)

    def visit(self, failures):
        page, asked = self.browser.new_page(), []
        page.route('http://ows.test/i18n/**', lambda r: (asked.append(r.request.url), r.abort() if len(asked) <= failures else
                   r.fulfill(content_type='application/json', body=json.dumps(site_parts.strings('es')))))
        page.route('http://ows.test/?lang=es', lambda r: r.fulfill(content_type='text/html; charset=utf-8', body='<!doctype html><html lang="en"><head>' + build_site.LANG_EARLY +
                   '</head><body>' + site_parts.CONTROLS + '<main><p id="w">Join us</p></main>' + build_site.LANG_JS.replace('__HOME__', './') + '</body></html>'))
        page.goto('http://ows.test/?lang=es'); page.wait_for_timeout(1800)
        out = page.inner_text('#w'), len(asked); page.close()
        return out

    def test_one_failure_is_tried_again(self):
        self.assertEqual(self.visit(0), ('Únete', 1))
        self.assertEqual(self.visit(1), ('Únete', 2))
        self.assertEqual(self.visit(9), ('Join us', 2))   # still readable, and it does not keep asking


if __name__ == '__main__':
    unittest.main()
