"""The batches of doubtful links: how doubt is added up, how batches are cut, and that they never count as checked or
towards the error rate."""
import csv
import os
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import build_review_page as brp  # noqa: E402
import build_workspace as bw  # noqa: E402
import doubt_batches as db  # noqa: E402
import draw_review_sample as ds  # noqa: E402
import review_samples as rs  # noqa: E402
import settle_reviews as sr  # noqa: E402


def link(g, s, ja, spans):
    return {'g': g, 's': s.split(), 'ja': ja.split('…'), 'spans': spans}


class Doubt(unittest.TestCase):
    often = Counter({'G0025': 100, 'G3361': 100, 'G0622': 90, 'G9001': 1})
    same = {('G0025',): Counter({'愛し': 50}), ('G3361', 'G0622'): Counter({'滅びないで': 1}), ('G9001',): Counter({'語': 1})}

    def why(self, l, second, kind='verb', renderings=None):
        return db.reasons(l, kind, second, self.often, renderings or self.same)

    def test_no_doubt_where_both_methods_agree_on_a_common_word(self):
        self.assertEqual(self.why(link([3], 'G0025', '愛し', [[0, 2]]), {(3, 0, 1): 1.0}), {})

    def test_the_other_method_elsewhere_is_the_strongest_reason_and_half_for_grammar_words(self):
        l = link([3], 'G0025', '愛し', [[0, 2]])
        self.assertEqual(self.why(l, {(3, 5, 6): 1.0}), {'other-aligner': 3.0})
        self.assertEqual(self.why(l, {(3, 5, 6): 1.0}, kind='function'), {'other-aligner': 1.5})
        self.assertEqual(self.why(l, {(4, 5, 6): 1.0}), {'no-second': 1.0})     # what it says of another word is no opinion
        self.assertEqual(self.why(l, None), {'no-second': 1.0})

    def test_many_and_rare(self):
        self.assertIn('many', self.why(link([1, 2], 'G3361 G0622', '滅びないで', [[0, 5]]), {(2, 0, 1): 1.0}))
        self.assertIn('many', self.why(link([3], 'G0025', '愛…し', [[0, 1], [4, 5]]), {(3, 0, 1): 1.0}))
        self.assertEqual(self.why(link([1], 'G9001', '語', [[0, 1]]), {(1, 0, 1): 1.0}), {'rare-word': 1.0})
        r = {('G0025',): Counter({'愛し': 30, '好み': 1})}
        self.assertEqual(self.why(link([3], 'G0025', '好み', [[0, 2]]), {(3, 0, 1): 1.0}, renderings=r), {'rare-rendering': 1.0})

    def test_batches_start_with_the_pilot_most_doubtful_first_and_stand_in_reading_order(self):
        def row(ref, i, d):
            return ref, link([i], 'G%04d' % i, '語', [[0, 1]]), {'many': d}
        ranked = [row('Mat.1.1', 1, 9), row('Jhn.3.17', 2, 5), row('Jhn.3.16', 3, 1), row('Jhn.3.16', 4, 4), row('Jhn.3.22', 5, 8)]
        got = db.batches(ranked, ['Jhn.3.16-21'], lambda r: db.place(r, {'Mat': 0, 'Jhn': 3}), size=2)
        self.assertEqual([(name, [x[1]['g'][0] for x in rows]) for name, rows in got],
                         [('Jhn.3.16-21', [4, 2]), ('Jhn.3.16-21', [3]), ('', [1, 5])])


class NeverCheckedByItself(unittest.TestCase):
    ALIGN = {'Jhn.1.1': {'ja': '言は言', 'links': [link([5], 'G3056', '言', [[0, 1]]), link([8], 'G3056', '言', [[2, 3]])]}}
    WORDS = {'Jhn.1.1': [{'i': i, 'm': 'N-NSM', 'w': 'λόγος', 'l': 'λόγος', 'g': 'Word'} for i in (5, 8)]}

    def test_a_new_row_has_no_verdict_and_no_name(self):
        r = ds.sheet_row('Jhn.1.1', self.ALIGN['Jhn.1.1']['links'][1], 1001, 'doubt', 'd0001', self.WORDS, self.ALIGN, {})
        self.assertEqual(r['kougo_verse_with_link_marked'], '言は【言】')
        for c in ('verdict (ok / wrong / unsure)', 'correct_japanese_if_wrong', 'reviewer_note', 'reviewer_name', 'date'):
            self.assertEqual(r[c], '')

    def shown(self, g):
        with tempfile.TemporaryDirectory() as d:
            with open(Path(d) / 'v.csv', 'w', encoding='utf-8', newline='') as f:
                csv.writer(f).writerows([['ref', 'g', 'strongs', 'japanese_linked', 'verdict', 'reviewer_name', 'date', 'mode'],
                                         ['Jhn.1.1', g, 'G3056', '言', 'ok', 'Aoki', 'd', 'greek']])
            return [l.get('st') for l in bw.shown_links('Jhn.1.1', self.ALIGN['Jhn.1.1'], set(), bw.read_verdicts(Path(d)))[0]]

    def test_an_answer_marks_only_the_link_it_was_given_for(self):
        """言 stands for λόγος more than once in John 1:1: an answer on one is not an answer on the other."""
        self.assertEqual(self.shown('8'), [None, 'ok'])
        self.assertEqual(self.shown(''), ['ok', None])     # the older sheets asked about the first

    def test_batches_do_not_count_in_the_error_rate(self):
        rows = [{'no': n, 'ref': 'Jhn.1.1', 'strongs': 'G3056', 'japanese_linked': '言', 'part': p, 'in200': i, 'g': g}
                for n, p, i, g in (('1', '200a', '1', ''), ('1001', 'd0001', '', '8'))]
        text = 'OWS-REVIEW|%s|%s|greek|d\n1|ok||\n1001|wrong||'
        sent = [{'Timestamp': 't', 'Page': 'kougo-review', 'Message': text % (s, n), 'Email (optional)': ''}
                for s in ('200a', 'd0001') for n in ('Aoki', 'Baba')]
        state = sr.reconcile(sent, rows)
        self.assertEqual((state[1]['final'], state[1001]['final']), ('ok', 'wrong'))   # and each page answers only its own
        n = sr.numbers(state)
        self.assertEqual((n['links'], n['error_rate'], n['doubt_batches']), (1, 0.0, {'links': 1, 'decided': 1, 'wrong': 1}))


class Page(unittest.TestCase):
    def test_ids(self):
        self.assertTrue(rs.is_part('200a') and rs.is_part('d0001') and rs.is_part('d11111'))
        self.assertFalse(rs.is_part('1') or rs.is_part('') or rs.is_part('d1'))
        self.assertEqual((rs.sheet_of('200b'), rs.sheet_of('d0001')), (rs.SHEET200, rs.SHEET_DOUBT))

    def test_a_batch_page_has_its_own_key_header_and_heading(self):
        page = brp.part_page(brp.TEMPLATE.read_text(encoding='utf-8'), 'd0012')
        self.assertIn("var KEY = 'kougo-review-d0012';", page)
        self.assertIn("'OWS-REVIEW|d0012|'", page)
        self.assertIn('第12回・約10分', page)


if __name__ == '__main__':
    unittest.main()
