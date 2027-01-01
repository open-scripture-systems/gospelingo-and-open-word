"""What is only Japanese in the lessons (second review, 2026-12-26): the furigana against a dictionary, the romaji against the kana,
the romaji of a word card against the piece it stands in, the notes against the verse, and the page's own handling of a card."""
import csv, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import learn_pack  # noqa: E402


def read(*p):
    with open(os.path.join(ROOT, *p), encoding='utf8') as f:
        return f.read()


def table(name):
    with open(os.path.join(ROOT, 'data', 'meanings', name), encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


ROWS = {'': 'あいうえお', 'k': 'かきくけこ', 's': 'さしすせそ', 't': 'たちつてと', 'n': 'なにぬねの', 'h': 'はひふへほ', 'm': 'まみむめも', 'r': 'らりるれろ',
        'g': 'がぎぐげご', 'z': 'ざじずぜぞ', 'd': 'だぢづでど', 'b': 'ばびぶべぼ', 'p': 'ぱぴぷぺぽ'}
KANA = {c: r + 'aiueo'[i] for r, cs in ROWS.items() for i, c in enumerate(cs)}
KANA.update({'し': 'shi', 'ち': 'chi', 'つ': 'tsu', 'ふ': 'fu', 'じ': 'ji', 'ぢ': 'ji', 'づ': 'zu', 'や': 'ya', 'ゆ': 'yu', 'よ': 'yo', 'わ': 'wa', 'を': 'o', 'ん': 'n'})


def romaji(kana):
    """The Hepburn romaji of a line of kana, as a pattern: は and へ can be the particles wa and e. Long vowels are written as in kana (ou, uu)."""
    k = re.sub(r'[\s、。「」『』・？！]', '', learn_pack.hira(kana))
    out, i = '', 0
    while i < len(k):
        c, n = k[i], k[i + 1:i + 2]
        if c == 'っ':
            rest = romaji(k[i + 1:])
            out += 't' if rest.startswith('ch') else rest[0]
        elif n and n in 'ゃゅょ':
            b = KANA[c][:-1]
            out += b + ('' if b in ('sh', 'ch', 'j') else 'y') + {'ゃ': 'a', 'ゅ': 'u', 'ょ': 'o'}[n]
            i += 1
        elif c == 'ー':
            out += out[-1]
        elif c in 'はへ':
            out += '(?:%s|%s)' % (KANA[c], {'は': 'wa', 'へ': 'e'}[c])
        elif c == 'ん' and n and n in 'あいうえおやゆよ':
            out += "n'"
        else:
            out += KANA[c]
        i += 1
    return out


class TestJapanese(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = learn_pack.build()
        cls.lines = [(v['ref'], p) for v in cls.D['verses'] for p in v['pieces']] + [(s['id'], p) for s in cls.D['speaking'] for p in s['phrases']]
        cls.lines = [(w, p) for w, p in cls.lines if p.get('reading')]

    def test_the_rule_itself(self):
        for kana, want in (('けんい', "ken'i"), ('まいしゅう', 'maishuu'), ('いっしょに', 'issho ni'), ('マッチ', 'matchi'), ('わたしは', 'watashi wa'), ('ちかづいてきて', 'chikazuite kite'), ('みよ', 'miyo')):
            self.assertRegex(want.replace(' ', ''), '^' + romaji(kana) + '$')
        self.assertNotRegex('keni', '^' + romaji('けんい') + '$')

    def test_the_romaji_says_the_kana(self):
        self.assertGreater(len(self.lines), 120)
        for where, p in self.lines:
            self.assertRegex(re.sub(r'[\s,.?!]', '', p['pronunciation'].lower()), '^' + romaji(p['reading']) + '$', (where, p['text']))

    def test_the_furigana_is_a_reading_of_the_dictionary(self):
        """JMdict, word by word: 毎週、教会 had 毎[ま] and 教会[いしゅうきょうかい], because the comma did not hold the reading in place."""
        T = {(r['kanji'], r['reading']): (r['dictionary'], r['dictionary_reading']) for r in table('ja-readings.tsv')}
        seen = set()

        def walk(x):
            if isinstance(x, dict):
                seen.update((t, y) for t, y in x.get('ruby') or [] if y)
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(self.D)
        self.assertGreater(len(seen), 100)
        for t, y in seen:
            self.assertIn((t, y), T)
            word, whole = T[t, y]
            self.assertTrue(word in t or t[0] in word, (t, word))
            self.assertTrue(y in whole or whole in y or (t, y) == ('来', 'き'), (t, y, whole))  # 来る is irregular: くる, きます

    def test_a_mark_holds_the_reading_in_place(self):
        self.assertEqual(learn_pack.ruby('毎週、教会に行っています。', 'まいしゅう、きょうかいにいっています。')[:3], [['毎週', 'まいしゅう'], ['、', ''], ['教会', 'きょうかい']])
        self.assertIsNone(learn_pack.ruby('毎週、教会に行っています。', 'まいしゅうきょうかいにいっています。'))  # no mark in the reading: nothing says where a word ends

    def test_a_word_card_has_the_romaji_of_its_verse(self):
        """Whole words of the piece's own romaji, so that a blank can hide it in the line."""
        sound = self.D['pairs']['sound']['ja'] if self.D.get('pairs') else self.skipTest('a build without the Bible texts')
        rows = {r['word']: r for r in table('ja-words.tsv')}
        self.assertEqual(sound, {w: r['romaji'] for w, r in rows.items()})
        self.assertLessEqual(set(rows), set(r['word'] for r in table('choices.tsv') if r['lang'] == 'ja'))  # that file also has the words of the course's own cards, which carry their reading
        for w, r in rows.items():
            self.assertRegex(r['romaji'].replace(' ', ''), '^' + romaji(r['reading']) + '$', w)
            at = [p for _, p in self.lines if w in p['text']]
            self.assertTrue(at, w)
            self.assertTrue(any(' %s ' % r['romaji'] in ' %s ' % p['pronunciation'].lower().replace(',', '').replace('.', '') for p in at), (w, r['romaji']))
        taught = {x[1] for v in self.D['pairs']['wfw'].values() for x in v.get('ja', [])}
        self.assertEqual(taught - set(rows), set())

    def test_a_note_quotes_the_verse_as_it_stands(self):
        cards = json.loads(read('frontends', 'learn', 'cards-jpnm.json'))['cards']
        for c in cards:
            for lang in ('en', 'ja'):
                self.assertTrue(c['hear'][lang].strip(), (c['ref'], lang))
            for word, yomi in re.findall(r'([㐀-鿿々ぁ-ん]*[㐀-鿿々][㐀-鿿々ぁ-ん]*) ?[（(]([ぁ-ん]+)[)）]', c['hear']['en']):
                r = learn_pack.ruby(word, yomi)
                self.assertIsNotNone(r, (c['ref'], word, yomi))  # the kana in brackets reads the word before it

    def test_no_wrong_answer_in_a_conversation_fits(self):
        c = next(x for x in learn_pack.CONVERSATIONS if x['id'] == 'meeting')
        self.assertFalse({'mata', 'arigatou'} & set(c['wrong']))  # both can follow よろしくお願いします

    def test_the_english_course_spells_a_word_one_way(self):
        for name in ('cards-eng-1.json', 'cards-eng-2.json'):
            for c in json.loads(read('frontends', 'learn', name))['cards']:
                line = ' '.join(x['meaning'] for x in c['pieces'] + c['words'])
                self.assertNotRegex(line, 'いのち|たましい|わざわい|わたし|ことば|～', (name, c['ref']))

    def test_a_question_does_not_print_the_word_in_brackets(self):
        app = read('frontends', 'learn', 'index.html')
        self.assertIn('function asked(it)', app)
        self.assertEqual(app.count('noteHtml(asked(it), ML)'), 2)

    def test_the_typing_hint_never_shows_a_word(self):
        """It said 'kami → かみ', which is the answer when the word is 神. The English line has no example."""
        app = read('frontends', 'learn', 'index.html')
        for line in re.findall(r'type(?:Kana|Roma): \[.*', app) + [x for c in ('es', 'zh', 'fr') for x in read('frontends', 'learn', 'ui-%s.json' % c).split('\n') if 'index:type' in x]:
            self.assertNotIn('かみ', line)


if __name__ == '__main__':
    unittest.main()
