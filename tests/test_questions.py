"""Every question of the learning app, held to the rules of a fair question. scripts/learn_questions.py plays all lessons of all twenty pairs
in the built page and writes out each question with its choices; faults() names what is wrong with one pair. A rule that finds nothing proves
nothing until it has found something, so TestTheRules plants one bad question for each rule.

The rules are those of Haladyna, Downing and Rodriguez (2002) that a script can check: one right answer, choices of one kind and of like
length, no choice that gives itself away, three choices. The Bible text is compared with the downloaded Bibles, read here on its own.

    python3 -m unittest tests.test_questions                needs the built site (python3 scripts/build_site.py --draft)
"""
import collections, copy, csv, glob, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
RAW = os.path.join(ROOT, 'data', 'raw')
import learn_pairs  # noqa: E402
HAN, KANA, ARABIC, LATIN = r'[\u3400-\u9fff]', r'[\u3040-\u30ff]', r'[\u0600-\u06ff]', r'[A-Za-z]{2}'
OTHER = {'en': (HAN, KANA, ARABIC), 'es': (HAN, KANA, ARABIC), 'ja': (ARABIC, LATIN), 'zh': (KANA, ARABIC, LATIN), 'ur': (HAN, KANA, LATIN)}


def wide(s):
    """How long a text looks: a Chinese or Japanese character is as wide as two letters."""
    return len(re.sub(r'[\u3040-\u30ff\u3400-\u9fff\uff00-\uffef]', '00', s))


def bare(s):
    return re.sub(r'[\s\u201c\u201d\u2018\u300c\u300d\u300e\u300f\u00ab\u00bb]', '', s or '')  # without the quotation marks that a choice leaves out


def stands(text, word):
    """Is this word in the text, as a word? "en" is not in "enviar"."""
    text, word = text.lower(), word.lower()
    if re.search(HAN + '|' + KANA, word):
        return word in text
    return bool(re.search(r'(?<!\w)' + re.escape(word) + r'(?!\w)', text))


def family(o):
    k = (o.get('kind') or '').split('-')[0]
    return {'name': 'noun', 'part': 'adj'}.get(k, k)


def form_fits(wrong, right):
    """English: "created" stands for the past and after "has been"; "gave" and "given" for one of them only."""
    return wrong == right or right in ('verb-past', 'verb-ed') and wrong in ('verb-past', 'verb-ed', 'verb-done-ed') or right.startswith('verb-done') and wrong in ('verb-ed', 'verb-done', 'verb-done-ed')


def same_form(a, b):
    """A verb of the same form, a noun of the same gender and number: "He are my soul" is ruled out by grammar alone."""
    f, ka, kb = family(a), a.get('kind') or '', b.get('kind') or ''
    return f == family(b) and (f not in ('noun', 'verb') or form_fits(ka, kb) or 'name' in (ka, kb) or '-' not in ka + kb)


def parts(meaning):
    """The meanings on a card, one by one: "to give, to grant" has two."""
    m = re.sub(r'\s*[(\uff08][^)\uff09]*[)\uff09]', '', meaning).lower()
    return {re.sub(r'^(to|the|a|an) ', '', x.strip()) for x in re.split('[,;/\u060c\u3001\uff0c\uff1b]', m) if x.strip()}


def capital(t):
    """Is the first letter a capital? None in a writing without capitals."""
    c = next((x for x in t if x.lower() != x.upper()), None)  # not the mark before \u02bcElohim
    return c and c == c.upper()


BELIEF = ('kami-no-ko', 'yomigaeri', 'tsukutta-kata', 'amen')  # a reply that does not fit is marked "Not this one": never a true word about God


def faults(pair, d):
    """{rule: [what is wrong]} for one pair of languages."""
    f, t = pair.split('-')
    bad, I = collections.defaultdict(list), d['items']

    def hit(rule, *what):
        if what not in bad[rule]:
            bad[rule].append(what)
    for what in d['twice']:
        hit('asked twice in a lesson', what)
    for key, pool in d['pools'].items():  # every wrong choice that can ever be drawn, not only the ones drawn now
        a, kind = I[key.rsplit('/', 1)[0]], key.rsplit('/', 1)[1]
        for b in (I[x] for x in pool):
            if parts(a['en']) & parts(b['en']) if a['word'] else a['en'] == b['en']:
                hit('a wrong choice is also right', key, a['text'], a['en'], b['text'], b['en'])
            if (set(a['sense'].split(',')) & set(b['sense'].split(','))) - {'', 'dark', 'good'}:
                hit('a wrong choice is also right', key, a['text'], b['text'], a['sense'])
            if kind == 'listen' and a['sound'] == b['sound']:
                hit('two choices sound alike', key, a['text'], b['text'])
            if kind == 'gap' and 'divine' in b['sense'].split(','):
                hit('a name of God as a wrong choice in a verse', key, b['text'])
            if kind == 'gap' and 'dark' in b['sense'].split(','):  # "the evil of God is eternal life"
                hit('a dark word as a wrong choice in a verse', key, b['text'])
            if kind == 'gap' and 'dark' in a['sense'].split(',') and 'good' in b['sense'].split(','):  # "lead us not into righteousness"
                hit('a good word as a wrong choice for a dark one', key, b['text'])
    for i, a in I.items():
        if a['word'] and not a['kind']:
            hit('a word without a kind', i, a['text'])
        if a['word'] and a['ref'] in d['verses'] and a['text'].lower() not in d['verses'][a['ref']]['text'].lower():
            hit('the verse does not have the word', i, a['text'], a['ref'])
    for v in d['verses'].values():
        if re.sub(r'\s', '', ''.join(p['text'] for p in v['pieces'])) != re.sub(r'\s', '', v['text']):
            hit('the pieces are not the verse', v['ref'])
    for q in d['questions']:
        kind, after = re.sub(r'\d+$', '', q['key'].rsplit('/', 1)[-1]), bare(q['after'])  # after: what stands there after an answer that was not right
        if q.get('of') and bare(q['place']) not in after:
            hit('after a miss the verse and its Bible are not named', q['key'])
        if q.get('of') and q['type'] != 'order' and bare(q['whole']) not in after:
            hit('after a miss the verse is not shown', q['key'])
        if q['type'] == 'order':
            shown, sets = [bare(x) for t in q['tiles'] for x in t['shown'].split() if bare(x)], sorted(t['t'] for t in q['tiles'])
            if q['script'] not in ('romaji', 'kana') and any(x not in after for x in ([bare(t['t']) for t in q['tiles']] if not q.get('of') else shown)):  # a phrase in kana: its parts are not cut in kana
                hit('after a miss the answer is not shown', q['key'])
            if q.get('of'):  # a verse: the order is the one its Bible has, so the learner is told which verse it is and can look at it
                if bare(q['place']) not in bare(q['top']):
                    hit('the verse to build is not named', q['key'])
                if any(x not in bare(q['look']) for x in shown):
                    hit('the verse cannot be looked at again', q['key'])
                if q['also']:
                    hit('a verse in an order its Bible does not have', q['key'])
                for t in q['tiles']:
                    if q['script'] != 'hant' and re.sub(r'.*?([\u3001\u3002\uff0c\uff1b\uff1a\u300d\u300f,.;:!?\u061f\u06d4\u060c\u061b]*)$', r'\1', t['t'], flags=re.S) not in t['shown']:
                        hit('a part has lost its mark', q['key'], t['t'], t['shown'])
            for o in q['also']:
                if sorted(o) != sets or o == [t['t'] for t in q['tiles']]:
                    hit('another order has other parts', q['key'], o)
            if len(q['tiles']) < 2 or not q['hint'].strip():
                hit('nothing to order, or no help', q['key'])
            if not q['heard']:  # two orders can both be good grammar (kami wa hajime ni, hajime ni kami wa): where there is a voice the one meant is heard
                hit('more than one order can be right', q['key'])
            continue
        if q['type'] == 'typed':
            same = [x['text'] for x in I.values() if x['word'] and x['text'] != q['item']['text'] and parts(x['en']) == parts(q['item']['en'])]
            if kind == 'type' and same:
                hit('two words could be typed', q['key'], same)
            continue
        ops, again = q['options'], 'again' in q['level']
        right = [o for o in ops if o['id'] == q['right']]
        if len(right) != 1:
            hit('not one right answer', q['key'])
            continue
        if bare(right[0]['shown']).lower() not in (after + re.sub(r'[(\uff08][^()\uff08\uff09]*[)\uff09]', '', after)).lower():
            hit('after a miss the answer is not shown', q['key'], right[0]['shown'], q['after'][:80])
        r, wrong, shown = right[0], [o for o in ops if o['id'] != q['right']], [o['shown'].strip().lower() for o in ops]
        show = (q['where'], q['key'], r['shown'], tuple(o['shown'] for o in wrong))
        if len(set(shown)) < len(shown) or '' in shown:
            hit('two choices read the same, or one is empty', *show)
        if len(ops) > 3 or not wrong or not again and len(ops) < 3 and not (r.get('word') and q.get('met', 2) < 2):
            hit('not three choices', *show)
        lr, lw = wide(r['shown']), [wide(o['shown']) for o in wrong]
        if lw and q.get('near', 1) and (lr > 1.8 * max(lw) and lr - max(lw) > 6 or lr * 1.8 < min(lw) and min(lw) - lr > 6):
            hit('the length gives it away', *show)
        if q.get('prompt2'):  # a reply in a conversation
            for o in wrong:
                if o['id'].rsplit(':', 1)[-1] in BELIEF:
                    hit('what we believe is marked as wrong', *show)
        if kind in ('meaning', 'listen'):
            for o in ops:
                if any(re.search(x, o['shown']) for x in OTHER[f]):
                    hit('a choice in another language', q['key'], o['shown'])
        if kind in ('meaning', 'say') and r.get('word') and stands(q['card'], r['shown']):
            hit('the answer is on the card', *show)
        if kind == 'gap':
            line = d['verses'].get(r.get('ref') or '', {}).get('line') or {}
            own = q['card'].replace(line.get('text') or '\0', ' ')  # the learner's own Bible under the verse; in Chinese and Japanese it may use the same characters
            if '?' not in q['card']:
                hit('no gap in the verse', q['key'])
            if stands(q['card'], r['text']):
                hit('the answer is on the screen', r['text'], q['card'][:120])
            if len({capital(o['shown']) for o in ops}) > 1:
                hit('a capital letter gives it away', *show)
            for o in wrong:
                if stands(own, o['text']):
                    hit('a wrong choice is on the screen', o['text'], own[:120])
                if not same_form(o, r) and not q.get('small'):  # small: the lesson on the small words of a verse, asked against each other
                    hit('the kind of word gives it away', *show)
    return bad


def built():
    p = os.path.join(ROOT, 'site', 'learn', 'index.html')
    if not os.path.exists(p):
        return False
    with open(p, encoding='utf8') as f:
        return 'function nearTwo' in f.read()


try:
    import playwright.sync_api  # noqa: F401
    import learn_questions
except ImportError:
    learn_questions = None


@unittest.skipUnless(learn_questions and built(), 'needs the built site and Playwright')
class TestEveryQuestion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = learn_questions.bank(rounds=1)

    def test_no_question_breaks_a_rule(self):
        bad = {pair: {k: v[:4] for k, v in faults(pair, d).items()} for pair, d in self.bank.items()}
        self.maxDiff = None
        self.assertEqual({k: v for k, v in bad.items() if v}, {})
        n = sum(len(d['questions']) for d in self.bank.values())
        self.assertEqual(len(self.bank), 20)
        self.assertGreater(n, 30000)

    # Words that read well in a gap of this verse and are true there too, or say something false about God. Found by reading every possible gap, 2026-12-31.
    NEVER = {'Jhn.3.16': ('created', 'were made', 'cre\u00f3', '\u9020', '\u521b\u9020', '\u062e\u0644\u0642 \u06a9\u06cc\u0627', 'gift', 'regalo', '\u793c\u7269', '\u8cdc\u7269'),
             'Jhn.3.17': ('forgive', 'cre\u00f3', '\u9020', '\u9976\u6055'), 'Mat.28.18': ('things', 'kingdom', '\u5fa1\u56fd', '\u56fd\u5ea6'),
             'Mat.6.9': ('shepherd', 'Pastor', '\u7f8a\u98fc\u3044', '\u7267\u8005'), 'Mat.6.11': ('send',), 'Mat.6.13': ('send',),
             'Psa.23.1': ('light', 'life', '\u5149', '\u547d', '\u751f\u547d', '\u0646\u064f\u0648\u0631'), 'Psa.23.4': ('lead', '\u5b88\u308b', '\u5f15\u5bfc'),
             'Rom.6.23': ('end', 'will', 'kingdom', '\u7d42\u308f\u308a', '\u5fa1\u5fc3', '\u65e8\u610f')}

    def test_no_gap_has_a_second_true_answer_or_a_false_line_about_god(self):
        seen = 0
        for pair, d in self.bank.items():
            for key, pool in d['pools'].items():
                ref = d['items'][key[:-4]].get('ref') if key.endswith('/gap') else None
                if ref in self.NEVER and ref in d['verses']:
                    seen += 1
                    self.assertEqual({d['items'][i]['text'] for i in pool} & set(self.NEVER[ref]), set(), (pair, key))
        self.assertGreater(seen, 200)
        known = {(lang, w) for lang, words in learn_pairs.choice_words().items() for w in words}
        for lang, refs in learn_pairs.also_fits().items():  # the whole list, as the app uses it
            for ref, words in refs.items():
                self.assertEqual([w for w in words if (lang, w) not in known], [], (lang, ref))
                for pair, d in self.bank.items():
                    if pair.endswith('-' + lang):
                        for key, pool in d['pools'].items():
                            if key.endswith('/gap') and d['items'][key[:-4]].get('ref') == ref and ref in d['verses']:
                                self.assertEqual({d['items'][i]['text'].lower() for i in pool} & set(words), set(), (pair, key))

    @unittest.skipUnless(os.path.exists(os.path.join(RAW, 'bsb.tsv')) and os.path.isdir(os.path.join(RAW, 'cmncbs')), 'needs data/raw (scripts/fetch_data.sh)')
    def test_every_verse_is_the_text_of_its_bible(self):
        texts = set()
        for pair, d in self.bank.items():
            f, t = pair.split('-')
            for ref, v in d['verses'].items():
                texts.add((t, ref, v['text']))
                if v.get('line'):
                    texts.add((f, ref, v['line']['text']))
        english = bsb({ref for lang, ref, _ in texts if lang == 'en'})
        self.assertGreater(len(texts), 100)
        for lang, ref, text in texts:
            if lang == 'en':
                words = lambda s: re.findall(r'[A-Za-z]+(?:\u2019[a-z]+)?', s)
                self.assertEqual(words(text), words(english[ref]), ref)
            else:
                self.assertEqual(re.sub(r'\s', '', text), re.sub(r'\s', '', usfm(lang, ref)), (lang, ref))


# ---------- the downloaded Bibles ----------
DIRS = {'ja': 'jpnm', 'es': 'spapddpt', 'zh': 'cmncbs', 'ur': 'urdoucv'}
NAMES = {'Gen': 'Genesis', 'Psa': 'Psalm', 'Mat': 'Matthew', 'Jhn': 'John', 'Rom': 'Romans'}


def usfm(lang, ref):
    book, chapter, verse = ref.split('.')
    path = [x for x in glob.glob(os.path.join(RAW, DIRS[lang], 'usfm', '**', '*'), recursive=True) if re.search(r'(^|[^A-Z])%s[^/]*\.u?sfm$' % book.upper(), os.path.basename(x), re.I)][0]
    with open(path, encoding='utf-8-sig') as f:
        cs = re.split(r'\\c\s+(\d+)', f.read())
    vs = re.split(r'\\v\s+(\d+)\S*\s', dict(zip(cs[1::2], cs[2::2]))[chapter])
    s = dict(zip(vs[1::2], vs[2::2]))[verse]
    s = re.sub(r'\\(f|x|fe)\s.*?\\\1\*', '', s, flags=re.S)  # notes
    s = re.sub(r'\\(s\d?|ms\d?|r|mr|d|sp|cl|cp)\s[^\n]*', '', s)  # headings
    s = re.sub(r'\\\+?w\s+([^|\\]*)(\|[^\\]*)?\\\+?w\*', r'\1', s)
    s = re.sub(r'\\rb\s+([^|\\]*)\|[^\\]*\\rb\*', r'\1', s)
    return re.sub(r'\\\+?[a-z]+\d?\*?\s?', ' ', s)


def bsb(refs):
    """The Berean Standard Bible from its table of words, put in the English order."""
    want = {'%s %s:%s' % (NAMES[r.split('.')[0]], *r.split('.')[1:]): r for r in refs}
    rows, now = collections.defaultdict(list), None
    with open(os.path.join(RAW, 'bsb.tsv'), encoding='utf8', newline='') as f:
        for r in csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            if len(r) > 18:
                now = want.get(r[12].strip()) if r[12].strip() else now
                if now:
                    rows[now].append((int(r[2]), r[18]))
    return {k: re.sub(r'[\[\]{}]|<[^>]*>|vvv', '', ' '.join(x for _, x in sorted(v, key=lambda x: x[0]))) for k, v in rows.items()}


class TestTheForms(unittest.TestCase):
    """A form that grammar alone rules out is another kind: "Therefore go and makes me lie down", "All authority has been gave". Found in a sample, 2027-01-01."""
    def test_the_form_of_each_english_and_urdu_verb(self):
        with open(os.path.join(ROOT, 'data', 'meanings', 'choices.tsv'), encoding='utf8', newline='') as f:
            kind = {(r['lang'], r['word']): r['kind'] for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)}
        for (lang, w), k in kind.items():
            if lang == 'en' and k == 'verb':
                self.assertNotRegex(w, r'^\w+(s|ed|ing)\b|^to |^(came|gave|was|were|have) ', w)
        for wrong, right in (('makes me lie down', 'go'), ('came to', 'come'), ('gave', 'given'), ('was', 'given'), ('given', 'gave'), ('done', 'created'), ('to obey', 'send')):
            self.assertFalse(form_fits(kind['en', wrong], kind['en', right]), (wrong, right))
        for wrong, right in (('created', 'given'), ('created', 'gave'), ('commanded', 'loved'), ('walk', 'go')):
            self.assertTrue(form_fits(kind['en', wrong], kind['en', right]), (wrong, right))
        polite = '\u062f\u06cc\u062c\u0626\u06d2', '\u062c\u0627\u0624'  # please give; go (to a friend)
        self.assertFalse(form_fits(kind['ur', polite[0]], kind['ur', polite[1]]))


class TestTheSenses(unittest.TestCase):
    """Words that a learner could defend for each other, found by reading every list of taught words, share a sense in choices.tsv."""
    NEAR = {'zh': ('\u4e07\u6c11 \u4e16\u4eba', '\u4e16\u4e0a \u5730\u4e0a', '\u4e07\u6c11 \u56fd\u5ea6'), 'en': ('world nations', 'men world', 'with beside', 'Then Therefore', 'made done', 'soul life'),
            'es': ('mundo tierra', 'mundo gentes', 'hombres mundo', 'pecado mal', 'Vayan ande'), 'ja': ('\u4e16 \u56fd\u6c11', '\u4e16 \u4eba\u3005', '\u5149 \u6804\u5149', '\u3044\u3064\u3082 \u65e5\u3054\u3068'), 'ur': ('\u062f\u064f\u0646\u06cc\u0627 \u0642\u0648\u0645\u0648\u06ba', '\u062f\u064f\u0646\u06cc\u0627 \u0622\u062f\u0645\u06cc\u0648\u06ba')}

    def test_near_words_are_never_choices_against_each_other(self):
        with open(os.path.join(ROOT, 'data', 'meanings', 'choices.tsv'), encoding='utf8', newline='') as f:
            sense = {(r['lang'], r['word']): set(r['sense'].split(',')) - {'', 'dark', 'good'} for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)}
        for lang, pairs in self.NEAR.items():
            for a, b in (p.split(' ') for p in pairs):
                self.assertTrue(sense[lang, a] & sense[lang, b], (lang, a, b))


class TestTheRules(unittest.TestCase):
    """One good little course, and the same course with one fault at a time."""
    def setUp(self):
        def item(i, text, en, kind='noun', sense='', **o):
            return dict({'id': i, 'text': text, 'sound': text.lower(), 'en': en, 'word': True, 'kind': kind, 'sense': sense, 'ref': 'Jhn.1.4'}, **o)
        self.d = {'items': {x['id']: x for x in (item('a', 'vida', 'life'), item('b', 'luz', 'light'), item('c', 'valle', 'lowland'), item('g', 'Dios', 'God', 'name', 'god,divine'))},
                  'twice': [], 'pools': {'a/meaning': ['b', 'c'], 'a/gap': ['b', 'c'], 'a/listen': ['b', 'c']},
                  'verses': {'Jhn.1.4': {'ref': 'Jhn.1.4', 'text': 'vida luz valle Dios', 'pieces': [{'text': 'vida luz '}, {'text': 'valle Dios'}], 'line': {'text': 'life light'}}}}
        opt = lambda i, shown: dict(self.d['items'][i], shown=shown)
        seen = {'of': 'Jhn.1.4', 'place': 'John 1:4 PDT', 'whole': 'vida luz valle Dios', 'after': 'vida life John 1:4 PDT vida luz valle Dios'}
        base = {'where': 'x', 'level': 'new', 'script': 's', 'type': 'choice', 'prompt': '', 'right': 'a', 'near': 2, 'met': 2}
        self.d['questions'] = [dict(base, **seen, key='a/meaning', card='vida', options=[opt('a', 'life'), opt('b', 'light'), opt('c', 'lowland')]),
                               dict(base, **seen, key='a/gap', card='John 1:4 En Él estaba la ? In Him was life', options=[opt('a', 'vida'), opt('b', 'luz'), opt('c', 'valle')]),
                               dict(base, key='v/build0', type='order', hint='In Him was life', heard=True, **dict(seen, after='En Él la vida. John 1:4 PDT'), top='John 1:4 PDT', look='En Él la vida.', also=[], tiles=[{'t': 'En Él', 'shown': 'En Él'}, {'t': 'la vida.', 'shown': 'la vida.'}]),
                               dict(base, key='p/order', type='order', hint='I go to church every week.', heard=True, top='', look='', after='Cada semana voy a la iglesia', also=[['voy a la iglesia', 'Cada semana']],
                                    tiles=[{'t': 'Cada semana', 'shown': 'Cada semana'}, {'t': 'voy a la iglesia', 'shown': 'voy a la iglesia'}]),
                               dict(base, **seen, key='a/type', type='typed', item=self.d['items']['a'])]

    def found(self, change):
        d = copy.deepcopy(self.d)
        change(d)
        return set(faults('en-es', d))

    def test_a_good_course_has_no_fault(self):
        self.assertEqual(dict(faults('en-es', self.d)), {})

    def test_each_rule_finds_its_fault(self):
        def q(n, **o):
            return lambda d: d['questions'][n].update(o)

        def option(n, k, **o):
            return lambda d: d['questions'][n]['options'][k].update(o)

        def item(i, **o):
            return lambda d: d['items'][i].update(o)
        for rule, change in (
                ('asked twice in a lesson', lambda d: d['twice'].append('x a/gap')),
                ('a wrong choice is also right', item('b', en='light, life')),
                ('a wrong choice is also right', lambda d: (item('a', sense='live')(d), item('b', sense='be,live')(d))),
                ('two choices sound alike', item('b', sound='vida')),
                ('a name of God as a wrong choice in a verse', lambda d: d['pools']['a/gap'].append('g')),
                ('a dark word as a wrong choice in a verse', item('b', sense='dark')),
                ('a good word as a wrong choice for a dark one', lambda d: (item('a', sense='evil,dark')(d), item('b', sense='light,good')(d))),
                ('a word without a kind', item('c', kind='')),
                ('the verse does not have the word', item('c', text='monte')),
                ('the pieces are not the verse', lambda d: d['verses']['Jhn.1.4']['pieces'].pop()),
                ('nothing to order, or no help', q(2, hint='')),
                ('more than one order can be right', q(2, heard=False)),
                ('the verse to build is not named', q(2, top='')),
                ('the verse cannot be looked at again', q(2, look='')),
                ('a verse in an order its Bible does not have', q(2, also=[['la vida.', 'En \u00c9l']])),
                ('a part has lost its mark', lambda d: d['questions'][2]['tiles'][1].update(shown='la vida')),
                ('another order has other parts', q(3, also=[['voy', 'Cada semana']])),
                ('after a miss the verse and its Bible are not named', q(0, after='vida life vida luz valle Dios')),
                ('after a miss the verse is not shown', q(1, after='vida life John 1:4 PDT')),
                ('after a miss the answer is not shown', q(0, after='John 1:4 PDT vida luz valle Dios')),
                ('after a miss the answer is not shown', q(3, after='Cada semana')),
                ('two words could be typed', item('c', en='the life')),
                ('not one right answer', q(0, right='z')),
                ('what we believe is marked as wrong', lambda d: (q(0, prompt2='Pick your reply.')(d), option(0, 1, id='phrase:kami-no-ko')(d))),
                ('two choices read the same, or one is empty', option(0, 1, shown='lowland')),
                ('two choices read the same, or one is empty', option(0, 1, shown='')),
                ('not three choices', lambda d: d['questions'][0]['options'].pop()),
                ('the length gives it away', option(0, 0, shown='life that never comes to an end')),
                ('the length gives it away', lambda d: (option(0, 1, shown='a light that shines')(d), option(0, 2, shown='the deep valley')(d))),
                ('a choice in another language', option(0, 1, shown='\u5149')),
                ('the answer is on the card', q(0, card='vida: life')),
                ('no gap in the verse', q(1, card='John 1:4')),
                ('the answer is on the screen', q(1, card='John 1:4 En la vida ? la')),
                ('a wrong choice is on the screen', q(1, card='John 1:4 luz ?')),
                ('a capital letter gives it away', option(1, 1, shown='Luz')),
                ('the kind of word gives it away', option(1, 1, kind='verb')),
                ('the kind of word gives it away', lambda d: (option(1, 0, kind='verb-s')(d), option(1, 1, kind='verb-ed')(d), option(1, 2, kind='verb-s')(d)))):
            self.assertIn(rule, self.found(change))


if __name__ == '__main__':
    unittest.main()
