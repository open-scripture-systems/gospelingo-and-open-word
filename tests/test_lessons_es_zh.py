"""The lessons from English to Spanish and Mandarin and back, and from and to Japanese for speakers of these two (since the second
review, tests/test_lessons_ja.py has what is only Japanese), read by a machine for the classes of mistake a machine can see
(2026-12-26): a piece with no meaning or with loose words, a meaning in the wrong language, a "not" that is lost, a doubled word,
pinyin against a dictionary, the stressed beat of the Spanish say-it line, and a wrong choice that is also right."""
import csv, json, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import learn_pack  # noqa: E402
import learn_pairs  # noqa: E402

PAIRS = [('en', 'es'), ('en', 'zh'), ('es', 'en'), ('zh', 'en'), ('ja', 'es'), ('ja', 'zh'), ('es', 'ja'), ('zh', 'ja')]
HAN = '[㐀-鿿]'
KANA = '[ぁ-ヿ]'


def read(*p):
    with open(os.path.join(ROOT, *p), encoding='utf8') as f:
        return f.read()


def table(name):
    with open(os.path.join(ROOT, 'data', 'meanings', name), encoding='utf8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


# Words that carry grammar only: no dictionary line is asked for them.
SMALL = {
    'en': 'the a an of in on at to for from by with and but or so as is are am was were be been has have had do does did done not no nothing nor '
          'i you he him his we us our my me your yours it its them their they this that who whom those there what all any every one even just may into through let lets'.split(),
    'es': 'el la los las lo un una de del a al en con por para y o pero sino que se su sus tu tus mi me nos les ha han he hemos sido hagan sea es era como así '
          'no nada ningún ni él yo mí tú ellos ustedes esa todo toda todas todos sobre hasta porque medio esto ninguno estás también tienen nosotros son tuyos hubo'.split(),
    'zh': list('的了在是就也都和于他她们你我这那有没不而因为所以中地着与把里对个从往又要'),
}


def f_to_ja(r):
    return 'ja' in (r['lang'], r['to'])


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = learn_pack.build()
        cls.P = cls.D.get('pairs')
        if not cls.P:
            raise unittest.SkipTest('a build without the Bible texts')


class TestPieceMeanings(Built):
    def rows(self):
        for r in table('pieces.tsv'):
            if 'ur' in (r['lang'], r['to']):
                continue  # tests/test_lessons_ur.py
            yield r['lang'], r['to'], r['ref'], [x.strip() for x in r['pieces'].split(' / ')]

    def test_every_piece_of_the_pairs_has_a_phrase(self):
        have = {(t, f, ref): p for t, f, ref, p in self.rows()}
        for f, t in PAIRS:
            for ref, v in self.P['verses'][t].items():
                if ref in ('Jhn.3.16', 'Jhn.3.17') and f == 'en':
                    continue  # the hand-cut lessons have their own meanings in the unit file
                if ref not in self.P['verses'][f]:
                    continue
                p = have.get((t, f, ref))
                self.assertIsNotNone(p, (f, t, ref))
                self.assertEqual(len(p), len(v['pieces']), (f, t, ref))
                self.assertTrue(all(p), (f, t, ref))

    def test_the_words_come_from_the_learners_bible_or_a_named_dictionary(self):
        extra = {}
        for r in table('meanings.tsv') + table('piece-words.tsv'):
            extra.setdefault((r['lang'], r['to']), []).append(r['meaning'].lower())
        for t, f, ref, p in self.rows():
            pool = self.P['verses'][f][ref]['text'].lower() + ' ' + ' '.join(extra.get((t, f), []))
            if f == 'ja':  # kanji and katakana carry the meaning; hiragana is mostly grammar
                left = [c for w in re.findall(r'[㐀-鿿々]+|[ァ-ヶー]+', ' '.join(p)) for c in w if c not in pool]
            elif f == 'zh':
                left = [c for c in re.findall(HAN, ''.join(p)) if c not in pool and c not in SMALL['zh']]
            else:
                stems = {w[:4] for w in re.findall(r'\w+', pool)}
                left = [w for w in re.findall(r'\w+', ' '.join(p).lower()) if w not in SMALL[f] and w[:4] not in stems]
            self.assertEqual(left, [], (t, f, ref))

    def test_the_sources_are_named(self):
        for r in table('piece-words.tsv') + [x for x in table('meanings.tsv') if f_to_ja(x)]:
            self.assertRegex(r['source'], r'^(Wiktionary, (translations of )?"|CC-CEDICT, "|JMdict, "|the words of the verse, \w+\.\d+\.\d+$|word links)', r['word'])
            if r['source'].startswith('Wiktionary'):
                self.assertRegex(r['link'], r'^https://en\.wiktionary\.org/w/index\.php\?oldid=[1-9]\d+$', r['word'])

    def test_a_not_is_never_lost_or_added(self):
        N = learn_pairs.PIECE_NEGATION
        for t, f, ref, p in self.rows():
            learned = self.P['verses'][t][ref]['text']
            self.assertEqual(bool(re.search(N[t], learned, re.I)), bool(re.search(N[f], ' '.join(p), re.I)), (t, f, ref))
        for t, f, ref, p in self.rows():  # "And lead us" for "Y no nos lleves" says the opposite of the verse
            for q, m in zip(self.P['verses'][t][ref]['pieces'], p):
                if re.search(r'\b(lead|metas|send|fear|temeré)\b', q['text'], re.I) and re.search(N[t], q['text'], re.I):
                    self.assertRegex(m, re.compile(N[f], re.I), (t, f, ref))

    def test_one_language_and_no_doubled_word(self):
        for t, f, ref, p in self.rows():
            whole = ' '.join(p)
            if f == 'ja':
                self.assertNotRegex(whole, r'[A-Za-z]', (t, ref))
                self.assertRegex(whole, KANA, (t, ref))
                self.assertNotRegex(whole, r'([㐀-鿿ァ-ヶ]{2,})\1', (t, ref))
            elif f == 'zh':
                self.assertNotRegex(whole, KANA, (t, ref))
                self.assertNotRegex(whole, r'[A-Za-z]', (t, ref))
                self.assertNotRegex(whole, r'(%s{2,})\1' % HAN, (t, ref))
            else:
                self.assertNotRegex(whole, HAN, (t, ref))
                self.assertNotRegex(whole, re.compile(r'\b(\w+)[\s,/]+\1\b', re.I), (t, f, ref))
                other = r'\b(the|and|with|God)\b' if f == 'es' else r'\b(el|los|las|del|que|Dios)\b'
                self.assertNotRegex(whole, other, (t, f, ref))


def beats(word):
    """How many beats a Spanish word has and which one, counted from the end, is stressed: the rule of the spelling."""
    w = re.sub(r'[^a-záéíóúüñ]', '', word.lower())
    w = re.sub(r'qu|gu(?=[eiéí])', 'q', w)
    vowels = re.findall(r'[iu]?[aeoáéó][iu]?(?![áéíóú])|[iu][áéó][iu]?|[íú]|ui|iu|[aeiouáéó]', w)
    n = len(vowels)
    accent = [i for i, v in enumerate(vowels) if re.search('[áéíóú]', v)]
    return n, n - accent[0] if accent else 1 if n == 1 or not re.search(r'[aeiouns]$', w) else 2


class TestSound(Built):
    def test_the_pinyin_is_a_reading_of_the_dictionary(self):
        """CC-CEDICT, word by word (the longest word first). Two things differ on purpose: 一 and 不 as they are said, and a light
        syllable that is written with its full tone."""
        C = {r['word']: r['pinyin'].split(' | ') for r in table('cedict-words.tsv')}
        P = dict(json.loads(read('frontends', 'learn', 'pinyin-ccb.json'))['verses'])
        P.update({v['ref']: v['roman'] for v in json.loads(read('frontends', 'learn', 'chinese-unit1.json'))['verses']})
        texts = json.loads(read('frontends', 'learn', 'pair-verses.json'))['texts']['zh']['verses']
        plain = str.maketrans('āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ', 'aaaaeeeeiiiioooouuuuüüüü')
        n = 0
        for ref, text in texts.items():
            say, k = P[ref].split(), 0
            self.assertEqual(len(say), len(re.findall(HAN, text)), ref)
            for run in re.findall(HAN + '+', text):
                i = 0
                while i < len(run):
                    w = next((run[i:i + m] for m in range(min(5, len(run) - i), 0, -1) if run[i:i + m] in C), None)
                    self.assertIsNotNone(w, (ref, run[i:]))
                    got = say[k + i:k + i + len(w)]
                    def same(reading):
                        r = reading.split()
                        return len(r) == len(got) and all(a == b or c in '一不' and a.translate(plain) == b.translate(plain) or b == b.translate(plain) and a.translate(plain) == b
                                                          for a, b, c in zip(got, r, w))
                    self.assertTrue(any(same(r) for r in C[w]), (ref, w, got, C[w]))
                    i += len(w); n += 1
                k += len(run)
        self.assertGreater(n, 250)

    def test_one_and_not_change_their_tone_as_the_rule_says(self):
        tone = lambda s: next((i for i, v in enumerate(('āēīōūǖ', 'áéíóúǘ', 'ǎěǐǒǔǚ', 'àèìòùǜ'), 1) if set(v) & set(s)), 0)
        P = json.loads(read('frontends', 'learn', 'pinyin-ccb.json'))['verses']
        texts = json.loads(read('frontends', 'learn', 'pair-verses.json'))['texts']['zh']['verses']
        for ref, line in P.items():
            h, say = re.findall(HAN, texts[ref]), line.split()
            for i, c in enumerate(h[:-1]):
                if c == '不':
                    self.assertEqual(say[i], 'bú' if tone(say[i + 1]) == 4 else 'bù', (ref, i))
                if c == '一' and say[i] != 'yī':
                    self.assertEqual(say[i], 'yí' if tone(say[i + 1]) == 4 else 'yì', (ref, i))

    def test_the_stressed_beat_of_the_spanish_say_it_line(self):
        U = json.loads(read('frontends', 'learn', 'spanish-unit1.json'))
        T = json.loads(read('frontends', 'learn', U['text'] and 'text-spa-pdt.json'))['verses']
        lines = [(T[v['ref']], v['roman']) for v in U['verses']]
        lines += [(p['text'], p['pronunciation']) for L in json.loads(read('lessons', 'gospel-spanish', 'pack.json'))['lessons'] for p in L['phrases']]
        self.assertEqual(len(lines), 8)
        for text, say in lines:
            words = [w for w in text.split() if re.search(r'\w', w)]
            self.assertEqual(len(words), len(say.split()), text)
            for w, s in zip(words, say.split()):
                part, (n, from_end) = s.strip(',').split('-'), beats(w)
                self.assertEqual(len(part), n, (w, s))
                if n > 1:
                    self.assertEqual([i for i, x in enumerate(part) if x.isupper()], [n - from_end], (w, s))

    def test_the_rule_itself(self):
        for w, want in (('Dios', (1, 1)), ('Hijo', (2, 2)), ('Unigénito', (5, 3)), ('envió', (2, 1)), ('juzgar', (2, 1)), ('leído', (3, 2)), ('perezca', (3, 2)), ('guía', (2, 2))):
            self.assertEqual(beats(w), want, w)


@unittest.skipUnless(shutil.which('node'), 'node is needed to run the page\'s own code')
class TestChoices(Built):
    """The words of each course as the page itself makes them (scripts/learn_mix.js)."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.made = {}
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, 'base.json')
            with open(base, 'w', encoding='utf8') as f:
                json.dump(cls.D, f, ensure_ascii=False)
            for f, t in PAIRS:
                out = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'learn_mix.js'), base, f, t], capture_output=True, check=True, encoding='utf8').stdout
                cls.made[f, t] = json.loads(out)

    def words(self, f, t):
        m = self.made[f, t]
        return m['own'] + [w for v in m['verses'] for w in v['words'] if not w.get('verse')]

    def test_every_taught_word_has_a_kind(self):
        for f, t in PAIRS:
            for w in self.words(f, t):
                self.assertIn(w['text'].lower(), self.P['choice'][t], (f, t))

    def test_no_wrong_choice_is_also_right(self):
        """Two words with one meaning ("救" and "拯救": to save) have one sense in choices.tsv, or avoid each other, so they are never offered together."""
        skip = set('to a an the of in on at for from with and or be is it who when one not me us he him i this that as here made were have has give given so'.split()) | \
            {'el', 'la', 'los', 'las', 'de', 'del', 'a', 'en', 'se', 'me', 'por', 'su', 'mi', 'que', 'hacer'}
        # read one by one: they share a small word of the meaning ("will", "come", "all"), and no question can take one for the other
        apart = {frozenset(x.split('|')) for x in ('voluntad|faltará', 'voluntad|temeré', 'faltará|temeré', 'metas|apagó', 'bautícenlas|Enséñenles', '世人|得罪我们的人', '赐|礼物',
                                                   '一切|万民', '万物|万民', '所有|万民', '降临|苏醒', '吞灭|苏醒', '苏醒|上前', '降临|让我躺卧')}
        for f, t in PAIRS:
            C, W = self.P['choice'][t], self.words(f, t)
            split = (lambda m: {x for x in re.split('[，、；/ ]+', re.sub('（[^）]*）', '', m)) if x}) if f in ('zh', 'ja') else (lambda m: {x for x in re.findall(r'\w+', re.sub(r'\([^)]*\)', '', m).lower())} - skip)
            for i, a in enumerate(W):
                for b in W[i + 1:]:
                    if a['text'].lower() == b['text'].lower() or frozenset((a['text'], b['text'])) in apart or not split(a['meaning']) & split(b['meaning']):
                        continue
                    sa, sb = (set(filter(None, C[x['text'].lower()][1].split(','))) for x in (a, b))  # a word can have several senses
                    kept_apart = (sa & sb) - {'dark', 'good'} or any(y['id'] in (x.get('avoid') or []) or y['id'].split(':')[-1] in (x.get('avoid') or []) for x, y in ((a, b), (b, a)))
                    self.assertTrue(kept_apart, (f, t, a['text'], a['meaning'], b['text'], b['meaning']))

    def test_the_page_uses_kind_and_sense(self):
        app = read('frontends', 'learn', 'index.html')
        self.assertIn('!sameSense(it, x)', app)  # tests/test_questions.py asks the page itself
        self.assertIn('choiceOf(x)[0] === mine[0]', app)

    def test_a_question_does_not_print_its_answer(self):
        for L in json.loads(read('lessons', 'gospel-spanish', 'pack.json'))['lessons']:
            for p in L['phrases']:
                self.assertNotIn(p['text'].split()[0].strip('¿¡,.').lower() + ' ', p['meaning'].lower() + ' ', p['id'])

    def test_a_card_is_never_empty_or_in_two_languages(self):
        for f, t in PAIRS:
            for w in self.words(f, t):
                self.assertTrue(w['meaning'].strip(), (f, t, w['text']))
                m = re.sub(r'[(（][^)）]*[)）]', '', w['meaning'])  # the dictionary word of the language learned may stand in brackets
                if f in ('zh', 'ja'):
                    self.assertRegex(m, HAN if f == 'zh' else HAN + '|' + KANA)
                    self.assertNotRegex(m, '[A-Za-z]' if f == 'ja' else '[A-Za-zぁ-ヿ]', w['text'])
                else:
                    self.assertNotRegex(m, HAN + '|' + KANA, w['text'])
            for v in self.made[f, t]['verses']:
                self.assertTrue(all(p['meaning'] for p in v['pieces']), (f, t, v['ref']))


if __name__ == '__main__':
    unittest.main()
