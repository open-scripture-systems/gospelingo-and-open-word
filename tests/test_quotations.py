"""Every Bible quotation typed by hand on a page that names its version, letter for letter against that version.

The learning app, the tract, the lessons and the screen guide read their verses from the data and have their own tests. Here
are the quotations people typed into a page, a strings file, a note or a document: "..." (John 1:14, BSB). Three things fail:
a quotation that is not in the verse it names, a quotation that is not in tests/fixtures/quotations.json, and an entry there
that no page has any more. To add a quotation, copy it from the text, add its verse to "verses" and its line to "quoted"
(version, verse, the verse as each page writes it, words).

Not looked at: bench/text and mts (they hold many versions side by side on purpose) and data/jpnm-review (its own tests)."""
import html, json, os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = os.path.join(ROOT, 'data', 'raw', 'bsb.tsv')
PLACES = ['README.md', 'bench/screen', 'data/tract', 'design', 'docs', 'frontends', 'lessons']
SKIP = re.compile(r'/vendor/|^docs/bench/')
VERSION = {'BSB': 'bsb', 'Berean Standard Bible': 'bsb', '口語訳': 'kougo', 'Kougo-yaku': 'kougo'}
NAME = '|'.join(sorted(VERSION, key=len, reverse=True))
MARKS = [r'“([^”]{4,400})”', r'‘([^’]{4,300})’', r'"([^"]{4,400})"', r'«([^»]{4,400})»', r'「([^」]{4,300})」',
         r"(?<!\w)'((?:[^']|'(?=\w)){4,300})'(?!\w)"]
QUOTED = re.compile(r'(?:%s)(?P<after>[^“”"«»「」\'‘]{0,40}?)(?P<name>%s)' % ('|'.join(MARKS), NAME), re.S)
NAMED = re.compile(NAME)
BLOCK = re.compile(r'<blockquote class="ows-verse[^"]*"[^>]*>(.*?)<cite>(.*?)</cite>', re.S)
PLACE = re.compile(r'(?:(?:[1-3]\s)?[^\W\d_]+\s)?\d+:\d+')


def strings(path):
    with open(os.path.join(ROOT, path), encoding='utf8') as f:
        text = f.read()
    if not path.endswith('.json'):
        return [text]
    out, todo = [], [json.loads(text)]
    while todo:
        x = todo.pop()
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            out += x.keys()
            todo += x.values()
        elif isinstance(x, list):
            todo += x
    return out


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', '', s))).strip()


def quotations(text):
    """(version, place as written, words) of every quotation in text that names a version and a verse."""
    out = set()
    if not NAMED.search(text):
        return out
    for body, cite in BLOCK.findall(text):
        name, place = re.search(NAME, plain(cite)), PLACE.search(plain(cite))
        if name and place:
            out.add((VERSION[name.group(0)], place.group(0), plain(body)))
    text = plain(BLOCK.sub(' ', text))
    for m in QUOTED.finditer(text):
        place = PLACE.search(m.group('after')) or PLACE.search(text[max(0, m.start() - 40):m.start()])
        if place:
            words = next(g for g in m.groups()[:len(MARKS)] if g)
            out.add((VERSION[m.group('name')], place.group(0), words.strip()))
    return out


def on_pages():
    files = subprocess.run(['git', 'ls-files', '--'] + PLACES, cwd=ROOT, capture_output=True, text=True).stdout.split('\n')
    found = {}
    for path in files:
        if path.endswith(('.html', '.json', '.md')) and not SKIP.search(path):
            for s in strings(path):
                for q in quotations(s):
                    found.setdefault(q, set()).add(path)
    return found


class Quotations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, 'tests', 'fixtures', 'quotations.json'), encoding='utf8') as f:
            cls.data = json.load(f)
        cls.found = on_pages()

    def test_every_listed_quotation_is_in_its_verse(self):
        for version, ref, written, words in self.data['quoted']:
            self.assertIn(words, self.data['verses'][version][ref], (version, ref))
            for place in written:
                self.assertTrue(place.endswith(ref.split(' ')[1]), (ref, place))

    def test_the_pages_hold_the_listed_quotations_and_no_other(self):
        listed = {(version, place, words) for version, _, written, words in self.data['quoted'] for place in written}
        for q in sorted(set(self.found) - listed):
            self.fail('not in tests/fixtures/quotations.json, or its words or number changed: %s in %s' % (q, sorted(self.found[q])))
        self.assertEqual(listed - set(self.found), set(), 'listed, but no page has it any more')

    def test_one_changed_letter_or_number_is_seen(self):
        page = '“The Word became flesh and made His dwelling among us.” John 1:14, BSB'
        good = {('bsb', 'John 1:14', 'The Word became flesh and made His dwelling among us.')}
        self.assertEqual(quotations(page), good)
        self.assertNotEqual(quotations(page.replace('flesh', 'flash')), good)
        self.assertNotEqual(quotations(page.replace('1:14', '1:15')), good)
        self.assertNotEqual(quotations(page.replace('John', 'Mark')), good)

    @unittest.skipUnless(os.path.exists(TABLES), 'needs data/raw/bsb.tsv (scripts/fetch_data.sh)')
    def test_the_listed_verses_are_the_berean_text(self):
        sys.path.insert(0, os.path.join(ROOT, 'src'))
        from ows.build import BOOKS
        from ows.hebrew import OT
        from ows.passage import OSIS, _bsb_all
        code = dict(zip(OSIS, OT + BOOKS))
        text = {'%s %d:%d' % (code[b], c, v): t for b, c, v, t in _bsb_all()}
        for ref, want in self.data['verses']['bsb'].items():
            self.assertEqual(text[ref], want, ref)


if __name__ == '__main__':
    unittest.main()
