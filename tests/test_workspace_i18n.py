"""Study Workspace in Spanish, Chinese and French: the overlay files and how the page uses them.

Japanese and English are written in the workspace code as { en, ja } entries. The other interface languages are overlay
files (frontends/workspace/ui-<code>.json) that map each English string to its translation. These tests keep an overlay
complete (scripts/workspace_strings.py lists the strings), keep its placeholders, keep Japanese out of it, and keep the
one status word (Draft) the only one. The browser test needs the built data and Playwright, like tests/test_workspace.py.
"""
import functools
import http.server
import json
import re
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WS = ROOT / "frontends" / "workspace"
DATA = WS / "data"
sys.path.insert(0, str(ROOT / "scripts"))
import workspace_strings  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

CODES = workspace_strings.CODES
KANA = re.compile(r"[぀-ヿ]")  # hiragana and katakana: never part of a Spanish, Chinese or French line of its own
# Strings that quote Japanese on purpose (what to type, a Japanese name the page shows): the kana must be the same as in the English.
QUOTES_JAPANESE = re.compile(r"[぀-ヿ一-鿿]+")
# Status wording: the design system allows one word, Draft (design/README.md, principle 2). None of these in any language.
FORBIDDEN = re.compile(
    r"machine|\bAI\b|\bIA\b|unverified|not checked|artificial|automátic|automatique|sin verificar|no verificad|non vérifié|pas vérifié"
    r"|机器|人工智能|未经验证|未验证|未核实|未经核实", re.I)
DRAFT = {"es": "Borrador", "zh": "草稿", "fr": "Brouillon"}


def overlay(code):
    return json.loads((WS / ("ui-%s.json" % code)).read_text(encoding="utf-8"))


class Overlays(unittest.TestCase):
    def test_every_string_of_the_code_is_extracted(self):
        """The list holds the strings of every module, and the ones the overlays are for."""
        got = dict(workspace_strings.extract())
        self.assertGreater(len(got), 480)
        for s, f in (("Previous chapter", "app.js"), ("Grammar terms", "grammar.js"), ("Reading plan", "readplan.js"),
                     ("Draft", "app.js"), ("Report a wrong line", "app.js")):
            self.assertIn(f, got[s], s)
        self.assertNotIn("logos", got)  # an example inside a comment is not a string of the page
        self.assertNotIn("", got)

    def test_every_script_of_the_page_is_in_the_builds(self):
        """The public site and the preview copy the workspace's files by name: a script the page loads must be on both lists."""
        import pack_preview
        import site_parts
        page = (WS / "index.html").read_text(encoding="utf-8")
        for f in re.findall(r'<script src="([^"/]+)"', page):
            self.assertIn(f, site_parts.WS_CODE + site_parts.HELD_VCARD, f)
            self.assertIn(f, pack_preview.CODE, f)

    def test_each_overlay_covers_every_string(self):
        for code in CODES:
            missing, empty, stale, broken = workspace_strings.check(code)
            self.assertEqual(missing, [], "%s lacks strings: add them to frontends/workspace/ui-%s.json" % (code, code))
            self.assertEqual(empty, [], code)
            self.assertEqual(stale, [], "%s holds strings the code no longer has" % code)
            self.assertEqual(broken, [], "%s changed a placeholder ({p}, a tag)" % code)

    def test_line_breaks_and_joining_spaces_are_kept(self):
        for code in CODES:
            for en, tr in overlay(code)["ui"].items():
                self.assertEqual(en.count("\n"), tr.count("\n"), (code, en))
                if code != "zh":  # Chinese joins without a space
                    self.assertEqual(en.endswith(" "), tr.endswith(" "), (code, en))

    def test_no_overlay_line_is_japanese(self):
        """Spanish, Chinese and French never show Japanese interface text: an overlay has kana only where the English
        string itself quotes Japanese (what a reader can type, the name of a Japanese text), and then the same kana."""
        for code in CODES:
            o = overlay(code)
            for part in ("ui", "data"):
                for en, tr in o[part].items():
                    if not KANA.search(tr):
                        continue
                    quoted = set(QUOTES_JAPANESE.findall(en))
                    for run in QUOTES_JAPANESE.findall(tr):
                        if KANA.search(run):
                            self.assertIn(run, quoted, (code, en, tr))
            for name in list(o["grammar"].values()) + [n for pair in o["books"].values() for n in pair]:
                self.assertIsNone(KANA.search(name), (code, name))

    def test_the_only_status_word_is_draft(self):
        for code in CODES:
            o = overlay(code)
            self.assertEqual(o["ui"]["Draft"], DRAFT[code])
            for part in ("ui", "data"):
                for en, tr in o[part].items():
                    self.assertIsNone(FORBIDDEN.search(tr), (code, tr))
                    self.assertNotIn(chr(0x2014), tr)  # no long dash in any language
                    self.assertNotIn(chr(0x2013), tr)

    def test_grammar_terms_and_book_names(self):
        code_js = (WS / "app.js").read_text(encoding="utf-8")
        gram = re.search(r"var GRAM = \{(.*?)\};", code_js, re.S).group(1)
        terms = set(re.findall(r"(?:'([a-z ]+)'|\b([a-z]+)): '", gram))
        terms = {a or b for a, b in terms}
        self.assertGreater(len(terms), 40)
        for code in CODES:
            o = overlay(code)
            self.assertEqual(set(o["grammar"]), terms, code)
            self.assertEqual(len(o["books"]), 66, code)
            for book, pair in o["books"].items():
                self.assertEqual(len(pair), 2, (code, book))
                self.assertTrue(all(pair), (code, book))
            names = [p[0] for p in o["books"].values()]
            self.assertEqual(len(set(names)), 66, code)
        self.assertEqual(overlay("es")["books"]["Jhn"], ["Juan", "Jn"])
        self.assertEqual(overlay("zh")["books"]["Jhn"], ["约翰福音", "约"])
        self.assertEqual(overlay("fr")["books"]["Jhn"], ["Jean", "Jn"])

    def test_the_page_offers_each_language_and_the_site_lets_it_in(self):
        html = (WS / "index.html").read_text(encoding="utf-8")
        for code, name in (("ja", "日本語"), ("en", "English"), ("es", "Español"), ("zh", "中文"), ("fr", "Français")):
            self.assertRegex(html, r'<button type="button" class="owslang-btn" data-lang="%s" lang="\w+" aria-pressed="\w+">%s</button>' % (code, name))
        self.assertIn('data-ows-control="lang"', html)
        import site_parts
        self.assertEqual(site_parts.WS_OVERLAYS, CODES)
        self.assertIn("lang=(ja|en|es|zh|fr)", site_parts.WS_LANG)
        self.assertNotIn("lang=(ja|en)\\b", site_parts.WS_LANG)

    def test_spanish_and_chinese_say_what_the_rest_of_the_site_says(self):
        """A tool has one name on the site and in the workspace menu, and both speak to the reader the same way: the
        Spanish of the site says tú, the Chinese says 你."""
        import site_parts
        site = {c: json.loads((ROOT / "frontends" / "i18n" / ("%s.json" % c)).read_text(encoding="utf-8"))["text"] for c in ("es", "zh")}
        learn = {c: json.loads((ROOT / "frontends" / "learn" / ("ui-%s.json" % c)).read_text(encoding="utf-8")) for c in ("es", "zh")}
        formal = {"es": re.compile(r"\b[Uu]sted\b|(?:^|[.:;(] ?)(?:Haga|Elija|Escriba|Escoja|Empiece|Lea|Vea|Toque|Compruebe|Compare|Póngale) "), "zh": re.compile("您")}
        for code in ("es", "zh"):
            o = overlay(code)
            for _, en, _ja in site_parts.TOOLS:
                self.assertEqual(o["data"].get(en) or o["ui"].get(en), site[code][en], (code, en))
            lines = list(o["ui"].values()) + list(o["data"].values()) + list(site[code].values())
            lines += [v[1] for v in learn[code]["ui"].values()] + list(learn[code]["data"].values())
            for tr in lines:
                self.assertIsNone(formal[code].search(tr), (code, tr))

    @unittest.skipUnless((DATA / "manifest.json").exists(), "run scripts/build_workspace.py first")
    def test_names_that_come_with_the_data(self):
        """Text names, the notes of a text and the site's tools are translated too ("data"); book codes match the build."""
        m = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        import site_parts
        want = [t["en"] for t in m["texts"].values()] + [t["note"]["en"] for t in m["texts"].values() if t.get("note")]
        want += [tool[1] for tool in site_parts.TOOLS]
        for code in CODES:
            o = overlay(code)
            for en in want:
                self.assertTrue(o["data"].get(en) or o["ui"].get(en), (code, en))
            self.assertEqual(sorted(o["books"]), sorted(m["books"]), code)


@unittest.skipUnless((DATA / "manifest.json").exists(), "run scripts/build_workspace.py first")
@unittest.skipUnless(sync_playwright, "needs Python Playwright")
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass

        class Server(http.server.ThreadingHTTPServer):
            request_queue_size = 128  # the page fetches many data files at once (see tests/test_workspace.py)

        cls.httpd = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(WS)))
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/index.html" % cls.httpd.server_address[1]
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch(args=["--mute-audio"])
        except Exception:  # no Chromium for this Playwright version: use any cached headless shell (as tests/test_workspace.py does)
            shells = sorted((Path.home() / "Library" / "Caches" / "ms-playwright").glob("chromium_headless_shell-*/*/chrome-headless-shell"))
            if not shells:
                cls.pw.stop()
                cls.httpd.shutdown()
                raise unittest.SkipTest("no Chromium found; run: playwright install chromium")
            cls.browser = cls.pw.chromium.launch(executable_path=str(shells[-1]), args=["--mute-audio"])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.httpd.shutdown()

    def open(self, query="", width=1280, first_visit=False):
        page = self.browser.new_page(viewport={"width": width, "height": 900})
        # the "Japanese and English" layout: it has the Greek interlinear and Word Study open (a new reader's layout has neither)
        if not first_visit:
            page.add_init_script("try { if (!localStorage.getItem('ws.layoutName')) localStorage.setItem('ws.layoutName', '\"nichiei\"'); } catch (e) {}")
            page.add_init_script("try { if (!localStorage.getItem('ws.at')) localStorage.setItem('ws.at', '[\"Jhn\",1,1]'); } catch (e) {}")   # the reader's own place; a first visit opens at John 3:16
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(self.url + query)
        page.wait_for_selector(".dv-tab")
        return page

    def chrome_text(self, page):
        """The interface text on screen, without the Bible texts, the Japanese word helps and the language menu."""
        return page.evaluate("""() => {
          const skip = '[lang="ja"], [lang="grc"], [lang="he"], [lang="hbo"], [lang="ur"], .t-ja, .t-en, .t-gr, .t-ur, ruby, #langMenu';
          const out = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let n;
          while ((n = walk.nextNode())) {
            const el = n.parentElement;
            if (!el || el.closest(skip) || el.closest('script, style') || !n.nodeValue.trim()) continue;
            out.push(n.nodeValue.trim());
          }
          document.querySelectorAll('[aria-label], [title], [placeholder]').forEach(el => {
            if (el.closest('#langMenu, .dv-tab, [lang="ja"]')) return;
            ['aria-label', 'title', 'placeholder'].forEach(a => { if (el.getAttribute(a)) out.push(el.getAttribute(a)); });
          });
          return out;
        }""")

    def test_each_overlay_language_from_the_address(self):
        """?lang=<code> opens the page in that language: html lang, the menu, the labels, the book name, the Draft row.
        No Japanese interface text is on screen, and a book name typed in that language reaches the place."""
        want = {"es": ("Capítulo anterior", "Juan 1:1", "Borrador", "Juan 3:16", "ES"),
                "zh": ("上一章", "约翰福音 1:1", "草稿", "约翰福音 3:16", "中文"),
                "fr": ("Chapitre précédent", "Jean 1:1", "Brouillon", "Jean 3:16", "FR")}
        for code, (prev, at, draft, typed, short) in want.items():
            page = self.open("?lang=" + code)
            self.assertEqual(page.evaluate("document.documentElement.lang"), code)
            self.assertEqual(page.evaluate("workspace.state.lang"), code)
            self.assertEqual(page.get_attribute('#langSeg [data-lang="%s"]' % code, "aria-pressed"), "true")
            self.assertEqual(page.get_attribute('#langSeg [data-lang="ja"]', "aria-pressed"), "false")
            self.assertEqual(page.inner_text("#langBtn .owsglobe-cur"), short)
            self.assertTrue(page.get_attribute("#langBtn", "aria-label").startswith(short), code)   # its name holds the letters it shows
            self.assertEqual(page.get_attribute("#prevCh", "aria-label"), prev)
            self.assertEqual(page.inner_text("#chLabel"), at)
            self.assertEqual(page.inner_text("#brandName"), "Open Word")
            self.assertTrue(page.is_visible("#uiDraft"))
            self.assertEqual(page.inner_text("#uiDraftLabel"), draft)
            page.fill("#cmdBox", typed)
            page.press("#cmdBox", "Enter")
            page.wait_for_function("() => workspace.state.ch === 3 && workspace.state.v === 16")
            self.assertEqual(page.evaluate("workspace.state.book"), "Jhn")
            page.wait_for_selector('.il .iw[data-v="16"]')
            page.click('.il .iw[data-v="16"] >> nth=1')      # a Greek word of the interlinear: Word Study opens on it
            page.wait_for_selector(".ws h2")
            for panel in ("guide", "grammar", "notes", "gsearch"):   # more of the interface on screen
                page.evaluate("id => workspace.ensurePanel(id).api.setActive()", panel)
            page.wait_for_timeout(300)
            japanese = [s for s in self.chrome_text(page) if KANA.search(s)]
            self.assertEqual(japanese, [], code)
            self.assertEqual(self.errors, [], code)
            page.close()

    def test_a_chinese_or_spanish_word_opens_the_greek_or_hebrew_behind_it(self):
        """The interface language's own Bible is in front; with the word links on, a tapped word opens the card of the word
        it renders, on a wide screen and on a phone. Only that language's links are fetched, and nothing before the switch."""
        for code, tid, love, god, strong in (("zh", "ccb", "爱", "上帝", "G0025"), ("es", "pdt", "amó", "ʼElohim", "G0025")):
            for width in (1280, 375):
                page = self.open("?lang=" + code, width)
                asked = []
                page.on("request", lambda r: asked.append(r.url))
                text = '[data-text="%s"]' % tid
                page.evaluate("id => { const p = WS.ensurePanel(id); p.api.setActive(); WS.go('Jhn', 3, 16); }", tid)
                page.wait_for_selector(text + '[data-verse="16"]', state="visible")
                self.assertFalse([u for u in asked if "/links/" in u or "/align/" in u])
                self.assertEqual(page.locator(text + " .jl").count(), 0)
                page.evaluate("WS.setAlign(true)")
                word = page.locator(text + '[data-verse="16"] .jl[data-s="%s"]' % strong).first
                word.wait_for(state="visible")
                self.assertEqual(word.inner_text(), love)
                word.click()
                page.wait_for_selector(".wmenu")
                card = page.inner_text(".wmenu")
                self.assertIn("G0025", card)
                self.assertIn(love, card)
                self.assertEqual(page.locator(".wmenu.wm-sheet").count(), 1 if width == 375 else 0)
                self.assertFalse(re.search(FORBIDDEN, card))
                page.keyboard.press("Escape")
                page.evaluate("WS.go('Gen', 1, 1)")
                word = page.locator(text + '[data-verse="1"] .jl[data-to="hbo"]', has_text=god).first
                word.wait_for(state="visible")
                word.click()
                page.wait_for_selector('.wmenu b[lang="hbo"]')
                self.assertIn("H0430G", page.inner_text(".wmenu"))
                links = {u.split("/data/")[1].split("/")[0] + "/" + u.split("/data/")[1].split("/")[1] for u in asked if "/links/" in u or "/align/" in u or "/ws-align/" in u}
                self.assertEqual(links - {"links/bsb"}, {"links/" + tid})   # the BSB tile of this layout has links of its own
                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                self.assertEqual(self.errors, [], (code, width))
                page.close()

    def test_the_english_links_are_on_from_the_start_and_no_others(self):
        """The links of the English Bible are its publisher's own, so an English page starts with them; a Japanese or Spanish text
        opened beside it shows none until the switch. Switched off, they stay off on the next visit; another language starts without."""
        for width in (375, 1280):
            page = self.open("?ref=Jhn.3.16&lang=en", width, first_visit=True)
            page.wait_for_selector('[data-text="bsb"][data-verse="16"] .jl', state="visible")
            self.assertTrue(page.evaluate("document.querySelector('#alignFlag').checked"))
            page.click('[data-text="bsb"][data-verse="16"] .jl[data-s="G2889"]')
            page.wait_for_selector(".wmenu")
            page.keyboard.press("Escape")
            self.assertNotIn("links=1", page.url)
            page.evaluate("WS.ensurePanel('kougo').api.setActive()")
            page.wait_for_selector('[data-text="kougo"][data-verse="16"]', state="visible")
            self.assertEqual(page.locator('[data-text="kougo"] .jl').count(), 0)
            self.globe(page, "es")
            page.wait_for_function("!document.querySelector('[data-text] .jl')")
            self.assertFalse(page.evaluate("document.querySelector('#alignFlag').checked"))
            self.globe(page, "en")
            page.evaluate("WS.ensurePanel('bsb').api.setActive()")
            page.wait_for_selector('[data-text="bsb"] .jl')
            page.evaluate("WS.setAlign(false)")
            page.reload()
            page.wait_for_selector('.vs[data-text="bsb"]', state="attached")
            page.wait_for_timeout(500)
            self.assertEqual(page.locator("[data-text] .jl").count(), 0)
            self.assertEqual(self.errors, [], width)
            page.close()

    def test_a_tap_with_the_links_off_says_what_is_there(self):
        """A new reader taps a word and nothing seems to happen (2026-12-25, John 3:16 in Spanish at 375px): one button under
        the verse shows the word links, and then the word opens its card. The links stay off until it is pressed."""
        for code, tid in (("es", "pdt"), ("fr", "fra"), ("zh", "ccb")):
            for width in (375, 1280):
                page = self.open("?ref=Jhn.3.16&lang=" + code, width, first_visit=True)
                verse = page.locator('[data-text="%s"][data-verse="16"]' % tid)
                verse.click()
                self.assertEqual(page.locator(".jl").count(), 0)
                self.assertEqual(page.locator(".linkhint").count(), 1)
                self.assertNotEqual(page.inner_text(".linkhint"), "Show word links, then tap a word")
                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                page.click(".linkhint button")
                word = page.locator('[data-text="%s"][data-verse="16"] .jl[data-s="G2889"]' % tid).first
                word.wait_for(state="visible")
                self.assertEqual(page.locator(".linkhint").count(), 0)
                word.click()
                page.wait_for_selector(".wmenu")
                self.assertIn("G2889", page.inner_text(".wmenu"))
                self.assertEqual(self.errors, [], (code, width))
                page.close()

    def test_a_link_opens_a_passage_in_a_language(self):
        """?ref= opens the verse; a wrong one opens the page as without it and puts nothing of the link on the page. The
        reader's own place stays saved until they move, and then the address drops the ref."""
        at = "() => [workspace.state.book, workspace.state.ch, workspace.state.v].join('.')"
        for query, want in (("?ref=Jhn.3.16&lang=es", "Jhn.3.16"), ("?lang=es&ref=Juan+3:16", "Jhn.3.16"), ("?ref=John+3:16-18&lang=zh", "Jhn.3.16"),
                            ("?ref=Rom.8&lang=en", "Rom.8.1"), ("?ref=Gen.1.1&lang=ja", "Gen.1.1"),
                            ("?ref=Jhn.99.1&lang=es", "Jhn.1.1"), ("?ref=constructor.1.1&lang=en", "Jhn.1.1"), ("?ref=3:16&lang=en", "Jhn.1.1"),
                            ("?ref=%3Cimg%20src=x%20onerror=window.bad=1%3E%203:16&lang=en", "Jhn.1.1"), ("?ref=&lang=es", "Jhn.1.1")):
            page = self.open(query)
            page.wait_for_timeout(300)
            self.assertEqual(page.evaluate(at), want, query)
            self.assertIsNone(page.evaluate("window.bad || null"))
            self.assertEqual(page.locator('img[src="x"]').count(), 0)
            self.assertEqual(self.errors, [], query)
            page.close()
        page = self.open("?ref=Rom.8.28&lang=en")
        self.assertEqual(page.evaluate("WS.store.get('ws.at', null)"), ["Jhn", 1, 1])
        self.assertIn("ref=Rom.8.28", page.url)
        page.evaluate("Object.defineProperty(navigator, 'clipboard', { value: { writeText: s => { window.copied = s; return Promise.resolve(); } } })")
        page.click("#rail [data-copyref]")
        self.assertTrue(page.evaluate("window.copied").endswith("/index.html?ref=Rom.8.28&lang=en"))
        page.wait_for_function("() => document.getElementById('status').textContent.startsWith('Link copied')")
        page.click("#nextCh")
        page.wait_for_function("() => !location.search.includes('ref=')")
        self.assertIn("lang=en", page.url)
        self.assertEqual(page.evaluate("WS.store.get('ws.at', null)"), ["Rom", 9, 1])
        page.close()
        # links=1 shows the word links at once, in the text the reader sees, on a phone too; switched off, the address drops it
        for code, tid in (("en", "bsb"), ("es", "pdt"), ("zh", "ccb"), ("ja", "kougo")):
            for width in (1280, 375):
                page = self.open("?ref=Jhn.3.16&links=1&lang=" + code, width)
                page.locator('[data-text="%s"][data-verse="16"] .jl[data-s="G0025"]' % tid).first.wait_for(state="visible")
                page.evaluate("Object.defineProperty(navigator, 'clipboard', { value: { writeText: s => { window.copied = s; return Promise.resolve(); } } })")
                if width == 375:
                    page.click("#railToggle")
                page.click("#rail [data-copyref]")
                self.assertTrue(page.evaluate("window.copied").endswith("?ref=Jhn.3.16&lang=%s&links=1" % code))
                page.evaluate("WS.setAlign(false)")
                self.assertNotIn("links=1", page.url)
                self.assertEqual(self.errors, [], code)
                page.close()

    def test_the_subtitle_the_site_adds_is_translated(self):
        """The built site puts a subtitle next to the name (#brandSub); the page fills it in the language in view."""
        for code, want in (("es", "Espacio de estudio"), ("zh", "研经工作区"), ("fr", "Espace d'étude"), ("en", "Study Workspace"), ("ja", "ワークスペース")):
            page = self.browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.add_init_script("document.addEventListener('DOMContentLoaded', () => { const s = document.createElement('span'); s.id = 'brandSub'; document.querySelector('.brand').appendChild(s); });")
            page.goto(self.url + "?lang=" + code)
            page.wait_for_selector(".dv-tab")
            self.assertEqual(page.evaluate("document.getElementById('brandSub').textContent"), want)
            self.assertEqual(errors, [], code)
            page.close()

    BIBLES = """() => WS.dock.panels.filter(p => WS.manifest.texts[p.id]).map(p => p.id)"""
    FRONT = """() => WS.dock.panels.filter(p => WS.manifest.texts[p.id] && p.api.isVisible).map(p => p.id)"""
    FIRST = {"ja": "jpnm", "both": "jpnm", "en": "bsb", "es": "pdt", "zh": "ccb", "fr": "fra"}

    def globe(self, page, code):
        page.click("#langBtn")
        page.click('#langSeg [data-lang="%s"]' % code)
        page.wait_for_function("c => WS.state.lang === c", arg=code)
        page.wait_for_timeout(300)

    def test_every_language_starts_on_its_own_bible_in_every_layout(self):
        """The first screen of each page language, each layout, on a desk and on a phone (Kentaro, 2026-12-17, Chinese and French: do not
        open on Japanese; English since 2026-12-24)."""
        for width in (1280, 375):
            for code in ("ja", "en", "es", "zh", "fr"):
                page = self.open("?lang=" + code, width, first_visit=True)
                want = self.FIRST[code]
                self.assertEqual(page.evaluate(self.FRONT), [want], (width, code))
                page.wait_for_selector('.vs[data-text="%s"]' % want)
                self.assertTrue(page.inner_text("#selbar .sb-sum").startswith(page.evaluate("id => WS.textShort(id)", want)), (width, code))
                for layout in ("passage", "word", "guided", "nichiei"):
                    page.select_option("#layoutPick", layout)
                    page.wait_for_function("n => WS.dock.panels.length > 2 && document.querySelector('#layoutPick').value === n", arg=layout)
                    got = page.evaluate(self.BIBLES)
                    self.assertEqual(len(got), len(set(got)), (width, code, layout))
                    self.assertIn(want, got, (width, code, layout))
                    if layout == "nichiei":                       # "Japanese and English" keeps both, on an English page too
                        self.assertIn("bsb", got)
                        if code in ("ja", "en"):
                            self.assertIn("jpnm", got)
                    elif code != "ja":                             # no Japanese comes along uninvited
                        self.assertFalse({"jpnm", "kougo"} & set(got), (width, code, layout, got))
                self.assertEqual(self.errors, [], (width, code))
                page.close()

    def test_the_first_bible_follows_the_language_until_the_reader_picks_one(self):
        for width in (1280, 375):
            page = self.open("", width, first_visit=True)
            self.assertEqual(page.evaluate(self.FRONT), ["bsb"])           # a first visit is in English (Kentaro, 2026-12-25)
            for code in ("ja", "es", "zh", "fr", "both", "en"):
                self.globe(page, code)
                self.assertEqual(page.evaluate(self.FRONT), [self.FIRST[code]], (width, code))
                self.assertEqual(page.evaluate("WS.dock.panels.length"), 4)
            page.wait_for_timeout(800)
            page.reload()
            page.wait_for_selector('.vs[data-text="bsb"]')
            self.assertEqual(page.evaluate(self.FRONT), ["bsb"])
            page.select_option(".pane [data-version]", "kjv")          # the reader's own choice stays, whatever the language
            page.wait_for_selector('.vs[data-text="kjv"]')
            self.globe(page, "es")
            self.assertEqual(page.evaluate(self.FRONT), ["kjv"])
            page.wait_for_timeout(800)
            page.goto(self.url + "?lang=fr")
            page.wait_for_selector('.vs[data-text="kjv"]')
            self.assertEqual(page.evaluate(self.FRONT), ["kjv"])
            page.evaluate("document.querySelector('#rail').hidden && document.querySelector('#railToggle').click()")
            page.click("#rail [data-reset]")                           # a reset layout starts again on the page's language
            page.wait_for_selector('.vs[data-text="fra"]')
            self.assertEqual(page.evaluate(self.FRONT), ["fra"])
            self.assertEqual(self.errors, [])
            page.close()

    def test_a_language_switch_keeps_what_the_reader_was_doing(self):
        page = self.open("?lang=ja&ref=Jhn.3.16", 375, first_visit=True)                 # a phone shows one tile at a time
        page.evaluate("WS.dock.getPanel('word').api.setActive()")
        self.globe(page, "en")
        self.assertEqual(page.evaluate("WS.dock.activePanel.id"), "word")      # Word Study stays in front
        self.assertEqual(page.evaluate(self.BIBLES), ["bsb"])
        self.assertEqual(page.evaluate("[WS.state.book, WS.state.ch, WS.state.v]"), ["Jhn", 3, 16])
        page.evaluate("WS.dock.getPanel('bsb').api.close()")           # a closed Bible does not come back by itself
        self.globe(page, "es")
        self.assertEqual(page.evaluate(self.BIBLES), [])
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_word_links_on_an_english_page(self):
        """An English reader who asks for them gets them in the English Bible, by the switch or by a link, and no Japanese text
        comes along (until 2026-12-25 it did: the English Bible had no links). A Japanese text opened by hand has its own."""
        for query, width in (("?lang=en&ref=Jhn.3.16&links=1", 820), ("?lang=en&ref=Jhn.3.16&links=1", 1280), ("?lang=en&ref=Jhn.3.16&links=1", 375)):
            page = self.open(query, width, first_visit=True)
            page.wait_for_selector('[data-text="bsb"][data-verse="16"] .jl[data-s="G2889"]', state="visible")
            self.assertEqual(page.evaluate("!!WS.dock.getPanel('kougo') || !!WS.dock.getPanel('jpnm')"), False, width)
            page.evaluate("WS.ensurePanel('kougo').api.setActive()")
            word = page.locator('[data-text="kougo"][data-verse="16"] .jl[data-s="G0025"]').first
            word.wait_for(state="visible")
            if width == 375:                                       # the card names the language of the text it was tapped in
                word.click()
                self.assertIn("\u611b\u3057\u3066", page.inner_text(".wmenu"))
            self.assertEqual(self.errors, [])
            page.close()

    def test_damaged_storage_does_not_stop_the_page(self):
        for key, value in (("ws.auto", "null"), ("ws.auto", '"x"'), ("ws.auto", "{bad"), ("ws.plans", "null"), ("ws.plans", '{"a":{"title":"t"}}'),
                           ("ws.copy.text", '"gone"'), ("ws.copy.text", '{"a":1}')):
            page = self.open("?lang=ja", first_visit=True)
            page.wait_for_timeout(400)
            page.evaluate("([k, v]) => localStorage.setItem(k, v)", [key, value])
            page.goto(self.url + "?lang=es")
            page.wait_for_selector(".dv-tab")
            for panel, shown in (("readplan", "#rready"), ("copyverses", "#cvOut")):
                page.evaluate("p => WS.ensurePanel(p).api.setActive()", panel)
                page.wait_for_selector(shown, state="attached")
            self.globe(page, "fr")
            self.assertEqual(self.errors, [], (key, value))
            page.close()

    def test_nothing_lies_over_the_language_menu(self):
        """Every language can be pressed along its whole width: a divider between two tiles used to lie over the open menu."""
        for width in (1280, 1000, 768, 375, 320):
            page = self.open("?lang=ja", width, first_visit=True)
            page.click("#langBtn")
            over = page.evaluate("""() => [...document.querySelectorAll('#langMenu button')].flatMap(b => { const r = b.getBoundingClientRect(), out = [];
              for (let x = r.left + 2; x < r.right - 1; x += 2) { const e = document.elementFromPoint(x, r.top + r.height / 2); if (e !== b && !b.contains(e)) out.push(b.dataset.lang + ' ' + (e && e.className)); }
              return out; })""")
            self.assertEqual(over, [], width)
            page.close()

    def test_a_layout_saved_before_this_change_is_kept(self):
        page = self.open("?lang=ja", first_visit=True)
        page.wait_for_timeout(800)
        page.evaluate("localStorage.removeItem('ws.auto')")            # as an older version of the page left it
        page.goto(self.url + "?lang=en")
        page.wait_for_selector('.vs[data-text="jpnm"]')
        self.assertEqual(page.evaluate(self.FRONT), ["jpnm"])
        self.assertEqual(self.errors, [])
        page.close()

    def test_words_are_looked_for_in_the_bible_of_the_page(self):
        for code, word, verse in (("en", "eternal life", "bsb"), ("es", "vida eterna", "pdt"), ("fr", "vie éternelle", "fra"), ("zh", "永生", "ccb")):
            page = self.open("?lang=%s&ref=Jhn.3.16" % code, first_visit=True)
            page.fill("#cmdBox", word)
            page.press("#cmdBox", "Enter")
            page.wait_for_selector(".srch .sres mark")
            self.assertEqual(page.input_value('.srch select[data-k="text"]'), verse, code)
            page.close()
            page = self.open("?lang=" + code, first_visit=True)
            page.evaluate("WS.ensurePanel('search')")
            page.wait_for_selector('.srch select[data-k="text"]')
            self.assertEqual(page.input_value('.srch select[data-k="text"]'), verse, code)
            page.close()

    def test_the_japanese_and_the_english_page(self):
        page = self.open("?lang=ja")
        self.assertEqual(page.evaluate("document.documentElement.lang"), "ja")
        self.assertEqual(page.get_attribute("#prevCh", "aria-label"), "前の章")
        self.assertFalse(page.is_visible("#uiDraft"))
        self.assertEqual(page.evaluate("workspace.t('L_word')"), "語句研究")
        page.close()
        page = self.open()                                       # and with nothing asked for, English
        self.assertEqual(page.evaluate("document.documentElement.lang"), "en")
        self.assertEqual(page.get_attribute("#prevCh", "aria-label"), "Previous chapter")
        self.assertEqual(page.inner_text("#chLabel"), "John 1:1")
        self.assertFalse(page.is_visible("#uiDraft"))
        page.close()

    def test_the_menu_switches_language_and_the_choice_is_kept(self):
        page = self.open()
        self.assertFalse(page.is_visible("#langMenu"))
        page.click("#langBtn")
        self.assertTrue(page.is_visible("#langMenu"))
        self.assertEqual(page.get_attribute("#langBtn", "aria-expanded"), "true")
        page.click('#langSeg [data-lang="fr"]')
        page.wait_for_function("() => workspace.state.lang === 'fr' && document.documentElement.lang === 'fr'")
        self.assertFalse(page.is_visible("#langMenu"))
        self.assertEqual(page.get_attribute("#nextCh", "aria-label"), "Chapitre suivant")
        self.assertEqual(page.evaluate("localStorage.getItem('ows-lang')"), "fr")   # the site's own key, for its other pages
        page.reload()
        page.wait_for_selector(".dv-tab")
        self.assertEqual(page.evaluate("workspace.state.lang"), "fr")
        page.keyboard.press("Tab")
        page.click("#langBtn")
        page.keyboard.press("Escape")
        self.assertFalse(page.is_visible("#langMenu"))
        page.click("#langBtn")
        page.click('#langSeg [data-lang="both"]')
        page.wait_for_function("() => workspace.state.lang === 'both'")
        self.assertEqual(page.evaluate("document.documentElement.lang"), "ja")
        self.assertEqual(page.evaluate("localStorage.getItem('ows-lang')"), "ja")
        page.close()

    def test_a_missing_string_is_shown_in_english_never_in_japanese(self):
        page = self.open("?lang=es")
        got = page.evaluate("""() => {
          workspace.T.zzTest = { en: 'A line no overlay has', ja: '上書きにない行' };
          return [workspace.t('zzTest'), workspace.pick({ en: 'Another new line', ja: '別の新しい行' }), workspace.pick({ ja: '日本語だけ' }),
                  workspace.gram(['noun', 'zzterm']), workspace.t('close')];
        }""")
        self.assertEqual(got[0], "A line no overlay has")
        self.assertEqual(got[1], "Another new line")
        self.assertEqual(got[2], "日本語だけ")          # a study a teacher wrote in Japanese only is still shown, as it is in English
        self.assertEqual(got[3], "sustantivo, zzterm")
        self.assertEqual(got[4], "Cerrar")
        page.close()

    def test_an_overlay_that_does_not_load_leaves_the_page_in_english(self):
        page = self.browser.new_page(viewport={"width": 1280, "height": 900})
        page.route("**/ui-zh.json", lambda r: r.abort())
        page.goto(self.url + "?lang=zh")
        page.wait_for_selector(".dv-tab")
        self.assertEqual(page.get_attribute("#prevCh", "aria-label"), "Previous chapter")
        self.assertEqual(page.inner_text("#chLabel"), "John 3:16")   # a first visit
        page.close()

    def test_report_a_wrong_line_opens_the_site_feedback_with_the_language(self):
        """The reviewer's path is the site's own Feedback panel (window.owsFeedback), opened with the language code,
        the place and the panel written in. Without the site around it (a local run) the button is not shown."""
        page = self.open("?lang=es")
        self.assertFalse(page.is_visible("#uiReport"))
        page.close()
        page = self.browser.new_page(viewport={"width": 1280, "height": 900})
        page.add_init_script("window.__sent = []; window.owsFeedback = function (t) { window.__sent.push(t); };")
        page.goto(self.url + "?lang=zh")
        page.wait_for_selector(".dv-tab")
        self.assertEqual(page.inner_text("#uiReport"), "报告有误的一行")
        page.click("#uiReport")
        sent = page.evaluate("window.__sent")
        self.assertEqual(len(sent), 1)
        self.assertTrue(sent[0].startswith("[workspace ui zh] "), sent[0])
        self.assertIn("中文 (zh)", sent[0])
        self.assertIn("约翰福音 3:16", sent[0])
        page.close()

    def test_the_menu_fits_a_320_pixel_screen(self):
        page = self.open("?lang=fr", width=320)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
        page.click("#langBtn")
        box = page.evaluate("(() => { const r = document.getElementById('langMenu').getBoundingClientRect(); return [r.left, r.right]; })()")
        self.assertGreaterEqual(box[0], 0)
        self.assertLessEqual(box[1], 320)
        for code in ("ja", "en", "both", "es", "zh", "fr"):
            self.assertTrue(page.is_visible('#langSeg [data-lang="%s"]' % code), code)
        page.close()


if __name__ == "__main__":
    unittest.main()
