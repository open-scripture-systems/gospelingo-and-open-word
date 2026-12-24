"""Walk of the verses behind the hand-cut Spanish and Chinese lessons on /learn/: python3 scripts/learn_walk_more.py BASE_URL OUTDIR

A learner who was here before comes back: two hand-cut lessons done, two words on the review ladder, one phrase note. All of it
is still there, the next lesson is still the next hand-cut one, and the 19 other verses stand behind the eight lessons. Then two
of those verses are taken to the end, at 390 and 1440 wide; Chinese in each of its three scripts."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from quiet_browser import card_seen, launch, quiet, verse_alone
BASE = sys.argv[1].rstrip('/'); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); ok = True
ORDER_JS = '''() => {
  const D = JSON.parse(document.getElementById('lr-data').textContent), key = a => a.slice().sort().join('|');
  const tiles = [...document.querySelectorAll('#lr-pool .ows-tile')].map(b => b.dataset.t), cands = [];
  Object.values(D.pairs.verses).forEach(o => Object.values(o).forEach(v => { const t = v.pieces.map(p => p.text); for (let i = 0; i + tiles.length <= t.length; i++) cands.push(t.slice(i, i + tiles.length)); }));
  return cands.find(c => c.length === tiles.length && key(c) === key(tiles)) || null; }'''


def check(c, m):
    global ok
    print(('ok   ' if c else 'FAIL ') + m, flush=True)
    ok = ok and bool(c)


with sync_playwright() as pw:
    b = launch(pw)
    for w in (390, 1440):
        for code, script in (('es', 'latin'), ('zh', 'roman'), ('zh', 'hanzi'), ('zh', 'hant')):
            tag = '%s-%s-%d' % (code, script, w)
            p = quiet(b.new_context(viewport={'width': w, 'height': 900})).new_page(); p.set_default_timeout(10000)
            errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
            p.goto(BASE + '/learn/?lang=en#home'); p.wait_for_timeout(800)
            ids = p.evaluate("c => JSON.parse(document.getElementById('lr-data').textContent).courses[c].words.slice(0, 2).map(w => w.id)", code)
            now = int(time.time() * 1000)
            old = {'v': 1, 'setup': {'from': 'en', 'to': code, 'lang': code, 'script': script, 'bible': 'pdt' if code == 'es' else 'ccb', 'minutes': 10, 'naskh': False},
                   'done': {code + '-r1': True, code + '-r2': True}, 'items': {i: {'step': 2, 'due': now + 9 * 86400000} for i in ids},
                   'days': {'2026-12-20': 1}, 'time': {'d': '', 'ms': 0}, 'notes': {'piece:%s:Jhn.3.16:1' % code: 'my note'}}
            p.evaluate("s => localStorage.setItem('ows-learn', JSON.stringify(s))", old)
            p.goto('about:blank'); p.goto(BASE + '/learn/?lang=en&from=en&to=%s#home' % code); p.wait_for_selector('.ows-tracks')
            check(p.locator('#lr-continue').get_attribute('href') == '#lesson/%s-r3' % code, '%s: goes on with the next hand-cut lesson' % tag)
            p.goto(BASE + '/learn/?lang=en&from=en&to=%s#reading' % code); p.wait_for_selector('.ows-steps')
            hrefs = p.eval_on_selector_all('#lr-app .ows-step', 'els => els.map(e => e.getAttribute("href"))')
            check(hrefs[:8] == ['#lesson/%s-r%d' % (code, n) for n in range(1, 9)] and len(hrefs) == 27 and not any('Jhn.3.1' in h for h in hrefs), '%s: 8 hand-cut lessons, then 19 verses (%d)' % (tag, len(hrefs)))
            check(p.locator('#lr-app .ows-step.is-done').count() == 2, '%s: the two lessons are still done' % tag)
            check('More verses' in p.inner_text('#lr-app') and p.locator('#lr-app .ows-state').count() == 0, '%s: the verses behind are headed More verses, with no mark on the list' % tag)
            check(p.evaluate('document.documentElement.scrollWidth <= innerWidth'), '%s: no sideways scroll on the list' % tag)
            p.screenshot(path=os.path.join(OUT, tag + '-list.png'), full_page=True)
            for ref in ('Gen.1.1', 'Mat.28.19'):
                lid = 'read-mx-en-%s-%s' % (code, ref)
                p.goto(BASE + '/learn/?lang=en&from=en&to=%s#lesson/%s' % (code, lid)); p.wait_for_selector('#lr-go'); p.wait_for_timeout(1700)
                kinds, blank = set(), 0
                for i in range(90):
                    p.wait_for_timeout(100)
                    if not p.query_selector('#lr-go'):
                        break
                    if not p.locator('#lr-app [data-credit]').count():
                        check(False, '%s %s: a step has no credit' % (tag, ref))
                    if not p.evaluate('document.documentElement.scrollWidth <= innerWidth'):
                        check(False, '%s %s: sideways scroll on step %d' % (tag, ref, i))
                    if p.query_selector('.lr-pieces'):
                        kinds.add('pieces'); p.screenshot(path=os.path.join(OUT, '%s-%s-pieces.png' % (tag, ref)), full_page=True)
                        check(p.locator('.lr-piece > span[lang="en"]').count() >= 2, '%s %s: English words beside the pieces' % (tag, ref))
                        if code == 'zh':
                            check(p.locator('.lr-piece .lr-roman').count() == p.locator('.lr-piece').count(), '%s %s: pinyin on every piece' % (tag, ref))
                    if verse_alone(p):
                        kinds.add('alone'); continue
                    if p.query_selector('#lr-body .lr-gap'):
                        if 'gap' not in kinds: p.screenshot(path=os.path.join(OUT, '%s-%s-gap.png' % (tag, ref)), full_page=True)
                        kinds.add('gap')
                    if p.query_selector('#lr-pool'):
                        kinds.add('build')
                        for x in p.evaluate(ORDER_JS) or []:
                            p.click('#lr-pool .ows-tile[data-t="%s"]' % x.replace('"', '\\"'))
                    elif p.query_selector('#lr-body .ows-choice'):
                        n = p.locator('#lr-body .ows-choice').count()
                        if n < 2: blank += 1
                        kinds.add('choice'); p.click('#lr-body .ows-choice')
                    btn = p.query_selector('#lr-go')
                    if btn.is_disabled():
                        break
                    card_seen(p); btn.click(); p.wait_for_timeout(80)
                    if p.query_selector('#lr-result .ows-result'):
                        p.click('#lr-go')
                check({'pieces', 'build', 'choice'} | ({'gap'} if ref != 'Gen.1.1' else set()) <= kinds and not blank, '%s %s: every kind of step (%s)' % (tag, ref, sorted(kinds)))
                check(p.evaluate("id => JSON.parse(localStorage.getItem('ows-learn')).done[id] === true", lid), '%s %s: finished' % (tag, ref))
            st = json.loads(p.evaluate("() => localStorage.getItem('ows-learn')"))
            check(all(st['done'].get(k) for k in old['done']) and all(st['items'].get(i) == old['items'][i] for i in ids) and st['notes'] == old['notes'] and st['setup']['lang'] == code and st['setup']['script'] == script,
                  '%s: the old progress, words, notes and choices are as they were' % tag)
            p.goto(BASE + '/learn/?lang=en&from=en&to=%s#credit' % code); p.wait_for_function("() => document.querySelector('#lr-app h2') && /licence/.test(document.querySelector('#lr-app h2').textContent)")
            t = p.inner_text('#lr-app')
            check('bcv-commons' in t and 'Berean' in t, '%s: the credit screen names the word links and the English Bible' % tag)
            check(not errs, '%s: no page errors %s' % (tag, errs[:2]))
            p.close()
    b.close()
print('ALL OK' if ok else 'FAILED'); sys.exit(0 if ok else 1)
