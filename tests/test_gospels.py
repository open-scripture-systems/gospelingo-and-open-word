"""The Gospels side by side (frontends/workspace/gospels.js, scripts/workspace_gospels.py). Needs data/gospels (python3 scripts/workspace_gospels.py)."""
import json
import unittest

from tests import test_workspace as tw

GOSPELS = tw.DATA / "gospels" / "gospels.json"
needs = unittest.skipUnless(GOSPELS.exists(), "no data: python3 scripts/workspace_gospels.py")
FOUR = ("Mat", "Mrk", "Luk", "Jhn")


@needs
class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads(GOSPELS.read_text(encoding="utf8"))["sections"]
        cls.books = tw.load("manifest.json")["books"]

    def test_the_feeding_of_the_five_thousand_stands_in_all_four(self):
        for start, others in ((["Mat", 14, 13], {"Mrk", "Luk", "Jhn"}), (["Jhn", 6, 1], {"Mat", "Mrk", "Luk"})):
            row = next(r for r in self.rows if r[:3] == start)
            self.assertEqual({p[0] for p in row[6]}, others)
        self.assertIn(["Isa", 40, 1, 40, 5], next(r for r in self.rows if r[:3] == ["Mat", 3, 1])[7])

    def test_the_sections_cover_every_verse_once(self):
        """From the first heading of a Gospel to its end, each verse is in one section."""
        for b in FOUR:
            rows = [r for r in self.rows if r[0] == b]
            at = tuple(rows[0][1:3])
            self.assertEqual(at, (1, 1), b)
            for r in rows:
                self.assertEqual(tuple(r[1:3]), at, r)
                self.assertGreaterEqual((r[3], r[4]), (r[1], r[2]), r)
                at = (r[3], r[4] + 1) if r[4] < self.books[b]["verses"][str(r[3])] else (r[3] + 1, 1)
            self.assertEqual(at, (self.books[b]["chapters"] + 1, 1), b)

    def test_every_place_is_in_the_bible(self):
        for r in self.rows:
            for b, c, v, c2, v2 in r[6] + r[7]:
                self.assertLessEqual(v, self.books[b]["verses"][str(c)], r)
                self.assertLessEqual(v2, self.books[b]["verses"][str(c2)], r)
                self.assertLessEqual((c, v), (c2, v2), r)

    def test_ubs_groups_and_the_headings_of_other_bibles(self):
        same = json.loads((tw.DATA / "quotes" / "gospels.json").read_text(encoding="utf8"))
        self.assertTrue(any(["Mat", 7, 8, 8] in g and ["Luk", 11, 10, 10] in g for g in same))
        self.assertTrue(all(len(g) > 1 and all(p[0] in FOUR for p in g) for g in same))
        for tid, want in (("pdt", "Bautismo de Jesús"), ("ccb", "耶稣受洗")):
            heads = json.loads((tw.DATA / "gospels" / f"heads.{tid}.json").read_text(encoding="utf8"))
            self.assertIn([1, 9, want], heads["Mrk"])
            for b in FOUR:
                for _, _, t in heads[b]:
                    self.assertNotRegex(t, r"[\\|]", (tid, b))


@needs
class Page(tw.Page):
    def show(self, width, lang, ref):
        page = self.open(width, wait=".vs", layout=None, lang=lang)
        page.evaluate("p => { WS.go(p[0], +p[1], +p[2]); WS.ensurePanel('gospels').api.setActive(); }", ref.split("."))
        page.wait_for_selector(".gs h2")
        return page

    SEEN = "[...document.querySelectorAll('.gs-c')].filter(n => n.offsetParent).map(n => n.dataset.b)"

    def test_two_columns_on_a_phone_and_the_reader_picks_the_other(self):
        page = self.show(375, "en", "Mrk.6.41")
        page.wait_for_selector(".gs-c p.on")
        self.assertEqual(page.evaluate(self.SEEN), ["Mat", "Mrk"])
        page.click('.gs [data-beside="Jhn"]')
        self.assertEqual(page.evaluate(self.SEEN), ["Mrk", "Jhn"])
        self.assertEqual(page.get_attribute('.gs [data-beside="Jhn"]', "aria-pressed"), "true")
        self.assertIn("41", page.inner_text(".gs-c p.on"))
        self.assertTrue(page.locator('.gs-c[data-b="Mat"] p.like [data-ggo="Mat.14.19"]').count())
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 375)
        page.locator('.gs-c [data-ggo="Jhn.6.11"]').focus()
        page.keyboard.press("Enter")                          # a verse of the other column: the two columns stay, the verse goes along
        page.wait_for_function("WS.state.book === 'Jhn' && WS.state.v === 11 && document.querySelector('.gs-c.base p.on')")
        self.assertEqual(page.evaluate(self.SEEN), ["Mrk", "Jhn"])
        self.assertEqual(page.evaluate("document.activeElement.dataset.ggo"), "Jhn.6.11")
        self.assertEqual(self.errors, [])
        page.close()

    def test_all_four_on_a_wide_tile(self):
        page = self.show(1280, "en", "Mat.3.16")
        page.evaluate("WS.ensurePanel('gospels').api.maximize()")
        page.wait_for_function("(%s).length === 4" % self.SEEN)
        self.assertFalse(page.is_visible(".gs-pick"))
        self.assertIn("The Baptism of Jesus", page.inner_text(".gs-t"))
        self.assertEqual(self.errors, [])
        page.close()

    def test_a_passage_only_john_has_and_a_book_outside_the_gospels(self):
        page = self.show(1280, "en", "Jhn.2.3")
        page.wait_for_function("/names no passage of another Gospel/.test(document.querySelector('.gs').textContent)")
        self.assertEqual(page.locator(".gs-c").count(), 0)
        page.evaluate("WS.go('Rom', 1, 1)")
        page.wait_for_function("/Choose a passage/.test(document.querySelector('.gs').textContent)")
        page.click('.gs [data-gbook="Luk"] summary')
        page.click('.gs [data-ggo="Luk.15.1"]')
        page.wait_for_selector('.gs-c[data-b="Mat"]')
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_heading_is_the_readers_own_bibles_when_it_prints_one(self):
        for lang, title, said in (("es", "Bautismo de Jesús", "es"), ("zh", "耶稣受洗", "zh"), ("ja", "The Mission of John the Baptist", "en")):
            page = self.show(1280, lang, "Mrk.1.1" if lang == "ja" else "Mat.3.13")
            page.wait_for_selector(".gs-t")
            self.assertIn(title, page.inner_text(".gs-t"), lang)
            self.assertTrue(page.get_attribute(".gs-t span", "lang").startswith(said))
            self.assertEqual(self.errors, [])
            page.close()

    def test_the_passage_guide_lists_the_other_gospels(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.evaluate("WS.go('Luk', 9, 14); WS.ensurePanel('pguide').api.setActive()")
        page.wait_for_selector('.pg [data-pggo="Mrk.6.30"]')
        page.click('.pg [data-pg="gospels"]')
        page.wait_for_selector(".gs-c p.on")
        self.assertEqual(self.errors, [])
        page.close()


for _name in [n for n in dir(tw.Page) if n.startswith("test_")]:
    setattr(Page, _name, None)

if __name__ == "__main__":
    unittest.main()
