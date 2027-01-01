"""A first-time visitor does what the video for Daily Dose of Greek shows (on the air 2027-01-16), from the home page's button and with the
video's words: Layout, Japanese and English, the tab Kougo-yaku 1954, the Greek word for "loved", the rings, John 37, Larger text. The numbers and names here are
the ones spoken or shown in it, so a change that breaks one shows before a release. Needs the built site and Playwright."""
import json
import re
import sys
import unicodedata
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_text_links as links  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOVED = "ἠγάπησεν"
NOT_A_TRANSLATION = "not a translation"


def nfc(s):
    return unicodedata.normalize("NFC", s)


@unittest.skipUnless((links.DATA / "links" / "bsb").is_dir() and (links.DATA / "ws-align").is_dir(), "the workspace data is not built")
class Visitor(unittest.TestCase):
    setUpClass = classmethod(links.Page.setUpClass.__func__)

    def page(self, width, query="", before=None):
        page = self.browser.new_page(viewport={"width": width, "height": 800}, locale="en-US")
        self.addCleanup(page.close)
        if before:
            page.add_init_script(before)
        page.goto(f"http://127.0.0.1:{self.server.server_port}/{query}")
        page.locator(".pane .vs").first.wait_for(timeout=60000)
        page.wait_for_function("WS.state.strong", timeout=60000)
        return page

    def tab(self, page, name):
        page.locator(f'.dv-tab[aria-label="{name}"]').first.click()
        page.wait_for_timeout(400)

    def study(self, page):
        """To Word Study as a visitor gets there: the small arrows of its tile, or on a phone the button of the card."""
        tile = page.locator('.dv-groupview:has(.dv-tab[aria-label="Word Study"])')
        if tile.locator(".tmaxbtn").is_visible():
            page.keyboard.press("Escape")
            tile.locator(".tmaxbtn").click()
        else:
            page.locator(".wmenu [data-m=study]").click()
        page.locator('.ringcol[data-ring="ja"] svg path').first.wait_for()

    def test_the_steps_of_the_video(self):
        for width in (1280, 768, 375):
            with self.subTest(width=width):
                page = self.page(width)
                self.assertEqual(page.inner_text("#chLabel"), "John 3:16")      # "Here is John 3:16"
                page.select_option("#layoutPick", label="Japanese and English")
                self.tab(page, "Kougo-yaku 1954")
                word = page.locator("button.iw", has_text=LOVED).first
                if not word.is_visible():
                    self.tab(page, "Greek interlinear")
                word.click()
                card = nfc(page.inner_text(".wmenu"))
                for said in ("ēgapēsen", "ἀγαπάω", "aorist, active, indicative, third, singular", "V-AAI-3S"):
                    self.assertIn(nfc(said), card)
                self.assertIn("愛して下さった", word.inner_text())
                lit = "t => [...document.querySelectorAll('.pane [data-text=\"' + t + '\"] .hit')].map(e => e.textContent).join('')"
                if width == 1280:
                    self.assertEqual(page.evaluate(lit, "bsb"), "loved")
                self.study(page)
                self.assertIn("143 in the New Testament", page.inner_text(".ws .meta"))
                self.assertEqual(page.eval_on_selector_all('svg.rings[data-ring="en"] .ringname', "ns => ns.map(n => n.textContent)"), ["TAGNT", "UST", "ULT", "BSB"])
                legend = page.inner_text('.ringcol[data-ring="en"]')
                for said in ("love", "beloved", "care"):
                    self.assertRegex(legend, r"(?m)^%s$" % said)
                named = page.eval_on_selector_all('.ringcol[data-ring="ja"] .lgrow:not(.more) .t-ja', "ns => ns.map(n => n.textContent)")
                self.assertEqual([n for n in named if not n.startswith("愛")], [])    # "all one verb"
                page.locator(".chips.books button", has_text=re.compile("^John 37$")).click()
                self.assertEqual(page.eval_on_selector_all(".center-n", "ns => ns.map(n => n.textContent)"), ["English · 37×", "Japanese · 37×"])
                page.locator("#bigText").click()
                self.assertTrue(page.evaluate("document.documentElement.classList.contains('owsbig')"))
                if width != 1280:                                                # narrower: the texts share one tile, the same word is lit one tab away
                    if width == 768:
                        page.locator('.dv-groupview:has(.dv-tab[aria-label="Word Study"]) .tmaxbtn').click()    # the small arrows again: all tiles are back
                    self.tab(page, "BSB")
                    self.assertEqual(page.evaluate(lit, "bsb"), "loved")
                    self.tab(page, "Kougo-yaku 1954")
                self.assertEqual(page.evaluate(lit, "kougo"), "愛して下さった")

    def test_a_reader_s_own_place_and_an_address_come_first(self):
        mine = "localStorage.setItem('ws.at', '[\"Rom\",8,28]')"
        self.assertEqual(self.page(1280, before=mine).inner_text("#chLabel"), "Romans 8:28")
        self.assertEqual(self.page(1280, "?ref=Mrk.4.1", before=mine).inner_text("#chLabel"), "Mark 4:1")
        page = self.page(1280, "?word=G746#kougo-draft")                          # the address other pages use for one word: John 1:1 stands behind it
        page.wait_for_function("WS.state.strong === 'G0746'")
        self.assertEqual(page.inner_text("#chLabel"), "John 1:1")
        bad = self.page(1280, before="localStorage.setItem('ws.at', '[\"Nope\",99,1]')")
        self.assertEqual(bad.inner_text("#chLabel"), "John 3:16")

    def test_the_rings_say_what_each_one_is(self):
        page = self.page(1280, "?ref=Jhn.3.16&lang=en")
        page.evaluate("WS.dock.getPanel('word').api.setActive()")
        said = page.inner_text(".ringnames")
        for name in ("BSB (Berean Standard Bible)", "ULT (unfoldingWord Literal Text)", "UST (unfoldingWord Simplified Text)", "STEPBible", NOT_A_TRANSLATION):
            self.assertIn(name, said)
        self.assertNotIn("Each ring is one translation.", page.inner_text(".ringbox"))

    def test_no_page_calls_every_ring_a_translation(self):
        for f in ("study/template.html", "wheel/template.html", "wheel/dist/index.html", "workspace/wordstudy.js"):
            text = (ROOT / "frontends" / f).read_text(encoding="utf-8")
            for m in re.finditer(r"[Ee]ach ring is one (?:open )?translation(.{0,20})", text):
                self.assertIn("except", m.group(1), f)
        for code in ("ja", "es", "zh", "fr"):
            page = json.loads((ROOT / "frontends" / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
            self.assertIn("each ring is one translation, except the innermost; tap a slice", json.dumps(page, ensure_ascii=False))

    def test_layout_is_named_where_it_is_picked(self):
        self.assertTrue(self.page(1280).evaluate("document.getElementById('layLabel').getBoundingClientRect().width > 20"))
        for width in (768, 375):                                                  # no room in the bar: the open menu carries the name
            self.assertEqual(self.page(width).evaluate("document.querySelector('#layoutPick optgroup').label"), "Layout")

    def test_the_keyboard_keeps_its_place_in_word_study(self):
        page = self.page(1280, "?ref=Jhn.3.16&lang=en")
        page.evaluate("WS.dock.getPanel('word').api.setActive()")
        for what in ('.chips.books [data-scope="Jhn"]', 'path.slice[data-label]', '.lgrow[data-label]'):
            with self.subTest(what=what):
                page.locator(".ws " + what).first.focus()
                was = page.evaluate("[document.activeElement.tagName, document.activeElement.dataset.label || '']")
                page.keyboard.press("Enter")
                page.wait_for_timeout(200)
                self.assertEqual(page.evaluate("[document.activeElement.tagName, document.activeElement.dataset.label || '']"), was)
        for gone, to in (("[data-clear]", "[data-scope][aria-pressed=true]"), ("[data-more]", ".occwrap")):   # a button that is gone once it is used
            if page.locator(".ws " + gone).count():
                page.locator(".ws " + gone).focus()
                page.keyboard.press("Enter")
                page.wait_for_timeout(200)
                self.assertTrue(page.evaluate("s => document.activeElement.matches(s)", to), gone)

    def test_while_it_opens_the_page_says_so(self):
        """On a slow connection the first seconds show a line of words: no empty notice, no empty menu lying over the page."""
        for width in (1280, 375):
            with self.subTest(width=width):
                held, page = [], self.browser.new_page(viewport={"width": width, "height": 800}, locale="en-US")
                self.addCleanup(page.close)
                page.route("**/manifest.json", lambda r: held.append(r))
                page.goto(f"http://127.0.0.1:{self.server.server_port}/", wait_until="commit")
                page.locator("#opening").wait_for()
                page.wait_for_function("window.WS && document.readyState === 'complete'")
                self.assertEqual(page.inner_text("#opening"), "Opening the Bible\u2026")
                self.assertFalse(page.is_visible("#draftBanner"))
                self.assertFalse(page.is_visible("#selbar"))
                if width == 375:
                    self.assertFalse(page.is_visible("#rail"))
                while held:
                    held.pop().continue_()
                page.locator(".pane .vs").first.wait_for()
                page.locator("#opening").wait_for(state="detached")

    def test_no_page_shows_an_empty_notice_first(self):
        built = ROOT / "site" / "workspace" / "index.html"
        if built.exists():
            self.assertNotIn("getElementById('draftBanner').hidden = false", built.read_text(encoding="utf-8"))

    def test_choosing_a_book_shows_the_rings_change(self):
        """On a phone the list of books fills the screen: a tap on John brings the rings into view."""
        for width in (375, 1280):
            with self.subTest(width=width):
                page = self.page(width, "?ref=Jhn.3.16&lang=en")
                page.evaluate("WS.dock.getPanel('word').api.setActive()")
                page.locator('.chips.books [data-scope="Jhn"]').click()
                page.wait_for_timeout(900)
                self.assertTrue(page.evaluate("""() => { const c = document.querySelector('.center-n').getBoundingClientRect(), p = document.querySelector('.ws').closest('.pane').getBoundingClientRect();
                    return c.top >= p.top && c.bottom <= Math.min(p.bottom, innerHeight); }"""))

    def test_the_verse_does_not_wait_for_the_big_list(self):
        """The list of every Japanese rendering (1.7 MB) is for one part of Word Study: the verse and its links are on the page before it."""
        held, page = [], self.browser.new_page(viewport={"width": 1280, "height": 800})
        self.addCleanup(page.close)
        page.route("**/lex.align.json", lambda r: held.append(r))
        page.goto(f"http://127.0.0.1:{self.server.server_port}/?lang=en&ref=Jhn.3.16&links=1#kougo-draft")
        page.locator("button.iw", has_text="愛して下さった").first.wait_for(timeout=20000)
        page.evaluate("WS.dock.getPanel('word').api.setActive()")
        page.locator('.ringcol[data-ring="ja"] svg path').first.wait_for()
        page.wait_for_timeout(300)
        self.assertEqual(len(held), 1)
        held[0].continue_()
        page.locator("#kougo-draft .rend").wait_for(timeout=20000)


if __name__ == "__main__":
    unittest.main()
