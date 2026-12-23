"""The checks on made-up Japanese sentences (no Bible text) and on the Greek words of Mark 1:9 and 1:13 (STEPBible TAGNT, CC BY 4.0).

    PYTHONPATH=src python3 -m unittest discover -s tests
"""
import contextlib, io, json, os, re, tempfile, unittest

from numbers_names import __main__ as cli
from numbers_names import check as nn
from numbers_names import read_tagnt

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = nn.load_names('ja')
SAMPLE = os.path.join(HERE, 'tagnt-sample.txt')
MARK = read_tagnt([SAMPLE])


def words(ref):
    return MARK[ref]


def w(strong, greek='x', sense='', morph='A-NUI'):
    """A made-up TAGNT word."""
    return {'strong': strong, 'greek': greek, 'lemma': greek, 'sense': sense, 'gloss_in_context': sense, 'morph': morph}


def cats(found):
    return [(f['category'], f['draft_words']) for f in found]


class GreekNumbers(unittest.TestCase):
    def test_forty_days_in_mark_1_13(self):
        self.assertEqual([(f['kind'], f['value']) for f in nn.greek_numbers(words('Mrk.1.13'))], [('cardinal', 40)])

    def test_a_number_of_several_words_is_one_number(self):
        fish = [w('G1540', 'ἑκατὸν'), w('G4004', 'πεντήκοντα'), w('G5140', 'τριῶν', morph='A-GPM')]  # John 21:11
        f, = nn.greek_numbers(fish)
        self.assertEqual((f['value'], f['parts']), (153, [100, 50, 3]))
        years = [w('G5062'), w('G2532', morph='CONJ'), w('G1803')]  # forty and six (John 2:20)
        self.assertEqual([f['value'] for f in nn.greek_numbers(years)], [46])
        apart = [w('G1417'), w('G0444', morph='N-NPM'), w('G5140')]
        self.assertEqual([f['value'] for f in nn.greek_numbers(apart)], [2, 3])

    def test_multipliers_about_twice_and_ordinals(self):
        self.assertEqual(nn.greek_numbers([w('G1427'), w('G5505', morph='N-NPF')])[0]['value'], 12000)  # twelve thousands
        self.assertEqual(nn.greek_numbers([w('G5505', morph='N-NPF')]), [])  # thousands alone are vague
        f, = nn.greek_numbers([w('G5613', morph='PRT'), w('G4000', morph='A-NPM')])
        self.assertEqual((f['value'], f['approximate']), (5000, True))
        self.assertEqual([f['value'] for f in nn.greek_numbers([w('G1417'), w('G1417')])], [2])  # two by two
        self.assertEqual([(f['kind'], f['value']) for f in nn.greek_numbers([w('G1623', morph='A-NSF')])], [('ordinal', 6)])

    def test_a_lone_one_that_is_no_count(self):
        self.assertEqual(nn.greek_numbers([w('G1520', sense='alone', morph='A-NSM')]), [])
        f, = nn.greek_numbers([w('G1520', sense='one', morph='A-NSM')])
        self.assertTrue(f['indefinite'])
        self.assertFalse(any(f['value'] == 1 and f['kind'] == 'cardinal' for f in nn.greek_numbers(words('Mrk.1.13'))))


class JapaneseNumbers(unittest.TestCase):
    def test_kanji_digits_and_groups(self):
        self.assertEqual([v for v, _ in nn.japanese_numbers('百五十三匹')], [153])
        self.assertEqual([v for v, _ in nn.japanese_numbers('十四万四千人')], [144000])
        self.assertEqual([v for v, _ in nn.japanese_numbers('四十六年と三日')], [46, 3])
        self.assertEqual([v for v, _ in nn.japanese_numbers('１５３匹')], [153])
        self.assertEqual(sorted(v for v, _ in nn.japanese_numbers('144,000人')), [0, 144, 144000])
        self.assertEqual([v for v, _ in nn.japanese_numbers('一万二千')], [12000])
        self.assertEqual(nn.japanese_numbers('光が来た。'), [])

    def test_a_number_is_found_as_a_whole_or_by_its_parts(self):
        fact = {'value': 153, 'parts': [100, 50, 3]}
        self.assertTrue(nn.writes_number('百五十三匹', fact))
        self.assertTrue(nn.writes_number('153匹', fact))
        self.assertFalse(nn.writes_number('百五十匹', fact))
        self.assertTrue(nn.writes_number('ふたりで', {'value': 2, 'parts': [2]}))

    def test_words_that_are_no_numbers(self):
        self.assertEqual(nn.extra_numbers(nn.masked('ひとり子を与えた。唯一の神。'), []), [])
        self.assertEqual(nn.extra_numbers(nn.masked('十字架につけた。万物を造った。百人隊長が来た。'), []), [])
        self.assertEqual(nn.extra_numbers(nn.masked('［十二人の］弟子'), []), [])  # bracketed words are declared as added
        self.assertEqual(nn.extra_numbers(nn.masked('二日目に七人が', ['七人']), []), [(2, '二')])
        self.assertEqual(nn.extra_numbers(nn.masked('それで十分だ。二度と来ない。'), []), [])
        self.assertEqual(nn.extra_numbers(nn.masked('百卒長と千卒長が来た。'), []), [])

    def test_two_or_three_is_two_numbers(self):
        self.assertEqual([v for v, _ in nn.japanese_numbers('二三日たって、四五人が来た。')], [2, 3, 4, 5])
        self.assertEqual([v for v, _ in nn.japanese_numbers('三，四人')], [3, 4])  # a separator joins only decimal digits

    def test_the_groups_of_a_grouped_number_are_never_extra(self):
        fact = {'value': 144000, 'parts': [144000]}
        self.assertTrue(nn.writes_number('144,000人', fact))
        self.assertEqual(nn.extra_numbers('144,000人', [fact]), [])
        self.assertTrue(nn.writes_number('3,4', {'value': 4, 'parts': [4]}))  # a reading the text supports is not missed


class VerseFindings(unittest.TestCase):
    def test_forty_kept_dropped_and_another_added(self):
        ws = words('Mrk.1.13')
        found, counts = nn.check_verse(ws, '荒れ野に四十日いた。', TABLE)
        self.assertEqual(cats(f for f in found if f['category'] == 'number'), [])
        self.assertEqual((counts['numbers_in_greek'], counts['numbers_found_in_draft']), (1, 1))
        found, _ = nn.check_verse(ws, '荒れ野に長いあいだいた。', TABLE)
        self.assertEqual(cats(f for f in found if f['category'] == 'number'), [('number', '')])
        found, _ = nn.check_verse(ws, '荒れ野に四十日いて、三日食べなかった。', TABLE)
        self.assertEqual(cats(f for f in found if f['category'] == 'number'), [('number', '三')])

    def test_both_and_twice_may_be_written_as_two(self):
        both = [w('G0297', 'ἀμφότεροι', 'both', 'A-NPM')]
        self.assertEqual(nn.check_verse(both, '二人とも正しかった。', {})[0], [])
        self.assertEqual(len(nn.check_verse([], '二人とも正しかった。', {})[0]), 1)
        self.assertEqual(nn.check_verse([], '万軍の主が言われる。', {})[0], [])

    def test_the_sixth_hour_made_noon_is_a_question(self):
        found, _ = nn.check_verse([w('G5610', morph='N-NSF'), w('G1623', 'ἕκτη', morph='A-NSF')], '昼の十二時ごろだった。', {})
        self.assertEqual(len(found), 2)  # the sixth is not there, and twelve is not in the Greek: a person decides (P6)

    def test_names_in_mark_1_9(self):
        ws = words('Mrk.1.9')
        good = 'そのころ、イエスはガリラヤのナザレから来て、ヨルダン川でヨハネからバプテスマを受けた。'
        found, counts = nn.check_verse(ws, good, TABLE)
        self.assertEqual([f for f in found if f['category'] == 'name'], [])
        self.assertEqual((counts['names_in_greek'], counts['names_found_in_draft']), (5, 5))
        found, _ = nn.check_verse(ws, good.replace('ガリラヤの', ''), TABLE)
        self.assertEqual([(f['category'], f['what']) for f in found], [('name', 'missing')])
        self.assertIn('Galilee', found[0]['problem'])
        found, _ = nn.check_verse(ws, good + 'モーセも見ていた。', TABLE)
        self.assertEqual(cats(found), [('name', 'モーセ')])

    def test_a_name_from_the_verse_next_door_and_a_bracketed_name_may_stand(self):
        ws = words('Mrk.1.9')
        text = 'そのころ、イエスはガリラヤのナザレから来て、ヨルダン川でヨハネからバプテスマを受けた。'
        self.assertEqual(nn.check_verse(ws, text + 'ユダヤの人も。', TABLE, near={'G2449'})[0], [])
        self.assertEqual(nn.check_verse(ws, text + '［ユダヤの］人も。', TABLE)[0], [])

    def test_a_katakana_name_inside_a_longer_word_is_not_that_name(self):
        self.assertEqual(nn.form_spans('ユダヤ人', 'ユダヤ'), [(0, 3)])
        self.assertEqual(nn.form_spans('ヨハネスブルク', 'ヨハネ'), [])
        self.assertEqual(nn.form_spans('イエス・キリスト', 'イエス'), [(0, 3)])

    def test_a_name_without_a_sourced_form_is_said_not_passed(self):
        found, counts = nn.check_verse([w('G9999', 'Ζηνᾶς', 'Zenas', 'N-NSM-P')], 'ゼナス', TABLE)
        self.assertEqual(len(found), 1)
        self.assertIn('no sourced form', found[0]['problem'])
        self.assertEqual(counts['names_found_in_draft'], 0)

    def test_titles_are_left_to_the_key_terms(self):
        self.assertEqual(nn.greek_names(words('Mrk.1.13')), [])  # Satan is tagged as a title (-T)


class NameList(unittest.TestCase):
    def test_every_form_has_a_source(self):
        with open(os.path.join(os.path.dirname(nn.__file__), 'ja-names.json'), encoding='utf-8') as f:
            raw = f.read()
        self.assertFalse(set(raw) & {chr(0x2014), chr(0x2013)})
        names = json.loads(raw)['names']
        self.assertEqual(len({n['strong'] for n in names}), len(names))
        for n in names:
            self.assertRegex(n['strong'], r'^G\d{4}$')
            self.assertTrue(n['forms'], n['strong'])
            for form in n['forms']:
                self.assertRegex(n['source'], r'%s in \d+ of \d+ verses \(for example [1-3]?[A-Za-z]+\.\d+\.\d+\)' % form)

    def test_your_own_table_and_a_language_without_one(self):
        self.assertEqual(nn.load_names('xx'), {})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'mine.json')
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({'names': [{'strong': 'G2424', 'english': 'Jesus', 'forms': ['Yesu']}]}, f)
            table = nn.load_names(path)
        found, _ = nn.check_verse([w('G2424', morph='N-NSM-P')], 'Yesu', table)
        self.assertEqual(found, [])
        self.assertEqual(nn.check_verse([w('G2424', morph='N-NSM-P')], 'x', table)[0][0]['what'], 'missing')
        with self.assertRaises(FileNotFoundError):
            nn.load_names('no-such-table.json')


class Greek(unittest.TestCase):
    def test_the_reader_keeps_to_one_edition(self):
        nestle, byz = (read_tagnt([SAMPLE], e)['Mrk.1.13'] for e in ('NA28', 'Byz'))
        self.assertEqual(len(byz), len(nestle) + 1)  # Byz adds the first "there"
        forty = next(x for x in nestle if x['strong'] == 'G5062')
        self.assertEqual((forty['greek'], forty['morph'], forty['lemma'], forty['sense']), ('τεσσεράκοντα', 'A-NUI', 'τεσσαράκοντα', 'forty'))


class CommandLine(unittest.TestCase):
    def run_cli(self, text, *args):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'verses.tsv')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                cli.main([args[0], '--tagnt', SAMPLE, '--text', path])
        return out.getvalue(), err.getvalue()

    def test_check_a_whole_text(self):
        out, err = self.run_cli('Mrk.1.13\t荒れ野に三日いた。\n', 'check')
        self.assertEqual([line.split('\t')[:4] for line in out.splitlines()], [['Mrk.1.13', 'number', 'missing', ''], ['Mrk.1.13', 'number', 'added', '三']])
        self.assertIn('2 questions. Numbers: 0 of 1 found.', err)

    def test_measure_the_forms(self):
        out, _ = self.run_cli('Mrk.1.9\tイエスが来た。\n', 'measure')
        self.assertIn('イエス: in 1 of 1 verses (first Mrk.1.9)', out)

    def test_references_of_another_kind_are_refused(self):
        with self.assertRaises(SystemExit):
            self.run_cli('Mark 1:13\tx\n', 'check')


class Readme(unittest.TestCase):
    def test_the_example_runs_as_written(self):
        with open(os.path.join(os.path.dirname(HERE), 'README.md'), encoding='utf-8') as f:
            readme = f.read()
        code, printed = re.search(r'```python\n(.*?)```\s*prints\s*```\n(.*?)```', readme, re.S).groups()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(code, {})
        self.assertEqual(out.getvalue(), printed)


if __name__ == '__main__':
    unittest.main()
