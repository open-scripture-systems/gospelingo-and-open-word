"""Interlinear Reader export: English order, alignment to the original word, and links into Word Study."""
import glob, json, os, re, sqlite3, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'frontends', 'reader', 'data')
DB = os.path.join(ROOT, 'data', 'ows.sqlite')


def chapter(ref):
    with open(os.path.join(DATA, ref + '.json'), encoding='utf8') as f:
        return json.load(f)


def verse(ref, v):
    return dict((x[0], x[1]) for x in chapter(ref)['v'])[v]


def nfc(s):
    import unicodedata
    return unicodedata.normalize('NFC', s)


def letters(s):
    return re.sub(r'[^a-z]', '', s.lower())


@unittest.skipUnless(os.path.exists(os.path.join(DATA, 'index.json')), 'run scripts/export_reader.py first')
class Reader(unittest.TestCase):
    def test_all_66_books_and_chapter_counts(self):
        with open(os.path.join(DATA, 'index.json'), encoding='utf8') as f:
            books = {b['c']: b for b in json.load(f)}
        self.assertEqual(len(books), 66)
        self.assertEqual((books['Gen']['ch'], books['Psa']['ch'], books['Mat']['ch'], books['Rev']['ch']), (50, 150, 28, 22))
        self.assertEqual((books['Gen']['lang'], books['Jhn']['lang']), ('he', 'el'))
        self.assertEqual(len(glob.glob(os.path.join(DATA, '*.json'))) - 1, sum(b['ch'] for b in books.values()))

    def test_skenoo_in_john_1_14(self):
        hit = [w for w in verse('Jhn.1', 14) if w[4] == 'G4637']
        self.assertEqual(len(hit), 1)
        self.assertIn('made His dwelling', hit[0][0])
        self.assertEqual(hit[0][1], 'ἐσκήνωσεν')

    def test_english_order_is_the_verse_text(self):
        con = sqlite3.connect(DB)
        for book, ref, c, v in [('Jhn', 'Jhn.1', 1, 14), ('Gen', 'Gen.1', 1, 1), ('Psa', 'Psa.23', 23, 1), ('Rom', 'Rom.8', 8, 28)]:
            row = con.execute('select text from bsb where book in (?,?) and ch=? and vs=?', (book, {'Jhn': 'John', 'Gen': 'Gen', 'Psa': 'Ps', 'Rom': 'Rom'}[book], c, v)).fetchone()
            self.assertIsNotNone(row, ref)
            self.assertEqual(letters(' '.join(w[0] for w in verse(ref, v))), letters(row[0]), ref)

    @unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'data', 'raw', 'bsb.tsv')), 'needs data/raw/bsb.tsv')
    def test_every_verse_reads_as_the_bsb_with_every_mark(self):
        """The English words of a verse, put together as the page's copy button does, are the verse. Until 2026-12-31 the marks
        on rows without an English word were dropped, and about 7,000 verses missed a comma, a period or a closing quote."""
        sys.path.insert(0, os.path.join(ROOT, 'src'))
        from ows.build import BOOKS
        from ows.hebrew import OT
        from ows.passage import OSIS, _bsb_all
        code = dict(zip(OSIS, OT + BOOKS))
        want = {(code[b], c, v): t for b, c, v, t in _bsb_all()}
        got = {}
        for path in glob.glob(os.path.join(DATA, '*.*.json')):
            b, c = os.path.basename(path)[:-5].split('.')
            for v, rows, _order in chapter('%s.%s' % (b, c))['v']:
                t = ' '.join(w[0] for w in rows if w[0])
                t = re.sub(r'([\u2018\u201c(])\s+', r'\1', re.sub(r'\s+([,.;:!?\u2019\u201d)])', r'\1', t))
                got[(b, int(c), v)] = re.sub(r'\s*\u2014\s*', '\u2014', t)
        self.assertGreater(len(got), 31000)
        self.assertEqual([(k, t, want.get(k, '')) for k, t in sorted(got.items()) if t != want.get(k, '')][:5], [])
        self.assertEqual(set(want) - set(got), set())

    def test_hesed_links_to_hebrew_word_study(self):
        with open(os.path.join(ROOT, 'frontends', 'hlexicon.json'), encoding='utf8') as f:
            lem = json.load(f)['lemmas']
        words = [w for w in verse('Psa.136', 1) if w[4] and w[4].startswith('H2617')]
        self.assertTrue(words)
        self.assertIn(words[0][4], lem)

    def test_no_markup_or_untranslated_rows(self):
        for ref in ['Gen.1', 'Psa.3', 'Deu.32', 'Heb.1', 'Rev.22']:
            for _, rows, _order in chapter(ref)['v']:
                for w in rows:
                    self.assertNotRegex(w[0], r'[<>|{}]|^\.|^-$|vvv', (ref, w))
                    self.assertTrue(w[0] and w[1], (ref, w))

    def test_hebrew_letters_read_qamets_hatuf_and_silent_shewa(self):
        # Ezekiel 9:1 "in my ears": the Berean tables print four syllables with a long a and a sounded shewa
        word = [w for w in verse('Ezk.9', 1) if w[4] and w[4].startswith('H0241')][0]
        self.assertEqual(word[2], 'bə·ʾoz·nay')
        gate = [w for _, rows, _ in chapter('Ezk.9')['v'] for w in rows if w[4] and w[4].startswith('H8179')]
        self.assertTrue(gate and all(w[2].startswith('ša·ʿar') for w in gate), gate)  # ayin, not the aleph mark
        sys.path.insert(0, os.path.join(ROOT, 'scripts', 'translit'))
        import translit
        # a Qal perfect keeps its long a and sounded shewa, where the same letters as a noun would have qamets hatuf
        self.assertTrue(translit.plain('Conjunctive waw | Verb - Qal - Conjunctive perfect - third person common plural'))
        self.assertFalse(translit.plain('Verb - Qal - Imperative - masculine singular'))
        got = translit.letters({('וְחָרְב֖וּ', True), ('וְחָרְב֖וּ', False)})
        self.assertEqual((got[('וְחָרְב֖וּ', True)], got[('וְחָרְב֖וּ', False)]), ('wə·ḥā·rə·bû', 'wə·ḥor·bû'))

    def test_original_order_lists_every_word_once(self):
        for ref, v, first in [('Gen.1', 1, 'בְּרֵאשִׁ֖ית'), ('Num.14', 28, 'אֱמֹ֣ר'), ('Jhn.1', 1, 'Ἐν')]:
            row = [x for x in chapter(ref)['v'] if x[0] == v][0]
            rows, order = row[1], row[2]
            self.assertEqual(sorted(o for o in order if isinstance(o, int)), list(range(len(rows))), ref)
            lead = order[0]
            self.assertEqual(nfc(rows[lead][1] if isinstance(lead, int) else lead[0]), nfc(first), ref)
        # Genesis 1:1 has the object marker, which has no English of its own: it is in the Hebrew order only
        order = [x for x in chapter('Gen.1')['v'] if x[0] == 1][0][2]
        self.assertEqual([nfc(o[0]) for o in order if not isinstance(o, int)], [nfc('אֵ֥ת')])

    def test_every_greek_key_is_a_word_study_entry(self):
        with open(os.path.join(ROOT, 'frontends', 'lexicon.json'), encoding='utf8') as f:
            lem = json.load(f)['lemmas']
        keys = {w[4] for _, rows, _order in chapter('Jhn.1')['v'] for w in rows if w[4]}
        self.assertTrue(keys)
        self.assertTrue(keys <= set(lem), keys - set(lem))



class ReaderPage(unittest.TestCase):
    def test_original_order_lights_both_lines(self):
        # Original word order puts the English sentence under the verse; a word and its English share data-r,
        # the English-order row, so pointing at either lights both (rows map one to one, see the order test above)
        with open(os.path.join(ROOT, 'frontends', 'reader', 'template.html'), encoding='utf8') as f:
            s = f.read()
        self.assertIn('class="eline"', s)
        self.assertIn('data-r="${rowOf(i)}"', s)
        self.assertIn('class="ew" data-v="${v}" data-r="${r}"', s)
        for ev in ('mouseover', 'focusin', 'mouseout', 'focusout'):
            self.assertIn("'%s'" % ev, s)

if __name__ == '__main__':
    unittest.main()
