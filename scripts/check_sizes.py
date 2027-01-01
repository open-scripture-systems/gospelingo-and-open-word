"""The page gate of the design system's tree (design/README.md, "The tree"): every built page that is not a landing page is
opened in headless Chromium at 1280, 790 and 390 pixels with larger text off, and fails when it is bigger than its tier allows.

The group's owner, 2026-12-15, on tool pages that opened like landing pages: "Bro, text is way too big. What is going on
here? It's way too confusing." So a page fails when, with larger text off:
  - running text (p, li, dd, td, label, and any element with its own words at normal weight) is over 16 px (Greek and
    Hebrew, with their accents and vowel points, over 18 px),
  - an h1 is over its tier's largest h1 (tool 24 px, product 28 px, project 36 px),
  - a one-line control (button, select, text field) is taller than its tier's control height (tool 34 px, product 40 px,
    project 44 px; a product on a phone 44 px), with 2 px for borders,
  - the header is over 60 px tall from 721 px up, its links over 14 px, or its language and larger-text buttons over
    32 px (design/chrome.css, "The working header").
A landing page, or a page that only sends the browser on to one, is not checked.
Every page loads in every language of the menu (English, Japanese, Spanish, Chinese; the group's owner, 2026-12-15: "make
them all work in all languages"), and in Japanese, Spanish and Chinese a page fails when visible text is still English
(a run of English words outside an element marked lang="en", translate="no" or a Bible text's own language: mark English
Bible text and names with lang="en", which screen readers need anyway), when the page scrolls sideways, or when a
button's or label's words are cut off.
Smaller is not always better: where axe-core is on this machine (AXE_PATH, or the layout-check skill's copy), every
page, landing pages too, also fails on axe's target-size rule (WCAG 2.2: a target at least 24 by 24 pixels, or spaced) and its color-contrast
rule (AA: 4.5 to 1, 3 to 1 for large text; added after M1's staging check found the word chips at 1.14 and 1.91),
the check the release preview runs, so make check catches a control or link shrunk too far.
An element that is the subject of a tool (the Greek word being studied, a verse shown big on purpose) may opt out with
data-ows-size="display"; use it rarely.

Usage: python3 scripts/check_sizes.py [site folder] [--only folder,folder] [--widths 1280,390] [--langs en,ja]
Exit 1 when any page fails. tests/test_page_sizes.py runs it on the built site in make check.
"""
import argparse
import functools
import http.server
import json
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODES = ('ja', 'es', 'zh', 'fr')
LIMITS = {  # tier: (running text, h1, control)
    'tool': (16, 24, 34),
    'product': (16, 28, 40),
    'project': (16, 36, 44),
}
SLACK_TEXT, SLACK_H1, SLACK_CTL = 0.5, 0.5, 2
# The design system's own page shows the sizes of every tier on purpose (a specimen sheet), so it is not checked.
EXEMPT = ('design',)
# The working header on every page that is not a landing page (design/chrome.css): one row from 721 pixels up.
HEADER_MAX, NAV_MAX, HEADER_BTN_MAX = 60, 14, 32
# Pages whose content depends on what is open: also checked, in English, at these places. The Reader's word buttons
# are as wide as their word, so a chapter with one-letter words (Matthew 4: G1487) or Hebrew right to left (Genesis 1)
# can fail where John 1 passes (M1's staging sweep, 2026-12-15).
# The fragments are the Reader's own book codes (site/reader/data: Mat, Gen, 1Jn); a wrong code silently opens John 1.
MORE = {'reader/': ('#Mat.4', '#Gen.1', '#1Jn.1')}
ORIGINAL = 18  # Greek and Hebrew with their accents and vowel points read at up to 18 px

MEASURE = r"""
(() => {
  const tier = ([...document.documentElement.classList].find(c => c.startsWith('ows-tier-')) || '').slice(9);
  const seen = el => { if (el.closest('[hidden], [aria-hidden="true"], template, noscript, svg, [data-ows-size="display"]')) return false;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) return false;
    const cs = getComputedStyle(el); return cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity !== 0; };
  const name = el => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; else if (el.classList.length) s += '.' + [...el.classList].slice(0, 2).join('.');
    const p = el.parentElement; return (p && p !== document.body ? (p.id ? '#' + p.id : p.tagName.toLowerCase() + (p.classList[0] ? '.' + p.classList[0] : '')) + ' > ' : '') + s; };
  const words = el => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
  const out = { tier, text: [], h1: [], ctl: [] };
  const bar = document.querySelector('body > header'), nav = document.querySelector('.a2links a'), hb = [...document.querySelectorAll('.a2bar .owsglobe, .a2bar .owsbig-btn')];
  out.head = { h: bar ? Math.round(bar.getBoundingClientRect().height) : 0, nav: nav ? parseFloat(getComputedStyle(nav).fontSize) : 0,
    btn: Math.max(0, ...hb.map(b => Math.round(b.getBoundingClientRect().height))) };
  for (const el of document.body.querySelectorAll('*')) {
    if (!seen(el)) continue;
    const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize);
    if (el.tagName === 'H1') { out.h1.push([name(el), fs]); continue; }
    if (el.closest('h1, h2, h3, h4, h5, h6, [role="heading"], body > header, body > footer, .owsbar, .ows-statement, blockquote.ows-verse')) continue;  // the statement and the quoted verse are display parts
    const running = /^(P|LI|DD|TD|LABEL|BLOCKQUOTE|FIGCAPTION)$/.test(el.tagName) || (words(el) && +cs.fontWeight < 600);
    if (running && words(el)) out.text.push([name(el) + ' "' + el.textContent.trim().slice(0, 30) + '"', fs, /[\u0370-\u03ff\u1f00-\u1fff\u0590-\u05ff]/.test(el.textContent)]);
  }
  for (const el of document.querySelectorAll('button, select, input, a.ows-btn, [role="button"]')) {
    if (!seen(el) || el.closest('.ows-foot, body > footer')) continue;
    const t = (el.type || '').toLowerCase();
    if (el.tagName === 'INPUT' && !/^(|text|search|number|email|url|tel)$/.test(t)) continue;
    if ((el.innerText || '').trim().includes('\n') || el.querySelector('p, div, li, h2, h3, h4, img, svg:not(.owsglobe-ic):not(.ows-ic)') && el.getBoundingClientRect().height > 60) continue;
    const fixed = getComputedStyle(el).position === 'fixed';
    out.ctl.push([name(el) + ' "' + (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 24) + '"', Math.max(...[...el.getClientRects()].map(r => r.height)), fixed]);   // line by line: two linked words of a verse may stand on two lines
  }
  return out;
})()
"""


def axe_source():
    for path in (os.environ.get('AXE_PATH', ''),
                 str(Path.home() / '.claude' / 'skills' / 'layout-check' / 'node_modules' / 'axe-core' / 'axe.min.js'),
                 str(ROOT / 'node_modules' / 'axe-core' / 'axe.min.js')):
        if path and os.path.exists(path):
            return open(path, encoding='utf8').read()
    return None


LEFTOVER = r"""
(() => {
  const STOP = /^(the|and|of|to|with|your|this|for|is|are|from|in|on|an|by|you|what|which|each|that|it|or|be|can|how|we|our|not|all|more|here|about|its|has|have|will|one|at|as)$/i;
  const skip = 'script, style, noscript, template, svg, code, pre, [translate="no"], [hidden], [aria-hidden="true"], .ows-en, [lang]:not([lang="ja"]):not([lang^="es"]):not([lang^="zh"]):not([lang^="fr"]):not(html)';
  const found = new Set(), walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walk.nextNode())) {
    const t = n.textContent.replace(/\s+/g, ' ').trim(), el = n.parentElement;
    if (t.length < 12 || !el || el.closest(skip)) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') continue;
    // whole words in any script, so Spanish "así" is not read as English "as"; a licence name (CC BY 4.0) is not prose
    const words = (t.replace(/CC[ -]BY(-SA)?[ -]?[0-9.]*/g, ' ').match(/\p{L}+/gu) || []).filter(w => /^[A-Za-z]+$/.test(w)), stops = new Set(words.filter(w => STOP.test(w)).map(w => w.toLowerCase()));
    // English prose: several English function words, at least one word in five, mostly in sentence case. A title or a
    // name (most words capitalised: "UBS Dictionary of Biblical Hebrew") is not prose; Spanish with a credit in it is not.
    const caps = words.filter(w => /^[A-Z]/.test(w)).length, sw = words.filter(w => STOP.test(w)).length;
    if (words.length >= 4 && stops.size >= 2 && sw >= words.length * 0.2 && caps < words.length * 0.4
        && words.join('').length > t.replace(/\s/g, '').length * 0.6) found.add(t.slice(0, 60));
  }
  return [...found];
})()
"""

SPILL = r"""
(() => {
  const out = [];
  if (document.documentElement.scrollWidth > innerWidth + 1) out.push('the page scrolls sideways (' + document.documentElement.scrollWidth + ' px wide)');
  for (const el of document.querySelectorAll('button, label, a.ows-btn, .owsglobe, select')) {
    const r = el.getBoundingClientRect(); if (!r.width || el.closest('[hidden]')) continue;
    const cs = getComputedStyle(el);
    if (el.scrollWidth > el.clientWidth + 1 && (cs.overflow !== 'visible' || cs.textOverflow === 'ellipsis' || el.tagName === 'SELECT' && false))
      out.push('cut off: ' + el.tagName.toLowerCase() + ' "' + (el.innerText || '').trim().slice(0, 30) + '"');
  }
  return out.slice(0, 5);
})()
"""

# Buttons under 24 px wide or tall, measured directly: axe's target-size rule lets a small target pass when it is spaced
# from its neighbours, and the Reader's one-letter word buttons (20 to 22 px wide) passed axe that way while M1's
# layout check flagged them (2026-12-15). A button is a target whatever its spacing.
NARROW = r"""(() => [...document.querySelectorAll('button, [role=button], select')].filter(b => {
  const r = b.getBoundingClientRect(), cs = getComputedStyle(b);
  return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && (r.width < 23.5 || r.height < 23.5) && !b.closest('[aria-hidden=true]') && !(b instanceof SVGElement) && !b.matches('.vs .jl');  // a map's or wheel's shapes: axe and the layout check judge those; a linked word of a Bible verse is as high as its line (WCAG 2.5.8, inline)
}).slice(0, 6).map(b => { const r = b.getBoundingClientRect(); return (b.tagName.toLowerCase() + (b.className ? '.' + String(b.className).split(' ')[0] : '') + (b.dataset.owsKey ? '[' + b.dataset.owsKey + ']' : '') + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }))()"""

TARGETS = r"""
(async () => { const r = await axe.run(document, { runOnly: { type: 'rule', values: ['target-size', 'color-contrast'] } });
  return r.violations.flatMap(v => v.nodes.map(n => v.id + ' ' + n.target.join(' ') + (v.id === 'color-contrast' && n.any[0] && n.any[0].data ? ' ' + n.any[0].data.contrastRatio : ''))); })()
"""


def pages(site, only, langs, landing=False):
    found = []
    for top, _dirs, files in os.walk(site):
        if 'index.html' not in files:
            continue
        rel = os.path.relpath(top, site).replace(os.sep, '/')
        rel = '' if rel == '.' else rel + '/'
        parts = rel.strip('/').split('/') if rel else []
        lang = parts[0] if parts and parts[0] in CODES else 'en'
        if lang not in langs:
            continue
        folder = (parts[1] if lang != 'en' and len(parts) > 1 else (parts[0] if lang == 'en' and parts else ''))
        if (only and folder not in only) or folder in EXEMPT:
            continue
        head = open(os.path.join(top, 'index.html'), encoding='utf8').read(6000)
        if 'ows-tier-' not in head or ('ows-tier-landing' in head and not landing):
            continue
        found.append(rel)
    return sorted(found)


def launch(pw):
    try:
        return pw.chromium.launch(args=['--mute-audio'])
    except Exception:
        shells = sorted((Path.home() / 'Library' / 'Caches' / 'ms-playwright').glob('chromium_headless_shell-*/*/chrome-headless-shell'))
        if not shells:
            raise
        return pw.chromium.launch(executable_path=str(shells[-1]), args=['--mute-audio'])


def check(site, only=(), widths=(1280, 790, 390), langs=('en', 'ja', 'es', 'zh'), narrow=('en', 'ja')):
    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    class Server(http.server.ThreadingHTTPServer):
        # Python's default is 5 waiting connections: a page that asks for more at once has some reset, and a page whose
        # language file was reset stays in English
        request_queue_size = 128
    httpd = Server(('127.0.0.1', 0), functools.partial(Quiet, directory=str(site)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/' % httpd.server_address[1]
    problems = []
    axe = axe_source()
    with sync_playwright() as pw:
        browser = launch(pw)
        for w in widths:
            ctx = browser.new_context(viewport={'width': w, 'height': 900})
            ctx.route('https://**/*', lambda r: r.abort())  # nothing from outside the built site during a test
            # every language at 1280 and 790 (a laptop window); the phone width in English and Japanese
            todo = [(rel, lang) for rel in pages(site, only, ('en',), landing=bool(axe)) for lang in langs if w >= 700 or lang in narrow]
            todo += [(rel + frag, 'en') for rel, _ in list(todo) if _ == 'en' for frag in MORE.get(rel, ())]
            for rel, lang in todo:
                page = ctx.new_page()
                try:
                    # each page in each language of the menu, as the menu opens it (the language layer, ?lang=)
                    path, _, frag = rel.partition('#')
                    page.goto(base + path + '?lang=' + lang + (('#' + frag) if frag else ''), wait_until='load', timeout=30000)  # always named: the menu's choice is kept per site
                    page.wait_for_timeout(1500 if frag else 500)
                    m = page.evaluate(MEASURE)
                    page.wait_for_timeout(300 if lang == 'en' else 700)
                    english = page.evaluate(LEFTOVER) if lang != 'en' else []
                    for _ in range(20):  # on a busy Mac the language file can come late; English that stays 10 seconds is a failure
                        if not english:
                            break
                        page.wait_for_timeout(500)
                        english = page.evaluate(LEFTOVER)
                    spill = page.evaluate(SPILL)
                    narrow_btn = page.evaluate(NARROW)
                    if frag and not page.evaluate('location.hash').startswith('#' + frag.split('.')[0] + '.'):
                        problems.append('/%s @%d: #%s did not open (the page went to %s): not a code the page knows' % (rel, w, frag, page.evaluate('location.hash')))
                    small = []
                    if axe:
                        page.add_script_tag(content=axe)
                        small = page.evaluate(TARGETS)
                except Exception as e:  # a page that cannot load is a failure too
                    problems.append('%s @%d %s: did not load (%s)' % (rel or '/', w, lang, str(e).splitlines()[0][:80]))
                    page.close()
                    continue
                page.close()
                if english:
                    problems.append('%s @%d: English left in %s (%d): %s' % ('/' + rel, w, lang, len(english), ' | '.join(english[:4])))
                if spill:
                    problems.append('%s @%d %s: %s' % ('/' + rel, w, lang, '; '.join(spill)))
                if narrow_btn:
                    problems.append('%s @%d %s: buttons under 24 px: %s' % ('/' + rel, w, lang, ' | '.join(narrow_btn)))
                if small:
                    problems.append('%s @%d %s: axe (target-size, color-contrast AA): %s' % ('/' + rel, w, lang, ' | '.join(small[:4])))
                if m['tier'] in ('', 'landing'):
                    continue  # a landing page, or a page that sent the browser on to one
                text_max, h1_max, ctl_max = LIMITS.get(m['tier'], LIMITS['tool'])
                if m['tier'] == 'product' and w <= 600:
                    ctl_max = 44  # a product is used on a phone like an app: 44 pixel touch targets
                where = '%s @%d %s [%s]' % ('/' + rel, w, lang, m['tier'])
                hd = m['head']
                if hd['h'] and w > 720 and hd['h'] > HEADER_MAX:
                    problems.append('%s: header %dpx tall > %dpx' % (where, hd['h'], HEADER_MAX))
                if hd['nav'] > NAV_MAX + SLACK_TEXT:
                    problems.append('%s: header links %gpx > %dpx' % (where, hd['nav'], NAV_MAX))
                if hd['btn'] > HEADER_BTN_MAX + SLACK_CTL:
                    problems.append('%s: language and larger-text buttons %dpx > %dpx' % (where, hd['btn'], HEADER_BTN_MAX))
                bad = [t for t in m['text'] if t[1] > (ORIGINAL if t[2] else text_max) + SLACK_TEXT]
                if bad:
                    worst = max(bad, key=lambda t: t[1])
                    problems.append('%s: running text %gpx > %dpx (%d elements, e.g. %s)' % (where, worst[1], text_max, len(bad), worst[0]))
                for n, fs in m['h1']:
                    if fs > h1_max + SLACK_H1:
                        problems.append('%s: h1 %gpx > %dpx (%s)' % (where, fs, h1_max, n))
                bad = [c for c in m['ctl'] if c[1] > ctl_max + SLACK_CTL]
                if bad:
                    worst = max(bad, key=lambda c: c[1])
                    problems.append('%s: control %gpx > %dpx (%d controls, e.g. %s)' % (where, round(worst[1], 1), ctl_max, len(bad), worst[0]))
            ctx.close()
        browser.close()
    httpd.shutdown()
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site', nargs='?', default=str(ROOT / 'site'))
    ap.add_argument('--only', default='')
    ap.add_argument('--widths', default='1280,790,390')
    ap.add_argument('--langs', default='en,ja,es,zh')
    ap.add_argument('--narrow-langs', default='en,ja')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    only = tuple(x for x in a.only.split(',') if x)
    problems = check(a.site, only, tuple(int(x) for x in a.widths.split(',')), tuple(a.langs.split(',')), tuple(a.narrow_langs.split(',')))
    if a.json:
        print(json.dumps(problems, ensure_ascii=False, indent=1))
    else:
        for p in problems:
            print(p)
        print('check_sizes: %s' % ('ok' if not problems else '%d problems' % len(problems)))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
