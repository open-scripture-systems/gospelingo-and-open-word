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

    def test_no_page_says_a_linked_bible_has_no_links(self):
        # the French Bible got its links and its note still said "Its words have no links" (seen on staging, 2026-12-24)
        import build_workspace as bw
        for t in ["jpnm", *tl.TEXTS]:
            self.assertNotIn("no links", bw.TEXTS[t]["note"]["en"], t)
            self.assertNotIn("対応はありません", bw.TEXTS[t]["note"]["ja"], t)
        page = (ROOT / "frontends" / "home" / "sources.html").read_text(encoding="utf-8")
        part = page[page.index("Louis Segond 1910 (French)"):]
        self.assertNotIn("no links", part[:part.index("</li>")])
        part = page[page.index("<h3>Freedom Bible (Japanese)"):]
        self.assertNotIn("no links", part[:part.index("</li>")])

    def test_no_link_in_a_chapter_whose_text_is_not_proved(self):
        self.assertFalse([r for r in tl.read("cmn") if r.startswith(("2Sa.19.", "Jhn.18."))])

    def test_every_other_chapter_has_links(self):
        # 109 chapters of the six texts had none, because a word or a heading differs from the text that was linked (2026-12-26)
        for tid in tl.TEXTS:
            self.assertEqual(len({r.rsplit(".", 1)[0] for r in tl.read(tid)}), 1187 if tid == "cmn" else 1189, tid)

    def test_a_heading_inside_a_verse_holds_no_link(self):
        # Luk 9:43 of the Union Version was linked with a heading in its middle: the words after it have moved
        if not (DATA / "t" / "cmn").is_dir():
            self.skipTest("the workspace data is not built")
        text, links = tl.chapter("cmn", "Luk", 9)[1][43], tl.read("cmn")["Luk.9.43"][1]
        shown = ["".join(text[a:b] for a, b in sp) for _, sp in links]
        self.assertIn("神", shown)
        self.assertIn("做", shown)

    def test_a_word_that_differs_loses_its_link_and_the_others_move(self):
        old, new = "un songe Il ditl eau vive".split(), "un songe Il dit l eau vive".split()
        self.assertEqual(tl.carried(old, new), {0: 0, 1: 1, 2: 2, 4: 5, 5: 6})
        heading = "leur dit Mission des douze Il parcourait".split()
        self.assertEqual(tl.carried(heading, "leur dit Il parcourait".split()), {0: 0, 1: 1, 5: 2, 6: 3})

    def test_a_changed_verse_or_original_changes_the_pin(self):
        self.assertNotEqual(tl.pin("神爱世人", ["a", "b"]), tl.pin("神愛世人", ["a", "b"]))
        self.assertNotEqual(tl.pin("神爱世人", ["a", "b"]), tl.pin("神爱世人", ["a", "c"]))

    def row(self, text, p, raw, says_no, lexeme, has_no=True, no_before=True, src="grc"):
        """One kept link of a Chinese verse, one character a word."""
        return {"ref": "x", "text": text, "off": [[i, i + 1] for i in range(len(text))], "p": p, "raw": raw, "says_no": set(says_no),
                "is_no": False, "has_no": has_no, "no_before": no_before, "lexeme": lexeme, "src": src, "says": "".join(text[q] for q in p)}

    def test_the_not_of_another_word_leaves_a_chinese_link(self):
        """Jhn 10:35: 不 is οὐ, 能 is δύναται; a tap on 不能 must not open "is able"."""
        rows = [self.row("经上的话是不能废的", [5, 6], [6], [5], "1410")] + [self.row("能", [0], [0], [], "1410", False, False)] * 2
        links, repaired, dropped = tl.positive("cmn", rows, rows)
        self.assertEqual(([r["p"] for r in links], len(repaired), dropped), ([[6], [0], [0]], 1, []))

    def test_a_broken_half_is_left_out(self):
        """不住地 is "without stopping"; 住地 alone reads as "dwelling place", and the text never uses it for παύομαι."""
        rows = [self.row("不住地教训人", [0, 1, 2], [1, 2], [0], "3973")]
        self.assertEqual(tl.positive("cmn", rows, rows)[0], [])

    def test_a_not_that_the_dataset_missed_is_left_out(self):
        """Rom 8:39: the dataset has not linked 不 to οὔτε, and the pair 不能 stands with a "not" in nearly every verse."""
        rows = [self.row("都不能叫我们", [1, 2], [1, 2], [], "1410", no_before=False)]
        self.assertEqual(tl.positive("cmn", rows, rows)[0], [])

    def test_you_shall_not_loses_its_may_too(self):
        rows = [self.row("不可奸淫", [0, 1, 2, 3], [1, 2, 3], [0], "3431")] + [self.row("奸淫", [0, 1], [0, 1], [], "3431", False, False)] * 2
        self.assertEqual([r["p"] for r in tl.positive("cmn", rows, rows)[0]][0], [2, 3])

    def test_a_word_that_says_no_itself_stays_whole(self):
        """ἀδικία is 不义 in verses with no "not" at all, so 不 is its own."""
        alone = [self.row("不义", [0, 1], [0, 1], [], "0093", has_no=False, no_before=False) for _ in range(2)]
        rows = alone + [self.row("没有不义", [2, 3], [2, 3], [2], "0093")]
        links, repaired, dropped = tl.positive("cmn", rows, rows)
        self.assertEqual((links, repaired, dropped), (rows, [], []))

    def test_a_link_with_nothing_sure_left_is_left_out(self):
        rows = [self.row("没有", [0, 1], [0, 1], [0], "2192")]
        self.assertEqual(tl.positive("cmn", rows, rows)[0], [])

    def test_only_chinese_is_touched(self):
        rows = [self.row("不能", [0, 1], [1], [0], "1410")]
        self.assertEqual(tl.positive("spa", rows, rows), (rows, [], []))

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
class FreedomBible(unittest.TestCase):
    """The Japanese links of scripts/jpnm_links.py: every chapter but the four that have none, and the words they show."""

    def test_the_chapters_with_links(self):
        chapters = {r.rsplit(".", 1)[0] for r in tl.read("jpnm")}
        self.assertEqual(len(chapters), 1185)
        self.assertFalse(chapters & {"Mrk.1", "Phm.1", "2Jn.1", "3Jn.1"})

    def test_a_verse_is_found_in_the_text_on_the_page(self):
        import jpnm_links as jl
        page = {12: "あいさつを しなさい。 すべての聖徒たちが、あいさつを送ります。", 13: "恵みがありますように。"}
        self.assertEqual(jl.place("あいさつをしなさい。\n", 13, 12, page), (12, 0))
        self.assertEqual(jl.place("恵みが ありますように。", 13, 14, page), (13, 0))
        self.assertIsNone(jl.place("別の本文です。", 13, 12, page))

    def test_known_words(self):
        for ref, strong, says in (("Gen.1.1", 7225, "初め"), ("Gen.1.1", 430, "神"), ("Psa.23.1", 7462, "羊飼い"), ("Jhn.3.16", 25, "愛"),
                                  ("2Co.13.13", 5485, "恵み")):
            with self.subTest(ref=ref, strong=strong):
                self.assertTrue(any(says in w for w in shown("jpnm", ref, strong)[0]), shown("jpnm", ref, strong))

    def test_a_stretch_is_not_cut_and_holds_no_other_word(self):
        import jpnm_links as jl
        for text, stretch, taken, word, near, want in (
                ("全イスラエルが聞いて", (0, 6), set(), 3478, {3605, 3478}, "イスラエル"), ("全能者は", (0, 3), set(), 7706, {7706}, "全能者"),
                ("全焼のささげ物を", (0, 7), set(), 5930, {3605, 5930}, "全焼のささげ物"), ("らくだと", (0, 2), set(), 1581, {1581}, "らくだ"),
                ("行かなければ", (0, 5), set(), 1980, {3808}, "行かなければ"), ("このことを", (0, 2), set(), 3778, {1223}, None),
                ("このことを", (0, 2), set(), 3778, {3588}, "この")):
            with self.subTest(text=text):
                got = jl.neat(text, *stretch, taken, word, near)
                self.assertEqual(got and text[got[0]:got[1]], want)

    def test_the_faults_the_readers_found_are_gone(self):
        for ref, strong, says in (("1Sa.27.9", 1581, "らくだ"), ("2Sa.3.21", 3478, "イスラエル"), ("Deu.21.21", 3478, "イスラエル")):
            with self.subTest(ref=ref):
                self.assertIn(says, shown("jpnm", ref, strong)[0])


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

    def test_a_tap_on_cannot_does_not_open_is_able(self):
        """Jhn 10:35, 经上的话是不能废的: the 不 is οὐ's, and no link holds it together with δύναται."""
        for tid in ("cmn", "ccb"):
            self.assertEqual(self.word(tid, "Jhn", 10, 35, "不能"), [], tid)
        self.assertEqual(self.word("cmn", "Jhn", 10, 35, "能"), ["G1410"])

    def shown(self, tid, ref):
        """{Strong's number: [what its links hold]} of one verse."""
        book, ch, v = ref.split(".")
        t = json.loads((DATA / "t" / tid / book / f"{ch}.json").read_text(encoding="utf-8"))["v"][v]
        out = {}
        for l in json.loads((DATA / "links" / tid / book / f"{ch}.json").read_text(encoding="utf-8"))["verses"].get(v, []):
            out.setdefault(int(l["s"][0][1:5]), []).append("…".join(t[a:b] for a, b in l["sp"]))
        return out

    def test_what_the_reader_of_the_repair_found(self):
        """private reading of 2026-12-24: (text, verse, Strong's number, what must not stand there). A link may be missing; it may not
        say the opposite, hold a broken half, or open "found" on the word for "seek"."""
        for tid, ref, strong, wrong in (
                # A. the word says no itself and was cut
                ("ccb", "Jer.3.10", 901, "贞"), ("ccb", "Job.21.4", 7114, "耐烦"), ("ccb", "Deu.10.16", 7185, "顽固…化"),
                # B. a broken half
                ("cmn", "Act.5.42", 3973, "住地"), ("cmn", "Act.6.13", 3973, "住地"), ("cmn", "Act.20.31", 3973, "住地"),
                ("cmn", "Eph.1.16", 3973, "住地"), ("cmn", "Col.1.9", 3973, "住地"), ("cmn", "Neh.9.20", 4513, "尝"),
                ("cmn", "Psa.21.2", 4513, "尝"), ("cmn", "Psa.84.11", 4513, "尝"), ("ccb", "1Co.7.4", 1850, "权支配"),
                ("cmn", "Job.28.16", 5541, "足与较量"), ("cmn", "Job.28.19", 5541, "足与较量"), ("cmn", "2Pe.2.21", 2909, "倒"),
                ("ccb", "1Co.13.2", 1510, "是处"), ("ccb", "1Sa.12.21", 3276, "毫…益处"), ("ccb", "Isa.30.6", 3276, "毫…益处"),
                # C. 找 is to seek, not to find
                ("cmn", "Lam.1.6", 4672, "找"), ("cmn", "Exo.15.22", 4672, "找"), ("cmn", "Jos.2.22", 4672, "找"), ("cmn", "Jhn.7.36", 2147, "找"),
                # D. the opposite, where the dataset had not linked the "not"
                ("cmn", "Rom.8.39", 1410, "不能"), ("ccb", "Rom.8.39", 1410, "不能"), ("cmn", "2Ti.3.7", 1410, "不能"),
                ("ccb", "2Ti.3.7", 1410, "不能"), ("cmn", "Rom.15.23", 2192, "没有"), ("cmn", "2Co.7.8", 3338, "不懊悔"),
                ("cmn", "Ezk.11.11", 1961, "不作"), ("ccb", "Luk.8.13", 2192, "没有"), ("ccb", "1Co.7.29", 2192, "没有"),
                ("ccb", "Rev.2.24", 2192, "没有"), ("ccb", "Jhn.7.5", 4100, "不信"), ("ccb", "Dan.7.14", 5957, "永不"),
                # E. the 不肯 of another verb
                ("cmn", "Deu.25.7", 14, "肯")):
            with self.subTest(text=tid, verse=ref):
                self.assertNotIn(wrong, self.shown(tid, ref).get(strong, []))

    def test_a_right_repair_is_still_there(self):
        for tid, ref, strong, says in (("cmn", "Jhn.10.35", 1410, "能"), ("ccb", "Jhn.10.35", 1410, "能"), ("cmn", "Luk.1.20", 4100, "信"),
                                       ("cmn", "Gen.24.5", 14, "肯"), ("ccb", "Exo.34.28", 398, "吃"), ("ccb", "1Jn.3.10", 25, "爱")):
            with self.subTest(text=tid, verse=ref):
                self.assertIn(says, self.shown(tid, ref).get(strong, []))

    def test_the_english_links_are_the_publishers_own(self):
        """The Berean Standard Bible: from the publisher's translation tables (scripts/bsb_links.py), not made by a program."""
        for ref, strong, says in (("Jhn.3.16", 2889, "world"), ("Jhn.3.16", 25, "loved"), ("Gen.1.1", 430, "God"), ("Gen.1.1", 1254, "created"),
                                  ("Psa.23.1", 7462, "shepherd"), ("Rom.8.28", 4286, "purpose")):
            with self.subTest(verse=ref, word=says):
                self.assertIn(says, " ".join(self.shown("bsb", ref).get(strong, [])))
        self.assertGreater(sum(len(l) for _, l in tl.read("bsb").values()), 377000)

    def test_every_chapter_has_a_file_and_no_verse_went_stale(self):
        m = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        for tid in ["bsb", "jpnm", *tl.TEXTS]:
            none = {"jpnm": ["Mrk/1", "Phm/1", "2Jn/1", "3Jn/1"], "cmn": ["2Sa/19", "Jhn/18"]}.get(tid)
            self.assertEqual(m["texts"][tid]["links"], dict({"path": f"links/{tid}/", "to": ["grc", "hbo"]}, **({"none": none} if none else {})))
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

        class Server(http.server.ThreadingHTTPServer):
            request_queue_size = 128  # the page fetches many data files at once (see tests/test_workspace.py)
        cls.server = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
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
                else:   # in the Hebrew tile the word itself is marked, in its own verse 10, with the French word under it
                    self.assertIn("Crée", page.inner_text('.hb-v[data-verse="10"] .hw.hit'))
                    self.assertEqual(page.eval_on_selector_all(".hb-v.cur", "ns => ns.map(n => n.dataset.verse)"), ["10"])
                page.close()

    def test_the_kougo_yaku_stays_the_first_linked_japanese_bible(self):
        """Without links=1 the page opens on the Freedom Bible, as since 2026-11-25. With it the Kougo-yaku comes to the front wherever it has
        links, as before the Freedom Bible had any; the Freedom Bible shows its own in the Old Testament, on its tab, or when it is named."""
        for query, front, words in (("ref=Jhn.3.16", "jpnm", "kougo"), ("ref=Gen.1.1", "jpnm", "jpnm"), ("ref=Jhn.3.16&links=1", "kougo", "kougo"),
                                    ("ref=Gen.1.1&links=1", "jpnm", "jpnm"), ("ref=Mrk.1.1&links=1", "kougo", "kougo"),
                                    ("ref=Jhn.3.16&links=1&bible=jpnm", "jpnm", "jpnm")):
            for width in (1280, 375):
                with self.subTest(query=query, width=width):
                    page = self.browser.new_page(viewport={"width": width, "height": 900})
                    self.addCleanup(page.close)
                    page.goto(f"http://127.0.0.1:{self.server.server_port}/?{query}&lang=ja")
                    page.wait_for_function("f => window.WS && WS.readIn && WS.dock && WS.readIn() === f", arg=front, timeout=20000)
                    if "links=1" in query:
                        page.locator(f'[data-text="{front}"] .jl').first.wait_for(timeout=20000)
                    self.assertEqual(page.evaluate("[WS.readIn(), WS.LT()]"), [front, words])
        page.evaluate("WS.ensurePanel('kougo').api.setActive()")
        page.evaluate("WS.dock.getPanel('jpnm').api.setActive()")
        page.locator('[data-text="jpnm"][data-verse="16"] .jl').first.wait_for(timeout=20000)

    def test_a_first_tap_in_the_old_testament_does_not_cover_the_bible(self):
        # a new reader on a wide screen, first tap: Hebrew Word Study opened in the tile of the Bible and the small card jumped to the
        # corner of the page (an independent reading, 2026-12-24). It opens where Word Study is.
        for lang, tid, ref in (("fr", "fra", "Psa.23.1"), ("es", "pdt", "Psa.23.1"), ("zh", "ccb", "Psa.23.1"), ("en", "urd", "Psa.23.1")):
            with self.subTest(lang=lang, text=tid):
                page = self.browser.new_page(viewport={"width": 1280, "height": 850})
                page.goto(f"http://127.0.0.1:{self.server.server_port}/?ref={ref}&lang={lang}&links=1")
                if tid == "urd":   # no interface language opens on it: a reader picks it in the tile
                    page.locator('.vs[data-verse="1"]').first.wait_for(timeout=60000)
                    page.evaluate("t => { const s = [...document.querySelectorAll('select')].find(e => [...e.options].some(o => o.value === t)); "
                                  "s.value = t; s.dispatchEvent(new Event('change', { bubbles: true })); }", tid)
                word = page.locator('[data-text="%s"][data-verse="1"] .jl[data-s^="H"]' % tid).first
                word.wait_for(timeout=60000)
                before = word.bounding_box()
                word.click()
                page.wait_for_timeout(700)
                self.assertTrue(word.is_visible())
                self.assertAlmostEqual(word.bounding_box()["x"], before["x"], delta=12)
                self.assertTrue(page.evaluate("!!document.querySelector('.tab[data-panel=\"hword\"]')"))
                card = page.locator(".wmenu")
                if card.count() and card.is_visible():
                    c = card.bounding_box()
                    self.assertGreater(c["x"] + c["y"], 60)   # by its word, not in the corner of the page
                page.close()


if __name__ == "__main__":
    unittest.main()
