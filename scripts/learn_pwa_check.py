"""Check the learning app as an installable, offline app, against a site served over https (a service worker needs it).

    python3 scripts/learn_pwa_check.py https://open-scripture-systems.github.io [en ja]
    python3 scripts/learn_pwa_check.py http://127.0.0.1:8795 --update site     a new release replaces the cache (see below)

What it does, in a silent headless Chromium (scripts/quiet_browser.py), for each language:
  1 the service worker registers, activates and controls the page after a reload; its scope; that it does not control /
  2 the cache names and what each holds
  3 offline: reloads /learn/ and /learn/check/, does the four choices and the whole of Reading lesson 1, and lists every
    request that failed while offline
  4 install: Page.getInstallabilityErrors and Page.getAppManifest over the DevTools protocol
--update SITE_DIR runs against a build served from this computer (the page turns its worker on there with ?sw=test): it
opens the app, then changes the built page and writes the worker again as a new release would, and checks that the old
cache is gone, the new one is whole, and the new page is what comes back online and offline. It changes files in SITE_DIR.
It prints what it saw and ends with PROBLEMS: n. No phone and no simulator is used: this is desktop Chromium only.
"""
import json, os, re, sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from quiet_browser import launch, quiet, verse_alone

BASE = sys.argv[1].rstrip('/')
UPDATE = sys.argv[sys.argv.index('--update') + 1] if '--update' in sys.argv else None
LANGS = [a for a in sys.argv[2:] if a in ('en', 'ja', 'es', 'zh', 'fr')] or ['en', 'ja']  # es, zh, fr when named
problems = []
ORDER_JS = '''() => {
  const D = JSON.parse(document.getElementById('lr-data').textContent);
  const tiles = [...document.querySelectorAll('#lr-pool .ows-tile')].map(b => b.dataset.t), key = a => a.slice().sort().join('|'), cands = [];
  D.verses.forEach(v => { const t = v.pieces.map(p => p.text); for (let i = 0; i + tiles.length <= t.length; i++) cands.push(t.slice(i, i + tiles.length)); });
  return cands.find(c => key(c) === key(tiles)) || null; }'''
CACHES_JS = '''async () => { const out = {}; for (const n of await caches.keys()) { const c = await caches.open(n); out[n] = (await c.keys()).map(r => new URL(r.url).pathname).sort(); } return out; }'''


def note(tag, msg):
    problems.append('%s: %s' % (tag, msg)); print('PROBLEM', tag, msg, flush=True)


def lesson(page, tag):
    """Reading lesson 1 from its first step to its end screen. Returns the number of steps."""
    n = 0
    for n in range(1, 200):
        page.wait_for_timeout(100)
        if not page.query_selector('#lr-go'):
            return n
        if verse_alone(page): continue
        btn = page.query_selector('#lr-go')
        if page.query_selector('#lr-pool'):
            for t in page.evaluate(ORDER_JS) or []:
                page.locator('#lr-pool .ows-tile[data-t="%s"]' % t).first.click()
            btn.click(); page.wait_for_timeout(150); btn.click(); continue
        if page.query_selector('#lr-body .ows-choice'):
            page.locator('#lr-body .ows-choice').first.click(); btn.click(); page.wait_for_timeout(150); btn.click(); continue
        btn.click()
    note(tag, 'the lesson did not end')
    return n


def run(lang):
    tag = lang
    with sync_playwright() as p:
        b = launch(p)
        ctx = quiet(b.new_context(viewport={'width': 375, 'height': 800}))
        page = ctx.new_page()
        failed, offline = [], [False]
        page.on('requestfailed', lambda r: failed.append((offline[0], r.url, r.failure)) )
        page.on('pageerror', lambda e: note(tag, 'page error: %s' % e))
        q = '?lang=' + lang + ('' if BASE.startswith('https:') else '&sw=test')  # a build served from this computer keeps nothing unless asked
        # 1 register, activate, control
        page.goto(BASE + '/learn/' + q); page.wait_for_selector('#lr-app .ows-choice')
        reg = page.evaluate('''async () => { const r = await navigator.serviceWorker.ready; return { scope: r.scope, state: r.active && r.active.state, script: r.active && r.active.scriptURL, controlled: !!navigator.serviceWorker.controller }; }''')
        page.wait_for_timeout(1500)
        print(tag, '1 first visit:', reg, flush=True)
        print(tag, '2 caches after the first visit:', json.dumps(page.evaluate(CACHES_JS), ensure_ascii=False), flush=True)
        page.reload(); page.wait_for_selector('#lr-app .ows-choice'); page.wait_for_timeout(1500)
        reg2 = page.evaluate('''async () => { const r = await navigator.serviceWorker.ready; return { state: r.active.state, controlled: !!navigator.serviceWorker.controller, controller: navigator.serviceWorker.controller && navigator.serviceWorker.controller.scriptURL }; }''')
        print(tag, '1 after a reload:', reg2, flush=True)
        if reg2['state'] != 'activated' or not reg2['controlled']: note(tag, 'the worker is not activated or does not control the page after a reload')
        if not reg['scope'].endswith('/learn/'): note(tag, 'the worker scope is %s' % reg['scope'])
        page.goto(BASE + '/learn/check/' + q); page.wait_for_selector('.lc-item'); page.wait_for_timeout(1200)
        kept = page.evaluate(CACHES_JS)
        print(tag, '2 caches after both pages were opened online:', json.dumps(kept, ensure_ascii=False), flush=True)
        for name, keys in kept.items():
            for k in keys:
                if '/learn/' not in k and not re.search(r'/i18n/[a-z-]+\.json$', k): note(tag, 'the cache %s holds %s' % (name, k))  # the site's strings of the language shown may be kept
        other = ctx.new_page()
        other.goto(BASE + '/'); other.wait_for_timeout(800)
        ctl = other.evaluate('() => navigator.serviceWorker.controller ? navigator.serviceWorker.controller.scriptURL : null')
        print(tag, '1 the site home is controlled by:', ctl, flush=True)
        if ctl: note(tag, 'the worker controls the site home')
        other.close()
        # 4 install
        cdp = ctx.new_cdp_session(page)
        page.goto(BASE + '/learn/' + q); page.wait_for_selector('#lr-app .ows-choice'); page.wait_for_timeout(800)
        man = cdp.send('Page.getAppManifest')
        errs = cdp.send('Page.getInstallabilityErrors')
        m = json.loads(man.get('data') or '{}')
        print(tag, '4 manifest url:', man.get('url'), 'errors:', man.get('errors'), flush=True)
        print(tag, '4 manifest:', json.dumps(m, ensure_ascii=False), flush=True)
        print(tag, '4 installability errors:', errs.get('installabilityErrors'), flush=True)
        if man.get('errors') or errs.get('installabilityErrors'): note(tag, 'manifest or installability errors')
        for src in [i['src'] for i in m.get('icons', [])] + ['./apple-touch-icon.png', './manifest.webmanifest', './sw.js']:
            code = page.evaluate('(u) => fetch(u).then(r => r.status + " " + r.headers.get("content-type"))', src)
            print(tag, '4', src, code, flush=True)
            if not code.startswith('200'): note(tag, '%s answers %s' % (src, code))
        head = page.evaluate('''() => [...document.querySelectorAll('link[rel="manifest"], link[rel="apple-touch-icon"], meta[name="theme-color"], meta[name^="apple-mobile"], meta[name="mobile-web-app-capable"], meta[name="viewport"]')].map(e => e.outerHTML)''')
        print(tag, '6 head tags:', head, flush=True)
        # 3 offline
        # the web fonts come from another host and the worker does not keep them: offline they are cut off here, as on a
        # device whose browser has no copy of its own, to see that the page still stands
        ctx.route(lambda u: 'fonts.googleapis.com' in u or 'fonts.gstatic.com' in u, lambda r: r.abort())
        ctx.set_offline(True); offline[0] = True
        page.reload(); 
        try: page.wait_for_selector('#lr-app .ows-choice', timeout=15000)
        except Exception: note(tag, '/learn/ did not load offline')
        page.wait_for_timeout(3000)
        print(tag, '3 offline /learn/: title %r, h1 %r, language button pressed: %s, fonts ready: %s' % (page.title(), page.evaluate("() => { const h = [...document.querySelectorAll('h1')].find(e => e.offsetParent); return h && h.textContent.trim(); }"),
              page.evaluate("() => { const b = document.querySelector('.owslang-btn[aria-pressed=true]'); return b && b.textContent; }"), page.evaluate('() => document.fonts.status')), flush=True)
        print(tag, '3 offline header in the chosen language:', page.evaluate("() => { const a = document.querySelector('.a2home, .a2bar a'); return a && a.textContent.trim(); }"), '| feedback button:', page.evaluate("() => { const f = document.querySelector('.owsfb-btn'); return f && f.textContent; }"),
              '| romaji helper:', page.evaluate("() => !!(window.wanakana && window.gjPronounce && window.gjPronounce('かみ'))"), '| mark image loaded:', page.evaluate("() => { const i = document.querySelector('.lr-title img'); return !!i && i.naturalWidth > 0; }"), flush=True)
        for k in range(8):  # the choices of the first setup: four or five, by the course
            if not page.query_selector('#lr-next'): break
            page.click('#lr-next'); page.wait_for_timeout(120)
        steps = lesson(page, tag)
        done = page.evaluate("() => (JSON.parse(localStorage.getItem('ows-learn')) || {}).done || {}")
        first = done.get('read-Gen.1.1') if lang in ('en', 'ja') else any(k.startswith('read-') for k in done)  # a first visit in another language starts on the course of that language
        print(tag, '3 offline Reading lesson 1: %d steps, saved as done: %s' % (steps, bool(first)), flush=True)
        if not first: note(tag, 'Reading lesson 1 could not be finished offline')
        page.goto(BASE + '/learn/check/' + q + '&item=phrase%3Akonnichiwa')
        try: page.wait_for_selector('.lc-item[open]', timeout=15000); print(tag, '3 offline /learn/check/: loads, %d items' % page.locator('.lc-item').count(), flush=True)
        except Exception: note(tag, '/learn/check/ did not load offline')
        page.wait_for_timeout(1500)
        off = sorted({(u.split('?')[0], f) for o, u, f in failed if o})
        print(tag, '3 requests that failed while offline:', flush=True)
        for u, f in off: print('    ', u, f, flush=True)
        on = sorted({u for o, u, f in failed if not o})
        if on: print(tag, 'requests that failed while online:', on, flush=True)
        b.close()


def update(site):
    import learn_pack
    tag = 'update'
    with sync_playwright() as p:
        b = launch(p)
        ctx = quiet(b.new_context(viewport={'width': 375, 'height': 800}))
        page = ctx.new_page()
        url = BASE + '/learn/?sw=test'
        page.goto(url); page.wait_for_selector('#lr-app .ows-choice'); page.evaluate('() => navigator.serviceWorker.ready'); page.wait_for_timeout(1500)
        page.reload(); page.wait_for_selector('#lr-app .ows-choice'); page.wait_for_timeout(1000)
        before = page.evaluate(CACHES_JS)
        print(tag, 'before the release:', json.dumps(before, ensure_ascii=False), flush=True)
        if len(before) != 1: note(tag, 'expected one cache before the release')
        index = os.path.join(site, 'learn', 'index.html')
        with open(index, encoding='utf8') as f: html = f.read()
        with open(index, 'w', encoding='utf8') as f: f.write(html.replace('</html>', '<!-- release-two --></html>'))
        with open(os.path.join(site, 'learn', 'sw.js'), 'w', encoding='utf8') as f: f.write(learn_pack.worker(os.path.join(site, 'learn')))
        page.reload(); page.wait_for_selector('#lr-app .ows-choice'); page.wait_for_timeout(2500)
        seen_online = 'release-two' in page.content()
        for k in range(20):  # the new worker installs, takes over and throws the old cache away; give it up to ten seconds
            after = page.evaluate(CACHES_JS)
            if len(after) == 1 and list(after) != list(before): break
            page.wait_for_timeout(500)
        print(tag, 'the worker now:', page.evaluate('async () => { const r = await navigator.serviceWorker.getRegistration(); return { active: r.active && r.active.state, waiting: !!r.waiting, installing: !!r.installing }; }'), flush=True)
        print(tag, 'after the release, first load online shows the new page: %s; caches: %s' % (seen_online, json.dumps(after, ensure_ascii=False)), flush=True)
        if not seen_online: note(tag, 'the first load after a release showed the old page')
        if len(after) != 1 or list(after) == list(before): note(tag, 'the old cache was not replaced')
        want = {'/learn/', '/learn/check/', '/learn/wanakana.min.js', '/learn/fsrs.js', '/learn/choices.js', '/learn/manifest.webmanifest', '/i18n/ja.json'} | {'/learn/' + a for a in learn_pack.ASSETS}
        have = set(sum(after.values(), []))
        if not want <= have: note(tag, 'the new cache lacks %s' % sorted(want - have))
        ctx.set_offline(True)
        page.reload()
        try: page.wait_for_selector('#lr-app .ows-choice', timeout=15000)
        except Exception: note(tag, 'the page did not load offline after the release')
        offline_new = 'release-two' in page.content()
        print(tag, 'offline after the release shows the new page: %s' % offline_new, flush=True)
        if not offline_new: note(tag, 'offline, the old page came back after a release')
        b.close()


if UPDATE:
    try: update(UPDATE)
    except Exception as e: note('update', 'stopped: %r' % e)
else:
    for lang in LANGS:
        try: run(lang)
        except Exception as e: note(lang, 'stopped: %r' % e)
print('PROBLEMS: %d' % len(problems)); [print(' -', x) for x in problems]
