"""The design system (design/): contrast of the token pairs in both themes, the lint, and the header controls on built pages."""
import json, os, re, subprocess, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import check_design  # noqa: E402

TOKENS = open(os.path.join(ROOT, 'design', 'tokens.css'), encoding='utf8').read()

# (foreground, background, minimum ratio). 4.5 is WCAG AA for text; 3 is AA for focus rings and large text.
PAIRS = [
    ('--ink', '--paper', 4.5), ('--ink', '--sheet', 4.5), ('--ink-2', '--paper', 4.5), ('--ink-2', '--sheet', 4.5),
    ('--accent', '--paper', 4.5), ('--accent', '--sheet', 4.5), ('--on-brand', '--brand', 4.5),
    ('--scripture', '--sheet', 4.5), ('--added', '--sheet', 4.5), ('--conflict', '--sheet', 4.5),
    ('--scripture', '--paper', 4.5), ('--added', '--paper', 4.5), ('--conflict', '--paper', 4.5),
    ('--draft-ink', '--draft-bg', 4.5), ('--feature-ink', '--feature-bg', 4.5), ('--feature-muted', '--feature-bg', 4.5),
    ('--feature-kicker', '--feature-bg', 4.5), ('--feature-cta-ink', '--feature-cta', 4.5),
    ('--ows-fab-ink', '--ows-fab-bg', 4.5), ('--ows-panel-ink', '--ows-panel-bg', 4.5), ('--ows-panel-muted', '--ows-panel-bg', 4.5),
    ('--ows-notice-ink', '--ows-notice-bg', 4.5),
    ('--focus', '--paper', 3), ('--focus', '--sheet', 3), ('--ows-notice-focus', '--ows-notice-bg', 3), ('--ows-fab-focus', '--ows-fab-bg', 3),
    ('--sheet', '--ink', 4.5),  # a pressed header control: sheet-colored text on ink
    # 2026-12-14 redesign: the deep band and the signal band of the home page, and the main button on each
    ('--on-deep', '--deep', 4.5), ('--deep-muted', '--deep', 4.5), ('--on-signal', '--signal', 4.5), ('--signal', '--deep', 4.5),
    ('--deep-rule', '--deep', 3),
    # study marks (the Study Workspace): full-ink text on each tint, the accent on its soft tint, control borders
    ('--ink', '--accent-soft', 4.5), ('--ink-2', '--accent-soft', 4.5), ('--accent', '--accent-soft', 4.5), ('--on-accent', '--accent', 4.5),
    ('--ink', '--mark-verse', 4.5), ('--ink-2', '--mark-verse', 4.5), ('--accent', '--mark-verse', 4.5), ('--ink', '--mark-same', 4.5),
    ('--ink', '--mark-hit', 4.5), ('--ink', '--mark-diff', 4.5), ('--ok', '--sheet', 4.5), ('--ok', '--paper', 4.5),
    ('--draft-ink', '--sheet', 4.5), ('--draft-ink', '--paper', 4.5), ('--field-line', '--sheet', 3), ('--field-line', '--paper', 3),
]


def block(css, start):
    i = css.index(start)
    j = css.index('{', i)
    depth, k = 0, j
    while True:
        if css[k] == '{':
            depth += 1
        elif css[k] == '}':
            depth -= 1
            if depth == 0:
                return css[j + 1:k]
        k += 1


def values(body):
    return dict(re.findall(r'(--[\w-]+):\s*(#[0-9a-fA-F]{6})\b', body))


LIGHT = values(block(TOKENS, ':root {'))
DARK = dict(LIGHT, **values(block(TOKENS, ':root[data-theme="dark"]')))


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class DesignTests(unittest.TestCase):
    def test_token_pairs_meet_wcag_aa_in_both_themes(self):
        for name, theme in (('light', LIGHT), ('dark', DARK)):
            for fg, bg, need in PAIRS:
                r = ratio(theme[fg], theme[bg])
                self.assertGreaterEqual(r, need, '%s: %s on %s is %.2f:1, needs %s:1' % (name, fg, bg, r, need))

    def test_dark_mode_block_matches_the_media_query_block(self):
        media = values(block(TOKENS, '@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {'))
        self.assertEqual(media, values(block(TOKENS, ':root[data-theme="dark"]')))

    def test_type_scale_has_japanese_greek_and_hebrew_faces(self):
        for name in ('--greek', '--hebrew', '--ja-sans', '--ja-serif', '--body', '--font-ui', '--fs-sm', '--fs-display', '--focus-width', '--tap'):
            self.assertIn(name + ':', TOKENS)

    def test_lint_finds_a_color_outside_the_tokens(self):
        self.assertEqual(check_design.literal_colors('a { color: #ABC; background: rgba(0, 0, 0, .25) } <a href="#top">'),
                         ['#aabbcc', 'rgba(0,0,0,0.25)'])
        allowed = check_design.token_colors()
        self.assertIn('#1c1917', allowed)
        self.assertNotIn('#123456', allowed)

    def test_lint_passes_on_the_repository(self):
        self.assertEqual(check_design.check_colors(), [])

    def test_the_workspace_has_no_palette_of_its_own(self):
        with open(os.path.join(ROOT, 'frontends', 'workspace', 'app.css'), encoding='utf8') as f:
            css = f.read()
        self.assertEqual(check_design.literal_colors(css), [])          # every color is a token
        for own in ('--ink:', '--accent:', '--s1:', '--paper:', '--sheet:'):
            self.assertNotIn(own, css)                                   # and no token is given another value
        with open(os.path.join(ROOT, 'design', 'color-baseline.json'), encoding='utf8') as f:
            self.assertNotIn('frontends/workspace/app.css', f.read())
        with open(os.path.join(ROOT, 'frontends', 'workspace', 'index.html'), encoding='utf8') as f:
            page = f.read()
        self.assertLess(page.index('href="tokens.css"'), page.index('href="app.css"'))

    def test_select_and_menu_components_are_in_the_system(self):
        with open(os.path.join(ROOT, 'design', 'components.css'), encoding='utf8') as f:
            css = f.read()
        with open(os.path.join(ROOT, 'design', 'gallery.html'), encoding='utf8') as f:
            gallery = f.read()
        with open(os.path.join(ROOT, 'design', 'components.md'), encoding='utf8') as f:
            doc = f.read()
        for cls in ('ows-select', 'ows-more'):
            self.assertIn('.' + cls, css)
            self.assertIn('class="' + cls, gallery)
            self.assertIn(cls, doc)

    def test_shared_controls_have_both_languages_and_larger_text(self):
        import site_parts
        c = site_parts.CONTROLS
        for part in ('data-ows-controls', 'data-lang="en"', 'data-lang="ja"', 'data-ows-control="big"', 'aria-pressed'):
            self.assertIn(part, c)
        self.assertNotIn('\u2014', site_parts.CONTROLS_CSS + c + TOKENS)

    def test_the_globe_menu_lists_every_language_and_each_has_its_strings(self):
        """The top right is the globe language menu plus larger text (design/README.md). Each language of site_parts.LANGS
        is a button in the menu, named in its own language, and every language but English has its strings file."""
        import site_parts
        c = site_parts.CONTROLS
        self.assertIn('class="owsglobe" aria-expanded="false" aria-controls="owslang-menu"', c)
        self.assertIn('<ul class="owslang-menu" id="owslang-menu" hidden>', c)
        self.assertIn('translate="no"', c)  # the Japanese layer leaves the language names as they are
        self.assertIn('aria-label="EN (English), Language / 言語"><svg', c)  # the name starts with what the button shows (WCAG 2.5.3)
        self.assertNotIn('owsseg', c + site_parts.CONTROLS_CSS)  # the old EN / JA pill is gone
        self.assertGreaterEqual(len(site_parts.LANGS), 2)
        for code, name, short in site_parts.LANGS:
            self.assertIn('data-lang="%s" lang="%s" aria-pressed="%s">%s</button>' % (code, code, str(code == 'en').lower(), name), c)
            if code != 'en':
                with open(os.path.join(ROOT, 'frontends', 'i18n', code + '.json'), encoding='utf8') as f:
                    self.assertGreater(len(json.load(f)['text']), 500, code)
        self.assertIn('prefers-reduced-motion', site_parts.CONTROLS_CSS)


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, 'site', 'index.html')), 'site/ not built; run scripts/build_site.py')
class BuiltDesignTests(unittest.TestCase):
    def test_every_built_page_has_the_header_controls(self):
        self.assertEqual(check_design.check_header(True), [])

    def test_gallery_is_built_with_the_real_header(self):
        with open(os.path.join(ROOT, 'site', 'design', 'index.html'), encoding='utf8') as f:
            s = f.read()
        self.assertEqual(s.count('data-ows-controls'), 2)  # the header's and the copy in the description
        self.assertIn('<!-- ows-components', s)
        self.assertNotIn('__CONTROLS__', s)


class TableBoxTests(unittest.TestCase):
    def test_every_scrolling_table_box_can_be_reached_by_keyboard_and_is_named(self):
        """A table box scrolls sideways on a phone (or in larger text); without focus a keyboard user cannot scroll it
        (axe scrollable-region-focusable, WCAG 2.1.1). design/components.md, Tables."""
        import glob
        files = glob.glob(os.path.join(ROOT, 'frontends', 'home', '*.html')) + [os.path.join(ROOT, 'design', 'gallery.html')]
        seen = 0
        for f in files:
            s = open(f, encoding='utf8').read()
            ids = set(re.findall(r'\bid="([^"]+)"', s))
            for tag in re.findall(r'<div class="ows-table-wrap"[^>]*>', s):
                seen += 1
                self.assertIn('role="region"', tag, f)
                self.assertIn('tabindex="0"', tag, f)
                m = re.search(r'aria-labelledby="([^"]+)"', tag)
                self.assertTrue(m and m.group(1) in ids, (f, tag))
        self.assertGreaterEqual(seen, 6)
        css = open(os.path.join(ROOT, 'design', 'components.css'), encoding='utf8').read()
        self.assertIn('.ows-table-wrap:focus-visible', css)


class WorkspaceControlTests(unittest.TestCase):
    def test_the_larger_text_button_has_a_name_before_the_script_runs(self):
        """app.js writes the button's label in the reader's language. Until it has run (a slow phone, a busy machine)
        the button was empty: no name for a screen reader (axe button-name, seen on staging 2026-12-09). The page is
        Japanese by default, so the static label is the Japanese one from app.js."""
        html = open(os.path.join(ROOT, 'frontends', 'workspace', 'index.html'), encoding='utf8').read()
        js = open(os.path.join(ROOT, 'frontends', 'workspace', 'app.js'), encoding='utf8').read()
        m = re.search(r'<button id="bigText"[^>]*>.*?<span class="lbl">([^<]*)</span>', html)
        self.assertTrue(m and m.group(1).strip(), 'the larger text button has no static label')
        ja = re.search(r"big: \{ en: '[^']*', ja: '([^']*)' \}", js).group(1)
        self.assertEqual(m.group(1), ja)


if __name__ == '__main__':
    unittest.main()
