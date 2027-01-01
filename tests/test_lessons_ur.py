"""The Urdu lessons, both ways, by kind of mistake: the course for English speakers (frontends/learn/urdu-unit1.json) and the
mixed pairs with Urdu on one side (data/meanings/, scripts/learn_pairs.py). Each kind is a rule over every lesson, so a new
lesson with the same mistake fails too. The list of repairs with their sources: data/meanings/changes-ur-2026-12-26.md.

    python3 -m unittest tests.test_lessons_ur"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import learn_pack  # noqa: E402

LEARN = [(f, 'ur') for f in ('es', 'zh', 'ja')]          # (I speak, I learn)
SPEAK = [('ur', t) for t in ('en', 'es', 'zh', 'ja')]
ARABIC, HAN, KANA = '[؀-ۿ]', '[一-鿿]', '[぀-ヿ]'
MARKS = re.compile('[ً-ْٰٔ]')        # short vowels, tashdeed, hamza above: printed or not, it is one word


def read(*p):
    with open(os.path.join(ROOT, *p), encoding='utf8') as f:
        return f.read()


def bare(s):
    return MARKS.sub('', s.replace('ئ', 'ی'))


UNIT = json.loads(read('frontends', 'learn', 'urdu-unit1.json'))
BUILT = os.path.exists(os.path.join(learn_pack.WS_DATA, 't', 'urd', 'Jhn', '3.json'))


@unittest.skipUnless(BUILT, 'no built Urdu text: run scripts/build_workspace.py')
class TestTheUrduCourse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.U = learn_pack.urdu_course()
        cls.words = {w['id']: w for w in cls.U['words']}
        cls.at = {w['id']: (w['ref'], w['from'], w['to']) for w in cls.U['words']}

    def test_every_letter_and_mark_of_the_verses_is_taught(self):
        taught = {c['letter'] for L in UNIT['lessons'] if L.get('script') for c in L['script']['letters']}
        taught |= {c['mark'] for L in UNIT['lessons'] if L.get('script') for c in L['script']['marks']}
        taught |= {'ئ'}  # ye with hamza as one sign: the note of lesson 5 says so
        for v in self.U['verses']:
            self.assertFalse(set(v['text']) - taught - set(' ۔'), v['ref'])

    def test_a_number_in_the_why_line_is_the_number_of_words(self):
        n = {'Two words': 2, 'Seven small words': 7, 'Eight more words': 8, 'four new ones': 4, 'Three words': 3, 'One word in two forms': 3}
        for L in UNIT['lessons']:
            hit = [k for k in n if L['why']['en'].startswith(k) or k == 'four new ones' and k in L['why']['en']]
            if L['words']:
                self.assertEqual([n[k] for k in hit], [len(L['words'])], L['id'])

    def test_only_a_postposition_is_said_to_come_after_its_word(self):
        L = UNIT['lessons'][2]
        self.assertIn('ne, se, par', L['why']['en']); self.assertIn('ne, se, par', L['why']['ja'])
        self.assertIn('(ne, se, par)', L['script']['points'][0]['en']); self.assertIn('ne, se, par', L['script']['points'][0]['ja'])

    def test_the_marks_have_their_urdu_names_and_every_roman_letter_has_its_rule(self):
        self.assertEqual([c['name'] for L in UNIT['lessons'] if L.get('script') for c in L['script']['marks']], ['pesh', 'zabar', 'zer', 'tashdeed', 'hamza'])
        rules = ' '.join(r['en'] for r in UNIT['roman']['rules'])
        self.assertIn('q', ''.join(v['roman'] for v in UNIT['verses']))
        self.assertRegex(rules, r'\bq is\b')
        he = [c for L in UNIT['lessons'] if L.get('script') for c in L['script']['letters'] if c['name'] == 'chhoTee he'][0]
        self.assertNotIn('short vowel', he['sound']['en'])  # ke ends in e, and e is always long


@unittest.skipUnless(BUILT and shutil.which('node'), 'needs the built Urdu text and node')
class TestTheUrduPairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = learn_pack.build(urdu=True)
        cls.P, cls.V, cls.made = cls.D['pairs'], cls.D['pairs']['verses'], {}
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, 'base.json')
            with open(base, 'w', encoding='utf8') as f:
                json.dump(cls.D, f, ensure_ascii=False)
            for f, t in LEARN + SPEAK:
                out = subprocess.run(['node', os.path.join(ROOT, 'scripts', 'learn_mix.js'), base, f, t], capture_output=True, check=True, encoding='utf8').stdout
                cls.made[f, t] = json.loads(out)['verses']
        cls.rows = [l.split('\t') for l in read('data', 'meanings', 'meanings.tsv').rstrip('\n').split('\n')[1:]]

    def cards(self, f, t):
        return [(v['ref'], w) for v in self.made[f, t] for w in v['words'] if not w.get('verse')]

    def test_every_piece_has_its_own_phrase(self):
        n = 0
        for (f, t), made in self.made.items():
            for v in made:
                self.assertEqual(len(v['pieces']), len(self.V[t][v['ref']]['pieces']), (f, t, v['ref']))
                self.assertTrue(all(p['meaning'].strip() for p in v['pieces']), (f, t, v['ref'])); n += 1
        self.assertEqual(n, 145)

    def test_a_card_and_a_phrase_are_in_the_language_of_the_learner(self):
        for (f, t), made in self.made.items():
            for v in made:
                for s in [p['meaning'] for p in v['pieces']] + [w['meaning'] for w in v['words'] if not w.get('verse')]:
                    s = re.sub(r'[(（][^)）]*[)）]', '', s)
                    if f == 'ur':
                        self.assertRegex(s, ARABIC); self.assertNotRegex(s, '[A-Za-z]|%s|%s' % (HAN, KANA))
                    else:
                        self.assertNotRegex(s, ARABIC, (f, t, v['ref']))
                        self.assertRegex(s, {'es': '[a-z]', 'zh': HAN, 'ja': '%s|%s' % (HAN, KANA)}[f])
                        if f == 'zh':
                            self.assertNotRegex(s, KANA)

    def test_the_words_of_a_phrase_come_from_the_learners_bible_or_a_named_source(self):
        """The learner's own Bible in the 21 verses, a word of meanings.tsv or piece-words.tsv (each with its page), or a word of grammar."""
        table = lambda f: [l.split('\t') for l in read('data', 'meanings', f).rstrip('\n').split('\n')[1:]]
        extra = {}
        for r in table('meanings.tsv') + table('piece-words.tsv'):
            extra.setdefault((r[0], r[2]), []).append(r[3].lower())
        grammar = {'ur': 'کرے کریں دی دیتا یہ والی'.split(), 'es': 'son hay haya esa esas mí le ellos ellas'.split()}
        n = 0
        for t, ref, f, phrase in table('pieces.tsv'):
            if 'ur' not in (t, f):
                continue
            pool, phrase, n = ' '.join([v['text'].lower() for v in self.V[f].values()] + extra[t, f]), phrase.lower(), n + 1
            if f == 'zh':
                left = [c for c in re.findall(HAN, phrase) if c not in pool]
            elif f == 'ja':
                left = [c for c in re.findall('[\u4e00-\u9fff\u30a1-\u30f6]', phrase) if c not in pool]
            else:
                word, size = (ARABIC + '+', 3) if f == 'ur' else (r'\w+', 4)
                words = lambda x: [bare(w) for w in re.findall(word, re.sub('[\u06D4\u060C\u061B]', ' ', x))]
                stems = {w[:size] for w in words(pool)}
                left = [w for w in words(phrase) if w[:size] not in stems and w not in {bare(g) for g in grammar[f]}]
            self.assertEqual(left, [], (t, f, ref))
        self.assertEqual(n, 145)

    def test_a_not_of_the_piece_is_in_its_phrase(self):
        """The piece of the verse says "not" or "nothing": the phrase says it too, and the other way round."""
        no = {'ur': r'(?<!\S)(نہ|نہیں|بغیر)(?![^\s۔،])', 'es': r'\b(no|nunca|nada|ninguna?|sin)\b', 'zh': '不|没|无', 'en': r"\b(not|no|nothing|without)\b",
              'ja': r'ない|ません|ことなく|ず、|ずに|なかった'}
        for (f, t), made in self.made.items():
            for v in made:
                a = any(re.search(no[t], p['text'].lower()) for p in v['pieces'])
                b = any(re.search(no[f], p['meaning'].lower()) for p in v['pieces'])
                self.assertEqual(a, b, (f, t, v['ref'], [p['meaning'] for p in v['pieces']]))

    def test_a_verb_is_never_cut_to_its_noun(self):
        """Urdu says "loved" with a noun and a verb: مَحَبّت کی. A card for a verb has both."""
        lone = {bare(x) for x in 'خلق مَحَبّت ایمان نَجات سزا دعا مُعاف تعلیم عَمل حُکم شاگرد غُسل بحال رہنمائی خوف تسلّی چمکتا دیا روز شاداب'.split()}
        for r in (r for r in self.P['wfw'].values()):
            for x in r.get('ur', []):
                self.assertNotIn(bare(x[1]), lone, x)
        for f, t in SPEAK:
            for ref, w in self.cards(f, t):
                if self.P['choice'].get(t, {}).get(w['text'].lower(), [''])[0].startswith('verb'):
                    self.assertNotIn(bare(w['meaning']), lone, (t, ref, w['text']))

    def test_every_urdu_word_on_a_card_is_in_the_verse(self):
        for f, t in LEARN:
            for ref, w in self.cards(f, t):
                self.assertIn(w['text'], self.V['ur'][ref]['text'], (f, ref))

    def test_a_changed_form_shows_the_form_of_the_dictionary(self):
        """A plural before a postposition (راہوں) or a verb form is not in a dictionary: the card names the entry, in brackets."""
        for f, t in LEARN:
            for ref, w in self.cards(f, t):
                kind = self.P['choice']['ur'][w['text']][0]
                if kind in ('noun-op', 'verb-now', 'verb-past', 'verb-may', 'verb-ask') and w['text'] not in ('دیکھو',):
                    self.assertRegex(w['meaning'], r'[(（]%s[^)）]*[)）]' % ARABIC, (f, ref, w['text']))

    def test_every_urdu_row_names_its_source(self):
        rows = [r for r in self.rows if 'ur' in (r[0], r[2])]
        self.assertGreater(len(rows), 200)
        for r in rows:
            self.assertEqual(len(r), 6, r)
            self.assertRegex(r[4], 'Wiktionary|CC-CEDICT|the words of the verse', r)
            if 'Wiktionary' in r[4]:
                self.assertRegex(r[5], r'^https://en\.wiktionary\.org/', r)

    def test_every_taught_word_has_a_kind_and_two_right_answers_never_meet(self):
        apart = {frozenset(x.split('|')) for x in APART}
        for (f, t), _ in self.made.items():
            C, W = self.P['choice'].get(t), [w for _, w in self.cards(f, t)]
            if t == 'ja' and not C:
                continue  # the kinds of the Japanese words come with the Japanese repairs
            for w in W:
                self.assertIn(w['text'].lower(), C, (f, t))
            split = lambda m: {bare(x) for x in re.split(r'[\s,،、/（）()]+', re.sub(r'[(（][^)）]*[)）]', '', m).lower()) if x} - SMALL
            for i, a in enumerate(W):
                for b in W[i + 1:]:
                    if a['text'].lower() == b['text'].lower() or not split(a['meaning']) & split(b['meaning']) or frozenset((a['text'], b['text'])) in apart:
                        continue
                    sa, sb = C[a['text'].lower()][1], C[b['text'].lower()][1]
                    self.assertTrue((set(sa.split(',')) & set(sb.split(','))) - {'', 'dark', 'good'}, (f, t, a['text'], a['meaning'], b['text'], b['meaning']))


SMALL = {bare(x) for x in 'کے کا کی کو ہمیں اُنہیں یہ دو دیا کرنا ہونا دینا ہے ہیں جاتے کرتے مُجھے گئیں جائے'.split()} | {'la', 'por', 'de', 'cosas', 'las', 'que', 'mi', 'dé', 'sido', 'ha'}
# read one by one: they share one word of the meaning (بخش, حُکم, پاک, دعا), and no question can take one for the other
APART = ('gave|quiet', 'condemn|have commanded', 'hallowed be|baptizing', 'baptizing|Holy', 'creó|hablen con Dios', 'santificado|bautícenlas',
         'bautícenlas|Santo', '饮食|怕', '领|去', '圣灵|施洗', '創造された|祈りなさい', '聖霊|バプテスマ')

if __name__ == '__main__':
    unittest.main()
