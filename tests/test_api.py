"""Demo cases from the brief, counts checked against STEPBible TAGNT (NA28 words)."""
import os, sys, unicodedata, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
from ows import api  # noqa: E402


class DemoCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = api.connect()

    def test_skenoo_five_occurrences(self):
        refs = [o['ref'] for o in api.concordance(self.con, 'G4637')]
        self.assertEqual(refs, ['Jhn 1:14', 'Rev 7:15', 'Rev 12:12', 'Rev 13:6', 'Rev 21:3'])

    def test_skenoo_wheel_dwell_leads(self):
        w = api.wheel(self.con, 'G4637')
        self.assertEqual(w['occurrences'], 5)
        self.assertEqual(w['lemma']['lemma'], unicodedata.normalize('NFC', 'σκηνόω'))
        for ring in w['rings']:
            if ring['version'] in ('BSB', 'ULT'):
                top = ring['slices'][0]
                self.assertEqual(top['label'], 'dwell', ring)
                self.assertGreaterEqual(top['count'], 3)

    def test_dikaiosyne_counts(self):
        self.assertEqual(api.lemma(self.con, 'G1343')['count'], 92)
        self.assertEqual(len(api.concordance(self.con, 'G1343', book='Mat')), 7)

    def test_dikaios_counts(self):
        self.assertEqual(api.lemma(self.con, 'G1342')['count'], 79)
        self.assertEqual(len(api.concordance(self.con, 'G1342', book='Mat')), 17)

    def test_dikaiosyne_wheel_matthew(self):
        w = api.wheel(self.con, 'G1343', book='Mat')
        self.assertEqual(w['occurrences'], 7)
        bsb = [r for r in w['rings'] if r['version'] == 'BSB'][0]
        self.assertEqual(bsb['slices'][0]['label'], 'righteousness')
        self.assertEqual(sum(s['count'] for s in bsb['slices']) + bsb['unaligned'], 7)

    def test_interlinear_john_1_14(self):
        v = api.verse(self.con, 'Jhn', 1, 14)
        sk = [x for x in v['words'] if x['strongs'] == 'G4637']
        self.assertEqual(len(sk), 1)
        self.assertEqual(sk[0]['renderings']['ULT'], 'dwelled')

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            api.normalize_strongs('skenoo')
        with self.assertRaises(ValueError):
            api.wheel(self.con, 'G4637', book='Genesis')

    def test_sense_key(self):
        self.assertEqual(api.sense_key('he will dwell'), 'dwell')
        self.assertEqual(api.sense_key('dwelling'), 'dwell')
        self.assertEqual(api.sense_key('of righteousness'), 'righteousness')

    def test_the_forms_of_one_verb_are_one_group(self):
        for plain, forms in {'receive': 'received receiving receives', 'take': 'took taken taking', 'carry': 'carried carries carrying',
                             'beg': 'begged begging', 'love': 'loved loves', 'ask': 'asked asks', 'go': 'goes went gone'}.items():
            for f in [plain] + forms.split():
                self.assertEqual(api.sense_key('he will ' + f), plain, f)
        # one spelling, two words, or one and many: these stay apart
        for a, b in (('god', 'gods'), ('love', 'beloved'), ('leave', 'left'), ('lie', 'lay'), ('see', 'seed'), ('bear', 'born'), ('bite', 'bit')):
            self.assertNotEqual(api.sense_key(a), api.sense_key(b), (a, b))

    def test_a_word_of_its_own_is_no_past_form(self):
        self.assertEqual(api.sense_key('they found'), 'find')
        self.assertEqual(api.sense_key('to found'), api.sense_key('founded'))
        self.assertEqual(api.sense_key('with the saw'), 'saw')
        self.assertEqual(api.sense_key('like a rose'), 'like rose')
        self.assertEqual(api.sense_key('he rose'), 'rise')

    def test_the_verb_list_names_each_form_once(self):
        with open(os.path.join(os.path.dirname(api.__file__), 'verb_forms.txt')) as f:
            words = f.read().split()
        self.assertEqual(len(words), len(set(words)))
        self.assertFalse(set(words) & api.STOP)

    def test_receive_and_received_are_one_slice(self):
        """lambano: no ring shows two forms of receive or of take."""
        for r in api.wheel(self.con, 'G2983')['rings']:
            labels = [s['label'] for s in r['slices']]
            self.assertLess(len(set(labels) & {'receive', 'received', 'receiving'}), 2, r['version'])
            self.assertLess(len(set(labels) & {'take', 'took', 'taken', 'taking'}), 2, r['version'])

    def test_sense_labels_are_words_that_were_used(self):
        # a stem that is no rendering is never shown: "beloved", not "belov"
        self.assertEqual(api.sense_labels(['beloved', 'my beloved', 'loved', 'he loved']), {'belov': 'beloved', 'love': 'loved'})
        # a stem that is a word, but not one the translations used here
        self.assertEqual(api.sense_labels(['the evening', 'evening']), {'even': 'evening'})
        # the plain word is still the label when it is used
        self.assertEqual(api.sense_labels(['will dwell', 'dwelling', 'dwelling']), {'dwell': 'dwell'})
        # the commonest rendering wins, and a rendering of small words only keeps them
        self.assertEqual(api.sense_labels(['receiving', 'received', 'received']), {'receive': 'received'})
        self.assertEqual(api.sense_labels(['to him', '']), {'to him': 'to him', '(not rendered)': '(not rendered)'})

    def test_agapao_wheel_says_beloved(self):
        labels = {s['label'] for r in api.wheel(self.con, 'G0025')['rings'] for s in r['slices']}
        self.assertIn('beloved', labels)
        self.assertNotIn('belov', labels)

    def test_every_label_in_the_new_testament_is_a_rendering(self):
        """Over every Greek word: each label is made of words the translations used, and names one group only."""
        said = {}
        for sk, norm in self.con.execute('SELECT w.skey, r.norm FROM word w JOIN rendering r ON r.word_id = w.id'):
            said.setdefault(sk, []).append(norm)
        self.assertGreater(len(said), 5000)
        for sk, norms in said.items():
            names, used = api.sense_labels(norms), {w for n in norms for w in n.split()}
            self.assertEqual(len(set(names.values())), len(names), sk)
            for key, label in names.items():
                self.assertEqual(api.sense_key(label) if label != '(not rendered)' else key, key, (sk, label))
                if label != '(not rendered)':
                    self.assertLessEqual(set(label.split()), used, (sk, label))


if __name__ == '__main__':
    unittest.main()
