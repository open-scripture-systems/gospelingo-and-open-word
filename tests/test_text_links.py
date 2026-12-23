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

    def test_every_chapter_has_a_file_and_no_verse_went_stale(self):
        m = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
        for tid in tl.TEXTS:
            self.assertEqual(m["texts"][tid]["links"], {"path": f"links/{tid}/", "to": ["grc", "hbo"]})
            chapters = {p.relative_to(DATA / "t" / tid) for p in (DATA / "t" / tid).glob("*/*.json")}
            self.assertEqual(chapters, {p.relative_to(DATA / "links" / tid) for p in (DATA / "links" / tid).glob("*/*.json")})
            self.assertEqual(m["stats"]["text_links"][tid], sum(len(l) for _, l in tl.read(tid).values()))


if __name__ == "__main__":
    unittest.main()
