"""The Berean Standard Bible text of the bsb table (src/ows/passage.py) keeps every mark of the BSB: the closing quotation
marks, parentheses and dashes that the tables put in their End text column. Until 2026-12-14 that column was left out and
1,849 verses lost a closing mark (Matthew 9:9 read "Follow Me, He told him"). The sample below is the BSB text, mark for
mark; the totals compare the whole table with the opening marks it carries."""
import os, re, sqlite3, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
DB = os.path.join(ROOT, 'data', 'ows.sqlite')
TABLES = os.path.join(ROOT, 'data', 'raw', 'bsb.tsv')

# Berean Standard Bible (public domain), as printed: one verse per kind of mark the End text column carries, then a chapter
# that begins inside a speech (the tables write [“]), a dash, and a verse with words of its own in the End text column
SAMPLE = {
    ('Matt', 9, 9): 'As Jesus went on from there, He saw a man named Matthew sitting at the tax booth. “Follow Me,” He told him, and Matthew got up and followed Him.',
    ('Luke', 5, 10): 'and so were his partners James and John, the sons of Zebedee. “Do not be afraid,” Jesus said to Simon. “From now on you will catch men.”',
    ('Gen', 14, 3): 'The latter five came as allies to the Valley of Siddim (that is, the Salt Sea).',
    ('Gen', 25, 30): 'He said to Jacob, “Let me eat some of that red stew, for I am famished.” (That is why he was also called Edom.)',
    ('John', 15, 1): '“I am the true vine, and My Father is the keeper of the vineyard.',
    ('Gen', 1, 5): 'God called the light “day,” and the darkness He called “night.” And there was evening, and there was morning\u2014the first day.',
    ('Exod', 38, 28): 'With the 1,775 shekels of silver he made the hooks for the posts, overlaid their tops, and supplied bands for them.',
}


@unittest.skipUnless(os.path.exists(TABLES), 'needs data/raw/bsb.tsv (scripts/fetch_data.sh)')
class BsbMarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from ows import passage
        cls.text = {(b, c, v): t for b, c, v, t in passage._bsb_all()}

    def test_sample_verses_are_the_bsb_mark_for_mark(self):
        for ref, want in SAMPLE.items():
            self.assertEqual(self.text[ref], want, ref)

    def test_no_verse_shows_a_mark_of_the_tables(self):
        # until 2026-12-31 the Passage Companion opened 61 verses with [“], and the comparison page ended 9 with ’’
        from ows import build
        compare = {(b, c, v): t for b, _, c, v, t in build.bsb_verses()}
        for name, text in (('passage', self.text), ('compare', compare)):
            self.assertEqual({k: t for k, t in text.items() if re.search(r'[\[\]{}|<>]|vvv|’’|  ', t)}, {}, name)
        self.assertEqual(compare[('Jhn', 15, 1)], SAMPLE[('John', 15, 1)])
        self.assertTrue(compare[('Mat', 19, 30)].endswith('the last will be first.'))

    def test_nearly_every_opening_quotation_mark_is_closed(self):
        # a speech that runs on into the next verse opens again there without closing, so a few dozen stay open
        opened = sum(t.count('“') for t in self.text.values())
        closed = sum(t.count('”') for t in self.text.values())
        self.assertGreater(closed, opened * 0.98, (opened, closed))

    @unittest.skipUnless(os.path.exists(DB), 'needs data/ows.sqlite')
    def test_the_database_holds_the_same_text(self):
        con = sqlite3.connect(DB)
        for (b, c, v), want in SAMPLE.items():
            got = con.execute('SELECT text FROM bsb WHERE book=? AND ch=? AND vs=?', (b, c, v)).fetchone()
            self.assertEqual(got and got[0], want, (b, c, v))


if __name__ == '__main__':
    unittest.main()
