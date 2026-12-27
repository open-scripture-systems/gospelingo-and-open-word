"""Walk of mix and match on /learn/ (scripts/learn_pairs.py): python3 scripts/learn_walk_pairs.py BASE_URL OUTDIR

Five pairs at 390 and 1440 wide: Spanish to English, Chinese to English, Japanese to Spanish and Japanese to Chinese (verse units, no course of
their own) and English to Japanese (the Japanese course, unchanged). Each opens from its address (?from=..&to=..), shows the
two Bibles' credits on every step, finishes its first lesson and keeps the pair in the address and in the saved choices.
Then the picker ("I speak", "I want to learn") and an old saved choice with no pair in it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from quiet_browser import card_seen, launch, quiet, verse_alone
_a = sys.argv; sys.argv = [_a[0], _a[1], _a[2] + '/lw', 'none']
import learn_walk
sys.argv = _a
# the right order of the tiles on the screen: the pieces of a verse in any Bible of the pairs, or of a course
ORDER_JS = '''() => {
  const D = JSON.parse(document.getElementById('lr-data').textContent);
  const tiles = [...document.querySelectorAll('#lr-pool .ows-tile')].map(b => b.dataset.t);
  const key = a => a.slice().sort().join('|');
  const cands = [];
  const vs = D.verses.concat(...Object.values(D.courses || {}).map(c => c.verses), ...Object.values((D.pairs || {}).verses || {}).map(o => Object.values(o)));
  vs.forEach(v => { const t = v.pieces.map(p => p.text); for (let i = 0; i + tiles.length <= t.length; i++) cands.push(t.slice(i, i + tiles.length)); });
  D.speaking.concat(...Object.values(D.courses || {}).map(c => c.speaking || [])).forEach(L => (L.phrases || []).forEach(p => p.parts && cands.push(p.parts.map(x => x[0]))));
  return cands.find(c => c.length === tiles.length && key(c) === key(tiles)) || null; }'''
BASE = sys.argv[1].rstrip('/'); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); ok = True


# a tile or a piece shows the words it stands for (2026-12-24: "In the beginning" stood on the page as 初めに)
SHOWN = """() => [...document.querySelectorAll('#lr-body [data-t], #lr-body .lr-piece[data-say]')].filter(b => {
  const w = b.querySelector('.lr-co, .lr-ur'), t = b.dataset.t || b.dataset.say;
  return w && /^[\\x20-\\x7e‘’“”]+$/.test(t) && w.textContent.trim() !== t.trim(); }).map(b => b.dataset.t || b.dataset.say)"""


def check(c, m):
    global ok
    print(('ok   ' if c else 'FAIL ') + m, flush=True)
    ok = ok and c


# (from, to, first lesson, credit words that must be on every step, a word of the target verse, a word of the help verse)
PAIRS = [('es', 'en', 'read-mx-es-en-Gen.1.1', ('Berean Standard Bible', 'Palabra de Dios para ti'), 'In the beginning', 'principio'),
         ('zh', 'en', 'read-mx-zh-en-Gen.1.1', ('Berean Standard Bible', 'Biblica'), 'In the beginning', '上帝创造了天地'),
         ('ja', 'es', 'read-mx-ja-es-Gen.1.1', ('Palabra de Dios para ti', 'Freedom Bible'), 'principio', '神は天と地を創造された'),
         ('ja', 'zh', 'read-mx-ja-zh-Gen.1.1', ('Biblica', 'Freedom Bible'), '上帝创造了天地', '神は天と地を創造された'),
         ('en', 'ja', 'read-Gen.1.1', (), '', '')]
with sync_playwright() as pw:
    b = launch(pw)
    for w in (390, 1440):
        for f, t, first, credits, tword, hword in PAIRS:
            tag = '%s-%s-%d' % (f, t, w)
            p = quiet(b.new_context(viewport={'width': w, 'height': 900})).new_page(); p.set_default_timeout(10000)
            errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
            p.goto(BASE + '/learn/?from=%s&to=%s' % (f, t)); p.wait_for_timeout(1500)
            st = p.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup")
            check(st['from'] == f and st['to'] == t, '%s: the address chose the pair: %s' % (tag, st))
            p.goto(BASE + '/learn/?from=%s&to=%s#reading' % (f, t)); p.wait_for_selector('.ows-steps')
            heads = p.locator('#lr-app h3').all_inner_texts()
            check(len(heads) >= 5, '%s: five units: %s' % (tag, heads[:2]))
            if t != 'ja' or f != 'en':
                txt = p.inner_text('#lr-app')
                check('More units are coming for this pair.' in txt, '%s: one line says more units are coming' % tag)
                check(all(c in txt for c in credits), '%s: both Bibles credited on the unit list' % tag)
            p.screenshot(path=os.path.join(OUT, '%s-units.png' % tag), full_page=True)
            p.goto(BASE + '/learn/?from=%s&to=%s#lesson/%s' % (f, t, first)); p.wait_for_selector('#lr-go'); p.wait_for_timeout(1500)
            body = p.inner_text('#lr-app')
            if tword:
                check(tword in body and hword in body, '%s: first step shows the target verse and the help verse' % tag)
            check(p.evaluate('document.documentElement.scrollWidth <= innerWidth'), '%s: no sideways scroll on the first step' % tag)
            p.screenshot(path=os.path.join(OUT, '%s-step1.png' % tag), full_page=True)
            steps, kinds, missing = 0, set(), []
            for i in range(80):
                p.wait_for_timeout(120)
                off = p.evaluate(SHOWN)
                check(not off, '%s: a piece shows other words than it stands for: %s' % (tag, off)) if off else None
                if not p.query_selector('#lr-go'):
                    break
                steps += 1
                txt = p.inner_text('#lr-app')
                if credits and not all(c in txt for c in credits):
                    missing.append(steps)
                if credits and p.query_selector('.lr-pieces'):  # the verse in pieces: the learner's own Bible's words beside them
                    kinds.add('pieces')
                    n = p.locator('.lr-pieces .lr-piece > span[lang="%s"]' % f).count()
                    check(n >= 2, '%s: %d pieces show the words of the learner\'s Bible' % (tag, n))
                    check(p.evaluate('document.documentElement.scrollWidth <= innerWidth'), '%s: no sideways scroll on the pieces' % tag)
                    p.screenshot(path=os.path.join(OUT, '%s-pieces.png' % tag), full_page=True)
                if verse_alone(p):
                    kinds.add('alone'); continue
                if p.query_selector('#lr-body .lr-gap'):
                    kinds.add('gap')
                if p.query_selector('#lr-pool'):
                    kinds.add('build')
                    if 'shot' not in kinds:
                        kinds.add('shot'); p.screenshot(path=os.path.join(OUT, '%s-build.png' % tag), full_page=True)
                    order = p.evaluate(ORDER_JS) or []
                    for x in order:
                        p.click('#lr-pool .ows-tile[data-t="%s"]' % x.replace('"', '\\"'))
                elif p.query_selector('#lr-body .ows-choice'):
                    kinds.add('choice')
                    p.click('#lr-body .ows-choice')
                elif p.query_selector('#lr-body input'):
                    kinds.add('type')
                    p.fill('#lr-body input', 'a')   # a wrong answer is enough to go on
                btn = p.query_selector('#lr-go')
                if btn.is_disabled():
                    break
                card_seen(p); btn.click(); p.wait_for_timeout(100)
                if p.query_selector('#lr-result .ows-result'):
                    p.click('#lr-go')
            done = p.evaluate("id => JSON.parse(localStorage.getItem('ows-learn')).done[id] === true", first)
            check(done, '%s: first lesson finished (%d steps, %s)' % (tag, steps, sorted(kinds)))
            if credits:
                # in a first lesson every word met stands in the verse, so no blank could have a known wrong choice (gapOr); learn_walk_more.py sees the blanks
                check('gap' not in kinds and 'pieces' in kinds, '%s: no word is blanked in a first lesson, and the pieces were shown' % tag)
            check(not missing, '%s: both credits on every step %s' % (tag, missing[:5]))
            p.screenshot(path=os.path.join(OUT, '%s-end.png' % tag), full_page=True)
            check(('from=%s' % f) in p.url and ('to=%s' % t) in p.url, '%s: the pair stays in the address: %s' % (tag, p.url.split('/learn/')[-1]))
            if t != 'ja' or f != 'en':
                p.goto(BASE + '/learn/?from=%s&to=%s#credit' % (f, t)); p.wait_for_function("() => document.querySelector('#lr-app h2') && /licence/.test(document.querySelector('#lr-app h2').textContent)")   # the lesson has a credit line too: wait for the credit screen
                full = p.inner_text('#lr-app')
                if f == 'zh':
                    check('The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible.' in full and 'Copyright © 1979, 2005, 2007, 2011, 2022 by Biblica, Inc.' in full,
                          '%s: the full credit carries Biblica\'s required lines' % tag)
                p.screenshot(path=os.path.join(OUT, '%s-credit.png' % tag), full_page=True)
            check(not errs, '%s: no page errors %s' % (tag, errs[:2]))
            p.close()
        # the picker: every language on "I speak", every other one on "I want to learn"
        p = quiet(b.new_context(viewport={'width': w, 'height': 900})).new_page(); p.set_default_timeout(10000)
        p.goto(BASE + '/learn/#start'); p.wait_for_selector('#lr-app .ows-choice')
        a = p.eval_on_selector_all('#lr-app .ows-choice', 'els => els.map(e => e.dataset.v)')
        check(a == ['en', 'ja', 'es', 'zh', 'ur', 'screens:fr'], '%d: I speak lists %s' % (w, a))
        p.click('#lr-app .ows-choice[data-v="es"]'); p.click('#lr-next'); p.wait_for_timeout(200)
        a = p.eval_on_selector_all('#lr-app .ows-choice', 'els => els.map(e => e.dataset.v)')
        check(a == ['en', 'ja', 'zh', 'ur'] and p.inner_text('#lr-app h2').strip(), '%d: I want to learn lists %s' % (w, a))
        p.screenshot(path=os.path.join(OUT, 'picker-%d.png' % w), full_page=True)
        p.click('#lr-app .ows-choice[data-v="ja"]')
        for _ in range(5):
            if not p.query_selector('#lr-next'):
                break
            p.click('#lr-next'); p.wait_for_timeout(400)
        p.wait_for_timeout(2000)
        st = p.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup")
        check(st['from'] == 'es' and st['to'] == 'ja' and st['lang'] == 'mx' and 'from=es&to=ja' in p.url and 'read-mx-es-ja-Gen.1.1' in p.url, '%d: the picker opened Spanish to Japanese: %s' % (w, p.url.split('/learn/')[-1]))
        p.close()
        # an old saved choice (before pairs: no from or to) still opens its course
        p = quiet(b.new_context(viewport={'width': w, 'height': 900})).new_page(); p.set_default_timeout(10000)
        p.goto(BASE + '/learn/sw.js')  # a page of the same site without the app, which would save its own choice over this one
        p.evaluate("() => localStorage.setItem('ows-learn', JSON.stringify({v: 1, setup: {lang: 'es', minutes: 10, script: 'latin', bible: 'pdt'}, done: {}, items: {}, days: {}, time: {d: '', ms: 0}, notes: {}}))")
        p.goto(BASE + '/learn/#reading'); p.reload(); p.wait_for_selector('.ows-steps')
        steps = p.eval_on_selector_all('.ows-step', 'els => els.map(e => e.getAttribute("href"))')
        check(steps and steps[0] == '#lesson/es-r1' and all('mx-' not in s or 'mx-en-es-' in s for s in steps) and 'from=en&to=es' in p.url, '%d: an old saved Spanish choice opens the Spanish course: %s %s' % (w, steps[:1], p.url.split('/learn/')[-1]))
        p.goto(BASE + '/learn/#lesson/' + steps[0][len('#lesson/'):]); p.wait_for_selector('#lr-go')
        check(True, '%d: an old lesson address opens' % w)
        p.screenshot(path=os.path.join(OUT, 'old-course-%d.png' % w), full_page=True)
        p.close()
    b.close()
print('ALL OK' if ok else 'SOME FAILED')
sys.exit(0 if ok else 1)
