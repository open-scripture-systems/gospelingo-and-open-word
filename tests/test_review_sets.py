"""The review sets of the verifier page (mts/review_sets.py): screen text and the home-dialect drafts."""
import json, os, re, sys, tempfile, shutil, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'mts'))
import review_sets  # noqa: E402


class TestReviewSets(unittest.TestCase):
    def test_screen_text_is_every_pair_and_a_draft(self):
        items = review_sets.ui_items()
        self.assertGreater(len(items), 200)
        self.assertEqual(len({i['id'] for i in items}), len(items))
        self.assertTrue(all(i['state'] == 'draft' and i['set'] == 'ui' and i['text'] and i['meaning'] for i in items))
        by = {i['id']: i for i in items}
        self.assertEqual(by['ui:index:q1']['text'], '何を学びますか？')
        self.assertEqual(by['ui:index:q1']['where']['ja'], '画面のことば：はじめの設定')

    def test_checks_follow_the_profile_and_the_key_terms(self):
        terms = [{'english': 'God', 'rendering': '神', 'match': '神'}]
        line = lambda en, ja: review_sets.ui_checks({'en': en, 'ja': ja}, terms)
        self.assertEqual(line('Read it.', '読んでください。'), [])
        self.assertTrue(line('Read it every day.', '毎日これを必ず読むのだ。'))  # not です・ます
        self.assertTrue(line('God loves you.', 'あなたは愛されています。'))  # the key term is missing
        self.assertTrue(line('Save', 'Save'))
        self.assertTrue(line('Back', '戻る' + chr(0x2014)))

    def test_dialect_sets_read_the_hand_over_and_refuse_a_withheld_run(self):
        self.assertEqual(set(review_sets.RUNS), {'nagoya', 'mikawa', 'osaka', 'mikawaeast', 'nagoyamarkbook', 'nagoyamarkhome'})
        self.assertTrue(all(re.fullmatch('[a-z]+', k) for k in review_sets.RUNS))  # the verifier page reads ?set=([a-z]+)
        self.assertEqual(review_sets.RUNS['osaka'][0], 'Jhn.3.14-21.ja-osaka.modern')  # register modern mixed, its gate open
        shown = review_sets.sets()[1]
        for name in review_sets.RUNS:
            self.assertEqual(name in shown, not review_sets.withheld(name), name)  # a withheld run is left out of the page
            if review_sets.withheld(name):
                with self.assertRaises(AssertionError):
                    review_sets.dialect_items(name)
                continue
            items, info = review_sets.dialect_items(name)
            verses = [i for i in items if i['kind'] == 'dialect']
            self.assertEqual(len(verses), 7 if review_sets.RUNS[name][0].startswith('Mrk.1.9-15') else 8)
            self.assertTrue(all(i['meaning'] and i['state'] == 'draft' for i in verses))
            self.assertEqual(info['label'], review_sets.DIALECT_LABEL)
        tmp = tempfile.mkdtemp()
        try:
            run = review_sets.RUNS['nagoya'][0]
            os.makedirs(os.path.join(tmp, run))
            with open(os.path.join(review_sets.HERE, 'pilot', 'runs', run, 'HANDOVER.json'), encoding='utf8') as f:
                d = json.load(f)
            d['withheld'], d['withheld_because'] = True, 'test'
            with open(os.path.join(tmp, run, 'HANDOVER.json'), 'w', encoding='utf8') as f:
                json.dump(d, f)
            with self.assertRaises(AssertionError):
                review_sets.dialect_items('nagoya', runs=tmp)
        finally:
            shutil.rmtree(tmp)

    def test_every_shown_question_has_answers_to_pick(self):
        """Each question of a shown dialect set offers the answers it names (QUESTION-OPTIONS.json), written against its
        current text: a question that changed, or a new one, fails here until its options are written."""
        dash = re.compile('[%s]' % ''.join(review_sets.DASHES))
        for name in review_sets.RUNS:
            if review_sets.withheld(name):
                continue
            items, _ = review_sets.dialect_items(name)
            qs = [i for i in items if i['kind'] == 'question']
            self.assertTrue(qs, name)
            for q in qs:
                self.assertGreaterEqual(len(q['options']), 2, q['id'])
                self.assertEqual(len(set(q['options'])), len(q['options']), q['id'])
                self.assertFalse(any(dash.search(o) for o in q['options']), q['id'])
                self.assertFalse(any(o in ('わからない', 'その他') for o in q['options']), q['id'])  # the page adds those two
        verses = [i for i in review_sets.dialect_items('osaka')[0] if i['kind'] == 'dialect']
        self.assertTrue(all('options' not in i for i in verses))



class TestLanguageFiles(unittest.TestCase):
    """The screen text in Spanish, Chinese and French: frontends/learn/ui-<code>.json against the English of the tables."""

    def test_every_file_has_every_line_with_its_marks(self):
        want, lines = review_sets.english(), review_sets.data_lines()
        self.assertGreater(len(want), 380)
        self.assertGreater(len(lines), 100)
        for code in review_sets.LANGS:
            d = review_sets.load_ui(code)
            self.assertEqual((d['code'], d['name']), (code, review_sets.OWN[code]))
            self.assertEqual(list(d['ui']), [k for k, _, _ in want], code)  # every name the English tables have, and no other
            self.assertEqual(list(d['data']), lines, code)
            for k, en, part in want:
                got = d['ui'][k]
                self.assertEqual(got[0], en, (code, k))  # the English beside a translation is the English of the tables now
                self.assertEqual(got[2], part, (code, k))
                self.assertTrue(got[1].strip(), (code, k))  # no empty value
                self.assertEqual(sorted(review_sets.MARKS.findall(got[1])), sorted(review_sets.MARKS.findall(en)), (code, k))  # {N}, %s, __NAME__ and the tags are kept
            for en in lines:
                self.assertTrue(d['data'][en].strip(), (code, en))
            self.assertEqual(review_sets.ui_problems(code), [], code)

    def test_the_script_choices_of_a_course_have_every_language(self):
        """A pair of languages lets the learner choose the script of the Bible text (simplified or traditional Chinese):
        the name and the note of each choice are screen text, so no English is left on that screen."""
        with open(os.path.join(ROOT, 'frontends', 'learn', 'chinese-unit1.json'), encoding='utf-8') as f:
            scripts = json.load(f)['scripts']
        want = [s[k]['en'] for s in scripts if s['id'] != 'roman' for k in ('name', 'note')]
        self.assertIn('Traditional characters', want)
        for code in review_sets.LANGS:
            data = review_sets.load_ui(code)['data']
            for en in want:
                self.assertNotEqual(data.get(en, en), en, (code, en))

    def test_the_one_status_label_and_no_other_word_for_it(self):
        for code in review_sets.LANGS:
            d = review_sets.load_ui(code)
            self.assertEqual(d['ui']['common:draft'][1], review_sets.DRAFT[code])
            self.assertEqual(d['ui']['index:draftWord'][1], review_sets.DRAFT[code].lower())
            text = ' '.join([u[1] for u in d['ui'].values()] + list(d['data'].values())).lower()
            for word in ('machine', 'máquina', 'automática por', 'traducción automática', 'traduction automatique', 'inteligencia artificial', 'intelligence artificielle', ' ia ', ' ai ',
                         '机器', '机翻', '人工智能', '未经核实', '未核对', 'sin verificar', 'no verificad', 'non vérifié', 'unverified', 'not checked'):
                self.assertNotIn(word, text, (code, word))
            self.assertFalse([c for c in text if c in review_sets.DASHES], code)
        self.assertEqual(review_sets.DRAFT, {'es': 'Borrador', 'zh': '草稿', 'fr': 'Brouillon'})

    def test_a_missing_or_changed_line_is_named_and_sync_keeps_the_translations(self):
        tmp = tempfile.mkdtemp()
        try:
            for name in review_sets.UI_FILES + ('ui-es.json',) + tuple(n for n in os.listdir(review_sets.LEARN) if re.search(r'-unit\d[\w-]*\.json$', n)):
                shutil.copy(os.path.join(review_sets.LEARN, name), tmp)
            self.assertEqual(review_sets.ui_problems('es', tmp), [])
            path = os.path.join(tmp, 'ui-es.json')
            d = review_sets.load_ui('es', tmp)
            kept = d['ui']['index:cont'][1]
            del d['ui']['index:q0']
            d['ui']['index:say'][1] = 'Sin la marca'
            d['ui']['index:home'][0] = 'Home page'
            d['data']['English'] = ''
            with open(path, 'w', encoding='utf8') as f:
                json.dump(d, f, ensure_ascii=False)
            found = review_sets.ui_problems('es', tmp)
            self.assertIn('index:q0: missing', found)
            self.assertIn('index:say: does not keep {N}', found)
            self.assertTrue(any(x.startswith('index:home: the English or the part changed') for x in found))
            self.assertIn('data, no translation: English', found)
            review_sets.sync('es', {'ui': {'index:q0': 'Yo hablo', 'index:say': '¿Cómo se dice esto en {N}?'}, 'data': {'English': 'inglés'}}, tmp)
            self.assertEqual(review_sets.ui_problems('es', tmp), [])
            after = review_sets.load_ui('es', tmp)
            self.assertEqual(after['ui']['index:cont'][1], kept)
            self.assertEqual(after['ui']['index:home'][0], 'Home')
        finally:
            shutil.rmtree(tmp)

    def test_the_review_sets_of_a_language_build(self):
        about = review_sets.sets()[1]
        for code in review_sets.LANGS:
            self.assertEqual(about['ui-' + code], {'kind': 'ui', 'lang': code, 'own': review_sets.OWN[code]})
            items = review_sets.lang_items(code)
            self.assertEqual(len(items), len(review_sets.english()) + len(review_sets.data_lines()))
            self.assertEqual(len({i['id'] for i in items}), len(items))
            self.assertTrue(all(i['state'] == 'draft' and i['tl'] == code and i['set'] == 'ui-' + code and i['text'] and i['meaning'] for i in items))
        by = {i['id']: i for i in review_sets.lang_items('es')}
        self.assertEqual(by['ui-es:common:draft']['text'], 'Borrador')
        self.assertEqual(by['ui-es:index:q0']['where']['en'], 'Screen text, first setup')
        self.assertEqual(review_sets.short('English'), '1kerlu7')  # the same sum as the page makes (check.html, short)
        with open(os.path.join(review_sets.LEARN, 'check.html'), encoding='utf8') as f:
            page = f.read()
        for needle in ("fetch('../../i18n/' + SL.lang + '.json')", "C.strings('../', SL.lang)", "/[?&]set=([a-z-]+)/", "h = ((h << 5) + h + text.charCodeAt(i)) >>> 0"):
            self.assertIn(needle, page, needle)

    def test_a_site_set_is_offered_only_when_the_site_has_that_language(self):
        tmp = tempfile.mkdtemp()
        try:
            self.assertNotIn('site-es', review_sets.lang_sets(i18n=tmp))
            with open(os.path.join(tmp, 'es.json'), 'w', encoding='utf8') as f:
                json.dump({'text': {'Close': 'Cerrar', 'Empty': ''}, 'blocks': {'We work beside groups.': 'Trabajamos junto a <1>grupos</1>.'}, 'books': {'Genesis': 'Génesis'}}, f, ensure_ascii=False)
            about = review_sets.lang_sets(i18n=tmp)
            self.assertEqual(about['site-es'], {'kind': 'site', 'lang': 'es', 'own': 'Español'})
            self.assertNotIn('site-zh', about)
            items = review_sets.site_items('es', tmp)
            self.assertEqual([(i['text'], i['meaning'], i['where']['en']) for i in items],
                             [('Cerrar', 'Close', 'Website text'), ('Trabajamos junto a <1>grupos</1>.', 'We work beside groups.', 'Website paragraphs')])
            self.assertTrue(all(i['state'] == 'draft' and i['tl'] == 'es' for i in items))
        finally:
            shutil.rmtree(tmp)
        for code in review_sets.LANGS:  # in the repo itself: a set for each strings file the site has, and none without one
            self.assertEqual('site-' + code in review_sets.sets()[1], os.path.exists(os.path.join(review_sets.I18N, code + '.json')))

if __name__ == '__main__':
    unittest.main()
