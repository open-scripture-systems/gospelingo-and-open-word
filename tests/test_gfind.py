"""Find by grammar (frontends/workspace/gfind.js, scripts/workspace_gram.py). Needs data/gram (python3 scripts/workspace_gram.py)."""
import json
import unittest

from tests import test_workspace as tw

GRAM = tw.DATA / "gram"
needs = unittest.skipUnless((GRAM / "Jhn.json").exists(), "no grammar data: python3 scripts/workspace_gram.py")


@needs
class Data(unittest.TestCase):
    def test_john_3_16(self):
        g = json.loads((GRAM / "Jhn.json").read_text(encoding="utf8"))
        row = g["v"]["3"]["16"][0]
        self.assertEqual((g["s"][row[1]], g["m"][row[2]]), ("G0025", "V-AAI-3S"))
        self.assertEqual([[g["s"][a] for a, _ in p] for p in row[3:]], [["G2316"], ["G2889"], []])

    def test_words_of_each_bible_lead_to_the_greek(self):
        for lang, word, want in (("en", "world", "G2889"), ("es", "mundo", "G2889"), ("fr", "monde", "G2889"), ("zh", "上帝", "G2316"), ("en", "loved", "G0025")):
            self.assertEqual(json.loads((GRAM / f"words.{lang}.json").read_text(encoding="utf8"))[word][0][0], want, (lang, word))

    def test_every_row_points_at_a_word_of_the_text(self):
        for b in ("Jhn", "Rom", "Rev"):
            g = json.loads((GRAM / f"{b}.json").read_text(encoding="utf8"))
            for c, vs in g["v"].items():
                text = {x["v"]: {w["i"]: w for w in x["w"] if w.get("i")} for x in tw.load(f"t/grc/{b}/{c}.json")["verses"]}
                for v, rows in vs.items():
                    for r in rows:
                        self.assertEqual(text[int(v)][r[0]]["s"], g["s"][r[1]], (b, c, v))


@needs
class Page(tw.Page):
    def ask(self, page, **q):
        for k, v in q.items():
            sel = '.gf [data-q="%s"]' % k
            page.fill(sel, v) if k in ("who", "verb") else page.select_option(sel, v)
        page.click('.gf [type="submit"]')

    def test_finds_says_what_it_looks_for_and_marks_the_words(self):
        for width in (375, 1280):
            page = self.open(width, wait=".vs", layout=None, lang="en")
            page.evaluate("WS.ensurePanel('gfind').api.setActive()")
            page.wait_for_selector(".gf-form")
            self.ask(page, who="God", verb="love", when="aorist")
            page.wait_for_selector('.gf-r [data-to="Jhn.3.16"] mark')
            said = page.inner_text(".gf-l")
            self.assertIn("God is the one who acts", said)
            self.assertIn("aorist", said)
            marks = page.eval_on_selector_all('.gf-r [data-to="Jhn.3.16"] mark', "ns => ns.map(n => n.textContent)")
            self.assertTrue(any("God" in m for m in marks) and any("loved" in m for m in marks), marks)
            self.assertIn("aorist", page.inner_text('.gf-r [data-to="Jhn.3.16"] .gf-f'))
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            page.click('.gf-r [data-to="Jhn.3.16"]')
            page.wait_for_function("WS.state.book === 'Jhn' && WS.state.ch === 3 && WS.state.v === 16")
            self.assertEqual(self.errors, [])
            page.close()

    def test_nothing_found_names_the_condition_to_drop_and_an_unknown_word_is_named(self):
        page = self.open(1280, wait=".vs", layout=None, lang="en")
        page.evaluate("WS.ensurePanel('gfind').api.setActive()")
        page.wait_for_selector(".gf-form")
        self.ask(page, who="God", verb="love", how="imperative")
        page.wait_for_selector('.gf [data-drop="how"]')
        page.click('.gf [data-drop="how"]')
        page.wait_for_selector(".gf-r mark")
        self.ask(page, who="xylophone", verb="")
        page.wait_for_function("document.querySelector('.gf-out').textContent.includes('xylophone')")
        self.assertEqual(self.errors, [])

    def test_every_example_finds_something_in_every_language(self):
        for lang in ("en", "ja", "es", "zh", "fr"):
            page = self.open(1280, wait=".vs", layout=None, lang=lang)
            page.evaluate("WS.go('Jas', 1, 1)")
            page.evaluate("WS.ensurePanel('gfind').api.setActive()")
            page.wait_for_selector(".gf [data-try]")
            for n in range(4):
                page.click('.gf [data-try="%d"]' % n)
                page.wait_for_function("n => window.__n !== (document.querySelector('.gf-r') || {}) && document.querySelector('.gf-r li') && (window.__n = document.querySelector('.gf-r'))", arg=n)
                self.assertGreater(page.locator(".gf-r li").count(), 0, (lang, n))
            self.assertEqual(self.errors, [], lang)
            page.close()


for _name in [n for n in dir(tw.Page) if n.startswith("test_")]:
    setattr(Page, _name, None)

if __name__ == "__main__":
    unittest.main()
