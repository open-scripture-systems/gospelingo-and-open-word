"""One edition of the Berean Standard Bible on the whole site: the publisher's own text, named in data/sources/bsb/edition.json.

Until 2026-12-31 two were in use: the study space and the learning app read an older copy (BSB.json, from another project),
the tool pages read the publisher's translation tables, and 1,034 verses had other words on one page than on the other
(Matthew 27:38, Acts 27:23, Romans 4:1)."""
import glob, json, os, re, sqlite3, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from ows import bsb  # noqa: E402
from ows.build import BOOKS  # noqa: E402
from ows.passage import OSIS  # noqa: E402

WS = os.path.join(ROOT, 'frontends', 'workspace', 'data')
DB = os.path.join(ROOT, 'data', 'ows.sqlite')


def load(*path):
    with open(os.path.join(ROOT, *path), encoding='utf8') as f:
        return json.load(f)


def comma(verses):
    """The comparison page writes a comma for a dash; nothing else may differ."""
    return {k: re.sub(r'\s*\u2014\s*', ', ', t).rstrip() for k, t in verses.items()}


class TheEdition(unittest.TestCase):
    def test_the_record_names_source_date_and_licence(self):
        e = bsb.edition()
        self.assertEqual((e['url'], e['licence'], e['verses']), ('https://bereanbible.com/bsb.txt', 'Public domain', 31102))
        self.assertRegex(e['sha256'], r'^[0-9a-f]{64}$')
        for key in ('file_date', 'retrieved'):
            self.assertRegex(e[key], r'^20\d\d-\d\d-\d\d$')

    def test_no_code_reads_verse_text_from_the_tables_or_another_copy(self):
        """Only the word links, the Strong's numbers of a word and the interlinear reader open the tables; the reader is held to the text by test_reader."""
        allowed = {'scripts/bsb_links.py', 'scripts/export_reader.py', 'scripts/bsb_xlsx_to_tsv.py', 'scripts/learn_pairs.py', 'src/ows/build.py', 'src/ows/hebrew.py'}
        for path in glob.glob(os.path.join(ROOT, 'src', 'ows', '*.py')) + glob.glob(os.path.join(ROOT, 'scripts', '*.py')):
            name = os.path.relpath(path, ROOT)
            with open(path, encoding='utf8') as f:
                code = f.read()
            if re.search(r"""['"](?:data/raw/)?bsb\.tsv['"]""", code):
                self.assertIn(name, allowed)


@unittest.skipUnless(os.path.exists(bsb.TEXT), 'needs data/raw/bsb/bsb.txt (scripts/fetch_data.sh)')
class EveryPage(unittest.TestCase):
    maxDiff = 2000

    def same(self, got, want, least):
        self.assertGreaterEqual(len(got), least)
        self.assertEqual([(k, t, want.get(k)) for k, t in sorted(got.items()) if t != want.get(k)][:3], [])

    def test_the_text_is_the_whole_bible(self):
        t = bsb.verses(OSIS)
        self.assertEqual(len(t), bsb.edition()['verses'] - bsb.edition()['verses_without_text'])
        self.assertEqual(t['Num', 2, 4], 'and his division numbers 74,600.')
        self.assertEqual(t['John', 11, 35], 'Jesus wept.')

    @unittest.skipUnless(os.path.exists(os.path.join(WS, 'manifest.json')), 'run scripts/build_workspace.py first')
    def test_the_study_space(self):
        want, got = bsb.verses(), {}
        last = ('2Co', 13)                # shown by the verse numbers of the Greek: 12 and 13 of the BSB are one verse there
        want[last + (12,)], want[last + (13,)] = want[last + (12,)] + ' ' + want[last + (13,)], want.pop(last + (14,))
        for path in glob.glob(os.path.join(WS, 't', 'bsb', '*', '*.json')):
            with open(path, encoding='utf8') as f:
                d = json.load(f)
            got.update({(d['book'], d['chapter'], int(v)): t for v, t in d['v'].items() if t})
        self.same(got, want, 31085)

    @unittest.skipUnless(os.path.exists(DB), 'needs data/ows.sqlite')
    def test_the_database_of_the_tool_pages(self):
        con = sqlite3.connect(DB)
        self.same({(b, c, v): t for b, c, v, t in con.execute('SELECT book, ch, vs, text FROM bsb')}, bsb.verses(OSIS), 31086)
        self.same({(b, c, v): t for b, c, v, t in con.execute('SELECT book, ch, vs, text FROM verse_text')}, comma(bsb.verses()), 7900)

    @unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'frontends', 'compare', 'data', 'index.json')), 'run make pages first')
    def test_the_comparison_page(self):
        got = {}
        for path in glob.glob(os.path.join(ROOT, 'frontends', 'compare', 'data', '*.*.json')):
            b, c = os.path.basename(path)[:-5].split('.')
            with open(path, encoding='utf8') as f:
                got.update({(b, int(c), v[0]): v[1] for v in json.load(f)['v']})
        self.same(got, comma(bsb.verses()), 7900)

    def test_the_learning_app(self):
        want = bsb.verses()
        found = {}
        for ref, v in load('frontends', 'learn', 'text-eng.json')['verses'].items():
            b, c, n = ref.split('.')
            found[b, int(c), int(n)] = v if isinstance(v, str) else v.get('text', v.get('t'))
        self.same(found, want, 20)
        for name in ('cards-eng-1.json', 'cards-eng-2.json'):
            for card in load('frontends', 'learn', name)['cards']:
                b, c, n = card['ref'].split('.')
                self.assertEqual(' '.join(p['text'] for p in card['pieces']), want[b, int(c), int(n)], card['ref'])

    def test_the_tract(self):
        code = dict(zip(OSIS[39:], BOOKS))
        for st in load('data', 'tract', 'gospel.json')['en']['steps']:
            b, c, v = st['ref'].split('.')
            self.assertEqual(st['verse'], bsb.verses()[code[b], int(c), int(v)], st['ref'])


if __name__ == '__main__':
    unittest.main()
