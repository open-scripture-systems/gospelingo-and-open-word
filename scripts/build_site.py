"""Build a static website in site/ from the built pages, ready for GitHub Pages or any static host.

Each tool gets its own folder with an index.html, and links between pages become relative. The school and
ministry design studies of the wheel stay out of the public site (they are for private conversations only).
Run after build_pages.py and build_variants.py.
"""
import gzip, html, json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_section
import dialect_pages
import site_parts
import home_wall  # the wall of language on the home page
import export_screen_guide
import lesson_pack
import learn_pack  # the learning app (/learn/) and its verifier page (/learn/check/)
import word_pages  # the Open Concordance (/words/): its data and one address per word
import mts_preview  # one MTS passage on the Translation System page; off unless mts_preview.SHOW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, 'frontends')
SITE = os.path.join(ROOT, 'site')
PAGES = {  # artifact id -> (source file, site folder)
    'DZQMQSyLy6Uje84AqijuJT': ('home/index.html', 'workshop'),  # the tool shelf; the site root is the group home (home/group.html)
    'XTrBBYGzKywuQwd5xshDU4': ('study/dist/index.html', 'word-study'),
    'N7yjH4Rbx35e9ZV1sufgv2': ('hstudy/dist/index.html', 'hebrew'),
    'XR9MCnaRK3GbQa27DxU6c5': ('wheel/dist/index.html', 'wheel'),
    '3FA5TqMvivFDkB7iEaAiFD': ('passage/dist/index.html', 'companion'),
    'Sa7v75WN1EfVS7wZkeCEVp': ('guide/dist/index.html', 'workbench'),
    'SUmSbQ8Egvny9JbwyHwNck': ('highlight/dist/index.html', 'lens'),
    'XeddsR4NtNhiVW4j2Xvbww': ('browser/dist/index.html', 'finder'),
    'B9YXty85PkdBk2zwY6mVeT': ('factbook/dist/index.html', 'factbook'),
    'compare': ('compare/template.html', 'compare'),  # site only; one data file per chapter
    'reader': ('reader/template.html', 'reader'),  # site only; loads a small data file per chapter
}
HEAD = ('<!doctype html>\n<html lang="en">\n<head>\n'
        '<style>html,body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n')


# Fonts: Archivo and Inter for the interface, IBM Plex Mono, Gentium Book Plus for Greek (design/tokens.css names them),
# served from the site itself (frontends/fonts, scripts/fetch_fonts.py), so no other company sees a visit.
def fonts(home):
    return '<link rel="stylesheet" media="print" onload="this.media=\'all\'" href="%sfonts/fonts.css">\n' % home


ICON = site_parts.BRAND_HEAD
# The design system (design/README.md): the tokens, inline in every page, then the shared rules for the bar and footer.
# They come after each page's own styles, so the tokens win over any older palette a page still carries.
CHROME_CSS = site_parts.TOKENS_STYLE + site_parts.CHROME_STYLE + """
<style>
body { font-family: var(--body); }
h1, h2 { font-family: var(--display) !important; font-weight: 650 !important; letter-spacing: -0.01em; }
h1 { font-size: var(--fs-h1) !important; line-height: 1.1 !important; }  /* from the page's tier (design/tiers/) */
.panel, .box, .text, .words, .card, .cond { border-radius: var(--r-md) !important; }
.label, .eyebrow, th { font-family: var(--a2-ui) !important; }
/* The loading line sits over the top padding of the page instead of in the flow, so the page does not jump up when it
   goes away (layout shift); a failure puts it back in the flow so the message never covers the page. */
.owsload { position: absolute; left: 0; right: 0; max-width: 1180px; margin: 2px auto 0; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); font: 14px/1.5 var(--a2-ui); color: var(--ink-2); background: var(--paper); }
.owsload.owsfail, noscript .owsload { position: static; margin-top: 8px; }
.owsload a { color: inherit; }
</style>
"""
# A tool page is a little narrower than the site grid and has 16 pixel gutters: the header and footer line up with it.
TOOL_BAR_CSS = '<style>:root { --bar-max: var(--page-max); --bar-gutter: max(16px, env(safe-area-inset-left, 0px)); }</style>\n'
# The header controls (design/components.md): English, Japanese and larger text, in the top right corner of every page.
# make check fails a page without them (scripts/check_design.py looks for data-ows-controls and the two data-ows-control).
CONTROLS = site_parts.CONTROLS
TEXT_BUTTON = CONTROLS
# One navigation (design/components.md, "Site header"): every page carries the same header, site_parts.site_bar().
# Larger text: one button at the top right of every page, for readers who find small print hard. The choice is kept
# in localStorage on this device only; ?text=large opens a page in the mode without storing it (a link to share).
# Text under 14px is raised to 14px in both modes (SVG chart labels included), so the mode is a boost, not a repair.
TEXT_EARLY = ("<script>try{if(/[?&]text=large\\b/.test(location.search)||localStorage.getItem('ows-text')==='large')"
              "document.documentElement.classList.add('owsbig')}catch(e){}</script>\n")
TEXT_CSS = site_parts.CONTROLS_CSS + """<style>
html.owsbig body { zoom: var(--ows-big-zoom, 1.25); }  /* a tool or a product grows less (design/tiers/) */
html.owsbig { --ink-2: var(--ink); --muted: var(--fg, var(--ink)); }
html.owsbig :is(p, li, td, dd, blockquote) { line-height: 1.7; }
html.owsbig a { text-decoration-thickness: 2px; text-underline-offset: 3px; }
html.owsbig :is(button, select, input, [role="button"], [role="tab"], [role="option"]) { min-height: 44px; }
html.owsbig :is([lang="grc"], [lang="el"], [lang="he"], [lang="hbo"], .gk, .grk, .greek, .heb, .hebrew, .orig) { font-size: 112%; }
</style>
"""
# The languages of the interface: the same pages, with every interface string swapped from one strings file per language,
# frontends/i18n/<code>.json, when the reader picks that language in the globe menu. English stays the default. The choice
# is kept in localStorage; ?lang=<code> (or the /<code>/ paths, which redirect to it) opens a page in that language.
# Greek, Hebrew, Strong's numbers and the English translations and glosses are data and stay as they are.
# The early script knows the codes of this build (site_parts.LANGS): it sets lang and the class ows-lang-<code> on <html>
# (and owsja for Japanese, which older styles and scripts read), and hides the page until the strings are in (owstr).
# It runs inside a function: its names must not meet a tool page's own (Word Study has a top-level L).
_OTHER = [c for c in site_parts.CODES if c != 'en']
LANG_EARLY = ("<script>(function(){try{var L=" + json.dumps(_OTHER, separators=(',', ':')) + ",H=" + json.dumps(site_parts.HTML_LANG, separators=(',', ':')) +
              ",r=document.documentElement,m=/[?&]lang=([a-z-]+)\\b/.exec(location.search),l=m&&(m[1]==='en'||L.indexOf(m[1])>=0)?m[1]:null;"
              "if(l)localStorage.setItem('ows-lang',l);else l=localStorage.getItem('ows-lang');"
              "if(L.indexOf(l)>=0){r.classList.add('owstr','ows-lang-'+l);if(l==='ja')r.classList.add('owsja');r.lang=H[l]||l;"
              "setTimeout(function(){r.classList.add('owstr-ready','owsja-ready')},2500)}}"
              "catch(e){}})()</script>\n"
              "<style>html.owstr:not(.owstr-ready) body{visibility:hidden}"
              ".owsja-note{max-width:1180px;margin:6px auto 0;padding:0 max(16px,env(safe-area-inset-right,0px)) 0 max(16px,env(safe-area-inset-left,0px));"
              "font:14px/1.6 var(--a2-ui,system-ui,sans-serif);color:var(--ink-2,#473c39)}"
              "html.owsja body{font-family:var(--body,system-ui),\"Hiragino Sans\",\"Yu Gothic\",\"Noto Sans JP\",sans-serif;line-break:strict}"
              "html.ows-lang-zh body{font-family:var(--body);line-break:strict}</style>\n")
LANG_JS = """<script data-home="__HOME__">
(function () {
  var root = document.documentElement, home = document.currentScript.getAttribute('data-home');
  /* The languages of this build (site_parts.LANGS): code -> [its name in its own language, the short label on the globe] */
  var LANGS = __LANGS__, DRAFT = __DRAFT__;
  var cls = /(?:^| )ows-lang-([a-z-]+)/.exec(root.className), cur = cls && LANGS[cls[1]] ? cls[1] : 'en', ja = cur === 'ja';
  /* What the globe is called: the words it shows first (WCAG 2.5.3, label in name), then what it opens, in the reader's
     language once its strings are in and in English */
  function globeName(word, comma) {
    var n = LANGS[cur];
    return (n[0] === n[1] ? n[1] : n[1] + ' (' + n[0] + ')') + (cur === 'en' ? ', Language' : (word ? comma + word + ' / ' : ', ') + 'Language');
  }
  [].forEach.call(document.querySelectorAll('.owslang-btn[data-lang]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-lang') === cur)); });
  /* The globe button opens the list of languages (design/components.md, Header controls): a disclosure, so Tab, Enter and
     Space work as for any button; the arrow keys move in the list, Escape or a click elsewhere closes it. */
  [].forEach.call(document.querySelectorAll('.owslang'), function (box) {
    var g = box.querySelector('.owsglobe'), menu = box.querySelector('.owslang-menu'), opts = [].slice.call(menu.querySelectorAll('.owslang-btn')),
        now = opts.filter(function (b) { return b.getAttribute('aria-pressed') === 'true'; })[0] || opts[0];
    g.querySelector('.owsglobe-cur').textContent = LANGS[cur][1];
    g.setAttribute('aria-label', ja ? '日本語、言語 / Language' : globeName());
    function show(open, back) {
      menu.hidden = !open; g.setAttribute('aria-expanded', String(open));
      if (open) now.focus(); else if (back) g.focus();
    }
    g.addEventListener('click', function () { show(menu.hidden); });
    box.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !menu.hidden) { e.preventDefault(); show(false, true); return; }
      var i = opts.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        if (menu.hidden) { show(true); return; }
        opts[(Math.max(i, 0) + (e.key === 'ArrowDown' ? 1 : opts.length - 1)) % opts.length].focus();
      }
    });
    document.addEventListener('click', function (e) { if (!menu.hidden && !box.contains(e.target)) show(false); });
    box.addEventListener('focusout', function (e) { if (!menu.hidden && e.relatedTarget && !box.contains(e.relatedTarget)) show(false); });
  });
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.owslang-btn');
    if (!b) return;
    var to = b.getAttribute('data-lang') || (cur === 'en' ? 'ja' : 'en'), u = new URL(location.href);
    if (to === cur) { var m = b.closest('.owslang-menu'); if (m) { m.hidden = true; m.parentNode.querySelector('.owsglobe').setAttribute('aria-expanded', 'false'); } return; }
    try { localStorage.setItem('ows-lang', to); } catch (err) {}
    u.searchParams.set('lang', to);
    location.href = u.toString();
  });
  if (cur === 'en') return;
  function ready() { root.classList.add('owstr-ready', 'owsja-ready'); }
  /* The draft line of a language whose speakers have not yet reviewed the site's text (design/components.md): the Draft
     label, one sentence, and a link that opens the Feedback panel with the page and the language already written. */
  function draftLine(D) {
    var bar = document.querySelector('.a2bar');
    if (DRAFT.codes.indexOf(cur) < 0 || !bar || document.querySelector('.ows-langdraft')) return;
    var own = D && D.ui && D.ui.draft || {}, s = function (k) { return own[k] || DRAFT.en[k]; };
    var line = document.createElement('div'), label = document.createElement('span'), words = document.createElement('span'), go = document.createElement('button');
    line.className = 'ows-langdraft'; line.setAttribute('translate', 'no'); line.setAttribute('role', 'note');
    label.className = 'ows-label ows-label-draft'; label.textContent = s('label');
    words.textContent = s('text');
    go.type = 'button'; go.className = 'ows-langdraft-report'; go.textContent = s('report');
    go.addEventListener('click', function () {
      if (window.owsFeedback) window.owsFeedback('[' + cur + '] ' + location.pathname.replace(/index\\.html$/, '') + '\\n' + s('now') + '\\n\\n\\n' + s('better') + '\\n');
    });
    line.appendChild(label); line.appendChild(words); line.appendChild(go);
    var after = document.querySelector('.owsja-note') || bar;
    after.parentNode.insertBefore(line, after.nextSibling);
    /* the link needs the Feedback panel: a build without it (no form connected) shows the line alone */
    function panel() { if (!window.owsFeedback) go.remove(); }
    if (document.readyState === 'complete') panel(); else addEventListener('load', panel);
  }
  /* one more try after a second: a connection that drops once would leave the whole page in English */
  function strings() { return fetch(home + 'i18n/' + cur + '.json').then(function (r) { if (!r.ok) throw new Error('i18n ' + r.status); return r.json(); }); }
  strings().catch(function () { return new Promise(function (go) { setTimeout(go, 1000); }).then(strings); }).then(start).catch(function (e) { window.owsLangError = String(e && e.stack || e); draftLine(null); ready(); });
  function start(D) {
    ['text', 'blocks', 'books', 'bookAbbr', 'grammar'].forEach(function (k) { D[k] = D[k] || {}; });
    ['patterns', 'grammarIn', 'abbrIn'].forEach(function (k) { D[k] = D[k] || []; });
    /* the punctuation of a reference and of a list in this language (the strings file, "format"); English where it has none */
    var F = D.format || {}, FE = __FORMAT_EN__;
    Object.keys(FE).forEach(function (k) { if (typeof F[k] !== 'string') F[k] = FE[k]; });
    /* What this script wrote, so that it never reads its own output as English to translate again (a Spanish or French
       word can be spelled like an English key): text nodes and attribute values as it left them */
    var wrote = new WeakMap();
    [].forEach.call(document.querySelectorAll('.owsglobe'), function (g) { g.setAttribute('aria-label', globeName(D.ui && D.ui.language, F.comma)); });
    var norm = function (s) { return s.replace(/\\s+/g, ' ').trim(); };
    var pats = D.patterns.map(function (p) { return [new RegExp(p[0]), p[1]]; });
    var esc = function (s) { return s.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&'); };
    var refRe = new RegExp('^(' + Object.keys(D.books).sort(function (a, b) { return b.length - a.length; }).map(esc).join('|') + ') (\\\\d+)(?::(\\\\d+(?:[-,]\\\\d+)*))?$');
    var abbrRe = new RegExp('^(' + Object.keys(D.bookAbbr).join('|') + ') (\\\\d+):(\\\\d+)$');
    var OT = Object.keys(D.bookAbbr).slice(0, 39), page = (location.pathname.replace(/\\/(index\\.html)?$/, '').split('/').pop() || '');
    /* Hebrew or Greek? The Hebrew word study, a Hebrew word (#H...) or an Old Testament chapter (#Gen.1) is Hebrew. */
    function hebrew() { var h = location.hash.slice(1); return page === 'hebrew' || /^H\\d/.test(h) || OT.indexOf(h.split(/[.\\/]/)[0]) >= 0; }
    var phrases = (D.grammarPhrases || []).map(function (p) { return [new RegExp(p[0], 'gi'), p[1]]; });
    var tidy = (D.grammarTidy || []).map(function (p) { return [new RegExp(p[0], 'g'), p[1]]; });
    function gram(s) {
      phrases.forEach(function (p) { s = s.replace(p[0], p[1]); });
      var parts = s.split(/(\\s+|[·|,\\/-]+)/), hit = false, out = [], heb = hebrew();
      for (var i = 0; i < parts.length; i++) {
        var w = parts[i];
        if (!/[A-Za-z0-9]/.test(w)) { out.push(w); continue; }
        var g = (!heb && D.grammarGreek && D.grammarGreek[w.toLowerCase()]) || D.grammar[w.toLowerCase()];
        if (g === undefined) return null;
        hit = true; out.push(g);
      }
      if (!hit) return null;
      var r = out.join('').replace(/ +/g, ' ').trim();
      tidy.forEach(function (p) { r = r.replace(p[0], p[1]); });
      return r;
    }
    function tr(s) {
      if (D.text[s] !== undefined) return D.text[s];
      var m = refRe.exec(s);
      if (m) return D.books[m[1]] + ' ' + m[2] + (m[3] ? F.verseSep + m[3] : F.chapter);
      m = abbrRe.exec(s);
      if (m) return D.bookAbbr[m[1]] + ' ' + m[2] + F.verseSep + m[3];
      for (var i = 0; i < pats.length; i++) {
        m = pats[i][0].exec(s);
        if (m) return pats[i][1].replace(/\\{g:\\$(\\d)\\}/g, function (_, n) { return gram(m[n]) || m[n]; })
          .replace(/\\{l:\\$(\\d)\\}/g, function (_, n) {  // a list of names with notes in brackets, set in the language's own punctuation
            var x = m[n].replace(/ \\(([^)]*)\\)/g, function (_, note) { return F.parenOpen + note + F.parenClose; }).replace(/, /g, function () { return F.comma; });
            (D.listTerms || []).forEach(function (t) { x = x.split(t[0]).join(t[1]); });
            return x; })
          .replace(/\\{\\$(\\d)\\}/g, function (_, n) { return tr(m[n]) || D.books[m[n]] || m[n]; })
          .replace(/\\$(\\d)/g, function (_, n) { return m[n]; });
      }
      return null;
    }
    var oneWordIn = D.oneWordIn || 'a', gramIn = D.grammarIn.join(',') || 'ows-none', abbrIn = D.abbrIn.join(',') || 'ows-none';
    function text(n) {
      var p = n.parentNode;
      if (!p || p.nodeType !== 1 || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(p.tagName) || p.closest('[translate="no"]')) return;  /* the language menu names each language in its own words */
      var raw = n.nodeValue, k = norm(raw);
      if (!k || !/[A-Za-z]/.test(k) || wrote.get(n) === raw) return;
      var r = null;
      if (k.indexOf(' ') < 0 && D.text[k] !== undefined && !p.matches(oneWordIn)) r = null;
      else r = tr(k);
      if (p.tagName === 'OPTION' && D.grammarMenu && D.grammarMenu[k.toLowerCase()]) r = D.grammarMenu[k.toLowerCase()];
      if (r === null && p.matches(gramIn)) r = gram(k);
      if (r === null && p.closest(abbrIn) && D.bookAbbr[k]) r = D.bookAbbr[k];
      if (r === null && p.tagName === 'OPTION' && D.books[k]) r = D.books[k];
      if (r !== null && r !== k) { n.nodeValue = raw.replace(/\\S[\\s\\S]*\\S|\\S/, function () { return r; }); wrote.set(n, n.nodeValue); }
    }
    function mine(n) { wrote.set(n, n.nodeValue); return n; }
    function block(el) {
      if (!el.children.length || el.hasAttribute('data-ja')) return;
      var t = el.textContent;
      if (t.length > 1600) return;
      var j = D.blocks[norm(t)];
      if (j === undefined) return;
      var kids = [].slice.call(el.children), frag = document.createDocumentFragment(), re = /<(\\d+)>([\\s\\S]*?)<\\/\\1>/g, at = 0, m;
      while ((m = re.exec(j))) {
        if (m.index > at) frag.appendChild(mine(document.createTextNode(j.slice(at, m.index))));
        var c = kids[m[1] - 1] ? kids[m[1] - 1].cloneNode(false) : document.createElement('span');
        c.textContent = m[2]; if (c.firstChild) mine(c.firstChild); frag.appendChild(c); at = re.lastIndex;
      }
      if (at < j.length) frag.appendChild(mine(document.createTextNode(j.slice(at))));
      el.textContent = ''; el.appendChild(frag); el.setAttribute('data-ja', '1');
    }
    var ATTRS = ['placeholder', 'aria-label', 'title', 'alt'];
    /* A label that is a list of books with a number ("John 1, Revelation 4"), as the charts give screen readers. */
    function list(v) {
      var parts = v.split(/, */), out = [];
      for (var i = 0; i < parts.length; i++) {
        var m = /^(.+?) (\\d+)$/.exec(parts[i]);
        var b = m && (m[1] === 'Psalm' ? 'Psalms' : m[1]);  /* the word studies name the book Psalm */
        if (!m || !D.books[b]) return null;
        out.push(D.books[b] + ' ' + m[2]);
      }
      return out.length > 1 ? out.join(F.comma) : null;
    }
    function attrs(el) {
      for (var i = 0; i < ATTRS.length; i++) {
        var v = el.getAttribute(ATTRS[i]), w = wrote.get(el);
        if (v && /[A-Za-z]/.test(v) && !(w && w[ATTRS[i]] === v)) {
          var r = tr(norm(v)); if (r === null) r = list(norm(v));
          if (r !== null && r !== v) { el.setAttribute(ATTRS[i], r); if (!w) wrote.set(el, w = {}); w[ATTRS[i]] = r; }
        }
      }
    }
    function sweep(top) {
      if (top.nodeType === 3) { text(top); return; }
      if (top.nodeType !== 1) return;
      var up = top.closest('p,li,figcaption');
      if (up) block(up);
      [].forEach.call(top.querySelectorAll('p,li,figcaption'), block);
      attrs(top);
      [].forEach.call(top.querySelectorAll('[placeholder],[aria-label],[title],[alt]'), attrs);
      var w = document.createTreeWalker(top, NodeFilter.SHOW_TEXT), n, all = [];
      while ((n = w.nextNode())) all.push(n);
      all.forEach(text);
    }
    var t0 = tr(norm(document.title)); if (t0) document.title = t0;
    var bar = document.querySelector('.a2bar');
    if (bar && D.note && ['', 'join', 'lab', 'translation-benchmark', 'translation-system', 'gospel-japanese', 'learn', 'check'].indexOf(page) < 0 && !document.body.classList.contains('ows-page')) {  /* the group's own pages have no English data on them */
      var note = document.createElement('p'); note.className = 'owsja-note';
      note.textContent = D.note + (D.pageNote && D.pageNote[page] ? ' ' + D.pageNote[page] : '');
      bar.parentNode.insertBefore(note, bar.nextSibling);
    }
    draftLine(D);
    sweep(document.body);
    [].forEach.call(document.querySelectorAll('.owslang-btn:not([data-lang])'), function (b) { b.textContent = D.switch && D.switch.toEn || 'English'; b.lang = 'en'; });
    new MutationObserver(function (ms) {
      ms.forEach(function (m) {
        if (m.type === 'attributes') attrs(m.target);
        else if (m.type === 'characterData') text(m.target);
        else [].forEach.call(m.addedNodes, sweep);
      });
    }).observe(document.body, { childList: true, characterData: true, subtree: true, attributes: true, attributeFilter: ATTRS });
    ready();
  }
})();
</script>
"""
LANG_JS = (LANG_JS.replace('__LANGS__', site_parts.js({c: [name, short] for c, name, short in site_parts.LANGS}))
           .replace('__DRAFT__', site_parts.js({'codes': [c for c in site_parts.CODES if c in site_parts.DRAFT_LANGS], 'en': site_parts.DRAFT_EN}))
           .replace('__FORMAT_EN__', site_parts.js(site_parts.FORMAT_EN)))
# The /<code>/ paths are the links to share in a language (/ja/reader/, /es/reader/): link previews (LINE, X, Facebook,
# WhatsApp) do not run scripts, so the page's own ?lang=<code> title swap never reaches them. Each redirect carries the
# title, description and card image of its language itself. What the address says after its path goes along (?set=ui-zh,
# ?course=zh, #hash); the language of the path stands before one in ?lang=.
LANG_REDIRECT = ('<!doctype html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n<title>{title}</title>\n'
                 '<meta name="robots" content="noindex">\n<meta name="description" content="{desc}">\n<link rel="canonical" href="{url}?lang={code}">\n'
                 '<meta property="og:site_name" content="{site}">\n<meta property="og:locale" content="{locale}">\n<meta property="og:type" content="website">\n'
                 '<meta property="og:title" content="{title}">\n<meta property="og:description" content="{desc}">\n<meta property="og:url" content="{self_url}">\n'
                 '{image}<meta name="twitter:card" content="summary_large_image">\n'
                 '<script>location.replace("{to}?lang={code}" + location.search.replace(/[?&]lang=[^&]*/g, "").replace(/^[?]/, "&") + location.hash)</script>\n</head>\n'
                 '<body><p><a href="{to}?lang={code}">{open}</a></p></body>\n</html>\n')


REDIRECT = ('<!doctype html>\n<html>\n<head>\n<meta charset="utf-8">\n<title>Open Scripture Systems</title>\n'
            '<meta name="robots" content="noindex">\n<link rel="canonical" href="{url}">\n<meta http-equiv="refresh" content="0; url={to}">\n'
            '<script>location.replace("{to}" + location.hash)</script>\n'
            '</head>\n<body><p><a href="{to}">Open Scripture Systems</a></p></body>\n</html>\n')


TEXT_JS = """<script>
(function () {
  var root = document.documentElement, KEY = 'ows-text', MIN = 14;
  function floor(el) {
    for (var n = el.firstChild; n; n = n.nextSibling) if (n.nodeType === 3 && n.textContent.trim()) {
      var z = parseFloat(getComputedStyle(el).fontSize);
      if (z && z < MIN) el.style.fontSize = MIN + 'px';
      return;
    }
  }
  function sweep(top) {
    if (top.nodeType === 3) top = top.parentNode;
    if (!top || top.nodeType !== 1) return;
    if (top.closest('details:not([open])') && top.tagName !== 'DETAILS') return;
    floor(top);
    var all = top.getElementsByTagName('*');
    for (var i = 0; i < all.length; i++) {
      var el = all[i];
      if (el.tagName === 'DETAILS' && !el.open) {  // closed: only its summary is drawn; the rest is swept when it opens
        var sum = el.querySelector('summary');
        if (sum) { floor(sum); [].forEach.call(sum.getElementsByTagName('*'), floor); }
        i += el.getElementsByTagName('*').length;
        continue;
      }
      floor(el);
    }
  }
  var pending = [];
  function later(nodes) {
    if (!pending.length) requestAnimationFrame(function () { var p = pending; pending = []; p.forEach(sweep); });
    pending.push.apply(pending, nodes);
  }
  sweep(document.body);
  document.addEventListener('toggle', function (e) { if (e.target.open) later([e.target]); }, true);
  new MutationObserver(function (ms) { ms.forEach(function (m) { later([].slice.call(m.addedNodes)); }); })
    .observe(document.body, { childList: true, subtree: true });
  function show() {
    var on = root.classList.contains('owsbig');
    document.querySelectorAll('.owsbig-btn').forEach(function (b) {
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      var l = b.querySelector('.owsbig-lbl');
      (l || b).textContent = on ? 'Normal text' : 'Larger text';
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.owsbig-btn');
    if (!b) return;
    var on = root.classList.toggle('owsbig');
    try { localStorage.setItem(KEY, on ? 'large' : 'normal'); } catch (err) {}
    show();
  });
  show();
})();
</script>
"""
def by_line(folder):
    """Who signs the footer: the project the page belongs to. The learning app signs as itself, the group's own pages as
    the group, and the study tools as Open Word (the same split as the page titles, site_parts.TITLE)."""
    if folder in ('learn', 'learn/check'):
        return learn_pack.NAME + ', by Open Scripture Systems'
    if folder in ('workshop', 'workspace'):  # Open Word is the study space (2026-12-14); every other tool is the group's own
        return 'Open Word, by Open Scripture Systems'
    return 'Open Scripture Systems'


def gospel_japanese(s, kougo=True):
    """Gospel Japanese: the lesson player filled with its pack (scripts/lesson_pack.py, lessons/README.md). Its verse cards are
    Kougo-yaku, so a build without that text (--ja bungo, see SOURCES.md) leaves the verses out and keeps the phrases."""
    return lesson_pack.fill(s, lesson_pack.JAPANESE, verses=kougo)


def landmark(body):
    """Mark each page's content as the main landmark so screen-reader users can jump straight to it."""
    return body.replace('<div class="wrap">', '<div class="wrap" role="main">', 1)


SITE_URL = 'https://open-scripture-systems.github.io/'
# The Lab: projects still being designed, one hand-written page each in frontends/home/ (page file, site folder)
# The ring thread (design/components.css, "The ring thread"): the word ring of the page's language, faint behind the top
# of every page of the group, the same size and place on each. The ring's address depends on how deep the page is, so the
# build writes it here, per page, and the shared rule draws it. Apps and lessons, which fill the screen with their own
# work, and the auth return page and the print cards carry none.
RING_LANGS = (('en', ':root'), ('ja', 'html:lang(ja), html.owsja'), ('es', 'html:lang(es)'), ('fr', 'html:lang(fr)'), ('zh', 'html:lang(zh)'))
# Kentaro, 2026-12-17 (after he saw it on every page): "put it in pages where there is just big marketing words ...
# detail pages have none". The ring thread is on the landing page only; every detail page (join, tools, products, lab,
# docs) carries none.
RING_PAGES = ('',)


def ring_style(home, folder):
    if folder not in RING_PAGES:
        return ''
    return '<style>\n%s</style>\n' % ''.join('%s { --ring-day: url(%srings/ring-%s.svg); }\n' % (sel, home, code) for code, sel in RING_LANGS)


LAB = (('lab', 'lab'), ('lab-benchmark', 'lab/translation-benchmark'), ('lab-system', 'lab/translation-system'))
# Hand-written pages outside frontends/home: (source file from the repo root, site folder). They get the same head, header
# controls and footer as the group's pages. The design system's live examples are published at /design/.
OTHER_PAGES = (('design/gallery.html', 'design'), ('frontends/gospel-japanese/index.html', 'gospel-japanese'),
               ('frontends/home/revival.html', 'revival'), ('frontends/home/why.html', 'why'), ('frontends/home/languages.html', 'languages'),
               ('frontends/home/lessons.html', 'lessons'), ('frontends/home/read.html', 'read'), ('frontends/home/tract.html', 'tract'), ('frontends/home/tools.html', 'tools'), ('frontends/home/projects.html', 'projects'),
               ('frontends/home/screen-guide.html', 'screen-guide'),  # a tool (2026-12-14): its scenes are data, written by export_screen_guide.build() below
               ('frontends/home/words.html', 'words'),  # a tool (2026-12-26): its data and its /words/G26 addresses come from word_pages.build() below
               ('frontends/home/signin.html', 'signin'),  # what the optional sign-in saves, shown before a reader goes to YouVersion
               ('frontends/home/auth.html', 'auth'),  # the return address of the optional Sign in with YouVersion (frontends/yv/sync.js)
               ('frontends/learn/index.html', 'learn'), ('frontends/learn/check.html', 'learn/check')) + tuple((None, f) for f in dialect_pages.PAGES)  # made from the runs' hand-over files
DESCRIBE = {  # folder -> what the page says when the link is shared
    'auth': 'Finishing the optional sign-in with YouVersion.',
    'signin': 'What the optional sign-in with YouVersion saves, what it does not, and how to delete it.',
    '': 'Opening up Scripture, for any language. Open Scripture Systems is a digital software language ministry group building open source tools to equip the body of Christ to connect across language barriers. Free and open. We began with Japanese.',
    'workshop': 'Open Word is a free study space for the Bible beside its Greek and Hebrew. No account, no cost. Every source and its licence is listed on the sources page.',
    'join': 'Open Scripture Systems is the work of a small group right now. Try Gospelingo and Open Word, and send feedback on what you find. With who decides, and what we believe.',
    'design': 'The design system of Open Scripture Systems: colors, type, header controls and the parts every page is built from.',
    'gospel-japanese': 'Short daily lessons for English speakers with no Japanese: the phrases, Bible verses and questions of a first conversation about Jesus with a Japanese friend. Free, no account. Open to correction.',
    'learn': learn_pack.NAME + ', a free language course that points to Jesus Christ: learn to read Scripture in another language, to talk about the Gospel with a friend in that language, and to help check open Bible translations. No account. Every lesson says who has checked it.',
    'learn/check': 'For people who read Japanese well: check the phrases, verse pieces and words of the lessons one at a time and say how each sounds. No name is asked.',
    'languages': 'Scripture in the words people speak at home: local languages and dialects, where each one stands, how a text is made and checked, and how to propose one. A beginning: first drafts of one passage in two dialects.',
    'tract': 'A free card to give a new friend: the good news of Jesus with Bible verses on the front, a type matchup chart for a mobile creature-battle game on the back. Japanese and English, business card and postcard sizes. Not for sale.',
    'tools': 'The simple, easy to use multilingual tools of Open Scripture Systems on one page, grouped by what you want to do: read and compare, study a word, study a passage, share the Gospel. Free, no account.',
    'screen-guide': 'A scene by scene guide to The Chosen and Testament for viewers: what comes from the Bible, what history supports and what was invented, with the Bible passage and sources for each scene. Not affiliated with the makers of either series.',
    'words': 'An open concordance in many languages: every verse with a Greek or Hebrew word of the Bible, and how English, Japanese, Spanish, Chinese, French and Urdu Bibles say it. Free to use, and the data is free to reuse.',
    'projects': 'The in-depth work of Open Scripture Systems that is still in progress: the Translation System, the Translation Benchmark, the Freedom Bible Review, local languages and dialects, and a Japanese Strong\'s concordance.',
    'lessons': 'How to write short gospel lessons in your language for English speakers: what to write, where Bible verses come from, who checks them, and how to propose them. No programming.',
    'languages/nagoya': 'A first draft of John 3:14-21 in the Nagoya dialect of Japanese. It is not Scripture. Please tell us what is wrong.',
    'languages/mikawa': 'A first draft of John 3:14-21 in the West Mikawa dialect of Japanese. It is not Scripture. Please tell us what is wrong.',
    'read': 'The whole story of Open Scripture Systems on one page: vision and mission, what we could make together, why we do this, every project, what is new, and who decides. The home page is the short version.',
    'why': 'Why each Open Scripture Systems project exists: public evidence that someone needs it, what has happened so far, the size of each group it could serve, and what speaks against it.',
    'revival': 'What the history of fast-growing churches in Korea, China and Vietnam shows about ordinary believers learning Scripture, what it does not show, and how it shapes what we build for Japan. Every claim has a link to its source.',
    'lab': 'The draft projects of Open Scripture Systems are listed with its other projects on the home page, marked as drafts.',
    'lab/translation-benchmark': 'Under construction: a proposal for a public, checkable way to rate Bible translations (BB-Text) and film and TV adaptations (BB-Screen) on readability, context, faithfulness and doctrine, so their trade-offs can be seen.',
    'lab/translation-system': 'Under construction: a proposal for translating the Bible for a reader\'s language and culture that keeps the history, makes the context visible, and leaves decisions to people.',
    'word-study': 'Any Greek New Testament word: where it appears, its forms, and how open English translations render it.',
    'hebrew': 'Any Hebrew Old Testament word: where it appears, its forms, and how open English renderings carry it.',
    'wheel': 'One Greek or Hebrew word, every occurrence, one ring per open English translation.',
    'companion': 'Read any chapter of the Bible with cross references and, in the New Testament, notes on hard phrases, people and places.',
    'workbench': 'Any New Testament chapter word by word: rare words, repeated words, and where Greek editions differ.',
    'lens': 'Color the commands, the participles, or one word through any chapter of the Bible to see its shape, in Greek or Hebrew.',
    'finder': 'Find New Testament verses that meet several conditions: words, people, places and grammar.',
    'reader': 'Read the Bible in English with the Greek or Hebrew word under each English word. No Greek or Hebrew needed.',
    'compare': 'See how three open English translations say the same New Testament verse, and trace differences back to the Greek.',
    'factbook': 'The people, places and things the New Testament names, with every mention.',
    'updates': 'What has been added or changed on the site, newest first.',
    'sources': 'Every dataset behind Open Word and the tools, with its licence and how it was changed.',
}
ERROR = """<script>
addEventListener('error', function (e) {
  if (!e.filename || e.filename.split('#')[0] !== location.href.split('#')[0]) return;
  window.owsFailed = true;
  var s = document.getElementById('ows-load');
  if (s) { s.className += ' owsfail'; s.innerHTML = 'Something went wrong starting this tool. <a href="">Reload the page</a>, or try a newer browser.'; }
});
</script>
"""
FAILSAFE = "<script>if(!window.owsFailed){var l=document.getElementById('ows-load');if(l)l.hidden=true}</script>\n"


def meta(folder, title):
    d = DESCRIBE[folder]
    url = SITE_URL + (folder + '/' if folder else '')
    full = site_parts.titles(folder, title)[0]
    return (site_parts.seo(folder, title, d) + f'<meta name="description" content="{d}">\n<meta property="og:title" content="{full}">\n'
            f'<meta property="og:description" content="{d}">\n<meta property="og:type" content="website">\n'
            f'<meta property="og:url" content="{url}">\n<meta name="twitter:card" content="summary_large_image">\n')


SPLIT = ('word-study', 'hebrew')


def split_lexicon(s, folder):
    """Keep a small search index in the page and move each word's details to data/<first three characters>.json."""
    head, rest = s.split('const DATA = ', 1)
    raw, tail = rest.split(';\nconst B = DATA.books', 1)
    data = json.loads(raw)
    lemmas = data.pop('lemmas')
    count = lambda e: len(e[2].split('.')) if isinstance(e[2], str) else len(e[2])
    data['idx'] = {k: [e[0], e[1], count(e)] for k, e in lemmas.items()}
    buckets = {}
    for k, e in lemmas.items():
        buckets.setdefault(k[:3], {})[k] = e
    out = os.path.join(SITE, folder, 'data')
    os.makedirs(out, exist_ok=True)
    for b, entries in buckets.items():
        with open(os.path.join(out, b + '.json'), 'w', encoding='utf8') as f:
            json.dump(entries, f, ensure_ascii=False, separators=(',', ':'))
    index = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return head + 'const DATA = ' + index + ';\nconst B = DATA.books' + tail


def split_finder(s):
    """Keep words, names and their counts in the page; move the verses to one file per book, loaded in the background."""
    head, rest = s.split('const D = ', 1)
    raw, tail = rest.split(';\nconst NAMES', 1)
    data = json.loads(raw)
    verses = data.pop('verses')
    lc, ec = [0] * len(data['lemmas']), [0] * len(data['ents'])
    by_book = {}
    for v in verses:
        for i in range(0, len(v[2]), 3):
            lc[v[2][i]] += 1
            if v[2][i + 2] >= 0:
                ec[v[2][i + 2]] += 1
        by_book.setdefault(v[0] // 1000000, []).append(v)
    data['lc'], data['ec'] = lc, ec
    out = os.path.join(SITE, 'finder', 'data')
    os.makedirs(out, exist_ok=True)
    for i, book in enumerate(data['books']):
        with open(os.path.join(out, book + '.json'), 'w', encoding='utf8') as f:
            json.dump(by_book.get(i, []), f, ensure_ascii=False, separators=(',', ':'))
    core = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    return head + 'const D = ' + core + ';\nconst NAMES' + tail


def rel(from_dir, to_dir):
    up = '../' if from_dir else './'
    return up + (to_dir + '/' if to_dir else '')


def main():
    draft, preview = '--draft' in sys.argv, '--preview' in sys.argv
    ja = sys.argv[sys.argv.index('--ja') + 1] if '--ja' in sys.argv else 'kougo'  # the workspace's Japanese text
    ws_text = site_parts.variant(draft, ja)
    with_ws = '--no-workspace' not in sys.argv  # a release of fixes only leaves the workspace, and every link to it, out
    if os.path.exists(SITE):
        shutil.rmtree(SITE)
    os.makedirs(SITE)
    for aid, (src, folder) in PAGES.items():
        s = open(os.path.join(F, src), encoding='utf8').read()
        if folder == 'workshop':  # the workspace comes first in the list of tools, described as this build holds it
            assert s.count('  <!-- ows-allinone -->\n') == 1
            s = s.replace('  <!-- ows-allinone -->\n', ws_text['section'] if with_ws else '')
            if not site_parts.SHOW_DEMO:  # demo videos held back (site_parts.SHOW_DEMO)
                s, n = re.subn(r'  <figure class="demo demo-(?:en|ja)".*?</figure>\n', '', s, flags=re.S)
                assert n == 2, n
        for other, (_, ofolder) in PAGES.items():
            s = s.replace('https://claude.ai/artifact/' + other, rel(folder, ofolder))
        if folder == 'workshop':  # the shelf was written for the site root: its links to the other pages go up one folder
            s = s.replace(' target="_blank" rel="noopener"', '').replace('href="./?', 'href="?')
            s = re.sub(r'(href|src|srcset|poster)="\./', r'\1="../', s)
        assert 'claude.ai/artifact' not in s, (src, re.findall(r'claude\.ai/artifact/\w+', s)[:3])
        if folder in SPLIT:
            s = split_lexicon(s, folder)
        if folder == 'finder':
            s = split_finder(s)
        home = rel(folder, '')
        s = s.replace('<script>document.documentElement.lang = "en";</script>\n', '')
        i = s.index('<div class="wrap">')
        head = re.sub(r'<link\b[^>]*fonts\.googleapis\.com[^>]*>\n?', '', s[:i])
        head = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>\n?', '', head)
        title = re.search(r'<title>(.*?)</title>', head).group(1)
        head = head.replace('<title>%s</title>' % title, '<title>%s</title>' % site_parts.titles(folder, title)[0])
        size = len(gzip.compress(s.encode()))
        weight = f' About {size / 1e6:.1f} MB to download the first time.' if size > 300000 else ''
        loading = (f'<p class="owsload" id="ows-load" role="status">Loading the data for this tool.{weight}</p>\n'
                   '<noscript><p class="owsload">This tool needs JavaScript turned on.</p></noscript>\n')
        # Styles go before any content so the page never flashes the wrong colors while the data downloads. Every tool page
        # carries the design system's components (design/components.css, ows- classes only, page rules under .ows-page) so a
        # tool can use the parts of the other pages (2026-12-15, the study pages' request); the ring mark with a letter is one.
        s = (HEAD + TEXT_EARLY + LANG_EARLY + meta(folder, title) + ICON + fonts(home) + head + CHROME_CSS + TOOL_BAR_CSS + site_parts.COMPONENTS_STYLE + site_parts.MOTION_STYLE + TEXT_CSS +
             (site_parts.site_bar(home, folder) if folder == 'workshop' else ERROR + site_parts.site_bar(home, folder) + loading) +
             landmark(s[i:]) + site_parts.site_foot(home, by_line(folder), with_ws) + ('' if folder == 'workshop' else FAILSAFE) + TEXT_JS + site_parts.MOTION_JS + LANG_JS.replace('__HOME__', home) +
             site_parts.feedback(folder, preview) + site_parts.updates_banner(home) + '\n</html>\n')
        out = os.path.join(SITE, folder, 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w', encoding='utf8').write(s)
        print('%-12s %8d bytes' % (folder, len(s.encode())))
    # The demo videos on the home page: posters are in git, the two mp4 files are not (gitignored, 60 MB); a build copies what is there
    if site_parts.SHOW_DEMO:
        shutil.copytree(os.path.join(F, 'home', 'demo'), os.path.join(SITE, 'demo'))
    shutil.copytree(os.path.join(F, 'reader', 'data'), os.path.join(SITE, 'reader', 'data'))
    shutil.copytree(os.path.join(F, 'compare', 'data'), os.path.join(SITE, 'compare', 'data'))
    shutil.copytree(os.path.join(F, 'highlight', 'data'), os.path.join(SITE, 'lens', 'data'))
    shutil.copytree(os.path.join(F, 'guide', 'data'), os.path.join(SITE, 'workbench', 'data'))
    shutil.copytree(os.path.join(F, 'passage', 'data'), os.path.join(SITE, 'companion', 'data'))
    shutil.copy(os.path.join(F, 'vendor', 'jsdiff', 'diff.min.js'), os.path.join(SITE, 'compare', 'diff.min.js'))
    export_screen_guide.build(os.path.join(SITE, 'screen-guide', 'data'))  # the Screen Guide's scenes, one file per series and season
    # UBS dictionary senses (scripts/export_ubs.py): CC BY-SA 4.0 data in its own folder beside each Word Study page
    for lang, folder in (('g', 'word-study'), ('h', 'hebrew')):
        src = os.path.join(F, 'study', 'ubs', lang)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(SITE, folder, 'ubs'))
            with open(os.path.join(SITE, folder, 'ubs', 'LICENSE.txt'), 'w', encoding='utf8') as f:
                f.write('The files in this folder are adapted from the UBS open dictionaries (https://github.com/ubsicap/ubs-open-license)\n'
                        'and are licensed under CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/ .\n'
                        + ('UBS Dictionary of New Testament Greek, (c) United Bible Societies, 2023.\n' if lang == 'g' else 'UBS Dictionary of Biblical Hebrew (c) United Bible Societies, 2026.\n')
                        + 'Changes: only domain, definition, glosses, reference counts and Louw-Nida codes are kept; link markup reduced to text.\n')
    # YouVersion Platform (frontends/yv/yv.js): the module, the approved versions, and a config whose key is a
    # placeholder; the Pages workflow (scripts/ship_site.py PAGES_WORKFLOW) fills it from the repo secret at deploy time.
    os.makedirs(os.path.join(SITE, 'yv'), exist_ok=True)
    for f in ('yv.js', 'versions.json', 'sync.js'):
        shutil.copy(os.path.join(F, 'yv', f), os.path.join(SITE, 'yv', f))
    with open(os.path.join(SITE, 'yv', 'config.js'), 'w') as f:
        f.write("/* Filled at deploy time from the repo secret by the Pages workflow; the committed file holds only the placeholder. */\n"
                "(function () { var k = '__OWS_YVP_APP_KEY__'; if (window.YV && k.indexOf('__OWS') !== 0) window.YV.provider = function () { return { key: k }; }; })();\n")
    # The group's pages: the home page at the site root and Join us. Plain HTML, the same head and footer as the tools.
    for plain, folder in (('group', ''), ('join', 'join')) + LAB + OTHER_PAGES:
        if folder == 'words' and not with_ws:
            continue  # it reads the workspace's chapters and word links
        s = dialect_pages.page(folder) if folder in dialect_pages.PAGES else open(os.path.join(ROOT, plain) if plain.endswith('.html') else os.path.join(F, 'home', plain + '.html'), encoding='utf8').read()
        if folder == 'gospel-japanese':
            s = s.replace('__TITLE__', lesson_pack.load(lesson_pack.JAPANESE)['title']['en'])  # the head is made from the title below
        if folder == 'learn':
            s = s.replace('<title>__NAME__</title>', '<title>%s</title>' % learn_pack.NAME)  # the name is written in one place
        title = re.search(r'<title>(.*?)</title>', s).group(1)
        s = s.replace('<title>%s</title>' % title, '<title>%s</title>' % site_parts.titles(folder, title)[0])
        if folder == 'design':  # the gallery shows a copy of the header controls next to its description
            s = s.replace('__CONTROLS__', CONTROLS.replace('owslang-menu"', 'owslang-menu-demo"').replace('class="owslang-menu-demo"', 'class="owslang-menu"'))  # a second copy needs its own id; the class stays, the language script finds the menu by it
        elif folder == 'gospel-japanese':  # lessons and the checked verse cards go in the page; romaji for the cards comes from WanaKana
            s = gospel_japanese(s, ja == 'kougo')
        elif folder in ('learn', 'learn/check'):  # the app's data: the Gospel Japanese pack, the Freedom Bible cards (the Kougo-yaku cards when learn_pack.SHOW_KOUGO is on), the two measures
            s = learn_pack.fill(s, 'check' if folder == 'learn/check' else 'app', verses=ja == 'kougo')
            if '"urdu":{' in s:  # this build carries the Urdu unit (learn_pack.SHOW_URDU, on unless OWS_URDU=0): its two faces
                mark = '<script id="l%s-data" type="application/json">' % ('c' if folder == 'learn/check' else 'r')
                assert s.count(mark) == 1, folder  # kept in the page (inert, before its data) and loaded by it only when Urdu is shown; the site audit of 2026-12-09 found it loading for every learner
                s = s.replace(mark, '<template id="ows-urdu-fonts">' + site_parts.urdu_fonts('../' * (folder.count('/') + 1)) + '</template>\n' + mark)
        elif folder in ('join', 'revival', 'why', 'languages', 'lessons', 'tract', 'tools', 'projects', 'screen-guide', 'auth', 'signin') or folder in dialect_pages.PAGES:  # plain text with links to its sources; nothing to fill in
            pass
        elif folder == 'words':  # Greek and Hebrew words spelled in Latin letters: the same rules as Word Study, kept in one place
            study = open(os.path.join(F, 'study', 'template.html'), encoding='utf8').read()
            assert s.count('/*LATIN*/') == 1
            s = s.replace('/*LATIN*/', study[study.index('// LATIN-SEARCH-START'):study.index('// LATIN-SEARCH-END')].strip())
        elif folder.startswith('lab'):  # the Lab: beta projects, each page marked "under construction" (tests check it)
            assert 'Under construction, beta' in s, plain
            if folder == 'lab/translation-benchmark':  # draft numbers for open texts, off until Kentaro says yes (bench_section.SHOW_BENCH_RESULTS)
                s = bench_section.apply(s)
            if folder == 'lab/translation-system':
                s = mts_preview.insert(s)
        elif plain == 'group':  # the home page: one verse of the Interlinear Reader's own data, to try in place
            assert s.count('__INTERLINEAR__') == 1
            s = s.replace('__INTERLINEAR__', site_parts.home_interlinear())
            assert s.count('__WALL__') == 1
            s = s.replace('__WALL__', home_wall.markup())  # the wall of language and the ring's stream (scripts/home_wall.py)
        elif folder == 'read':  # the Strong's draft is shown in the workspace; a build without it sends the reader to Join us
            assert s.count('__STRONGS__') == 1 and s.count('__LATEST__\n') == 1
            s = s.replace('__LATEST__\n', site_parts.latest_updates().replace('href="./updates/"', 'href="../updates/"'))
            s = s.replace('__STRONGS__', '../workspace/?word=G746#kougo-draft' if with_ws else '../join/')  # one word's draft renderings in Word Study
        home = '../' * (folder.count('/') + 1) if folder else './'  # the Lab's project pages are two folders down
        s = s.replace('__SOCIAL__', site_parts.social(home))  # the Find us buttons of the home page and read/
        i = s.index('<div class="wrap">')
        s = (HEAD + TEXT_EARLY + LANG_EARLY + meta(folder, title) + ICON + fonts(home) + s[:i] + ring_style(home, folder) + CHROME_CSS + site_parts.COMPONENTS_STYLE + site_parts.MOTION_STYLE + TEXT_CSS +
             site_parts.site_bar(home, folder) + landmark(s[i:]) +
             site_parts.site_foot(home, by_line(folder), with_ws) + TEXT_JS + site_parts.MOTION_JS + LANG_JS.replace('__HOME__', home) + site_parts.feedback(folder or 'home', preview) +
             site_parts.updates_banner(home) + '\n</html>\n')
        os.makedirs(os.path.join(SITE, folder), exist_ok=True)
        open(os.path.join(SITE, folder, 'index.html'), 'w', encoding='utf8').write(s)
        print('%-12s %8d bytes' % (folder or '(home)', len(s.encode())))
        if folder == 'tract':  # the card files (scripts/build_tract.py)
            shutil.copytree(os.path.join(F, 'tract', 'cards'), os.path.join(SITE, folder, 'cards'))
        if folder == 'learn':  # installable and usable offline: its own manifest in place of the site's, and a worker for this folder only
            page_file = os.path.join(SITE, folder, 'index.html')
            s = open(page_file, encoding='utf8').read()
            for old, new in (('<link rel="manifest" href="/site.webmanifest">', '<link rel="manifest" href="./manifest.webmanifest">'),
                             ('<link rel="apple-touch-icon" href="/apple-touch-icon.png">', '<link rel="apple-touch-icon" href="./apple-touch-icon.png">')):
                assert s.count(old) == 1, old
                s = s.replace(old, new)
            open(page_file, 'w', encoding='utf8').write(s)
            for name in learn_pack.ASSETS:  # the app's icons and mark
                shutil.copy(os.path.join(F, 'learn', name), os.path.join(SITE, folder, name))
            open(os.path.join(SITE, folder, 'manifest.webmanifest'), 'w', encoding='utf8').write(learn_pack.manifest())
        if folder in ('gospel-japanese', 'learn'):
            shutil.copy(os.path.join(F, 'workspace', 'vendor', 'wanakana', 'wanakana.min.js'), os.path.join(SITE, folder, 'wanakana.min.js'))
            # the MIT notice travels with each copy (the minified file carries none)
            shutil.copy(os.path.join(F, 'workspace', 'vendor', 'wanakana', 'LICENSE'), os.path.join(SITE, folder, 'wanakana.LICENSE.txt'))
        if folder == 'learn':  # when a word comes back for review: ts-fsrs (MIT, frontends/vendor/ts-fsrs)
            shutil.copy(os.path.join(F, 'vendor', 'ts-fsrs', 'ts-fsrs.umd.js'), os.path.join(SITE, folder, 'fsrs.js'))
            shutil.copy(os.path.join(F, 'vendor', 'ts-fsrs', 'LICENSE'), os.path.join(SITE, folder, 'fsrs.LICENSE.txt'))
            # the choices of a question: quiz-difficulty (MIT, frontends/vendor/quiz-difficulty)
            shutil.copy(os.path.join(F, 'vendor', 'quiz-difficulty', 'quiz-difficulty.global.js'), os.path.join(SITE, folder, 'choices.js'))
            shutil.copy(os.path.join(F, 'vendor', 'quiz-difficulty', 'LICENSE'), os.path.join(SITE, folder, 'choices.LICENSE.txt'))
    # The sources and updates pages are plain HTML with no data, built with the same head and footer
    for plain in ('sources', 'updates'):
        s = open(os.path.join(F, 'home', plain + '.html'), encoding='utf8').read()
        title = re.search(r'<title>(.*?)</title>', s).group(1)
        s = s.replace('<title>%s</title>' % title, '<title>%s</title>' % site_parts.titles(plain, title)[0])
        i = s.index('<div class="wrap">')
        s = (HEAD + TEXT_EARLY + LANG_EARLY + meta(plain, title) + ICON + fonts('../') + s[:i] + ring_style('../', plain) + CHROME_CSS + TOOL_BAR_CSS + site_parts.COMPONENTS_STYLE + site_parts.MOTION_STYLE + TEXT_CSS + site_parts.site_bar('../', plain) + landmark(s[i:]) +
             site_parts.site_foot('../', by_line(plain), with_ws) + TEXT_JS + site_parts.MOTION_JS + LANG_JS.replace('__HOME__', '../') + site_parts.feedback(plain, preview) +
             site_parts.updates_banner('../') + '\n</html>\n')
        os.makedirs(os.path.join(SITE, plain), exist_ok=True)
        open(os.path.join(SITE, plain, 'index.html'), 'w', encoding='utf8').write(s)
    # The page the claude.ai review page sends its answers through (it cannot reach Google itself): no index, no chrome
    cfg = site_parts.feedback_config()
    if cfg['endpoint']:
        s = open(os.path.join(F, 'home', 'review-send.html'), encoding='utf8').read()
        conf = {'endpoint': cfg['endpoint'], 'fields': cfg['fields']}
        s = s.replace('__FBCONF__', json.dumps(conf, ensure_ascii=False).replace('</', '<\\/'))
        s = s.replace('</head>', site_parts.TOKENS_STYLE + '</head>', 1)  # on the design tree: tokens here, the tool tier from apply_tiers
        os.makedirs(os.path.join(SITE, 'review-send'), exist_ok=True)
        open(os.path.join(SITE, 'review-send', 'index.html'), 'w', encoding='utf8').write(s)
    # The public Freedom Bible review page is built from its own source here, so every release carries the current header
    # controls (it used to be built once by hand and kept on the live site, and fell behind)
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'build_public_review.py'), SITE], check=True, stdout=subprocess.DEVNULL)
    # Each language but English: its strings file, and /<code>/ paths that open each page in that language
    os.makedirs(os.path.join(SITE, 'i18n'), exist_ok=True)
    # jpnm-review is built apart (build_public_review.py) and lives on the live site; its /<code>/ path is made here
    folders = sorted({f for _, f in PAGES.values()} | {'', 'join', 'sources', 'updates', 'jpnm-review'} | {f for _, f in LAB + OTHER_PAGES} | ({'workspace'} if with_ws else set()))
    import build_public_review  # here, not at the top: it imports this module for the header parts
    describe = dict(DESCRIBE, workspace=site_parts.WS_DESCRIBE, **{'jpnm-review': build_public_review.DESCRIBE_EN})
    for code, own, _ in site_parts.LANGS:
        if code == 'en':
            continue
        strings = json.loads(json.dumps(site_parts.strings(code)))  # a copy: the file as the pages read it (site_parts.tidy_strings)
        if code == 'ja':
            strings['text'].update(bench_section.ja_strings())
            if with_ws:
                strings['text']['Study Workspace'] = 'スタディ・ワークスペース'
                strings['text'][ws_text['en']] = ws_text['ja']
        with open(os.path.join(SITE, 'i18n', code + '.json'), 'w', encoding='utf8') as f:
            json.dump(strings, f, ensure_ascii=False, indent=1)
        for folder in folders:
            out = os.path.join(SITE, code, folder, 'index.html')
            os.makedirs(os.path.dirname(out), exist_ok=True)
            to = '../' * (folder.count('/') + 2) + folder + '/' if folder else '../'
            if code == 'ja':
                title = site_parts.titles(folder, site_parts.NAME_JA.get(folder, 'みんなのみことば'))[1]  # the same Japanese title the page itself shows
                desc = site_parts.DESCRIBE_JA.get(folder, 'みんなのみことば：無料の聖書原語スタディ（日本語と英語）。')
                opens = '日本語で開く'
            else:  # from the language's strings file (meta), English where it has none
                title = site_parts.title_in(code, folder, site_parts.NAME_EN.get(folder, 'Open Word'))
                desc = site_parts.describe_in(code, folder, describe[folder])
                opens = site_parts.page_meta(code).get('open') or own
            open(out, 'w', encoding='utf8').write(LANG_REDIRECT.format(
                lang=site_parts.HTML_LANG.get(code, code), code=code, site=html.escape(site_parts.site_name(code)), locale=site_parts.OG_LOCALE[code],
                to=to, url=SITE_URL + (folder + '/' if folder else ''), self_url=SITE_URL + code + '/' + (folder + '/' if folder else ''),
                image=site_parts.og_image_tags(folder, code),  # the product's own card in this language (Gospelingo, Open Word or the group)
                title=html.escape(title), desc=html.escape(desc), open=html.escape(opens)))
    # Old addresses that people may still hold (links.json 'redirects'): each becomes a small page that sends the reader on,
    # keeping the #hash. good-news/ and ja/good-news/ are on tract cards printed from the 12-06 build; the card page is /tract/.
    for old, new in site_parts.links().get('redirects', {}).items():
        out = os.path.join(SITE, old, 'index.html')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        to = '../' * old.rstrip('/').count('/') + '../' + new
        open(out, 'w', encoding='utf8').write(REDIRECT.format(to=html.escape(to), url=html.escape(SITE_URL + new)))
    open(os.path.join(SITE, '.nojekyll'), 'w').close()
    # Domain checks for outside services (Kentaro, 2026-12-17: Discord "Connect your Domain", "do this for oss now").
    # .nojekyll above lets GitHub Pages serve the dot folder.
    shutil.copytree(os.path.join(F, 'well-known'), os.path.join(SITE, '.well-known'), dirs_exist_ok=True)
    # The Study Workspace: the same site, one navigation. --draft puts the machine alignment in, labelled as a draft.
    if with_ws:
        site_parts.build_workspace(SITE, draft, preview, ja)
        word_pages.build(SITE, SITE_URL + 'words/', site_parts.og_image_tags('words'))
    # Visit counts: the Cloudflare beacon on every page a person reads, once the site token exists (site_parts.add_beacon).
    # Before the service worker, so its hash covers the pages as served.
    site_parts.add_beacon(SITE)
    # Every page of the design system gets its tier (design/README.md, "The tree"): before the service worker's hash.
    site_parts.apply_tiers(SITE)
    # The learning app's service worker, last: its version is a hash of the built files it keeps (both pages, the Japanese strings)
    with open(os.path.join(SITE, 'learn', 'sw.js'), 'w', encoding='utf8') as f:
        f.write(learn_pack.worker(os.path.join(SITE, 'learn')))
    site_parts.copy_brand(SITE)
    # the pictures of the two beta products on the home page: screenshots of the built pages (frontends/home/shots/README.md)
    shutil.copytree(os.path.join(F, 'home', 'shots'), os.path.join(SITE, 'shots'))
    # the word ring of the home page, one per page language (scripts/build_rings.py)
    shutil.copytree(os.path.join(F, 'home', 'rings'), os.path.join(SITE, 'rings'))
    site_parts.copy_fonts(SITE)
    site_parts.write_crawl_files(SITE, dict(DESCRIBE, workspace=site_parts.WS_DESCRIBE), with_ws, draft, ja)
    shutil.copy(os.path.join(ROOT, 'NOTICE.md'), os.path.join(SITE, 'NOTICE.md'))


if __name__ == '__main__':
    main()
