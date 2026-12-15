"""The Screen Guide's Japanese sayings are the Freedom Bible (jpnm) as its source files read today, mark for mark.
The guide once read a JSONL copy made on 2026-11-25 from an older edition, and Mark 2:22 showed 「ぶどう酒は」 where the
text reads 「新しいぶどう酒は」. Kentaro chose the main text (2026-12-14, "A（新しいを入れる）")."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
USFM = os.path.join(ROOT, 'data', 'raw', 'jpnm', 'usfm')
DATA = os.path.join(ROOT, 'bench', 'screen', 'data')


@unittest.skipUnless(os.path.isdir(USFM), 'needs data/raw/jpnm/usfm (scripts/fetch_data.sh)')
class ScreenGuideJapanese(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import export_screen_guide as G
        cls.G, cls.V = G, G.verse_texts(G.TEXTS)

    def test_mark_2_22_keeps_new_wine(self):
        self.assertIn('そんなことをすれば、新しいぶどう酒は革袋を破って', self.V['jpnm']['Mrk.2.22'])
        with open(os.path.join(DATA, 'the-chosen-s3.json'), encoding='utf8') as f:
            s3 = json.load(f)
        said = [j['saying_ja'] for e in s3['episodes'] for sc in e['scenes'] for j in sc.get('jesus_words') or []
                if j.get('ref') == 'Mrk.2.22']
        self.assertTrue(said)
        for t in said:
            self.assertIn('新しいぶどう酒は革袋を破って', t)

    def test_every_saying_with_a_reference_is_todays_text(self):
        for _, name in self.G.HUB_FILES:
            path = os.path.join(DATA, name)
            if not os.path.exists(path):
                continue
            with open(path, encoding='utf8') as f:
                raw = json.load(f)
            for e in raw.get('episodes', []) + [{'scenes': raw.get('unplaced_scenes') or []}]:
                for sc in e['scenes']:
                    for j in sc.get('jesus_words') or []:
                        if j.get('ref'):
                            self.assertEqual(j['saying_ja'], self.G.passage(j['ref'], self.V['jpnm']), (name, sc['id']))
                            self.assertEqual(j['saying'], self.G.passage(j['ref'], self.V['bsb']), (name, sc['id']))


if __name__ == '__main__':
    unittest.main()
