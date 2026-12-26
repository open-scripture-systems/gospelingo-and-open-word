"""Walk the learning app in a headless browser: a first visit (one question, what to learn, then the first lesson; "Change my
choices" in the lesson bar, minutes a day asked once at the end of that lesson), onboarding at #start, all of Reading lesson 1, all of Speaking lesson 1 with its
conversation, the script choice, Translating, the verifier page; in English and Japanese at 375 and 1280 wide, and larger
text once. Checks as it goes (sideways scroll, 44 pixel targets, state labels, what is saved, what the feedback form
receives) and saves screenshots. Reading and Translating run with the Freedom Bible (the Japanese Bible of the app);
en-375 also checks that a saved Kougo-yaku choice moves to it, and, only in a build that carries the Kougo-yaku
(learn_pack.SHOW_KOUGO on), picks the Kougo-yaku once. Silent: the browser is muted and speech only records its calls (scripts/quiet_browser.py).

    python3 scripts/learn_walk.py http://127.0.0.1:8795 OUT_DIR [en-375 ja-1280 ur-375 ur-1280 ...]

Needs the built site served at the address (scripts/build_site.py --draft, then python3 -m http.server) and Playwright.

ur-375 and ur-1280 walk the Urdu unit: onboarding with Urdu, all of lesson R1 in Roman letters, R6 (build the verse) in
Urdu script, the read-aloud screen, the Reading list with its two measures, the verifier page. They need a build that
carries Urdu (the normal build; OWS_URDU=0 leaves it out) and are not run unless named. es-375, es-1280, zh-375 and zh-1280 walk the Spanish and the Mandarin Chinese course (English at 375, Japanese at 1280;
es-ja-375 and the like name both): the draft labels, every Reading lesson, Spanish Speaking, the review page. Not run unless named.
The four Japanese walks
pass on a build with Urdu and on one without: they read from the page whether Urdu is there.
"""
import os, sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quiet_browser import card_seen, launch, quiet, verse_alone

BASE = sys.argv[1].rstrip('/')
OUT = os.path.join(sys.argv[2], '')
os.makedirs(OUT, exist_ok=True)
only = sys.argv[3:]  # e.g. en-375
ORDER_JS = '''() => {
  const D = JSON.parse(document.getElementById('lr-data').textContent);
  const tiles = [...document.querySelectorAll('#lr-pool .ows-tile')].map(b => b.dataset.t);
  const key = a => a.slice().sort().join('|');
  const cands = [];
  D.verses.concat(...Object.values(D.courses || {}).map(c => c.verses)).forEach(v => { const t = v.pieces.map(p => p.text); for (let i = 0; i + tiles.length <= t.length; i++) cands.push(t.slice(i, i + tiles.length)); });
  D.speaking.concat(...Object.values(D.courses || {}).map(c => c.speaking || [])).forEach(L => (L.phrases || []).forEach(p => p.parts && cands.push(p.parts.map(x => x[0]))));
  const hit = cands.find(c => c.length === tiles.length && key(c) === key(tiles));
  return hit || null; }'''
def past_q0(page):
    """The first screen of #start asks "I speak" when the build has courses for more than one source language: go past it as
    an English speaker. English is already the one picked (choosing it again on a Japanese screen would turn the screens English)."""
    vals = page.eval_on_selector_all('#lr-app .ows-choice', 'els => els.map(e => e.dataset.v)')
    if 'en' in vals and 'ja' in vals:
        if page.locator('#lr-app .ows-choice[data-v="en"]').get_attribute('aria-pressed') != 'true': page.click('#lr-app .ows-choice[data-v="en"]')
        page.click('#lr-next'); page.wait_for_timeout(200)

def first_visit(b, lang, width, tag):
    """A first visit with nothing saved: one screen that asks what to learn, every language in the same size; one tap opens the
    first lesson with the defaults saved. Then one "Change my
    choices" link in the lesson bar; at the end of that lesson minutes a day is asked once, and the answer is kept."""
    ctx = quiet(b.new_context(viewport={'width': width, 'height': 800})); page = ctx.new_page()
    page.on('pageerror', lambda e: note(tag, 'first visit, page error: %s' % e))
    q = '?lang=' + lang
    page.goto(BASE + '/learn/' + q); page.wait_for_selector('#lr-courses .ows-choice'); page.wait_for_timeout(600)
    offered = page.eval_on_selector_all('#lr-courses .ows-choice', 'els => els.map(e => e.dataset.v)')
    if lang in offered or len(offered) < 3: note(tag, 'a first visit offers %s' % offered)
    sizes = page.eval_on_selector_all('#lr-courses .ows-choice', 'els => [...new Set(els.map(e => Math.round(e.getBoundingClientRect().width)))]')
    if len(sizes) != 1: note(tag, 'the languages are not the same size: %s' % sizes)
    checks(page, tag, 'first visit, what to learn')
    page.screenshot(path=OUT + 'first-visit-choose-%s-%s.png' % (lang, width))
    if lang == 'ja': ctx.close(); return   # a Japanese reader is not offered Japanese; the walk goes on by an address with a pair
    page.click('#lr-courses .ows-choice[data-v="ja"]'); page.wait_for_selector('#lr-go'); page.wait_for_timeout(600)
    if '#lesson/read-Gen.1.1' not in page.url: note(tag, 'a first visit did not open the first lesson: ' + page.url)
    st = page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup")
    want = {'from': 'en', 'lang': 'ja', 'script': 'romaji', 'bible': 'jpnm', 'minutes': 5, 'auto': True}
    if lang == 'ja': del want['script']  # opened by its address: the course's first script, not written down until it is chosen
    if any(st.get(k) != v for k, v in want.items()): note(tag, 'first visit defaults are %s' % st)
    if page.locator('.lr-bar a[href="#start"]').count() != 1: note(tag, 'no single "Change my choices" link in the lesson bar')
    checks(page, tag, 'first visit, first step')
    page.screenshot(path=OUT + 'first-visit-%s-%s.png' % (lang, width))
    lesson(page, tag, (), lang, width)
    box = page.locator('#lr-minutes')
    if box.count() != 1 or box.locator('.ows-choice').count() != 3: note(tag, 'minutes a day is not asked at the end of the first lesson')
    else:
        checks(page, tag, 'first visit, lesson end')
        page.screenshot(path=OUT + 'first-visit-end-%s-%s.png' % (lang, width), full_page=True)
        box.locator('.ows-choice[data-v="10"]').click()
        st = page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup")
        if st.get('minutes') != 10 or st.get('auto'): note(tag, 'the minutes answer was not kept: %s' % st)
    page.goto(BASE + '/learn/' + q + '#home'); page.wait_for_selector('.ows-tracks')
    if page.locator('#lr-app a[href="#start"]').count() != 1: note(tag, 'no single "Change my choices" link on the home')
    page.goto(BASE + '/learn/' + q + '#lesson/read-Rom.6.23'); page.wait_for_selector('#lr-go')
    lesson(page, tag, (), lang, width)
    if page.locator('#lr-minutes').count(): note(tag, 'minutes a day is asked a second time')
    page.goto(BASE + '/learn/' + q + '#start'); page.wait_for_selector('#lr-app .ows-choice'); page.wait_for_timeout(600)
    names = page.eval_on_selector_all('#lr-app .ows-choice', "els => els.map(e => [...e.querySelectorAll('b, .lr-small')].map(x => x.textContent.trim().toLowerCase()))")
    if any(len(n) > 1 and n[0] == n[1] for n in names): note(tag, 'a language shows the same name twice: %s' % names)
    if page.inner_text('#lr-app').count('unreached nations') or page.inner_text('#lr-app').count('まだ福音が届いていない'): note(tag, 'the purpose is said again inside the setup screen')
    if page.evaluate("() => document.getElementById('about').open"): note(tag, 'About is open before anyone opened it')
    ctx.close()

problems = []
def note(tag, msg):
    problems.append('%s: %s' % (tag, msg)); print('PROBLEM', tag, msg, flush=True)

def checks(page, tag, where):
    w = page.evaluate('() => [document.documentElement.scrollWidth, innerWidth]')
    if w[0] > w[1] + 1: note(tag, 'sideways scroll at %s: %s > %s' % (where, w[0], w[1]))
    # 44 px under a finger, 40 under a mouse (design/chrome.css: --tap follows the pointer); the phone width is walked with touch on
    small = page.evaluate('''() => [...document.querySelectorAll('#lr-app button, #lr-app a.ows-btn, #lr-app select, #lr-app a.ows-step, #lc-app button, #lc-app select, #lc-app summary')].filter(e => { const r = e.getBoundingClientRect(); if (!r.width) return false; const a = getComputedStyle(e, '::after'); const h = Math.max(r.height, parseFloat(a.height) || 0), wd = Math.max(r.width, parseFloat(a.width) || 0); const min = matchMedia('(pointer: coarse)').matches ? 43.5 : 39.5; return h < min || wd < min; }).map(e => (e.id || e.className) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height)).slice(0, 4)''')
    if small: note(tag, 'target under 44 (40 under a mouse) at %s: %s' % (where, small))
    # on a phone nothing fixed in place may lie over a heading, a button or a link of the app
    over = page.evaluate('''() => { if (innerWidth > 600) return [];
      const fixed = [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e); return s.position === 'fixed' && s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().width > 0; });
      const out = [];
      document.querySelectorAll('#lr-app h2, #lr-app h3, #lr-app button, #lr-app a, #lr-app select, #lc-app h3, #lc-app button, #lc-app a, #lc-app summary, #lc-app select').forEach(t => {
        const r = t.getBoundingClientRect(); if (!r.width || !r.height) return;
        fixed.forEach(f => { if (f.contains(t)) return; const x = f.getBoundingClientRect();
          if (!(r.right <= x.left || r.left >= x.right || r.bottom <= x.top || r.top >= x.bottom)) out.push((f.className || f.tagName) + ' over ' + (t.id || t.className || t.tagName) + ' "' + t.textContent.trim().slice(0, 20) + '"'); }); });
      return out.slice(0, 3); }''')
    if over: note(tag, 'a fixed element lies over the app at %s: %s' % (where, over))
    if page.evaluate("() => { const f = document.querySelector('.owsfb-btn'); if (!f) return false; const fixed = getComputedStyle(f).position === 'fixed'; return innerWidth <= 600 ? fixed : !fixed; }"):
        note(tag, 'the Feedback button is fixed on a phone, or not fixed on a wide screen, at %s' % where)

# Urdu: the credit of the Bible text and its licence are on the screen, and so is the draft label with the plain sentence
CREDIT_JS = """() => { const c = [...document.querySelectorAll('#lr-app [data-credit]')].filter(e => e.offsetParent).map(e => e.textContent).join(' ');
  const a = document.querySelector('#lr-app [data-credit] a[rel~=license]');
  return /Biblica/.test(c) && /Open Urdu Contemporary Version/.test(c) && c.indexOf('CC BY-SA 4.0') >= 0 && !!a && a.href.indexOf('creativecommons.org/licenses/by-sa/4.0') >= 0; }"""
# the Freedom Bible: its credit (eBible.org, public domain)
JPCREDIT_JS = """() => { const c = [...document.querySelectorAll('#lr-app [data-credit]')].filter(e => e.offsetParent).map(e => e.textContent).join(' ');
  return (/Freedom Bible/.test(c) && /eBible\.org/.test(c) && /public domain/.test(c) ) ||
         (/フリーダム・バイブル/.test(c) && /eBible\.org/.test(c) && /パブリックドメイン/.test(c) ); }"""
# right to left: in every row of tiles, a tile that comes later in the page lies to the left of the one before it
RTL_JS = """(sel) => { const box = document.querySelector(sel); if (!box || box.getAttribute('dir') !== 'rtl') return 'the row of tiles is not marked right to left';
  const t = [...box.querySelectorAll('.ows-tile')].map(b => b.getBoundingClientRect());
  for (let i = 1; i < t.length; i++) if (Math.abs(t[i].top - t[i - 1].top) < 4 && t[i].right > t[i - 1].left + 1) return 'tile ' + (i + 1) + ' is not to the left of tile ' + i;
  return ''; }"""

# Kentaro, 2026-12-10: no made-by-AI or not-checked note, banner or badge on any screen (the course picker keeps one Draft tag)
FLAG_JS = """(top) => { const t = [...document.querySelectorAll('#lr-app, #lc-app')].map(e => e.innerText).join(' ');
  const m = t.match(/machine draft|computer's draft|made by a computer|has checked (this|them|any)|機械による下書き|コンピュータによる下書き|まだ誰も確認していません|確認を受けていません/);
  return m ? 'a not-checked or made-by-AI note on the screen: ' + m[0] : ''; }"""

def flag(page, tag, where, top=False):
    r = page.evaluate(FLAG_JS, top)
    if r: note(tag, '%s at %s' % (r, where))

def urdu_checks(page, tag, where):
    flag(page, tag, where)
    if not page.evaluate(CREDIT_JS): note(tag, 'no credit and licence of the Urdu Bible text at %s' % where)
    bad = page.evaluate("""() => [...document.querySelectorAll('#lr-app [lang=ur]')].filter(e => e.offsetParent && (getComputedStyle(e).direction !== 'rtl' || getComputedStyle(e).unicodeBidi !== 'isolate')).length""")
    if bad: note(tag, '%d Urdu text(s) not right to left and isolated at %s' % (bad, where))
    clip = page.evaluate("""() => [...document.querySelectorAll('#lr-app [lang=ur]')].filter(e => e.offsetParent && parseFloat(getComputedStyle(e).lineHeight) < 1.9 * parseFloat(getComputedStyle(e).fontSize)).length""")
    if clip: note(tag, '%d Urdu text(s) with lines too low for Nastaliq at %s' % (clip, where))

def lesson(page, tag, shots, lang, width, maxsteps=120, urdu=False, course=''):
    seen = {'fb': False, 'build': False, 'conv': False, 'wrong': 0, 'right': 0, 'steps': 0, 'kinds': set()}
    for i in range(maxsteps):
        page.wait_for_timeout(120)
        if not page.query_selector('#lr-go'):
            break
        seen['steps'] += 1
        q = (page.inner_text('#lr-body .lr-q') if page.query_selector('#lr-body .lr-q') else '')
        checks(page, tag, 'step "%s"' % q[:40])
        if not urdu and 'jpnm' in shots and not page.evaluate(JPCREDIT_JS): note(tag, 'no Freedom Bible credit on the step "%s"' % q[:40])
        if 'pieces' in shots and ('Read the pieces' in q or '区切りごとに読む' in q) and not seen.get('pieces'):
            page.screenshot(path=OUT + 'reading-pieces-%s-%s.png' % (lang, width), full_page=True); seen['pieces'] = True
        if urdu:
            urdu_checks(page, tag, 'step "%s"' % q[:40])
            flag(page, tag, 'step "%s"' % q[:40], top=True)
        if verse_alone(page): seen['kinds'].add('alone'); continue
        btn = page.query_selector('#lr-go')
        if page.evaluate("() => [...document.querySelectorAll('.lr-chrome')].some(e => e.offsetParent)"): note(tag, 'the page lede or About shows inside a lesson')
        if page.query_selector('#lr-body .lr-gap'):
            seen['kinds'].add('gap')
            if not urdu and not course and not page.query_selector('#lr-body .lr-big.lr-latin .lr-gap'): note(tag, 'fill the gap is not in romaji for a romaji learner')
            if urdu and page.locator('#lr-body .lr-gap').count() != 2: note(tag, 'fill the gap: the blank is not in both lines (Urdu and Roman)')
        if page.query_selector('#lr-pool'):
            seen['kinds'].add('order')
            order = page.evaluate(ORDER_JS)
            if not order: note(tag, 'no order found for tiles'); return seen
            if 'build' in shots and not seen['build'] and page.query_selector('#lr-body .lr-q') and ('Build' in q or '組み立て' in q):
                first = order[0]
                page.click('#lr-pool .ows-tile[data-t="%s"]' % first)
                page.screenshot(path=OUT + 'build-verse-%s-%s.png' % (lang, width)); seen['build'] = True
                page.click('#lr-ans .ows-tile[data-t="%s"]' % first)
            if urdu and 'rtl' in shots:
                r = page.evaluate(RTL_JS, '#lr-pool')
                if r: note(tag, 'pieces to use: ' + r)
            # keyboard for the first tile: focus and Enter
            for k, t in enumerate(order):
                loc = page.locator('#lr-pool .ows-tile[data-t="%s"]' % t).first
                if k == 0: loc.focus(); page.keyboard.press('Enter')
                else: loc.click()
            if btn.is_disabled(): note(tag, 'check still disabled after tiles')
            if urdu and 'rtl' in shots:
                r = page.evaluate(RTL_JS, '#lr-ans')
                if r: note(tag, 'your answer: ' + r)
                page.screenshot(path=OUT + 'urdu-build-verse-done-%s.png' % width, full_page=True)
            btn.click(); page.wait_for_timeout(250)
            if not page.query_selector('.ows-result.is-right'): note(tag, 'order judged wrong: %s' % q)
            else: seen['right'] += 1
            btn.click(); continue
        if page.query_selector('#lr-type'):  # type the answer: the reading of the word whose meaning is on the card, or the word that was said
            seen['kinds'].add('type')
            said = page.evaluate('''() => { const D = JSON.parse(document.getElementById('lr-data').textContent), m = document.querySelector('#lr-body .lr-en'), b = document.querySelector('#lr-body [data-say]');
              const w = D.verses.flatMap(v => v.words).find(x => m ? x.meaning === m.textContent.trim() : b && x.text === b.dataset.say); return w ? (w.reading || w.text) : ''; }''')
            page.fill('#lr-type', said or 'x'); btn.click(); page.wait_for_timeout(250)
            if not page.query_selector('.ows-result.is-right'): note(tag, 'a typed right answer was refused: %s' % said)
            else: seen['right'] += 1
            btn.click(); continue
        if page.query_selector('#lr-body .ows-choice'):
            conv = ('friend says' in q) or ('友だちが言います' in q)
            seen['kinds'].add('conversation' if conv else q[:24])
            if not btn.is_disabled(): note(tag, 'check enabled before a choice')
            if conv and 'conv' in shots and not seen['conv']:
                page.screenshot(path=OUT + 'speaking-conversation-%s-%s.png' % (lang, width)); seen['conv'] = True
            page.locator('#lr-body .ows-choice').first.click()
            btn.click(); page.wait_for_timeout(300)
            ok = bool(page.query_selector('.ows-result.is-right'))
            under = page.evaluate('''() => { const f = document.querySelector('.owsfb-btn'), b = document.getElementById('lr-go'); if (!f || !b) return false; const x = f.getBoundingClientRect(), y = b.getBoundingClientRect(); return !(y.right <= x.left || y.left >= x.right || y.bottom <= x.top || y.top >= x.bottom); }''')
            if under: note(tag, 'Continue sits under the Feedback button after a check')
            if not page.query_selector('.ows-result'): note(tag, 'no result note')
            seen['right' if ok else 'wrong'] += 1
            if 'fb' in shots and not seen['fb'] and not ok:
                page.screenshot(path=OUT + 'reading-feedback-%s-%s.png' % (lang, width)); seen['fb'] = True
            if page.query_selector('.lr-foot .ows-state') or not page.query_selector('.lr-foot a[href*="check/?item="]'): note(tag, 'a state badge, or no check link, under a question')  # no badges (Kentaro, 2026-12-10)
            btn.click(); continue
        # an info step
        seen['kinds'].add('info')
        if page.query_selector('.lr-foot .ows-state'): note(tag, 'a state badge on info step: ' + q)
        card_seen(page); btn.click()
    else:
        note(tag, 'lesson did not end in %d steps' % maxsteps)
    return seen

def run(lang, width):
    tag = '%s-%s' % (lang, width)
    with sync_playwright() as p:
        b = launch(p, ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
        ctx = quiet(b.new_context(viewport={'width': width, 'height': 800}, has_touch=width < 700, permissions=['microphone']))
        page = ctx.new_page()
        page.on('pageerror', lambda e: note(tag, 'page error: %s' % e))
        page.on('console', lambda m: note(tag, 'console %s: %s' % (m.type, m.text)) if m.type == 'error' else None)
        q = '?lang=' + lang
        first_visit(b, lang, width, tag)
        if lang == 'ja': q += '&from=en&to=ja'
        page.goto(BASE + '/learn/' + q + '#start'); page.wait_for_selector('#lr-app .ows-choice'); past_q0(page); page.wait_for_timeout(1200)
        page.screenshot(path=OUT + 'onboarding-1-%s-%s.png' % (lang, width)); checks(page, tag, 'onboarding 1')
        n_jp = page.evaluate("() => JSON.parse(document.getElementById('lr-data').textContent).items.length")  # the Japanese items the verifier page lists
        n_urdu = page.evaluate("() => { const D = JSON.parse(document.getElementById('lr-data').textContent), u = (D.courses || {}).ur || D.urdu; return u ? u.items.length : -1; }")  # -1: a build without Urdu
        urdu = page.locator('#lr-app .ows-choice[data-v="ur"]')
        if urdu.count():  # "I want to learn" lists Urdu: picked where the build carries it; this walk goes on in Japanese
            urdu.click(force=True)
            if n_urdu < 0 and urdu.get_attribute('aria-pressed') == 'true': note(tag, 'Urdu could be picked in a build without it')
            if n_urdu < 0 and 'Being prepared' not in urdu.inner_text() and '準備中' not in urdu.inner_text(): note(tag, 'Urdu does not say "Being prepared"')
            if n_urdu >= 0 and urdu.get_attribute('aria-pressed') != 'true': note(tag, 'Urdu could not be picked in a build with it')
            if lang == 'ja':  # Japanese is not offered to a reader of Japanese: the course for English speakers, by its address
                page.goto('about:blank'); page.goto(BASE + '/learn/' + q + '&from=en&to=ja#start'); page.wait_for_selector('#lr-app .ows-choice'); past_q0(page)
            else: page.locator('#lr-app .ows-choice[data-v="ja"]').click()
        elif n_urdu >= 0: note(tag, 'Urdu is in the build and not in the list of languages to learn')
        both = page.evaluate("() => { const D = JSON.parse(document.getElementById('lr-data').textContent); return !!D.jpnm; }")  # learn_pack.SHOW_KOUGO on: the Kougo-yaku can be picked too
        for k in range(3):
            page.click('#lr-next'); page.wait_for_timeout(150); checks(page, tag, 'onboarding %d' % (k + 2))
            if k == 1:  # the Bible: the Freedom Bible first and picked; the Kougo-yaku can be picked only when the build carries it
                page.screenshot(path=OUT + 'onboarding-bible-%s-%s.png' % (lang, width), full_page=True)
                off = page.locator('#lr-app .ows-choice[aria-disabled="true"]').count()
                if off != (1 if both else 2): note(tag, 'expected %d Bibles that cannot be picked, got %d' % (1 if both else 2, off))
                first = page.locator('#lr-app .ows-choice').first
                if first.get_attribute('data-v') != 'jpnm' or first.get_attribute('aria-pressed') != 'true': note(tag, 'the Freedom Bible is not first and picked')
                if 'public domain, still being revised by its translator' not in first.inner_text() and 'パブリックドメインの現代日本語訳で、翻訳者がいまも改訂を続けています' not in first.inner_text(): note(tag, 'the Freedom Bible note is missing')
                ko = page.locator('#lr-app .ows-choice[data-v="kougo"]')
                if not both and ('checked against the printed edition' not in ko.inner_text() and '紙の版と照らし合わせたあとで' not in ko.inner_text()): note(tag, 'the Kougo-yaku does not say why it cannot be picked')
        page.click('#lr-next'); page.wait_for_timeout(300)
        if page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup.bible") != 'jpnm': note(tag, 'the saved Bible is not the Freedom Bible')
        if '#lesson/read-Gen.1.1' not in page.url: note(tag, 'first lesson did not start: ' + page.url)
        s = lesson(page, tag, ('fb', 'build', 'jpnm', 'pieces'), lang, width)
        print(tag, 'reading 1:', {k: (sorted(v) if isinstance(v, set) else v) for k, v in s.items()}, flush=True)
        if not page.query_selector('#lr-app .lr-hear'): note(tag, 'reading end screen has no prayer prompt')
        if not page.evaluate(JPCREDIT_JS): note(tag, 'no Freedom Bible credit on the reading end screen')
        page.screenshot(path=OUT + 'reading-end-%s-%s.png' % (lang, width)); checks(page, tag, 'reading end')
        page.goto(BASE + '/learn/' + q + '#home'); page.wait_for_selector('.ows-tracks'); page.wait_for_timeout(700)
        page.screenshot(path=OUT + 'home-%s-%s.png' % (lang, width), full_page=True); checks(page, tag, 'home')
        days = page.inner_text('.lr-status')
        if page.evaluate("() => [...document.querySelectorAll('.lr-chrome')].filter(e => e.offsetParent).length") < 2: note(tag, 'the lede and About are missing on the home')
        if not page.evaluate("() => { const b = document.querySelectorAll('.lr-status b')[1]; return !!b && +b.textContent >= 1; }"): note(tag, 'minutes show 0 after a finished lesson')
        if page.locator('.ows-state-checked').count(): note(tag, 'something on the home says checked')
        if page.evaluate("() => { const a = document.getElementById('about'); return !a || a.tagName !== 'DETAILS' || a.open; }"): note(tag, 'About is not behind a closed link on the home')
        about = page.text_content('#about')  # closed until asked for: read, not seen
        if not ('with the wording unchanged' in about or '言葉は変えていません' in about): note(tag, 'the About block lacks the sentence on the Bible text')
        print(tag, 'status:', days.replace('\n', ' | '), flush=True)
        st = page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn'))")
        if not st['done'].get('read-Gen.1.1'): note(tag, 'reading lesson not saved as done')
        page.click('a[href="#reading"]'); page.wait_for_selector('.ows-steps'); checks(page, tag, 'reading track')
        if page.locator('.ows-step.is-done').count() != 1: note(tag, 'done mark missing on reading list')
        page.goto(BASE + '/learn/' + q + '#lesson/read-Gen.1.1'); page.wait_for_selector('#lr-body [data-say]')
        page.evaluate("() => { window.__spoken.length = 0; document.querySelectorAll('#lr-body [data-say]').forEach(b => { b.disabled = false; }); }")
        want = page.get_attribute('#lr-body [data-say]', 'data-say')
        page.click('#lr-body [data-say]')
        said = page.evaluate('() => window.__spoken.map(x => ({ text: x.text, lang: x.lang }))')
        if said != [{'text': want, 'lang': 'ja-JP'}]: note(tag, 'Listen asked for %r, expected %r in ja-JP' % (said, want))
        if not page.evaluate('() => navigator.webdriver && /record|__spoken/.test(String(window.speechSynthesis.speak))'): note(tag, 'speech is not stubbed in this browser')
        page.goto(BASE + '/learn/' + q + '#speaking'); page.wait_for_selector('.ows-steps'); checks(page, tag, 'speaking track')
        page.locator('.ows-step').first.click(); page.wait_for_timeout(300)
        # change the script in the lesson bar: kanji with furigana, then hiragana, then back
        card_seen(page); page.click('#lr-go'); page.wait_for_timeout(150)
        page.select_option('#lr-script', 'kanji'); page.wait_for_timeout(150)
        mode = page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup.script")
        if mode != 'kanji': note(tag, 'script choice not saved')
        if page.locator('#lr-romaji').is_hidden(): note(tag, 'no romaji button in kanji mode')
        page.select_option('#lr-script', 'kana'); page.wait_for_timeout(150)
        page.click('#lr-romaji'); 
        if not page.locator('.lr-tap').first.is_visible(): note(tag, 'romaji did not show on tap')
        page.select_option('#lr-script', 'romaji'); page.wait_for_timeout(150)
        s = lesson(page, tag, ('conv',), lang, width)
        print(tag, 'speaking 1:', {k: (sorted(v) if isinstance(v, set) else v) for k, v in s.items()}, flush=True)
        if 'conversation' not in s['kinds']: note(tag, 'no conversation in speaking lesson 1')
        page.screenshot(path=OUT + 'speaking-end-%s-%s.png' % (lang, width)); checks(page, tag, 'speaking end')
        rec = page.query_selector('#lr-app [data-rec]')
        if not rec: note(tag, 'no record control on the speaking end screen')
        else:
            rec.click(); page.wait_for_selector('#lr-app [data-rec][aria-pressed="true"]', timeout=8000); page.wait_for_timeout(800); rec.click(); page.wait_for_timeout(700)
            if not page.evaluate("() => { const a = document.querySelector('#lr-app audio'); return !!a && a.src.indexOf('blob:') === 0 && !a.closest('[hidden]'); }"): note(tag, 'recording did not produce playback')
        # kanji mode shows ruby in a Reading lesson
        page.goto(BASE + '/learn/' + q + '#lesson/read-Jhn.3.16'); page.wait_for_selector('#lr-go')
        page.select_option('#lr-script', 'kanji'); page.wait_for_timeout(200)
        if page.locator('#lr-body ruby').count() < 1: note(tag, 'no furigana in kanji mode')
        page.screenshot(path=OUT + 'kanji-furigana-%s-%s.png' % (lang, width))
        page.select_option('#lr-script', 'romaji')
        # translating
        page.goto(BASE + '/learn/' + q + '#translating'); page.wait_for_selector('.ows-steps'); checks(page, tag, 'translating list')
        page.locator('.ows-step').first.click(); page.wait_for_selector('.lr-tr'); page.wait_for_timeout(300)
        page.fill('#lr-n1', '神さまは'); page.wait_for_timeout(100)
        page.screenshot(path=OUT + 'translating-%s-%s.png' % (lang, width), full_page=True); checks(page, tag, 'translating verse')
        tr = page.inner_text('#lr-app')
        if not page.evaluate(JPCREDIT_JS): note(tag, 'no Freedom Bible credit on the Translating screen')
        if not ('may pass good ones on to the translator' in tr or 'よいものを翻訳者に伝えることがあります' in tr): note(tag, 'the Translating screen lacks the Freedom Bible text')
        if 'practice answer' in tr or '練習の答え' in tr: note(tag, 'the Translating screen shows the Kougo-yaku text with the Freedom Bible')
        if page.locator('.ows-meter').count(): note(tag, 'the meter is shown though measures are held back')
        page.click('#lr-send'); page.wait_for_timeout(400)
        v = page.evaluate("() => { const m = document.getElementById('owsfb-m'); return m ? m.value : null; }")
        if not v or '神さまは' not in v or 'Genesis 1:1' not in v: note(tag, 'feedback panel not prefilled: %r' % v)
        else: print(tag, 'suggestion text in the feedback panel:', v.replace('\n', ' / '), flush=True)
        page.screenshot(path=OUT + 'translating-send-%s-%s.png' % (lang, width))
        page.reload(); page.wait_for_selector('.lr-tr')
        if page.input_value('#lr-n1') != '神さまは': note(tag, 'what was written was not kept')
        # the verifier page, opened from an item
        page.goto(BASE + '/learn/check/' + q + '&item=phrase%3Akonnichiwa'); page.wait_for_selector('.lc-item[open]'); page.wait_for_timeout(900)
        checks(page, tag, 'verifier')
        if page.evaluate("() => [...document.querySelectorAll('.lc-chrome')].some(e => e.offsetParent)"): note(tag, 'the verifier lede shows in the single item view')
        page.click('.lc-item[open] [data-v="stiff"]'); page.fill('.lc-item[open] textarea', 'test comment')
        r = page.query_selector('.lc-item[open] [data-rec]'); 
        if not r: note(tag, 'no voice memo control')
        else:
            r.click(); page.wait_for_selector('.lc-item[open] [data-rec][aria-pressed="true"]', timeout=8000); page.wait_for_timeout(800); r.click(); page.wait_for_timeout(700)
            ok = page.evaluate("() => { const a = document.querySelector('.lc-item[open] [data-rec-save] a'); return !!a && a.href.indexOf('blob:') === 0 && /^check-phrase-konnichiwa\\./.test(a.getAttribute('download')) && !a.closest('[hidden]'); }")
            if not ok: note(tag, 'voice memo has no save link')
        page.screenshot(path=OUT + 'verifier-%s-%s.png' % (lang, width)); checks(page, tag, 'verifier open item')
        page.screenshot(path=OUT + 'verifier-full-%s-%s.png' % (lang, width), full_page=True)
        page.click('.lc-item[open] [data-send]'); page.wait_for_timeout(400)
        v = page.evaluate("() => { const m = document.getElementById('owsfb-m'); return m ? m.value : null; }")
        if not v or 'phrase:konnichiwa' not in v or 'Understandable but stiff' not in v or 'test comment' not in v: note(tag, 'verifier mark not in the feedback panel: %r' % v)
        n = page.locator('.lc-item').count()
        n_all = page.evaluate("() => JSON.parse(document.getElementById('lc-data').textContent).items.filter(i => !i.set).length")  # the Japanese items, then every other course's (review sets show only with ?set=)
        if n != n_all or n < n_jp: note(tag, 'verifier lists %d items, expected %d' % (n, n_all))
        txt = page.inner_text('body')
        if '__' in txt: note(tag, 'visible text has a placeholder left')
        if lang == 'ja':
            page.goto(BASE + '/learn/' + q + '#home'); page.wait_for_selector('.ows-tracks'); page.wait_for_timeout(800)
            en = page.evaluate('''() => { const out = []; const w = document.createTreeWalker(document.querySelector('.wrap'), NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) { const p = n.parentElement; if (!p || p.closest('script,style,noscript,[lang=en]') || !p.offsetParent) continue; const t = n.nodeValue.trim(); if (/[A-Za-z]{4}/.test(t) && !/[぀-ヿ㐀-鿿]/.test(t)) out.push(t.slice(0, 50)); } return out; }''')
            if en: note(tag, 'English left on the Japanese home: %s' % en[:6])
        if width == 375:
            page.goto(BASE + '/learn/' + q + '&text=large#home'); page.wait_for_selector('.ows-tracks'); page.wait_for_timeout(800)
            checks(page, tag, 'home, larger text'); page.screenshot(path=OUT + 'home-larger-text-%s-%s.png' % (lang, width), full_page=True)
            page.goto(BASE + '/learn/' + q + '&text=large#lesson/read-Rom.6.23'); page.wait_for_selector('#lr-go')
            for k in range(13):
                card_seen(page); page.click('#lr-go'); page.wait_for_timeout(120)
                if page.query_selector('#lr-pool') or page.query_selector('#lr-body .ows-choice'):
                    checks(page, tag, 'lesson, larger text, step %d' % k)
                    if page.query_selector('#lr-body .ows-choice') and page.is_disabled('#lr-go'):  # not answered yet
                        page.locator('#lr-body .ows-choice').first.click()
                if page.is_disabled('#lr-go'): break  # tiles or a box to type in: the lesson walk above answers those
            page.screenshot(path=OUT + 'lesson-larger-text-%s-%s.png' % (lang, width))
        if tag == 'en-375':  # a learner whose saved Bible was the Kougo-yaku: moved to the Freedom Bible, the lesson done and a word's ladder kept
            mig = quiet(b.new_context(viewport={'width': 375, 'height': 800}))
            mp = mig.new_page()
            mp.goto(BASE + '/learn/?lang=en#about')
            mp.evaluate("() => localStorage.setItem('ows-learn', JSON.stringify({v: 1, setup: {lang: 'ja', script: 'kana', bible: 'kougo', minutes: 10}, done: {'read-Gen.1.1': true}, items: {'Gen.1.1:神': {step: 3, due: 9e15}}, days: {}, time: {d: '', ms: 0}, notes: {}}))")
            mp.goto(BASE + '/learn/?lang=en#reading'); mp.reload(); mp.wait_for_selector('.ows-steps'); mp.wait_for_timeout(400)
            st = mp.evaluate("() => JSON.parse(localStorage.getItem('ows-learn'))")
            if not both:
                if st['setup']['bible'] != 'jpnm': note(tag, 'a saved Kougo-yaku choice was not moved to the Freedom Bible')
                if (st['items'].get('jpnm:Gen.1.1:神') or {}).get('step') != 3: note(tag, 'the review ladder of a word did not move with the Bible')
                if mp.locator('.ows-step.is-done').count() != 1: note(tag, 'a lesson done before the move is not shown done')
                if not mp.evaluate(JPCREDIT_JS): note(tag, 'the Reading list does not credit the Freedom Bible after the move')
            elif st['setup']['bible'] != 'kougo': note(tag, 'a saved Kougo-yaku choice was changed though it can be picked')
            mig.close()
        if tag == 'en-375' and both:  # the Kougo-yaku, picked in onboarding, loads its own verses (only when the build carries it)
            kc = quiet(b.new_context(viewport={'width': 375, 'height': 800}))
            kp = kc.new_page()
            kp.goto(BASE + '/learn/?lang=en#start'); kp.wait_for_selector('#lr-app .ows-choice'); past_q0(kp)
            for k in range(2): kp.click('#lr-next'); kp.wait_for_timeout(150)
            kp.click('#lr-app .ows-choice[data-v="kougo"]'); kp.click('#lr-next'); kp.wait_for_timeout(150); kp.click('#lr-next'); kp.wait_for_timeout(800)
            kp.wait_for_selector('#lr-go'); kp.goto(BASE + '/learn/?lang=en#translating/Gen.1.1'); kp.wait_for_selector('.lr-tr')
            if '口語訳' not in kp.inner_text('#lr-app') or 'practice answer' not in kp.inner_text('#lr-app'): note(tag, 'the Kougo-yaku, picked, does not load with its own Translating text')
            kc.close()
        if tag == 'en-375':  # dark mode, looked at by a person afterwards: the home and a Reading step
            dark = quiet(b.new_context(viewport={'width': 375, 'height': 800}, color_scheme='dark'))
            dp = dark.new_page()
            dp.goto(BASE + '/learn/?lang=en#start'); dp.wait_for_selector('#lr-app .ows-choice'); past_q0(dp)
            for k in range(4): dp.click('#lr-next'); dp.wait_for_timeout(150)
            for k in range(12):  # the cards before the first question
                if dp.is_disabled('#lr-go'): break
                card_seen(dp); dp.click('#lr-go'); dp.wait_for_timeout(150)
            dp.locator('#lr-body .ows-choice').first.click(); dp.click('#lr-go'); dp.wait_for_timeout(400)
            dp.screenshot(path=OUT + 'dark-reading-step-en-375.png')
            dp.goto(BASE + '/learn/?lang=en#home'); dp.wait_for_selector('.ows-tracks'); dp.wait_for_timeout(600)
            dp.screenshot(path=OUT + 'dark-home-en-375.png', full_page=True)
            dark.close()
        b.close()

def run_urdu(width):
    """The Urdu unit, with the page in English: needs a build that carries Urdu (the normal build)."""
    tag = 'ur-%s' % width
    shot = lambda page, name, **kw: page.screenshot(path=OUT + 'urdu-%s-%s.png' % (name, width), **kw)
    with sync_playwright() as p:
        b = launch(p, ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
        ctx = quiet(b.new_context(viewport={'width': width, 'height': 800}, has_touch=width < 700, permissions=['microphone']))
        page = ctx.new_page()
        page.on('pageerror', lambda e: note(tag, 'page error: %s' % e))
        page.on('console', lambda m: note(tag, 'console %s: %s' % (m.type, m.text)) if m.type == 'error' else None)
        page.goto(BASE + '/learn/?lang=en#start'); page.wait_for_selector('#lr-app .ows-choice'); past_q0(page); page.wait_for_timeout(1200)
        U = page.evaluate("() => JSON.parse(document.getElementById('lr-data').textContent).urdu || null")
        if not U: note(tag, 'this build does not carry Urdu: build without OWS_URDU=0'); b.close(); return
        # onboarding: Urdu can be picked and says what it is
        urdu = page.locator('#lr-app .ows-choice[data-v="ur"]')
        if urdu.get_attribute('aria-disabled') == 'true': note(tag, 'Urdu cannot be picked')
        if 'Draft' not in urdu.locator('.ows-state').inner_text(): note(tag, 'the Urdu choice has no Draft label')
        urdu.click()
        if urdu.get_attribute('aria-pressed') != 'true': note(tag, 'Urdu was not picked')
        flag(page, tag, 'onboarding 1')
        shot(page, 'onboarding-language'); checks(page, tag, 'onboarding 1')
        page.click('#lr-next'); page.wait_for_timeout(200)
        names = page.locator('#lr-app .ows-choice b').all_inner_texts()
        if names != ['Roman Urdu first', 'Urdu script (Nastaliq)']: note(tag, 'script choices are %r' % names)
        txt = page.inner_text('#lr-app')
        if 'no fixed spelling' not in txt or 'one simple scheme' not in txt: note(tag, 'the script screen does not say that Roman spelling varies and that this is one scheme')
        shot(page, 'onboarding-script'); checks(page, tag, 'onboarding 2'); flag(page, tag, 'onboarding 2')
        page.click('#lr-next'); page.wait_for_timeout(200)
        txt = page.inner_text('#lr-app')
        if page.locator('#lr-app .ows-choice').count() != 1 or 'Biblica Open Urdu Contemporary Version' not in txt: note(tag, 'the Bible screen does not show the one open text')
        if 'CC BY-SA 4.0' not in txt or 'Other Urdu Bibles exist' not in txt: note(tag, 'the Bible screen lacks the licence or the honest line')
        shot(page, 'onboarding-bible'); checks(page, tag, 'onboarding 3'); flag(page, tag, 'onboarding 3')
        page.click('#lr-next'); page.wait_for_timeout(200); checks(page, tag, 'onboarding 4')
        page.click('#lr-next')  # the page loads again as the Urdu course and starts lesson R1
        page.wait_for_function("() => location.hash === '#lesson/ur-r1' && !!document.getElementById('lr-go') && document.documentElement.classList.contains('lr-urdu-on')", timeout=10000)
        page.wait_for_timeout(1500)  # the Nastaliq face
        if page.evaluate("() => [...document.querySelectorAll('.lr-jaonly')].some(e => e.offsetParent)"): note(tag, 'page text about Japanese shows in the Urdu course')
        # R1 opens with the whole verse in pieces (2026-12-24), then the card on the script
        if 'Read the pieces' not in page.inner_text('#lr-body') or page.locator('#lr-body .lr-piece').count() != 7: note(tag, 'R1 does not open with the whole verse in its seven pieces')
        card_seen(page); page.click('#lr-go'); page.wait_for_timeout(300)
        # the card on the script, then a word in both scripts and in the clearer face
        if 'Meet the script' not in page.inner_text('#lr-body'): note(tag, 'R1 does not open with the card on the script')
        if page.locator('#lr-body .lr-letters tbody tr').count() != 6: note(tag, 'the R1 script card does not list five letters and one mark')
        shot(page, 'r1-script-card', full_page=True); checks(page, tag, 'script card'); urdu_checks(page, tag, 'script card')
        card_seen(page); page.click('#lr-go'); page.wait_for_timeout(300)
        if not page.query_selector('#lr-body .lr-big.lr-latin') or not page.query_selector('#lr-body .lr-ur.lr-ursmall'): note(tag, 'Roman first: the Roman line is not the large one')
        shot(page, 'r1-word-roman'); checks(page, tag, 'word card, Roman')
        page.select_option('#lr-script', 'urdu'); page.wait_for_timeout(600)
        face = page.evaluate("() => { const e = document.querySelector('#lr-body .lr-ur.lr-big'); return e ? getComputedStyle(e).fontFamily + ' | ' + e.getAttribute('dir') + ' | ' + e.getAttribute('lang') : ''; }")
        if 'Noto Nastaliq Urdu' not in face.split(',')[0] or '| rtl | ur' not in face: note(tag, 'Urdu script: the large line is not Nastaliq, right to left: %r' % face)
        if not page.evaluate("(t) => document.fonts.check('28px \"Noto Nastaliq Urdu\"', t)", U['words'][0]['text']): note(tag, 'the Nastaliq face is not loaded')
        if page.locator('#lr-romaji').is_hidden(): note(tag, 'no "Show Roman letters" button in Urdu script')
        shot(page, 'r1-word-urdu-script'); checks(page, tag, 'word card, Urdu script'); urdu_checks(page, tag, 'word card, Urdu script')
        # the page's own controls, as on every page: larger text pressed once on an Urdu step, then off again
        big = page.locator('[data-ows-control="big"]').first
        if not big.is_visible() or page.locator('[data-ows-controls] [data-lang="en"]').count() < 1 or page.locator('[data-ows-controls] [data-lang="ja"]').count() < 1: note(tag, 'the EN, Japanese and larger text controls are not on the Urdu step')
        big.click(); page.wait_for_timeout(500)
        if big.get_attribute('aria-pressed') != 'true': note(tag, 'larger text was not turned on')
        checks(page, tag, 'word card, Urdu script, larger text pressed'); urdu_checks(page, tag, 'word card, larger text pressed'); shot(page, 'r1-word-larger-text')
        big.click(); page.wait_for_timeout(300)
        if big.get_attribute('aria-pressed') != 'false': note(tag, 'larger text was not turned off')
        # the Roman line helps from the start; one tap puts it away, the next brings it back
        if not page.locator('#lr-body .lr-tap').first.is_visible(): note(tag, 'the Roman line does not stand under the Urdu from the start')
        page.click('#lr-romaji'); page.wait_for_timeout(100)
        if page.locator('#lr-body .lr-tap').first.is_visible(): note(tag, 'Roman letters did not go away on tap')
        page.click('#lr-romaji'); page.wait_for_timeout(100)
        if not page.locator('#lr-body .lr-tap').first.is_visible(): note(tag, 'Roman letters did not come back on tap')
        page.click('#lr-naskh'); page.wait_for_timeout(600)
        face = page.evaluate("() => getComputedStyle(document.querySelector('#lr-body .lr-ur.lr-big')).fontFamily")
        if 'Nastaliq' in face or 'Naskh' not in face: note(tag, 'clearer letters: the face is still %r' % face)
        if page.get_attribute('#lr-naskh', 'aria-pressed') != 'true' or not page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).setup.naskh === true"): note(tag, 'clearer letters is not pressed or not kept')
        shot(page, 'r1-word-naskh'); checks(page, tag, 'word card, Naskh')
        page.click('#lr-naskh'); page.select_option('#lr-script', 'roman'); page.wait_for_timeout(200)
        s = lesson(page, tag, (), 'en', width, urdu=True)
        print(tag, 'R1:', {k: (sorted(v) if isinstance(v, set) else v) for k, v in s.items()}, flush=True)
        if s['right'] + s['wrong'] < 4: note(tag, 'R1 asked fewer than four questions')
        end = page.inner_text('#lr-app')
        if 'You can now read these words' not in end or 'www.biblica.com' not in end or 'Changes made here' not in end: note(tag, 'the R1 end screen lacks the words, the full credit or the list of changes')
        shot(page, 'r1-end', full_page=True); checks(page, tag, 'R1 end'); urdu_checks(page, tag, 'R1 end')
        if not page.evaluate("() => JSON.parse(localStorage.getItem('ows-learn')).done['ur-r1'] === true"): note(tag, 'R1 is not saved as done')
        # the same step in Japanese: the label and the sentence are there in Japanese
        page.goto(BASE + '/learn/?lang=ja#lesson/ur-r2'); page.wait_for_selector('#lr-go'); page.wait_for_timeout(400)
        ja = page.inner_text('#lr-app')
        flag(page, tag, 'Japanese step', top=True); checks(page, tag, 'Japanese step'); shot(page, 'r2-japanese-interface')
        # the home and the Reading list
        page.goto(BASE + '/learn/?lang=en#home'); page.wait_for_selector('.ows-tracks'); page.wait_for_timeout(500)
        home = page.inner_text('#lr-app')
        for needle in ('Speaking lessons in Urdu are not made yet', 'The Translating screen for Urdu is not made yet', 'Do you read Urdu well'):
            if needle not in home: note(tag, 'the home lacks: ' + needle)
        if page.locator('.ows-tracks a.ows-btn').count() != 1: note(tag, 'a track that is not made has an Open button')
        if 'dialect' in home or page.evaluate("() => [...document.querySelectorAll('.lr-jaonly')].some(e => e.offsetParent)"): note(tag, 'the Urdu home shows Japanese-only parts')
        shot(page, 'home', full_page=True); checks(page, tag, 'home'); urdu_checks(page, tag, 'home')
        page.click('a[href="#reading"]'); page.wait_for_selector('.ows-steps'); page.wait_for_timeout(200)
        if page.locator('.ows-step').count() != 8 or page.locator('.ows-step.is-done').count() != 1: note(tag, 'the Reading list does not show eight lessons with one done')
        if page.locator('.ows-meter dd.is-none').all_inner_texts() != ['not measured yet', 'not measured yet']: note(tag, 'the two measures do not both say "not measured yet"')
        if page.locator('.ows-state-checked').count(): note(tag, 'something in the Urdu course says checked')
        shot(page, 'reading-list', full_page=True); checks(page, tag, 'reading list'); urdu_checks(page, tag, 'reading list')
        for h, line in (('speaking', 'Speaking lessons in Urdu are not made yet'), ('translating', 'The Translating screen for Urdu is not made yet')):
            page.goto(BASE + '/learn/?lang=en#' + h); page.wait_for_timeout(250)
            if line not in page.inner_text('#lr-app') or page.query_selector('#lr-app .ows-steps'): note(tag, 'the %s track does not say in one line that it is not made' % h)
            flag(page, tag, 'the %s track' % h)
        page.goto(BASE + '/learn/?lang=en#credit'); page.wait_for_timeout(250)
        cr = page.inner_text('#lr-app')
        if 'www.biblica.com and open.bible' not in cr or 'How the Roman letters are spelled' not in cr or page.locator('#lr-app .lr-points li').count() != len(U['roman']['rules']): note(tag, 'the credit page lacks the full credit or the Roman scheme')
        checks(page, tag, 'credit page'); flag(page, tag, 'credit page')
        # R6 in Urdu script: the pieces run right to left
        page.goto(BASE + '/learn/?lang=en#lesson/ur-r6'); page.wait_for_selector('#lr-pool'); page.select_option('#lr-script', 'urdu'); page.wait_for_selector('#lr-pool[dir="rtl"]'); page.wait_for_timeout(600)
        if page.locator('#lr-pool .ows-tile').count() != 7: note(tag, 'build the verse does not show seven pieces')
        shot(page, 'build-verse', full_page=True)
        s = lesson(page, tag, ('rtl',), 'en', width, urdu=True)
        print(tag, 'R6:', {k: (sorted(v) if isinstance(v, set) else v) for k, v in s.items()}, flush=True)
        if 'order' not in s['kinds']: note(tag, 'R6 lacks build the verse')  # opened first, no word is met yet, so no word is left out
        if 'You can now read this verse' not in page.inner_text('#lr-app'): note(tag, 'R6 does not end on the verse')
        # the same in Roman letters: left to right
        page.goto(BASE + '/learn/?lang=en#reading'); page.wait_for_selector('.ows-steps')
        page.goto(BASE + '/learn/?lang=en#lesson/ur-r6'); page.wait_for_selector('#lr-pool'); page.select_option('#lr-script', 'roman'); page.wait_for_timeout(300)
        if page.get_attribute('#lr-pool', 'dir'): note(tag, 'Roman first: the tiles are marked right to left')
        shot(page, 'build-verse-roman', full_page=True); checks(page, tag, 'build the verse, Roman')
        # R3: the small words, a blank in the piece
        page.goto(BASE + '/learn/?lang=en#lesson/ur-r3'); page.wait_for_selector('#lr-go')
        for k in range(12):  # the pieces, the script card and the word cards come first
            if page.is_disabled('#lr-go'): break
            card_seen(page); page.click('#lr-go'); page.wait_for_timeout(100)
        if page.locator('#lr-body .lr-gap').count() != 2: note(tag, 'R3: no blank for a small word')
        shot(page, 'r3-small-word', full_page=True); checks(page, tag, 'R3 gap'); urdu_checks(page, tag, 'R3 gap')
        # R8: read aloud in Urdu script, record and play back, the end of the unit
        page.goto(BASE + '/learn/?lang=en#lesson/ur-r8'); page.wait_for_selector('#lr-go'); page.select_option('#lr-script', 'urdu'); page.wait_for_timeout(600)
        if 'Read it aloud' not in page.inner_text('#lr-body'): note(tag, 'R8 is not the read-aloud screen')
        whole = page.inner_text('#lr-body .lr-ur.lr-big')
        if whole != U['verses'][0]['text']: note(tag, 'the verse on the read-aloud screen is not the built text')
        rec = page.query_selector('#lr-body [data-rec]')
        if not rec: note(tag, 'no record control on the read-aloud screen')
        else:
            rec.click(); page.wait_for_selector('#lr-body [data-rec][aria-pressed="true"]', timeout=8000); page.wait_for_timeout(800); rec.click(); page.wait_for_timeout(700)
            if not page.evaluate("() => { const a = document.querySelector('#lr-body audio'); return !!a && a.src.indexOf('blob:') === 0 && !a.closest('[hidden]'); }"): note(tag, 'recording did not produce playback')
        shot(page, 'read-aloud', full_page=True); checks(page, tag, 'read aloud'); urdu_checks(page, tag, 'read aloud')
        page.evaluate("() => { window.__spoken.length = 0; document.querySelectorAll('#lr-body [data-say]').forEach(b => { b.disabled = false; }); }")
        page.click('#lr-body [data-say]')
        said = page.evaluate('() => window.__spoken.map(x => ({ text: x.text, lang: x.lang }))')
        if said != [{'text': U['verses'][0]['text'], 'lang': 'ur-PK'}]: note(tag, 'Listen asked for %r' % said)
        if not page.evaluate('() => navigator.webdriver && /record|__spoken/.test(String(window.speechSynthesis.speak))'): note(tag, 'speech is not stubbed in this browser')
        page.select_option('#lr-script', 'roman'); page.wait_for_timeout(200)
        shot(page, 'read-aloud-roman', full_page=True); checks(page, tag, 'read aloud, Roman')
        card_seen(page); page.click('#lr-go'); page.wait_for_timeout(300)
        if not verse_alone(page): note(tag, 'R8 does not ask for the meaning of the verse before it ends')
        page.wait_for_timeout(300)
        end = page.inner_text('#lr-app')
        if 'Pray' not in end or 'www.biblica.com' not in end or 'Changes made here' not in end: note(tag, 'the end of the unit lacks the prayer line, the full credit or the changes')
        shot(page, 'unit-end', full_page=True); checks(page, tag, 'unit end'); urdu_checks(page, tag, 'unit end')
        if width == 375:  # larger text on a phone: a word card in Urdu script and build the verse
            page.goto(BASE + '/learn/?lang=en&text=large#lesson/ur-r2'); page.wait_for_selector('#lr-go'); page.select_option('#lr-script', 'urdu'); card_seen(page); page.click('#lr-go'); page.wait_for_timeout(500)
            shot(page, 'larger-text-word'); checks(page, tag, 'word card, larger text')
            page.goto(BASE + '/learn/?lang=en&text=large#lesson/ur-r6'); page.wait_for_selector('#lr-pool'); page.wait_for_timeout(400)
            shot(page, 'larger-text-build', full_page=True); checks(page, tag, 'build the verse, larger text')
            page.select_option('#lr-script', 'roman')
        # the verifier page: the Urdu items are listed, each a draft, with the credit
        first = 'word:ur:khudaa'
        page.goto(BASE + '/learn/check/?lang=en&item=' + first.replace(':', '%3A')); page.wait_for_selector('.lc-item[open]'); page.wait_for_timeout(1200)
        checks(page, tag, 'verifier item')
        it = page.evaluate("""() => { const d = document.querySelector('.lc-item[open]'), t = d.querySelector('dd.lc-text'), c = d.querySelector('[data-credit]');
          return { dir: getComputedStyle(t).direction, lang: t.getAttribute('lang'), face: getComputedStyle(t).fontFamily, credit: c ? c.textContent : '', say: [...d.querySelectorAll('[data-say]')].map(b => b.getAttribute('data-voice')), dt: [...d.querySelectorAll('dt')].map(x => x.textContent) }; }""")
        if it['dir'] != 'rtl' or it['lang'] != 'ur' or 'Nastaliq' not in it['face']: note(tag, 'verifier: the Urdu text is not right to left in the Urdu face: %r' % it)
        if 'Biblica' not in it['credit'] or 'CC BY-SA 4.0' not in it['credit']: note(tag, 'verifier: no credit on an Urdu item')
        if it['say'] != ['ur', 'ur'] or it['dt'][:2] != ['Urdu', 'Roman Urdu']: note(tag, 'verifier: the Urdu item lacks its own voice buttons or labels: %r' % it)
        page.click('.lc-item[open] [data-v="wrong"]'); page.fill('.lc-item[open] textarea', 'test comment')
        page.evaluate("() => document.querySelector('.lc-item[open]').scrollIntoView()"); page.wait_for_timeout(200)
        shot(page, 'verifier-item', full_page=False)
        page.click('.lc-item[open] [data-send]'); page.wait_for_timeout(400)
        v = page.evaluate("() => { const m = document.getElementById('owsfb-m'); return m ? m.value : null; }")
        if not v or 'word:ur:khudaa' not in v or 'Wrong' not in v or 'test comment' not in v: note(tag, 'verifier mark for an Urdu item not in the feedback panel: %r' % v)
        page.goto(BASE + '/learn/check/?lang=en'); page.wait_for_selector('#lc-urdu'); page.wait_for_timeout(900)
        ids = page.evaluate("() => [...document.querySelectorAll('.lc-item')].map(d => [d.dataset.id, d.querySelector('summary .ows-state') ? d.querySelector('summary .ows-state').textContent : '', !!d.querySelector('summary .lc-ur')])")
        got = [i for i in ids if i[2]]
        if [i[0] for i in got] != [i['id'] for i in U['items']]: note(tag, 'verifier lists %d Urdu items, the data has %d' % (len(got), len(U['items'])))
        if any(i[1] for i in got): note(tag, 'an Urdu item on the verifier page carries a Draft badge')
        n_all = page.evaluate("() => JSON.parse(document.getElementById('lc-data').textContent).items.filter(i => !i.set).length")  # the Japanese items, then the Urdu ones (review sets show only with ?set=)
        if len(ids) != n_all or n_all != len([i for i in ids if not i[2]]) + len(U['items']): note(tag, 'verifier lists %d items, expected %d' % (len(ids), n_all))
        page.evaluate("() => document.getElementById('lc-urdu').scrollIntoView()"); page.wait_for_timeout(300)
        shot(page, 'verifier-list'); checks(page, tag, 'verifier list')
        # back to Japanese: the page loads again with the Japanese course
        page.goto(BASE + '/learn/?lang=en#start'); page.wait_for_selector('#lr-app .ows-choice'); past_q0(page)
        page.locator('#lr-app .ows-choice').nth(0).click()
        for k in range(4): page.click('#lr-next'); page.wait_for_timeout(200)
        page.wait_for_function("() => !document.documentElement.classList.contains('lr-urdu-on') && /^#lesson\\/read-Gen\\.1\\.1$/.test(location.hash) && !!document.getElementById('lr-go')", timeout=10000)
        if page.locator('#lr-app [lang=ur]').count(): note(tag, 'Urdu text shows after going back to Japanese')
        b.close()


for lang in ('en', 'ja'):
    for width in (375, 1280):
        if only and '%s-%s' % (lang, width) not in only: continue
        try: run(lang, width)
        except Exception as e: note('%s-%s' % (lang, width), 'walk stopped: %r' % e)
def run_course(code, lang, width):
    """A course made from a unit file (Spanish es, Mandarin Chinese zh): the picker says draft, the draft line is shown in
    English or Japanese and in the course's own language with the way to its review page, all eight Reading lessons run to
    the end with the draft flag and the Bible credit, Spanish Speaking lesson 1 runs, and the review page lists only this
    course with how to review it. Not run unless named (es-375, zh-1280 ...)."""
    tag = '%s-%s-%s' % (code, lang, width)
    with sync_playwright() as p:
        b = launch(p, ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
        page = quiet(b.new_context(viewport={'width': width, 'height': 800}, has_touch=width < 700, permissions=['microphone'])).new_page()
        page.on('pageerror', lambda e: note(tag, 'page error: %s' % e))
        q = '?lang=' + lang
        page.goto(BASE + '/learn/' + q + '#start'); page.wait_for_selector('#lr-app .ows-choice'); past_q0(page); page.wait_for_timeout(1200)
        C = page.evaluate("c => (JSON.parse(document.getElementById('lr-data').textContent).courses || {})[c] || null", code)
        if not C: note(tag, 'this build has no %s course' % code); b.close(); return
        name = C['language']['name']['en']
        opt = page.locator('#lr-app .ows-choice[data-v="%s"]' % code)
        t = opt.inner_text()
        if 'Draft' not in opt.locator('.ows-state').inner_text() and '下書き' not in opt.locator('.ows-state').inner_text(): note(tag, 'the course choice has no Draft label')
        opt.click(); page.wait_for_timeout(200)
        checks(page, tag, 'onboarding 1')
        page.screenshot(path=OUT + 'course-%s-pick-%s-%s.png' % (code, lang, width), full_page=True)
        for _ in range(5):
            if not page.query_selector('#lr-next'): break
            page.click('#lr-next'); page.wait_for_timeout(350)
        page.wait_for_selector('#lr-go')
        if '#lesson/%s-r1' % code not in page.url: note(tag, 'the first lesson did not start: ' + page.url)
        for n in range(1, len(C['reading']) + 1):
            page.goto(BASE + '/learn/' + q + '#lesson/%s-r%d' % (code, n)); page.wait_for_timeout(1700)
            if not page.locator('#lr-app [data-credit]').count(): note(tag, 'R%d has no credit of the Bible text' % n)
            if n in (1, 6): page.screenshot(path=OUT + 'course-%s-r%d-%s-%s.png' % (code, n, lang, width), full_page=True)
            lesson(page, tag, (), lang, width, course=name)
            if not page.evaluate("id => JSON.parse(localStorage.getItem('ows-learn')).done[id] === true", '%s-r%d' % (code, n)): note(tag, 'R%d is not saved as done' % n)
        for L in C.get('speaking') or []:
            page.goto(BASE + '/learn/' + q + '#speaking'); page.wait_for_selector('.ows-steps')
            page.goto(BASE + '/learn/' + q + '#lesson/' + L['id']); page.wait_for_timeout(1700)
            lesson(page, tag, (), lang, width, course=name)
            if not page.evaluate("id => JSON.parse(localStorage.getItem('ows-learn')).done[id] === true", L['id']): note(tag, 'Speaking lesson %s is not saved as done' % L['id'])
        page.goto(BASE + '/learn/' + q + '#home'); page.wait_for_selector('.ows-tracks'); checks(page, tag, 'home')
        page.screenshot(path=OUT + 'course-%s-home-%s-%s.png' % (code, lang, width), full_page=True)
        page.goto(BASE + '/learn/check/' + q + '&course=' + code); page.wait_for_selector('#lc-' + code); page.wait_for_timeout(600)
        box = page.inner_text('#lc-' + code)
        if page.locator('#lc-%s ol li' % code).count() != 4: note(tag, 'review page: not four steps on how to review')
        langs = page.evaluate("() => [...new Set([...document.querySelectorAll('details.lc-item .lc-ja')].map(e => e.getAttribute('lang')))]")
        if langs != [code]: note(tag, 'review page lists other courses too: %r' % langs)
        if page.locator('details.lc-item').count() != len(C['items']): note(tag, 'review page lists %d items, the course has %d' % (page.locator('details.lc-item').count(), len(C['items'])))
        if (page.locator('[data-danger]').count() > 0) != bool(C.get('safety')): note(tag, 'review page: the safety note is %s' % ('missing' if C.get('safety') else 'shown where it is not meant'))
        page.screenshot(path=OUT + 'course-%s-review-%s-%s.png' % (code, lang, width), full_page=True)
        b.close()


for width in (375, 1280):
    for code in ('es', 'zh'):
        for lang in ('en', 'ja'):
            if '%s-%s-%s' % (code, lang, width) in only or '%s-%s' % (code, width) in only and lang == ('en' if width == 375 else 'ja'):
                try: run_course(code, lang, width)
                except Exception as e: note('%s-%s-%s' % (code, lang, width), 'walk stopped: %r' % e)
for width in (375, 1280):
    if 'ur-%s' % width in only:
        try: run_urdu(width)
        except Exception as e: note('ur-%s' % width, 'walk stopped: %r' % e)
print('PROBLEMS: %d' % len(problems)); [print(' -', x) for x in problems]
