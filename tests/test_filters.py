"""Grammar highlighting: morph parsing and passage rules, checked against independent counts from the same TAGNT rows."""
import os, re, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
from ows import api, filters  # noqa: E402

IMPERATIVE = {'name': 'Commands', 'where': {'pos': 'verb', 'mood': 'imperative'}}
AORIST_IND = {'name': 'Aorist indicative', 'where': {'pos': 'verb', 'tense': 'aorist', 'mood': 'indicative'}}
LOGOS = {'name': 'logos', 'where': {'strongs': 'G3056'}}


class Morph(unittest.TestCase):
    def test_finite_verb(self):
        p = filters.parse_morph('V-2AAI-3S')
        self.assertEqual((p['pos'], p['tense'], p['voice'], p['mood'], p['person'], p['number']),
                         ('verb', 'aorist', 'active', 'indicative', 'third', 'singular'))

    def test_participle(self):
        p = filters.parse_morph('V-PAP-VPM')
        self.assertEqual((p['mood'], p['case'], p['number'], p['gender']), ('participle', 'vocative', 'plural', 'masculine'))

    def test_noun_and_crasis(self):
        self.assertEqual(filters.parse_morph('N-GSF')['case'], 'genitive')
        self.assertEqual(filters.parse_morph('CONJ + G1563=ADV')['pos'], 'conjunction')

    def test_ranges(self):
        self.assertEqual(filters.parse_range('Mat.5.1-7.29'), ('Mat', (5, 1), (7, 29)))
        self.assertEqual(filters.parse_range('Jhn.1.1-18'), ('Jhn', (1, 1), (1, 18)))
        self.assertEqual(filters.parse_range('Mat.5'), ('Mat', (5, 1), (5, 999)))
        with self.assertRaises(ValueError):
            filters.parse_range('Matthew 5')

    def test_a_range_from_a_whole_chapter_keeps_its_last_verse(self):
        self.assertEqual(filters.parse_range('Mat.5-7.10'), ('Mat', (5, 1), (7, 10)))
        self.assertEqual(filters.parse_range('Mat.5-7'), ('Mat', (5, 1), (7, 999)))

    def test_a_range_that_runs_backwards_is_refused(self):
        for spec in ('Jhn.3.16-14', 'Mat.7-5', 'Mat.7.1-5.1'):
            with self.subTest(spec), self.assertRaises(ValueError):
                filters.parse_range(spec)


class Passage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = api.connect()

    def independent(self, sql_where, args):
        return self.con.execute('SELECT count(*) FROM word WHERE book="Mat" AND ch BETWEEN 5 AND 7 AND ' + sql_where,
                                args).fetchone()[0]

    def test_sermon_on_the_mount_imperatives(self):
        r = filters.passage(self.con, 'Mat.5.1-7.29', [IMPERATIVE, AORIST_IND])
        want = self.independent("morph GLOB 'V-*[PIFARL][AMPEDONQX]M-*'", ())
        self.assertGreaterEqual(want, 40)
        self.assertEqual(r['counts']['Commands'], want)
        self.assertEqual(r['verses'][0]['ref'], 'Mat 5:1')
        self.assertEqual(r['verses'][-1]['ref'], 'Mat 7:29')
        self.assertEqual(len(r['verses']), 48 + 34 + 29)

    def test_john_prologue_logos(self):
        r = filters.passage(self.con, 'Jhn.1.1-18', [LOGOS])
        self.assertEqual(r['counts']['logos'], 4)  # Jhn 1:1 (x3) and 1:14

    def test_hits_marked_on_words(self):
        r = filters.passage(self.con, 'Jhn.1.14', [LOGOS])
        hit = [w for v in r['verses'] for w in v['words'] if w['hits']]
        self.assertEqual(len(hit), 1)
        self.assertTrue(hit[0]['greek'].startswith('λόγος') or hit[0]['greek'].startswith('Λόγος'))


if __name__ == '__main__':
    unittest.main()
