"""No page says how its text was made (Kentaro, 2026-12-10: "why do you need to be clear whether AI touched or not? it
just makes it look bad"). design/README.md, principle 2. The built pages' visible text and the Japanese strings may not
carry "made by a computer", "machine draft", "AI model", "not checked", "unverified" or the Japanese of these. The one
status label left is Draft, on a dialect draft or a course in another language that its speakers have not reviewed.

PAGES lists every page the sweeps of 2026-12-10 covered.
Status notes about other projects' data (Open Scriptures' own transcription status of the BDB lexicon) are not about how
our text was made and are left out of the check."""
import html, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
PAGES = ['', 'join', 'why', 'read', 'revival', 'languages', 'languages/nagoya', 'languages/mikawa', 'lessons', 'tract', 'tools', 'projects',
         'lab', 'lab/translation-benchmark', 'lab/translation-system', 'design', 'sources', 'updates', 'workshop',
         'gospel-japanese', 'learn', 'learn/check', 'workspace', 'word-study', 'hebrew', 'reader', 'compare', 'jpnm-review']
EN = re.compile(r'made by a computer|(?:a|the) computer made|computer[- ](?:made|written|generated)|machine[- ](?:draft|work|made|translat)'
                r'|\bAI[- ](?:model|generated|made|drafted)|\bby AI\b|not (?:yet )?(?:been )?checked|no one has checked|nobody has checked'
                r'|no person has checked|unverified', re.I)
JA = re.compile(r'コンピュータが(?:作|書)|コンピュータで作|機械(?:の|による)?下書き|機械が書|未検証|まだ(?:誰も|だれも|人が)?確(?:認|かめ)')


def visible(path):
    with open(path, encoding='utf8') as f:
        s = f.read()
    s = re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s)))


@unittest.skipUnless(os.path.exists(os.path.join(SITE, 'index.html')), 'site/ not built')
class NoAiLabelsTests(unittest.TestCase):
    def test_pages_do_not_say_how_a_text_was_made(self):
        hits = []
        for folder in PAGES:
            p = os.path.join(SITE, folder, 'index.html')
            if not os.path.exists(p):
                continue
            text = visible(p)
            for m in list(EN.finditer(text)) + list(JA.finditer(text)):
                if 'Open Scriptures' in text[max(0, m.start() - 160):m.end()]:
                    continue
                hits.append('%s: ...%s...' % (folder or 'home', text[max(0, m.start() - 40):m.end() + 40]))
        self.assertEqual(hits, [])

    def test_the_home_project_cards_carry_no_draft_badge(self):
        with open(os.path.join(SITE, 'index.html'), encoding='utf8') as f:
            s = f.read()
        cards = s[s.index('id="projects"'):]
        cards = cards[:cards.index('</ul>')]
        self.assertNotIn('ows-label-draft', cards)
        self.assertNotIn('>Draft<', cards)


class NoAiLabelsStringsTests(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(os.path.join(SITE, 'index.html')), 'site/ not built')
    def test_the_japanese_strings_of_these_pages_say_nothing_of_it_either(self):
        with open(os.path.join(ROOT, 'frontends', 'i18n', 'ja.json'), encoding='utf8') as f:
            ja = json.load(f)
        shown = ' '.join(visible(os.path.join(SITE, p, 'index.html')) for p in PAGES if os.path.exists(os.path.join(SITE, p, 'index.html')))
        hits = [(k[:60], v[:60]) for d in (ja['text'], ja['blocks']) for k, v in d.items()
                if isinstance(v, str) and re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', k)) in shown and JA.search(v) and 'Open Scriptures' not in k]
        self.assertEqual(hits, [])

if __name__ == '__main__':
    unittest.main()
