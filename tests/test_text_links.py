"""Word links of the Chinese, French, Spanish and Urdu Bibles (scripts/text_links.py, data/text-links)."""
import functools
import http.server
import json
import re
import sys
import threading
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import text_links as tl  # noqa: E402

SITE = ROOT / "frontends" / "workspace"
DATA = SITE / "data"


class Files(unittest.TestCase):
    def test_the_files_are_whole(self):
        tl.check()

    def test_no_link_in_a_chapter_whose_text_differs(self):
        self.assertFalse([r for r in tl.read("cmn") if r.startswith(("Luk.9.", "Jhn.12.", "1Sa.25."))])
        self.assertFalse([r for r in tl.read("spa") if r.startswith(("Psa.22.", "Jhn.11."))])

    def test_a_changed_verse_or_original_changes_the_pin(self):
        self.assertNotEqual(tl.pin("神爱世人", ["a", "b"]), tl.pin("神愛世人", ["a", "b"]))
        self.assertNotEqual(tl.pin("神爱世人", ["a", "b"]), tl.pin("神爱世人", ["a", "c"]))

    def test_greek_words_are_found_by_their_letters_not_their_number(self):
        """The two editions count differently: an article more on one side must not move every later link by one."""
        entry = {"tokens": [["1", "3588", 0, 0], ["2", "2316", 1, 1], ["3", "3056", 1, 2]], "unit_token": [0, 1, 2]}
        units = [["particle", "ὁ"], ["stem", "θεός"], ["stem", "λόγος"]]
        words = [{"n": 4, "s": "G2316", "t": "θεὸς"}, {"n": 7, "s": "G3056", "t": "λόγος,"}]
        self.assertEqual(tl.originals(entry, units, words, True), {1: 4, 2: 7})

    def test_hebrew_words_are_found_by_strongs_number_in_order(self):
        entry = {"tokens": [["1", "0871a", 0, 0], ["2", "7225", 1, 1], ["3", "1254", 1, 2]], "unit_token": [0, 1, 2]}
        words = [{"n": 1, "s": "H7225G", "t": "x"}, {"n": 2, "s": "H1254A", "t": "y"}]
        self.assertEqual(tl.originals(entry, None, words, False), {1: 1, 2: 2})


def shown(tid, ref, strong):
    """What the links of a verse mark for one Greek or Hebrew word (its Strong's number), and the verse of the original they open."""
    book, ch, v = ref.split(".")
    _, text, words = tl.chapter(tid, book, int(ch), DATA)
    at = tl.elsewhere(tid).get(ref, int(v))
    strongs = {w["n"]: tl.number(w["s"]) for w in words[at]}
    plain = tl.bare if tid == "urd" else str   # the Urdu text carries vowel marks, the words here do not
    return [plain("…".join(text[int(v)][a:b] for a, b in sp)) for i, sp in tl.read(tid).get(ref, ("", []))[1] if strongs[i] == strong], at


@unittest.skipUnless((DATA / "t" / "fra").is_dir() and (DATA / "t" / "urd").is_dir(), "the workspace texts are not built")
class FrenchAndUrdu(unittest.TestCase):
    """The fault classes the Chinese links taught (2026-12-24), written before the code."""
    def test_no_link_says_the_opposite_of_its_word(self):
        """The original word says no itself, the translation says it with a separate "not": the other half alone is the opposite."""
        for tid, ref, strong, half in (
                ("fra", "Mrk.16.11", 569, "crurent"), ("fra", "Luk.3.17", 762, "éteint"), ("fra", "Tit.3.14", 175, "fruits"),
                ("fra", "1Pe.3.1", 544, "obéissent"), ("fra", "Mrk.14.58", 886, "main"), ("fra", "Col.2.11", 886, "main"),
                ("fra", "Luk.20.28", 815, "enfants"), ("fra", "2Co.7.10", 278, "repent"), ("fra", "1Co.11.13", 177, "voilée"),
                ("fra", "Exo.6.30", 6189, "facile"), ("fra", "Isa.47.8", 7908, "enfants"),
                ("urd", "Act.28.24", 569, "یقین"), ("urd", "Luk.3.17", 762, "بجھتی"), ("urd", "Rom.10.3", 50, "واقف"),
                ("urd", "Rom.2.1", 379, "عذر"), ("urd", "1Ti.3.3", 866, "زر"),
                # the "not" of the original is inside the word of the translation (the Chinese 避免 on "blame", 2Co 6:3)
                ("fra", "Dan.6.15", 8133, "irrévocable"), ("fra", "Act.5.40", 3853, "défendirent"), ("fra", "Psa.103.9", 5331, "cesse"),
                ("urd", "Lev.26.21", 14, "انکار"), ("urd", "Ezk.18.29", 8505, "ناراست"),
                # the other half of the word stands outside the link
                ("fra", "Num.12.12", 4191, "mort"), ("fra", "Jhn.20.16", 3004, "dire")):
            with self.subTest(tid=tid, ref=ref):
                self.assertNotIn(half, shown(tid, ref, strong)[0])

    def test_urdu_be_stays_with_its_word(self):
        """بے (without) is written apart but is the first half of the word: فائدہ alone is "use", بے فائدہ is "in vain"."""
        for ref, strong, half in (("1Co.15.58", 2756, "فائدہ"), ("Mat.27.24", 121, "قصور"), ("2Pe.2.5", 765, "دین"), ("Jhn.8.49", 818, "عزتی"),
                                  ("Job.8.20", 8535, "قصور"), ("Lam.2.17", 2550, "رحمی"), ("Lev.20.20", 6172, "بستری")):
            with self.subTest(ref=ref):
                for w in shown("urd", ref, strong)[0]:
                    self.assertFalse(w.split()[0] == half, w)

    def test_french_compounds_are_not_cut_at_the_hyphen(self):
        """Tout-Puissant is one word for שַׁדַּי; "puissant" alone is another. A verb and its pronoun (Lève-toi) are two."""
        for ref, strong, word in (("Gen.17.1", 7706, "tout-puissant"), ("Rev.1.8", 3841, "Tout-Puissant"), ("Dan.3.30", 5665, "Abed-Nego"),
                                  ("Sng.1.14", 5872, "En-Guédi"), ("1Th.1.4", 25, "bien-aimés"),
                                  ("Jon.1.2", 6965, "Lève"), ("Jhn.17.3", 5547, "Christ")):
            with self.subTest(ref=ref):
                self.assertIn(word, shown("fra", ref, strong)[0])

    def test_words_that_say_no_themselves_stay(self):
        for tid, ref, strong, word in (("fra", "Jhn.20.27", 571, "incrédule"), ("fra", "1Co.6.9", 94, "injustes"),
                                       ("urd", "Rom.11.23", 570, "بےاعتقادی"), ("urd", "Psa.92.15", 5766, "ناراستی")):
            with self.subTest(tid=tid, ref=ref):
                self.assertIn(word, shown(tid, ref, strong)[0])

    def test_a_not_beside_a_plain_verb_costs_no_link(self):
        """In "nous ne boirons pas" the verb is "drink" and stays linked; the ne and the pas are not in its link."""
        self.assertEqual(shown("fra", "Num.21.22", 8354)[0], ["boirons"])
        self.assertEqual(shown("fra", "Jhn.10.35", 1410)[0], ["peut"])

    def test_a_psalm_counted_with_its_title_opens_the_right_hebrew_verse(self):
        self.assertEqual(tl.elsewhere("fra")["Psa.51.3"], 1)
        self.assertNotIn("Psa.51.1", tl.read("fra"))   # the title has no number of its own in the Hebrew's English numbers
        self.assertEqual(shown("fra", "Psa.51.12", 1254), (["Crée"], 10))
        self.assertEqual(tl.elsewhere("urd"), {})
        self.assertEqual(tl.elsewhere("spa"), {})

    def test_urdu_vowel_marks_stay_in_the_link(self):
        """The dataset writes Urdu without vowel marks. A link must not begin or end inside a letter and its mark."""
        for ref, (_, links) in tl.read("urd").items():
            book, ch, v = ref.split(".")
            if ch != "1":
                continue
            t = json.loads((DATA / "t" / "urd" / book / f"{ch}.json").read_text(encoding="utf-8"))["v"][v]
            for _, sp in links:
                for a, b in sp:
                    self.assertFalse(unicodedata.category(t[a]) == "Mn" or (b < len(t) and unicodedata.category(t[b]) == "Mn"), (ref, t[a:b]))

    def test_known_words(self):
        for tid, ref, strong, word in (("fra", "Jhn.3.16", 25, "aimé"), ("fra", "Jhn.3.16", 2889, "monde"), ("fra", "Gen.1.1", 1254, "créa"),
                                       ("fra", "Jhn.3.19", 5457, "lumière"), ("urd", "Jhn.3.16", 2316, "خدا"), ("urd", "Gen.1.1", 430, "خدا")):
            with self.subTest(tid=tid, ref=ref, word=word):
                self.assertIn(word, shown(tid, ref, strong)[0])


@unittest.skipUnless((DATA / "links" / "spa").is_dir(), "the workspace data is not built")
class Built(unittest.TestCase):
    def word(self, tid, book, ch, v, says):
        """The Strong's numbers the page opens for the words `says` of a verse."""
        t = json.loads((DATA / "t" / tid / book / f"{ch}.json").read_text(encoding="utf-8"))["v"][str(v)]
        ls = json.loads((DATA / "links" / tid / book / f"{ch}.json").read_text(encoding="utf-8"))["verses"][str(v)]
        return [l["s"][0] for l in ls if "".join(t[a:b] for a, b in l["sp"]) == says]

    def test_known_words(self):
        for tid, book, ch, v, says, strong in (("spa", "Jhn", 3, 16, "amó", "G0025"), ("spa", "Jhn", 3, 16, "mundo", "G2889"),
                                               ("cmn", "Jhn", 3, 16, "神", "G2316"), ("cmn", "Jhn", 3, 16, "爱", "G0025"),
                                               ("ccb", "Jhn", 3, 16, "上帝", "G2316"), ("pdt", "Jhn", 3, 16, "amó", "G0025"),
                                               ("ccb", "Gen", 1, 1, "创造", "H1254A"), ("pdt", "Gen", 1, 1, "creó", "H1254A"),
                                               ("spa", "Gen", 1, 1, "crió", "H1254A"), ("cmn", "Gen", 1, 1, "神", "H0430G")):
            self.assertEqual(self.word(tid, book, ch, v, says), [strong], (tid, book, says))

    def test_every_chapter_has_a_file_and_no_verse_went_stale(self):
        m = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        for tid in tl.TEXTS:
            self.assertEqual(m["texts"][tid]["links"], {"path": f"links/{tid}/", "to": ["grc", "hbo"]})
            chapters = {p.relative_to(DATA / "t" / tid) for p in (DATA / "t" / tid).glob("*/*.json")}
            self.assertEqual(chapters, {p.relative_to(DATA / "links" / tid) for p in (DATA / "links" / tid).glob("*/*.json")})
            self.assertEqual(m["stats"]["text_links"][tid], sum(len(l) for _, l in tl.read(tid).values()))


@unittest.skipUnless((DATA / "links" / "fra").is_dir(), "the workspace data is not built")
class Page(unittest.TestCase):
    """A French Psalm counts its title as a verse, so its verse 12 is Hebrew verse 10."""
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("needs Playwright")

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        try:
            cls.browser = cls.pw.chromium.launch(args=["--mute-audio"])
        except Exception:   # the browser of another Playwright version is on this machine
            shells = sorted(Path.home().glob("Library/Caches/ms-playwright/chromium_headless_shell-*/*/*headless*shell"))
            if not shells:
                raise unittest.SkipTest("no browser")
            cls.browser = cls.pw.chromium.launch(executable_path=str(shells[-1]), args=["--mute-audio"])
        cls.addClassCleanup(cls.browser.close)

    def test_a_tap_opens_the_hebrew_verse_and_the_reader_stays_on_the_french_one(self):
        for width in (375, 1440):
            with self.subTest(width=width):
                page = self.browser.new_page(viewport={"width": width, "height": 850})
                page.goto(f"http://127.0.0.1:{self.server.server_port}/?ref=Psa.51.12&lang=fr&links=1")
                word = page.locator('[data-verse="12"] .jl', has_text="Crée")
                word.wait_for(timeout=60000)
                self.assertEqual((word.get_attribute("data-v"), word.get_attribute("data-at"), word.get_attribute("data-s")), ("10", "12", "H1254A"))
                word.click()
                page.wait_for_timeout(500)
                self.assertIn("51.12", page.url)
                if width == 375:
                    self.assertIn("51:12", page.inner_text(".wmenu .wm-h"))
                    self.assertIn("cur", page.locator('[data-text="fra"][data-verse="12"]').first.get_attribute("class"))
                else:   # Hebrew Word Study opens in front of the French text; in the Hebrew tile the word itself is marked, in its own verse 10, with the French word under it
                    self.assertIn("Crée", page.inner_text('.hb-v[data-verse="10"] .hw.hit'))
                    self.assertEqual(page.eval_on_selector_all(".hb-v.cur", "ns => ns.map(n => n.dataset.verse)"), ["10"])
                page.close()


if __name__ == "__main__":
    unittest.main()
