"""What a new reader does in Open Word, in a browser at the width of a phone and of a laptop. Every test is a place where a walk through
the page in English, Spanish, Chinese, French and Urdu got lost (2026-12-26). Needs the built site and Playwright, as test_text_links.Page."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_text_links as links  # noqa: E402

PHONE, WIDE = 375, 1280


@unittest.skipUnless((links.DATA / "links" / "urd").is_dir(), "the workspace data is not built")
class NewReader(unittest.TestCase):
    setUpClass = classmethod(links.Page.setUpClass.__func__)

    def open(self, width, address):
        page = self.browser.new_page(viewport={"width": width, "height": 800})
        self.addCleanup(page.close)
        page.goto(f"http://127.0.0.1:{self.server.server_port}/?{address}")
        page.locator(".pane .vs").first.wait_for(timeout=60000)
        page.wait_for_timeout(600)
        return page

    def ask(self, page, q, wait=900):
        page.fill("#cmdBox", q)
        page.press("#cmdBox", "Enter")
        page.wait_for_timeout(wait)

    def reads(self, page):
        """[text:verse] of the verses in view that are marked as the reader's own."""
        return page.evaluate("[...document.querySelectorAll('.pane .vs.cur')].filter(e => { const r = e.getBoundingClientRect(); "
                             "return e.offsetParent && r.top < innerHeight && r.bottom > 0; }).map(e => e.dataset.text + ':' + e.dataset.verse)")

    def test_a_verse_picked_in_the_search_is_in_front(self):
        for width in (PHONE, WIDE):
            for lang, words, text in (("en", "living water", "bsb"), ("es", "agua viva", "pdt"), ("zh", "活水", "ccb"), ("fr", "eau vive", "fra")):
                with self.subTest(width=width, lang=lang):
                    page = self.open(width, f"ref=Jhn.4.1&lang={lang}")
                    self.ask(page, words, 2500)
                    page.locator(".sres").first.click()
                    page.wait_for_timeout(700)
                    self.assertEqual(self.reads(page), [text + ":10"])

    def test_a_passage_typed_over_a_tool_shows_the_bible(self):
        page = self.open(PHONE, "ref=Jhn.3.16&lang=en")
        self.ask(page, "G2889")                      # Word Study lies over the Bible on a phone
        self.assertEqual(self.reads(page), [])
        self.ask(page, "Rom 8:28")
        self.assertEqual(self.reads(page), ["bsb:28"])

    def test_a_verse_in_the_same_chapter(self):
        # the word chosen when an English page opens stood in verse 1, and the page stayed there when verse 10 was asked for or tapped
        for width in (PHONE, WIDE):
            page = self.open(width, "ref=Jhn.4.1&lang=en")
            self.ask(page, "John 4:10")
            self.assertEqual(self.reads(page), ["bsb:10"])
            page.locator('.vs[data-text="bsb"][data-verse="11"] .vn').first.click()
            page.wait_for_timeout(400)
            self.assertEqual(self.reads(page), ["bsb:11"])

    def test_a_tool_does_not_cover_the_bible_on_a_wide_screen(self):
        page = self.open(WIDE, "ref=Jhn.3.16&lang=fr")
        for tool in ("parallel", "notes", "search", "xrefs"):
            page.locator(f'#rail [data-open="{tool}"]').first.click()
            page.wait_for_timeout(500)
            self.assertIn("fra:16", self.reads(page), tool)

    def test_an_address_that_asks_for_the_words_opens_word_study(self):
        """As before the Passage guide came: such addresses are in a film and in letters. Every other address opens on the guide."""
        front = "['word', 'pguide'].filter(k => { const p = WS.dock.getPanel(k); return p && p.api.isVisible; })"
        for address, want in (("ref=Jhn.3.16&lang=en&links=1#kougo-draft", "word"), ("ref=Jhn.3.16&lang=en#kougo-draft", "word"), ("ref=Jhn.3.16&lang=ja&links=1", "word"),
                              ("ref=Jhn.3.16&lang=en", "pguide"), ("ref=Jhn.3.16&lang=ja", "pguide")):
            with self.subTest(address=address):
                page = self.open(WIDE, address)
                self.assertEqual(page.evaluate(front), [want])
                self.assertTrue(self.reads(page))                        # the Bible stays in view beside it
                page.evaluate("history.replaceState(null, '', '?ref=Jhn.3.16&lang=en')")
                page.reload()
                page.wait_for_function("window.WS && WS.dock && WS.dock.panels.length")
                page.wait_for_timeout(600)
                self.assertEqual(page.evaluate(front), ["pguide"])       # nothing was saved: a plain address opens on the guide
        page = self.open(PHONE, "ref=Jhn.3.16&lang=en&links=1#kougo-draft")
        self.assertEqual(self.reads(page), ["bsb:16"])

    def test_hebrew_word_study_gets_its_own_tile_when_word_study_was_closed(self):
        for lang, text in (("fr", "fra"), ("es", "pdt"), ("zh", "ccb"), ("en", "bsb")):
            with self.subTest(lang=lang):
                page = self.open(WIDE, f"ref=Psa.23.1&lang={lang}&links=1")
                page.locator('.dv-tab:has([data-panel="word"])').click()
                page.locator('.dv-tab:has([data-panel="word"]) .tabx').click()
                page.wait_for_timeout(300)
                self.assertFalse(page.locator('[data-panel="word"]').count())
                word = page.locator(f'[data-text="{text}"][data-verse="1"] .jl[data-s^="H"]').first
                word.click()
                page.wait_for_timeout(700)
                self.assertTrue(word.is_visible())
                bible, study = page.locator(f'[data-text="{text}"]').first.bounding_box(), page.locator(".hwd").bounding_box()
                self.assertGreater(study["x"], bible["x"] + bible["width"] - 1)

    def test_parallel_versions_open_at_the_verse(self):
        page = self.open(PHONE, "ref=Jhn.3.16&lang=es")
        page.evaluate("WS.ensurePanel('parallel').api.setActive()")
        page.wait_for_timeout(900)
        self.assertTrue(page.evaluate("[...document.querySelectorAll('.pane [data-verse=\"16\"]')].some(e => { const r = e.getBoundingClientRect(); "
                                      "return e.offsetParent && r.top < innerHeight && r.bottom > 200; })"))

    def urdu(self, width):
        page = self.open(width, "ref=Jhn.3.16&lang=en")
        page.locator("[data-version]").first.select_option("urd")
        page.wait_for_timeout(900)
        return page

    def test_an_urdu_reader_keeps_the_urdu_bible(self):
        for width in (PHONE, WIDE):
            with self.subTest(width=width):
                page = self.urdu(width)
                self.assertEqual(self.reads(page), ["urd:16"])              # another version opens at the verse, not at the head of the chapter

    def test_urdu_names_and_words(self):
        page = self.urdu(PHONE)
        self.ask(page, "رومیوں")
        self.assertEqual(self.reads(page), ["urd:1"])
        self.assertIn("Romans 1", page.inner_text("#chLabel"))
        self.ask(page, "یوحنا")
        self.assertIn("John 1", page.inner_text("#chLabel"))
        self.ask(page, "زندگی کا پانی", 2500)
        page.locator(".sres").first.click()
        page.wait_for_timeout(700)
        self.assertEqual(self.reads(page), ["urd:10"])

    def test_a_copied_link_opens_the_same_bible(self):
        for lang, text, own in (("en", "urd", False), ("en", "web", False), ("zh", "cmn", False), ("fr", "fra", True)):
            with self.subTest(text=text):
                page = self.open(WIDE, f"ref=Jhn.3.16&lang={lang}")
                if not own:
                    page.locator("[data-version]").first.select_option(text)
                    page.wait_for_timeout(700)
                url = page.evaluate("WS.verseUrl(16)")
                self.assertEqual("bible=" in url, not own)                   # the page's own Bible needs no name: the address stays as it was
                other = self.open(PHONE, url.split("?")[1])
                self.assertEqual(self.reads(other), [text + ":16"])
        for bad in ("grc", "hbo", "nosuch", "constructor"):
            self.assertEqual(self.reads(self.open(PHONE, f"ref=Jhn.3.16&lang=en&bible={bad}")), ["bsb:16"])

    def test_the_greek_and_hebrew_show_the_words_of_the_bible_in_view(self):
        under = "([tile, n]) => [...document.querySelectorAll(tile + ' [data-s=\"' + n + '\"] .j, ' + tile + ' [data-hs=\"' + n + '\"] .j')].map(e => e.textContent)"
        for lang, ref, tile, n, before, pick, after in (
                ("zh", "Jhn.3.16", '.il[data-verse="16"]', "G2316", "上帝", "cmn", "神"), ("en", "Jhn.3.16", '.il[data-verse="16"]', "G2889", "world", "urd", "دُنیا"),
                ("zh", "Gen.1.1", '.hb-v[data-verse="1"]', "H0430G", "上帝", "cmn", "神"), ("es", "Psa.23.1", '.hb-v[data-verse="1"]', "H3068G", "Yavé", "spa", "JEHOVÁ"),
                ("en", "Jhn.3.16", '.il[data-verse="16"]', "G2889", "world", "web", "world")):       # the WEB has no links: the BSB, English too
            with self.subTest(ref=ref, pick=pick):
                page = self.open(WIDE, f"ref={ref}&lang={lang}&links=1")
                self.assertEqual(page.evaluate(under, [tile, n])[:1], [before])
                page.locator("[data-version]").first.select_option(pick)
                page.wait_for_timeout(1200)
                self.assertEqual(page.evaluate(under, [tile, n])[:1], [after])
                if n[0] == "G" and pick == "urd":
                    page.locator(f'{tile} .iw[data-s="{n}"]').first.click()
                    page.wait_for_timeout(700)
                    self.assertEqual(page.inner_text(".here .jl"), after)
                    page.locator('.vs[data-verse="17"] .vn').first.click()
                    page.evaluate("WS.go('Jhn', 4, 10)")                      # and it stays so in the next chapter
                    page.wait_for_timeout(900)
                    self.assertIn("یِسوعؔ", page.evaluate("[...document.querySelectorAll('.il[data-verse=\"10\"] .j')].map(e => e.textContent)"))

    def test_the_count_is_of_the_bible_in_view(self):
        page = self.open(PHONE, "ref=Jhn.3.16&lang=en")
        self.assertRegex(page.inner_text("#alignLegend"), r"linked \d{3}")
        page.locator("[data-version]").first.select_option("web")            # no word links: "linked 509" stood over it
        page.wait_for_timeout(700)
        self.assertFalse(page.is_visible("#alignLegend"))
        page = self.open(PHONE, "ref=Jhn.18.38&lang=zh&links=1")
        self.assertTrue(page.is_visible("#alignLegend"))
        page.locator("[data-version]").first.select_option("cmn")            # one of its two chapters without links: "linked 0" stood there
        page.wait_for_timeout(700)
        self.assertFalse(page.is_visible("#alignLegend"))

    def test_a_search_without_a_hit_offers_the_whole_bible(self):
        page = self.open(PHONE, "ref=3Jn.1.1&lang=en")
        self.ask(page, "living water", 1500)
        page.locator("[data-all]").click()
        page.locator(".sres").first.wait_for(timeout=60000)

    def test_a_hebrew_number(self):
        page = self.open(PHONE, "ref=Gen.1.1&lang=es")
        self.ask(page, "H430")
        self.assertIn("H0430", page.inner_text(".hwd"))
        self.ask(page, "H9999")
        self.assertIn("H9999", page.inner_text("#status"))

    def test_a_word_from_the_keyboard(self):
        for lang, ref, n in (("en", "Jhn.3.16", "G2889"), ("fr", "Psa.23.1", "H3068G")):
            for width in (PHONE, WIDE):
                with self.subTest(ref=ref, width=width):
                    page = self.open(width, f"ref={ref}&lang={lang}&links=1")
                    self.assertEqual(page.evaluate("[...document.querySelectorAll('.jl[tabindex]')].filter(n => !n.closest('.cur')).length"), 0)
                    word = page.locator(f'.vs.cur .jl[data-s="{n}"][role="button"]').first
                    word.focus()
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(500)
                    self.assertTrue(page.locator(".wmenu").is_visible())
                    self.assertTrue(page.evaluate("!!document.activeElement.closest('.wmenu')"))
                    page.keyboard.press("Escape")
                    self.assertFalse(page.locator(".wmenu").count())
                    self.assertEqual(page.evaluate("document.activeElement.dataset.s"), n)

    def test_the_search_example_is_in_the_reader_s_language(self):
        for lang, words in (("en", "living water"), ("es", "agua viva"), ("zh", "活水"), ("fr", "eau vive")):
            page = self.open(PHONE, f"lang={lang}")
            page.evaluate("WS.ensurePanel('search').api.setActive()")
            page.wait_for_timeout(500)
            shown = page.inner_text(".srch > p")
            self.assertIn(words, shown)
            self.assertNotRegex(shown, "[ぁ-ん]")

    def test_the_reader_s_own_bibles_come_first(self):
        for lang, first in (("en", "bsb"), ("es", "pdt"), ("zh", "ccb"), ("fr", "fra"), ("ja", "kougo")):
            page = self.open(PHONE, f"lang={lang}")
            self.assertEqual(page.evaluate("document.querySelector('[data-version]').options[0].value"), first)
            self.assertNotRegex(page.inner_text(".sb-sum"), "None|Ninguno|Aucun|无|なし")


if __name__ == "__main__":
    unittest.main()
