"""Play every lesson of every pair of languages on /learn/ to its end, as a beginner would: by touch at 375 wide, by keyboard alone at 1280 wide.

    python3 scripts/learn_walk_all.py OUT_DIR [en-ja es-zh ...]     all twenty pairs when none is named; needs the built site (--draft)

Every fifth question is answered wrong first, so "Again" is played too. On every screen it looks for: an error in the page, sideways scroll, a
button or choice under 44 pixels (40 with a mouse), words cut off in a choice, "undefined" on the page, and by keyboard a focus that cannot be seen or a
button that Tab does not reach. OUT_DIR gets the words of every screen (one file a pair) and a picture of every kind of screen.
The device is given a voice (the browser stays silent, scripts/quiet_browser.py) and a fast clock, for the half second a card stays still.
"""
import concurrent.futures, functools, json, os, re, sys, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from learn_questions import MARK, PAIRS, SITE, Quiet, Server

HOOK = r'''
  vc.has = function () { return true; };
  (function () {  /* the right answer of the question on the screen, for the walker only */
    var choice0 = choice, typed0 = typed, order0 = order;
    function told(s, now) { var r = s.render; s.render = function (el, ctl) { window.__now = now; return r.call(s, el, ctl); }; return s; }
    choice = function (o) { return told(choice0(o), { type: 'choice', right: o.right, key: o.key }); };
    typed = function (o) { return told(typed0(o), { type: 'typed', right: o.x.text, reading: o.x.reading, key: o.key }); };
    order = function (o) { return told(order0(o), { type: 'order', right: o.tiles.map(function (t) { return t.t; }), key: o.key }); };
  })();
  window.__lessons = function () { return DATA.reading.concat(DATA.speaking).map(function (r) { return r.id; }); };
'''
LOOK = r'''least => {
  const bad = [], seen = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const d = document.documentElement;
  if (d.scrollWidth > d.clientWidth + 1) bad.push('sideways scroll ' + d.scrollWidth);
  document.querySelectorAll('#lr-app button, #lr-app .ows-btn, #lr-app input').forEach(e => { const r = e.getBoundingClientRect(), edge = getComputedStyle(e, '::after'), w = Math.max(r.width, parseFloat(edge.width) || 0), h = Math.max(r.height, parseFloat(edge.height) || 0); if (seen(e) && (h < least - .5 || w < least - .5)) bad.push('small target ' + (e.id || e.className) + ' ' + Math.round(w) + 'x' + Math.round(h)); });
  document.querySelectorAll('.ows-choice, .ows-tile, .lr-piece, .lr-card, .ows-btn').forEach(e => { if (seen(e) && e.scrollWidth > e.clientWidth + 1) bad.push('cut off ' + e.textContent.slice(0, 40)); });
  const t = document.getElementById('lr-app').innerText;
  if (/undefined|\[object|NaN|null/.test(t)) bad.push('a word of the code on the page: ' + t.match(/.{0,30}(undefined|\[object|NaN|null).{0,20}/)[0]);
  return { bad, t }; }'''
SEEN = r'''() => { const e = document.activeElement, c = getComputedStyle(e); return e.matches(':focus-visible') && (c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) > 0 || c.boxShadow !== 'none'); }'''


class Walk:
    def __init__(self, page, pair, keys, out):
        self.p, self.pair, self.keys, self.out, self.bad, self.text, self.shots = page, pair, keys, out, [], [], set()

    def say(self, what):
        self.bad.append('%s %s %s: %s' % (self.pair, 'keyboard-1280' if self.keys else 'touch-375', self.lesson, what))

    def look(self, kind):
        r = self.p.evaluate(LOOK, 40 if self.keys else 44)  # the design system: 44 under a finger, 40 under a mouse
        for b in r['bad']:
            self.say(kind + ': ' + b)
        self.text.append('--- %s %s\n%s' % (self.lesson, kind, re.sub(r'\n\s*\n+', '\n', r['t'])))
        if kind not in self.shots:
            self.shots.add(kind)
            self.p.screenshot(path=os.path.join(self.out, '%s-%s-%s.png' % (self.pair, 1280 if self.keys else 375, kind)))

    def press(self, css):
        """Press one thing: a tap, or Tab until it has the focus and then Enter."""
        if not self.keys:
            return self.p.click(css, timeout=30000)
        for way in ('Tab', 'Shift+Tab'):
            for _ in range(60):
                if self.p.evaluate('s => !!document.activeElement && document.activeElement.matches(s)', css):
                    if not self.p.evaluate(SEEN):
                        self.say('the focus cannot be seen on ' + css)
                    return self.p.keyboard.press('Enter')
                self.p.keyboard.press(way)
        self.say('Tab does not reach ' + css)
        self.p.click(css)

    def order(self, want):
        for t in want:
            if self.p.query_selector('#lr-pool .ows-tile'):
                self.press('#lr-pool .ows-tile[data-t=%s]' % json.dumps(t, ensure_ascii=False))

    def play(self, lesson):
        p, self.lesson, n = self.p, lesson, 0
        p.evaluate('l => { window.__now = null; location.hash = "#lesson/" + l; }', lesson)
        p.wait_for_selector('#lr-go')
        for step in range(150):
            go = p.query_selector('#lr-go')
            if not go:
                break
            now = p.evaluate('() => { const n = window.__now; window.__now = null; return n; }')
            if p.query_selector('#lr-show'):
                self.look('alone')
                self.press('#lr-show')
                self.press('#lr-shown .ows-choice[data-k="yes"]')
                self.look('alone-shown')
            elif now:
                n += 1
                wrong = n % 5 == 0 and not p.evaluate('() => !!document.querySelector("#lp-out, .lp-out")')
                self.look(now['type'] + ('-' + re.sub(r'\d+$', '', now['key'].rsplit('/', 1)[-1]) if now['type'] != 'order' else ''))
                if now['type'] == 'choice':
                    self.press('#lr-body .ows-choice%s' % (':not([data-k="%s"])' % now['right'] if wrong else '[data-k="%s"]' % now['right']))
                elif now['type'] == 'typed':
                    if self.keys:
                        while not p.evaluate('() => document.activeElement.id === "lr-type"'):
                            p.keyboard.press('Tab')
                    p.fill('#lr-type', 'qq' if wrong else now['right'])
                else:
                    self.order(now['right'][::-1] if wrong else now['right'])
                if p.evaluate('() => document.getElementById("lr-go").disabled'):
                    self.say('the button stays off after an answer: ' + now['key'])
                    break
                self.press('#lr-go')
                if now['type'] == 'order' and p.query_selector('#lp-show'):
                    self.look('order-wrong')
                    left = p.evaluate('() => [...document.querySelectorAll("#lr-pool .ows-tile")].map(b => b.dataset.t)')
                    kept = p.evaluate('() => [...document.querySelectorAll("#lr-ans > *")].map(c => c.className === "lp-gap" ? null : c.dataset.t)')
                    self.order([w for w, k in zip(now['right'], kept) if k is None] if sorted(left) else [])
                    self.press('#lr-go')
                if not p.query_selector('#lr-result .ows-result'):
                    self.say('no answer shown after ' + now['key'])
                    continue
                right = bool(p.query_selector('#lr-result .is-right'))
                if right == wrong and now['type'] != 'order':
                    self.say('marked %s: %s' % ('right' if right else 'wrong', now['key']))
                self.look('answer-right' if right else 'answer-wrong')
            else:
                self.look('card')
                p.wait_for_timeout(50)
            self.press('#lr-go')
        else:
            self.say('the lesson does not end')
        self.look('end')
        nxt = p.query_selector('#lr-next-lesson')
        return nxt and nxt.get_attribute('href')


def walk(args):
    base, pair, keys, out = args
    import quiet_browser
    from playwright.sync_api import sync_playwright
    with open(os.path.join(SITE, 'learn', 'index.html'), encoding='utf8') as f:
        html = f.read().replace(MARK, HOOK + MARK)
    with sync_playwright() as pw:
        b = quiet_browser.launch(pw)
        ctx = quiet_browser.quiet(b.new_context(viewport={'width': 1280, 'height': 900} if keys else {'width': 375, 'height': 812}, has_touch=not keys, is_mobile=not keys, reduced_motion='reduce'))
        ctx.add_init_script('(() => { const n = performance.now.bind(performance); performance.now = () => n() * 20; })()')
        ctx.route(re.compile(r'/learn/\?lang='), lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=html))
        p = ctx.new_page()
        w = Walk(p, pair, keys, out)
        w.lesson = 'start'
        p.on('pageerror', lambda e: w.say('error in the page: ' + str(e)))
        f, t = pair.split('-')
        p.goto('%s/learn/?lang=%s&from=%s&to=%s#reading' % (base, 'en' if f == 'ur' else f, f, t), wait_until='domcontentloaded')
        p.wait_for_selector('.ows-steps')
        ids = p.evaluate('() => window.__lessons()')
        for i, x in enumerate(ids):
            to = w.play(x)
            if i + 1 < len(ids) and (to or '').replace('#lesson/', '') not in ids[i + 1:]:
                w.say('the way on leads to %s, not to a lesson that is still open' % to)
        b.close()
    with open(os.path.join(out, '%s-%s.txt' % (pair, 1280 if keys else 375)), 'w', encoding='utf8') as f:
        f.write('\n'.join(w.text))
    return pair, keys, len(ids), len(w.text), w.bad


if __name__ == '__main__':
    out, pairs = sys.argv[1], sys.argv[2:] or ['%s-%s' % x for x in PAIRS]
    os.makedirs(out, exist_ok=True)
    srv = Server(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base, all_ok, lessons, screens = 'http://127.0.0.1:%d' % srv.server_address[1], True, 0, 0
    with concurrent.futures.ProcessPoolExecutor(min(6, (os.cpu_count() or 4) // 2 or 1)) as ex:
        for pair, keys, n, m, bad in ex.map(walk, [(base, x, k, out) for k in (False, True) for x in pairs]):
            print('%s %s %s: %d lessons, %d screens' % ('FAIL' if bad else 'ok  ', pair, 'keyboard at 1280' if keys else 'touch at 375', n, m), flush=True)
            for x in sorted(set(bad))[:12]:
                print('     ', x, flush=True)
            all_ok, lessons, screens = all_ok and not bad, lessons + n, screens + m
    print('%d lessons played, %d screens' % (lessons, screens))
    sys.exit(0 if all_ok else 1)
