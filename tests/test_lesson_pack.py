"""The lesson format (lessons/README.md): the checker's messages, the template, and the player filled with a pack that is not
Japanese. The made-up packs here use plain words and repeated letters, no real language."""
import copy, json, os, re, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import check_lessons, lesson_pack

PLAYER = os.path.join(ROOT, 'frontends', 'gospel-japanese', 'index.html')


def both(s):
    return {'en': s, 'ja': s + ' ja'}


def sample():
    """A small complete pack with nothing to fix."""
    return {
        'id': 'gospel-sample', 'title': both('Sample title'), 'description': both('Sample description.'),
        'language': {'code': 'tlh', 'name': both('Sample'), 'listener': both('a Sample listener'), 'direction': 'ltr',
                     'pronunciation': both('sound line'), 'speech': ''},
        'licence': 'MIT', 'review': {'status': 'draft', 'note': both('Draft note.')},
        'bible': {'version': 'Sample Version', 'licence': 'CC BY-SA 4.0', 'source': 'https://example.org/', 'credit': both('Sample credit')},
        'verses': [{'ref': 'Jhn.3.16', 'reference': both('John 3:16'), 'text': 'aaa bbb',
                    'pieces': [{'text': 'aaa', 'pronunciation': 'a', 'meaning': 'first'}, {'text': 'bbb', 'pronunciation': 'b', 'meaning': 'second'}],
                    'checked_by': ''}],
        'lessons': [{'id': 'one', 'title': both('Lesson title'), 'goal': both('Goal.'), 'note': both('Note.'), 'verses': ['Jhn.3.16'],
                     'phrases': [{'id': 'p-one', 'text': 'ccc ddd', 'pronunciation': 'c d', 'meaning': 'third', 'parts': [['ccc', 'c'], ['ddd', 'd']], 'checked_by': ''},
                                 {'id': 'p-two', 'text': 'eee', 'pronunciation': 'e', 'meaning': 'fourth', 'checked_by': 'speaker 1'}]}]}


class TestChecker(unittest.TestCase):
    def fixes(self, change):
        p = sample()
        change(p)
        return check_lessons.check(p)[0]

    def one(self, change, *words):
        """The change gives exactly one thing to fix, and the message has these words."""
        f = self.fixes(change)
        self.assertEqual(len(f), 1, f)
        for w in words:
            self.assertIn(w, f[0])

    def test_good_pack(self):
        self.assertEqual(check_lessons.check(sample()), ([], []))

    def test_packs_in_the_repository(self):
        self.assertEqual(check_lessons.check_file(lesson_pack.JAPANESE), ([], []))
        self.assertEqual(check_lessons.check_file(check_lessons.TEMPLATE)[0], [])
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'check_lessons.py')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(ROOT, 'Makefile'), encoding='utf8') as f:
            self.assertIn('check_lessons.py', f.read())

    def test_a_reference_that_cannot_exist_is_reported(self):
        for ref, say in (('Zzz.3.16', 'three-letter code'), ('Joh.3.16', 'Did you mean "Jhn"'), ('jhn.3.16', 'Did you mean "Jhn"'),
                         ('Jhn.0.16', 'no chapter 0'), ('Jhn.3.0', 'no verse 0'), ('Jhn.3.18-16', 'smaller number first')):
            with self.subTest(ref):
                def change(p):
                    p['verses'][0]['ref'] = ref
                    p['lessons'][0]['verses'] = [ref]
                self.one(change, ref, say)

    def test_required(self):
        for k in ('id', 'title', 'description', 'language', 'licence', 'review', 'lessons'):
            self.assertTrue(self.fixes(lambda p: p.pop(k)), k)
        for k in ('code', 'name', 'listener', 'direction', 'pronunciation', 'speech'):
            self.one(lambda p: p['language'].pop(k), 'Language')
        for k in ('id', 'title', 'goal', 'note', 'phrases'):
            self.one(lambda p: p['lessons'][0].pop(k), 'Lesson 1')

    def test_every_phrase_has_a_meaning(self):
        self.one(lambda p: p['lessons'][0]['phrases'][0].update(meaning=' '), 'Lesson 1, phrase 1 ("p-one")', 'the meaning is missing')
        self.one(lambda p: p['lessons'][0]['phrases'][0].pop('meaning'), 'the meaning is missing')
        self.one(lambda p: p['lessons'][0]['phrases'][1].update(text=''), 'the phrase in your language is missing')
        self.one(lambda p: p['lessons'][0]['phrases'][1].pop('pronunciation'), 'the pronunciation is missing')

    def test_scripture_has_reference_version_and_licence(self):
        for k in ('version', 'licence', 'source'):
            self.one(lambda p: p['bible'].pop(k), 'Bible', '"%s" is missing' % k)
        self.one(lambda p: p.pop('bible'), 'version and its licence')
        self.one(lambda p: p['verses'][0].pop('reference'), 'Verse 1 (Jhn.3.16)', 'the reference')
        self.one(lambda p: p['bible'].update(licence='All rights reserved'), 'free to copy')
        self.one(lambda p: p['verses'][0].update(text='aaa bbc'), 'the pieces put together')
        self.one(lambda p: p['lessons'][0]['verses'].append('Jhn.3.17'), 'not in the "verses" list')

    def test_review_status(self):
        self.one(lambda p: p['review'].pop('status'), '"draft", "in review" or "checked"')
        self.one(lambda p: p['review'].update(status='done'), '"draft", "in review" or "checked"')
        self.one(lambda p: p['review'].pop('note'), 'not been checked yet')
        self.one(lambda p: p['review'].update(status='checked'), '2 phrase(s) or verse(s) have nobody')

        def all_checked(p):
            p['review']['status'] = 'checked'
            for x in p['verses'] + p['lessons'][0]['phrases']:
                x['checked_by'] = 'speaker 2'
        self.assertEqual(self.fixes(all_checked), [])

    def test_ids(self):
        ph = lambda p: p['lessons'][0]['phrases']
        self.one(lambda p: ph(p)[1].update(id='p-one'), 'Lesson 1, phrase 1 ("p-one") already has this id')
        self.one(lambda p: ph(p)[1].update(id=''), 'phrase 2', '"id" must be a short name')
        self.one(lambda p: p['verses'].append(copy.deepcopy(p['verses'][0])), 'in the list twice')

        def second(p):
            p['lessons'].append(dict(copy.deepcopy(p['lessons'][0]), phrases=[dict(ph(p)[0], id='p-three')]))
        self.one(second, 'another lesson already has the id "one"')

    def test_language_code_and_direction(self):
        for bad in ('', 'jp', 'JA', 'japanese', 'ja_JP', 7):
            self.one(lambda p: p['language'].update(code=bad), 'international code')
        self.one(lambda p: p['language'].update(code='qaa'), 'from the template')
        for good in ('ja', 'tlh', 'sr-Latn', 'pt-BR', 'zh-Hant-TW', 'ja-x-dialect'):
            self.assertEqual(self.fixes(lambda p: p['language'].update(code=good)), [], good)
        self.one(lambda p: p['language'].update(direction='left'), '"ltr"', '"rtl"')
        self.one(lambda p: p['language'].update(direction='rtl'), 'the other way', 'Change it to "ltr"')

    def test_no_names(self):
        f = self.fixes(lambda p: p['lessons'][0]['phrases'][0].update(checked_by='Pat Example'))
        self.assertEqual(len(f), 1)
        self.assertIn('Never write a person', f[0])
        self.assertNotIn('Pat', f[0])  # the message does not repeat the name
        self.one(lambda p: p['review']['note'].update(en='Write to a@example.org'), 'email address')

    def test_template_text_left_over(self):
        self.one(lambda p: p['lessons'][0]['title'].update(en='[[title of the lesson]]'), 'still the text of the template')

    def test_typing_mistakes(self):
        self.one(lambda p: p['lessons'][0]['phrases'][0].update(meanning='x'), 'Did you mean "meaning"?')
        self.one(lambda p: p.update(verse_cards='x.json'), 'only for programmers')
        for raw, words in (('{"id": "a"\n "title": 1}', ('line 2', 'comma')), ('{“id”: "a"}', ('curly quotation marks',)),
                           ('{"id": "a", "id": "b"}', ('"id" is written twice',)), ('[]', ('must start with {',))):
            with tempfile.TemporaryDirectory() as d:
                f = os.path.join(d, 'pack.json')
                with open(f, 'w', encoding='utf8') as h:
                    h.write(raw)
                fix, _ = check_lessons.check_file(f)
            self.assertEqual(len(fix), 1)
            for w in words:
                self.assertIn(w, fix[0])
        self.assertIn('cannot be opened', check_lessons.check_file('/no/such/pack.json')[0][0])

    def test_missing_japanese_can_wait(self):
        p = sample()
        p['title']['ja'] = ''
        fix, later = check_lessons.check(p)
        self.assertEqual(fix, [])
        self.assertIn('no Japanese yet', later[0])

    def test_wrong_kind_of_value_never_crashes(self):
        """Whatever is put in any one place, the checker answers with a message, not with a Python error."""
        def places(v, at=()):
            yield at
            for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()):
                yield from places(x, at + (k,))
        for at in list(places(sample())):
            for bad in (None, 5, 'x', [], {}, [[]], [{}]):
                p = sample()
                if at:
                    v = p
                    for k in at[:-1]:
                        v = v[k]
                    v[at[-1]] = bad
                else:
                    p = bad
                with self.subTest(at=at, bad=bad):
                    check_lessons.check(p)


class TestPlayer(unittest.TestCase):
    def page(self, change=lambda p: None, **kw):
        p = sample()
        change(p)
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'pack.json')
            with open(f, 'w', encoding='utf8') as h:
                json.dump(p, h)
            with open(PLAYER, encoding='utf8') as h:
                return lesson_pack.fill(h.read(), f, **kw)

    def test_nothing_japanese_in_the_player(self):
        with open(PLAYER, encoding='utf8') as f:
            s = f.read()
        for w in ('Japanese', 'romaji(', 'Romaji', '日本', 'ローマ字', '口語訳', 'Kougo', 'ja-JP', 'wanakana', 'こんにちは'):
            self.assertNotIn(w, s)

    def test_the_player_has_its_screens_in_the_languages_that_are_files(self):
        s = self.page()
        ui = json.loads(re.search(r'var UI = (\{.*?\}), CODES = ', s, re.S).group(1))
        self.assertEqual(sorted(ui), sorted(lesson_pack.SCREENS))
        with open(PLAYER, encoding='utf8') as f:
            src = f.read()
        pairs = set(re.findall(r"(\w+): \['", re.search(r'var S = \{(.*?)\n  \};', src, re.S).group(1)))
        fixed = set(re.findall(r'data-ui="gj:(html\.\w+)"', src))
        self.assertGreater(len(pairs), 30)
        for code, d in ui.items():
            self.assertEqual({k[3:] for k in d['ui']}, pairs | fixed, code)  # every pair and every fixed line of the player
            self.assertTrue(all(v.strip() or k in ('gj:sep',) for k, v in d['ui'].items()), code)
            self.assertFalse(re.findall(r'__[A-Z_]+__', json.dumps(d)), code)  # the names of the pack are put in
            self.assertTrue(d['N'] and d['listener'])
        self.assertEqual(ui['es']['ui']['gj:lessonN'], 'Lección {n}')
        self.assertIn('Sample credit', ui['fr']['ui']['gj:html.bible'])

    def test_another_pack(self):
        s = self.page()
        for w in ('<title>Sample title</title>', 'Sample description.', 'Draft note.', 'Show sound line', 'Bible text: Sample credit;', '"code":"tlh"', '"version":"Sample Version"', '--gj-font: var(--body)'):
            self.assertIn(w, s)
        for w in ('Japanese', '日本', '口語訳', 'wanakana', 'checked_by', '<!--if', 'voice your device'):  # no voice in this pack, so no sentence about one
            self.assertNotIn(w, s)
        data = json.loads(re.search(r'<script id="gj-lessons" type="application/json">(.*?)</script>', s, re.S).group(1))
        self.assertEqual(data['verses'][0]['words'], [])

    def test_parts_a_pack_can_leave_out(self):
        def bare(p):
            del p['bible'], p['verses'], p['lessons'][0]['verses'][:]
            p['language']['pronunciation'] = ''
            p['review'] = {'status': 'checked'}
            for x in p['lessons'][0]['phrases']:
                x['checked_by'] = 'speaker 1'
                del x['pronunciation']
            p['lessons'][0]['phrases'][0]['parts'] = [['ccc', ''], ['ddd', '']]
        p = sample()
        bare(p)
        self.assertEqual(check_lessons.check(p), ([], []))
        s = self.page(bare)
        for w in ('ows-draft"', 'id="gj-romaji"', 'Bible text:'):
            self.assertNotIn(w, s)

    def test_verses_left_out(self):
        s = self.page(verses=False)
        self.assertNotIn('aaa bbb', s)
        self.assertIn('ccc ddd', s)


if __name__ == '__main__':
    unittest.main()
