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
        self.assertEqual(keys, {"k", "n", "f", "o", "refs", "role", "time", "tribe", "fam", "at", "near", "people"})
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

    def test_nothing_is_said_that_the_verses_do_not_say(self):
        """What an independent reader found on 2026-12-26."""
        def entry(i):
            return tw.load(f"who/e/{i[:3]}.json")[i]
        for i in ("H1683G", "G3138", "G2385I", "G2455I", "G4613H", "G2500G"):   # Rebekah's nurse, Mark, the Lord's brothers
            self.assertNotIn("role", entry(i), i)
            self.assertNotIn("tribe", entry(i), i)
        for i in ("G2264I", "G0067"):                                    # "King Herod", "King Agrippa": Act 12:1; 25:13
            self.assertEqual(entry(i)["role"], "King")
        self.assertNotIn("Berechiah", [f[1]["en"] for f in entry("H3077H")["f"]])
        self.assertNotIn("tribe", entry("G2491G"))                       # John the Baptist: a priest's son
        self.assertNotIn("siblings", entry("G0921G").get("fam", {}))      # Barnabas and Mark are cousins, Col 4:10
        self.assertEqual(entry("G0921G")["role"], "Levite")              # Act 4:36 says it
        self.assertEqual(entry("G2491H")["role"], "Apostle")
        for old, parts in wp.SPLIT.items():                              # each name on a page of its own, no verse twice
            seen = []
            for i in [old] + [n for n, _ in parts]:
                e = entry(i)
                self.assertTrue(e["refs"], i)
                seen += [(b, c, v, f[0]) for b, cs in e["refs"].items() for c, vs in cs.items() for v in vs for f in e["f"][:1]]
            self.assertEqual(len(seen), len(set(seen)), old)
        self.assertEqual([f[1]["en"] for f in entry("G0256")["f"]], ["Alphaeus"])
        self.assertNotIn("Ramah", [f[1]["en"] for f in entry("H4709G")["f"]])
        self.assertNotIn("Mat", entry("H2148w")["refs"])

    def test_a_japanese_name_is_the_persons_own(self):
        """Names that stand in the same few verses were mixed up, and differently in each build (2026-12-26): Agur was ウカル, his neighbor."""
        own = {"H0094": "アグル", "H0401": "ウカル", "H0005": "アバグタ", "H0903": "ビグタ", "H2262": "ハバツィンヤ", "H2359": "フリ", "H3386": "ヤロア",
               "H5910": "アッコ", "H2462": "ヘルバ", "H4313": "ヤルコン", "H7542": "ラコン", "H6837": "ツィフィオン", "H6547G": "ファラオ"}
        self.assertEqual({k: entity(k)["f"][0][1].get("ja") for k in own}, own)
        for k, not_his in (("H5489", "ディザハブ"), ("H2700", "アルモダド"), ("H1298", "ビルシャ"), ("H0911", "アビテ")):
            self.assertNotEqual(entity(k)["f"][0][1].get("ja"), not_his, k)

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

    def test_a_name_with_two_owners_and_a_word_two_people_share(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        who = lambda q: page.evaluate("q => WS.who.exact(q)", q)
        self.assertEqual(who("Rahab"), "H7343")
        self.assertNotEqual(who("Ham"), who("Egypt"))
        self.assertIsNone(page.evaluate("WS.who.named('Act', 1, 13, 'G2385')"))   # three men called James
        self.assertEqual(page.evaluate("WS.who.named('Act', 1, 13, 'G4074').then(x => x.id)"), "G4074G")
        page.close()

    def test_back_leads_to_the_person_and_then_to_the_passage(self):
        for width in (375, 1280):
            page = self.open(width, wait=".vs", layout=None, lang="en")
            page.evaluate("WS.go('Mat', 1, 16)")
            page.evaluate("WS.who.show('G2501G')")
            page.wait_for_selector(".pp-name")
            page.click('.pp [data-goto="Mat.1.20"]')                    # the same chapter
            page.wait_for_function("WS.state.v === 20")
            page.wait_for_function("document.activeElement !== document.body && !document.activeElement.closest('.pp')")
            page.go_back()
            page.wait_for_function("WS.state.v === 16 && WS.who.now() === 'G2501G'")
            page.go_back()
            page.wait_for_function("WS.state.book === 'Mat' && !WS.who.now()")
            self.assertTrue(page.evaluate("WS.dock.panels.some(p => WS.isBible(p.id) && p.api.isVisible)"))
            page.evaluate("WS.who.show('G2501G')")
            page.wait_for_selector(".pp-name")
            page.eval_on_selector_all('.pp details', 'ds => ds.forEach(d => { d.open = true; })')
            page.click('.pp [data-goto="Luk.2.4"]')
            page.wait_for_function("WS.state.book === 'Luk'")
            if width == 375:
                page.click("#quick [data-quick=people]")                # one tap leads back to the same person
                page.wait_for_function("WS.who.now() === 'G2501G'")
            self.assertEqual(self.errors, [])
            page.close()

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
