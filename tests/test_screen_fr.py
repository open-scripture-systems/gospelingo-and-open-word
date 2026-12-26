"""French screen text (frontends/learn/ui-fr.json): each class of mistake found in the two readings of 2026-12-26 stays out.
There are no French lessons; these are the words of the screens and the data lines around the lessons of other languages."""
import json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANA = '[぀-ヿ]'


def lines():
    with open(os.path.join(ROOT, 'frontends', 'learn', 'ui-fr.json'), encoding='utf8') as f:
        d = json.load(f)
    return [(k, v[0], v[1]) for k, v in d['ui'].items()] + [(k, k, v) for k, v in d['data'].items()]


class TestFrenchScreens(unittest.TestCase):
    def none(self, bad):
        self.assertEqual(bad, [])

    def test_a_mark_never_starts_a_line_alone(self):
        """French puts a space before ? ! : ; and inside the guillemets. It does not break there (Imprimerie nationale)."""
        self.none([k for k, _, fr in lines() if re.search(r' [?!:;»]|« ', fr)])

    def test_one_apostrophe(self):
        self.none([k for k, _, fr in lines() if '’' in fr])

    def test_phrases_that_are_not_french(self):
        """'prier' takes the person prayed to, not the text, when 'à' names that person (TLFi); 'à portée de' takes a
        noun of reach or a person (TLFi); 'traduction libre' is a translation that is not literal (Académie, 9e)."""
        bad = r"[Pp]riez ce verset (à|au) |portée d'un appui|portée de doigt|[Aa]ides de mots|[Tt]raductions? (libres?|ouvertes?) de la Bible"
        self.none([k for k, _, fr in lines() if re.search(bad, fr)])

    def test_one_word_for_one_thing(self):
        by = {}
        for k, en, fr in lines():
            by.setdefault(en, set()).add(fr)
        for en in ('Show the meaning', 'Speaking'):
            self.assertEqual(len(by[en]), 1, (en, by[en]))
        self.none([k for k, en, fr in lines() if re.match('Tap ', en) and not fr.startswith('Appuyez sur')])
        self.none([k for k, en, fr in lines() if 'rōmaji' in fr or re.search(r'\b[Ll]e romaji\b', fr)])
        self.none([k for k, en, fr in lines() if re.search(r'\bdue\b', en) and 'à revoir' in fr])
        self.none([k for k, en, fr in lines() if re.search(r'\bpieces\b', en) and not re.search('morceaux', fr)])

    def test_a_counter_is_not_read_as_the_thing_to_say(self):
        self.none([k for k, en, fr in lines() if re.search(r'\b(dites|voix haute)\s?:\s?\{n\}', fr)])

    def test_nothing_is_added_and_no_place_is_lost(self):
        """An example in kana that the English does not have can give the answer away; {n} and the like must all stay."""
        self.none([k for k, en, fr in lines() if re.search(KANA, fr) and not re.search(KANA, en)])
        holes = lambda s: sorted(re.findall(r'\{\w+\}|%s|__\w+__|</?a\b', s))
        self.none([k for k, en, fr in lines() if holes(en) != holes(fr)])


if __name__ == '__main__':
    unittest.main()
