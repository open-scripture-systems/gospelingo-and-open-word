"""Every question the learning app (/learn/) can ask, written out so a script or a reader can check it.

    python3 scripts/learn_questions.py OUT.json [en-ja es-zh ...]     all twenty pairs when none is named; needs the built site

The app itself makes the questions: the built page is opened in a silent browser, and a hook put into the copy the browser gets
(never into a file) plays each lesson in order, in every script of the course, for a learner who is new, learning and settled,
and when a missed question returns. For a question with choices the hook also writes down, in `pools`, every wrong choice that
quiz-difficulty could draw for it on some day, not only the ones drawn now. tests/test_questions.py holds the rules.
"""
import concurrent.futures, functools, http.server, json, os, re, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
LANGS = ('en', 'ja', 'es', 'zh', 'ur')
PAIRS = [(f, t) for f in LANGS for t in LANGS if f != t]
MARK = '  /* lessons work offline once the page has been opened'

HOOK = r'''
  window.__questions = function (rounds) {
    vc.has = function () { return true; };  /* a phone with a voice: the listening questions are asked too */
    var out = [], pools = {}, twice = {}, steps = null, ring = null, made = QD.buildOptions, where = '', level = '';
    QD = Object.assign({}, QD, { buildOptions: function (a) { ring = a; return made(a); } });
    var choice0 = choice, order0 = order, typed0 = typed, wrong0 = wrongFor;
    choice = function (o) { var s = choice0(o); s.o = o; s.type = 'choice'; return s; };
    order = function (o) { var s = order0(o); s.o = o; s.type = 'order'; return s; };
    typed = function (o) { var s = typed0(o); s.o = o; s.type = 'typed'; return s; };
    run = function (o) { steps = o.steps; };
    function plain(h) {
      var d = document.createElement('div'); d.innerHTML = h || '';
      [].forEach.call(d.querySelectorAll('.lr-say, .lr-act, script'), function (e) { e.remove(); });
      [].forEach.call(d.querySelectorAll('rt'), function (e) { e.textContent = ''; });
      [].forEach.call(d.querySelectorAll('span, p, li, b'), function (e) { e.appendChild(document.createTextNode(' ')); });
      return d.textContent.replace(/\s+/g, ' ').trim();
    }
    function item(id) {
      var it = ITEMS[id];
      return it ? { id: id, text: it.x.text, sound: soundOf(it.x), en: it.en, word: !!it.word, kind: choiceOf(it)[0], sense: choiceOf(it)[1], ref: it.x.ref || it.group || '' } : { id: id };
    }
    function write(s, again) {
      var o = s.o, h = function (x) { return typeof x === 'function' ? x() : x; }, q = { where: where, level: level + (again ? '+again' : ''), script: script(), key: s.key, type: s.type, prompt: plain(o.prompt), prompt2: plain(o.prompt2), card: plain(h(o.card)) };
      if (s.type === 'choice') {
        ring = null;
        var list = typeof o.options === 'function' ? o.options(again) : o.options;
        q.small = o.prompt === T('gapSmall');
        q.right = o.right; q.options = list.map(function (x) { var it = item(x.k); it.shown = plain(h(x.h)); return it; });
        if (ring) {
          var keys = function (id) { return ring.distinctBy(id); }, mine = keys(o.right), all = {};
          ring.tiers.forEach(function (t) { t.rings.forEach(function (r) { r().forEach(function (id) { if (!keys(id).some(function (k) { return mine.indexOf(k) >= 0; })) all[id] = 1; }); }); });
          var me = ITEMS[o.right], k = s.key.split('/').pop().replace(/\d+$/, '');  /* the wrong choices met before that look as long as the right one (in a gap: of its kind too): with none, an odd length cannot be helped */
          q.near = Object.keys(all).filter(function (id) { var x = ITEMS[id]; return met(x) && alike(shownLength(x, k), shownLength(me, k)) && (k !== 'gap' || family(x) === family(me)); }).length;
          q.met = Object.keys(all).filter(function (id) { return met(ITEMS[id]); }).length;
          pools[s.key] = Object.assign(pools[s.key] || {}, all);  /* the same question in another script or on another day has the same key */
        }
        q.auto = o.auto || '';
      } else if (s.type === 'order') { q.hint = o.hint || ''; var box = document.createElement('div'); s.render(box, { done: function () {}, ready: function () {} }); q.heard = !!box.querySelector('[data-say]'); q.look = plain((box.querySelector('.lr-look .lr-verse') || {}).innerHTML); q.top = plain(box.innerHTML); q.also = o.also || []; q.tiles = o.tiles.map(function (t) { return { t: t.t, shown: plain(h(t.h)) }; }); }
      else { q.item = item(s.item); q.auto = o.auto || ''; }
      q.after = plain(h(s.answer)) + ' ' + plain(inVerse(s));  /* what stands there after an answer that was not right */
      if (s.v) { q.of = s.v.ref; q.place = plain(verseLabel(s.v)); q.whole = plain(jp(s.v.whole, 'md')); }
      out.push(q);
    }
    function play(list, fn) {
      list.forEach(function (x) {
        where = x.id; steps = []; fn(x);
        steps.forEach(function (s, i) { if (s.o && steps.some(function (z, j) { return j < i && z.key === s.key; })) twice[where + ' ' + s.key] = 1; });
        steps.forEach(function (s) { if (s.info) s.html(); else if (s.o) { write(s, false); write(s, true); } });
      });
    }
    var scripts = CUR ? (CUR.scripts || []).map(function (s) { return s.id; }) : ['romaji', 'kana', 'kanji'];
    if (!scripts.length) scripts = [P.setup.script];
    scripts.forEach(function (sc) {
      P.setup.script = sc; P.items = {}; Object.keys(SEEN).forEach(function (k) { delete SEEN[k]; });
      level = 'new';
      play(DATA.reading, readingLesson); play(DATA.speaking, speakingLesson);
      ['learning', 'settled'].forEach(function (lv, n) {
        for (var i = 0; i < rounds; i++) {
          level = lv; where = 'review'; steps = [];
          Object.keys(ITEMS).forEach(function (id) { P.items[id] = { step: n ? 6 : 1, due: 0, f: { s: n ? 30 : 2, r: i + n * rounds + 1 } }; });
          Object.keys(ITEMS).forEach(function (id) { var it = ITEMS[id]; if (it.alone) return; kinds(it).filter(function (k, j, a) { return a.indexOf(k) === j; }).forEach(function (k) { var s = question(it, k); if (s.o) write(s, false); }); });
          play(DATA.reading, readingLesson);
        }
      });
    });
    var seen = {}, items = {};
    Object.keys(ITEMS).forEach(function (id) { items[id] = item(id); });
    Object.keys(pools).forEach(function (k) { pools[k] = Object.keys(pools[k]).sort(); });
    return { items: items, pools: pools, twice: Object.keys(twice), verses: VERSES, conversations: DATA.conversations || [], questions: out.filter(function (q) {
      var k = JSON.stringify([q.script, q.level, q.key, q.card, (q.options || q.tiles || []).map(function (x) { return x.id || x.t; }).sort()]);
      return seen[k] ? false : (seen[k] = true); }) };
  };
'''


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128  # several browsers ask at once; a refused file would be a page without its choices


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _some(args):
    """The questions of some pairs, in one browser of its own."""
    base, pairs, rounds = args
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    import quiet_browser
    from playwright.sync_api import sync_playwright
    with open(os.path.join(SITE, 'learn', 'index.html'), encoding='utf8') as f:
        page_html = f.read()
    assert page_html.count(MARK) == 1, 'the place for the hook is not in the page'
    page_html = page_html.replace(MARK, HOOK + MARK)
    out = {}
    with sync_playwright() as pw:
        b = quiet_browser.launch(pw)
        for f, t in pairs:
            ctx = quiet_browser.quiet(b.new_context())
            ctx.route(re.compile(r'/learn/\?lang='), lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=page_html))
            p = ctx.new_page()
            errs = []
            p.on('pageerror', lambda e: errs.append(str(e)))
            p.goto('%s/learn/?lang=en&from=%s&to=%s#reading' % (base, f, t), wait_until='domcontentloaded')
            p.wait_for_selector('.ows-steps')
            out['%s-%s' % (f, t)] = json.loads(p.evaluate('n => JSON.stringify(window.__questions(n))', rounds))
            assert not errs, (f, t, errs[:2])
            ctx.close()
        b.close()
    return out


def bank(pairs=PAIRS, rounds=3, workers=4):
    srv = Server(('127.0.0.1', 0), functools.partial(Quiet, directory=SITE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base, parts = 'http://127.0.0.1:%d' % srv.server_address[1], [[p] for p in pairs]
        out = {}
        with concurrent.futures.ProcessPoolExecutor(workers) as ex:
            for o in ex.map(_some, [(base, p, rounds) for p in parts]):
                out.update(o)
        return out
    finally:
        srv.shutdown(); srv.server_close()


if __name__ == '__main__':
    named = [tuple(a.split('-')) for a in sys.argv[2:]] or PAIRS
    got = bank(named)
    with open(sys.argv[1], 'w', encoding='utf8') as f:
        json.dump(got, f, ensure_ascii=False)
    for k in sorted(got):
        print(k, len(got[k]['questions']), 'questions', len(got[k]['items']), 'items')
