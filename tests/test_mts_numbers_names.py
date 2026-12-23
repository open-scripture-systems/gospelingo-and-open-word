"""The number and name checks as the translation pipeline uses them (packages/numbers-names, rules P6 and P7), and the name list against
the key terms. The checks themselves are tested in packages/numbers-names/tests. The drafts here are small made-up sentences."""
import json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MTS = os.path.join(ROOT, 'mts')
sys.path.insert(0, MTS)
import pipeline as pl  # noqa: E402
import planted_errors  # noqa: E402
import numbers_names as nn  # noqa: E402  (pipeline.py puts packages/numbers-names/src on the path)

TABLE = nn.load_names('ja')


class NameList(unittest.TestCase):
    def test_the_key_terms_agree(self):
        for t in pl.load(os.path.join(MTS, 'keyterms', 'ja.json'))['terms']:
            for s in t['strong']:
                if s in TABLE:
                    self.assertIn(t['editions']['ja']['rendering'], TABLE[s]['forms'])

    @unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'data', 'bench-texts', 'jpnm.jsonl')), 'the Freedom Bible text is not downloaded')
    def test_each_example_verse_has_the_form(self):
        with open(os.path.join(ROOT, 'data', 'bench-texts', 'jpnm.jsonl'), encoding='utf-8') as f:
            text = {x['ref']: x['text'] for x in map(json.loads, f)}
        for n in TABLE.values():
            for form, ref in re.findall(r'(\S+) in \d+ of \d+ verses \(for example (\S+)\)', n['source']):
                self.assertTrue(nn.form_spans(text[ref], form), (n['strong'], form, ref))


class StageB(unittest.TestCase):
    def test_the_words_of_the_meaning_layer_fit_the_checks(self):
        sb = pl.load(os.path.join(MTS, 'pilot', 'stage_b', 'Mrk.1.1-15.json'))
        words = {v['ref']: [w for c in v['stage_b']['clauses'] for w in c['words']] for v in sb['verses']}
        self.assertEqual([(f['kind'], f['value']) for f in nn.greek_numbers(words['Mrk.1.13'])], [('cardinal', 40)])
        self.assertEqual([n['english'].split(' ')[0].split('/')[0] for n in nn.greek_names(words['Mrk.1.9'])], ['Jesus', 'Nazareth', 'Galilee', 'Jordan', 'John'])


class ScriptRole(unittest.TestCase):
    RUN = os.path.join(MTS, 'pilot', 'runs', 'Jhn.3.16-21.ja-nagoya')

    def test_the_finished_runs_raise_nothing(self):
        for name in ('Jhn.3.16-21.ja-nagoya', 'Jhn.3.14-21.ja-nagoya', 'Jhn.3.14-21.ja-mikawa-west'):
            run = os.path.join(MTS, 'pilot', 'runs', name)
            got = pl.script_findings(run, pl.current_verses(run), pl.load(os.path.join(run, 'run.json')))
            self.assertEqual([f for f in got['findings'] if f['category'] in ('number', 'name')], [], name)
            self.assertEqual(got['counts']['names_in_greek'], got['counts']['names_found_in_draft'])

    def test_the_planted_number_and_name_are_found(self):
        rows = {what: found for what, _, found in planted_errors.run(self.RUN)}
        self.assertEqual(rows['a number is added: "whoever" becomes "the twelve who"'], ['number'])
        self.assertEqual(rows['a name is added: "his Son" becomes "Jesus"'], ['name'])


if __name__ == '__main__':
    unittest.main()
