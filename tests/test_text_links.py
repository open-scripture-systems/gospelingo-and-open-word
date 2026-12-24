"""Word links of the Chinese and Spanish Bibles (scripts/text_links.py, data/text-links)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import text_links as tl  # noqa: E402

DATA = ROOT / "frontends" / "workspace" / "data"


class Files(unittest.TestCase):
    def test_the_files_are_whole(self):
        tl.check()

    def test_no_link_in_a_chapter_whose_text_differs(self):
        self.assertFalse([r for r in tl.read("cmn") if r.startswith(("Luk.9.", "Jhn.12.", "1Sa.25."))])
        self.assertFalse([r for r in tl.read("spa") if r.startswith(("Psa.22.", "Jhn.11."))])

    def test_a_changed_verse_or_original_changes_the_pin(self):
        self.assertNotEqual(tl.pin("神爱世人", ["a", "b"]), tl.pin("神愛世人", ["a", "b"]))
        self.assertNotEqual(tl.pin("神爱世人", ["a", "b"]), tl.pin("神爱世人", ["a", "c"]))

    def row(self, text, p, raw, says_no, lexeme, has_no=True, no_before=True, src="grc"):
        """One kept link of a Chinese verse, one character a word."""
        return {"ref": "x", "text": text, "off": [[i, i + 1] for i in range(len(text))], "p": p, "raw": raw, "says_no": set(says_no),
                "is_no": False, "has_no": has_no, "no_before": no_before, "lexeme": lexeme, "src": src, "says": "".join(text[q] for q in p)}

    def test_the_not_of_another_word_leaves_a_chinese_link(self):
        """Jhn 10:35: 不 is οὐ, 能 is δύναται; a tap on 不能 must not open "is able"."""
        rows = [self.row("经上的话是不能废的", [5, 6], [6], [5], "1410")]
        links, repaired, dropped = tl.positive("cmn", rows, rows)
        self.assertEqual(([r["p"] for r in links], len(repaired), dropped), ([[6]], 1, []))

    def test_you_shall_not_loses_its_may_too(self):
        rows = [self.row("不可奸淫", [0, 1, 2, 3], [1, 2, 3], [0], "3431")]
        self.assertEqual([r["p"] for r in tl.positive("cmn", rows, rows)[0]], [[2, 3]])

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

    def test_a_tap_on_cannot_does_not_open_is_able(self):
        """Jhn 10:35, 经上的话是不能废的: the 不 is οὐ's, and no link holds it together with δύναται."""
        for tid in ("cmn", "ccb"):
            self.assertEqual(self.word(tid, "Jhn", 10, 35, "不能"), [], tid)
        self.assertEqual(self.word("cmn", "Jhn", 10, 35, "能"), ["G1410"])

    def test_every_chapter_has_a_file_and_no_verse_went_stale(self):
        m = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        for tid in tl.TEXTS:
            self.assertEqual(m["texts"][tid]["links"], {"path": f"links/{tid}/", "to": ["grc", "hbo"]})
            chapters = {p.relative_to(DATA / "t" / tid) for p in (DATA / "t" / tid).glob("*/*.json")}
            self.assertEqual(chapters, {p.relative_to(DATA / "links" / tid) for p in (DATA / "links" / tid).glob("*/*.json")})
            self.assertEqual(m["stats"]["text_links"][tid], sum(len(l) for _, l in tl.read(tid).values()))


if __name__ == "__main__":
    unittest.main()
