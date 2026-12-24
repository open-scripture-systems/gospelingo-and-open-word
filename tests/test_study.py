"""Full word study: distribution, forms, same-rendering words."""
import json, os, sys, unittest
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
from ows import api, study  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LEXICON = ROOT / 'frontends' / 'lexicon.json'


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = api.connect()

    def test_skenoo_distribution_and_forms(self):
        s = study.study(self.con, 'G4637')
        self.assertEqual({b['book']: b['count'] for b in s['by_book']}, {'Jhn': 1, 'Rev': 4})
        self.assertEqual(sum(f['count'] for f in s['forms']), 5)
        self.assertEqual(s['forms'][0]['parse']['pos'], 'verb')

    def test_skenoo_same_rendering_includes_katoikeo(self):
        s = study.study(self.con, 'G4637')
        self.assertIn('G2730', [x['strongs'] for x in s['same_rendering']])  # katoikeo, "dwell"
        self.assertTrue(all(x['as'] == 'dwell' for x in s['same_rendering']))

    def test_dikaiosyne_matthew_share(self):
        s = study.study(self.con, 'G1343')
        by = {b['book']: b['count'] for b in s['by_book']}
        self.assertEqual(sum(by.values()), 92)
        self.assertEqual(by['Mat'], 7)
        self.assertEqual(max(by, key=by.get), 'Rom')

    def test_unknown_lemma(self):
        self.assertIsNone(study.study(self.con, 'G9999'))


class LabelsOnThePages(unittest.TestCase):
    """The word shown for a group is one the translations used, never the stem it is grouped by ("belov")."""

    @unittest.skipUnless(LEXICON.exists(), 'frontends/lexicon.json is not built (make pages)')
    def test_word_study_page(self):
        rings = json.loads(LEXICON.read_text(encoding='utf-8'))['lemmas']['G0025'][5]
        shown = {label for top, _ in rings.values() for label in top}
        self.assertIn('beloved', shown)
        self.assertNotIn('belov', shown)

    def test_study_workspace_files(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        import build_workspace as bw
        rows = [(3, 3, v, '%d:1' % v, 'form', 'V-PAI-3S', ('Jhn', 3, v, 1), 1) for v in (1, 2, 3)]
        rend = {('Jhn', 3, 1, 1): {'BSB': ('beloved', 'belov', 'beloved'), 'ULT': ('loved', 'loved', 'loved')},
                ('Jhn', 3, 2, 1): {'BSB': ('my beloved', 'belov', 'my beloved')}}
        with TemporaryDirectory() as tmp, mock.patch.object(bw, 'OUT', Path(tmp)):
            wrote = {}
            with mock.patch.object(bw, 'write', lambda path, data: wrote.__setitem__(path.parent.name, data)):
                bw.write_word_study({'G0025': rows}, rend, {}, defaultdict(dict))
        entry = wrote['ws']['G0025']
        self.assertEqual(entry['r']['BSB'], {'t': ['beloved', 'my beloved'], 'k': [0, 0], 'l': ['beloved'], 'x': [0, 1, -1]})
        self.assertEqual(entry['same'][0], 'beloved')
        self.assertEqual(wrote['ws-sa']['words']['G0025']['ULT']['l'], ['loved'])


if __name__ == '__main__':
    unittest.main()
