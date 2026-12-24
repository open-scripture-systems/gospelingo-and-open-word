"""BB-Text compare (chrF, from sacrebleu) tests: the numbers stay what they were, and no verse text in the output."""
import glob
import importlib.util
import json
import os
import shutil
import tempfile
import unittest

from bench.text import compare
from bench.text.engine import similarity, textio

needs_sacrebleu = unittest.skipUnless(importlib.util.find_spec('sacrebleu'), 'pip install -r bench/requirements.txt')


@needs_sacrebleu
class Chrf(unittest.TestCase):
    # Numbers from sacrebleu 2.4.3, 2026-12-05; the same with our own copy of the formula until 2026-12-23 and with 2.6.0.
    HYPS = ['The cat sat on the mat.', 'For God so loved the world that he gave', 'A quick brown fox']
    REFS = ['The cat is on the mat.', 'For God loved the world so much that he gave', 'The quick brown dog jumps']

    def test_corpus(self):
        self.assertEqual(similarity.chrf(zip(self.HYPS, self.REFS)), 62.19)

    def test_sentences(self):
        self.assertEqual([similarity.chrf([p]) for p in zip(self.HYPS, self.REFS)], [67.17, 69.64, 44.16])

    def test_identical_and_empty(self):
        self.assertEqual(similarity.chrf([('same words', 'same words')]), 100.0)
        self.assertEqual(similarity.chrf([]), 0.0)


@needs_sacrebleu
class CompareNoText(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.targets = os.path.join(self.tmp, 'targets')
        self.open_dir = os.path.join(self.tmp, 'open')
        self.private_dir = os.path.join(self.tmp, 'private')
        os.makedirs(self.targets)
        texts = {
            'fx-a': (self.open_dir, 'Zzyzx loved the world'),
            'fx-b': (self.private_dir, 'Quuxlord so loved the world'),
        }
        for tid, (d, words) in texts.items():
            textio.write_text(os.path.join(d, tid + '.jsonl'),
                              [{'ref': 'Jhn.3.%d' % v, 'text': '%s %d.' % (words, v)} for v in range(16, 22)])
            with open(os.path.join(self.targets, tid + '.json'), 'w') as f:
                json.dump({'id': tid, 'name': tid, 'language': 'en', 'year': 2026, 'publisher': 'test',
                           'licence': 'All rights reserved', 'can_publish_text': False,
                           'citation': 'Cited %s.' % tid}, f)
        self._targets = textio.TARGETS
        textio.TARGETS = self.targets

    def tearDown(self):
        textio.TARGETS = self._targets
        shutil.rmtree(self.tmp)

    def test_scores_only(self):
        out = os.path.join(self.tmp, 'out')
        # an id with no target file fails loudly rather than being guessed
        with self.assertRaises(FileNotFoundError):
            compare.main(['fx-a', 'fx-missing-text', '--passage', 'Jhn.3.16-21', '--texts', self.open_dir, '--out', out])
        rc = compare.main(['fx-a', 'fx-b', '--passage', 'Jhn.3.16-21',
                           '--texts', self.open_dir, '--texts', self.private_dir, '--out', out])
        self.assertEqual(rc, 0)
        with open(os.path.join(out, 'Jhn.3.16-21.json')) as f:
            r = json.load(f)
        self.assertEqual(r['ids'], ['fx-a', 'fx-b'])
        self.assertEqual(r['verses_compared']['fx-a|fx-b'], 6)
        self.assertTrue(0 < r['chrf']['fx-a']['fx-b'] < 100)
        for p in glob.glob(os.path.join(out, '*')):
            with open(p, encoding='utf8') as f:
                body = f.read()
            self.assertNotIn('Zzyzx', body, p)
            self.assertNotIn('Quuxlord', body, p)
            self.assertNotIn('loved', body, p)


class CommittedCompareResults(unittest.TestCase):
    """Committed compare files hold ids, refs, licences and numbers only."""

    def test_shape(self):
        files = glob.glob(os.path.join(compare.OUT, '*.json'))
        if not files:
            self.skipTest('no compare results committed')
        for p in files:
            with open(p, encoding='utf8') as f:
                r = json.load(f)
            self.assertEqual(r['kind'], 'bb-text-compare')
            for a, row in r['chrf'].items():
                for b, v in row.items():
                    self.assertTrue(v is None or isinstance(v, (int, float)), (p, a, b))
            for refs in r['verses_present'].values():
                for ref in refs:
                    self.assertRegex(ref, r'^[1-3]?[A-Za-z]+\.\d+\.\d+$')


if __name__ == '__main__':
    unittest.main()
