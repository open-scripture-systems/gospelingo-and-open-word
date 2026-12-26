"""Mix and match on /learn/ (scripts/learn_pairs.py): the verse units of any pair of languages, and the partial Strong's
concordance in data/concordance/."""
import csv, io, json, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import learn_pack  # noqa: E402
import learn_pairs  # noqa: E402


def read(*p):
    with open(os.path.join(ROOT, *p), encoding='utf8') as f:
        return f.read()


APP = read('frontends', 'learn', 'index.html')
PV = json.loads(read('frontends', 'learn', 'pair-verses.json'))['texts']
REFS = [r for _, _, rs in learn_pack.EN_UNITS for r in rs]


class TestWordCards(unittest.TestCase):
    """The sourced meanings for a word card, and the one card for 永生 (2026-12-24)."""
    def texts(self, code):
        pairs = learn_pack.build()['pairs']
        return [v['text'] for v in pairs['verses'][code].values()] + [w[1] for by in pairs['wfw'].values() for w in by.get(code, [])]

    def test_a_hand_meaning_is_for_a_word_of_the_verses(self):
        for code, forms in learn_pairs.HAND_MEANINGS.items():
            if code not in learn_pack.build()['pairs']['verses']:
                continue  # Urdu is off in this build
            T = self.texts(code)
            for form, by in forms.items():
                self.assertTrue(any(form in x for x in T), (code, form))
                self.assertNotIn(code, by, (code, form))
                self.assertTrue(by and all(x.strip() for x in by.values()), (code, form))

    def test_every_meaning_names_its_source(self):
        """Wiktionary with a link to the page as it was read, CC-CEDICT, JMdict, a word link, or the words of the other Bible in that verse."""
        rows = [x.split('\t') for x in read('data', 'meanings', 'meanings.tsv').strip().split('\n')[1:]]
        self.assertGreater(len(rows), 100)
        V = learn_pack.build()['pairs']['verses']
        for lang, word, to, meaning, source, link in rows:
            if source.startswith('Wiktionary'):
                self.assertRegex(link, r'^https://en\.wiktionary\.org/w/index\.php\?oldid=[1-9]\d+$', (word, to))
            elif source.startswith('JMdict, "'):
                self.assertIn('ja', (lang, to), (word, to))
            elif source.startswith('CC-CEDICT, "'):
                self.assertIn('zh', (lang, to), (word, to))
            elif source.startswith('the words of the verse, '):
                ref = source.rsplit(' ', 1)[1]
                squash = lambda t: ''.join(t.split()).lower()
                if to in V:  # the ending may be the dictionary form (授ける for 授けなさい)
                    self.assertIn(squash(re.split('[(（]', meaning)[0])[:3], squash(V[to][ref]['text']), (word, to))
            else:
                self.assertRegex(source, r'^word links \(data/concordance\), [GH]\d+ in \w+\.\d+\.\d+$', (word, to))

    def test_eternal_life_stands_in_john_3_16_in_every_bible(self):
        V = learn_pack.build()['pairs']['verses']
        for code, form in learn_pairs.JOINED['G166+G2222'].items():
            if code in V:
                self.assertIn(form, V[code]['Jhn.3.16']['text'], code)

    def test_the_gospel_words_come_first_when_a_verse_has_too_many(self):
        self.assertEqual(learn_pairs.KEY_WORDS[:3], ['G166+G2222', 'G4100', 'G622'])
        self.assertIn('cards.slice().sort(function (a, b) { return a.k - b.k || a.n - b.n; }).slice(6)', APP)


class TestPairVerses(unittest.TestCase):
    def test_every_unit_verse_in_every_bible(self):
        self.assertEqual(sorted(PV), ['es', 'ja', 'ur', 'zh'])
        for code, T in PV.items():
            self.assertEqual(sorted(T['verses']), sorted(REFS), code)
            self.assertTrue(all(T['verses'][r].strip() for r in REFS), code)

    def test_the_same_reading_as_the_courses(self):
        for code, name in (('es', 'text-spa-pdt.json'), ('zh', 'text-cmn-ccb.json')):
            X = json.loads(read('frontends', 'learn', name))
            for r, t in X['verses'].items():
                self.assertEqual(PV[code]['verses'][r], t, (code, r))
        X = json.loads(read('frontends', 'learn', 'text-cmn-ccb.json'))
        for r, t in X['traditional']['verses'].items():
            self.assertEqual(PV['zh']['traditional']['verses'][r], t, r)

    def test_no_markup_left(self):
        for code, T in PV.items():
            for r, t in T['verses'].items():
                self.assertNotRegex(t, r'\\|\|strong=|  ', (code, r))
        for r, t in PV['zh']['verses'].items():
            self.assertNotIn(' ', t, r)  # Chinese has no spaces


class TestConcordance(unittest.TestCase):
    def setUp(self):
        with open(learn_pairs.CONC_FILE, encoding='utf8') as f:
            self.rows = list(csv.DictReader(f, delimiter='\t'))

    def test_columns_and_verses(self):
        self.assertEqual(list(self.rows[0]), learn_pairs.CONC_COLUMNS)
        self.assertEqual(learn_pairs.CONC_COLUMNS[:8], ['ref', 'strong', 'original', 'en', 'es', 'ja', 'zh', 'ur'])
        self.assertEqual({r['ref'] for r in self.rows} - set(REFS), set())
        for r in self.rows:
            self.assertRegex(r['strong'], r'^[GH]\d+$')

    def test_aligned_cells_are_measured_never_guessed(self):
        """ja, zh and ur come only from data/concordance/aligned.tsv (scripts/concordance_align.py): eflomal links at or above
        the threshold chosen on the Kougo-yaku (quality.json), never a grammar word, never an Old Testament verse, never a
        cell a reader rejected, and every word a run of the verse as the app shows it."""
        q = json.loads(read('data', 'concordance', 'quality.json'))
        self.assertGreaterEqual(q['at_threshold']['ci95'][0], q['precision_target'])
        al, _ = learn_pairs.aligned()
        rejected = {(r['ref'], r['strong'], r['lang'], r['form']) for r in
                    csv.DictReader(io.StringIO(read('data', 'concordance', 'rejected.tsv')), delimiter='\t')}
        text = {'ja': 'ja', 'zh': 'zh', 'ur': 'ur'}
        filled = 0
        for r in self.rows:
            for k in ('ja', 'zh', 'ur'):
                if not r[k]:
                    self.assertFalse(r[k + '_source'] or r[k + '_confidence'], (r['ref'], k))
                    continue
                filled += 1
                a = al[(r['ref'], r['strong'], k)]
                self.assertEqual(a['form'], r[k])
                self.assertIn(r[k + '_source'], ('eflomal', 'eflomal+check'))
                self.assertGreaterEqual(float(r[k + '_confidence']), q['threshold'], (r['ref'], r['strong'], k))
                self.assertTrue(r['strong'].startswith('G'), r['ref'])  # the New Testament only
                self.assertNotIn(r['strong'], learn_pairs.STOP)
                self.assertNotIn((r['ref'], r['strong'], k, r[k]), rejected)
                for form in r[k].split(' | '):
                    self.assertIn(form, PV[text[k]]['verses'][r['ref']], (r['ref'], r['strong'], k, form))
        self.assertGreater(filled, 150)
        for r in self.rows:
            self.assertEqual(r['en_source'], 'berean-tables' if r['en'] else '')
            self.assertEqual(r['es_source'], 'pdt-tags' if r['es'] else '')

    def test_spot_check_is_recorded(self):
        rows = list(csv.DictReader(io.StringIO(read('data', 'concordance', 'spot-check.tsv')), delimiter='\t'))
        for k in ('zh', 'ur'):
            mine = [r for r in rows if r['lang'] == k]
            self.assertEqual(len(mine), 30, k)
            self.assertTrue(all(r['reader'] for r in mine), k)

    def test_every_spanish_word_stands_in_its_verse(self):
        for r in self.rows:
            for form in filter(None, (x.strip() for x in r['es'].split('|'))):
                for w in form.split(' '):
                    self.assertIn(w, PV['es']['verses'][r['ref']], (r['ref'], r['strong'], w))

    def test_the_readme_gives_the_coverage(self):
        n, have = learn_pairs.coverage()
        readme = read('data', 'concordance', 'README.md')
        self.assertIn('%d rows' % n, readme)
        for k, v in have.items():
            self.assertIn('| %s | %d |' % (k, v), readme)
        notice = read('NOTICE.md')
        self.assertIn('data/concordance/strongs.tsv', notice)
        self.assertIn('pair-verses.json', notice)
        self.assertIn("partial Strong's concordance", read('frontends', 'home', 'sources.html'))


class TestPairsData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = learn_pack.build()
        cls.P = cls.D.get('pairs')

    def test_languages_and_fixed_courses(self):
        if not self.P:
            self.skipTest('a build without the Bible texts')
        codes = [l['language']['code'] for l in self.P['langs']]
        self.assertEqual(codes[:2], ['en', 'ja'])
        for code in self.D['courses']:  # every course of its own is reached from its pair, unchanged
            self.assertEqual(self.P['fixed'][self.D['courses'][code]['for']['code'] + '>' + code], code)
        self.assertEqual(self.P['fixed']['en>ja'], 'ja')
        for l in self.P['langs']:
            self.assertTrue(l['language']['name']['own'], l['language']['code'])

    def test_every_bible_carries_its_credit(self):
        if not self.P:
            self.skipTest('a build without the Bible texts')
        for l in self.P['langs']:
            b = l['bible']
            for k in ('version', 'credit', 'full', 'licence', 'licence_url', 'changes'):
                self.assertTrue(b.get(k), (l['language']['code'], k))
            full = json.dumps(b['full'], ensure_ascii=False)
            if 'Biblica, Inc.' in full:  # Biblica's required lines, wherever its text is shown
                self.assertTrue(b['licence'].startswith('CC BY-SA'))
                self.assertIn('open.bible', full + b['changes']['en'])
                self.assertIn('does not necessarily endorse', b['changes']['en'])
                self.assertIn('Biblica', b['credit']['en'])

    def test_no_piece_is_a_mark_alone_and_no_verse_is_one_piece(self):
        for code, V in (self.P or {'verses': {}})['verses'].items():
            for r, v in V.items():
                self.assertGreater(len(v['pieces']), 1, (code, r))
                for p in v['pieces']:
                    self.assertTrue(re.search(r'\w', p['text']), (code, r, p['text']))

    def test_pieces_are_the_verse(self):
        if not self.P:
            self.skipTest('a build without the Bible texts')
        for l in self.P['langs']:
            code, join = l['language']['code'], l['join']
            for r, v in self.P['verses'][code].items():
                self.assertEqual(join.join(p['text'] for p in v['pieces']), v['text'], (code, r))
                if v.get('alt'):
                    self.assertEqual(''.join(p['alt'] for p in v['pieces']), v['alt'], (code, r))

    def test_one_name_is_one_piece(self):
        """Matthew 28:19: the Father, the Son and the Holy Spirit stand under one "name", so the Chinese piece holds all three."""
        for (code, r), pieces in learn_pairs.HAND_CUTS.items():
            whole = self.P['verses']['en'][r]['text'] if code == 'en' and self.P else PV.get(code, {'verses': {}})['verses'].get(r)
            if whole:
                self.assertEqual(('' if code == 'zh' else ' ').join(pieces), whole, (code, r))
        self.assertIn('奉父、子、圣灵的名', learn_pairs.HAND_CUTS['zh', 'Mat.28.19'])
        if self.P:
            v = self.P['verses']['zh']['Mat.28.19']
            self.assertEqual([p['text'] for p in v['pieces']], learn_pairs.HAND_CUTS['zh', 'Mat.28.19'])
            self.assertEqual(v['pieces'][2]['alt'], '奉父、子、聖靈的名')

    def test_the_fixed_courses_are_unchanged(self):
        for c in self.D['courses'].values():
            self.assertFalse(any(r['id'].startswith('read-mx-') for r in c['reading']))


class TestMoreVerses(unittest.TestCase):
    """Spanish and Chinese for English speakers go on after their hand-cut lessons with the other unit verses (2026-12-23)."""
    @classmethod
    def setUpClass(cls):
        cls.D = learn_pack.build()
        cls.P = cls.D.get('pairs')

    def test_the_two_courses_and_no_other(self):
        if not self.P:
            self.skipTest('a build without the Bible texts')
        self.assertEqual(self.P['extend'], ['es', 'zh'])

    def test_one_syllable_for_each_character(self):
        pin = json.loads(read('frontends', 'learn', 'pinyin-ccb.json'))['verses']
        self.assertEqual(sorted(pin), sorted(set(REFS) - {'Jhn.3.16', 'Jhn.3.17'}))  # those two have the course's own line
        for r, line in pin.items():
            self.assertEqual(len(line.split(' ')), len(re.findall('[\u3400-\u9fff]', PV['zh']['verses'][r])), r)
        self.assertIn('ráo shù le dé zuì', pin['Mat.6.12'])
        self.assertIn('fèng fù zǐ shèng líng', pin['Mat.28.19'])
        self.assertIn('bú pà', pin['Psa.23.4'])
        self.assertIn('bù néng', pin['Jhn.1.5'])
        if self.P:
            for r, v in self.P['verses']['zh'].items():
                if r in pin:
                    self.assertEqual(len(v['say']), len(v['text']), r)
                    self.assertEqual(' '.join(x for x in v['say'] if x), pin[r])

    def test_saved_progress_stands(self):
        """The hand-cut lessons keep their ids and come first; the verses behind them have ids of their own."""
        for code in ('es', 'zh'):
            c = self.D['courses'][code]
            self.assertEqual([r['id'] for r in c['reading']], ['%s-r%d' % (code, n) for n in range(1, 9)])
            self.assertFalse(any('mx-' in w['id'] for w in c['words']))
        self.assertIn('CUR.verses = own0.verses.concat(MORE.verses); CUR.reading = own0.reading.concat(MORE.reading);', APP)
        self.assertIn("var FIRST = DATA.reading.length ? DATA.reading[0].id", APP)
        self.assertIn('if (!tv || !fv || have[ref]) return;', APP)  # John 3:16-17 are not taught twice
        self.assertIn("T('moreVerses') + '</h3>'", APP)  # no mark of its own: a draft course has one Draft tag, in the course picker (2026-12-10)


class TestPairsApp(unittest.TestCase):
    def test_the_pair_is_in_the_address_and_the_saved_choices(self):
        self.assertIn("sp.get('from'), t = sp && sp.get('to')", APP)
        self.assertIn("localStorage.setItem('ows-learn', JSON.stringify(s))", APP)
        self.assertIn('history.replaceState', APP)
        self.assertIn("if (PAIRS) { P.setup.to = pick.to; pairQuery(pick.from, pick.to); }", APP)  # before the reload

    def test_ids_carry_the_pair(self):
        self.assertIn("var key = 'mx-' + f + '-' + t", APP)
        self.assertIn("id: 'read-' + key + '-' + ref", APP)

    def test_both_bibles_are_credited_on_every_screen(self):
        m = re.search(r"if \(MX\) return '<p class=\"lr-credit[^\n]*\n[^\n]*", APP)
        self.assertTrue(m)
        self.assertIn('CUR.help.credit', m.group(0))
        self.assertIn('credited(B(CUR.help.credit), CUR.help', m.group(0))
        self.assertIn('one(CUR.help, false)', APP)  # the help Bible's full credit on the credit screen

    def test_no_draft_label_and_one_line_for_more(self):
        body = APP[APP.index('function mixCourse'):APP.index('function courseOf')]
        self.assertNotIn('stateLabel', body)
        self.assertIn("mixMore: ['More units are coming for this pair.'", APP)


if __name__ == '__main__':
    unittest.main()
