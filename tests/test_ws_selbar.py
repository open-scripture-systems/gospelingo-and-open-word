"""The selection bar of the Study Workspace: every choice that decides what is shown, as selects, with each text's licence."""
import json, os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = open(os.path.join(ROOT, 'frontends', 'workspace', 'app.js'), encoding='utf8').read()
HTML = open(os.path.join(ROOT, 'frontends', 'workspace', 'index.html'), encoding='utf8').read()


class TestSelBar(unittest.TestCase):
    def test_bar_sits_under_the_top_bar(self):
        self.assertIn('<details id="selbar" class="selbar"', HTML)
        self.assertLess(HTML.index('</header>'), HTML.index('id="selbar"'))
        self.assertLess(HTML.index('id="selbar"'), HTML.index('id="notices"'))

    def test_every_choice_is_a_select(self):
        for sel in ("'sb-' + l", "'sb-ruby'", "'sb-romaji'", "'sb-align'"):
            self.assertIn(sel, APP)
        self.assertIn('href="../sources/"', APP)  # each text's licence links to the sources page
        for k in ('sel_head', 'sel_none', 'sel_on', 'sel_off', 'flagAny', 'sel_src'):
            self.assertRegex(APP, k + r": \{ en: '[^']+', ja: '[^']+' \}")

    def test_only_texts_the_build_carries_are_offered(self):
        # the bar lists library items whose text is in this build's manifest, like the version picker
        self.assertIn("i.component === 'bible' && i.text && manifest.texts[i.text] && manifest.texts[i.text].lang === l", APP)

    def test_says_when_the_open_text_has_no_readings(self):
        # the Freedom Bible opens first and has no furigana: the bar must not claim it does, and names the texts that have it
        self.assertRegex(APP, r"sel_read: \{ en: '[^']+', ja: '[^']+' \}")
        self.assertIn("if (ruby && read) summary.push(t('ruby'));", APP)
        self.assertIn("if (rm && read) summary.push(t('romaji'));", APP)

    def test_built_manifest_has_a_licence_for_every_text(self):
        f = os.path.join(ROOT, 'site', 'workspace', 'data', 'manifest.json')
        if not os.path.exists(f):
            self.skipTest('no site/ build')
        m = json.load(open(f, encoding='utf8'))
        lic = {s['id']: s.get('license') for s in m['sources']}
        for k, t in m['texts'].items():
            if t['lang'] in ('ja', 'en'):
                self.assertTrue(lic.get(t['source']), k)


if __name__ == '__main__':
    unittest.main()
