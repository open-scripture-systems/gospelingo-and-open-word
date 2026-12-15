"""The word-for-word links of the Gospelingo verse units (scripts/anaf_links.py, scripts/learn_pairs.py word_for_word)."""
import json, os, sys, unittest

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


if __name__ == '__main__':
    unittest.main()
