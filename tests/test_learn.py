"""The learning app (frontends/learn, built to /learn/ and /learn/check/): its data is built only from what the repo already
holds, every item says who has checked it, no person's name leaves the build, and every string is in both languages."""
import json, os, re, shutil, subprocess, sys, unittest
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import learn_pack, lesson_pack, site_parts, urdu_letters  # noqa: E402

# These tests say themselves when Urdu is in the data (urdu=True); the switch of the build (OWS_URDU) does not reach them.
learn_pack.SHOW_URDU = False

LEARN = os.path.join(ROOT, 'frontends', 'learn')
PACK = lesson_pack.load(lesson_pack.JAPANESE)
CARDS = {c['ref']: c for c in lesson_pack.load(learn_pack.CARDS)['cards']}
JCARDS = lesson_pack.load(learn_pack.JPNM_CARDS)
JPNM_BUILT = os.path.exists(os.path.join(learn_pack.WS_DATA, 't', 'jpnm', 'Jhn', '3.json'))
DATA = learn_pack.build()                # as published: the Freedom Bible (the Kougo-yaku is off, learn_pack.SHOW_KOUGO)
KDATA = learn_pack.build(kougo=True)     # the switch on: the Kougo-yaku at the top as before, the Freedom Bible under 'jpnm'


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf8') as f:
        return f.read()


APP, CHECK, COMMON = read('frontends', 'learn', 'index.html'), read('frontends', 'learn', 'check.html'), read('frontends', 'learn', 'common.js')
JAPANESE = re.compile('[぀-ヿ㐀-鿿]')
STATES = ('draft', 'review', 'checked')


def marks():
    """Every mark written in a checked_by field, in the cards and in the pack. These are the names that must not leave."""
    out = {c.get('checked_by') for c in CARDS.values()} | {p.get('checked_by') for L in PACK['lessons'] for p in L['phrases']}
    return {m for m in out if m and m.strip()}


def s_tables(page):
    """The two-language table of a page script (var S = { ... };): every ['English', '日本語'] pair in it."""
    table = page[page.index('  var S = {'):]
    table = table[:table.index('\n  };')]
    return re.findall(r"\[\s*('(?:[^'\\]|\\.)*')\s*,\s*('(?:[^'\\]|\\.)*')\s*\]", table)


class TestData(unittest.TestCase):
    def test_the_data_builds_from_the_pack_and_the_cards(self):
        self.assertEqual([r['ref'] for r in DATA['reading']][:4], ['Gen.1.1', 'Rom.6.23', 'Jhn.3.16', 'Mat.6.9'])  # unit 1: the Gospel in four verses, in this order
        if DATA['reading'][4:]:  # unit 2, the Lord's Prayer, when the Freedom Bible is built (its cards are Freedom Bible only)
            self.assertEqual([(r['ref'], r['unit']) for r in DATA['reading'][4:]], [('Mat.6.%d' % n, 2) for n in (10, 11, 12, 13)] + [('Jhn.1.%d' % n, 3) for n in range(1, 6)] + [('Psa.23.%d' % n, 4) for n in range(1, 5)] + [('Mat.28.%d' % n, 5) for n in range(18, 21)])
        self.assertEqual([L['id'] for L in DATA['speaking']], [L['id'] for L in PACK['lessons']])
        for L, src in zip(DATA['speaking'], PACK['lessons']):  # the pack's content, unchanged
            self.assertEqual([(p['id'], p['text'], p['reading'], p['pronunciation'], p['meaning'], p['parts']) for p in L['phrases']],
                             [(p['id'], p['text'], p['reading'], p['pronunciation'], p['meaning'], p['parts']) for p in src['phrases']])
        self.assertEqual((DATA['name'], DATA['name_ja']), (learn_pack.NAME, learn_pack.NAME_JA))

    def test_the_four_verses_are_the_card_text_exactly(self):
        self.assertEqual(len(KDATA['verses']), 4)
        for v in KDATA['verses']:
            c = CARDS[v['ref']]
            self.assertEqual(v['text'], ''.join(p['ja'] for p in c['pieces']), v['ref'])
            self.assertEqual([(p['text'], p['reading'], p['meaning']) for p in v['pieces']], [(p['ja'], p['yomi'], p['en']) for p in c['pieces']], v['ref'])
            self.assertEqual([(w['text'], w['reading'], w['meaning']) for w in v['words']], [(w['ja'], w['yomi'], w['en']) for w in c['words']], v['ref'])
            self.assertEqual(v.get('hear'), c.get('hear'), v['ref'])

    def test_the_verse_text_is_the_kougo_text_of_the_data(self):
        """The page says the wording of the Bible verses is unchanged. Two things stand behind that sentence. The test
        above proves only that the pieces of a card join into the card's whole verse. This one compares that verse with the
        Kougo-yaku text in the built workspace data, which comes from the open digitization in data/raw/jpn-kougo
        (seven1m/open-bibles, SOURCES.md). It does not compare with the printed edition; nothing in the repo can."""
        data = os.path.join(ROOT, 'frontends', 'workspace', 'data', 't', 'kougo')
        if not os.path.isdir(data):
            self.skipTest('no built workspace data (frontends/workspace/data is not in git): run scripts/build_workspace.py')
        for v in KDATA['verses']:
            book, ch, n = v['ref'].split('.')
            segs = json.loads(read('frontends', 'workspace', 'data', 't', 'kougo', book, ch + '.json'))['v'][n]
            self.assertEqual(v['text'], ''.join(s[0] for s in segs), v['ref'])

    def test_no_page_says_the_verses_are_checked(self):
        # the About note names the Freedom Bible, says its wording is unchanged, that the computer's word helps were reviewed by the
        # maintainer, and that correction is always welcome (Kentaro, 2026-12-09: draft labels off where he checked)
        self.assertIn('The Bible verses are from the Freedom Bible (フリーダム・バイブル, from eBible.org, public domain), with the wording unchanged.', APP)
        self.assertIn('聖句はフリーダム・バイブル（eBible.org、パブリックドメイン）で、言葉は変えていません。', APP)
        for gone in ("made with a computer", 'reviewed by the maintainer', 'machine draft'):  # no made-by-AI notes (Kentaro, 2026-12-10)
            self.assertNotIn(gone, APP)
        self.assertNotIn('聖句は口語訳（1954/1955年）で、言葉は変えていません', APP)  # the About note no longer says the verses are from the Kougo-yaku
        for src in (APP, CHECK, json.dumps(DATA, ensure_ascii=False), json.dumps(JCARDS, ensure_ascii=False), read('scripts', 'learn_pack.py').split('def state(')[0].split('BIBLES = [')[1]):
            for claim in ('are checked by a person', 'checked piece by piece', '人が確認済みです', '人が確かめた'):
                self.assertNotIn(claim, src)

    def test_no_bible_text_is_typed_into_the_app(self):
        for name, src in (('index.html', APP), ('check.html', CHECK), ('common.js', COMMON), ('learn_pack.py', read('scripts', 'learn_pack.py'))):
            for c in list(CARDS.values()) + JCARDS['cards']:
                self.assertNotIn(''.join(p['ja'] for p in c['pieces'])[:12], src, (name, c['ref']))
        # only the Freedom Bible can be picked (when its text is built); the Kougo-yaku is off and says why
        self.assertEqual({b['id'] for b in DATA['bibles'] if b['ready']}, {'jpnm'} if JPNM_BUILT else set())
        self.assertEqual({b['id'] for b in KDATA['bibles'] if b['ready']}, {'jpnm', 'kougo'} if JPNM_BUILT else {'kougo'})

    def test_every_lesson_and_item_has_a_state(self):
        for group in (DATA['reading'], DATA['speaking'], DATA['conversations'], DATA['verses'], DATA['items']):
            for x in group:
                self.assertIn(x['state'], STATES, x['id'])
        for v in DATA['verses']:
            for x in v['pieces'] + v['words']:
                self.assertIn(x['state'], STATES, x['id'])
            self.assertEqual(v['state'], 'draft')  # a name in the card's checked_by is not a mark: nothing says what was checked
            self.assertTrue(all(x['state'] == 'draft' for x in v['pieces'] + v['words']), v['ref'])
        self.assertTrue(all(r['state'] == 'draft' for r in DATA['reading']))
        self.assertEqual(sum(1 for i in DATA['items'] if i['state'] == 'checked'), 0)  # nothing in the app is checked today
        self.assertEqual(learn_pack.state('Pat Example'), 'draft')  # whatever a card's checked_by holds, a name changes nothing
        for L, src in zip(DATA['speaking'], PACK['lessons']):
            for p, q in zip(L['phrases'], src['phrases']):
                self.assertEqual(p['state'], learn_pack.state(q['checked_by']), p['id'])
                if not q['checked_by'].strip():
                    self.assertEqual(p['state'], 'draft', p['id'])  # an empty checked_by is a draft
        ids = [i['id'] for i in DATA['items']]
        self.assertEqual(len(ids), len(set(ids)))
        n = sum(len(L['phrases']) for L in PACK['lessons']) + sum(1 + len(v['pieces']) + len(v['words']) for v in DATA['verses']) + len(DATA['conversations'])
        self.assertEqual(len(ids), n)  # the verifier page lists everything

    def test_no_name_leaves_checked_by(self):
        for name in ('Pat Example', 'Pat', 'pat example 1', 'checked', 'yes', 'Speaker One') + tuple(marks()):
            self.assertEqual(learn_pack.state(name), 'draft', 'a personal name or free text is never a mark')
        for role in ('speaker 1', 'reader 12', 'reviewer 3', 'leader 2'):
            self.assertEqual(learn_pack.state(role), 'checked', role)  # a role with a number, as lessons/README.md says
        self.assertEqual(learn_pack.state(''), 'draft')
        self.assertEqual(learn_pack.state('', 'in review'), 'review')
        blob = json.dumps(DATA, ensure_ascii=False)
        self.assertNotIn('checked_by', blob)
        built = learn_pack.fill(APP) + learn_pack.fill(CHECK, 'check')
        for m in marks():
            for part in [m] + m.split():
                self.assertNotIn(part, blob)
                self.assertNotIn(part, built)

    def test_conversations_use_only_phrases_of_the_pack(self):
        ids = {p['id']: L['id'] for L in PACK['lessons'] for p in L['phrases']}
        self.assertTrue(DATA['conversations'])
        for c in DATA['conversations']:
            self.assertEqual(len(c['turns']) % 2, 0, c['id'])
            for k, (who, pid) in enumerate(c['turns']):
                self.assertEqual(who, 'friend' if k % 2 == 0 else 'you', c['id'])  # the friend speaks, the learner replies
                self.assertEqual(ids.get(pid), c['lesson'], (c['id'], pid))
            self.assertTrue(c['title']['en'] and c['title']['ja'])
        src = read('scripts', 'learn_pack.py')
        block = src[src.index('CONVERSATIONS = ['):src.index('# Open-licence Japanese Bibles')]
        self.assertFalse(JAPANESE.search(re.sub(r"'title': \{[^}]*\}", '', block)))  # no Japanese line is written there, only ids

    def test_furigana_reads_as_the_card_says(self):
        self.assertEqual(learn_pack.ruby('愛して下さった。', 'あいしてくださった'), [['愛', 'あい'], ['して', ''], ['下', 'くだ'], ['さった。', '']])
        self.assertIsNone(learn_pack.ruby('こんにちは。', 'こんにちは。'))
        self.assertIsNone(learn_pack.ruby('神', ''))
        for v in DATA['verses']:
            for x in v['pieces'] + v['words']:
                if x['ruby']:
                    self.assertEqual(''.join(b for b, _ in x['ruby']), x['text'])
                    strip = lambda s: ''.join(c for c in learn_pack.hira(s) if c not in learn_pack.PUNCT)
                    self.assertEqual(strip(''.join(r or b for b, r in x['ruby'])), strip(x['reading']), x['text'])

    def test_measures_are_two_lists_and_a_missing_number_is_none(self):
        m = DATA['measures']
        self.assertEqual(set(m) - {'shown', 'text', 'run_date'}, {'natural', 'preserves'})  # two measures, never one score
        for row in m['natural'] + m['preserves']:
            self.assertTrue(row['name']['en'] and row['name']['ja'])
            self.assertTrue(row['value'] is None or (row['value']['en'] and row['value']['ja']))
        bench = json.loads(read('bench', 'text', 'results', 'kougo.json'))
        if bench['dimensions']['faithfulness']['alignment_coverage']['share'] is None:
            self.assertIsNone(m['preserves'][0]['value'])  # shown as "not measured"
        self.assertIs(m['shown'], learn_pack.SHOW_MEASURES)
        self.assertFalse(learn_pack.SHOW_MEASURES)  # the numbers are held back; the Translating screen says so in one line
        self.assertIn("T('mNot')", APP)
        empty = learn_pack.measures(os.path.join(ROOT, 'no-such-file.json'))
        self.assertTrue(all(r['value'] is None for r in empty['natural'] + empty['preserves']))
        for page in (APP, json.dumps(DATA)):
            self.assertNotRegex(page.lower(), r'\baccura')  # never the word "accurate"

    def test_a_build_without_any_bible_text_keeps_the_phrases(self):
        import contextlib, io, tempfile
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            old, learn_pack.WS_DATA = learn_pack.WS_DATA, tmp  # no built Freedom Bible text
            try:
                for d in (learn_pack.build(verses=False, kougo=True), learn_pack.build()):
                    self.assertEqual((d['verses'], d['reading'], d['bible']), ([], [], None))
                    self.assertEqual(len(d['speaking']), 5)
                    self.assertTrue(all(i['kind'] in ('phrase', 'conversation') for i in d['items']))
                    self.assertNotIn('jpnm', d)
            finally:
                learn_pack.WS_DATA = old


class TestPages(unittest.TestCase):
    def test_both_languages_for_every_string(self):
        for name, src in (('index.html', APP), ('check.html', CHECK), ('common.js', COMMON)):
            pairs = s_tables(src)
            self.assertGreater(len(pairs), 15, name)
            for en, ja in pairs:
                if en == "''":
                    continue
                self.assertTrue(JAPANESE.search(ja) or not re.search('[A-Za-z]{3}', ja), (name, en, ja))  # a pair is English, then Japanese
                self.assertFalse(JAPANESE.search(en), (name, en))
        for name, src in (('index.html', APP), ('check.html', CHECK)):
            body = src[src.index('<div class="wrap">'):src.index('<script')]
            self.assertEqual(body.count('class="ows-en"') + body.count('ows-lede ows-en"'), body.count('class="ows-ja"') + body.count('ows-lede ows-ja"'), name)
            for d in (DATA['reading'], DATA['speaking'], DATA['conversations'], DATA['bibles']):
                for x in d:
                    for k in ('title', 'goal', 'note', 'why', 'pray', 'name'):
                        if k in x:
                            self.assertTrue(x[k]['en'] and x[k]['ja'], (x['id'], k))

    def test_pages_have_what_the_design_asks(self):
        for cls in ('ows-tracks', 'ows-steps', 'ows-choice', 'ows-tiles', 'ows-progress', 'ows-meter', 'ows-result'):
            self.assertIn(cls, APP, cls)
        self.assertIn('stateLabel', APP)       # every exercise carries its state
        self.assertIn('./check/?item=', APP)    # and the way to the verifier page at that item
        for word in ('MediaRecorder', 'getUserMedia', 'download'):
            self.assertIn(word, COMMON)
        for needle in ('../languages/nagoya/', '../languages/mikawa/', '../workspace/', 'sRomaji', 'sKana', 'sKanji', '<ruby>', 'localStorage', 'serviceWorker'):
            self.assertIn(needle, APP, needle)
        for needle in ('natural', 'stiff', 'wrong', 'C.recorder({ save: true', 'cannot receive audio', 'not open yet', 'No name is asked', 'will record your address'):
            self.assertIn(needle, CHECK, needle)
        self.assertIn('unreached nations', APP)
        self.assertNotIn('Workshop', APP + CHECK + COMMON)  # the advanced study product is Open Word in English, みんなのみことば in Japanese (2026-12-10)
        self.assertIn('Open Word', APP)
        self.assertIn('みんなのみことば', APP)
        self.assertNotIn('Open Logos', APP)
        self.assertNotIn('notAff', APP)  # the not-affiliated line moved to one plain line on the sources page (2026-12-10)
        self.assertIn('聖書と福音の語学レッスン（無料）', APP)  # the Japanese subtitle under the name
        for src in (APP, CHECK):  # on a phone the site's Feedback button is in the flow on these pages, never over the lesson
            self.assertIn('html body .owsfb-btn { position: static;', src)
        self.assertIn('position: fixed', read('scripts', 'site_parts.py').split('FEEDBACK = ')[1].split('def feedback(')[0])  # the shared button is unchanged
        for src in (APP, CHECK, COMMON, read('frontends', 'learn', 'sw.js'), read('scripts', 'learn_pack.py')):
            self.assertNotRegex(src, '[%s%s]' % (chr(0x2013), chr(0x2014)))  # no em or en dash
            self.assertNotRegex(src, r'(?i)duolingo|\bhearts?\b|\bleagues?\b|streak|lingot|\bXP\b|\bgems?\b')
            self.assertNotRegex(src, r'https?://(?!open-scripture-systems)')  # no outside service, script or font
            self.assertEqual(re.findall(r'#[0-9a-fA-F]{6}\b', src.replace("'background_color': '#f3f1f1', 'theme_color': '#1f3a5f'", '')), [])  # colors only from the tokens
        self.assertEqual(APP.count("NAME = "), 0)
        self.assertEqual(len(re.findall(r"^NAME = '", read('scripts', 'learn_pack.py'), flags=re.M)), 1)  # the name is written once
        self.assertNotIn(learn_pack.NAME, APP + CHECK + COMMON)  # the pages take it from the build
        man = json.loads(learn_pack.manifest())
        self.assertEqual((man['name'], man['short_name']), (learn_pack.NAME, learn_pack.NAME))
        self.assertIn(learn_pack.NAME, site_parts.TITLE['learn'][0])
        self.assertIn(learn_pack.NAME_JA, site_parts.TITLE['learn'][1])
        self.assertIn(learn_pack.NAME_JA, learn_pack.fill(APP))

    def test_a_browser_driven_by_a_test_never_speaks(self):
        """The one function that speaks, here and in the older lesson player, records the call and returns when the browser is
        driven by automation (navigator.webdriver). The tools' own stub is scripts/quiet_browser.js."""
        guard = 'if (navigator.webdriver) { (window.__spoken = window.__spoken || []).push({ text: text, lang: '
        for name, src in (('common.js', COMMON), ('gospel-japanese', read('frontends', 'gospel-japanese', 'index.html'))):
            self.assertEqual(src.count('new SpeechSynthesisUtterance('), 1, name)  # one place speaks
            fn = src[src.index('function speak(text, slow) {'):src.index('new SpeechSynthesisUtterance(')]
            self.assertIn(guard, fn, name)
            self.assertLess(fn.index(guard), fn.index('synth.cancel()'), name)
            self.assertEqual(src.count('.speak('), 1, name)  # and nothing else calls the speech service
        self.assertNotIn('.play()', APP + CHECK + COMMON)
        quiet = read('scripts', 'quiet_browser.js')
        for needle in ('speechSynthesis.speak = say', 'HTMLMediaElement.prototype.play', '__spoken'):
            self.assertIn(needle, quiet)
        ui = read('scripts', 'ui_check.mjs')  # the site lane's own stub, before any page script
        self.assertIn('Page.addScriptToEvaluateOnNewDocument', ui)
        self.assertIn('s.speak = function', ui)
        self.assertIn('quiet(', read('scripts', 'learn_walk.py'))

    def test_manifest_is_whole_and_agrees_with_the_name_the_icons_and_the_tokens(self):
        import struct
        man = json.loads(learn_pack.manifest())
        self.assertEqual((man['name'], man['short_name']), (learn_pack.NAME, learn_pack.NAME))
        self.assertLessEqual(len(man['short_name']), 12)  # a home screen cuts a longer name
        self.assertEqual((man['id'], man['start_url'], man['scope'], man['display']), ('./', './', './', 'standalone'))  # all inside /learn/
        tokens = read('design', 'tokens.css')
        light = tokens[tokens.index(':root {'):tokens.index('}', tokens.index(':root {'))]
        self.assertEqual(man['background_color'], re.search(r'--paper:\s*(#[0-9a-f]{6})', light).group(1))
        self.assertEqual(man['theme_color'], re.search(r'--brand:\s*(#[0-9a-f]{6})', light).group(1))
        sizes = {}
        for icon in man['icons']:
            self.assertTrue(icon['src'].startswith('./') and icon['type'] == 'image/png', icon)
            name = icon['src'][2:]
            self.assertIn(name, learn_pack.ASSETS)  # the build copies it beside the page
            with open(os.path.join(LEARN, name), 'rb') as f:
                head = f.read(24)
            self.assertEqual(head[:8], b'\x89PNG\r\n\x1a\n', name)
            w, h = struct.unpack('>II', head[16:24])
            self.assertEqual('%dx%d' % (w, h), icon['sizes'], name)  # the file is the size the manifest says
            sizes.setdefault(icon['purpose'], set()).add(icon['sizes'])
        self.assertEqual(sizes['any'], {'192x192', '512x512'})
        self.assertIn('512x512', sizes['maskable'])
        for name in ('apple-touch-icon.png', 'mark.svg', 'mark-dark.svg'):
            self.assertTrue(os.path.exists(os.path.join(LEARN, name)), name)
        for tag in ('<meta name="apple-mobile-web-app-capable" content="yes">', '<meta name="apple-mobile-web-app-title" content="__NAME__">', 'viewport-fit=cover', 'env(safe-area-inset-left'):
            self.assertIn(tag, APP, tag)

    def test_the_worker_keeps_only_the_app_and_has_a_version(self):
        sw = read('frontends', 'learn', 'sw.js')
        self.assertEqual(sw.count("var CACHE = 'ows-learn-__BUILD__';"), 1)  # the build puts a hash of the kept files here
        files = re.findall(r"'(\.\.?/[^']*)'", re.search(r'var FILES = \[(.*?)\];', sw, flags=re.S).group(1))
        outside = [f for f in files if not f.startswith('./')]
        self.assertEqual(outside, ['../i18n/ja.json'])  # the one file outside /learn/ kept from the start: the Japanese strings of the shared header
        self.assertIn("/\\/i18n\\/[a-z-]+\\.json$/", sw)  # the strings of another language are kept when that language is shown
        for code in learn_pack.review_sets.LANGS:
            self.assertIn('ui-%s.json' % code, learn_pack.ASSETS)  # the app's own screen text in that language, kept from the start
        for name in ('./', './check/', './wanakana.min.js', './fsrs.js', './manifest.webmanifest') + tuple('./' + a for a in learn_pack.ASSETS):
            self.assertIn(name, files, name)  # every file the app needs offline is kept from the start
        self.assertIn('url.origin !== self.location.origin', sw)  # nothing from another site is kept
        self.assertIn("url.pathname.indexOf(SCOPE) !== 0 && !strings", sw)  # nothing of the rest of this site but the strings
        self.assertIn("k.indexOf('ows-learn-') === 0 && k !== CACHE", sw)  # an older version's cache is thrown away, and only ours
        self.assertNotIn('scope:', APP)  # the page registers ./sw.js with no wider scope, so the worker stays in /learn/
        self.assertIn("navigator.serviceWorker.register('./sw.js')", APP)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:  # the version follows the content: change a kept file and it changes
            site = os.path.join(tmp, 'learn')
            os.makedirs(os.path.join(site, 'check')); os.makedirs(os.path.join(tmp, 'i18n'))
            for f in files:
                path = os.path.normpath(os.path.join(site, f, 'index.html' if f.endswith('/') else ''))
                with open(path, 'w', encoding='utf8') as out:
                    out.write('one ' + f)
            first = learn_pack.worker(site)
            self.assertRegex(first, r"var CACHE = 'ows-learn-[0-9a-f]{12}';")
            self.assertEqual(first, learn_pack.worker(site))
            with open(os.path.join(site, 'check', 'index.html'), 'w', encoding='utf8') as out:
                out.write('two')
            self.assertNotEqual(first, learn_pack.worker(site))

    def test_filled_pages_hold_the_data_and_nothing_is_left_to_fill(self):
        for src, page in ((APP, 'app'), (CHECK, 'check')):
            s = learn_pack.fill(src, page)
            self.assertEqual(re.findall(r'__[A-Z_]+__', s), [])
            m = re.search(r'<script id="l[rc]-data" type="application/json">(.*?)</script>', s, flags=re.S)
            d = json.loads(m.group(1).replace('<\\/', '</'))
            more = sum(len(c['items']) for c in learn_pack.build()['courses'].values()) if page == 'check' else 0  # the verifier page lists every course's items after the Japanese ones
            more += len(learn_pack.review_sets.sets()[0]) if page == 'check' else 0  # and then the review sets (screen text, dialect drafts)
            self.assertEqual(len(d['items']), len(DATA['items']) + more)
            self.assertIn(learn_pack.NAME, s)
        man = json.loads(learn_pack.manifest())
        self.assertEqual((man['name'], man['start_url'], man['scope']), (learn_pack.NAME, './', './'))  # the app's own folder only

    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_typed_answer_is_forgiving(self):
        """A typed answer (Hao Chen, Vine 2026-12-17) is right in romaji, hiragana or katakana, with or without a long vowel
        written; a word that is not the answer is not right."""
        src = APP
        fn = re.search(r'  function typeNorm\(v\) \{.*?\n  \}\n', src, flags=re.S).group(0)
        wk = os.path.join(ROOT, 'frontends', 'workspace', 'vendor', 'wanakana', 'wanakana.min.js')
        cases = [['souzou', 'そうぞう', True], ['sozo', 'そうぞう', True], ['sōzō', 'そうぞう', True], ['shinjiru', 'しんじる', True],
                 ['ツミ', 'つみ', True], ['Kami ', 'かみ', True], ['kame', 'かみ', False], ['kam', 'かみ', False]]
        js = 'global.window = { wanakana: require(%s) };\n%s\nconsole.log(JSON.stringify(%s.map(function (c) { return (typeNorm(c[0]) === typeNorm(c[1])) === c[2]; })));' % (
            json.dumps(wk), fn, json.dumps(cases, ensure_ascii=False))
        r = subprocess.run(['node', '-e', js], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[:600])
        self.assertEqual(json.loads(r.stdout), [True] * len(cases))

    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_page_scripts_parse(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            n = 0
            for src, page in ((APP, 'app'), (CHECK, 'check')):
                s = learn_pack.fill(src, page)
                for js in re.findall(r'<script>(.*?)</script>', s, flags=re.S):
                    n += 1
                    f = os.path.join(tmp, 's%d.js' % n)
                    with open(f, 'w', encoding='utf8') as out:
                        out.write(js)
                    r = subprocess.run(['node', '--check', f], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr[:600])
            r = subprocess.run(['node', '--check', os.path.join(LEARN, 'sw.js')], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[:600])
            self.assertGreaterEqual(n, 5)

    def test_built_pages(self):
        f = os.path.join(ROOT, 'site', 'learn', 'index.html')
        if not os.path.exists(f):
            self.skipTest('no site/ build')
        for folder in ('learn', 'learn/check'):
            s = read('site', folder, 'index.html')
            self.assertEqual(re.findall(r'__[A-Z_]+__', s), [], folder)
            for needle in ('data-ows-controls', 'data-ows-control="big"', 'data-lang="en"', 'data-lang="ja"', '<!-- ows-tokens', '<!-- ows-components'):
                self.assertIn(needle, s, (folder, needle))
            for m in marks():
                self.assertNotIn(m, s, folder)
        s = read('site', 'learn', 'index.html')
        self.assertIn('<link rel="manifest" href="./manifest.webmanifest">', s)
        self.assertNotIn('/site.webmanifest', s)
        self.assertIn('<link rel="apple-touch-icon" href="./apple-touch-icon.png">', s)
        self.assertRegex(read('site', 'learn', 'sw.js'), r"var CACHE = 'ows-learn-[0-9a-f]{12}';")  # the built worker carries its version
        for name in ('manifest.webmanifest', 'sw.js', 'wanakana.min.js', 'fsrs.js') + learn_pack.ASSETS:
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'site', 'learn', name)), name)
        self.assertTrue(os.path.exists(os.path.join(ROOT, 'site', 'ja', 'learn', 'check', 'index.html')))
        links = json.loads(read('links.json'))
        for p in ('learn/', 'learn/check/', 'ja/learn/', 'ja/learn/check/'):
            self.assertNotIn(p, links['not_live_yet'])  # live since the release of 2026-12-07, so the link check reads it


URDU_UNIT = json.loads(read('frontends', 'learn', 'urdu-unit1.json'))
URDU_BUILT = os.path.exists(os.path.join(learn_pack.WS_DATA, 't', 'urd', 'Jhn', '3.json'))
ARABIC = re.compile('[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')
needs_urdu = unittest.skipUnless(URDU_BUILT, 'no built Urdu text (frontends/workspace/data is not in git): run scripts/build_workspace.py')


class TestUrduOff(unittest.TestCase):
    """Without the switch nothing of Urdu is in the app, and the Japanese data is what it is with Urdu beside it."""

    def test_urdu_is_on_unless_the_build_turns_it_off(self):
        """Published as a labelled draft (2026-12-07): a build with no variables has Urdu in it, and so does a plain stage and ship."""
        code = 'import sys; sys.path.insert(0, "scripts"); import learn_pack; print(learn_pack.SHOW_URDU)'
        env = {k: v for k, v in os.environ.items() if k != 'OWS_URDU'}
        self.assertEqual(subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True).stdout.strip(), 'True')
        self.assertEqual(subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=dict(env, OWS_URDU='1'), capture_output=True, text=True).stdout.strip(), 'True')
        self.assertEqual(subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=dict(env, OWS_URDU='0'), capture_output=True, text=True).stdout.strip(), 'False')
        ship = read('scripts', 'ship_site.py')
        self.assertNotIn("sys.exit('refusing: OWS_URDU", ship)  # a release does not refuse Urdu
        self.assertNotIn("os.environ.get('OWS_URDU')", ship)     # and needs no variable for it
        self.assertIn("'OWS_URDU')", ship.split('FLAG_VARS = ')[1].split('\n')[0])  # unset at stage and at ship, the flags agree; OWS_URDU=0 must be given to both
        self.assertIn("return {k: os.environ.get(k, '') for k in FLAG_VARS}", ship)

    def test_off_there_is_no_urdu_in_the_data_or_the_pages(self):
        self.assertNotIn('urdu', DATA)
        self.assertNotIn('urdu', learn_pack.build())  # the switch is off in these tests
        for src, page in ((APP, 'app'), (CHECK, 'check')):
            s = learn_pack.fill(src, page)
            self.assertFalse(ARABIC.search(s), page)
            self.assertNotIn('"urdu":', s, page)
        self.assertIn("{ v: 'ur', off: true, h: '<b>' + T('urdu') + '</b><span class=\"lr-small\">' + T('prepared') + '</span>' }", APP)  # "Being prepared", and it cannot be picked
        for name, src in (('index.html', APP), ('check.html', CHECK), ('common.js', COMMON), ('learn_pack.py', read('scripts', 'learn_pack.py')), ('learn_walk.py', read('scripts', 'learn_walk.py'))):
            self.assertFalse(ARABIC.search(src), name)  # no Urdu is typed into the app; it comes from the data

    @needs_urdu
    def test_japanese_data_is_the_same_with_urdu_on(self):
        on = learn_pack.build(urdu=True)
        self.assertIn('urdu', on)
        self.assertEqual(list(on['courses'])[0], 'ur')  # Urdu is listed first among the other courses
        rest = lambda d: dict({k: v for k, v in d.items() if k not in ('urdu', 'pairs')}, courses={c: v for c, v in d['courses'].items() if c != 'ur'})  # pairs: Urdu is one of its languages (test_learn_pairs)
        self.assertEqual(rest(on), rest(DATA))
        self.assertEqual(json.dumps(rest(on), ensure_ascii=False), json.dumps(rest(DATA), ensure_ascii=False))  # byte for byte, in the same order
        check = json.loads(re.search(r'<script id="lc-data" type="application/json">(.*?)</script>', learn_pack.fill(CHECK, 'check', urdu=True), flags=re.S).group(1).replace('<\\/', '</'))
        self.assertEqual(check['items'][:len(DATA['items'])], DATA['items'])  # the Japanese items first, unchanged

    def test_urdu_is_left_out_with_a_message_when_its_text_is_not_built(self):
        import contextlib, io, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertIsNone(learn_pack.urdu_course(data=tmp))
            self.assertIn('Urdu is left out of this build', err.getvalue())
            self.assertIn('build_workspace.py', err.getvalue())
        keep = learn_pack.urdu_course
        learn_pack.urdu_course = lambda: None
        try:
            self.assertEqual(learn_pack.build(urdu=True), DATA)  # asked for, text missing: the app as it is without Urdu
            self.assertFalse(ARABIC.search(learn_pack.fill(APP, urdu=True)))
        finally:
            learn_pack.urdu_course = keep



class TestPairs(unittest.TestCase):
    """A course is a pair: its target ("language") taught to speakers of its source ("for"), as LibreLingo's course format
    names them. Every course so far is for English speakers; saved learners keep their keys and ids."""

    def test_every_course_names_its_source(self):
        self.assertEqual(DATA['for']['code'], 'en')  # the Japanese course
        for code, c in learn_pack.build()['courses'].items():
            self.assertIn('code', c['for'], code)
            self.assertIn('en', c['check_language']['name'], code)

    def test_japanese_is_not_labelled_draft_on_the_review_page(self):
        # Kentaro, 2026-12-10: no Draft or not-checked badge for Japanese; the dialect sets keep their tag
        self.assertIn("(ui ? '' : C.stateLabel('draft') + ' ')", CHECK)  # ui is the Japanese screen text only; a set in Spanish, Chinese or French says Draft
        self.assertIn("uiText: ['Japanese', '日本語']", CHECK)
        self.assertIn("<summary>' + (/^(review|checked)$/.test(it.state) ? C.stateLabel(it.state) + ' ' : '')", CHECK)
        self.assertIn('<div class="ows-note" role="note">\n    <p class="ows-en" data-ui="index:html.aboutBible">The Bible verses are from the Freedom Bible', APP)
        self.assertIn("return '<h3>' + T('twoM') + '</h3>", APP)

    def test_english_for_japanese_speakers_is_not_a_draft(self):
        # Kentaro, 2026-12-10: anything in Japanese is not a draft, except the dialects; the Japanese meanings are open to correction
        en = learn_pack.build()['courses'].get('en')
        if not en:
            self.skipTest('a build without the English course')
        self.assertEqual(en['state'], 'open')
        self.assertFalse([i['id'] for i in en['items'] if i['state'] == 'draft'])
        self.assertFalse([L['id'] for L in en['speaking'] if L['state'] == 'draft'])
        self.assertNotIn('draft', json.dumps(en['draft_note']).lower())

    def test_the_learner_lands_on_a_course_for_their_language(self):
        # after "I speak 日本語" reloads the page, the course picked is one taught in Japanese (English), not the saved Japanese course
        self.assertIn('function fitLang()', APP)
        self.assertIn("    fitLang();\n", APP)
        self.assertTrue(os.path.exists(os.path.join(ROOT, 'scripts', 'learn_walk_en_ja.py')))

    def test_the_page_follows_the_pair(self):
        self.assertIn("var ML = (UR && CUR.for && CUR.for.code) || 'en';", APP)  # meanings are tagged with the source language
        self.assertNotIn("<span lang=\"en\">' + esc(x.en)", APP)
        self.assertIn("SRC.length < 2 ? null : { q: 'q0', key: 'from'", APP)  # "I speak" is asked only when there is a choice
        self.assertIn("P.setup = { from: pick.from, lang: pick.lang,", APP)
        self.assertIn("return forOf(o.v) === pick.from;", APP)  # "I want to learn" lists the courses for that language
        self.assertIn("localStorage.setItem('ows-lang', to)", APP)  # the interface follows the learner's language
        self.assertIn("var SCREENS = ['en', 'ja'].concat(C.FILED)", APP)  # every language that has screens, not English and Japanese only
        self.assertIn("if (to && to !== C.LANG) return relang(to);", APP)
        self.assertNotIn("pick.from === 'ja' ? 'ja' : 'en'", APP)


class TestSiteAudit(unittest.TestCase):
    """What the site audit of 2026-12-09 found on /learn/, kept fixed."""

    def test_the_action_button_stays_in_reach_on_a_phone(self):
        css = APP[:APP.index('</style>')]
        self.assertIn('@media (min-width: 360px) and (max-width: 600px) { html.lr-in .lr-act.lr-go { position: sticky; bottom: 0;', css)
        self.assertIn('<div class="lr-act lr-go"><button type="button" class="ows-btn ows-btn-main" id="lr-go">', APP)

    def test_the_step_count_does_not_grow(self):
        self.assertIn("var TOTAL = o.steps.length, k = 0;", APP)
        self.assertIn("if (!ok) { missed[st.key] = 1; st.again = true; queue.push(st); }", APP)  # a missed question comes back as "Again", not as a new step
        self.assertNotIn("n + queue.length", APP)

    def test_one_day_and_japanese_brackets(self):
        self.assertIn("T(n === 1 ? 'day1' : 'days')", APP)
        self.assertIn("day1: ['Day in the Word'", APP)
        self.assertIn("T('lp') + T('today') + T('rp')", APP)  # the brackets are of the language: lp and rp
        self.assertIn("lp: [' (', '（'], rp: [')', '）']", APP)

    def test_the_whole_verse_in_english_is_english(self):
        self.assertEqual(APP.count("wholeEn(v)"), 7)  # the gap card and the end screen, and the function itself; four in the verse units of a pair (mixLesson)
        if os.path.exists(os.path.join(ROOT, 'frontends', 'workspace', 'data', 't', 'bsb', 'Gen', '1.json')) and DATA['verses'] and DATA['verses'][0]['id'].startswith('verse:jpnm:'):
            gen = [v for v in DATA['verses'] if v['ref'] == 'Gen.1.1'][0]
            self.assertEqual(gen['english'], 'In the beginning God created the heavens and the earth.')  # the Berean Standard Bible, not the pieces in Japanese order
            self.assertTrue(all(v['english'] for v in DATA['verses']))

    def test_the_urdu_faces_load_only_for_urdu(self):
        build = read('scripts', 'build_site.py')
        self.assertIn("""s = s.replace(mark, '<template id="ows-urdu-fonts">' + site_parts.urdu_fonts('../' * (folder.count('/') + 1)) + '</template>\\n' + mark)""", build)
        self.assertNotIn("s = site_parts.urdu_fonts", build)
        self.assertIn("if (UR && CODE === 'ur') { var uf = document.getElementById('ows-urdu-fonts');", APP)
        self.assertIn("if (CO.ur && (!only || only === 'ur')) { var uf = document.getElementById('ows-urdu-fonts');", CHECK)


class TestOpenCourses(unittest.TestCase):
    """Spanish and Mandarin Chinese: machine drafts in the shape of the Urdu unit, on openly licensed modern Bibles kept beside
    them (since 2026-12-10), with the public-domain units before them kept as fallbacks."""

    def setUp(self):
        self.C = learn_pack.build()['courses']

    def test_both_courses_are_built_and_are_drafts(self):
        for code, n_words in (('es', 19), ('zh', 18)):
            c = self.C[code]
            self.assertEqual((c['state'], c['language']['code'], c['language']['direction']), ('draft', code, 'ltr'))
            self.assertEqual((len(c['verses']), len(c['reading']), len(c['words'])), (2, 8, n_words))
            self.assertTrue(all(i['state'] == 'draft' and i['lang'] == code for i in c['items']))  # nothing says checked
            self.assertIsNone(c['draft_note'])  # no note on any screen (Kentaro, 2026-12-10)
            self.assertEqual((c['bible']['licence'], c['bible']['licence_url']), {'es': ('CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'), 'zh': ('CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/')}[code])
            self.assertEqual([r['id'] for r in c['reading']], ['%s-r%d' % (code, n) for n in range(1, 9)])
            self.assertTrue(all(i['id'].split(':')[1] == code or i['id'].startswith('script:%s-' % code) for i in c['items']), code)  # ids carry the language
        es = self.C['es']['speaking']  # Spanish has one Speaking lesson, from its lesson pack; every phrase is a draft
        self.assertEqual([(L['id'], len(L['phrases']), L['state']) for L in es], [('es-s1', 6, 'draft')])
        self.assertTrue(all(p['id'].startswith('es:') and p['state'] == 'draft' for p in es[0]['phrases']))
        self.assertEqual(self.C['zh']['speaking'], [])  # none yet, and the app says "not made yet"
        self.assertIn("if (UR && h === 'speaking' && !DATA.speaking.length) return notMade('speaking', 'speak');", APP)
        self.assertIn("(UR ? urFlag() + draftBox('draftSpeak') : '')", APP)
        zh = self.C['zh']  # traditional characters: the traditional-script edition of the same Bible, token for token beside the simplified one
        self.assertIn('hant', [sc['id'] for sc in zh['scripts']])
        for v in zh['verses']:
            self.assertEqual(len(v['tokens']), len([t for t in v['tokens'] if t.get('a')]))
            self.assertEqual(''.join(p['alt'] for p in v['pieces']), v['alt'])
        self.assertEqual({w['text']: w['alt'] for w in zh['words']}['独一'], '獨一')
        self.assertIn(('爱', '愛'), [(l['letter'], l['alt']) for r in zh['reading'] if r['script'] for l in r['script']['letters']])
        self.assertIn("urLines(esc(script() === 'hant' && x.alt ? x.alt : x.text)", APP)
        self.assertIs(self.C['zh']['safety'], True)   # the safety note of the verifier page, as for Urdu
        self.assertIs(self.C['es']['safety'], False)

    def test_the_verses_are_the_open_text_exactly(self):
        han = lambda t: len(re.findall('[%s-%s]' % (chr(0x4E00), chr(0x9FFF)), t))
        for code, name, ebible in (('es', 'spa-pdt', 'spapddpt'), ('zh', 'cmn-ccb', 'cmncbs')):
            X = json.loads(read('frontends', 'learn', 'text-%s.json' % name))
            self.assertEqual(X['ebible_id'], ebible)
            self.assertEqual(X['source_url'], 'https://ebible.org/Scriptures/%s_usfm.zip' % ebible)
            self.assertEqual(X['copyright_url'], 'https://ebible.org/%s/copr.htm' % ebible)
            self.assertTrue(X['changes'] and X['retrieved'] and X['licence_text'])
            for v in X['verses'].values():
                self.assertNotIn('\\', v)  # no USFM markup left
                self.assertNotIn('|', v)
            if code == 'es':
                self.assertEqual(X['licence'], 'CC BY 4.0')
                self.assertIn('Asociacion Biblica Latinoamericana', X['credit']['en'])
                self.assertTrue(X['verses']['Jhn.3.16'].startswith('Dios amó tanto al mundo que dio a su Hijo Unigénito,'))
            else:  # Biblica's terms: the copyright notice, the original-work line, the same licence; traditional is its own edition
                self.assertEqual(X['licence'], 'CC BY-SA 4.0')
                line = 'The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible.'
                self.assertEqual(X['attribution'], line)
                self.assertIn(line, X['credit']['en'])
                self.assertIn(line, self.C['zh']['bible']['changes']['en'])
                self.assertIn('Biblica does not necessarily endorse', self.C['zh']['bible']['changes']['en'])
                self.assertIn('2011, 2022', X['credit']['en'])  # the simplified edition's notice
                self.assertIn('2012, 2023', X['credit']['en'])  # and the traditional edition's
                trad = X['traditional']
                self.assertEqual(trad['ebible_id'], 'cmncbt')
                self.assertIn('不致', X['verses']['Jhn.3.16'])
                self.assertIn('上帝', X['verses']['Jhn.3.16'])
                self.assertEqual([han(X['verses'][r]) for r in sorted(X['verses'])], [35, 32])
                self.assertEqual([han(trad['verses'][r]) for r in sorted(trad['verses'])], [35, 32])  # token for token
            for v in self.C[code]['verses']:
                self.assertEqual(v['text'], X['verses'][v['ref']], v['ref'])  # read from the file, never typed
                self.assertEqual(self.C[code]['join'].join(p['text'] for p in v['pieces']), v['text'], v['ref'])  # the pieces are the verse
                self.assertEqual(len(v['tokens']), sum(p['to'] - p['from'] for p in v['pieces']))
        self.assertEqual(learn_pack.tokens_of('ab cd', 'words'), (['ab', 'cd'], ' '))
        zh = self.C['zh']['verses'][0]
        self.assertEqual(len(zh['tokens']), 35)  # one token for each character; the marks ride on them
        self.assertTrue(all(len(re.findall('[%s-%s]' % (chr(0x4E00), chr(0x9FFF)), t['t'])) == 1 for t in zh['tokens']))
        for code in ('es', 'zh'):  # a word is shown without the mark that follows it in the verse
            self.assertFalse([w['text'] for w in self.C[code]['words'] if re.search('[,.%s%s%s]' % (chr(0xFF0C), chr(0x3002), chr(0x3000)), w['text'])])

    def test_a_draft_course_carries_only_its_tag(self):
        self.assertIn("(c.state === 'draft' ? ' ' + C.stateLabel('draft') : '')", APP)  # in the course picker, and nowhere else
        for needle in ("var only = (/[?&]course=([a-z]{2,3})\\b/.exec(location.search) || [])[1];", "CT('howTitle', c)", "function risk(it)"):
            self.assertIn(needle, CHECK, needle)
        biblica = 'The original work by Biblica, Inc. is available for free at'
        for page, words in ((read('frontends', 'home', 'sources.html'), ('Palabra de Dios para ti', 'Open Chinese Contemporary Bible', biblica, 'https://ebible.org/spapddpt/copr.htm',
                                                                          'https://ebible.org/cmncbs/copr.htm', 'https://ebible.org/cmncbt/copr.htm', 'Reina-Valera 1909', 'Chinese Union Version', 'fallback')),
                            (read('NOTICE.md'), ('spapddpt', 'cmncbs', 'cmncbt', biblica, 'spaRV1909', 'zh.wikisource.org', 'OpenCC', 'pypinyin', 'CC-CEDICT', 'Fallback')),
                            (read('SOURCES.md'), ('spapddpt', 'cmncbs', 'cmncbt', 'OPEN_FALLBACK')),
                            (read('frontends', 'learn', 'KNOWN-GAPS.md'), ('text-spa-pdt.json', 'text-cmn-ccb.json', 'OPEN_FALLBACK'))):
            for w in words:
                self.assertIn(w, page, w)

    def test_a_gap_word_is_in_its_lessons_verse(self):
        """"Which word is missing?" blanks a word inside the lesson's verse, so every gapwords word must stand in that verse."""
        for code in ('es', 'zh'):
            c = self.C[code]
            words = {w['id']: w for w in c['words']}
            for L in c['reading']:
                if 'gapwords' in L['do']:
                    self.assertEqual({words[w]['ref'] for w in L['words']}, {L['ref']}, L['id'])

    def test_the_fallbacks_still_build(self):
        """The public-domain units before 2026-12-10 stay as fallbacks, each with its own cuts and text; OPEN_FALLBACK switches."""
        self.assertIs(learn_pack.OPEN_FALLBACK, False)
        self.assertEqual([os.path.basename(u) for u in learn_pack.OPEN_UNITS], ['spanish-unit1.json', 'chinese-unit1.json', 'portuguese-unit1.json'])
        for unit, code, licence, start in (('spanish-unit1-rv1909.json', 'es', 'Public domain', 'Porque de tal manera'), ('chinese-unit1-cuv1919.json', 'zh', 'Public domain', chr(0x3000) + '神爱世人')):
            c = learn_pack.open_course(os.path.join(ROOT, 'frontends', 'learn', unit))
            self.assertEqual((c['language']['code'], c['bible']['licence']), (code, licence))
            self.assertTrue(c['verses'][0]['text'].startswith(start), unit)
            self.assertEqual(len(c['reading']), 8)
        X = json.loads(read('frontends', 'learn', 'text-cmn.json'))  # the 1919 wording, not the 1988 edition's
        self.assertIn('不至', X['verses']['Jhn.3.16'])
        self.assertEqual(json.loads(read('frontends', 'learn', 'text-spa.json'))['licence'], 'Public domain')


class TestPortuguese(unittest.TestCase):
    """Portuguese Reading unit 1 (2026-12-23): a machine draft in the shape of the Spanish unit, on the Open Nova Bíblia Viva of
    Biblica (Brazilian Portuguese, CC BY-SA 4.0)."""
    LINE = 'The original Work by its copyright holders is available for free at www.biblica.com and open.bible.'

    def setUp(self):
        self.c = learn_pack.build()['courses']['pt']
        self.U = json.loads(read('frontends', 'learn', 'portuguese-unit1.json'))
        self.X = json.loads(read('frontends', 'learn', 'text-por-onbv.json'))

    def test_the_shape_of_the_spanish_unit(self):
        c, S = self.c, json.loads(read('frontends', 'learn', 'spanish-unit1.json'))
        self.assertEqual((c['state'], c['language']['code'], c['language']['direction'], c['language']['speech'], c['for']['code']), ('draft', 'pt', 'ltr', 'pt-BR', 'en'))
        self.assertTrue(all(i['state'] == 'draft' and i['lang'] == 'pt' for i in c['items']))  # nothing says checked
        self.assertIsNone(c['draft_note'])  # no note on any screen (Kentaro, 2026-12-10)
        self.assertIs(c['safety'], False)
        self.assertEqual(c['speaking'], [])  # none yet, and the app says "not made yet"
        self.assertEqual([r['id'] for r in c['reading']], ['pt-r%d' % n for n in range(1, 9)])
        self.assertTrue(all(i['id'].split(':')[1] == 'pt' or i['id'].startswith('script:pt-') for i in c['items']))
        self.assertEqual(list(self.U), list(S))
        shape = lambda U: [(L['verse'], len(L['words']), L['do'], L.get('pieces')) for L in U['lessons']]
        self.assertEqual(shape(self.U), shape(S))
        self.assertEqual([(v['ref'], len(v['pieces'])) for v in self.U['verses']], [(v['ref'], len(v['pieces'])) for v in S['verses']])
        self.assertEqual(len(c['words']), 19)
        for r in c['reading']:
            for x in [r['title'], r['why']] + (r['script']['points'] + [l['sound'] for l in r['script']['letters'] + r['script']['marks']] if r['script'] else []):
                self.assertTrue(x['en'] and x['ja'], r['id'])

    def test_the_verses_are_the_open_text_exactly(self):
        X = self.X
        self.assertEqual((X['ebible_id'], X['licence'], X['copyright_url']), ('poronbv', 'CC BY-SA 4.0', 'https://ebible.org/poronbv/copr.htm'))
        self.assertEqual(X['source_url'], 'https://ebible.org/Scriptures/poronbv_usfm.zip')
        self.assertTrue(X['changes'] and X['retrieved'] and X['source_date'])
        self.assertEqual(sorted(X['verses']), ['Jhn.3.16', 'Jhn.3.17'])
        for v in self.c['verses']:
            self.assertEqual(v['text'], X['verses'][v['ref']])  # read from the file, never typed
            self.assertNotRegex(v['text'], r'[\\|]')  # no USFM markup left
            self.assertEqual(' '.join(p['text'] for p in v['pieces']), v['text'])
            self.assertTrue(all(re.fullmatch('[a-z-]+', t['r']) for t in v['tokens']), v['ref'])
        self.assertFalse([w['text'] for w in self.c['words'] if re.search('[,.]', w['text'])])
        import learn_pairs
        if not os.path.exists(os.path.join(learn_pairs.RAW, learn_pairs.USFM['poronbv'][0])):
            self.skipTest('the source file is not here (scripts/fetch_data.sh)')
        book, name = learn_pairs.read_zip('poronbv', 'Jhn')
        self.assertEqual(name, X['source_file'])
        for ref, text in X['verses'].items():
            self.assertEqual(learn_pairs.strip_usfm(learn_pairs.usfm_verse(book, *ref.split('.')[1:])), text, ref)

    def test_biblicas_terms_are_kept(self):
        X, b = self.X, self.c['bible']
        self.assertEqual((b['licence'], b['licence_url']), ('CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'))
        self.assertEqual(X['attribution'], self.LINE)
        for k in ('en', 'ja'):
            self.assertIn(self.LINE, X['credit'][k])
            self.assertIn('Copyright © 2007, 2010 by Biblica, Inc.', X['credit'][k])
            self.assertIn(self.LINE, b['changes'][k])
            self.assertIn('CC BY-SA 4.0', b['changes'][k])
        self.assertIn('Biblica does not necessarily endorse', b['changes']['en'])
        self.assertNotIn('Biblica', b['version'])  # a changed work: the mark is not the name of what the app shows
        for page, words in (('frontends/home/sources.html', ('Open Nova Bíblia Viva (Portuguese)', 'https://ebible.org/poronbv/copr.htm', 'The original Work by its copyright holders is available for free at')),
                            ('NOTICE.md', ('poronbv', self.LINE)), ('SOURCES.md', ('poronbv', 'text-por-onbv.json')),
                            ('frontends/learn/KNOWN-GAPS.md', ('text-por-onbv.json', 'portuguese-unit1.json'))):
            for w in words:
                self.assertIn(w, read(*page.split('/')), (page, w))

    def test_what_the_notes_quote_stands_in_the_verses(self):
        notes = json.dumps([L['script'] for L in self.U['lessons'] if L.get('script')], ensure_ascii=False)
        verses = ' '.join(self.X['verses'].values())
        for q in ('mundo', 'Deus', 'Filho', 'único', 'Filho único', 'nele', 'ao mundo', 'não pereça', 'todo aquele que crer nele', 'vida eterna', 'tenha', 'amou', 'deu', 'enviou',
                  'amou tanto o mundo que deu', 'fosse', 'salvo', 'por meio dele', 'tanto'):
            self.assertIn(q, notes)
            self.assertRegex(verses, r'(^|\W)%s($|\W)' % q)
        for letter in ('ch', 'j', 'õ'):  # the note says these are not in the two verses
            self.assertNotIn(letter, verses.lower())

    def test_a_gap_word_is_in_its_lessons_verse_and_inside_one_piece(self):
        words, pieces = {w['id']: w for w in self.c['words']}, {v['ref']: v['pieces'] for v in self.c['verses']}
        for L in self.c['reading']:
            if 'gapwords' in L['do']:
                self.assertEqual({words[w]['ref'] for w in L['words']}, {L['ref']}, L['id'])
        for w in words.values():
            self.assertTrue(any(p['from'] <= w['from'] and w['to'] <= p['to'] for p in pieces[w['ref']]), w['id'])

    def test_the_voice_of_the_course_is_asked_for_first(self):
        js = read('frontends', 'learn', 'common.js')
        self.assertIn("return x.lang.replace('_', '-').toLowerCase() === speech.toLowerCase(); })", js)  # pt-BR before pt-PT
        self.assertIn('v = same.filter(local)[0] || vs.filter(local)[0] || same[0] || vs[0] || null;', js)

@needs_urdu
class TestUrduSaysWhatItIs(unittest.TestCase):
    """Kentaro, 2026-12-10: no made-by-AI, computer-written or not-checked notes, banners or badges in the app. A course that
    is still a draft carries one Draft tag, in the course picker, and nothing else says it. Credits and licences stay."""
    GONE = ('machine draft', "computer\\'s draft", 'made by a computer', 'has checked this', 'has checked them', '機械による下書き',
            'コンピュータによる下書き', 'まだ誰も確認していません', '確認を受けていません')

    def pages(self):
        out = [('filled app', learn_pack.fill(APP, urdu=True)), ('filled check', learn_pack.fill(CHECK, 'check', urdu=True))]
        for folder in ('learn', 'learn/check'):
            f = os.path.join(ROOT, 'site', folder, 'index.html')
            if os.path.exists(f) and '"urdu":{' in read('site', folder, 'index.html'):
                out.append(('site/' + folder, read('site', folder, 'index.html')))
        return out

    def test_no_note_reaches_a_screen(self):
        self.assertIn("  function draftBox() { return ''; }", APP)
        self.assertIn("  function urFlag() { return ''; }", APP)
        self.assertIn("return c ? '<p class=\"lr-foot\"><a class=\"lr-link\"", APP)  # under a step: only the way to send a correction
        self.assertNotIn('lr-urline', APP)
        self.assertNotIn('convDraft', APP)
        self.assertIn("(c.state === 'draft' ? ' ' + C.stateLabel('draft') : '')", APP)  # the one Draft tag, in the course picker
        self.assertNotIn('data-urflag', CHECK)
        self.assertNotIn('data-own', CHECK)

    def test_the_data_carries_no_note(self):
        blob = json.dumps(learn_pack.build(), ensure_ascii=False)
        for f in ('urdu-unit1.json', 'spanish-unit1.json', 'chinese-unit1.json', 'portuguese-unit1.json'):
            d = json.loads(read('frontends', 'learn', f))
            shown = json.dumps([d['bible'].get('note'), d['bible'].get('changes'), (d.get('roman') or {}).get('note'), d.get('pron_note')], ensure_ascii=False)
            for w in self.GONE + ('draft', 'computer', 'コンピュータ', '下書き'):
                self.assertNotIn(w, shown, (f, w))
        for w in ('reviewed by the maintainer', 'open to correction', '訂正歓迎'):
            self.assertNotIn(w, blob)

    def test_the_built_pages_say_nothing_of_it(self):
        for name, s in self.pages():
            body = re.sub(r'<script id="l[rc]-data".*?</script>', '', s, flags=re.S)  # the data keeps each item's state for the review page
            for w in ('machine draft', 'made by a computer', 'reviewed by the maintainer'):
                self.assertNotIn(w, body, (name, w))


@needs_urdu
class TestUrdu(unittest.TestCase):
    """Urdu Reading unit 1: the verse text is the built Open Urdu Contemporary Version exactly, everything else is a draft."""

    @classmethod
    def setUpClass(cls):
        cls.U = learn_pack.urdu_course()
        cls.built = json.loads(read('frontends', 'workspace', 'data', 't', 'urd', 'Jhn', '3.json'))['v']

    def test_the_verse_text_is_the_built_text_exactly(self):
        self.assertEqual([v['ref'] for v in self.U['verses']], ['Jhn.3.16', 'Jhn.3.17'])
        for v in self.U['verses']:
            text = ''.join(seg[0] for seg in self.built[v['ref'].split('.')[2]])
            self.assertEqual(v['text'], text, v['ref'])
            self.assertEqual(' '.join(p['text'] for p in v['pieces']), text, v['ref'])  # the pieces, joined, are the verse
            self.assertEqual(' '.join(t['t'] for t in v['tokens']), text, v['ref'])
            self.assertEqual(len(v['pieces']), 7, v['ref'])  # seven meaning pieces, as the outline cuts John 3:16
            for p in v['pieces']:
                self.assertEqual(p['text'], ' '.join(t['t'] for t in v['tokens'][p['from']:p['to']]))
                self.assertEqual(p['pronunciation'], ' '.join(t['r'] for t in v['tokens'][p['from']:p['to']]))
                self.assertTrue(p['meaning'].strip())
        by_ref = {v['ref']: v for v in self.U['verses']}
        for w in self.U['words']:  # a word is the verse's own word at that place, without the full stop
            toks = by_ref[w['ref']]['tokens'][w['from']:w['to']]
            self.assertEqual(w['text'], ' '.join(t['t'] for t in toks).rstrip(learn_pack.URDU_STOP), w['id'])
            self.assertEqual(w['pronunciation'], ' '.join(t['r'] for t in toks), w['id'])

    def test_no_verse_text_is_typed(self):
        unit = read('frontends', 'learn', 'urdu-unit1.json')
        self.assertFalse(re.search('[\u0600-\u06FF]{2}', unit))  # single letters and marks of the script cards only; never a word
        typed = set(ARABIC.findall(unit))
        cards = {c['letter'] for L in URDU_UNIT['lessons'] if L.get('script') for c in L['script']['letters']}
        cards |= {c['mark'] for L in URDU_UNIT['lessons'] if L.get('script') for c in L['script']['marks']}
        self.assertEqual(typed, cards)
        for v in self.U['verses']:
            for src in (APP, CHECK, COMMON, unit, read('scripts', 'learn_pack.py')):
                self.assertNotIn(v['text'][:12], src)

    def test_every_urdu_item_is_a_draft(self):
        U = self.U
        self.assertEqual(U['state'], 'draft')
        for group in (U['verses'], U['words'], U['reading'], U['items'], [p for v in U['verses'] for p in v['pieces']], [L['script'] for L in U['reading'] if L['script']]):
            self.assertTrue(group)
            for x in group:
                self.assertEqual(x['state'], 'draft', x['id'])
        ids = [i['id'] for i in U['items']]
        self.assertEqual(len(ids), len(set(ids)))
        cards = [L['script'] for L in U['reading'] if L['script']]
        self.assertEqual(len(ids), sum(1 + len(v['pieces']) for v in U['verses']) + len(U['words']) + len(cards))  # the verifier page lists everything
        self.assertTrue(all(i['lang'] == 'ur' for i in U['items']))
        self.assertFalse(set(ids) & {i['id'] for i in DATA['items']})
        self.assertFalse({'ur:' + w['id'] for w in URDU_UNIT['words']} & {w['id'] for v in DATA['verses'] for w in v['words']})  # progress of the two courses never meets
        head = ' '.join(URDU_UNIT['_readme'])
        for needle in ('MACHINE DRAFT', 'NO URDU READER HAS SEEN', 'no fixed spelling', 'No name'.lower()):
            self.assertIn(needle.lower(), head.lower())

    def test_urdu_strings_have_urdu_letters_only(self):
        U = self.U
        strings = [v['text'] for v in U['verses']] + [p['text'] for v in U['verses'] for p in v['pieces']] + [w['text'] for w in U['words']] + [i['text'] for i in U['items']]
        for L in U['reading']:
            if L['script']:
                strings += [c['letter'] for c in L['script']['letters']] + [c['mark'] for c in L['script']['marks']] + [c['example']['text'] for c in L['script']['marks']]
                strings += [L['script']['example']['text']] if L['script']['example'] else []
        self.assertGreater(len(strings), 100)
        for s in strings:
            self.assertEqual(urdu_letters.urdu_letters(s), [], s)  # no Arabic look-alike letter, no Latin punctuation or letter, no direction mark
            self.assertTrue(ARABIC.search(s), s)
        self.assertTrue(urdu_letters.urdu_letters(chr(0x064A)) and urdu_letters.urdu_letters('a.') and urdu_letters.urdu_letters(chr(0x200F)))  # the checker does flag them
        self.assertTrue(urdu_letters.same(chr(0x0626), chr(0x06CC) + chr(0x0654)))

    def test_the_roman_line_keeps_one_scheme(self):
        U, seen = self.U, {}
        for v in U['verses']:
            for t in v['tokens']:
                self.assertRegex(t['r'], r'^[a-zTDR]+$', t['r'])  # lower case, and capitals only for the three sounds the scheme names
                self.assertEqual(seen.setdefault(t['t'].rstrip(learn_pack.URDU_STOP), t['r']), t['r'], t['t'])  # one word, one spelling
        self.assertGreater(len(seen), 35)
        self.assertGreaterEqual(len(U['roman']['rules']), 4)
        for x in [U['roman']['note']] + U['roman']['rules'] + [m['note'] for m in U['scripts']]:
            self.assertTrue(x['en'] and x['ja'])
        self.assertIn('no fixed spelling', U['roman']['note']['en'])
        self.assertNotIn('draft', U['roman']['note']['en'])
        self.assertIn("esc(B(u.roman.note))", APP)  # said on the screen where the script is chosen
        self.assertEqual([m['id'] for m in U['scripts']], ['roman', 'urdu'])
        self.assertEqual([m['name']['en'] for m in U['scripts']], ['Roman Urdu first', 'Urdu script (Nastaliq)'])

    def test_lessons_r1_to_r8(self):
        U = self.U
        self.assertEqual([L['id'] for L in U['reading']], ['ur-r%d' % n for n in range(1, 9)])
        words = {w['id']: w for w in U['words']}
        kinds = {'script', 'meet', 'meaning', 'say', 'listen', 'gapwords', 'gap', 'pieces', 'build', 'listenpiece', 'aloud'}
        for L in U['reading']:
            self.assertTrue(L['title']['en'] and L['title']['ja'] and L['why']['en'] and L['why']['ja'], L['id'])
            self.assertTrue(set(L['do']) <= kinds, L['id'])
            for k in L['do']:
                self.assertIn("kind === '%s'" % k, APP, k)  # the app knows every step a lesson asks for
            self.assertTrue(all(w in words for w in L['words']))
            if L['script']:
                letters = ''.join(words[w]['text'] for w in L['words'])
                for c in L['script']['letters']:
                    self.assertEqual(len(c['letter']), 1)
                    self.assertIn(c['letter'], letters, (L['id'], c['name']))  # a letter is taught where a word of the lesson has it
                    self.assertTrue(c['name'] and c['sound']['en'] and c['sound']['ja'])
                for c in L['script']['marks']:
                    self.assertIn(c['mark'], c['example']['text'], (L['id'], c['name']))
                for pt in L['script']['points']:
                    self.assertTrue(pt['en'] and pt['ja'])
        self.assertEqual(U['reading'][5]['do'][0], 'build')
        self.assertEqual(U['reading'][7]['do'], ['aloud'])
        self.assertTrue(U['reading'][7]['pray']['en'] and U['reading'][7]['pray']['ja'])
        for w in U['words']:
            self.assertTrue(all(a in words for a in w['avoid']), w['id'])

    def test_credit_and_licence_are_on_every_urdu_screen(self):
        b = self.U['bible']
        for k in ('en', 'ja'):
            self.assertIn('Biblica® Open Urdu Contemporary Version™', b['credit'][k])
            self.assertIn('CC BY-SA 4.0', b['credit'][k])
            self.assertIn('Biblica', b['changes'][k])
        self.assertIn('The original Work by its copyright holders is available for free at www.biblica.com and open.bible', b['full'])  # the credit line the licence text asks for
        self.assertEqual((b['licence'], b['licence_url']), ('CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'))
        for needle in ('cut into pieces', 'left blank', 'Roman letters', 'wording itself is not changed', 'Not a product of Biblica'):
            self.assertIn(needle, b['changes']['en'])  # our changes, said plainly
        self.assertIn("foot(st.check) + (UR || o.verse ? creditLine() : '');", APP)        # under every step of a lesson (Urdu has only Reading)
        self.assertIn("creditFull() + endButtons('#reading', true)", APP)  # the whole credit and the changes at the end of a lesson
        self.assertIn("creditLine() + meterNone()", APP)             # on the list of lessons
        self.assertIn("(ur ? creditLine(UD) + C.sayButtons(VC[it.lang], it.text)", CHECK)  # on every Urdu item of the verifier page
        fn = APP[APP.index('  function creditLine() {'):APP.index('  function creditFull() {')]
        for needle in ("B(DATA.bible.credit)", "licenceLink()", "T('changedShort')", 'href="#credit"'):
            self.assertIn(needle, fn)
        src = read('SOURCES.md')
        row = next(line for line in src.split('\n') if 'Open Urdu Contemporary Version' in line)
        for needle in ('cut into pieces', 'left blank', 'Roman letters', 'OWS_URDU=0', 'draft label on every screen'):
            self.assertIn(needle, row)

    def test_the_app_with_urdu(self):
        s = learn_pack.fill(APP, urdu=True)
        d = json.loads(re.search(r'<script id="lr-data" type="application/json">(.*?)</script>', s, flags=re.S).group(1).replace('<\\/', '</'))
        self.assertEqual(d['urdu'], self.U)
        c = json.loads(re.search(r'<script id="lc-data" type="application/json">(.*?)</script>', learn_pack.fill(CHECK, 'check', urdu=True), flags=re.S).group(1).replace('<\\/', '</'))
        self.assertEqual(c['items'][len(DATA['items']):len(DATA['items']) + len(self.U['items'])], self.U['items'])  # the verifier page lists the Urdu items too, first among the other courses
        self.assertEqual(set(c['urdu']), {'language', 'for', 'check_language', 'state', 'bible', 'roman', 'draft_note', 'safety'})
        self.assertIs(c['urdu']['safety'], True)  # the safety note stays above every way to send an Urdu item
        self.assertEqual(c['courses']['ur'], c['urdu'])
        self.assertEqual((self.U['language']['code'], self.U['language']['direction'], self.U['language']['speech']), ('ur', 'rtl', 'ur-PK'))
        css = APP[:APP.index('</style>')]
        rule = css[css.index('.lr-ur, '):]
        rule = rule[:rule.index('}')]
        for needle in ('font-family: var(--urdu)', 'line-height: 2.5', 'direction: rtl', 'unicode-bidi: isolate'):
            self.assertIn(needle, rule)  # as .t-ur of the Study Workspace
        self.assertIn('html.lr-naskh .lr-ur', css)
        self.assertIn('font-family: var(--urdu-naskh)', css)
        tokens = read('design', 'tokens.css')
        self.assertIn('--urdu-naskh: "Noto Naskh Arabic"', tokens)
        self.assertNotIn('Nastaliq', tokens.split('--urdu-naskh:')[1].split(';')[0])
        for needle in ("' lang=\"' + CODE + '\" dir=\"' + (RTL ? 'rtl' : 'ltr') + '\"'", "T('naskh')", "(rtl() ? ' dir=\"rtl\"' : '')", "notMade('speaking', 'speak')", "notMade('translating', 'trans')", "T('notMeasuredYet')"):
            self.assertIn(needle, APP, needle)
        self.assertNotIn("classList.add('lr-ur')", APP)  # the class of Urdu text is never put on the page itself: it would turn the whole page right to left
        self.assertIn('media="print"', site_parts.urdu_fonts('../'))  # loaded as the workspace loads its Urdu face, and only in a build with Urdu
        self.assertIn('href="../fonts/urdu.css"', site_parts.urdu_fonts('../'))  # the site's own copy, so Google sees no visit
        urdu = read('frontends', 'fonts', 'urdu.css')
        for needle in ("font-family: 'Noto Nastaliq Urdu'", "font-family: 'Noto Naskh Arabic'"):
            self.assertIn(needle, urdu)
        self.assertIn("if '\"urdu\":{' in s:", read('scripts', 'build_site.py'))

    def test_nothing_about_another_religion_and_no_person(self):
        """The safety rules of the Urdu work: no content about Islam, the Quran or the Prophet, test data included."""
        blob = (read('frontends', 'learn', 'urdu-unit1.json') + json.dumps(self.U, ensure_ascii=False) + APP + CHECK + read('scripts', 'learn_walk.py') + read('frontends', 'learn', 'KNOWN-GAPS.md')).lower()
        for word in ('islam', 'muslim', 'quran', 'koran', 'qur', 'prophet', 'muhammad', 'mohammad', 'mosque', 'allah', 'pakistan', 'checked_by', 'whatsapp'):
            self.assertNotIn(word, blob, word)
        for src in (read('frontends', 'learn', 'urdu-unit1.json'), read('scripts', 'urdu_letters.py'), read('scripts', 'learn_walk.py'), read('frontends', 'learn', 'KNOWN-GAPS.md')):
            self.assertNotRegex(src, '[%s%s]' % (chr(0x2013), chr(0x2014)))  # no em or en dash

    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_page_scripts_parse_with_urdu(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for n, (src, page) in enumerate(((APP, 'app'), (CHECK, 'check'))):
                for k, js in enumerate(re.findall(r'<script>(.*?)</script>', learn_pack.fill(src, page, urdu=True), flags=re.S)):
                    f = os.path.join(tmp, 's%d-%d.js' % (n, k))
                    with open(f, 'w', encoding='utf8') as out:
                        out.write(js)
                    r = subprocess.run(['node', '--check', f], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr[:600])


if __name__ == '__main__':
    unittest.main()


# A small stand-in for the page (no browser): it runs the verifier page's two scripts in node with just enough of a
# document to catch what they write, opens one item as "Help check this" does (?item=), and prints the list's top and
# that item's inside as JSON.
CHECK_HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const [common, page, data, search] = JSON.parse(fs.readFileSync(0, 'utf8'));
function el() { return { innerHTML: '', textContent: '', value: '', firstChild: null, className: '', classList: { add() {}, contains() { return false; } },
  addEventListener() {}, setAttribute() {}, getAttribute() { return null; }, focus() {}, appendChild() {}, scrollIntoView() {},
  querySelector() { return el(); }, querySelectorAll() { return []; } }; }
const app = el(), els = {}, opened = {};
app.querySelectorAll = function (sel) {
  if (sel !== 'details.lc-item') return [];
  return [...this.innerHTML.matchAll(/data-id="([^"]*)"/g)].map(function (m) {
    const id = m[1].replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'), d = el(), body = el();
    d.getAttribute = function (a) { return a === 'data-id' ? id : null; };
    d.querySelector = function (s) { return s === '.lc-body' ? body : el(); };
    opened[id] = body;
    return d;
  });
};
const store = { getItem() { return null; }, setItem() {} };
const ctx = { console, setTimeout, JSON, encodeURIComponent, decodeURIComponent, localStorage: store, sessionStorage: store,
  navigator: {}, location: { search: search, hash: '' },
  document: { documentElement: el(), addEventListener() {}, querySelectorAll() { return []; }, createElement: el,
    getElementById(id) { return id === 'lc-data' ? { textContent: data } : id === 'lc-app' ? app : (els[id] = els[id] || el()); } } };
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(common, ctx);
vm.runInContext(page, ctx);
const want = decodeURIComponent((/[?&]item=([^&#]+)/.exec(search) || [])[1] || '');
process.stdout.write(JSON.stringify({ top: app.innerHTML, item: want && opened[want] ? opened[want].innerHTML : null }));
"""

# Urdu items as the build marks them (scripts/learn_pack.py, fill), made up here so the test needs no built Urdu text
FAKE_URDU = {
    'language': {'code': 'ur', 'name': {'en': 'Urdu', 'ja': 'ウルドゥー語'}, 'speech': 'ur-PK', 'direction': 'rtl'},
    'bible': {'credit': {'en': 'Test credit', 'ja': 'テスト'}, 'licence': 'CC BY-SA 4.0', 'licence_url': '../sources/', 'changes': {'en': 'Cut into pieces.', 'ja': '区切りました。'}},
    'roman': {'name': {'en': 'Roman Urdu', 'ja': 'ローマ字'}},
}
FAKE_UR_ITEM = {'id': 'ur-word:test', 'kind': 'word', 'where': {'en': 'Urdu reading, test', 'ja': 'ウルドゥー語：テスト'}, 'text': 'محبت', 'reading': '',
                'pronunciation': 'mahabbat', 'meaning': 'love', 'state': 'draft', 'lang': 'ur'}
TEST_FORM = {'form': 'https://docs.google.com/forms/d/e/TEST/viewform', 'entry': 'entry.111', 'lang': 'entry.222'}


@unittest.skipUnless(shutil.which('node'), 'node not installed')
class TestCheckerSafety(unittest.TestCase):
    """The verifier page sends a checker's mark through the site's feedback form (no sign-in) and, once check.json has one,
    a recording through a Google Form that makes Google ask for sign-in and records the address. For Urdu items the page
    shows the languages page's safety note above the ways to send, and offers the way with no sign-in first. For Japanese
    items nothing changes."""

    def run_page(self, urdu=True, voice=None, item=''):
        s = learn_pack.fill(CHECK, 'check', urdu=False)
        data = json.loads(re.search(r'<script id="lc-data" type="application/json">(.*?)</script>', s, flags=re.S).group(1).replace('<\\/', '</'))
        data['items'] = [i for i in data['items'] if not i.get('lang')]  # the Japanese items alone; the other courses are tried in TestOpenCourses
        data['courses'] = {}
        if urdu:
            data['courses'] = {'ur': dict(FAKE_URDU, safety=True, draft_note=None)}
            data['items'] = data['items'] + [FAKE_UR_ITEM]
        if voice is not None:
            data['voice'] = voice
        common, page = [js.replace('<\\/', '</') for js in re.findall(r'<script>(.*?)</script>', s, flags=re.S)]
        r = subprocess.run(['node', '-e', CHECK_HARNESS], input=json.dumps([common, page, json.dumps(data), '?item=' + item if item else '']),
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout)

    @staticmethod
    def with_form(en, ja=''):
        """This page also has a form for recordings, so its note names the form too; the site's other pages have only the
        Feedback button since 2026-12-23."""
        return (en.replace('do not use the feedback button', 'do not use the form or the feedback button'),
                ja.replace('「ご意見」のボタンを使わないで', 'フォームも「ご意見」のボタンも使わないで'))

    def note(self):
        """The two halves of the note, English and Japanese, as the languages page writes them."""
        page = read('frontends', 'home', 'languages.html')
        en, ja = [re.search(r'<div class="ows-note"><p><strong>(%s[^<]*)</strong>([^<]*)</p></div>' % k, page) for k in ('If being known', 'このことで')]
        return en.group(1), en.group(2).strip(), ja.group(1), ja.group(2).strip()

    def test_the_note_is_the_languages_page_wording(self):
        en1, en2, ja1, ja2 = self.note()
        en1, ja1 = self.with_form(en1, ja1)
        self.assertIn("danger: ['%s', '%s']" % (en1, ja1), CHECK)
        self.assertIn("dangerMore: ['%s', '%s']" % (en2, ja2), CHECK)
        self.assertIn('We do not publish where helpers live', en2)
        self.assertIn("'<div class=\"ows-note\" role=\"note\" data-danger><p><strong>' + T('danger') + '</strong> ' + T('dangerMore')", CHECK)  # the site's note part

    def test_urdu_items_show_the_note_above_the_ways_to_send_and_no_sign_in_comes_first(self):
        en1, en2 = self.note()[:2]
        en1 = self.with_form(en1)[0]
        for voice in ({'form': '', 'entry': '', 'lang': ''}, TEST_FORM):
            body = self.run_page(voice=voice, item=FAKE_UR_ITEM['id'])['item']
            self.assertIsNotNone(body)
            self.assertEqual(body.count('data-danger'), 1)
            self.assertIn(en1, body)
            self.assertIn(en2, body)
            order = [body.index(x) for x in ('data-danger', 'data-nosignin', 'data-send', 'data-copy')]
            self.assertEqual(order, sorted(order))  # the note, then the line on no sign-in, then send, then copy
            self.assertIn('needs no sign-in. Its email box is optional; leave it empty.', body)
            self.assertIn('Copy the text instead', body)
            if voice['form']:
                self.assertLess(body.index('data-copy'), body.index('Open the form for recordings'))  # the form only second
            else:
                self.assertNotIn('Open the form for recordings', body)

    def test_japanese_items_are_as_before(self):
        jp = DATA['items'][0]['id']
        for urdu in (True, False):
            body = self.run_page(urdu=urdu, item=jp)['item']
            self.assertIsNotNone(body)
            for needle in ('data-danger', 'data-nosignin', 'data-copy', self.note()[0], 'needs no sign-in'):
                self.assertNotIn(needle, body, (urdu, needle))
            self.assertIn('data-send', body)
        self.assertNotIn('data-danger', self.run_page(urdu=False)['top'])  # no Urdu in the list: the bar above "Send all" is as before
        top = self.run_page(urdu=True)['top']  # Urdu items in the list: the note is above "Send all", which sends them too
        self.assertLess(top.index('data-danger'), top.index('id="lc-all"'))
        self.assertNotIn('data-danger', self.run_page(urdu=True, item=jp)['top'])  # opened at a Japanese item, the top is as before too
        self.assertIn('data-danger', self.run_page(urdu=True, item=FAKE_UR_ITEM['id'])['top'])
        self.assertIn('id="lc-all-copy"', top)

    def test_the_form_opens_with_the_item_and_its_language_filled_in(self):
        jp = DATA['items'][0]['id']
        for item, lang in ((jp, DATA['language']['name']['en']), (FAKE_UR_ITEM['id'], 'Urdu')):
            body = self.run_page(voice=TEST_FORM, item=item)['item']
            href = re.search(r'href="([^"]*docs\.google\.com[^"]*)"', body).group(1).replace('&amp;', '&')
            self.assertEqual(href, TEST_FORM['form'] + '?usp=pp_url&entry.111=' + quote(item, safe='') + '&entry.222=' + quote(lang, safe=''))
        self.assertEqual(lang, 'Urdu')
        self.assertEqual(DATA['language']['name']['en'], 'Japanese')
        # empty keys: as today, no form button, the line that recordings are not open yet
        for voice in ({'form': '', 'entry': '', 'lang': ''}, {'form': '', 'entry': 'entry.111', 'lang': 'entry.222'}):
            body = self.run_page(voice=voice, item=jp)['item']
            self.assertNotIn('docs.google.com', body)
            self.assertIn('Sending recordings is not open yet', body)
        # a form with no question names opens plain; a name that is not entry.<digits> is left out
        body = self.run_page(voice={'form': TEST_FORM['form'], 'entry': '', 'lang': 'x'}, item=jp)['item']
        self.assertIn('href="%s"' % TEST_FORM['form'], body)

    def test_check_json_documents_its_keys_and_holds_no_address(self):
        conf = json.loads(read('frontends', 'learn', 'check.json'))
        self.assertEqual(set(conf), {'_readme', 'voice_form', 'item_entry', 'language_entry'})
        for k in ('voice_form', 'item_entry', 'language_entry'):
            self.assertIn(k, conf['_readme'])
        self.assertEqual((conf['voice_form'], conf['item_entry'], conf['language_entry']), ('', '', ''))  # no form exists yet
        self.assertEqual(learn_pack.fill(CHECK, 'check').count('"voice":{"form":"","entry":"","lang":""}'), 1)


class TestTranslatingIsHonest(unittest.TestCase):
    """The Translating screen shows the Kougo-yaku, a fixed text with no editors who take suggestions. It does not say a
    suggestion goes to the editors of the translation, who decide."""

    def pairs(self):
        return dict((k, (en, ja)) for k, en, ja in re.findall(r"(\w+): \[('(?:[^'\\]|\\.)*'), ('(?:[^'\\]|\\.)*')\]", APP))

    def test_the_old_promise_is_gone(self):
        p = self.pairs()
        screen = ' '.join(p['trLede'] + p['goes'] + p['trNot'])
        self.assertNotRegex(screen, r'(?i)editors?\b[^.]*\bdecide')
        for gone in ('翻訳の編集者', '編集者が決め', '決めるのは'):
            self.assertNotIn(gone, screen)
        self.assertNotRegex(APP, r'(?i)editors of (each|the) translation')
        self.assertIn('This is not a translation editor.', p['trNot'][0])  # this line stays: it is true

    def test_it_says_what_is_true(self):
        p = self.pairs()
        for needle in ('Kougo-yaku', 'practice answer'):
            self.assertIn(needle, p['trLede'][0])
        self.assertIn('口語訳', p['trLede'][1])
        self.assertIn('練習の答え', p['trLede'][1])
        self.assertIn('the people who maintain __NAME__', p['goes'][0])
        self.assertIn('is not changed', p['goes'][0])
        self.assertIn('__NAME_JA__の管理者', p['goes'][1])
        self.assertIn('口語訳そのものは', p['goes'][1])
        filled = learn_pack.fill(APP)
        self.assertIn('the people who maintain %s,' % learn_pack.NAME, filled)
        self.assertIn('%sの管理者' % learn_pack.NAME_JA, filled)


needs_jpnm = unittest.skipUnless(JPNM_BUILT, 'no built Freedom Bible text (frontends/workspace/data is not in git): run scripts/build_workspace.py')


class TestFreedomBible(unittest.TestCase):
    """Reading and Translating use the Freedom Bible (eBible.org jpnm, public domain), Kentaro's decision of 2026-12-08. Its
    verse text is read from the built text, never typed; its cards are a machine draft; the Kougo-yaku is off and says why."""

    def pairs(self):
        return dict((k, (en, ja)) for k, en, ja in re.findall(r"(\w+): \[('(?:[^'\\]|\\.)*'), ('(?:[^'\\]|\\.)*')\]", APP))

    @needs_jpnm
    def test_the_cards_join_into_the_source_verse_exactly(self):
        """The built text (frontends/workspace/data/t/jpnm), and, where the eBible.org USFM is here, the USFM read by the
        reader the workspace build uses (build_workspace.read_jpnm): the joined pieces equal both, character for character."""
        import build_workspace
        usfm = os.path.join(ROOT, 'data', 'raw', 'jpnm', 'usfm', '73-JHNjpnm.usfm')
        raw = {}
        if os.path.exists(usfm):
            from pathlib import Path
            nt, ot = build_workspace.read_jpnm(Path(usfm))
            raw = dict(nt, **ot)
        self.assertEqual([c['ref'] for c in JCARDS['cards']], [r[0] for r in learn_pack.READING + learn_pack.READING2 + learn_pack.READING3 + learn_pack.READING4 + learn_pack.READING5])  # the same four verses, in lesson order
        for c, v in zip(JCARDS['cards'], DATA['verses']):
            book, ch, n = c['ref'].split('.')
            built = ''.join(s[0] for s in json.loads(read('frontends', 'workspace', 'data', 't', 'jpnm', book, ch + '.json'))['v'][n])
            self.assertEqual(''.join(p['ja'] for p in c['pieces']), built, c['ref'])
            self.assertEqual(v['text'], built, c['ref'])
            if raw:
                osis = {'Psa': 'Ps'}.get(book, book) + c['ref'][len(book):]  # the USFM reader names Psalms by OSIS (Ps), the built text by Psa
                self.assertEqual(built, raw[osis], c['ref'])
        if not raw:
            print('test_learn: data/raw/jpnm is not here; compared with the built text only', file=sys.stderr)

    def test_the_card_file_is_a_machine_draft(self):
        self.assertIn('MACHINE-MADE DRAFT', JCARDS['about'])
        self.assertIn("There is no 'o' field", JCARDS['about'])
        for c in JCARDS['cards']:
            self.assertEqual(c['checked_by'], '', c['ref'])
            self.assertTrue(4 <= len(c['pieces']) <= 8, c['ref'])
            text = ''.join(p['ja'] for p in c['pieces'])
            for p in c['pieces']:
                self.assertEqual(set(p), {'ja', 'yomi', 'romaji', 'en'}, c['ref'])
                self.assertTrue(re.fullmatch('[぀-ゟ゠-ヿ・ー]+', p['yomi']), (c['ref'], p['yomi']))  # all kana, no punctuation
                self.assertTrue(re.fullmatch('[a-z ]+', p['romaji']), (c['ref'], p['romaji']))
                if re.search('[%s]' % learn_pack.KANJI, p['ja']):
                    self.assertIsNotNone(learn_pack.ruby(p['ja'], p['yomi']), (c['ref'], p['ja']))  # the reading fits the text
            for w in c['words']:
                self.assertIn(w['ja'], text, (c['ref'], w['ja']))  # a word is in its verse, so "fill the gap" can leave it out
                self.assertIsNotNone(learn_pack.ruby(w['ja'], w['yomi']) if re.search('[%s]' % learn_pack.KANJI, w['ja']) else True, w['ja'])
            self.assertTrue(c['hear']['en'] and c['hear']['ja'], c['ref'])
        words = [w['ja'] for c in JCARDS['cards'] for w in c['words']]
        self.assertEqual(len(words), len(set(words)))
        meanings = [w['en'] for c in JCARDS['cards'] for w in c['words']]
        self.assertEqual(len(meanings), len(set(meanings)))

    @needs_jpnm
    def test_every_jpnm_item_is_a_draft_with_its_own_id(self):
        self.assertEqual(DATA['bible']['id'], 'jpnm')
        self.assertEqual([v['ref'] for v in DATA['verses']], [r[0] for r in learn_pack.READING + learn_pack.READING2 + learn_pack.READING3 + learn_pack.READING4 + learn_pack.READING5])
        for v in DATA['verses']:
            self.assertEqual(v['state'], 'draft')
            self.assertTrue(v['id'].startswith('verse:jpnm:'))
            for x in v['pieces'] + v['words']:
                self.assertEqual(x['state'], 'draft', x['id'])
                self.assertIn('jpnm:', x['id'])
            self.assertTrue(all(p['pronunciation'] for p in v['pieces']))  # romaji for every piece, from the card
        jp = [i for i in DATA['items'] if 'jpnm:' in i['id']]
        self.assertEqual(len(jp), sum(1 + len(c['pieces']) + len(c['words']) for c in JCARDS['cards']))
        self.assertTrue(all(i['state'] == 'draft' and 'Freedom Bible' in i['where']['en'] for i in jp))
        self.assertFalse([i for i in DATA['items'] if i['kind'] in ('verse', 'piece', 'word') and 'jpnm:' not in i['id']])  # no Kougo-yaku item while it is off
        self.assertIn('eBible.org', DATA['bible']['credit']['en'])
        self.assertIn('public domain', DATA['bible']['credit']['en'])

    @needs_jpnm
    def test_onboarding_lists_the_freedom_bible_first_and_the_kougo_yaku_says_why_it_is_off(self):
        self.assertFalse(learn_pack.SHOW_KOUGO)
        b = DATA['bibles']
        self.assertEqual([x['id'] for x in b], ['jpnm', 'kougo', 'bungo'])
        self.assertTrue(b[0]['ready'])
        self.assertEqual(b[0]['note']['en'], 'Freedom Bible (フリーダム・バイブル): a modern Japanese translation in the public domain, still being revised by its translator.')
        self.assertTrue(b[0]['note']['ja'])
        self.assertFalse(b[1]['ready'])
        self.assertEqual(b[1]['note'], {'en': '口語訳 (Kougo-yaku, 1955): coming back once its readings are checked against the printed edition.',
                                        'ja': '口語訳（1955年）：読みがなを紙の版と照らし合わせたあとで、また使えるようにします。'})
        self.assertNotIn('jpnm', DATA)  # one Bible: nothing to switch between
        # the page starts a Japanese course with the Freedom Bible, and moves a saved Kougo-yaku choice that cannot be picked
        self.assertIn("var JDEF = BASE.jpnm || (BASE.bible && BASE.bible.id === 'jpnm') ? 'jpnm' : 'kougo';", APP)
        self.assertIn("bible: UR ? CUR.bibles[0].id : DATA.bible ? DATA.bible.id : JDEF", APP)
        self.assertIn("P.setup.bible = DATA.bible.id;", APP)
        self.assertIn("var to = 'jpnm:' + id;", APP)

    @needs_jpnm
    def test_the_kougo_yaku_still_builds_when_the_switch_is_on(self):
        self.assertEqual(KDATA['bible']['id'], 'kougo')
        self.assertEqual([v['id'] for v in KDATA['verses']], ['verse:' + r[0] for r in learn_pack.READING])
        self.assertEqual(KDATA['jpnm']['bible']['id'], 'jpnm')
        self.assertEqual([v['text'] for v in KDATA['jpnm']['verses']], [v['text'] for v in DATA['verses']])
        ids = [i['id'] for i in KDATA['items']]
        self.assertEqual(len(ids), len(set(ids)))  # the two Bibles' items never share an id
        self.assertEqual(KDATA['bibles'][1]['note']['en'], 'With word helps.')
        old = learn_pack.SHOW_KOUGO
        try:
            learn_pack.SHOW_KOUGO = True
            s = learn_pack.fill(APP)
            self.assertIn('"jpnm":{', s)
            self.assertEqual(re.findall(r'__[A-Z_]+__', s), [])
        finally:
            learn_pack.SHOW_KOUGO = old

    def test_translating_says_what_is_true_for_each_bible(self):
        p = self.pairs()
        en, ja = p['trLedeJ'][0] + ' ' + p['goesJ'][0], p['trLedeJ'][1] + p['goesJ'][1]
        for needle in ('Freedom Bible', 'draft', 'its translator still revises it', 'the people who maintain __NAME__', 'against the Greek or Hebrew', 'may pass good ones on to the translator', 'who chooses'):
            self.assertIn(needle, en)
        for needle in ('フリーダム・バイブル', '草案', '翻訳者がいまも改訂', '__NAME_JA__の管理者', 'ギリシア語やヘブライ語と照らして', '伝えることがあります', '翻訳者が判断します'):
            self.assertIn(needle, ja)
        for gone in ('practice answer', 'will be sent', 'will be used', 'we will'):
            self.assertNotIn(gone, en)
        self.assertNotRegex(en, r'(?i)editors?\b[^.]*\bdecide')
        for gone in ('翻訳の編集者', '編集者が決め', '決めるのは', '練習の答え'):
            self.assertNotIn(gone, ja)
        self.assertIn("T(JM ? 'trLedeJ' : 'trLede')", APP)
        self.assertIn("T(JM ? 'goesJ' : 'goes')", APP)
        self.assertIn('practice answer', p['trLede'][0])  # the Kougo-yaku keeps its text, for the day the switch is on

    def test_the_credit_is_on_every_freedom_bible_screen(self):
        p = self.pairs()
        self.assertIn('the Freedom Bible, from eBible.org, public domain', p['jpCredit'][0])
        self.assertNotIn('computer', p['jpCredit'][0])
        self.assertIn('フリーダム・バイブル（eBible.org、パブリックドメイン）', p['jpCredit'][1])
        self.assertIn("if (JM) return '<p class=\"lr-credit lr-small\" data-credit>' + T('jpCredit') + ' <a href", APP)
        self.assertIn("(UR || o.verse ? creditLine() : '')", APP)       # every Reading step
        self.assertIn("verse: true, steps: steps", APP)
        self.assertGreaterEqual(APP.count('creditLine()'), 8)            # the Reading list, the Translating list and verse, the end
        src = read('frontends', 'home', 'sources.html')
        self.assertIn('The learning app (Gospelingo) uses the Freedom Bible', src)
        self.assertIn(src[src.index('The learning app (Gospelingo) uses the Freedom Bible'):].split('</p>')[0], read('frontends', 'i18n', 'ja.json'))
        self.assertIn('learning app', read('SOURCES.md').split('フリーダム・バイブル (Freedom Bible')[1].split('\n')[0])

    def test_no_personal_name_in_the_freedom_bible_parts(self):
        """The card file names no person, and nothing the learner sees names the translator."""
        self.assertNotIn('Kentaro', json.dumps(JCARDS, ensure_ascii=False))
        self.assertNotIn('"name"', json.dumps(JCARDS['cards'], ensure_ascii=False))
        for src in (json.dumps(JCARDS, ensure_ascii=False), APP, CHECK, read('frontends', 'learn', 'KNOWN-GAPS.md'), json.dumps(DATA, ensure_ascii=False)):
            self.assertNotRegex(src, r'translator,? [A-Z][a-z]+ [A-Z][a-z]+')  # "the translator" is never followed by a name
            self.assertNotRegex(src, r'(?i)translator (Mr|Dr)\.?')


class TestOpeningLine(unittest.TestCase):
    """The opening line names no one language now that Urdu is offered too, and shows for every course."""

    def test_the_lede_is_language_neutral(self):
        en = re.search(r'<p class="([^"]*)ows-lede ows-en" data-ui="index:html.lede">(.*?)</p>', APP)  # data-ui: the line's name in ui-<code>.json
        ja = re.search(r'<p class="([^"]*)ows-lede ows-ja" lang="ja">(.*?)</p>', APP)
        self.assertEqual(en.group(2), 'Free Bible and gospel lessons to go with the language app or class you already use. A few minutes a day: read Scripture in the language you are learning, and practice talking about Jesus with a friend in it.')
        self.assertNotIn('Japanese', en.group(2))
        self.assertNotIn('日本', ja.group(2))
        self.assertIn('学んでいるほかの国の言葉で聖書を読み', ja.group(2))
        for m in (en, ja):
            self.assertNotIn('lr-jaonly', m.group(1))  # shown for the Urdu course too
        self.assertIn('Japanese came first, then Urdu, Spanish and Mandarin Chinese, and an English course for Japanese speakers.', APP)
        self.assertNotIn('Japanese friend', APP + read('scripts', 'build_site.py').split("'learn':")[1].split('\n')[0])


class TestLessonFirst(unittest.TestCase):
    """A first visit opens on a lesson, not on questions (UX findings, 2026-12-16). In a browser: scripts/learn_walk.py, first_visit."""

    def route(self):
        r = APP[APP.index('  function route() {'):]
        return r[:r.index('\n  }\n')]

    def test_a_first_visit_lands_on_the_first_lesson_with_no_setup_screen(self):
        r = self.route()
        self.assertIn("if (h === 'start') return onboard();", r)  # the setup screens open only where they are asked for
        self.assertEqual(r.count('onboard()'), 1)
        self.assertNotIn('!P.setup.minutes || h ===', r)  # nothing saved no longer means the setup screens
        first = r[r.index('if (!P.setup || !P.setup.minutes) {'):r.index("if (h === 'first')")]
        self.assertIn('if (firstVisit()) return;', first)  # the defaults are saved; true: the page loads again for another course
        self.assertIn("if (!h) h = 'first';", first)
        self.assertIn("if (h === 'first') return go(DATA.reading.concat(DATA.speaking).some(function (x) { return P.done[x.id]; }) ? '#home' : '#lesson/' + FIRST);", r)
        self.assertLess(r.index("if (h === 'start')"), r.index('firstVisit()'))

    def test_the_defaults_come_from_the_same_place_as_the_setup_screens(self):
        fv = APP[APP.index('  function firstVisit() {'):]
        fv = fv[:fv.index('\n  }\n')]
        self.assertIn('var ch = choices();', fv)
        self.assertIn('ch.pick.minutes = 5;', fv)
        self.assertIn('return ch.keep(true);', fv)
        ob = APP[APP.index('  function onboard() {'):APP.index('  /* ---------- home: the three tracks')]
        self.assertIn('var ch = choices(),', ob)
        self.assertIn('if (ch.keep()) return;', ob)
        for name in ('function fitLang()', 'function fitTo()', 'var from0 = '):  # written once, in choices()
            self.assertEqual(APP.count(name), 1, name)
            self.assertNotIn(name, ob)
        self.assertIn("if (auto) P.setup.auto = true; else keepSafe();", APP)
        self.assertIn("if (!kept) {", APP)  # nothing can be saved (private mode): no reload that would come back to the same place

    def test_minutes_a_day_is_asked_once_at_the_end_of_the_first_lesson(self):
        self.assertIn("      if (P.setup && P.setup.auto) askMinutes(app);\n", APP)
        ask = APP[APP.index('  function askMinutes(el) {'):]
        ask = ask[:ask.index('\n  }\n')]
        self.assertIn('delete P.setup.auto; save();', ask)  # once
        self.assertIn("T('q4')", ask)
        self.assertIn('[5, 10, 15]', ask)
        self.assertIn("P.setup.minutes = +b.getAttribute('data-v'); save();", ask)

    def test_one_change_link_in_the_lesson_bar_and_on_the_home(self):
        self.assertIn("function changeLink() { return '<a class=\"lr-link\" href=\"#start\">' + T('change') + '</a>'; }", APP)
        self.assertEqual(APP.count('changeLink()'), 3)  # written once, used in the lesson bar and on the home
        self.assertIn("T('leave') + '</a>' + scriptControl() + changeLink() + '</div>'", APP)
        self.assertIn("continueBlock() + '<p>' + changeLink() + '</p>'", APP)
        self.assertEqual(APP.count('href="#start"'), 1)

    def test_the_purpose_is_said_once_and_about_waits_behind_a_link(self):
        self.assertNotIn('purpose', APP.split('<script id="lr-data"')[1])  # not again inside the setup screens
        self.assertNotIn('s.lead', APP)
        for code in ('es', 'zh', 'fr'):
            self.assertNotIn('"index:purpose"', read('frontends', 'learn', 'ui-%s.json' % code))
        self.assertEqual(APP.count('unreached nations'), 1)  # the About text, closed until asked for
        self.assertIn('<details class="ows-more lr-chrome lr-jaonly" id="about">\n  <summary><span class="ows-en" data-ui="index:html.about">About</span><span class="ows-ja" lang="ja">このページについて</span></summary>', APP)
        self.assertNotIn('<details class="ows-more lr-chrome lr-jaonly" id="about" open', APP)
        self.assertIn("if (h === 'about') { var ab = document.getElementById('about'); if (ab) ab.open = true; }", APP)

    def test_a_language_is_named_once_when_both_names_are_the_same(self):
        self.assertIn("sub = (here.toLowerCase() !== name.own.toLowerCase() ? esc(here) : '') + (more || '');", APP)
        self.assertIn("'<b lang=\"' + esc(code) + '\" translate=\"no\">' + esc(name.own) + '</b>'", APP)  # the site's translation leaves a language's own name alone
        self.assertIn('h: langName(x.code, x.name) }; })', APP)
        self.assertNotIn("esc(x.name.own) + '</b><span class=\"lr-small\">' + esc(B(x.name))", APP)

    def test_a_build_the_verse_answer_is_read_from_the_tiles(self):
        # the tiles carry data-t; read from another attribute, every order question was judged wrong and no lesson could end
        self.assertIn("var got = [].map.call(ans.querySelectorAll('.ows-tile'), function (b) { return b.getAttribute('data-t'); });", APP)
        self.assertIn('class="ows-tile" data-t="', APP)


class TestSupplement(unittest.TestCase):
    """Gospelingo goes with the course a learner already uses (Kentaro, 2026-12-21: "gospelingo is christian supplement to
    duolingo"), and the first choice asks for a level (Hao Chen, Vine, 2026-12-17), on the same three stored values."""

    def test_the_home_screen_says_it_goes_with_another_course(self):
        self.assertIn("function duoLine() { return MX || UR ? '' :", APP)
        self.assertIn("'<p>' + changeLink() + '</p>' + duoLine() +", APP)
        self.assertIn('It does not teach the whole language.', APP)

    def test_the_level_question_keeps_the_script_values(self):
        self.assertIn("q2: ['How much Japanese do you know?', '日本語はどのくらい分かりますか？']", APP)
        self.assertIn("[['romaji', 'lvRomaji', 'lvRomajiD'], ['kana', 'lvKana', 'lvKanaD'], ['kanji', 'lvKanji', 'lvKanjiD']]", APP)
        self.assertIn("o('romaji', 'sRomaji') + o('kana', 'sKana') + o('kanji', 'sKanji')", APP)  # the lesson bar still names scripts
