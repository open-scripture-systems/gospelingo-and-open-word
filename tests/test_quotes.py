"""The Old Testament in the New (frontends/workspace/quotes.js, scripts/workspace_quotes.py). Needs data/quotes (python3 scripts/workspace_quotes.py)."""
import json
import sys
import unittest
from pathlib import Path

from tests import test_workspace as tw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bsb_notes  # noqa: E402
import workspace_quotes as wq  # noqa: E402

FILE = tw.DATA / "quotes" / "quotes.json"
needs = unittest.skipUnless(FILE.exists(), "no data: python3 scripts/workspace_quotes.py")


class Read(unittest.TestCase):
    last = staticmethod(lambda b, c: 30)

    def test_places_of_a_reference(self):
        for text, want in (("Isaiah 40:3", [("Isa", 40, 3, 40, 3)]), ("Matthew 26:69\u201327:2", [("Mat", 26, 69, 27, 2)]), ("Leviticus 13", [("Lev", 13, 1, 13, 30)]),
                           ("Deuteronomy 31:6, 8; Joshua 1:5", [("Deu", 31, 6, 31, 6), ("Deu", 31, 8, 31, 8), ("Jos", 1, 5, 1, 5)]),
                           ("Deuteronomy 21:21, 22:24, and 24:7", [("Deu", 21, 21, 21, 21), ("Deu", 22, 24, 22, 24), ("Deu", 24, 7, 24, 7)]),
                           ("3 John 1:2", [("3Jn", 1, 2, 1, 2)])):
            self.assertEqual(bsb_notes.places(text, self.last), want, text)

    def test_a_see_is_not_a_quotation(self):
        got = wq.note_places("Micah 5:2; see also 2 Samuel 5:2.", self.last)
        self.assertEqual([(p[0], k) for p, k in got], [("Mic", "names"), ("2Sa", "see")])
        got = wq.note_places("Psalm 78:2 (see also LXX); Isaiah 6:9", self.last)
        self.assertEqual([k for _, k in got], ["names", "names"])


@needs
class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads(FILE.read_text(encoding="utf8"))
        cls.rows, cls.notes = d["rows"], d["notes"]

    def kind(self, nt, ot):
        return [r[9] for r in self.rows if r[:3] == nt and r[4:7] == ot]

    def test_what_each_pair_is_called(self):
        for nt, ot, want in ((["Mat", 4, 4], ["Deu", 8, 3], "q"), (["Rom", 1, 17], ["Hab", 2, 4], "q"), (["Heb", 12, 13], ["Pro", 4, 26], "w"),
                             (["1Pe", 2, 24], ["Isa", 53, 5], "q"), (["1Pe", 2, 24], ["Isa", 53, 4], "w"),   # printed as quoted, and not
                             (["Mat", 27, 43], ["Psa", 22, 8], "w"), (["Mat", 27, 48], ["Psa", 69, 21], "c"), (["Jhn", 1, 51], ["Gen", 28, 12], "c")):
            self.assertEqual(self.kind(nt, ot), [want], (nt, ot))

    def test_hebrew_numbers_became_english_ones(self):
        """Joel 3:1 of the Hebrew Bible is 2:28, Psalm 22:2 is 22:1, Jonah 2:1 is 1:17."""
        for nt, ot in ((["Act", 2, 17], ["Jol", 2, 28]), (["Mrk", 15, 34], ["Psa", 22, 1]), (["Mat", 12, 40], ["Jon", 1, 17]), (["Heb", 1, 13], ["Psa", 110, 1])):
            self.assertTrue(self.kind(nt, ot), (nt, ot))

    def test_every_place_is_in_the_bible_and_every_kind_has_its_source(self):
        books = tw.load("manifest.json")["books"]
        for r in self.rows:
            for b, c, v, c2, v2 in ((r[0], r[1], r[2], r[1], r[3]), r[4:9]):
                self.assertLessEqual(v, books[b]["verses"][str(c)], r)
                self.assertLessEqual(v2, books[b]["verses"][str(c2)], r)
                self.assertLessEqual((c, v), (c2, v2), r)
            self.assertTrue(r[10] or r[11] >= 0, r)                       # somebody says it
            if r[9] == "q":
                self.assertGreaterEqual(r[11], 0, r)                      # and a quotation is always named by the footnote
            if r[9] == "c":
                self.assertRegex(self.notes[r[11]], r"\b[Ss]ee\b")

    def test_the_share_alike_file_stands_apart_with_its_licence(self):
        self.assertEqual({p.name for p in FILE.parent.iterdir()}, {"quotes.json", "gospels.json", "LICENCE.txt"})
        text = (FILE.parent / "LICENCE.txt").read_text(encoding="utf8")
        self.assertIn("United Bible Societies", text)
        self.assertIn("CC BY-SA 4.0", text)
        self.assertLessEqual({"ubs-parallel", "bsb-notes"}, {s["id"] for s in tw.load("manifest.json")["sources"]})


@needs
class Page(tw.Page):
    CARD = ".qt-c .qt-s:nth-child(2) .qt-t p"

    def show(self, width, lang, ref):
        page = self.open(width, wait=".vs", layout=None, lang=lang)
        b, c, v = ref.split(".")
        page.evaluate("p => { WS.go(p[0], +p[1], +p[2]); WS.ensurePanel('quotes').api.setActive(); }", [b, c, v])
        page.wait_for_selector(".qt h2")
        return page

    def test_both_directions_side_by_side(self):
        for width in (375, 1280):
            page = self.show(width, "en", "Mat.4.4")
            page.wait_for_selector(self.CARD)
            old, new = [page.locator(".qt-c .qt-s").nth(n) for n in (0, 1)]
            self.assertIn("man does not live on bread alone", old.inner_text())
            self.assertIn("Man shall not live on bread alone", new.inner_text())
            a, b = old.bounding_box(), new.bounding_box()
            self.assertAlmostEqual(a["y"], b["y"], delta=2)               # beside each other, on a phone too
            self.assertLess(a["x"] + a["width"], b["x"] + 1)
            self.assertIn("Quotation", page.inner_text(".qt-c .qt-h"))
            self.assertIn("UBS Parallel Passages and the Berean Bible", page.inner_text(".qt-c"))
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            old.locator(".qt-ref").focus()
            page.keyboard.press("Enter")                                  # to the Old Testament verse, and its own list comes with it
            page.wait_for_function("WS.state.book === 'Deu' && WS.state.ch === 8 && WS.state.v === 3")
            page.wait_for_function("/Deuteronomy 8:3/.test(document.querySelector('.qt h2').textContent) && document.activeElement === document.querySelector('.qt h2')")
            self.assertEqual({x.split(".")[0] for x in page.eval_on_selector_all(".qt-c .qt-s:nth-child(2)", "ns => ns.map(n => n.dataset.side)")}, {"Mat", "Luk"})
            self.assertEqual(self.errors, [])
            page.close()

    def test_a_bible_that_counts_verses_another_way(self):
        """Psalm 22:1 is 22:2 in the French Bible: the words, the reference and the way there follow the Bible that is read."""
        for lang, word in (("ja", "神"), ("es", "desamparaste"), ("zh", "离弃"), ("fr", "abandonné")):
            page = self.show(1280, lang, "Mat.27.46")
            page.wait_for_selector(self.CARD)
            page.wait_for_selector(".qt-c .qt-s:nth-child(1) .qt-t p")
            self.assertIn(word, page.inner_text(".qt-c .qt-s:nth-child(1) .qt-t"), lang)
            if lang == "fr":
                page.click(".qt-c .qt-s:nth-child(1) .qt-ref")
                page.wait_for_function("WS.state.book === 'Psa' && WS.state.v === 2")
                page.wait_for_selector('.qt-c [data-qgo="Mrk.15.34"]')
                self.assertIn("22:2", page.inner_text(".qt-c .qt-s:nth-child(1) .qt-ref"))
            self.assertEqual(self.errors, [])
            page.close()

    def test_a_verse_the_readers_bible_prints_elsewhere(self):
        """The 1909 Reina-Valera has no Jonah 1:17 (it is 2:1 there): the English is shown and named. The Chinese Bible joins Revelation 2:26-27: the joined verse is shown."""
        page = self.show(1280, "zh", "Rev.2.27")
        page.wait_for_selector(self.CARD)
        self.assertRegex(page.inner_text(".qt-c .qt-s:nth-child(2) .qt-t"), "[\u4e00-\u9fff]{8}")
        page.close()
        page = self.show(1280, "fr", "Mat.12.40")
        page.wait_for_selector(".qt-c .qt-s:nth-child(1) .qt-t p")
        self.assertIn("Jonah", page.inner_text(".qt-c .qt-s:nth-child(1) .qt-t"))
        self.assertIn("BSB", page.inner_text(".qt-c .qt-s:nth-child(1) .qt-t"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_a_verse_with_nothing_and_a_book_of_the_list(self):
        page = self.show(1280, "en", "Rut.1.1")
        page.wait_for_function("/name nothing/.test(document.querySelector('.qt').textContent)")
        page.click('.qt [data-qbook="Rom"] summary')
        page.wait_for_selector('.qt [data-qbook="Rom"] [data-qgo="Rom.1.17"]')
        page.click('.qt [data-qbook="Rom"] [data-qgo="Rom.1.17"]')
        page.wait_for_function("WS.state.book === 'Rom' && WS.state.v === 17")
        page.wait_for_selector(self.CARD)
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_passage_guide_lists_them(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.evaluate("WS.go('Isa', 53, 5); WS.ensurePanel('pguide').api.setActive()")
        page.wait_for_selector('.pg [data-pggo="1Pe.2.24"] .k-q')
        page.click('.pg [data-pg="quotes"]')
        page.wait_for_selector(self.CARD)
        self.assertEqual(self.errors, [])
        page.close()


for _name in [n for n in dir(tw.Page) if n.startswith("test_")]:
    setattr(Page, _name, None)

if __name__ == "__main__":
    unittest.main()
