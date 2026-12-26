"""The 口語訳 furigana is copied from a volunteer digital file that nobody has checked against a printed copy yet.
Wherever the Study Workspace shows it, and on the sources page, the reader is told so. One constant in
scripts/build_workspace.py (KOUGO_RUBY_UNCHECKED) chooses between the note alone and the note with furigana off at first."""
import json, os, shutil, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import build_workspace as bw  # noqa: E402


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf8') as f:
        return f.read()


APP, PANELS = read('frontends', 'workspace', 'app.js'), read('frontends', 'workspace', 'panels.js')


class TestKougoRubyNote(unittest.TestCase):
    def test_the_default_is_the_note_with_furigana_off_at_first(self):
        # 2026-12-07: off at first until the readings are checked against the printed edition (the Japan Bible Society's request)
        self.assertEqual(bw.KOUGO_RUBY_UNCHECKED, 'label_off')
        kougo = bw.TEXTS['kougo']
        self.assertEqual(kougo, bw.kougo_ruby_text('label_off'))
        self.assertIs(kougo['ruby_default'], False)
        self.assertEqual(kougo['note']['en'], bw.KOUGO_RUBY_NOTE['en'] + bw.KOUGO_RUBY_OFF_NOTE['en'])
        self.assertEqual(list(bw.TEXTS)[:3], ['grc', 'kougo', 'bungo'])  # the order of the texts is as before

    def test_step_buttons_of_the_guide_are_not_taken_for_words(self):
        # the guide's step numbers and editor fields carry data-i without a verse; the word click handler must ask for both,
        # or a press selects "word NaN of verse NaN" and the header reads "John 1:NaN" (seen on the live site 2026-12-07)
        self.assertIn("ev.target.closest('[data-i][data-v]')", APP)
        self.assertNotIn("ev.target.closest('[data-i]')", APP)
        guide = read('frontends', 'workspace', 'guide.js')
        self.assertIn('data-g="go" data-i="', guide)
        self.assertNotIn('data-g="go" data-v=', guide)
        for writer in (APP, PANELS):  # every word element is written with its verse first
            for m in __import__('re').finditer(r'data-i="\' \+', writer):
                self.assertIn('data-v="', writer[max(0, m.start() - 40):m.start()])

    def test_the_note_says_what_the_readings_are_in_both_languages(self):
        en, ja = bw.KOUGO_RUBY_NOTE['en'], bw.KOUGO_RUBY_NOTE['ja']
        for part in ('furigana', 'romaji', 'volunteer digital text', 'may differ', 'printed edition', 'reading aid'):
            self.assertIn(part, en)
        for part in ('ふりがな', 'ローマ字', '有志', '印刷版', '違うことがある', '読みの助け'):
            self.assertIn(part, ja)

    def test_the_other_value_also_starts_furigana_off_and_says_so(self):
        off = bw.kougo_ruby_text('label_off')
        self.assertIs(off['ruby_default'], False)
        self.assertTrue(off['note']['en'].startswith(bw.KOUGO_RUBY_NOTE['en']))
        self.assertIn('starts switched off', off['note']['en'])
        self.assertIn('初めは消してあります', off['note']['ja'])
        self.assertNotIn('ruby_default', bw.kougo_ruby_text('label'))  # the other value keeps furigana on
        self.assertIs(bw.TEXTS['kougo']['ruby_default'], False)  # and asking for either value does not change this build
        with self.assertRaises(AssertionError):
            bw.kougo_ruby_text('off')

    def test_nothing_but_the_note_and_the_default_differs(self):
        a, b = bw.kougo_ruby_text('label'), bw.kougo_ruby_text('label_off')
        for k in ('short', 'en', 'ja', 'lang', 'kind', 'source'):
            self.assertEqual(a[k], b[k])
        self.assertEqual(a['kind'], 'ruby')

    def test_the_note_is_shown_in_the_text_tile_and_in_the_parallel_tile(self):
        self.assertEqual(PANELS.count("WS.noteHTML('text.' + id"), 1)  # one note component (the one the Urdu note uses)
        self.assertIn("el.innerHTML = textHead(self) + textNote(id) + verseNumbers()", PANELS)
        self.assertIn("c.filter(function (id) { return WS.textInfo(id).kind === 'ruby'; }).map(textNote).join('')", PANELS)

    def test_the_sources_say_it_too(self):
        row = [s for s in bw.SOURCES if s['id'] == 'kougo'][0]
        self.assertIn('may differ from the printed edition', row['changes'])
        self.assertIn('WanaKana', row['changes'])
        page = read('frontends', 'home', 'sources.html')
        line = ("Its furigana in the Study Workspace, and the romaji made from that furigana, come from the volunteer digital text. "
                "They may differ from the ruby of the Japan Bible Society's printed edition, so they are a reading aid.")
        self.assertEqual(page.count('<p>' + line + '</p>'), 1)
        self.assertLess(page.index('Japanese Colloquial Bible (Kougo-yaku, 1955)'), page.index(line))
        ja = json.loads(read('frontends', 'i18n', 'ja.json'))
        found = [v for group in ([ja] + [g for g in ja.values() if isinstance(g, dict)]) for k, v in group.items() if k == line]
        self.assertEqual(len(found), 1)
        self.assertIn('印刷版のルビと違うことがある', found[0])
        self.assertIn('KOUGO_RUBY_UNCHECKED', read('SOURCES.md'))

    def test_the_app_reads_the_default_from_the_manifest(self):
        self.assertNotIn("store.get('ws.ruby', true)", APP)
        self.assertIn("function rubyOn() { return !!store.get('ws.ruby', rubyDefault()); }", APP)

    @unittest.skipUnless(shutil.which('node'), 'no node here')
    def test_furigana_default_follows_the_flag_and_a_choice_made_wins(self):
        js = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('  function rubyDefault()'), b = src.indexOf('  function syncChrome()');
const make = new Function('manifest', 'store', src.slice(a, b) + '; return rubyOn();');
const store = v => ({ get: (k, d) => (v === undefined ? d : v) });
const on = { texts: { kougo: { kind: 'ruby' }, bungo: { kind: 'ruby' } } };
const off = { texts: { kougo: { kind: 'ruby', ruby_default: false }, bungo: { kind: 'ruby' } } };
console.log(JSON.stringify([make(on, store()), make(off, store()), make(off, store(true)), make(on, store(false)), make(null, store())]));
"""
        out = subprocess.run(['node', '-e', js, os.path.join(ROOT, 'frontends', 'workspace', 'app.js')], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [True, False, True, False, True])


if __name__ == '__main__':
    unittest.main()
