"""Walk of the English course for Japanese speakers (the en-from-ja pair): python3 scripts/learn_walk_en_ja.py BASE_URL OUTDIR
The first screen of the choices (#start; a first visit opens a lesson, not the choices) asks "I speak", choosing 日本語 turns the site Japanese, English is the only course offered, with no label;
lessons, speaking with its conversation, the five units and the review page are walked at 375 and 1280 wide."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from quiet_browser import launch, quiet
_a = sys.argv; sys.argv = [_a[0], _a[1], _a[2] + '/lw', 'none']
import learn_walk
sys.argv = _a
BASE = sys.argv[1].rstrip('/'); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); ok = True
def check(c, m):
    global ok; print(('ok   ' if c else 'FAIL ') + m, flush=True); ok = ok and c
with sync_playwright() as pw:
    b = launch(pw)
    for w in (375, 1280):
        p = quiet(b.new_context(viewport={'width': w, 'height': 800})).new_page(); p.set_default_timeout(10000)
        errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
        p.goto(BASE + '/learn/#start'); p.wait_for_selector('#lr-app .ows-choice')
        opts = p.eval_on_selector_all('#lr-app .ows-choice', 'els => els.map(e => e.dataset.v)')
        check(opts[:2] == ['en', 'ja'], '%d: first screen asks I speak: %s' % (w, opts))  # then every other language with a Bible here
        p.screenshot(path=os.path.join(OUT, 'speak-%d.png' % w), full_page=True)
        p.click('#lr-app .ows-choice[data-v="ja"]'); p.wait_for_timeout(2500); p.wait_for_selector('#lr-app .ows-choice')
        check(p.evaluate("document.documentElement.classList.contains('owsja')"), '%d: the interface turned Japanese' % w)
        opts = p.eval_on_selector_all('#lr-app .ows-choice', 'els => els.map(e => e.dataset.v)')
        check(opts[:2] == ['en', 'ja'] and p.locator('#lr-app .ows-choice[data-v="ja"]').get_attribute('aria-pressed') == 'true', '%d: back on I speak, 日本語 chosen: %s' % (w, opts))
        p.click('#lr-next'); p.wait_for_timeout(300)
        opts = p.eval_on_selector_all('#lr-app .ows-choice', 'els => els.map(e => e.dataset.v)')
        txt = p.inner_text('#lr-app .ows-choice[data-v="en"]') if opts else ''
        check(opts[:1] == ['en'] and 'ja' not in opts and '下書き' not in txt and '訂正歓迎' not in txt, '%d: I want to learn lists English first, with no label, and not Japanese: %s %s' % (w, opts, txt.replace('\n', ' ')[:60]))
        check(p.locator('#lr-urline').count() == 0, '%d: no note under the choice' % w)
        p.screenshot(path=os.path.join(OUT, 'learn-%d.png' % w), full_page=True)
        for _ in range(5):
            if not p.query_selector('#lr-next'): break
            p.click('#lr-next'); p.wait_for_timeout(400)
        p.wait_for_selector('#lr-go'); p.wait_for_timeout(1800)
        st = p.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup")
        check(st.get('from') == 'ja' and st.get('lang') == 'en' and 'read-en-Gen.1.1' in p.url, '%d: setup %s, first lesson %s' % (w, st, p.url.split('#')[-1]))
        check(p.locator('[data-urflag]').count() == 0 and '下書き' not in p.inner_text('#lr-app'), '%d: no Draft label in the lesson' % w)
        check(p.locator('#lr-body [lang="ja"]').count() >= 1 and p.locator('#lr-body .lr-en[lang="en"]').count() == 0, '%d: the meaning is tagged Japanese' % w)
        p.screenshot(path=os.path.join(OUT, 'lesson-%d.png' % w), full_page=True)
        for ref in ('Gen.1.1', 'Jhn.3.17', 'Psa.23.1'):
            p.goto(BASE + '/learn/#lesson/read-en-' + ref); p.wait_for_timeout(1800)
            seen = learn_walk.lesson(p, 'en-ja-%d' % w, (), 'ja', w, course='English')
            done = p.evaluate("id => JSON.parse(localStorage.getItem('ows-learn')).done[id] === true", 'read-en-' + ref)
            check(done, '%d: lesson %s finished (%d steps, kinds %s)' % (w, ref, seen['steps'], sorted(seen['kinds'])[:6]))
            if ref == 'Gen.1.1':
                end = p.inner_text('#lr-app')
                check('初めに、神は天と地を創造された。' in end and 'Berean Standard Bible' in end, '%d: end screen shows the Freedom Bible line and the BSB credit' % w)
                p.screenshot(path=os.path.join(OUT, 'end-%d.png' % w), full_page=True)
        p.goto(BASE + '/learn/#reading'); p.wait_for_selector('.ows-steps')
        heads = p.locator('#lr-app h3').all_inner_texts()
        check(len([h for h in heads if '単元' in h]) == 5 and '五つの聖句' in heads[0], '%d: five units: %s' % (w, heads[:2]))
        p.goto(BASE + '/learn/#speaking'); p.wait_for_selector('.ows-steps')
        check(p.locator('.ows-step').count() == 5, '%d: five speaking lessons' % w)
        p.click('.ows-step'); p.wait_for_timeout(1800)
        seen = learn_walk.lesson(p, 'en-ja-%d' % w, (), 'ja', w, course='English')
        check(p.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).done['en-s1'] === true") and 'conversation' in seen['kinds'], '%d: speaking lesson 1 with its conversation finished (%d steps)' % (w, seen['steps']))
        p.goto(BASE + '/learn/#home'); p.wait_for_selector('.ows-tracks')
        check(p.evaluate('document.documentElement.scrollWidth <= innerWidth'), '%d: no sideways scroll on home' % w)
        p.screenshot(path=os.path.join(OUT, 'home-%d.png' % w), full_page=True)
        p.goto(BASE + '/learn/check/?course=en'); p.wait_for_selector('#lc-en')
        langs = p.evaluate("() => [...new Set([...document.querySelectorAll('details.lc-item .lc-ja')].map(e => e.getAttribute('lang')))]")
        box = p.inner_text('#lc-en')
        check(langs == ['en'] and '訂正' not in box and '下書き' not in box, '%d: review page lists the English course, with no note or label' % w)
        p.screenshot(path=os.path.join(OUT, 'check-%d.png' % w), full_page=True)
        check(not errs, '%d: no page errors %s' % (w, errs[:2]))
        p.close()
    b.close()
print('ALL OK' if ok else 'SOME FAILED')
sys.exit(0 if ok and not learn_walk.problems else 1)
