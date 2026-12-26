"""Three more ways to practice a lesson (frontends/learn/play.js), used in a browser the way a learner uses them: find the
pairs, the verse from memory, and with a friend. Runs on the built site; without it, or without Playwright, only the text of the
file is read. Silent: scripts/quiet_browser.py.

    python3 -m unittest tests.test_learn_play
    LEARN_PLAY_ALL=1 python3 -m unittest tests.test_learn_play           every pair of languages and every lesson
    LEARN_PLAY_SHOTS=folder python3 -m unittest tests.test_learn_play    also saves pictures
"""
import functools, http.server, json, os, re, sys, threading, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
try:
    import quiet_browser
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

with open(os.path.join(ROOT, 'frontends', 'learn', 'play.js'), encoding='utf8') as f:
    PLAY = f.read()
SHOTS = os.environ.get('LEARN_PLAY_SHOTS', '')
BUILT = os.path.join(SITE, 'learn', 'index.html')
ready = sync_playwright and os.path.exists(BUILT) and 'owsLearnPlay' in open(BUILT, encoding='utf8').read()
LANGS = ('en', 'es', 'zh', 'ja', 'ur')
ALL = bool(os.environ.get('LEARN_PLAY_ALL'))  # every pair and every lesson: a few minutes; without it each language once on each side
PAIRS = [(f, t) for f in LANGS for t in LANGS if f != t] if ALL else [('en', 'ja'), ('es', 'ur'), ('zh', 'en'), ('ja', 'es'), ('ur', 'zh')]

ORDER_JS = '''() => {
  const D = JSON.parse(document.getElementById('lr-data').textContent);
  const tiles = [...document.querySelectorAll('#lr-pool .ows-tile')].map(b => b.dataset.t);
  const key = a => a.slice().sort().join('|');
  const cands = [];
  const vs = D.verses.concat(...Object.values(D.courses || {}).map(c => c.verses), ...Object.values((D.pairs || {}).verses || {}).map(o => Object.values(o)));
  vs.forEach(v => { const t = v.pieces.map(p => p.text); for (let i = 0; i + tiles.length <= t.length; i++) cands.push(t.slice(i, i + tiles.length)); });
  D.speaking.concat(...Object.values(D.courses || {}).map(c => c.speaking || [])).forEach(L => (L.phrases || []).forEach(p => p.parts && cands.push(p.parts.map(x => x[0]))));
  return cands.find(c => c.length === tiles.length && key(c) === key(tiles)) || null; }'''


class Text(unittest.TestCase):
    def test_no_pressure_no_outside_address_no_long_dash(self):
        self.assertNotRegex(PLAY, r'(?i)\bstreak|\bleague|leaderboard|\blives\b|\bXP\b|\bgems?\b|\bhearts?\b|hurry|time left|countdown|you lost|winner!')
        self.assertNotRegex(PLAY, r'https?://|fetch\(|XMLHttpRequest|sendBeacon|setInterval|setTimeout')  # nothing leaves the page, nothing runs against a clock
        self.assertNotRegex(PLAY, '[%s%s]' % (chr(0x2013), chr(0x2014)))
        self.assertNotRegex(PLAY, r'#[0-9a-fA-F]{6}\b')

    def test_every_line_in_two_languages_and_the_files_hold_the_others(self):
        table = PLAY[PLAY.index('  var S = {'):PLAY.index('\n  };')]
        keys = re.findall(r"(\w+): \['((?:[^'\\]|\\.)*)', '((?:[^'\\]|\\.)*)'\]", table)
        self.assertGreater(len(keys), 40)
        for k, en, ja in keys:
            self.assertRegex(ja, '[぀-ヿ一-鿿]', k)
            self.assertEqual(sorted(re.findall(r'\{\w+\}', en)), sorted(re.findall(r'\{\w+\}', ja)), k)
        for code in ('es', 'zh', 'fr'):
            with open(os.path.join(ROOT, 'frontends', 'learn', 'ui-%s.json' % code), encoding='utf8') as f:
                ui = json.load(f)['ui']
            self.assertEqual([k for k, _, _ in keys if not ui.get('play:' + k, ['', ''])[1]], [], code)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@unittest.skipUnless(ready, 'the built site or Playwright is not here')
class Play(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = 'http://127.0.0.1:%d/learn/' % cls.srv.server_address[1]
        cls.pw = sync_playwright().start()
        cls.browser = quiet_browser.launch(cls.pw)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.srv.shutdown(); cls.srv.server_close()

    def open(self, f, t, width=375, lang=None, done=True, motion='no-preference', script=None):
        """A page of the pair, with every lesson of its course done (done=True) as a learner's saved progress would say."""
        ctx = quiet_browser.quiet(self.browser.new_context(viewport={'width': width, 'height': 667 if width < 600 else 800}, reduced_motion=motion))
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        self.errors = []
        page.on('pageerror', lambda e: 'Transition was skipped' in str(e) or self.errors.append(str(e)))  # a test changes screens faster than their cross-fade: both screens are still drawn
        self.url = '%s?lang=%s&from=%s&to=%s' % (self.base, lang or (f if f != 'ur' else 'en'), f, t)
        page.goto(self.url + '#reading'); page.wait_for_selector('.ows-steps')
        self.ids = page.eval_on_selector_all('a.ows-step', "els => els.map(a => decodeURIComponent(a.getAttribute('href').replace('#lesson/', '')))")
        if done or script:
            page.evaluate("""([ids, script]) => { const p = JSON.parse(localStorage.getItem('ows-learn')); ids.forEach(i => p.done[i] = true); if (script) p.setup.script = script;
                delete p.setup.auto; localStorage.setItem('ows-learn', JSON.stringify(p)); }""", [self.ids if done else [], script])
            page.reload(); page.wait_for_selector('.ows-steps')
        return page

    def to(self, page, hash_):
        page.evaluate('h => { location.hash = h; }', hash_)
        page.wait_for_function("h => decodeURIComponent(location.hash) === '#' + h", arg=hash_)
        page.wait_for_timeout(120)

    def fits(self, page, where):
        w = page.evaluate('() => [document.documentElement.scrollWidth, innerWidth]')
        self.assertLessEqual(w[0], w[1] + 1, 'sideways scroll: ' + where)
        small = page.evaluate("() => [...document.querySelectorAll('#lr-app button, #lr-app a.ows-btn')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.height < 39.5 || r.width < 39.5); }).map(e => e.outerHTML.slice(0, 80))")
        self.assertEqual(small, [], 'a small target: ' + where)
        out = page.evaluate("() => [...document.querySelectorAll('.lr-pairs .ows-choice, .lr-memory > *, .lr-person')].filter(e => e.scrollWidth > e.clientWidth + 2 && e.clientWidth).length")
        self.assertEqual(out, 0, 'text wider than its box: ' + where)
        self.assertEqual(self.errors, [], where)

    def shot(self, page, name):
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            page.wait_for_timeout(350)
            page.screenshot(path=os.path.join(SHOTS, name + '.png'))

    def whole_verse(self, page):
        """The first lesson of the course that offers the verse from memory."""
        for i in self.ids:
            self.to(page, 'practice/' + i)
            if page.locator('#lr-app a[href="#memory/%s"]' % i).count():
                return i
        self.fail('no lesson offers the verse from memory')

    def play_pairs(self, page, wrong_first=False):
        ks = page.eval_on_selector_all('.lr-pairs [data-side="w"]', 'els => els.map(e => e.dataset.k)')
        self.assertGreaterEqual(len(ks), 3)
        self.assertEqual(len(set(page.eval_on_selector_all('.lr-pairs [data-side="m"]', 'els => els.map(e => e.innerText.trim().toLowerCase())'))), len(ks), 'two meanings are the same')
        cell = lambda side, k: page.locator('.lr-pairs [data-side="%s"][data-k="%s"]' % (side, k))
        if wrong_first:
            cell('w', ks[0]).click(); cell('m', ks[1]).click()
            self.assertEqual(page.locator('.lr-pairs .is-wrong').count(), 2)
            self.assertTrue(page.inner_text('#lp-say').strip())
        for k in ks:
            cell('w', k).click(); cell('m', k).click()
        self.assertEqual(page.locator('.lr-pairs .is-right').count(), 2 * len(ks))
        self.assertEqual(page.evaluate('() => document.activeElement.id'), 'lp-done')
        return ks

    def play_memory(self, page, lesson):
        """Four screens: nothing hidden, one half, the other half, all. What is hidden and shown is always the verse."""
        verse = page.evaluate("() => [...document.querySelectorAll('.lr-memory > *')].map(e => e.innerText).join('|')")
        n = page.locator('.lr-memory > *').count()
        counts = [page.locator('.lr-hid').count()]
        gone = []
        for _ in range(3):
            page.click('#lp-go'); page.wait_for_timeout(60)
            counts.append(page.locator('.lr-hid').count())
            gone.append(set(page.eval_on_selector_all('.lr-hid', 'els => els.map(e => +e.dataset.i)')))
            self.fits(page, 'memory ' + lesson)
        self.assertEqual(counts, [0, n // 2, n - n // 2, n])
        self.assertFalse(gone[0] & gone[1]); self.assertEqual(gone[0] | gone[1], gone[2])
        hid = page.locator('.lr-hid').first
        self.assertTrue(hid.get_attribute('aria-label'))
        self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.lr-hid-in')).visibility"), 'hidden')
        hid.focus(); page.keyboard.press('Enter')
        self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.lr-hid-in')).visibility"), 'visible')
        self.assertIsNone(hid.get_attribute('aria-label'))  # now the screen reader reads the words themselves
        page.evaluate("() => document.querySelectorAll('.lr-hid:not(.is-open)').forEach(b => b.click())")
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('.lr-memory > *')].map(e => e.innerText).join('|')"), verse)
        page.click('#lp-go'); page.wait_for_selector('#lp-again')

    def play_friend(self, page, lesson):
        page.click('#lp-go')
        n = 0
        while not page.query_selector('#lp-again'):
            n += 1
            self.assertLess(n, 60)
            if page.query_selector('#lp-ans'):
                self.assertEqual(page.inner_text('#lp-ans').strip(), '')  # the answer waits for the second person
                self.assertEqual(page.locator('.lr-person').count(), 2)
                page.click('#lp-go')
                self.assertTrue(page.inner_text('#lp-ans').strip())
            self.fits(page, 'friend ' + lesson)
            page.click('#lp-go'); page.wait_for_timeout(20)
        return n

    def test_the_pairs_of_languages_can_play_all_three(self):
        for f, t in PAIRS:
            with self.subTest(pair=f + '>' + t):
                page = self.open(f, t)
                i = self.whole_verse(page)
                self.fits(page, 'practice')
                self.to(page, 'memory/' + i); self.play_memory(page, i)
                self.to(page, 'friend/' + i); self.play_friend(page, i)
                self.to(page, 'pairs/' + i); self.fits(page, 'pairs'); self.play_pairs(page); self.fits(page, 'pairs, end')
                self.assertTrue(page.locator('[data-credit]').count(), 'the credit of the Bible text')

    def test_every_lesson_of_the_courses_with_their_own_units(self):
        """No lesson leads to an empty or broken screen: each way it offers opens, and the pairs never hold two alike."""
        for f, t in (('en', 'ja'), ('en', 'ur'), ('en', 'es'), ('en', 'zh'), ('ja', 'en'))[:None if ALL else 2]:
            page = self.open(f, t)
            page.set_default_timeout(5000)
            for i in self.ids:
                self.to(page, 'practice/' + i)
                ways = page.eval_on_selector_all('#lr-app .ows-step', "els => els.map(a => a.getAttribute('href').slice(1))")
                self.assertTrue(ways, i)
                for w in ways:
                    self.to(page, w)
                    self.assertTrue(page.query_selector('.lr-pairs, #lp-go'), w)
                    if page.query_selector('.lr-pairs'):
                        self.play_pairs(page)
                    self.fits(page, w)

    def test_urdu_runs_from_right_to_left(self):
        page = self.open('en', 'ur', script='urdu')
        script = page.evaluate("() => JSON.parse(document.getElementById('lr-data').textContent).courses.ur.scripts.map(s => s.id)")
        other = [s for s in script if s != 'roman'][0]
        page = self.open('en', 'ur', script=other)
        i = self.whole_verse(page)
        self.to(page, 'memory/' + i)
        self.assertEqual(page.get_attribute('.lr-memory', 'dir'), 'rtl')
        a = page.evaluate("() => [...document.querySelectorAll('.lr-memory > *')].slice(0, 2).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), r.left]; })")
        if a[0][0] == a[1][0]:
            self.assertLess(a[1][1], a[0][1])
        self.shot(page, 'memory-ur-375')

    def choices_of(self, page, lesson):
        """Plays a lesson to its end and gives every question answered by choosing: [question, [choice, ...], all the text on the screen]."""
        self.to(page, 'lesson/' + lesson)
        out = []
        for _ in range(150):
            page.wait_for_timeout(60)
            quiet_browser.card_seen(page)
            if not page.query_selector('#lr-go'):
                return out
            if quiet_browser.verse_alone(page):
                continue
            go = page.locator('#lr-go')
            if page.query_selector('#lr-pool'):
                want = page.evaluate(ORDER_JS)
                self.assertIsNotNone(want, 'the pieces of a verse are not known')  # none left: the answer is in, on to the next step
                for t in want:
                    page.evaluate("t => [...document.querySelectorAll('#lr-pool .ows-tile')].find(b => b.dataset.t === t).click()", t)
            elif page.query_selector('#lr-type'):
                self.skipTest('a typed answer in ' + lesson)
            elif page.query_selector('#lr-body .ows-choice'):
                out.append([page.inner_text('#lr-body .lr-q'), page.eval_on_selector_all('#lr-body .ows-choice', 'els => els.map(e => e.innerText.trim())'), page.inner_text('#lr-body')])
                page.locator('#lr-body .ows-choice').first.click()
                go.click(); page.wait_for_timeout(60)
            go.click()
        self.fail('the lesson does not end: ' + lesson)

    def test_the_choices_of_a_question_are_fair(self):
        """What an independent reader found on 2026-12-26: two choices with one meaning, a wrong word that fits, a quotation mark on the right verse only."""
        plain = lambda t: re.sub(r'\s*[(\uff08][^)\uff09]*[)\uff09]', '', t).strip().lower()
        for f, t, take in (('en', 'ur', lambda ids: ['ur-r1', 'ur-r2']), ('ja', 'en', lambda ids: ids[:3]), ('zh', 'en', lambda ids: ids[:3])):
          with self.subTest(pair=f + '>' + t):
            page = self.open(f, t, done=False)
            asked = [q for i in take(self.ids) for q in self.choices_of(page, i)]
            self.assertGreater(len(asked), 8, (f, t))
            for q, cs, seen in asked:
                self.assertEqual(len({plain(c) for c in cs}), len(cs), ('two choices mean the same', f, t, q, cs))
                self.assertFalse('one and only' in seen and 'gift' in [c.lower() for c in cs], ('a wrong word that fits', q, cs))
                for a, b in ('\u201c\u201d', '\u300c\u300d', '\u300e\u300f'):
                    self.assertFalse(any(c.count(a) != c.count(b) for c in cs), ('a loose quotation mark', q, cs))
            self.assertEqual(self.errors, [])

    def test_a_first_lesson_ends_with_the_ways_and_the_home_leads_to_them(self):
        page = self.open('es', 'en', done=False)
        self.assertEqual(page.locator('#lp-home').count(), 0)
        self.to(page, 'practice')
        self.assertTrue(page.locator('#lr-app h2').count()); self.assertEqual(page.locator('.ows-step').count(), 0)  # nothing done yet: one line, no list
        self.to(page, 'lesson/' + self.ids[0]); page.wait_for_selector('#lr-go')
        for _ in range(120):
            b = page.query_selector('#lr-go')
            if not b:
                break
            if page.query_selector('#lr-pool'):
                want = page.evaluate("""() => { const t = [...document.querySelectorAll('#lr-pool .ows-tile')].map(b => b.dataset.t), D = JSON.parse(document.getElementById('lr-data').textContent), v = D.pairs.verses.en['Gen.1.1'];
                    return v.pieces.map(p => p.text).filter(x => t.includes(x)); }""")
                for x in want:
                    page.locator('#lr-pool .ows-tile').filter(has_text=x).first.click()
                b.click()
            elif page.query_selector('#lr-body .ows-choice'):
                page.locator('#lr-body .ows-choice').first.click(); b.click()
            elif not b.is_enabled():  # a screen that waits for a tap of its own before it goes on
                page.locator('#lr-body button:not([data-say]):not([data-rec])').first.click(); continue
            if not page.query_selector('#lr-go'):
                break
            if not page.locator('#lr-go').is_enabled():
                continue
            page.wait_for_timeout(20 if page.query_selector('.ows-result') else 480)
            page.click('#lr-go'); page.wait_for_timeout(40)
        self.assertEqual(page.locator('#lp-offer a').count(), 3)
        self.assertTrue(page.evaluate("() => !!(document.getElementById('lp-offer').compareDocumentPosition(document.getElementById('lr-next-lesson')) & 4)"))
        self.shot(page, 'offer-es-375')
        self.to(page, 'home'); self.assertEqual(page.get_attribute('#lp-home', 'href'), '#practice')

    def test_a_wrong_pair_helps_and_costs_nothing(self):
        page = self.open('en', 'ja')
        self.to(page, 'pairs/' + self.ids[0])
        before = page.evaluate("() => localStorage.getItem('ows-learn')")
        self.play_pairs(page, wrong_first=True)
        self.assertEqual(page.locator('#lp-end .lr-piece').count(), 1)  # the word to look at again
        after = page.evaluate("() => localStorage.getItem('ows-learn')")
        self.assertEqual(json.loads(before)['items'], json.loads(after)['items'])  # the plan of the reviews is not touched
        self.assertEqual(len(json.loads(after)['days']), 1)
        page.click('#lp-again'); self.assertGreaterEqual(page.locator('.lr-pairs [data-side="w"]').count(), 3)

    def test_the_pairs_by_keyboard_alone(self):
        page = self.open('en', 'es')
        self.to(page, 'pairs/' + self.whole_verse(page))
        for k in page.eval_on_selector_all('.lr-pairs [data-side="w"]', 'els => els.map(e => e.dataset.k)'):
            for side in 'wm':
                for _ in range(60):
                    page.keyboard.press('Tab')
                    if page.evaluate("([s, k]) => document.activeElement.dataset.side === s && document.activeElement.dataset.k === k", [side, k]):
                        break
                    if page.evaluate("() => !document.activeElement.closest('#lr-app')"):
                        page.evaluate("() => { const h = document.querySelector('#lr-app h2'); h.focus(); }")
                page.keyboard.press('Space')
        self.assertTrue(page.query_selector('#lp-done'))

    def test_a_verse_said_from_memory_comes_back_another_day(self):
        page = self.open('en', 'ja')
        i = self.ids[0]
        self.to(page, 'memory/' + i)
        for _ in range(4):
            page.click('#lp-go'); page.wait_for_timeout(40)
        s = page.evaluate("i => JSON.parse(localStorage.getItem('ows-learn')).items['memory:' + i]", i)
        self.assertGreater(s['due'], page.evaluate('() => Date.now()'))
        self.to(page, 'home'); self.assertEqual(page.locator('a[href^="#memory/"]').count(), 0)
        page.evaluate("i => { const p = JSON.parse(localStorage.getItem('ows-learn')); p.items['memory:' + i].due = 1; localStorage.setItem('ows-learn', JSON.stringify(p)); }", i)
        page.reload(); page.wait_for_selector('#lp-home')
        self.assertEqual(page.locator('a[href="#memory/%s"]' % i).count(), 1)
        self.assertEqual(page.locator('a[href="#review"]').count(), 0)  # it is not mixed into the review of words
        self.assertEqual(self.errors, [])

    def test_the_script_changes_and_the_place_is_kept(self):
        page = self.open('en', 'ja')
        self.to(page, 'memory/' + self.ids[0])
        page.click('#lp-go'); page.wait_for_timeout(40)
        n = page.locator('.lr-hid').count()
        page.select_option('#lr-script', 'kanji'); page.wait_for_timeout(60)
        self.assertEqual(page.locator('.lr-hid').count(), n); self.assertGreater(page.locator('.lr-memory ruby').count(), 0)
        self.to(page, 'pairs/' + self.ids[0])
        k = page.get_attribute('.lr-pairs [data-side="w"]', 'data-k')
        page.click('.lr-pairs [data-side="w"][data-k="%s"]' % k); page.click('.lr-pairs [data-side="m"][data-k="%s"]' % k)
        page.select_option('#lr-script', 'romaji'); page.wait_for_timeout(60)
        self.assertEqual(page.locator('.lr-pairs .is-right').count(), 2)

    def test_a_conversation_and_a_change_of_parts(self):
        page = self.open('en', 'ja')
        self.to(page, 'friend/hello')
        self.assertEqual(page.locator('[data-credit]').count(), 0)  # phrases are not Bible text
        self.shot(page, 'friend-start-375')
        self.assertEqual(self.play_friend(page, 'hello'), 9)  # four turns, the change of parts, four turns

    def test_no_sound_without_a_tap(self):
        page = self.open('en', 'ja')
        page.evaluate('() => { window.__spoken.length = 0; }')
        for w in ('pairs/', 'memory/', 'friend/'):
            self.to(page, w + self.ids[0]); page.wait_for_timeout(400)
        self.assertEqual(page.evaluate('() => window.__spoken.length'), 0)

    def test_offline_and_an_address_that_is_not_there(self):
        page = self.open('en', 'es')
        i = self.whole_verse(page)
        page.context.set_offline(True)
        for w in ('pairs/', 'memory/', 'friend/'):
            self.to(page, w + i); self.assertTrue(page.query_selector('.lr-pairs, #lp-go'), w)
        self.to(page, 'memory/not-a-lesson'); self.assertTrue(page.query_selector('.ows-steps'))
        self.assertEqual(self.errors, [])

    def test_wide_screen_dark_larger_text_and_less_motion(self):
        for f, t in (('en', 'ja'), ('en', 'ur'), ('zh', 'es'), ('ja', 'zh')):
            page = self.open(f, t, width=1280, motion='reduce')
            page.emulate_media(color_scheme='dark', reduced_motion='reduce')
            i = self.whole_verse(page)
            for w in ('pairs/', 'memory/', 'friend/'):
                self.to(page, w + i); self.fits(page, '1280 %s %s>%s' % (w, f, t))
            page.set_viewport_size({'width': 320, 'height': 640})
            page.click('[data-ows-control="big"]'); page.wait_for_timeout(100)
            for w in ('pairs/', 'memory/', 'friend/'):
                self.to(page, w + i); self.fits(page, '320, larger text %s %s>%s' % (w, f, t))


if __name__ == '__main__':
    unittest.main()
