"""The word-for-word links of the Gospelingo verse units (scripts/anaf_links.py, scripts/learn_pairs.py word_for_word)."""
import csv, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import anaf_links, learn_pairs


class AnafLinks(unittest.TestCase):
    def test_links_fit_the_verses(self):
        anaf_links.check()

    def test_every_verse_of_every_bible_has_words(self):
        """Every unit verse, Old Testament included, has content words with a piece in each Bible of the app, and every
        word stands in its verse as written."""
        pv = json.load(open(os.path.join(ROOT, 'frontends', 'learn', 'pair-verses.json'), encoding='utf8'))['texts']
        eng = json.load(open(os.path.join(ROOT, 'frontends', 'learn', 'text-eng.json'), encoding='utf8'))['verses']
        verses = {'en': {r: {'text': t, 'pieces': [{'text': t}]} for r, t in eng.items()}}
        for lang, d in pv.items():
            verses[lang] = {r: {'text': t, 'pieces': [{'text': t}]} for r, t in d['verses'].items()}
        w = learn_pairs.word_for_word(verses, set(verses))
        for lang in verses:
            for ref, v in verses[lang].items():
                words = w[ref][lang]
                self.assertGreaterEqual(len(words), 2 if ref.split('.')[0] in ('Gen', 'Psa') else 1, (lang, ref))
                for sn, form, piece, src in words:
                    self.assertNotIn(sn, learn_pairs.STOP)
                    self.assertIn(src, ('t', 'a'))
                    for part in form.split(' … '):
                        self.assertIn(part, v['text'], (lang, ref, form))
        for lang in ('ja', 'zh', 'ur'):  # the Old Testament, which the eflomal concordance does not cover
            self.assertTrue(any(x[3] == 'a' for x in w['Gen.1.1'][lang]), lang)

    def verses(self):
        L = learn_pairs
        pv = json.load(open(L.VERSES_FILE, encoding='utf8'))['texts']
        eng = json.load(open(os.path.join(L.LEARN, 'text-eng.json'), encoding='utf8'))['verses']
        return {k: {r: {'text': t, 'pieces': [{'text': t}]} for r, t in d.items()}
                for k, d in [('en', eng)] + [(k, d['verses']) for k, d in pv.items()]}

    def test_links_left_out_stay_out(self):
        """Every row of left-out.tsv names a link the data still has (a row that fits nothing is out of date), gives its
        reason, and is not shown."""
        v = self.verses()
        every = learn_pairs.word_for_word(v, set(v), out_list=set())
        shown = learn_pairs.word_for_word(v, set(v))
        with open(learn_pairs.LEFT_OUT_FILE, encoding='utf8') as f:
            rows = list(csv.DictReader(f, delimiter='\t'))
        self.assertEqual(len(rows), len(learn_pairs.left_out()))
        for r in rows:
            self.assertTrue(r['reason'], r)
            self.assertIn((r['strong'], r['form']), [(w[0], w[1]) for w in every[r['ref']][r['lang']]], r)
            self.assertNotIn((r['strong'], r['form']), [(w[0], w[1]) for w in shown[r['ref']][r['lang']]], r)

    def test_no_negation_and_no_grammar_word_alone(self):
        for lang, form in (('ja', '恐れない'), ('ja', '打ち勝たなかった'), ('en', 'shall not perish'), ('es', 'de'), ('es', 'a'), ('ur', 'کو')):
            self.assertFalse(learn_pairs.form_ok(lang, form), form)
        for lang, form in (('ja', '滅びる'), ('en', 'nothing'), ('es', 'nada'), ('zh', '灭亡'), ('ur', 'نام')):
            self.assertTrue(learn_pairs.form_ok(lang, form), form)
        v = self.verses()
        for ref, langs in learn_pairs.word_for_word(v, set(v)).items():
            for lang, words in langs.items():
                for w in words:
                    self.assertTrue(learn_pairs.form_ok(lang, w[1]), (ref, lang, w))

    def test_a_word_stands_in_its_own_piece(self):
        """子 (the Son) is not looked for inside 弟子 (disciple), and a word over two pieces goes to the one that holds most of it."""
        cut = {'ja': ('Mat.28.19', ['弟子とし、', '父と子と聖霊の'], 'G5207', 1), 'en': ('Psa.23.3', ['for the sake of', 'His name.'], 'H8034', 1)}
        v = self.verses()
        for lang, (ref, pieces, strong, want) in cut.items():
            one = {lang: {ref: {'text': v[lang][ref]['text'], 'pieces': [{'text': p} for p in pieces]}}}
            got = {w[0]: w[2] for w in learn_pairs.word_for_word(one, {lang})[ref][lang]}
            self.assertEqual(got[strong], want, lang)

    def test_the_pieces_screen_of_a_pair_shows_the_words(self):
        """The verse in pieces draws each piece's words from the learner's own Bible, and nothing under a piece without one."""
        app = open(os.path.join(ROOT, 'frontends', 'learn', 'index.html'), encoding='utf8').read()
        body = app[app.index('function mixLesson'):]
        step = body[body.index("T('mixPiecesD')"):body.index('var size')]
        self.assertIn('(p.meaning ? ', step)
        self.assertIn('esc(p.meaning)', step)

    def test_the_missing_word_is_blanked_in_any_writing(self):
        """The gap of a pair is found by letters of any script; \\b alone never found a Chinese word, or "amó"."""
        app = open(os.path.join(ROOT, 'frontends', 'learn', 'index.html'), encoding='utf8').read()
        gap = app[app.index('function gapLine'):app.index('function answerOf')]
        self.assertIn("(?!\\\\p{L})', 'u') : new RegExp('()' + w)", gap)
        self.assertNotIn("new RegExp('\\\\b'", gap)

    def test_a_piece_that_says_not_is_never_shown_as_its_opposite(self):
        app = open(os.path.join(ROOT, 'frontends', 'learn', 'index.html'), encoding='utf8').read()
        self.assertIn("says(t, p.text) && !says(f, g.join(gj)) ? '' : g.join(gj)", app)
        N = learn_pairs.PIECE_NEGATION
        for lang, piece in (('es', 'No temeré algún mal,'), ('es', 'Nada me faltará.'), ('en', 'For God did not send'), ('ja', '誘惑に陥らせず、'),
                            ('ja', 'だれも滅びることなく、'), ('zh', '也不怕遭害，'), ('zh', '我必一无所缺。'), ('ur', 'ہلاک نہ ہو')):
            self.assertTrue(re.search(N[lang], piece, flags=re.I), piece)
        for lang, piece in (('es', 'Todas las cosas'), ('en', 'He leads me'), ('ja', '恵みの賜物は、'), ('zh', '领我到幽静的溪水旁。'), ('ur', 'کے نام سے')):
            self.assertFalse(re.search(N[lang], piece, flags=re.I), piece)

    def test_the_pieces_screen_says_the_links_are_not_checked(self):
        """One line beside the linked words, asked for by the release coordinator on 2026-12-23. It is an exception to the rule
        of 2026-12-10 (no made-by-AI or not-checked notes in the app, tests/test_learn.py) and waits for the owner's yes."""
        app = open(os.path.join(ROOT, 'frontends', 'learn', 'index.html'), encoding='utf8').read()
        self.assertIn("T('mixPiecesD') + '</p>' + wfwNote(v)", app)
        self.assertEqual(app.count('data-wfw-note'), 2)
        for code in ('es', 'zh', 'fr'):
            ui = json.load(open(os.path.join(ROOT, 'frontends', 'learn', 'ui-%s.json' % code), encoding='utf8'))['ui']
            self.assertTrue(ui['index:wfwNote'][1], code)


if __name__ == '__main__':
    unittest.main()
