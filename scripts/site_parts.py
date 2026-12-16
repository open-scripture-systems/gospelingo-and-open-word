"""Parts of the public site shared by the full build (build_site.py) and the overlay on the live site (site_overlay.py).

- the Study Workspace as a folder of the site (workspace/), with the same navigation as the single tools
- the feedback button that every page carries
- the list of permanent links (links.json): a path listed there is never removed; if it moves, the old path redirects
"""
import html, json, os, re, shutil

import learn_pack  # the working name of the learning app, in one place (learn_pack.NAME)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ROOT, 'frontends')
WS = os.path.join(F, 'workspace')
WS_CODE = ['app.css', 'app.js', 'panels.js', 'kana.js', 'wordstudy.js', 'resources.js', 'search.js', 'guide.js', 'wordmenu.js', 'wordtable.js', 'xrefs.js', 'gsearch.js', 'usage.js', 'hover.js', 'struct.js', 'hebrew.js', 'hword.js', 'hsearch.js', 'grammar.js', 'readplan.js']
# folder, English name, Japanese name (the Japanese names are the ones in frontends/i18n/ja.json)
TOOLS = [
    ['reader', 'Interlinear Reader', '逐語対訳リーダー'], ['compare', 'Compare Translations', '翻訳の比較'],
    ['word-study', 'Word Study', '語句研究'], ['hebrew', 'Hebrew Word Study', 'ヘブライ語の語句研究'],
    ['wheel', 'Word Wheel', 'ワードホイール（訳語の輪）'], ['workbench', 'Passage Workbench', '本文ワークベンチ'],
    ['companion', 'Passage Companion', '聖書箇所コンパニオン'], ['lens', 'Grammar Lens', '文法レンズ'],
    ['finder', 'Verse Finder', '節の検索'], ['factbook', 'People and Places', '人名・地名事典'],
    ['sources', 'Sources and licences', '出典とライセンス'], ['updates', 'Updates', '更新情報'],
]
HOUSE = '<svg class="a2ico" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false"><path d="M3 11.2 12 4l9 7.2V20a1 1 0 0 1-1 1h-5.5v-6h-5v6H4a1 1 0 0 1-1-1z" fill="currentColor"/></svg>'
# The home button: the same icon and word in the same corner of every page (the workspace menu uses the same icon)
# The demo videos (2026-11-20): held off the site on 2026-11-23 until the professor shown them had seen them; he replied on
# 2026-11-25 that nothing in them is a problem, so they are back (Kentaro, 2026-11-25). They sit on the Open Word
# page (workshop/), the tool shelf they were made for. False takes the two figures, the files and the structured data off.
SHOW_DEMO = True

# The Open Scripture Systems ring logo (frontends/brand, chosen 2026-11-23). Icons and the link-preview image sit at the
# site root, where browsers and link previews look for them; the marks are in brand/. Dark mode swaps the mark.
BRAND_FILES_ROOT = ('favicon.svg', 'favicon.ico', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'icon-512-maskable.png',
                    'og-image.png', 'site.webmanifest')
BRAND_HEAD = ('<link rel="icon" href="/favicon.ico" sizes="48x48">\n<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
              '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n<link rel="manifest" href="/site.webmanifest">\n'
              '<meta name="theme-color" content="#1f3a5f">\n')


# Where else to find the group: LinkedIn and GitHub, each as its own mark with its name (design/components.md, "Find us").
# The same markup as on the home page and on read/.
# LinkedIn's own [in] logo files (frontends/brand/linkedin, from brand.linkedin.com/downloads after the group's owner accepted
# LinkedIn's brand terms on 2026-12-10), unaltered: black on the light theme, white on the dark one, 21 pixels tall (the
# minimum LinkedIn names), with clear space of one [in] width before its name (.ows-li in design/components.css).
LINKEDIN_MARK = ('<picture class="ows-li" style="display:block;flex:none"><source srcset="__HOME__brand/linkedin/InBug-White.png" media="(prefers-color-scheme: dark)">'
                 '<img src="__HOME__brand/linkedin/InBug-Black.png" width="840" height="779" alt="" aria-hidden="true" style="display:block;height:21px;width:auto"></picture>')
_SOCIAL = '<ul class="ows-social"><li><a class="ows-btn" href="https://www.linkedin.com/company/open-scripture-systems/" aria-label="Open Scripture Systems on LinkedIn">' + LINKEDIN_MARK + '<span>LinkedIn</span></a></li><li><a class="ows-btn" href="https://github.com/open-scripture-systems" aria-label="Open Scripture Systems on GitHub"><svg class="ows-ic" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false"><path fill="currentColor" d="M10.226 17.284c-2.965-.36-5.054-2.493-5.054-5.256 0-1.123.404-2.336 1.078-3.144-.292-.741-.247-2.314.09-2.965.898-.112 2.111.36 2.83 1.01.853-.269 1.752-.404 2.853-.404 1.1 0 1.999.135 2.807.382.696-.629 1.932-1.1 2.83-.988.315.606.36 2.179.067 2.942.72.854 1.101 2 1.101 3.167 0 2.763-2.089 4.852-5.098 5.234.763.494 1.28 1.572 1.28 2.807v2.336c0 .674.561 1.056 1.235.786 4.066-1.55 7.255-5.615 7.255-10.646C23.5 6.188 18.334 1 11.978 1 5.62 1 .5 6.188.5 12.545c0 4.986 3.167 9.12 7.435 10.669.606.225 1.19-.18 1.19-.786V20.63a2.9 2.9 0 0 1-1.078.224c-1.483 0-2.359-.808-2.987-2.313-.247-.607-.517-.966-1.034-1.033-.27-.023-.359-.135-.359-.27 0-.27.45-.471.898-.471.652 0 1.213.404 1.797 1.235.45.651.921.943 1.483.943.561 0 .92-.202 1.437-.719.382-.381.674-.718.944-.943"/></svg><span>GitHub</span></a></li></ul>'


def social(home):
    """The Find us buttons with the paths of the LinkedIn files from a page that is `home` below the site root."""
    return _SOCIAL.replace('__HOME__', home)


SOCIAL = social('{home}')  # for FOOT, which build_site.py formats with each page's own home

def brand_mark(home, size, cls='osslogo', alt=''):
    """The ring logo as a picture that follows the reader's light or dark mode. It carries ows-ring, so it turns under a
    pointer and on keyboard focus of the link that holds it, like every ring on the site (design/motion.css)."""
    return ('<picture class="%s ows-ring" style="display:inline-flex;flex:none;vertical-align:middle">'
            '<source srcset="%sbrand/oss-mark-sm-dark.svg" media="(prefers-color-scheme: dark)">'
            '<img src="%sbrand/oss-mark-sm.svg" width="%d" height="%d" alt="%s" style="display:block"></picture>' % (cls, home, home, size, size, alt))


LETTERS = ('g', 'o')  # the marks with a letter: mark-g.svg (Gospelingo) and mark-o.svg (Open Word)


def letter_svg(mark, ring):
    """The letter of a mark with a letter (mark-g.svg, mark-o.svg), alone on the same 1000 by 1000 drawing, so a page
    can lay it over the plain ring and turn only the ring (.ows-ringmark, design/components.css). `ring` is the plain
    ring file of the same colours: the mark must be that ring plus one last group holding the letter, or the two
    layers would not look like the mark."""
    groups = re.findall(r'<g fill="[^"]+">.*?</g>', mark, flags=re.S)
    assert groups[:-1] == re.findall(r'<g fill="[^"]+">.*?</g>', ring, flags=re.S), 'the mark is no longer the plain ring plus a letter'
    letter = groups[-1]
    assert letter.count('<path ') == 1 and '<circle' not in letter, letter[:200]
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">\n' + letter + '\n</svg>\n'


def copy_brand(site):
    src = os.path.join(F, 'brand')
    os.makedirs(os.path.join(site, 'brand'), exist_ok=True)
    for name in BRAND_FILES_ROOT:
        shutil.copyfile(os.path.join(src, name), os.path.join(site, name))
    # the pages show the small-size export (oss-mark-sm, same drawing, a third of the bytes); the full files stay for
    # anyone who links to them
    # mark-g and mark-o: the ring with one letter, the marks of the two groups of work on the home page (2026-12-07)
    for name in ('oss-mark.svg', 'oss-mark-dark.svg', 'oss-mark-sm.svg', 'oss-mark-sm-dark.svg', 'mark-g.svg', 'mark-g-dark.svg', 'mark-o.svg', 'mark-o-dark.svg'):
        shutil.copyfile(os.path.join(src, name), os.path.join(site, 'brand', name))
    # letter-g and letter-o (and -dark): the letter of each mark alone, made here from the mark files and never edited by
    # hand; the pages lay it over the plain ring so that the ring turns and the letter stays upright (2026-12-14)
    for letter in LETTERS:
        for dark in ('', '-dark'):
            with open(os.path.join(src, 'mark-%s%s.svg' % (letter, dark)), encoding='utf8') as f, open(os.path.join(src, 'oss-mark-sm%s.svg' % dark), encoding='utf8') as r:
                svg = letter_svg(f.read(), r.read())
            with open(os.path.join(site, 'brand', 'letter-%s%s.svg' % (letter, dark)), 'w', encoding='utf8') as f:
                f.write(svg)
    # the link-preview cards of each product and language (scripts/build_og.py), at /og/; English, Japanese and Spanish
    # (Chinese once its font is in), kept at the same addresses even where no page in that language names them yet
    os.makedirs(os.path.join(site, 'og'), exist_ok=True)
    for name in sorted(os.listdir(os.path.join(src, 'og'))):
        if name.endswith('.png'):
            shutil.copyfile(os.path.join(src, 'og', name), os.path.join(site, 'og', name))
    # LinkedIn's own [in] logo files for the Find us buttons (LINKEDIN_MARK), unaltered
    os.makedirs(os.path.join(site, 'brand', 'linkedin'), exist_ok=True)
    for name in ('InBug-Black.png', 'InBug-White.png', 'LI-In-Bug.png'):
        shutil.copyfile(os.path.join(src, 'linkedin', name), os.path.join(site, 'brand', 'linkedin', name))


# ---------- The design system (design/README.md) ----------
DESIGN = os.path.join(ROOT, 'design')
with open(os.path.join(DESIGN, 'tokens.css'), encoding='utf8') as _f:
    TOKENS_STYLE = '<!-- ows-tokens: design/tokens.css -->\n<style>\n' + _f.read() + '</style>\n'
with open(os.path.join(DESIGN, 'components.css'), encoding='utf8') as _f:
    COMPONENTS_STYLE = '<!-- ows-components: design/components.css -->\n<style>\n' + _f.read() + '</style>\n'
# The ring mark with a letter alone, for the pages built without components.css (the single tools and the Open Word
# page, whose large mark is the ring with an O): the same lines, read from the same file.
RINGMARK_STYLE = ('<!-- ows-ringmark: design/components.css -->\n<style>\n' +
                  re.search(r'/\* ---- Ring mark with a letter.*?/\* ---- end of the ring mark with a letter ---- \*/\n', COMPONENTS_STYLE, flags=re.S).group(0) + '</style>\n')
with open(os.path.join(DESIGN, 'motion.css'), encoding='utf8') as _f:
    # after the tokens and the components, so its transitions win; every page and the Study Workspace carry it
    MOTION_STYLE = '<!-- ows-motion: design/motion.css -->\n<style>\n' + _f.read() + '</style>\n'
with open(os.path.join(DESIGN, 'chrome.css'), encoding='utf8') as _f:
    # the site header and the site footer, on every page (after the tokens)
    CHROME_STYLE = '<!-- ows-chrome: design/chrome.css -->\n<style>\n' + _f.read() + '</style>\n'
# The tree of the design system (design/README.md, "The tree", 2026-12-15): tokens.css is the root, and every page is one
# of four tiers, each a file in design/tiers/ that redefines the root's type, density and control tokens for its kind of
# page (the pattern of IBM Carbon's themes and GitHub Primer's modes: one set of token names, a class that swaps values).
# A page's tier comes from its folder, without the language prefix. apply_tiers() writes the class on <html> and puts the
# tier's file inline after the page's other styles, on every built page that carries the design system.
TIERS = {
    'landing': ('', 'join', 'projects', 'tools'),
    'product': ('workspace', 'learn', 'workshop', 'gospel-japanese'),
    'project': ('why', 'read', 'lab', 'languages', 'lessons', 'revival', 'sources', 'updates', 'design', 'tract', 'auth', 'signin',
                'join/apply'),  # the long application: a page to read and fill in, not a front door like join/ above it
    'tool': ('companion', 'compare', 'factbook', 'finder', 'hebrew', 'lens', 'reader', 'wheel', 'word-study', 'workbench',
             'screen-guide', 'jpnm-review', 'review-send', 'kougo-concordance', 'kougo-review'),
}
TIER_OF = {folder: tier for tier, folders in TIERS.items() for folder in folders}
TIER_STYLE = {}
for _t in TIERS:
    with open(os.path.join(DESIGN, 'tiers', _t + '.css'), encoding='utf8') as _f:
        TIER_STYLE[_t] = '<!-- ows-tier: design/tiers/%s.css -->\n<style>\n%s</style>\n' % (_t, _f.read())


def tier_of(rel):
    """The tier of a built page from its path under site/ (ja/word-study/index.html is a tool, index.html the landing)."""
    parts = rel.replace(os.sep, '/').split('/')[:-1]
    if parts and parts[0] in CODES:
        parts = parts[1:]
    # a page named with its whole path (join/apply) has its own tier; any other takes the tier of its first folder
    return TIER_OF.get('/'.join(parts)) or TIER_OF.get(parts[0] if parts else '', 'tool')


def apply_tiers(site):
    """Give every built page of the design system its tier (the class on <html>, the tier's tokens inline) and its
    character set as the first thing in <head>."""
    for top, _dirs, files in os.walk(site):
        if 'index.html' not in files:
            continue
        path = os.path.join(top, 'index.html')
        with open(path, encoding='utf8') as f:
            s = f.read()
        if '<!-- ows-tokens' not in s and 'ows-tokens' not in s:
            continue  # a redirect or a page outside the design system
        tier = tier_of(os.path.relpath(path, site))
        m = re.search(r'<html\b[^>]*>', s)
        tag = m.group(0)
        if 'class="' in tag:
            new = tag.replace('class="', 'class="ows-tier-%s ' % tier, 1)
        else:
            new = tag[:-1] + ' class="ows-tier-%s">' % tier
        s = s[:m.start()] + new + s[m.end():]
        i = s.find('</head>')
        s = s[:i] + TIER_STYLE[tier] + s[i:]
        # the character set first in <head>, inside the first 1024 bytes as HTML asks (a page's template brings its own
        # further down, after the build's early scripts; Lighthouse flagged it on /reader/ and /finder/, 2026-12-15)
        s = re.sub(r'<meta charset="[^"]*">\n?', '', s)
        s = s.replace('<head>', '<head>\n<meta charset="utf-8">', 1)
        with open(path, 'w', encoding='utf8') as f:
            f.write(s)


# The interaction kit (design/kit.js, design/components.md "Interaction kit"): the section reveals of design/motion.css and
# the parts a page opts into with a data attribute (progress, a loop with its pause button, pick and explain, tabs,
# filter). Nothing is hidden first, so without the script the page is all there. MOTION_JS is its older name.
with open(os.path.join(DESIGN, 'kit.js'), encoding='utf8') as _f:
    KIT_JS = '<script>\n' + _f.read() + '</script>\n'
MOTION_JS = KIT_JS
# English, Japanese and larger text in the top right corner of every page (design/components.md, "Header controls").
# The language buttons say where they go (data-lang); the build's language script and text-size script run them.
# The languages of the site, in the order of the menu: (code, name in its own language, short label on the globe button).
# A language is one more entry here plus its strings file, frontends/i18n/<code>.json (scripts/i18n_tool.py says what the
# file holds and checks one). LANGS, the languages a build carries, are those whose file is there: a language is on the
# site from the release that has its strings.
ALL_LANGS = [('en', 'English', 'EN'), ('ja', '日本語', '日本語'), ('es', 'Español', 'ES'), ('zh', '中文', '中文'), ('fr', 'Français', 'FR')]
I18N = os.path.join(F, 'i18n')
LANGS = [l for l in ALL_LANGS if l[0] == 'en' or os.path.exists(os.path.join(I18N, l[0] + '.json'))]
CODES = [c for c, _, _ in LANGS]
# What the page's lang attribute, hreflang and og:locale say for a code (Chinese here is the Simplified script; Spanish is
# Latin American, a region og:locale can name and hreflang need not)
HTML_LANG = {'zh': 'zh-Hans'}
OG_LOCALE = {'en': 'en_US', 'ja': 'ja_JP', 'es': 'es_LA', 'zh': 'zh_CN', 'fr': 'fr_FR'}
# Languages whose site text its speakers have not yet reviewed: every page says so in one line under the header, with the
# design system's one status label, Draft, and a link that opens the Feedback panel to report a line (design/README.md,
# principle 2; design/components.md, "Draft line of a language"). Take a code out when its reviewers have been through it.
DRAFT_LANGS = ('es', 'zh', 'fr')
# The English of the strings that live in each language's file under "format" and "ui" (scripts/i18n_tool.py template)
FORMAT_EN = {'chapter': '', 'verseSep': ':', 'parenOpen': ' (', 'parenClose': ')', 'comma': ', '}
FEEDBACK_EN = {
    'btn': 'Feedback', 'title': 'Tell us what you think',
    'lead': 'What helped, what did not, what is missing? A mistake in the data is useful too.',
    'msg': 'Your note', 'contact': 'Email, only if you would like a reply (optional)',
    'priv': 'Your note goes to a Google Form, so Google receives it, as it does any web request. Sent with it: the name of this page and its language, and your email only if you write one. No account on this site. Your words are read privately and are not published.',
    'send': 'Send', 'close': 'Close', 'empty': 'Please write a few words first.', 'ok': 'Sent. Thank you.',
    'fail': 'Could not send. Your note is still here; please check your connection and try again.',
    'preview': 'Preview only: the form is not connected yet, so nothing was sent.',
}
UPDATES_EN = {'label': 'Updates', 'new': 'New updates', 'close': 'Close'}
DRAFT_EN = {'label': 'Draft', 'text': 'This translation is a draft: speakers of this language have not yet reviewed it.',
            'report': 'Report a line', 'now': 'The line as it reads now:', 'better': 'How it should read:'}
SECTIONS = ('_readme', 'switch', 'note', 'blocks', 'text', 'patterns', 'books', 'bookAbbr', 'grammar', 'grammarIn', 'abbrIn', 'oneWordIn',
            'grammarPhrases', 'grammarGreek', 'grammarMenu', 'grammarTidy', 'pageNote', 'listTerms', 'meta', 'format', 'ui')


def tidy_strings(d):
    """A strings file as the pages read it: an entry written at the top level by mistake (English text as the key) is
    moved into "text", where the language script looks; a file without a format section reads as English punctuation."""
    for k in [k for k in d if k not in SECTIONS and isinstance(d[k], str)]:
        d.setdefault('text', {})[k] = d.pop(k)
    d['format'] = dict(FORMAT_EN, **d.get('format', {}))
    return d


_STRINGS = {}


def strings(code):
    """The strings file of a language (frontends/i18n/<code>.json); {} for English and for a language without a file."""
    if code not in _STRINGS:
        path = os.path.join(I18N, code + '.json')
        _STRINGS[code] = {}
        if code != 'en' and os.path.exists(path):
            with open(path, encoding='utf8') as f:
                _STRINGS[code] = tidy_strings(json.load(f))
    return _STRINGS[code]


def ui_table(section, english):
    """One small table of interface strings for the scripts that are written into every page (the Feedback panel, the
    updates notice): key -> {code: string}, English always there, a language only where its file has the string."""
    return {k: dict({'en': en}, **{c: strings(c)['ui'][section][k] for c in CODES
                                  if strings(c).get('ui', {}).get(section, {}).get(k)}) for k, en in english.items()}


def js(x):
    return json.dumps(x, ensure_ascii=False).replace('</', '<\\/')


GLOBE = ('<svg class="owsglobe-ic" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false"><g fill="none" '
         'stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c2.6 '
         '2.8 3.9 6 3.9 9.5S14.6 18.7 12 21.5M12 2.5C9.4 5.3 8.1 8.5 8.1 12s1.3 6.7 3.9 9.5"/></g></svg>')
CONTROLS = ('<div class="owsctl" data-ows-controls role="group" aria-label="Language and text size">'
            '<div class="owslang" data-ows-control="lang" translate="no">'
            '<button type="button" class="owsglobe" aria-expanded="false" aria-controls="owslang-menu" aria-label="EN (English), Language / 言語">'
            + GLOBE + '<span class="owsglobe-cur">EN</span></button>'
            '<ul class="owslang-menu" id="owslang-menu" hidden>'
            + ''.join('<li><button type="button" class="owslang-btn" data-lang="%s" lang="%s" aria-pressed="%s">%s</button></li>'
                      % (c, c, 'true' if c == 'en' else 'false', name) for c, name, _ in LANGS) +
            '</ul></div>'
            '<button type="button" class="owsbig-btn" data-ows-control="big" aria-pressed="false">'
            '<span class="owsbig-glyph" aria-hidden="true">Aa</span><span class="owsbig-lbl">Larger text</span></button></div>')
CONTROLS_CSS = """<style>
/* Header controls: the language menu and larger text, one row, top right of the site header (design/chrome.css lays
   the header out). Rectangles with a thin border; the pressed one is filled with ink. */
.owsctl { grid-column: -2; grid-row: 1; justify-self: end; display: flex; flex-wrap: nowrap; gap: var(--gap-ctl); align-items: center; }
.owslang { position: relative; }
/* drawn --ctl high (36 on phones), touch area --tap (the invisible edge of .ows-hit in design/components.css) */
.owsglobe, .owsbig-btn { font: 600 15px/1 var(--body); color: var(--ink); background: transparent; border: 1px solid var(--field-line); position: relative;
  min-height: var(--ctl); min-width: var(--tap); padding: 0 var(--ctl-pad); cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 6px; margin: 0;
  border-radius: var(--r-ctl); }
.owsglobe::after, .owsbig-btn::after { content: ""; position: absolute; left: 50%; top: 50%; width: max(100%, var(--tap)); height: max(100%, var(--tap)); transform: translate(-50%, -50%); }
.owsglobe-ic { display: block; flex: none; width: 18px !important; height: 18px !important; }  /* a page's own svg { width: 100% } must not reach it (the Factbook) */
.owsglobe[aria-expanded="true"] { background: var(--ink); border-color: var(--ink); color: var(--sheet); }
/* the language menu: a list of the languages, each in its own language, under the globe; the current one checked */
.owslang-menu { position: absolute; right: 0; top: calc(100% + 6px); z-index: 60; list-style: none; margin: 0; padding: 4px; min-width: 11em;
  background: var(--sheet); border: 1px solid var(--ink); border-radius: var(--r-ctl); box-shadow: 0 6px 20px var(--ows-shadow); }
.owslang-menu[hidden] { display: none; }
.owslang-menu:not([hidden]) { animation: ows-rise var(--motion-fast) ease both; }
.owslang-btn { display: flex; align-items: center; width: 100%; min-height: var(--tap); padding: 0 var(--sp-3); margin: 0; border: 0; border-radius: var(--r-sm);
  font: 600 15px/1.2 var(--body); color: var(--ink); background: transparent; cursor: pointer; text-align: start; }
.owslang-btn[lang="ja"] { font-family: var(--ja-sans); }
.owslang-btn[lang="zh"] { font-family: var(--zh-sans); }
.owslang-btn[aria-pressed="true"]::after { content: "\\2713"; margin-left: auto; padding-left: var(--sp-3); }
@media (prefers-reduced-motion: reduce) { .owslang-menu:not([hidden]) { animation: none; } }
.owslang-btn:hover, .owsglobe:hover, .owsbig-btn:hover { background: var(--accent-soft); }
.owsglobe[aria-expanded="true"]:hover { background: var(--ink); }
.owslang-btn[aria-pressed="true"] { background: var(--paper); }
.owsbig-btn[aria-pressed="true"] { background: var(--ink); border-color: var(--ink); color: var(--sheet); }
.owslang-btn:focus-visible, .owsglobe:focus-visible, .owsbig-btn:focus-visible { outline: var(--focus-width) solid var(--focus); outline-offset: var(--focus-offset); position: relative; z-index: 1; }
.a2bar .owsctl span { color: inherit; }
.owsbig-glyph { font-weight: 700; }
.owsbig-btn[aria-pressed="true"] .owsbig-glyph::after { content: "−"; margin-left: 2px; }
.owsbig-btn[aria-pressed="false"] .owsbig-glyph::after { content: "+"; margin-left: 2px; }
@media (max-width: 1023px) {
  .owsbig-lbl { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
}
</style>
"""
# The draft line of a language (design/components.md): its lines and the Draft label's, read from design/components.css
# so that the pages built without that file (the single tools) draw it the same. Only a build that carries a language
# of DRAFT_LANGS needs it.
LANGDRAFT_STYLE = ('<!-- ows-langdraft: design/components.css -->\n<style>\n' + ''.join(
    re.search(pat, COMPONENTS_STYLE, flags=re.S).group(0) for pat in (
        r'\.ows-label \{.*?\}\n', r'\.ows-label-draft \{.*?\}\n',
        r'/\* ---- Draft line of a language.*?/\* ---- end of the draft line of a language ---- \*/\n')) + '</style>\n')
if any(c in DRAFT_LANGS for c in CODES):
    CONTROLS_CSS += LANGDRAFT_STYLE

# The site header (design/components.md, "Site header"): the ring and the group's name lead home, then the four places
# of the site, then the controls. The same on every page; the page it is on is marked with aria-current by site_bar().
NAV_LINKS = (('#glance', 'Beta products', None), ('tools/', 'Tools', 'tools'), ('projects/', 'Projects', 'projects'), ('join/', 'Join us', 'join'))


def site_bar(home, folder=''):
    """The site header for a page that is `home` below the site root; `folder` marks the current place."""
    links = ''.join('<a href="%s%s"%s>%s</a>' % (home, href, ' aria-current="page"' if here is not None and here == folder else '', name)
                    for href, name, here in NAV_LINKS)
    return ('<nav class="a2bar" aria-label="Site"><a class="brandname" href="%s">%s<span>Open Scripture Systems</span></a>'
            '<div class="a2links">%s</div>%s</nav>\n' % (home, brand_mark(home, 30), links, CONTROLS))


# The optional Sign in with YouVersion (frontends/yv/sync.js): one small script on every page. It does nothing until a
# reader opts in with ?signin=1, and on the auth/ page it finishes the sign-in.
SIGNIN_JS = '<script src="{home}yv/sync.js"></script>\n'


def site_foot(home, by, with_ws=True):
    """The site footer (design/components.md, "Site footer"): who signs the page, where else to find the group, three
    short lists of places, then the credit to the open sources and the lines every page carries."""
    def col(title, rows):
        return ('<div><p class="ows-foot-h">%s</p><ul>%s</ul></div>' % (title, ''.join('<li><a href="%s%s">%s</a></li>' % (home, h, n) for h, n in rows)))
    nav = (col('What we make', (('learn/', learn_pack.NAME), ('workspace/' if with_ws else 'workshop/', 'Open Word'), ('tools/', 'Tools'), ('projects/', 'Projects')))
           + col('The group', (('join/', 'Join us'), ('read/', 'Read the whole story'), ('why/', 'Why we build each project')))
           + col('In the open', (('sources/', 'Sources and licences'), ('updates/', 'Updates'), ('design/', 'Design system'))))
    return ('<footer><div class="ows-foot"><div class="ows-foot-who"><p class="a2foot a2by">' + brand_mark(home, 40) + '<span>' + by + '</span></p>'
            '<p class="a2foot">A volunteer group, not a company. Not affiliated with any Bible publisher or Bible software company.</p>'
            + social(home) + '</div><nav class="ows-foot-nav" aria-label="More of the site">' + nav + '</nav>'
            '<div class="ows-foot-legal">' + CREDIT.format(home=home)
            + '<p class="a2foot">We are always open to correction and feedback on everything here.</p>' + NO_DATA_P.strip() + '</div></div></footer>\n'
            + SIGNIN_JS.format(home=home))


# The older home button, still used by the Freedom Bible review page (scripts/build_public_review.py), which has its own header.
HOME_BTN = ('<style>.a2home{{display:inline-flex;align-items:center;gap:6px;padding:4px 12px 4px 8px;border:1px solid currentColor;border-radius:var(--r-ctl);font-weight:600;text-decoration:none}}'
            '.a2home .a2ico{{flex:none}}.brandname{{font-weight:600}}</style><a class="a2home" href="{home}">' + HOUSE + '<span>Home</span></a>')
WS_LINK = '<a class="a2ws" href="{home}workspace/">Open Word</a>'
WS_LINK_CSS = '<style>.a2bar .a2ws { font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }</style>\n'


# One verse on the home page for a visitor to try (design/components.md, "Interlinear"): John 1:1 from the Interlinear
# Reader's own data (frontends/reader/data, made by scripts/export_reader.py): the Greek in its own order, the reading,
# and the English of the Berean Standard Bible under each word. The Japanese under each word is a plain gloss of the
# Greek word written for this page, not the text of any Japanese Bible.
IL_GLOSS_JA = {'G1722': '〜に', 'G0746': '初め', 'G1510': 'あった', 'G3588': '（冠詞）', 'G3056': 'ことば', 'G2532': 'そして', 'G4314': '〜と共に', 'G2316': '神'}
IL_PARSE_JA = {'Preposition': '前置詞', 'Conjunction': '接続詞',
               'Noun - Dative Feminine Singular': '名詞、与格・女性・単数', 'Noun - Nominative Masculine Singular': '名詞、主格・男性・単数',
               'Noun - Accusative Masculine Singular': '名詞、対格・男性・単数',
               'Verb - Imperfect Indicative Active - 3rd Person Singular': '動詞、未完了過去・直説法・能動態・三人称単数',
               'Article - Nominative Masculine Singular': '冠詞、主格・男性・単数', 'Article - Accusative Masculine Singular': '冠詞、対格・男性・単数'}


def home_interlinear():
    with open(os.path.join(F, 'reader', 'data', 'Jhn.1.json'), encoding='utf8') as f:
        d = json.load(f)
    num, english, greek = d['v'][0][0], d['v'][0][1], d['v'][0][2]
    assert num == 1
    rows = []
    for i, w in enumerate(greek):
        en, g, t, pi, strong = english[w] if isinstance(w, int) else [''] + list(w)
        parse = d['p'][pi]
        rows.append('<li><button type="button" class="ows-il-w" aria-pressed="false" style="--i:%d" data-ows-key="%s" data-p="%s" data-pj="%s">'
                    '<span class="g" lang="grc">%s</span><span class="t">%s</span>'
                    '<span class="e ows-en">%s</span><span class="e ows-ja" lang="ja">%s</span></button></li>'
                    % (i, strong, html.escape(parse), IL_PARSE_JA[parse], html.escape(g), html.escape(t),
                       html.escape(en.rstrip('.,')) or '(no word of its own)', IL_GLOSS_JA[strong]))
    return '<ol class="ows-il-words" translate="no">\n      ' + '\n      '.join(rows) + '\n    </ol>'


def links():
    with open(os.path.join(ROOT, 'links.json'), encoding='utf8') as f:
        return json.load(f)


def join_form():
    """The addresses of the two volunteer forms on the Join us page (frontends/join.json): (English, Japanese). Empty until approved."""
    with open(os.path.join(F, 'join.json'), encoding='utf8') as f:
        j = json.load(f)
    return j['form_en'], j['form_ja']


def feedback_config():
    with open(os.path.join(F, 'feedback.json'), encoding='utf8') as f:
        return json.load(f)


# ---------- The volunteer application page (frontends/home/join-apply.html, served at /join/apply/) ----------
# One answer for each question of the store, in the order of the page. frontends/apply.json gives each its entry id in
# the Google Form; the page script (answers()) fills the same names. tests/test_join_apply.py holds the three together.
APPLY_FIELDS = (
    'name', 'email', 'country', 'profile',                                    # 1. You
    'role', 'role_other', 'heard',                                            # 2. Role
    'church', 'faith', 'faith_question',                                      # 3. Faith and church
    'experience', 'work_links', 'portfolio', 'code',                          # 4. Experience
    'languages', 'ja_native', 'ja_years', 'ja_cefr', 'ja_jlpt', 'en_native', 'en_years', 'en_cefr',
    'grc_years', 'grc_level', 'hbo_years', 'hbo_level', 'languages_other',    # 5. Languages
    'link1', 'link2', 'link3', 'link4', 'link5', 'greek_suggestion', 'design_screen', 'design_changes', 'led_link', 'first_step',  # 6. Sample task
    'time', 'start', 'ref1', 'ref2',                                          # 7. Time and references
    'agreements', 'anything_else',                                            # 8. Agreements
    'page_lang',                                                              # the language the page was read in
    # added 2026-12-16, after the first 44, so that no earlier question moves: the path a person comes by (asked first on the page)
    'path', 'student_school', 'student_weeks', 'student_hours', 'student_written', 'between_length', 'between_hours',
)
# The two doors of the Join page (between jobs, student) and the same question on the application page. The minimum
# time of each role and the name of the student door are written here and nowhere else: both pages hold only the marks
# below, and each strings file reads the numbers back with a pattern. To change a minimum, change it in "roles". To
# change the name of the student door, change it here and change the same key in each frontends/i18n/<code>.json.
# A row of "roles": the role as the application page's role question sends it, its name on the doors, the fewest weeks
# and the fewest hours a week, each as (from, to), the two the same when it is one number. None for both: no number,
# the time is agreed by talking it through. These are working numbers (the group's owner, 2026-12-16).
JOIN_TERMS = {
    'student_name': 'Volunteer internship',
    'roles': (
        ('japanese-reviewer', 'Japanese word link reviewer', (4, 4), (2, 2)),
        ('greek-reviewer', 'Greek reviewer', (8, 8), (2, 3)),
        ('designer', 'Designer', (8, 8), (5, 5)),
        ('engineer', 'Engineer', (8, 12), (8, 10)),
        ('project-owner', 'Project owner', None, None),
    ),
}
JOIN_AGREED = 'Agreed by talking it through'  # a role with no number, on the doors
JOIN_MARKS = ('__STUDENT_NAME__', '__ROLE_MINIMUMS__')


def _from_to(pair, unit):
    return '%d %s' % (pair[0], unit) if pair[0] == pair[1] else '%d to %d %s' % (pair[0], pair[1], unit)


def role_minimum(weeks, hours):
    """The minimum of one role as the doors say it: "8 weeks, at 2 to 3 hours a week"."""
    return JOIN_AGREED if weeks is None else '%s, at %s a week' % (_from_to(weeks, 'weeks'), _from_to(hours, 'hours'))


def role_minimums():
    """The five roles and the minimum of each, as short answers (design/components.md, Two doors)."""
    return '<dl class="ows-defs">%s</dl>' % ''.join('<dt>%s</dt><dd>%s</dd>' % (html.escape(name), html.escape(role_minimum(w, h))) for _, name, w, h in JOIN_TERMS['roles'])


def role_minimums_data():
    """The same table for the script of the application page: {role: {"weeks": [from, to], "hours": [from, to]}}, or
    null for a role whose time is agreed by talking it through."""
    return json.dumps({slug: None if w is None else {'weeks': list(w), 'hours': list(h)} for slug, _, w, h in JOIN_TERMS['roles']})


def join_terms(s):
    """A page with the minimums by role and the name of the student door filled in (JOIN_TERMS). On the Join page the
    mark of the minimums is the list of a door; in the script of the application page it is the table as data."""
    for mark in JOIN_MARKS:
        assert mark in s, mark
    s = s.replace('__STUDENT_NAME__', html.escape(JOIN_TERMS['student_name']))
    s = s.replace('var MIN = __ROLE_MINIMUMS__;', 'var MIN = %s;' % role_minimums_data())
    return s.replace('__ROLE_MINIMUMS__', role_minimums())
APPLY_CLOSED = 'Applications are not open yet. Nothing is sent from this page.'


def apply_config():
    """Where the application page sends its answers (frontends/apply.json): a Google Form's formResponse address and the
    entry id of each question. Both empty until the form exists."""
    with open(os.path.join(F, 'apply.json'), encoding='utf8') as f:
        return json.load(f)


def apply_open(cfg):
    """True when the store is connected. A file filled in halfway stops the build: an answer with no entry id would be
    dropped without anyone seeing it, because the browser is told nothing back (no-cors, as for the Feedback button)."""
    fields = cfg.get('fields', {})
    assert sorted(fields) == sorted(APPLY_FIELDS), 'frontends/apply.json: fields must be exactly site_parts.APPLY_FIELDS'
    if not cfg.get('endpoint') and not any(fields.values()):
        return False
    assert re.match(r'^https://docs\.google\.com/forms/d/e/[\w-]+/formResponse$', cfg.get('endpoint', '')), 'frontends/apply.json: endpoint is not a Google Form formResponse address'
    missing = [k for k in APPLY_FIELDS if not re.match(r'^entry\.\d+$', fields[k])]
    assert not missing, 'frontends/apply.json: no entry id for %s' % missing
    assert len(set(fields.values())) == len(fields), 'frontends/apply.json: one entry id is used twice'
    return True


def join_parts():
    """The words the application page shares with the Join page, read from frontends/home/join.html so that there is one
    copy: (the statement of faith with the sentence before and after it, the safety note). The one example the Join
    page gives of a way of life stays on the Join page alone (tests/test_no_church_names.py)."""
    with open(os.path.join(F, 'home', 'join.html'), encoding='utf8') as f:
        join = f.read()
    faith = re.search(r'<h2 id="faith">.*?</h2>\n(.*?)\n\s*<h2 ', join, flags=re.S).group(1)
    faith, n = re.subn(r'[ \t]*<p>One example of [^<]*<a href="[^"]*">[^<]*</a>[^<]*</p>\n', '', faith)
    assert n == 1 and faith.count('<ol>') == 1 and faith.count('<li>') == 6, 'the statement of faith on the Join page changed shape'
    safety = re.search(r'<div class="ows-note"><p><strong>If being known for this.*?</p></div>', join, flags=re.S).group(0)
    return faith.strip(), safety


def apply_samples():
    """The sample tasks of the application page (frontends/apply-samples.json, written by scripts/apply_samples.py from
    the Study Workspace data): five rows of the draft Kougo-yaku alignment and one verse of the Freedom Bible."""
    with open(os.path.join(F, 'apply-samples.json'), encoding='utf8') as f:
        return json.load(f)


def apply_page(s, cfg=None, kougo=True):
    """The application page with its parts filled in. `kougo` False (a build without that text, --ja bungo) leaves the
    Japanese reviewer's sample out, verse and links."""
    cfg = apply_config() if cfg is None else cfg
    is_open = apply_open(cfg)
    faith, safety = join_parts()
    d, e = apply_samples(), html.escape
    credit = '<p class="ows-note-small"><a href="../../sources/">Every source and its licence</a></p>'
    links = ''
    if kougo:
        rows = []
        for i, l in enumerate(d['links'], 1):
            rows.append(
                '<fieldset class="ows-field">\n      <legend>Word link %d</legend>\n'
                '      <blockquote class="ows-verse"><p lang="ja" translate="no">%s<b>%s</b>%s</p><cite><span>%s</span>, <span>Kougo-yaku (1954)</span></cite></blockquote>\n'
                '      <ul class="ows-chips" translate="no"><li><span class="ows-chip"><span class="w" lang="ja">%s</span></span></li>'
                '<li><span class="ows-chip"><span class="w" lang="grc">%s</span><span class="g" lang="en">%s</span><span class="n">%s</span></span></li></ul>\n'
                '      <div class="ows-checks" role="radiogroup" aria-label="Is this link right?">\n'
                % (i, e(l['before']), e(l['ja']), e(l['after']), e(l['ref']), e(l['ja']), e(l['greek']), e(l['gloss']), e(l['strong']))
                + ''.join('        <label class="ows-check"><input type="radio" name="link%d" value="%s" required> %s</label>\n' % (i, v, w)
                          for v, w in (('right', 'Right'), ('wrong', 'Wrong'), ('unsure', 'Not sure')))
                + '      </div>\n      <label for="ap-link%d-why">Why, in one sentence</label>\n'
                  '      <input class="ows-input" id="ap-link%d-why" name="link%d_why" type="text" maxlength="500" required>\n    </fieldset>' % (i, i, i))
        links = ('<div data-roles="japanese-reviewer">\n'
                 '    <p>Here are five links from the draft that ties each Japanese word of the Kougo-yaku New Testament to the Greek word behind it. '
                 'For each one, say whether the Japanese word in bold and the Greek word belong together, and why in one sentence.</p>\n'
                 '    <p>You do not need Greek. The English beside each Greek word is a short gloss of it.</p>\n    '
                 + '\n    '.join(rows) +
                 '\n    <p class="ows-note-small">Japanese text: Kougo-yaku (1954). Greek text: SBLGNT, CC BY 4.0. Glosses and Strong\'s numbers: STEPBible TAGNT, CC BY 4.0.</p>\n    '
                 + credit + '\n  </div>')
    v = d['verse']
    verse = ('<div data-roles="greek-reviewer">\n'
             '    <p>Read this verse of the Freedom Bible beside the Greek. Write one place where the Japanese could follow the Greek more closely, and why. '
             'If you find none, say so and say why.</p>\n'
             '    <blockquote class="ows-verse"><p lang="grc" translate="no">%s</p><cite><span>%s</span>, <span translate="no">SBLGNT</span></cite></blockquote>\n'
             '    <blockquote class="ows-verse"><p lang="ja" translate="no">%s</p><cite><span>%s</span>, <span>Freedom Bible</span></cite></blockquote>\n'
             '    <div class="ows-field"><label for="ap-greek">Your suggestion, and why</label>\n'
             '      <textarea class="ows-input" id="ap-greek" name="greek_suggestion" maxlength="4000" required></textarea></div>\n'
             '    <p class="ows-note-small">Greek text: SBLGNT, CC BY 4.0. Japanese text: the Freedom Bible from eBible.org, public domain, a draft translation.</p>\n    '
             % (e(v['greek']), e(v['ref']), e(v['ja']), e(v['ref'])) + credit + '\n  </div>')
    button = '<p class="ows-row"><button type="submit" class="ows-btn ows-btn-main" id="ap-send"%s>Send my application</button></p>'
    submit = button % '' if is_open else ('<p class="soon" id="ap-closed">%s</p>\n    ' % APPLY_CLOSED + button % ' disabled aria-describedby="ap-closed"')
    conf = {'endpoint': cfg['endpoint'], 'fields': cfg['fields']} if is_open else {'endpoint': '', 'fields': {}}
    s = join_terms(s)
    for mark, part in (('__SAFETY__', safety), ('__FAITH__', faith), ('__SAMPLE_LINKS__', links), ('__SAMPLE_VERSE__', verse), ('__SUBMIT__', submit),
                       ('__APPLY_CONF__', json.dumps(conf, ensure_ascii=False).replace('</', '<\\/'))):
        assert s.count(mark) == 1, mark
        s = s.replace(mark, part)
    if not kougo:  # no sample for the Japanese reviewer in this build: the part is not opened for that role
        task = 'data-roles="japanese-reviewer greek-reviewer designer engineer project-owner"'
        assert s.count(task) == 1
        s = s.replace(task, 'data-roles="greek-reviewer designer engineer project-owner"')
    return s


FEEDBACK = """<!-- ows-feedback -->
<style>
.owsfb-btn { position: fixed; z-index: 50; right: max(12px, env(safe-area-inset-right, 0px)); bottom: calc(12px + env(safe-area-inset-bottom, 0px));
  font: 600 14px system-ui, -apple-system, "Hiragino Sans", "Yu Gothic", sans-serif; color: var(--ows-fab-ink); background: var(--ows-fab-bg); border: 1px solid var(--ows-fab-ink);
  border-radius: var(--r-ctl, 4px); padding: 0 14px; min-height: var(--ctl, 40px); cursor: pointer; box-shadow: 0 2px 10px var(--ows-shadow); }
/* On a working page the button is quiet, sits in the corner and leaves room under the last line, so it covers as
   little text as it can (review of 2026-12-15: it covered verses and entries on the Reader, Lens and Factbook). */
html:not(.ows-tier-landing) .owsfb-btn { right: max(8px, env(safe-area-inset-right, 0px)); bottom: calc(8px + env(safe-area-inset-bottom, 0px));
  min-height: 32px; padding: 0 10px; font-size: 13px; color: var(--ink); background: var(--sheet); border-color: var(--field-line); box-shadow: 0 1px 4px var(--ows-shadow); }
html:not(.ows-tier-landing) body { padding-bottom: 48px; }
.owsfb-btn:focus-visible, .owsfb button:focus-visible, .owsfb textarea:focus-visible, .owsfb input:focus-visible { outline: 3px solid var(--ows-fab-focus); outline-offset: 2px; }
.owsfb { position: fixed; z-index: 51; right: max(12px, env(safe-area-inset-right, 0px)); bottom: calc(12px + env(safe-area-inset-bottom, 0px));
  width: min(380px, calc(100vw - 24px)); max-height: calc(100vh - 24px); overflow: auto; box-sizing: border-box; padding: 16px;
  font: 15px/1.6 system-ui, -apple-system, "Hiragino Sans", "Yu Gothic", sans-serif; color: var(--ows-panel-ink); background: var(--ows-panel-bg); border: 1px solid var(--ows-panel-line);
  border-radius: var(--r-md, 6px); box-shadow: 0 8px 30px var(--ows-shadow-strong); }
.owsfb h2 { font: 650 17px/1.3 system-ui, -apple-system, "Hiragino Sans", sans-serif !important; margin: 0 0 6px; letter-spacing: 0; }
.owsfb p { margin: 0 0 10px; font-size: 14px; color: var(--ows-panel-muted); }
.owsfb label { display: block; font-size: 14px; font-weight: 600; margin: 8px 0 4px; }
.owsfb textarea, .owsfb input { width: 100%; box-sizing: border-box; font: inherit; color: inherit; background: var(--ows-field-bg); border: 1px solid var(--ows-field-line); border-radius: var(--r-ctl, 4px); padding: 8px; }
.owsfb textarea { min-height: 110px; resize: vertical; }
.owsfb .row { display: flex; gap: 8px; justify-content: flex-end; margin-top: 12px; }
.owsfb button { font: 600 15px system-ui, sans-serif; min-height: 44px; padding: 8px 16px; border-radius: var(--r-ctl, 4px); border: 1px solid var(--ows-panel-ink); background: var(--ows-panel-bg); color: var(--ows-panel-ink); cursor: pointer; }
.owsfb button.send { background: var(--ows-panel-ink); color: var(--ows-panel-bg); }
.owsfb .msg { font-weight: 600; color: var(--ows-panel-ink); }
/* dark mode: the --ows-* tokens change with the theme (design/tokens.css) */
</style>
<script>
(function () {
  var CFG = __CONFIG__, root = document.documentElement;
  /* The panel's words, by language: English from site_parts.FEEDBACK_EN, the others from each strings file (ui.feedback) */
  var S = __S__, HTML_LANG = __HTML_LANG__;
  /* The language the reader has: on the site the class the build's early script set (ows-lang-<code>); in the Study
     Workspace its own choice, where anything but English that this panel has no words for reads as Japanese, as before */
  function lang() {
    if (window.WS && WS.state) { var w = WS.state.lang; return w === 'en' ? 'en' : S.btn[w] ? w : 'ja'; }
    var m = /(?:^| )ows-lang-([a-z-]+)/.exec(root.className), h = (root.lang || '').toLowerCase().split('-')[0];
    /* Gospelingo and its review page set only the page's lang attribute (2026-12-14: the panel was English on ?set=ui-fr) */
    return m ? m[1] : root.classList.contains('owsja') ? 'ja' : S.btn[h] ? h : 'en';
  }
  function s(k) { var v = S[k]; return v[lang()] || v.en; }
  var btn = document.createElement('button');
  btn.type = 'button'; btn.className = 'owsfb-btn'; btn.setAttribute('aria-haspopup', 'dialog');
  function label() { btn.textContent = s('btn'); }
  label(); setTimeout(label, 3000);
  document.body.appendChild(btn);
  var box = null;
  function close() { if (box) { box.remove(); box = null; btn.hidden = false; btn.focus(); } }
  function esc(x) { return x.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  btn.addEventListener('click', function () {
    label();
    box = document.createElement('div');
    box.className = 'owsfb'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-labelledby', 'owsfb-t'); box.lang = HTML_LANG[lang()] || lang();
    box.innerHTML = '<h2 id="owsfb-t">' + esc(s('title')) + '</h2><p>' + esc(s('lead')) + '</p>' +
      '<label for="owsfb-m">' + esc(s('msg')) + '</label><textarea id="owsfb-m" maxlength="4000"></textarea>' +
      '<label for="owsfb-c">' + esc(s('contact')) + '</label><input id="owsfb-c" type="email" autocomplete="off" maxlength="200">' +
      '<p style="margin-top:10px">' + esc(s('priv')) + '</p><p class="msg" role="status" aria-live="polite"></p>' +
      '<div class="row"><button type="button" class="x">' + esc(s('close')) + '</button><button type="button" class="send">' + esc(s('send')) + '</button></div>';
    document.body.appendChild(box); btn.hidden = true;
    var m = box.querySelector('#owsfb-m'), c = box.querySelector('#owsfb-c'), out = box.querySelector('.msg');
    m.focus();
    box.querySelector('.x').addEventListener('click', close);
    box.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
    box.querySelector('.send').addEventListener('click', function () {
      var text = m.value.trim();
      if (!text) { out.textContent = s('empty'); m.focus(); return; }
      if (!CFG.endpoint) { out.textContent = s('preview'); return; }
      var body = new URLSearchParams(), f = CFG.fields;
      body.set(f.message, text); body.set(f.page, CFG.page); body.set(f.lang, lang());
      if (c.value.trim()) body.set(f.contact, c.value.trim());
      // no-cors: the browser sends the note and tells the page nothing back, so "Sent" means the request left without a network error
      fetch(CFG.endpoint, { method: 'POST', mode: 'no-cors', body: body, credentials: 'omit', referrerPolicy: 'no-referrer' }).then(function () {
        out.textContent = s('ok'); m.value = ''; c.value = ''; box.querySelector('.send').hidden = true;
      }, function () { out.textContent = s('fail'); });
    });
  });
  /* A page can open this panel with a text already in it (the learning app's suggestions and the verifier's marks).
     Nothing is sent until the reader presses Send here, so they see what goes and where. */
  window.owsFeedback = function (text) {
    if (!box) btn.click();
    var m = document.getElementById('owsfb-m');
    if (m) { m.value = String(text).slice(0, 4000); m.focus(); }
  };
})();
</script>
"""


def feedback(page_name, preview=False):
    """The feedback button for one page. Nothing is emitted while no form is connected, unless this is a preview build."""
    cfg = feedback_config()
    if not cfg['endpoint'] and not preview:
        return ''
    conf = {'endpoint': cfg['endpoint'], 'fields': cfg['fields'], 'page': page_name}
    return (FEEDBACK.replace('__CONFIG__', json.dumps(conf, ensure_ascii=False).replace('</', '<\\/'))
            .replace('__S__', js(ui_table('feedback', FEEDBACK_EN))).replace('__HTML_LANG__', js(HTML_LANG)))


# The interface languages of the Study Workspace: Japanese and English are written in its code, the others are overlay
# files next to it (frontends/workspace/ui-<code>.json, checked by tests/test_workspace_i18n.py). The codes are the
# site's own (?lang=<code>, the stored ows-lang value, html lang=<code>).
WS_OVERLAYS = ['es', 'zh', 'fr']
WS_CODES = '|'.join(['ja', 'en'] + WS_OVERLAYS)
WS_LANG = ("<script>window.WS_SITE = {home: '../', tools: __TOOLS__, house: __HOUSE__};\n"
           "// One language choice for the whole site: ?lang= wins, then the choice made on any page (ows-lang), then Japanese.\n"
           "(function () { try { var m = /[?&]lang=(__CODES__)\\b/.exec(location.search), o = localStorage.getItem('ows-lang'), w = localStorage.getItem('ws.lang');\n"
           "  if (m) { window.WS_LANG_FORCE = m[1]; localStorage.setItem('ows-lang', m[1]); }\n"
           "  else if (o && /^(__CODES__)$/.test(o) && !(o === 'ja' && w === '\"both\"')) window.WS_LANG_FORCE = o;\n"
           "  window.WS_LANG = 'ja'; } catch (e) {} })();</script>\n").replace('__CODES__', WS_CODES)
def early_draft_notice(m):
    """The draft notice of the workspace, shown by the page itself before app.js runs, so the tiles do not jump down
    when app.js shows it a moment later (layout shift). Same rule and text as syncNotices in frontends/workspace/app.js:
    shown on a book the draft covers unless the reader closed this text; app.js then keeps it in step."""
    with open(os.path.join(WS, 'app.js'), encoding='utf8') as f:
        code = f.read()
    got = re.search(r"bannerSite: \{\s*en: '((?:[^'\\]|\\.)*)',\s*ja: '((?:[^'\\]|\\.)*)'", code)
    text = {'en': got.group(1).replace("\\'", "'"), 'ja': got.group(2).replace("\\'", "'")}
    for code in WS_OVERLAYS:  # the same notice in an overlay language, or in English while its overlay lacks it; never in Japanese
        with open(os.path.join(WS, 'ui-%s.json' % code), encoding='utf8') as f:
            text[code] = json.load(f).get('ui', {}).get(text['en']) or text['en']
    grc = m['texts'].get('grc', {})
    books = grc.get('books') or [c for c, b in m['books'].items() if not b.get('ot')]
    return ('<script>(function () { try {\n'
            '  var S = %s, B = %s, g = function (k, d) { try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } };\n'
            '  var l = window.WS_LANG_FORCE || g(\'ws.lang\', window.WS_LANG || \'ja\'), t = l === \'both\' ? (S.ja === S.en ? S.ja : S.ja + \' · \' + S.en) : S[l] != null ? S[l] : S.ja;\n'
            '  var at = g(\'ws.at\', null), h = 0, i;\n'
            '  if (B.indexOf(at && at[0] || \'Jhn\') < 0) return;\n'
            '  for (i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0;\n'
            '  if (g(\'ws.notice.draft\', \'\') === String(h)) return;\n'
            '  document.getElementById(\'draftText\').textContent = t; document.getElementById(\'draftBanner\').hidden = false;\n'
            '} catch (e) {} })();</script>\n' % (json.dumps(text, ensure_ascii=False), json.dumps(books)))


KOUGO_RISK_EN = 'Public domain in Japan: the Japan Bible Society states that the copyright term of the 1955 edition has ended. In the United States it may still be protected until about 2049 (New Testament) and 2050 (Old Testament), under the rule that restored copyright in works from other countries. The Japan Bible Society would hold any such right. A request to remove this text from Japanese Wikisource for that reason has been open since 2023 and is not decided. If the rights holder asks, this site will remove the text. This is not legal advice.'
KOUGO_RISK_JA = '日本では著作権の保護期間が終了しています（日本聖書協会の説明による）。米国では、外国の著作物の著作権を回復させる規定により、新約は2049年ごろ、旧約は2050年ごろまで保護されている可能性があります。その場合、権利を持つのは日本聖書協会です。同じ理由による日本語版ウィキソースの削除依頼は、2023年から結論が出ていません。権利者から求めがあれば、このサイトはこの本文を取り下げます。これは法律上の助言ではありません。'
# The faces of Urdu text for the learning app when a build carries the Urdu unit (learn_pack.SHOW_URDU): Nastaliq, and Naskh
# for its "clearer letters" switch (both SIL Open Font License). Loaded like the Study Workspace loads its Urdu face below:
# print, then all, so the stylesheet does not hold up the first paint, and the browser downloads a font file only when
# Urdu in that face is on screen.
def urdu_fonts(home):
    """The Urdu faces (Noto Nastaliq Urdu and Noto Naskh Arabic, SIL Open Font License), from the site's own copy."""
    return '<link rel="stylesheet" media="print" onload="this.media=\'all\'" href="%sfonts/urdu.css">\n' % home


def copy_fonts(site):
    """The site's web fonts (frontends/fonts, made by scripts/fetch_fonts.py) to site/fonts/."""
    out = os.path.join(site, 'fonts')
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(os.path.join(F, 'fonts'), out)
HELD_VCARD = ['vcard.js', 'cards.json']  # the verse card for learners: not on the public site until approved (--with vcard)
HELD_TEXTS = []  # 電網聖書 approved by Kentaro on 2026-11-18 (card k20-1118-bible-23: 入れる). To hold the Freedom Bible back: ['jpnm']
WITH = [a for i, a in enumerate(__import__('sys').argv) if i and __import__('sys').argv[i - 1] == '--with']
WS_DESCRIBE = ''  # set by variant(): what the workspace holds depends on the build


def variant(draft, ja):
    """The sentences that say what is in the workspace, for this build: which Japanese text, and the draft links or not."""
    global WS_DESCRIBE
    both = ja == 'kougo'
    WS_DESCRIBE = ('A free study workspace for the New Testament: Japanese (%s), Greek with grammar, English, a lexicon and '
                   'word study, side by side in tiles you can drag.' % (('Kougo-yaku, Bungo-yaku' if both else 'Bungo-yaku, 1917') + (', the Denmo Bible draft in modern Japanese' if 'denmo' not in HELD_TEXTS else '') + (', the Freedom Bible draft' if 'jpnm' not in HELD_TEXTS else '')))
    DESCRIBE_JA['workspace'] = ('新約聖書の無料の学習用ワークスペース。%s、文法付きのギリシア語本文、英訳、辞書、語句研究を、動かせるタイルに並べて読めます。'
                                % (('口語訳・文語訳（ふりがな付き）' if both else '文語訳（大正改訳 1917、ふりがな付き）') + ('・電網聖書（現代語の草稿）' if 'denmo' not in HELD_TEXTS else '') + ('・フリーダム・バイブル（草案）' if 'jpnm' not in HELD_TEXTS else '')))
    en = ('The texts side by side in tiles you can drag: Japanese (%s), the Greek with grammar under each word, '
          'English translations, a lexicon and Word Study. New Testament.' % (('Kougo-yaku and Bungo-yaku with furigana' if both else 'the Bungo-yaku of 1917 with furigana') + (', the Denmo Bible, a modern Japanese draft of 13 books' if 'denmo' not in HELD_TEXTS else '') + (', and the Freedom Bible, a public domain draft from eBible.org' if 'jpnm' not in HELD_TEXTS else '')))
    jp = ('本文を並べて読める作業画面です。タイルはドラッグで動かせます。%s、単語ごとに文法の付いたギリシア語、英訳、辞書、語句研究。新約聖書。'
          % (('口語訳と文語訳（ふりがな付き）' if both else '文語訳（大正改訳 1917、ふりがな付き）') + ('、現代語の電網聖書（13書の草稿）' if 'denmo' not in HELD_TEXTS else '') + ('、eBible.org のフリーダム・バイブル（パブリックドメインの草案）' if 'jpnm' not in HELD_TEXTS else '')))
    # The quoted tagline says what kind of tool this is by comparison only (Kentaro, 2026-11-28); the line under the card says so.
    section = ('  <section class="allin" aria-labelledby="allin-h"><div><p class="kicker">All-in-one study</p>'
               '<h2 id="allin-h">Study Workspace</h2><p class="allin-lead">Everything in one screen. To use one thing at a time, see the Tools page.</p><p>%s</p><a class="allin-go" href="./workspace/">Open the Study Workspace</a>'
               '</div>'
               '<div class="allin-pic" aria-hidden="true"><i></i><i></i><i></i></div></section>\n' % en)
    return {'en': en, 'ja': jp, 'section': section}


def build_workspace(site, draft, preview=False, ja='kougo'):
    """Write site/workspace/ from frontends/workspace and its built data.

    Left out of every public build: the commentary texts (their printing is not traced yet, see SOURCES.md).
    The Japanese to Greek alignment is machine work: it goes in only with draft=True, and the page then starts with
    the "draft, unverified" banner and the review counts showing.
    """
    data = os.path.join(WS, 'data')
    with open(os.path.join(data, 'manifest.json'), encoding='utf8') as f:
        m = json.load(f)
    has = bool(m['alignment'].get('present'))
    if draft:
        assert has, 'the workspace data has no draft alignment: run scripts/build_workspace.py --review-sheet --draft-alignment'
        assert ja == 'kougo', 'the draft alignment is made on the Kougo-yaku: it cannot be shown without that text'
    assert ja in m['texts'] and m['texts'][ja]['lang'] == 'ja', ja
    # What a build leaves out is dropped here, by folder: the alignment lives only in align/, ws-align/ and lex.align.json,
    # and each text only in t/<id>/, so the Japanese text can be swapped without rebuilding the data.
    skip_top = ['c'] + ([] if draft else ['align', 'ws-align', 'lex.align.json'])
    skip_text = [] if ja == 'kougo' else ['kougo']
    # Texts that are built but not yet approved for the public site (new public content needs Kentaro's tap).
    # Held texts are left out unless a build names them with --with. None is held now (電網聖書 approved 2026-11-18, card
    # k20-1118-bible-23; the Freedom Bible, jpnm, approved as the first Japanese text 2026-11-25).
    skip_text += [t for t in HELD_TEXTS if t not in WITH]
    out = os.path.join(site, 'workspace')
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, 'vendor'))
    for f in WS_CODE:
        shutil.copy(os.path.join(WS, f), os.path.join(out, f))
    shutil.copytree(os.path.join(WS, 'vendor', 'dockview'), os.path.join(out, 'vendor', 'dockview'))
    shutil.copytree(os.path.join(WS, 'vendor', 'wanakana'), os.path.join(out, 'vendor', 'wanakana'))  # romaji over the reading (MIT)
    # The Kougo-yaku's Old Testament (1955) ships like its New Testament, with the same risk note (card k20-1118-bible-29,
    # decided 2026-11-19 on the same terms Kentaro set for the New Testament). --with kougo-ot-hold leaves it out again,
    # by folder (t/kougo/<OT book>), with the manifest listing only the books shipped: the takedown takes one release.
    ot = [c for c, b in m['books'].items() if b.get('ot')]
    hold_ot = 'kougo-ot-hold' in WITH
    def ignore(d, names):
        if os.path.samefile(d, data):
            return skip_top
        if os.path.samefile(d, os.path.join(data, 't')):
            return skip_text
        if hold_ot and os.path.isdir(os.path.join(data, 't', 'kougo')) and os.path.samefile(d, os.path.join(data, 't', 'kougo')):
            return [n for n in names if n in ot]
        return []
    shutil.copytree(data, os.path.join(out, 'data'), ignore=ignore)
    if hold_ot and 'kougo' in m['texts']:
        m['texts']['kougo']['books'] = [c for c in m['order'] if c not in ot]
    left = {v['source'] for v in m['commentaries'].values()} | (set() if draft else {'kougo-align'})
    m['commentaries'] = {}
    m['sources'] = [s for s in m['sources'] if s['id'] not in left]
    # present, but off until the reader turns it on (site audit 2026-12-09; Kentaro: "make it clear those are drafts")
    m['alignment'] = {'status': 'unverified', 'present': draft, 'default': 'off'}
    # The alignment's source row, as decided (it is written here too, so a build from older workspace data says the same)
    for row in m.get('sources', []):
        if row.get('id') == 'dockview':  # the licence file is LICENCE.md in the repository's new home (the old link answered 404)
            row['license_url'] = 'https://github.com/dockview/dockview/blob/master/LICENCE.md'
        if row.get('id') == 'kougo-align':
            row['name'] = "Kougo-yaku to Greek word links and Strong's concordance"
            row['used'] = 'Off until the reader turns it on. The Japanese rendering of each Greek word'
            row['license'] = ('Made by Open Scripture Systems from STEPBible TAGNT and the 1954 Kougo-yaku; '
                              'not released under a licence and not for reuse.')
    m['ja'] = ja
    for src in m['sources']:
        if src['id'] == 'kougo':  # the open question is stated wherever the text is shown
            src['license'] = KOUGO_RISK_EN + ' ' + KOUGO_RISK_JA
    if not draft:
        m['rings']['draft'] = ''
    for t in skip_text:
        left.add(m['texts'].pop(t)['source'])
    m['sources'] = [s for s in m['sources'] if s['id'] not in left]
    with open(os.path.join(out, 'data', 'manifest.json'), 'w', encoding='utf8') as f:
        json.dump(m, f, ensure_ascii=False, separators=(',', ':'))
    page = open(os.path.join(WS, 'index.html'), encoding='utf8').read()

    def rep(a, b):
        nonlocal page
        assert page.count(a) == 1, a
        page = page.replace(a, b)
    # The verse card (vcard.js, cards.json) is hand-made learner content. It is held back from the public site until a
    # person has checked the cards and Kentaro approves it; --with vcard ships it. Held, the page does not load the script.
    if 'vcard' in WITH:
        for f in HELD_VCARD:
            shutil.copy(os.path.join(WS, f), os.path.join(out, f))
    else:
        rep('<script src="vcard.js"></script>\n', '')
    rep('<title>Study Workspace (local draft)</title>\n<meta name="robots" content="noindex">',
        '<title>%s</title>\n<meta name="description" content="%s">\n<meta property="og:title" content="%s">\n'
        '<meta property="og:description" content="%s">\n<meta property="og:type" content="website">\n<meta property="og:url" content="%sworkspace/">\n'
        '<meta name="twitter:card" content="summary_large_image">\n<script>try{var l=(/[?&]lang=(%s)\\b/.exec(location.search)||[])[1]||localStorage.getItem("ows-lang");'
        'if(/^(en|%s)$/.test(l))document.documentElement.lang=l;else document.documentElement.classList.add("owsja")}catch(e){}</script>\n%s'
        % (TITLE['workspace'][0], WS_DESCRIBE, TITLE['workspace'][0], WS_DESCRIBE, SITE_URL, WS_CODES, '|'.join(WS_OVERLAYS), seo('workspace', 'Study Workspace', WS_DESCRIBE)))
    rep('<meta name="twitter:card" content="summary_large_image">\n', '<meta name="twitter:card" content="summary_large_image">\n' + BRAND_HEAD)
    rep('<span id="brandName">Open Word</span> <span>workspace</span>', '<a href="../" class="wsbrand" style="display:inline-flex;align-items:center;gap:8px">' + brand_mark('../', 26, 'osslogo osslogo-ws') + '<span id="brandName">Open Word</span></a> <span id="brandSub">ワークスペース</span>')
    for code in WS_OVERLAYS:  # the interface in Spanish, Chinese and French: app.js fetches the one the reader chose
        shutil.copy(os.path.join(WS, 'ui-%s.json' % code), os.path.join(out, 'ui-%s.json' % code))
    # A local run loads the design system through two links (frontends/workspace/tokens.css and components.css point at
    # design/); the site carries both inline, like every other page.
    rep('<link rel="stylesheet" href="tokens.css">\n<link rel="stylesheet" href="components.css">\n<link rel="stylesheet" href="app.css">',
        TOKENS_STYLE + COMPONENTS_STYLE + MOTION_STYLE + '<link rel="stylesheet" href="app.css">' +
        # the Urdu text's face (SIL Open Font License); the browser downloads it only when Urdu is on screen. Loaded like the
        # other web fonts (print, then all), so its stylesheet does not hold up the first paint.
        ('\n' + urdu_fonts('../').rstrip('\n') if 'urd' in m['texts'] else ''))
    # The language choice is made before the notices so the draft notice below can be shown in the right language.
    rep('<div role="region" id="notices"', WS_LANG.replace('__TOOLS__', json.dumps(TOOLS, ensure_ascii=False)).replace('__HOUSE__', json.dumps(HOUSE)) + '<div role="region" id="notices"')
    if draft:
        rep('<div class="body">', early_draft_notice(m) + '<div class="body">')
    rep('</body>', feedback('workspace', preview) + updates_banner('../') + '</body>')
    open(os.path.join(out, 'index.html'), 'w', encoding='utf8').write(page)
    blob = page + ''.join(open(os.path.join(out, f), encoding='utf8').read() for f in WS_CODE)
    assert 'claude.ai' not in blob
    for root_, _, files in os.walk(os.path.join(out, 'data')):
        assert os.sep + 'c' + os.sep not in root_ + os.sep, root_
    n = sum(len(fs) for _, _, fs in os.walk(out))
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
    print('workspace    %8d files, %.1f MB, Japanese text %s%s, draft alignment %s, commentaries left out' %
          (n, size / 1e6, ja, '' if ja == 'kougo' else ' (Kougo-yaku left out)', 'IN (labelled)' if draft else 'out'))


def check_permanent(site):
    """Every permanent path must exist in the built site. Returns the missing ones."""
    missing = []
    for p in links()['permanent']:
        path = p.split('?')[0].split('#')[0]
        target = os.path.join(site, path, 'index.html') if (path == '' or path.endswith('/')) else os.path.join(site, path)
        if not os.path.exists(target):
            missing.append(p)
    return missing


# ---------- Search and AI answer engines (no tracking involved) ----------
SITE_URL = 'https://open-scripture-systems.github.io/'
NAME_JA = {f: ja for f, _, ja in TOOLS}
NAME_JA.update({'auth': 'サインイン', 'signin': 'サインインについて', 'join/apply': 'ボランティア応募フォーム', 'projects': 'プロジェクト', 'screen-guide': '聖書ドラマ視聴ガイド', '': 'みことば工房', 'workshop': 'みんなのみことば', 'join': '参加する', 'workspace': 'スタディ・ワークスペース', 'jpnm-review': 'フリーダム・バイブルの訂正案', 'design': 'デザインシステム', 'gospel-japanese': '福音を伝える日本語', 'revival': 'リバイバルの歴史から言えること', 'why': 'それぞれの取り組みの理由', 'read': '全体を読む', 'languages': '地域のことば', 'lessons': 'あなたのことばで福音のレッスンを', 'tract': '新しい友だちに渡すカード', 'tools': 'ツール', 'languages/nagoya': '名古屋弁の下書き', 'languages/mikawa': '西三河弁の下書き',
                'lab': 'ラボ', 'lab/translation-benchmark': '翻訳ベンチマーク', 'lab/translation-system': '翻訳システム'})
TITLE = {  # folder -> (English title, Japanese title); the brand comes last so the tool name is read first
    '': ('Open Scripture Systems | Opening up Scripture, for any language', 'みことば工房 | どの言語の人にも、聖書を開く'),
    'workshop': ('Open Word | A free study space for the Bible in Greek and Hebrew', 'みんなのみことば | 無料の聖書原語スタディ'),
    'join': ('Join us | Open Scripture Systems', '参加する | みことば工房'),
    'design': ('Design system | Open Scripture Systems', 'デザインシステム | みことば工房'),
    'lab': ('Lab (beta) | Open Scripture Systems', 'ラボ（ベータ） | みことば工房'),
    'lab/translation-benchmark': ('Translation Benchmark (beta) | Open Scripture Systems', '翻訳ベンチマーク（ベータ） | みことば工房'),
    'lab/translation-system': ('Translation System (beta) | Open Scripture Systems', '翻訳システム（ベータ） | みことば工房'),
    'gospel-japanese': ('Gospel Japanese (beta) | Open Scripture Systems', '福音を伝える日本語（ベータ） | みことば工房'),
    'learn': (learn_pack.NAME + ': read, speak, help translate (beta) | Open Scripture Systems', learn_pack.NAME_JA + '：読む・話す・翻訳を手伝う（ベータ） | みことば工房'),  # the name is written in one place: learn_pack.NAME
    'learn/check': ('Help check the lessons | Open Scripture Systems', 'レッスンの確認を手伝う | みことば工房'),
    'languages': ('Local languages and dialects | Open Scripture Systems', '地域のことばと方言 | みことば工房'),
    'languages/nagoya': ('Draft in the Nagoya dialect: John 3:14-21 | Open Scripture Systems', '名古屋弁の下書き：ヨハネ 3:14-21 | みことば工房'),
    'languages/mikawa': ('Draft in the West Mikawa dialect: John 3:14-21 | Open Scripture Systems', '西三河弁の下書き：ヨハネ 3:14-21 | みことば工房'),
    'lessons': ('Gospel lessons in your language | Open Scripture Systems', 'あなたのことばで福音のレッスンを | みことば工房'),
    'read': ('Read: the whole story | Open Scripture Systems', '全体を読む | みことば工房'),
    'tract': ('A card for a new friend | Open Scripture Systems', '新しい友だちに渡すカード | みことば工房'),
    'tools': ('Tools | Open Scripture Systems', 'ツール | みことば工房'),
    'projects': ('Projects | Open Scripture Systems', 'プロジェクト | みことば工房'),
    'auth': ('Signing in | Open Scripture Systems', 'サインイン中 | みことば工房'),
    'signin': ('Sign in to keep your progress | Open Scripture Systems', 'サインインして進み具合を保存 | みことば工房'),
    'join/apply': ('Apply to volunteer | Open Scripture Systems', 'ボランティア応募フォーム | みことば工房'),
    'screen-guide': ('Screen Guide: The Chosen and Testament, scene by scene | Open Scripture Systems', '聖書ドラマ視聴ガイド：「チョーズン」と「テスタメント」を場面ごとに | みことば工房'),
    'why': ('Why we build each project | Open Scripture Systems', 'それぞれの取り組みの理由 | みことば工房'),
    'revival': ('What history shows about revival | Open Scripture Systems', 'リバイバルの歴史から言えること | みことば工房'),
    'jpnm-review': ('Freedom Bible Review | Open Scripture Systems', 'フリーダム・バイブルの訂正案 | みことば工房'),
    'workspace': ('Study Workspace | Open Word', 'スタディ・ワークスペース | みんなのみことば'),
}
DESCRIBE_JA = {
    'auth': 'YouVersion での任意のサインインを完了しています。',
    'signin': 'YouVersion での任意のサインインで保存されるもの、保存されないもの、削除の方法。',
    'join/apply': 'みことば工房のボランティア応募フォームです。日本語の確認、ギリシア語の確認、デザイン、エンジニア、取り組みの責任者の役割に応募できます。信仰と教会、読める言語、経験についての質問と、役割ごとの短い課題があります。',
    'learn': learn_pack.NAME_JA + '：聖書と福音の語学レッスン（無料）。イエス・キリストを指し示す語学コース。ほかの国の言葉で聖書を読み、その言葉を話す友だちと福音について話し、公開されている聖書翻訳の確認を手伝えるように学びます。アカウント不要。下書き。',
    'learn/check': '日本語がよく読める方へ。レッスンのフレーズ、聖句の区切り、ことばを一つずつ確かめ、どう聞こえるかを知らせるページです。お名前は不要です。',
    '': 'どの言語の人にも、聖書を開く。みことば工房は、キリストのからだがことばの壁をこえてつながれるように、オープンソースのツールを作る、デジタル言語ミニストリーのグループです。無料でオープンです。日本語から始めました。',
    'gospel-japanese': '日本語をまだ知らない英語話者のための毎日の短いレッスン。日本人の友だちとイエスさまについて初めて話すときのフレーズ、聖句、質問を学びます。無料、アカウント不要。下書き。',
    'languages': '家で話すことばで聖書を。地域のことばや方言のいまの段階、本文の作り方と確かめ方、提案のしかたをまとめました。始まったばかりで、あるのは二つの方言による一か所の最初の下書きです。',
    'languages/nagoya': 'ヨハネによる福音書3章14節から21節の、名古屋弁の最初の下書きです。聖書本文ではありません。',
    'languages/mikawa': 'ヨハネによる福音書3章14節から21節の、西三河弁の最初の下書きです。聖書本文ではありません。',
    'lessons': '英語を話す人のために、あなたのことばで福音を伝える短いレッスンを書く方法。書くもの、聖句の選び方、確かめる人、提案のしかたをまとめました。プログラミングの知識はいりません。',
    'read': 'みことば工房の全体を一ページにまとめました。ビジョンとミッション、一緒に作れるもの、なぜ行うのか、すべての取り組み、新着、だれが決めるのか。ホームは短い案内です。',
    'tools': 'みことば工房のツールを一ページにまとめました。読む・比べる、語を調べる、箇所を調べる、福音を伝える、翻訳を確かめる。無料で、アカウントは要りません。',
    'screen-guide': '「チョーズン」と「テスタメント」を見る人のための、場面ごとのガイドです。聖書に書かれていること、歴史の裏付けがあること、創作されたことを、聖書の箇所と出典とともに示します。どちらの作品の制作者とも関係はありません。',
    'projects': 'みことば工房がじっくり取り組んでいる、進行中のプロジェクトです。翻訳システム、翻訳ベンチマーク、フリーダム・バイブルの確認、地域のことばと方言、日本語ストロング・コンコルダンス。',
    'tract': '新しい友だちに渡す無料のカード。表にはイエスさまの「よい知らせ」と聖句、裏にはモンスター対戦のスマホゲームで使えるタイプ相性表です。日本語と英語、名刺とはがきのサイズ。非売品。',
    'why': 'みことば工房のそれぞれの取り組みの理由、必要とされている公開の根拠、これまでの歩み、役立つ可能性のある人の数、懸念をまとめました。',
    'revival': '韓国、中国、ベトナムで教会が急に成長した歴史から、信徒が聖書を学ぶことについて言えること、言えないこと、日本のために作るものへの生かし方をまとめました。どの主張にも出典へのリンクがあります。',
    'design': 'みことば工房のデザインシステム。色、文字、ヘッダーの切り替えボタン、すべてのページに使う部品をまとめています。',
    'workshop': '聖書をギリシア語・ヘブライ語と並べて読むための、無料のスタディ画面です。公開データだけで作っています。アカウント不要、無料、日本語で使えます。',
    'join': '日本語が読める方、ギリシア語が読める方、デザイナーの方を探しています。自由に使える聖書の翻訳と学びの道具を、信頼でき、使いやすいものにする手伝いです。ボランティアは提案し、各翻訳の編集者が決めます。',
    'lab': 'みことば工房の下書き段階の取り組みは、ホームのほかの取り組みと一緒に、「下書き」と表示して載せています。',
    'lab/translation-benchmark': '準備中：聖書の翻訳と、聖書を題材にした映画・テレビ作品を、読みやすさ、文脈、忠実さ、教理の面から、公開された確かめられる方法で評価し、それぞれの翻訳の得失を見えるようにする提案です。',
    'lab/translation-system': '準備中：歴史をそのまま保ち、もとの文脈を見えるようにしながら、読み手の言葉と文化に向けて聖書を訳す方法の提案です。決めるのは人です。',
    'workspace': '新約聖書の無料の学習用ワークスペース。口語訳・文語訳（ふりがな付き）、文法付きのギリシア語本文、英訳、辞書、語句研究を、動かせるタイルに並べて読めます。',
    'word-study': '新約聖書のギリシア語の語を一つ選び、出てくる箇所、語形、公開されている英訳での訳され方を調べます。',
    'hebrew': '旧約聖書のヘブライ語の語を一つ選び、出てくる箇所、語形、英語での訳され方を調べます。',
    'wheel': 'ギリシア語またはヘブライ語の語一つについて、すべての用例を、翻訳ごとの輪にして見比べます。',
    'companion': '聖書のどの章でも、相互参照と、新約では難しい表現・人名・地名の注を横に置いて読めます。',
    'workbench': '新約聖書の章を単語ごとに見ます。まれな語、くり返される語、ギリシア語本文の版による違いが分かります。',
    'lens': '命令形、分詞、または一つの語に色を付けて、章の形をギリシア語・ヘブライ語で見ます。',
    'finder': '語、人物、場所、文法など、いくつかの条件を同時に満たす新約聖書の節を探します。',
    'reader': '英語の本文を、単語ごとにギリシア語・ヘブライ語を添えて読めます。原語を読めなくても使えます。',
    'compare': '公開されている三つの英訳が同じ節をどう訳しているかを比べ、違いをギリシア語までたどります。',
    'factbook': '新約聖書に出てくる人物・場所・事物と、その名前が出てくるすべての箇所。',
    'updates': 'みんなのみことばに加えたこと、変えたことの記録です。新しい順に並べています。',
    'sources': 'みんなのみことばが使っているすべてのデータと、そのライセンス、加えた変更の一覧です。',
    'jpnm-review': '日本語のフリーダム・バイブル（jpnm）マルコ1章への訂正案を、ビザンチン本文のギリシア語と単語ごとに照らし合わせたページです。日本語を母語とする人が確かめた行だけを載せています。eBible.org の編集者に向けた英語のページです。',
}
NO_DATA = 'No accounts, no ads, no cookies. We count page visits with Cloudflare Web Analytics, which does not track you across sites; pages that show licensed Bibles are not counted.'
NO_DATA_JA = 'アカウントも広告もクッキーもありません。ページの閲覧数は Cloudflare Web Analytics で数えています。サイトをまたいで利用者を追跡することはありません。許諾を受けた聖書を表示するページは数えていません。'
NO_DATA_P = '<p class="a2foot ows-nodata">' + NO_DATA + '</p>\n'
# Who the site is built on, text links only, no logos and no partner wording (private outreach note, 2026-12-10)
CREDIT = ('<p class="a2foot a2credit">Built with open data from <a href="https://www.stepbible.org/">STEP Bible</a>, <a href="https://www.biblica.com/">Biblica</a>, <a href="https://www.openbible.info/">OpenBible.info</a>, <a href="https://ebible.org/">eBible.org</a>, the <a href="https://github.com/openscriptures/HebrewLexicon">Open Scriptures Hebrew Bible Project</a>, <a href="https://github.com/ubsicap/ubs-open-license">United Bible Societies</a> and the <a href="https://berean.bible/">Berean Bible</a>. None of them made or endorse this site. <a href="{home}sources/">Every source and its licence</a>.</p>')


def titles(folder, page_title):
    en, ja = TITLE.get(folder, (page_title + ' | Open Scripture Systems', NAME_JA.get(folder, page_title) + ' | みことば工房'))
    return en, ja


# ---------- A page's name, title and description in each language of the site ----------
# English and Japanese are written above (TITLE, NAME_JA, DESCRIBE_JA; the English descriptions are build_site.DESCRIBE).
# Every later language keeps them in its strings file under "meta" (names, titles, descriptions, by folder), and a page
# the file does not name falls back to English. One lookup for all of them: name_in, title_in, describe_in.
NAME_EN = dict({f: en for f, en, _ in TOOLS}, **{
    '': 'Open Scripture Systems', 'workshop': 'Open Word', 'join': 'Join us', 'workspace': 'Study Workspace', 'jpnm-review': 'Freedom Bible Review',
    'design': 'Design system', 'gospel-japanese': 'Gospel Japanese', 'revival': 'What history shows about revival', 'why': 'Why we build each project',
    'read': 'Read: the whole story', 'languages': 'Local languages and dialects', 'lessons': 'Gospel lessons in your language',
    'tract': 'A card for a new friend', 'tools': 'Tools', 'projects': 'Projects', 'auth': 'Signing in', 'signin': 'Sign in', 'join/apply': 'Apply to volunteer', 'screen-guide': 'Screen Guide', 'languages/nagoya': 'Draft in the Nagoya dialect',
    'languages/mikawa': 'Draft in the West Mikawa dialect', 'lab': 'Lab', 'lab/translation-benchmark': 'Translation Benchmark',
    'lab/translation-system': 'Translation System', 'learn': learn_pack.NAME, 'learn/check': 'Help check the lessons'})


def page_meta(code):
    return strings(code).get('meta', {})


def _named(s):
    return s.replace('{gospelingo}', learn_pack.NAME)  # the app's name is written in one place (learn_pack.NAME)


def site_name(code):
    """The group's name as a page title ends with it."""
    return {'en': 'Open Scripture Systems', 'ja': 'みことば工房'}.get(code) or page_meta(code).get('site') or 'Open Scripture Systems'


def name_in(code, folder, en):
    """The short name of the page in `folder`; `en` is its English name, returned when the language has none."""
    if code == 'en':
        return en
    if code == 'ja':
        return NAME_JA.get(folder, en)
    return _named(page_meta(code).get('names', {}).get(folder) or strings(code).get('text', {}).get(en) or en)


def title_in(code, folder, page_title):
    """The whole <title> of a page: its own title in the language, or its name and the group's, or the English title."""
    if code in ('en', 'ja'):
        return titles(folder, page_title)[code == 'ja']
    t = page_meta(code).get('titles', {}).get(folder)
    if t:
        return _named(t)
    en = NAME_EN.get(folder, page_title)
    name = name_in(code, folder, en)
    return name + ' | ' + site_name(code) if name != en else titles(folder, page_title)[0]


def describe_in(code, folder, describe_en):
    if code == 'en':
        return describe_en
    if code == 'ja':
        return DESCRIBE_JA[folder]
    return _named(page_meta(code).get('descriptions', {}).get(folder) or describe_en)


def no_data(code):
    return {'en': NO_DATA, 'ja': NO_DATA_JA}.get(code) or page_meta(code).get('noData') or NO_DATA


PUBLISHER = {'@type': 'Organization', 'name': 'Open Scripture Systems', 'url': SITE_URL, 'logo': SITE_URL + 'icon-512.png'}

# Which product a page belongs to, for its link preview (Kentaro, 2026-12-10: a shared Gospelingo or Open Word link shows
# that product's own mark and tagline; the group's pages keep the group's card). The cards: scripts/build_og.py.
GOSPELINGO_PAGES = ('learn', 'learn/check', 'gospel-japanese')
OPEN_WORD_PAGES = ('workshop', 'workspace')  # Open Word is the study space; the single tools are the group's multilingual tools (2026-12-14)
OG_ALT = {
    'gospelingo': {'en': 'Gospelingo: Kingdom work in any language', 'ja': 'ゴスペリンゴ：どの言語でも、神の国の働きを'},
    'openword': {'en': 'Open Word: Seminary-level Bible study, open to every language', 'ja': 'みんなのみことば：神学校レベルの聖書研究を、すべての言語に'},
    'oss': {'en': 'Open Scripture Systems ring logo: the word &quot;word&quot; in Greek, Hebrew, Aramaic and Japanese',
            'ja': 'みことば工房：聖書を、すべての言語にひらく'},
}


def product(folder):
    return 'gospelingo' if folder in GOSPELINGO_PAGES else 'openword' if folder in OPEN_WORD_PAGES else 'oss'


def og_alt(p, lang):
    """The words of a product's card in a language: written above for English and Japanese, in the strings file under
    meta.ogAlt for a later language, English where it has none. Escaped for an attribute."""
    return OG_ALT[p].get(lang) or html.escape(page_meta(lang).get('ogAlt', {}).get(p) or '') or OG_ALT[p]['en']


def og_image(folder, lang='en'):
    """(absolute address, alt text) of the link-preview card of the page in `folder`, in `lang`. The group's English card
    stays og-image.png at the site root. A language whose card is not drawn yet (scripts/build_og.py) shows the English one."""
    p = product(folder)
    if lang != 'en' and not os.path.exists(os.path.join(F, 'brand', 'og', '%s-%s.png' % (p, lang))):
        return og_image(folder, 'en')[0], og_alt(p, lang)
    url = SITE_URL + ('og-image.png' if (p, lang) == ('oss', 'en') else 'og/%s-%s.png' % (p, lang))
    return url, og_alt(p, lang)


def og_image_tags(folder, lang='en'):
    url, alt = og_image(folder, lang)
    return ('<meta property="og:image" content="%s">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            '<meta property="og:image:alt" content="%s">\n' % (url, alt))


def seo(folder, page_title, describe_en):
    """Canonical address, the language versions, structured data, and each language's title and description for ?lang=<code>.

    A language's view is the same page with ?lang=<code>, so the canonical address of each view is itself: the static tag
    names the plain address and the script swaps it, the title and the description when the page opens in that language
    (the class ows-lang-<code> the early script set; owsja alone on a page that sets only that).
    """
    url = SITE_URL + (folder + '/' if folder else '')
    en, ja = titles(folder, page_title)
    kind = 'WebSite' if folder == '' else 'WebPage' if folder in ('sources', 'updates', 'workshop', 'join', 'design', 'jpnm-review') or folder.startswith('lab') or folder in ('languages', 'lessons', 'read', 'tract', 'tools', 'projects') or folder.startswith('languages/') else 'WebApplication'
    ld = {'@context': 'https://schema.org', '@type': kind, 'name': page_title if folder else 'Open Scripture Systems',
          'alternateName': (['みことば工房'] if folder == '' else NAME_JA.get(folder, page_title)), 'url': url, 'description': describe_en,
          'inLanguage': [HTML_LANG.get(c, c) for c in CODES], 'isAccessibleForFree': True,
          'publisher': PUBLISHER}
    if kind == 'WebApplication':
        ld.update({'applicationCategory': 'EducationalApplication', 'operatingSystem': 'Any (web browser)',
                   'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
                   'audience': {'@type': 'EducationalAudience', 'educationalRole': 'student, teacher, pastor'},
                   'isPartOf': {'@type': 'WebSite', 'name': 'Open Scripture Systems', 'alternateName': ['みことば工房'], 'url': SITE_URL}})
    ld['disambiguatingDescription'] = DESCRIBE_JA[folder]  # the Japanese description, for readers and engines that do not run scripts
    swap = {c: {'t': title_in(c, folder, page_title), 'd': describe_in(c, folder, describe_en), 'u': url + '?lang=' + c, 's': site_name(c),
                'i': og_image(folder, c)[0]} for c in CODES if c != 'en'}
    more = [c for c in CODES if c not in ('en', 'ja')]
    videos = ''
    if folder == 'workshop' and SHOW_DEMO:  # the two demo videos on the Open Word page (2026-11-20), for engines that read structured data
        vids = [{'@context': 'https://schema.org', '@type': 'VideoObject', 'name': n, 'description': d, 'inLanguage': l, 'duration': dur,
                 'uploadDate': '2026-11-20', 'thumbnailUrl': SITE_URL + 'demo/demo-%s-poster.jpg' % l, 'contentUrl': SITE_URL + 'demo/demo-%s.mp4' % l,
                 'isFamilyFriendly': True, 'publisher': PUBLISHER}
                for l, n, d, dur in (('en', 'Open Word demo (English)', 'About 5 minutes: a walk through the Study Workspace, with John 3 in Japanese beside the Greek and English, and a tap on a word to see where it is used.', 'PT4M52S'),
                                     ('ja', 'みんなのみことば デモ動画（日本語）', '約5分の案内です。ヨハネ3章を口語訳で読み、ギリシア語と英語を並べて、語をタップして用例を調べます。', 'PT5M6S'))]
        videos = ''.join('<script type="application/ld+json">' + json.dumps(v, ensure_ascii=False).replace('</', '<\\/') + '</script>\n' for v in vids)
    return ('<!-- ows-seo -->\n<link rel="canonical" href="%s">\n' % url +
            '<link rel="alternate" hreflang="en" href="%s">\n<link rel="alternate" hreflang="ja" href="%s?lang=ja">\n' % (url, url) +
            ''.join('<link rel="alternate" hreflang="%s" href="%s?lang=%s">\n' % (HTML_LANG.get(c, c), url, c) for c in more) +
            '<link rel="alternate" hreflang="x-default" href="%s">\n' % url +
            '<meta property="og:site_name" content="Open Scripture Systems">\n<meta property="og:locale" content="en_US">\n'
            '<meta property="og:locale:alternate" content="ja_JP">\n' +
            ''.join('<meta property="og:locale:alternate" content="%s">\n' % OG_LOCALE[c] for c in more) +
            og_image_tags(folder) +
            '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>\n' + videos +
            '<script>(function(){var r=document.documentElement,m=/(?:^| )ows-lang-([a-z-]+)/.exec(r.className),J=' +
            json.dumps(swap, ensure_ascii=False).replace('</', '<\\/') +
            ';J=J[m?m[1]:r.classList.contains("owsja")?"ja":""];if(!J)return;function A(){document.title=J.t;var q=function(s){return document.querySelector(s)},c=q(\'link[rel="canonical"]\');if(c)c.href=J.u;'
            '["meta[name=\\"description\\"]","meta[property=\\"og:description\\"]"].forEach(function(s){var m=q(s);if(m)m.content=J.d});'
            'var o=q(\'meta[property="og:title"]\');if(o)o.content=J.t;o=q(\'meta[property="og:url"]\');if(o)o.content=J.u;o=q(\'meta[property="og:site_name"]\');if(o)o.content=J.s;o=q(\'meta[property="og:image"]\');if(o)o.content=J.i;'
            '}A();addEventListener("DOMContentLoaded",A)})();</script>\n<!-- /ows-seo -->\n')


def write_crawl_files(site, describe_en, with_workspace=True, draft=False, ja='kougo'):
    """sitemap.xml, robots.txt and llms.txt. Since the move to open-scripture-systems.github.io (2026-11-19) this site is the
    root of its host, so crawlers do read robots.txt here (before, it was a project path under another owner's host)."""
    open(os.path.join(site, 'robots.txt'), 'w', encoding='utf8').write('User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n' % SITE_URL)
    # /lab/ itself only redirects to the home page, so it is not listed (and says noindex); the learning app is.
    folders = ['', 'languages', 'languages/nagoya', 'languages/mikawa', 'workshop', 'join', 'join/apply', 'read', 'revival', 'why', 'gospel-japanese', 'learn', 'lessons', 'tract', 'tools', 'projects', 'screen-guide', 'lab/translation-benchmark', 'lab/translation-system'] + (['workspace'] if with_workspace else []) + [f for f, _, _ in TOOLS]
    rows = []
    # design/, jpnm-review/ and learn/check/ are public pages too, in the sitemap since 2026-12-15 (tests/test_seo_gate.py);
    # llms.txt below keeps to the tools and pages about the group
    for f in folders + ['design', 'jpnm-review', 'learn/check']:
        u = SITE_URL + (f + '/' if f else '')
        others = [c for c in CODES if c != 'en']
        alts = ''.join('    <xhtml:link rel="alternate" hreflang="%s" href="%s"/>\n' % (h, u + q)
                       for h, q in [('en', '')] + [(HTML_LANG.get(c, c), '?lang=' + c) for c in others] + [('x-default', '')])
        rows.append('  <url>\n    <loc>%s</loc>\n%s  </url>\n' % (u, alts))
        for c in others:
            rows.append('  <url>\n    <loc>%s?lang=%s</loc>\n%s  </url>\n' % (u, c, alts))
    open(os.path.join(site, 'sitemap.xml'), 'w', encoding='utf8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + ''.join(rows) + '</urlset>\n')
    en = {f: e for f, e, _ in TOOLS}
    en['workspace'] = 'Open Word: the Study Workspace'
    en['workshop'], en['join'] = 'About Open Word, with a demo video', 'Join us, for volunteers'
    en['join/apply'] = 'Apply to volunteer: the full application'
    en['languages'] = 'Local languages and dialects: where each one stands, and how to propose one'
    en['languages/nagoya'], en['languages/mikawa'] = 'First draft in the Nagoya dialect', 'First draft in the West Mikawa dialect'
    en['lessons'] = 'Gospel lessons in your language: how to write and propose them'
    en['read'] = 'Read: the whole story on one page (vision, mission, every project, who decides)'
    en['tools'] = 'Tools: the simple multilingual tools on one page, grouped by what you want to do'
    en['projects'] = 'Projects: in-depth work that is still in progress'
    en['screen-guide'] = 'Screen Guide: The Chosen and Testament scene by scene, what is from the Bible and what was invented (not affiliated with the makers)'
    en['tract'] = 'A free card for a new friend: the good news of Jesus on the front, a type matchup chart on the back'
    en['why'] = 'Why we build each project: evidence, progress and what speaks against it'
    en['revival'] = 'What history shows about revival, with sources'
    en['gospel-japanese'] = 'Gospel Japanese (beta): lessons for English speakers to talk about Jesus in Japanese'
    en['learn'] = learn_pack.NAME + ' (beta): a free language course that points to Jesus Christ'
    name_ja = dict(NAME_JA, learn=learn_pack.NAME_JA)
    en['lab'], en['lab/translation-benchmark'], en['lab/translation-system'] = 'Lab (beta, under construction)', 'Translation Benchmark (beta, under construction)', 'Translation System (beta, under construction)'
    lines = ['# Open Scripture Systems (みことば工房): Open Word (みんなのみことば) and ' + learn_pack.NAME, '', 'Open Scripture Systems is a digital software language ministry group building open source tools to equip the body of Christ to connect across language barriers. Open Word is its study space; the other tools are multilingual tools, listed on the Tools page. Volunteers check and suggest; the editors of each translation decide. Formerly Open Word Study (now the name of its word study tool only). Earlier addresses, https://vadneyk.github.io/open-word-study-site/ and https://vadneyk.github.io/open-scripture-systems/ , redirect here. The name comes from 2 Timothy 2:15, a workman who handles the word of truth rightly.', '',
             '> Free Bible study tools for the Greek New Testament and the Hebrew Old Testament, in English and Japanese. Every source and its licence is listed on the sources page. No account, no cost and no ads; page visits are counted with Cloudflare Web Analytics, without cookies. Made for serious study by seminary students, teachers and pastors, including readers in Japan.', '',
             'みんなのみことば（Open Word、旧名 Open Logos、その前は Word of God Workshop と Open Word Study）は、ギリシア語の新約聖書とヘブライ語の旧約聖書を学ぶための無料のスタディ・ワークスペースです。ほかのツールは、みことば工房の多言語ツールとしてツールのページにまとめています。日本語と英語で使えます。使っている資料とライセンスはすべて出典ページに載せています。アカウントも費用も広告もありません。ページの閲覧数はクッキーを使わない Cloudflare Web Analytics で数えています。神学生、教師、牧師など、聖書を原語から丁寧に学びたい人のためのものです。', '',
             'Every page opens in Japanese with ?lang=ja added to its address. Greek, Hebrew and Strong\'s numbers are data and stay as they are.', '',
             '## Tools and projects', '']
    for f in folders[1:]:
        if f in ('sources', 'updates'):
            continue
        lines.append('- [%s](%s%s/): %s 日本語（%s）：%s' % (en[f], SITE_URL, f, describe_en[f], name_ja[f], DESCRIBE_JA[f]))
    # Each later language of the site: the same pages, named and described in that language (its strings file, "meta")
    for c, own, _ in LANGS:
        if c in ('en', 'ja'):
            continue
        lines += ['', '## %s (?lang=%s)' % (own, c), '',
                  'Every page opens in %s with ?lang=%s added to its address, or at %s%s/<page>/.%s' % (
                      own, c, SITE_URL, c, ' A draft: speakers of the language have not yet reviewed it.' if c in DRAFT_LANGS else ''), '']
        for f in folders[1:]:
            if f in ('sources', 'updates'):
                continue
            lines.append('- [%s](%s%s/?lang=%s): %s' % (name_in(c, f, NAME_EN.get(f, en[f])), SITE_URL, f, c, describe_in(c, f, describe_en[f])))
    lines += ['', '## What to know before citing it', '',
              '- Texts and data: SBLGNT and STEPBible TAGNT, TAHOT and TIPNR (CC BY 4.0), Berean Standard Bible, World English Bible, King James Version' + (', 口語訳 (1954)' if ja == 'kougo' and with_workspace else '') + ' and 文語訳 (1917) (public domain), unfoldingWord ULT, UST and Translation Notes (CC BY-SA 4.0), OpenBible.info cross references (CC BY 4.0), Abbott-Smith lexicon (1922).',
              '- No copyrighted translation is used (no ESV, NIV, 新改訳, 新共同訳 or 聖書協会共同訳).']
    if with_workspace and draft:
        lines.append('- In the Study Workspace, the links from Japanese words to Greek words are a draft: please do not cite them as a checked concordance.')
    lines += ['- It is a study aid and a work in progress, not a replacement for a full Bible software library, and it is not affiliated with any Bible software company.', '',
              '## More', '', '- [Sources and licences](%ssources/)' % SITE_URL, '- [Updates, newest first](%supdates/)' % SITE_URL, '- [Sitemap](%ssitemap.xml)' % SITE_URL, '']
    open(os.path.join(site, 'llms.txt'), 'w', encoding='utf8').write('\n'.join(lines))


# ---------- Update log and its banner ----------
def updates():
    with open(os.path.join(F, 'updates.json'), encoding='utf8') as f:
        return json.load(f)


UPDATES_JS = """<!-- ows-updates -->
<style>
.owsup { display: flex; align-items: center; gap: 10px; justify-content: center; flex-wrap: wrap; margin: 0; box-sizing: border-box;
  padding: 6px max(12px, env(safe-area-inset-right, 0px)) 6px max(12px, env(safe-area-inset-left, 0px));
  font: 500 14px/1.4 system-ui, -apple-system, "Hiragino Sans", "Yu Gothic", sans-serif; background: var(--ows-notice-bg); color: var(--ows-notice-ink); border-bottom: 1px solid var(--ows-notice-line); }
.owsup a { color: inherit; font-weight: 700; }
.owsup button { font: inherit; line-height: 1; background: transparent; color: inherit; border: 1px solid currentColor; border-radius: var(--r-ctl, 4px);
  min-width: 32px; min-height: 32px; padding: 0 8px; cursor: pointer; }
.owsup a:focus-visible, .owsup button:focus-visible { outline: 3px solid var(--ows-notice-focus); outline-offset: 2px; }
</style>
<script>
(function () {
  var LATEST = __LATEST__, KEY = 'ows-updates-seen', HOME = document.currentScript.getAttribute('data-home') || './', root = document.documentElement;
  var seen = null;
  try { seen = localStorage.getItem(KEY); } catch (e) {}
  if (/\\/updates\\/?(index\\.html)?$/.test(location.pathname)) { try { localStorage.setItem(KEY, LATEST); } catch (e) {} return; }
  /* A first visit has nothing to be new against: remember the latest entry quietly, so the notice shows only once a
   * newer entry is added after this visit. */
  if (!seen) { try { localStorage.setItem(KEY, LATEST); } catch (e) {} return; }
  if (seen >= LATEST) return;
  /* by language: English from site_parts.UPDATES_EN, the others from each strings file (ui.updates) */
  var S = __S__, HTML_LANG = __HTML_LANG__;
  function lang() {
    if (window.WS && WS.state) { var w = WS.state.lang; return w === 'en' ? 'en' : S.label[w] ? w : 'ja'; }
    var m = /(?:^| )ows-lang-([a-z-]+)/.exec(root.className), h = (root.lang || '').toLowerCase().split('-')[0];
    /* Gospelingo and its review page set only the page's lang attribute (2026-12-14: the panel was English on ?set=ui-fr) */
    return m ? m[1] : root.classList.contains('owsja') ? 'ja' : S.label[h] ? h : 'en';
  }
  function put() {
    var bar = document.createElement('div'), l = lang(), s = function (k) { return S[k][l] || S[k].en; };
    bar.className = 'owsup'; bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', s('label'));
    bar.setAttribute('data-ja', '1'); bar.lang = HTML_LANG[l] || l;
    var a = document.createElement('a'); a.href = HOME + 'updates/' + (l === 'en' ? '' : '?lang=' + l); a.textContent = s('new');
    var x = document.createElement('button'); x.type = 'button'; x.textContent = '\\u00d7'; x.setAttribute('aria-label', s('close'));
    x.addEventListener('click', function () { try { localStorage.setItem(KEY, LATEST); } catch (e) {} bar.remove(); });
    bar.appendChild(a); bar.appendChild(x);
    var spot = document.getElementById('notices');
    if (spot) spot.insertBefore(bar, spot.firstChild); else document.body.insertBefore(bar, document.body.firstChild);
  }
  if (document.body) put(); else document.addEventListener('DOMContentLoaded', put);
})();
</script>
"""


def latest_updates(n=3):
    """The newest entries of the update log for the group home: the date and the first sentence, each linked to the whole log."""
    rows = ''
    for e in updates()[:n]:
        day = e['date']
        for lang, cls, text in (('en', 'ows-en', re.split(r'(?<=\.) ', e['en'])[0]), ('ja', 'ows-ja', e['ja'].split('。')[0] + '。')):
            rows += '    <li class="%s"%s><time datetime="%s">%s</time> %s</li>\n' % (cls, ' lang="ja"' if lang == 'ja' else '', day, day, html.escape(text, quote=False))
    return '  <ul class="news">\n' + rows + '  </ul>\n  <p class="ows-row"><a class="ows-btn" href="./updates/">All updates</a></p>\n'


def updates_banner(home):
    u = updates()
    latest = u[0]['date'] + '#' + str(len(u))  # a new entry, even on the same day, shows the banner again
    return (UPDATES_JS.replace('__LATEST__', json.dumps(latest)).replace('<script>\n(function', '<script data-home="%s">\n(function' % home, 1)
            .replace('__S__', js(ui_table('updates', UPDATES_EN))).replace('__HTML_LANG__', js(HTML_LANG)))


# ---------- Visit counts (Cloudflare Web Analytics; Kentaro, 2026-12-15) ----------
# One beacon tag before </body> on every page a person reads (redirect pages are left out so a visit is counted once).
# The tag is the manual embed from Cloudflare's docs (developers.cloudflare.com/web-analytics/get-started/ and /faq/:
# "add type=module manually"). It posts timing and page counts to cloudflareinsights.com; Cloudflare says it "does not
# track individual end users across our customers' Internet properties". No token, no tag.
def analytics_token():
    with open(os.path.join(ROOT, 'frontends', 'analytics.json'), encoding='utf8') as f:
        return (json.load(f).get('cloudflare_token') or '').strip()


def beacon(token):
    return ('<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" '
            'data-cf-beacon=\'{"token": "%s"}\'></script>' % html.escape(token, quote=True))


# Never on a page that loads the YouVersion script (the reader): the 2026-12-09 YouVersion hand-over limits say no
# analytics on pages that show licensed text (hub lanes/oss-gospelingo.md, 12-09).
YV_SCRIPT = 'yv/yv.js'


def add_beacon(site_dir):
    token = analytics_token()
    if not token:
        return 0
    tag, n = beacon(token), 0
    for d, _, files in os.walk(site_dir):
        for name in files:
            if not name.endswith('.html'):
                continue
            path = os.path.join(d, name)
            with open(path, encoding='utf8') as f:
                page = f.read()
            if 'location.replace(' in page[:3000] and len(page) < 4000 or 'cloudflareinsights' in page or YV_SCRIPT in page \
                    or '<html' not in page[:500].lower():
                continue
            # before </body>, or </html>, or at the end: several pages leave out the optional closing tags
            low = page.lower()
            i = low.rfind('</body>')
            if i < 0:
                i = low.rfind('</html>')
            if i < 0:
                i = len(page.rstrip())
            with open(path, 'w', encoding='utf8') as f:
                f.write(page[:i] + tag + '\n' + page[i:])
            n += 1
    return n
