"""No page says how its text was made (Kentaro, 2026-12-10: "why do you need to be clear whether AI touched or not? it
just makes it look bad"). design/README.md, principle 2. The built pages' visible text and the Japanese strings may not
carry "made by a computer", "machine draft", "AI model", "not checked", "unverified" or the Japanese of these. The one
status label left is Draft, on a dialect draft or a course in another language that its speakers have not reviewed.

PAGES lists every page the sweeps of 2026-12-10 covered.
Status notes about other projects' data (Open Scriptures' own transcription status of the BDB lexicon) are not about how
our text was made and are left out of the check."""
import html, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import i18n_tool, site_parts  # noqa: E402
SITE = os.path.join(ROOT, 'site')
PAGES = ['', 'join', 'why', 'read', 'revival', 'languages', 'languages/nagoya', 'languages/mikawa', 'lessons', 'tract', 'tools', 'projects', 'screen-guide',
         'lab', 'lab/translation-benchmark', 'lab/translation-system', 'design', 'sources', 'updates', 'workshop',
         'gospel-japanese', 'learn', 'learn/check', 'workspace', 'word-study', 'hebrew', 'reader', 'compare', 'jpnm-review']
EN = re.compile(r'made by a computer|(?:a|the) computer made|computer[- ](?:made|written|generated)|machine[- ](?:draft|work|made|translat)'
                r'|\bAI[- ](?:model|generated|made|drafted)|\bby AI\b|not (?:yet )?(?:been )?checked|no one has checked|nobody has checked'
                r'|no person has checked|unverified', re.I)
JA = re.compile(r'コンピュータが(?:作|書)|コンピュータで作|機械(?:の|による)?下書き|機械が書|未検証|まだ(?:誰も|だれも|人が)?確(?:認|かめ)')
# Spanish, Chinese and French (2026-12-14): the same words in each later language of the site. The lists are written
# once, in scripts/i18n_tool.py (FORBIDDEN), which also checks a strings file before it goes in; what each must catch and
# must let through is pinned below. A translation may use such a word only where the English it translates does.
ES, ZH, FR = (i18n_tool.FORBIDDEN[c] for c in ('es', 'zh', 'fr'))
CAUGHT = {
    'es': ('Traducción automática', 'hecho por una máquina', 'generado por IA', 'inteligencia artificial', 'texto sin verificar', 'no verificado', 'no comprobada',
           'generada por computadora', 'no ha sido revisado por una persona'),
    'zh': ('机器翻译', '由AI生成', '人工智能', '未经验证', '尚未核对', '未验证', '电脑生成', '自动翻译', '機器翻譯'),
    'fr': ('Traduction automatique', 'fait par une machine', 'généré par IA', 'intelligence artificielle', 'non vérifié', 'pas encore vérifiée', 'générée par ordinateur'),
}
ALLOWED = {
    'es': ('Borrador', 'Esta traducción es un borrador: todavía no la han revisado hablantes del idioma.', 'Avisar de una línea', 'María dijo', 'automáticamente'),
    'zh': ('草稿', '这份译文是草稿：以这种语言为母语的人尚未审阅。', '报告一行', '神爱世人'),
    'fr': ('Brouillon', 'Cette traduction est un brouillon : des locuteurs de la langue ne l\'ont pas encore relue.', 'Signaler une ligne', 'il a dit'),
}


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

    def test_the_word_lists_of_each_later_language_catch_what_they_must(self):
        for code, words in CAUGHT.items():
            for w in words:
                self.assertTrue(i18n_tool.FORBIDDEN[code].search(w), (code, w))
        for code, words in ALLOWED.items():  # Draft, and "speakers have not yet reviewed it", are the allowed words
            for w in words:
                self.assertFalse(i18n_tool.FORBIDDEN[code].search(w), (code, w))

    def test_the_strings_of_every_later_language_say_nothing_of_it_either(self):
        """Every strings file the build carries (site_parts.LANGS): a value may not say how a text was made, unless the
        English it translates is itself about that (a proposal that describes its method)."""
        about = re.compile(r'(?<![A-Za-z])AI(?![A-Za-z])|machine|automatic|computer', re.I)
        for code in site_parts.CODES:
            if code in ('en', 'ja'):
                continue
            d, word = site_parts.strings(code), i18n_tool.FORBIDDEN[code]
            hits = [(code, k[:60], v[:60]) for sec in ('text', 'blocks', 'pageNote') for k, v in d.get(sec, {}).items()
                    if isinstance(v, str) and word.search(v) and not about.search(k) and 'Open Scriptures' not in k]
            hits += [(code, k, v[:60]) for k, v in i18n_tool.flat({'meta': d.get('meta', {}), 'ui': d.get('ui', {}), 'note': d.get('note', '')}) if word.search(v)]
            self.assertEqual(hits, [])

    def test_the_draft_line_of_a_language_keeps_to_the_one_label(self):
        en = site_parts.DRAFT_EN
        self.assertEqual(en['label'], 'Draft')
        self.assertIsNone(EN.search(' '.join(en.values())))
        self.assertIn('speakers of this language have not yet reviewed it', en['text'])


if __name__ == '__main__':
    unittest.main()
