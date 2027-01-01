"""No stray sign stands in a Bible text of the study space: a "?" left by a conversion, a bracket without its partner, leftover markup.

The first two classes need the built data (python3 scripts/build_workspace.py); the last one needs nothing.
"""
import collections
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTS = ROOT / "frontends" / "workspace" / "data" / "t"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

CJK = {"kougo", "bungo", "denmo", "jpnm", "ccb", "cmn"}          # these print ？ and ！, never ? and !
JAPANESE = {"kougo", "bungo", "denmo", "jpnm"}
MARKUP = re.compile(r"[\\`｀|<>*_~^#@$%=+\ufffd\u0000-\u001f]|&\w+;|strong=")
PAIRS = ("{}", "[]", "()", "（）")                                # a pair may open in one verse and close in a later one
HALF = re.compile(r"[?!.,;:\"']")
AS_PRINTED = {("cmn", "Exo 32:32"), ("denmo", "Jhn 1:49")}        # "......" and one half-width comma, both in the publishers' own files
READING = re.compile(r"[ぁ-ゖァ-ヺーゝゞヽヾ　]*")


def strays(tid, text):
    """The signs of one verse that belong to no Bible."""
    plain = re.sub(r"\{.*?\}", "", text) if tid == "denmo" else text          # 電網聖書 has its makers' notes in { }, with "3:14" in them
    found = MARKUP.findall(plain)
    if tid in CJK:
        found += HALF.findall(plain)
    return found


def verses(tid):
    for book in sorted((TEXTS / tid).iterdir()):
        for path in sorted(book.glob("*.json"), key=lambda p: int(p.stem)):
            for v, text in json.loads(path.read_text(encoding="utf-8")).get("v", {}).items():  # in the order of the Bible
                yield "%s %s:%s" % (book.name, path.stem, v), text


@unittest.skipUnless(TEXTS.exists(), "needs the built study space")
class EveryText(unittest.TestCase):
    def test_no_stray_sign_in_any_language(self):
        seen = {}
        for folder in sorted(p.name for p in TEXTS.iterdir()):
            if folder in ("grc", "hbo"):
                continue
            n, bad, open_ = 0, [], collections.Counter()
            for ref, text in verses(folder):
                n += 1
                if isinstance(text, list):
                    bad += [(ref, "reading " + r) for _, r in text if not READING.fullmatch(r)]
                    text = "".join(w for w, _ in text)
                bad += [(ref, s) for s in strays(folder, text) if (folder, ref) not in AS_PRINTED]
                for a, b in PAIRS if folder in JAPANESE else ():
                    open_[a + b] += text.count(a) - text.count(b)
                    if open_[a + b] not in (0, 1):
                        bad.append((ref, a + b))
                        open_[a + b] = 0
            seen[folder] = n
            with self.subTest(text=folder):
                self.assertEqual(bad[:10], [])
                self.assertEqual([p for p, k in open_.items() if k], [])
        self.assertGreater(len(seen), 9, seen)

    def test_no_stray_sign_in_the_greek_and_hebrew(self):
        for tid in ("grc", "hbo"):
            bad = [(p.parent.name, p.stem, w["t"]) for p in (TEXTS / tid).glob("*/*.json")
                   for v in json.loads(p.read_text(encoding="utf-8"))["verses"] for w in v["w"] if MARKUP.search(w["t"]) or "?" in w["t"]]
            self.assertEqual(bad[:10], [], tid)


class TheReader(unittest.TestCase):
    def test_the_check_sees_each_kind(self):
        for tid, text in (("denmo", "近づいたからだ！」?"), ("bungo", "ペリシテ人の王アビメレク\\牖より"), ("cmn", "说:"), ("jpnm", r"\w 初め|strong=\"G746\"\w*"),
                          ("web", "the \ufffdLord")):
            self.assertTrue(strays(tid, text), text)
        for tid, text in (("denmo", "わたしはある！{出エジプト記 3:14を見よ。}　恐れることはない"), ("bsb", "“Who are You, Lord?” Saul asked."), ("ccb", "《撒母耳记》")):
            self.assertEqual(strays(tid, text), [], text)

    def test_denmo_question_marks_are_read_as_the_space_they_were(self):
        import build_workspace
        with tempfile.TemporaryDirectory() as d:
            for name in build_workspace.DENMO_BOOKS:
                (Path(d) / name).write_bytes(b"")
            (Path(d) / "Mt").write_bytes("3:2 「悔い改めなさい！」?\n3:7 子孫よ！?だれが\n".encode("shift_jis"))
            got = build_workspace.read_denmo(Path(d) / "Joh")
        self.assertEqual(got, {"Mat.3.2": "「悔い改めなさい！」", "Mat.3.7": "子孫よ！　だれが"})


if __name__ == "__main__":
    unittest.main()
