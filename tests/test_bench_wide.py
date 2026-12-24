"""BB-Text across passages: scores only, languages kept apart, and the committed set and results keep their shape."""
import glob
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

from bench.text import wide
from bench.text.engine import refs, textio


@unittest.skipUnless(importlib.util.find_spec('sacrebleu'), 'pip install -r bench/requirements.txt')
class WideNoText(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.targets = os.path.join(self.tmp, 'targets')
        self.gt = os.path.join(self.tmp, 'gt')
        self.texts = os.path.join(self.tmp, 'texts')
        for d in (self.targets, self.gt):
            os.makedirs(d)
        words = {'fx-en-a': ('en', 'Zzyzx loved the world.'), 'fx-en-b': ('en', 'Quuxlord so loved the world.'),
                 'fx-ja-a': ('ja', 'ぞぞぞ世を愛された。'), 'fx-ja-b': ('ja', 'くくく世を愛した。')}
        for tid, (lang, line) in words.items():
            textio.write_text(os.path.join(self.texts, tid + '.jsonl'),
                              [{'ref': 'Jhn.3.%d' % v, 'text': line} for v in range(16, 22)])
            with open(os.path.join(self.targets, tid + '.json'), 'w') as f:
                json.dump({'id': tid, 'name': tid, 'language': lang, 'year': 2026, 'publisher': 'test',
                           'licence': 'Public Domain', 'can_publish_text': True}, f)
        with open(os.path.join(self.gt, 'fx-set.json'), 'w') as f:
            json.dump({'set': 'fx-set', 'version': 'test', 'texts': sorted(words),
                       'passages': [{'range': 'Jhn.3.16-21', 'genre': 'gospel'},
                                    {'range': 'Gen.5.1-3', 'genre': 'genealogy'}]}, f)
        self._saved = textio.TARGETS, textio.GROUNDTRUTH
        textio.TARGETS, textio.GROUNDTRUTH = self.targets, self.gt

    def tearDown(self):
        textio.TARGETS, textio.GROUNDTRUTH = self._saved
        shutil.rmtree(self.tmp)

    def test_scores_only_and_languages_apart(self):
        out = os.path.join(self.tmp, 'out')
        self.assertEqual(wide.main(['--set', 'fx-set', '--texts', self.texts, '--db', '', '--out', out]), 0)
        with open(os.path.join(out, 'fx-set.json')) as f:
            r = json.load(f)
        jhn, gen = r['passages']
        self.assertEqual(sorted(jhn['by_language']), ['en', 'ja'])
        self.assertEqual(jhn['by_language']['en']['ids'], ['fx-en-a', 'fx-en-b'])
        self.assertNotIn('fx-ja-a', jhn['by_language']['en']['chrf'].get('fx-en-a', {}))
        self.assertTrue(0 < jhn['by_language']['en']['chrf']['fx-en-a']['fx-en-b'] < 100)
        # a text with no verse of a passage is listed as not scored, not scored as zero
        self.assertEqual(gen['by_language'], {})
        for p in glob.glob(os.path.join(out, '*')):
            with open(p, encoding='utf8') as f:
                body = f.read()
            for word in ('Zzyzx', 'Quuxlord', 'loved', 'ぞぞぞ', '愛'):
                self.assertNotIn(word, body, p)


class CommittedWide(unittest.TestCase):
    def test_set_shape(self):
        gt = textio.load_json('passages-wide.json')
        self.assertTrue(6 <= len(gt['passages']) <= 10)
        for p in gt['passages']:
            want = refs.expand(p['range'])
            self.assertTrue(5 <= len(want) <= 25, p['range'])
            for key in ('genre', 'tests', 'source'):
                self.assertTrue(p.get(key), (p['range'], key))
        for tid in gt['texts']:
            meta = textio.load_target(tid)
            # open texts only: public domain, an open licence, this project's own machine drafts, or the Kougo-yaku
            # (public domain in Japan since 2006; the study tools already show it). Never NET, STEPANO or a licensed text.
            self.assertTrue(meta['can_publish_text'] or meta.get('kind') == 'mts-draft' or tid == 'kougo', tid)
            self.assertNotIn(tid, ('net', 'stepano', 'nlt', 'csb', 'nkjv'))

    def test_results_shape(self):
        files = glob.glob(os.path.join(wide.OUT, '*.json'))
        if not files:
            self.skipTest('no wide results committed')
        for p in files:
            with open(p, encoding='utf8') as f:
                r = json.load(f)
            self.assertEqual(r['kind'], 'bb-text-wide')
            for passage in r['passages']:
                for block in passage['by_language'].values():
                    for row in block['chrf'].values():
                        for v in row.values():
                            self.assertTrue(v is None or isinstance(v, (int, float)))
                    for t in block['texts'].values():
                        for v in t.values():
                            self.assertTrue(v is None or isinstance(v, (int, float)), (p, t))


if __name__ == '__main__':
    unittest.main()
