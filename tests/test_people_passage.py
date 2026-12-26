"""People and places, the Passage guide and the bar of main tools (frontends/workspace/people.js, passage.js, quick.js).

The data tests need the workspace data with who/ in it (python3 scripts/workspace_people.py); the page tests also need Chromium.
"""
import json
import re
import unittest
from pathlib import Path

from tests import test_workspace as tw

ROOT = Path(__file__).resolve().parent.parent
WHO = ROOT / "frontends" / "workspace" / "data" / "who"
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
import workspace_people as wp  # noqa: E402

needs_who = unittest.skipUnless((WHO / "index.json").exists(), "no people data: python3 scripts/workspace_people.py")


def entity(i):
    return json.loads((WHO / "e" / (i[:3] + ".json")).read_text(encoding="utf8"))[i]


def named(book, ch, v):
    d = json.loads((WHO / "b" / (book + ".json")).read_text(encoding="utf8"))
    return {d["e"][e][0]: d["e"][e][6][f][1] for e, f in d["v"].get(str(ch), {}).get(str(v), [])}


class Names(unittest.TestCase):
    def test_a_name_is_cut_out_of_its_wording(self):
        for lang, said, want in (("en", "of Bethlehem,", "Bethlehem"), ("en", "David’s", "David"), ("en", "the king", ""), ("es", "de Belén", "Belén"),
                                 ("fr", "d’Éphrata", "Éphrata"), ("zh", "在伯利恒，", "伯利恒"), ("en", "But Jesus", "Jesus")):
            self.assertEqual(wp.clean(lang, said), want, said)

    def test_katakana_sounds_like_the_name(self):
        self.assertGreater(wp.alike("Bethlehem", "ベツレヘム"), 0.7)
        self.assertLess(wp.alike("Bethlehem", "ダビデ"), 0.5)


@needs_who
class Data(unittest.TestCase):
    def test_who_is_in_a_verse_and_in_every_language(self):
        got = named("Mat", 2, 1)
        self.assertEqual(got["H1035G"], {"en": "Bethlehem", "es": "Belén", "fr": "Bethléhem", "zh": "伯利恒", "ja": "ベツレヘム"})
        self.assertIn("H3389", got)

    def test_people_of_one_name_are_kept_apart(self):
        a, b = named("Act", 12, 12), named("Jhn", 11, 1)
        mary = [i for i in a if a[i]["en"] == "Mary"], [i for i in b if b[i]["en"] == "Mary"]
        self.assertEqual([len(x) for x in mary], [1, 1])
        self.assertNotEqual(*mary)

    def test_families_the_churches_read_in_different_ways_say_only_what_the_gospels_say(self):
        self.assertEqual({k: [x[0] for x in v] for k, v in entity("G3137G")["fam"].items()}, {"partners": ["G2501G"], "children": ["G2424G"]})
        self.assertEqual({k: [x[0] for x in v] for k, v in entity("G2424G")["fam"].items()}, {"parents": ["G3137G"]})
        for i in ("G2385I", "G2455I", "G2385H", "G0256"):
            self.assertNotIn("fam", entity(i), i)
        self.assertNotIn("tribe", entity("G3137G"))

    def test_no_prose_of_the_source_is_carried(self):
        """TIPNR's descriptions were adapted from a language model's output; only names, verses, links and closed words are used."""
        keys, roles, times = set(), set(), set()
        for p in (WHO / "e").glob("*.json"):
            for e in json.loads(p.read_text(encoding="utf8")).values():
                keys |= set(e)
                roles.add(e.get("role"))
                times.add(e.get("time"))
        self.assertEqual(keys, {"k", "n", "f", "o", "refs", "role", "time", "tribe", "fam", "at", "near", "people"} | ({"a"} if (WHO / "d").exists() else set()))
        js = (ROOT / "frontends" / "workspace" / "people.js").read_text(encoding="utf8")
        for word in (roles | times) - {None}:
            self.assertRegex(js, r"['\s{]%s'?: \{ en:" % re.escape(word), word)

    def test_every_verse_and_link_exists(self):
        m = tw.load("manifest.json")
        ids = {r[0] for r in json.loads((WHO / "index.json").read_text(encoding="utf8"))}
        for p in (WHO / "e").glob("*.json"):
            for i, e in json.loads(p.read_text(encoding="utf8")).items():
                self.assertIn(i, ids)
                self.assertEqual(e["n"], sum(len(v) for c in e["refs"].values() for v in c.values()), i)
                for b, chs in e["refs"].items():
                    for c, vs in chs.items():
                        self.assertLessEqual(max(vs), int(m["books"][b]["verses"][c]), (i, b, c))
                for rel in e.get("fam", {}).values():
                    self.assertTrue({x[0] for x in rel} <= ids, i)

    @unittest.skipUnless((WHO / "d").exists(), "no dictionary: python3 scripts/workspace_dictionary.py --fetch")
    def test_dictionary_articles_are_safe_named_and_leave_the_disputed_ones_out(self):
        import workspace_dictionary as wd
        self.assertIn("CC BY-SA 4.0", (WHO / "d" / "LICENCE.txt").read_text(encoding="utf8"))
        self.assertIn(wd.SOURCE["id"], {s["id"] for s in tw.load("manifest.json")["sources"]})
        titles, ids = set(), {r[0] for r in json.loads((WHO / "index.json").read_text(encoding="utf8"))}
        for p in (WHO / "d").glob("*.json"):
            a = json.loads(p.read_text(encoding="utf8"))
            titles.add(a["t"])
            self.assertEqual(set(re.findall(r"<(\w+)", a["h"])) - {"p", "ul", "ol", "li", "em", "strong", "blockquote", "h5", "h6", "button", "span"}, set(), a["t"])
            self.assertIsNone(re.search(r"\son\w+=|[\x01\x02]", a["h"]), a["t"])
            self.assertIsNone(wd.POINT_OUT.search(re.sub("<[^>]+>", "", a["h"])), a["t"])
            self.assertTrue(set(re.findall(r'data-who="([^"]+)"', a["h"])) <= ids, a["t"])
        self.assertEqual(titles & wd.LEFT_OUT, set())
        self.assertNotIn("a", entity("G3137G"))
        self.assertIn("Bethlehem", json.loads((WHO / "d" / (entity("H1035G")["a"] + ".json")).read_text(encoding="utf8"))["t"])

    def test_the_sources_name_it(self):
        self.assertTrue({"tipnr", "naturalearth"} <= {s["id"] for s in tw.load("manifest.json")["sources"]})


@needs_who
class Page(tw.Page):
    """Runs only the tests below, with the server and browser of tests/test_workspace.py."""

    def test_two_taps_from_the_start_to_the_guide_and_to_a_name(self):
        for width in (375, 1280):
            page = self.open(width, wait=".vs", layout=None, lang="en")
            page.wait_for_selector("#quick [data-quick=pguide]")
            page.click("#quick [data-quick=pguide]")
            page.wait_for_selector(".pg .pg-word")
            self.assertIn("John 1:1", page.inner_text(".pg h2"))
            page.evaluate("WS.go('Mat', 2, 1)")
            page.wait_for_selector(".pg [data-who=H1035G]")
            page.wait_for_selector(".pg svg.pp-map")
            self.assertIn("Bethlehem", page.get_attribute(".pg svg.pp-map", "aria-label"))
            page.click(".pg [data-who=H1035G]")
            page.wait_for_selector(".pp-name")
            self.assertEqual(page.inner_text(".pp-name"), "Bethlehem")
            self.assertTrue(page.evaluate("document.activeElement.matches('.pp-name')"))      # the keyboard and the screen reader are taken along
            page.click('.pp [data-goto="Mat.2.1"]')
            page.wait_for_function("WS.state.book === 'Mat' && WS.state.v === 1")
            self.assertTrue(page.evaluate("WS.dock.getPanel('bsb').api.isVisible"))
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            self.assertEqual(self.errors, [])
            page.close()

    def test_search_command_box_word_card_and_address_open_a_name(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.fill("#cmdBox", "Zerubbabel")
        page.press("#cmdBox", "Enter")
        page.wait_for_selector(".pp-name")
        self.assertEqual(page.inner_text(".pp-name"), "Zerubbabel")
        page.fill("#ppFind", "pontius")
        page.wait_for_selector(".pp-out [data-who]")
        self.assertIn("Pilate", page.inner_text(".pp-out"))
        page.evaluate("WS.go('Rut', 4, 17)")
        page.wait_for_selector('.jl[data-s^="H1732"]')
        page.click('.jl[data-s^="H1732"]')
        page.click(".wmenu .wm-who")
        page.wait_for_function("document.querySelector('.pp-name') && document.querySelector('.pp-name').textContent === 'David'")
        page.goto(self.url + "?who=H1035G&lang=es")
        page.wait_for_selector(".pp-name")
        self.assertEqual(page.inner_text(".pp-name"), "Belén")
        self.assertEqual(self.errors, [])

    def test_the_bar_in_every_language_fits_a_small_phone(self):
        for code in ("en", "ja", "es", "zh", "fr"):
            page = self.open(320, wait=".vs", layout=None, lang=code)
            page.wait_for_selector("#quick button")
            self.assertEqual(page.locator("#quick button").count(), 5)
            cut = page.eval_on_selector_all("#quick button span", "ns => ns.filter(n => n.scrollWidth > n.clientWidth + 1).map(n => n.textContent)")
            self.assertEqual(cut, [], code)
            self.assertGreaterEqual(page.evaluate("document.querySelector('#quick button').getBoundingClientRect().height"), 44)
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 320)
            page.click("#quick [data-quick=tools]")
            self.assertFalse(page.evaluate("document.getElementById('rail').hidden"))
            page.close()

    @unittest.skipUnless((WHO / "d").exists(), "no dictionary")
    def test_the_dictionary_article_opens_short_and_in_full(self):
        page = self.open(375, wait=".vs", layout=None, lang="en")
        page.evaluate("WS.who.show('H1035G')")
        page.wait_for_selector(".pp-dict:not([hidden]) > .btn")
        full = page.evaluate("document.querySelector('.pp-art').textContent.length")
        self.assertLess(len(page.inner_text(".pp-art")), full / 2)
        self.assertEqual(page.get_attribute(".pp-dict > .btn", "aria-expanded"), "false")
        page.click(".pp-dict > .btn")
        self.assertGreater(len(page.inner_text(".pp-art")), full * 0.9)
        page.click(".pp-art .lx-ref")
        page.wait_for_function("WS.state.book === 'Gen' && WS.state.ch === 35 && WS.state.v === 19")
        self.assertEqual(self.errors, [])

    def test_guide_words_open_the_study_of_that_word(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.wait_for_selector(".pg .pg-word")
        page.evaluate("WS.go('Jhn', 3, 16)")
        page.wait_for_selector('.pg [data-num="G2889"]')
        self.assertIn("world", page.inner_text('.pg [data-num="G2889"]'))
        page.click('.pg [data-num="G2889"]')
        self.lemma(page, "κόσμος")
        self.assertEqual(self.errors, [])


for _name in [n for n in dir(tw.Page) if n.startswith("test_")]:   # the inherited tests run in their own module
    setattr(Page, _name, None)


if __name__ == "__main__":
    unittest.main()
