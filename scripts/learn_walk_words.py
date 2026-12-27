"""Walk of the word help in the verse units (data/concordance/, scripts/concordance_align.py):
python3 scripts/learn_walk_words.py BASE_URL OUTDIR

Three pairs that need the Japanese, Chinese and Urdu columns of the concordance, at 390 and 1440 wide: Chinese to English,
Japanese to Spanish and Urdu to English, each in the lesson of John 3:16. Each must show "Meet the word" steps whose word
stands in the verse being learned and whose meaning is the learner's own Bible's word for the same Strong's number, with no
page error and no sideways scroll. A screenshot of the first two word steps of each is written to OUTDIR."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from quiet_browser import card_seen, launch, quiet
import learn_pairs
# the right order of the tiles on the screen (the same as scripts/learn_walk_pairs.py)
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
REF = 'Jhn.3.16'
PAIRS = [('zh', 'en'), ('ja', 'es'), ('ur', 'en')]


def check(c, m):
    global ok
    print(('ok   ' if c else 'FAIL ') + m, flush=True)
    ok = ok and c


def expected(f, t):
    """(word, meaning) the app may teach in REF: the concordance rows where both languages have words."""
    conc = learn_pairs.load_concordance()
    return [(x, ' / '.join(e[1][f])) for e in conc.get(REF, []) if f in e[1] and t in e[1] for x in e[1][t]]


with sync_playwright() as pw:
    b = launch(pw)
    for w in (390, 1440):
        for f, t in PAIRS:
            tag = '%s-%s-%d' % (f, t, w)
            want = expected(f, t)
            check(len(want) >= 3, '%s: the concordance has words for %s: %s' % (tag, REF, want[:4]))
            p = quiet(b.new_context(viewport={'width': w, 'height': 900})).new_page(); p.set_default_timeout(10000)
            errs = []; p.on('pageerror', lambda e: errs.append(str(e)))
            p.goto(BASE + '/learn/?from=%s&to=%s' % (f, t)); p.wait_for_timeout(1200)
            first = 'read-mx-%s-%s-%s' % (f, t, REF)
            p.goto(BASE + '/learn/?from=%s&to=%s#lesson/%s' % (f, t, first)); p.wait_for_selector('#lr-go'); p.wait_for_timeout(1200)
            seen, shots, wide = [], 0, False
            for i in range(80):
                p.wait_for_timeout(120)
                if not p.query_selector('#lr-go'):
                    break
                txt = p.inner_text('#lr-app')
                hits = [(x, m) for x, m in want if x in txt and m in txt]
                if hits and ('Meet the word' in txt or 'ことばに出会う' in txt):
                    seen += [h for h in hits if h not in seen]
                    if shots < 2:
                        shots += 1
                        p.screenshot(path=os.path.join(OUT, '%s-word%d.png' % (tag, shots)), full_page=True)
                wide = wide or not p.evaluate('document.documentElement.scrollWidth <= innerWidth')
                if p.query_selector('#lr-pool'):
                    for x in p.evaluate(ORDER_JS) or []:
                        p.click('#lr-pool .ows-tile[data-t="%s"]' % x.replace('"', '\\"'))
                elif p.query_selector('#lr-body .ows-choice'):
                    p.click('#lr-body .ows-choice')
                btn = p.query_selector('#lr-go')
                if btn.is_disabled():
                    break
                card_seen(p); btn.click(); p.wait_for_timeout(100)
                if p.query_selector('#lr-result .ows-result'):
                    p.click('#lr-go')
            check(len(seen) >= 2, '%s: word steps teach concordance words with the learner\'s meaning: %s' % (tag, seen[:4]))
            check(not wide, '%s: no sideways scroll on any step' % tag)
            check(not errs, '%s: no page errors %s' % (tag, errs[:2]))
            p.screenshot(path=os.path.join(OUT, '%s-end.png' % tag), full_page=True)
            p.close()
    b.close()
print('ALL OK' if ok else 'SOME FAILED')
sys.exit(0 if ok else 1)
