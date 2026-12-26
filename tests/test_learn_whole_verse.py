"""The first lessons of a course cut from one verse open with the whole verse: every piece with its meaning, before any
letter table or single word, so a beginner has understood John 3:16 in the first minute and not only at lesson R6.
Holds for the units in use and for the two kept as a way back (Reina-Valera 1909, CUV 1919)."""
import glob, json, os, unittest

LEARN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontends', 'learn')
UNITS = sorted(p for p in glob.glob(os.path.join(LEARN, '*-unit1*.json')) if any(n in p for n in ('spanish', 'chinese', 'urdu')))


class WholeVerseFirst(unittest.TestCase):
    def test_units_are_found(self):
        self.assertEqual(len(UNITS), 5, UNITS)

    def test_first_three_lessons_open_with_the_whole_verse(self):
        for path in UNITS:
            with open(path, encoding='utf8') as f:
                U = json.load(f)
            size = {v['ref']: len(v['pieces']) for v in U['verses']}
            for L in U['lessons'][:3]:
                with self.subTest(unit=os.path.basename(path), lesson=L['id']):
                    self.assertEqual(L['do'][0], 'pieces')
                    self.assertEqual(L['do'].count('pieces'), 1)
                    self.assertEqual(L.get('pieces'), list(range(1, size[L['verse']] + 1)))  # all of it, in order

    def test_every_piece_has_a_meaning(self):
        for path in UNITS:
            with open(path, encoding='utf8') as f:
                U = json.load(f)
            for v in U['verses']:
                self.assertTrue(all(m.strip() for _, m in v['pieces']), (os.path.basename(path), v['ref']))


if __name__ == '__main__':
    unittest.main()
