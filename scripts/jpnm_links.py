"""Word links of the Freedom Bible (jpnm) for the Study Workspace: writes data/text-links/jpnm.tsv.

The links are not made here. They are the second version (2026-12-26) of the Freedom Bible with Strong's numbers, 63 books: two programs
(bcv-commons part-alignments and eflomal) linked each word, and rules took the weak links away. This script only brings them into the
form of the workspace (scripts/text_links.py): a letter position in the verse on the page, and the number of the Greek or Hebrew word there.

    python3 scripts/build_workspace.py                 the Bible texts and the Greek and Hebrew words the links point at
    python3 scripts/jpnm_links.py --from <folder>      <folder> holds the tagged files' own scripts/ and work/

What can go wrong, and what is done:
- the verse on the page is another text than the linked one: compared without white space; when it differs, the linked text must stand whole
  inside one verse of the same chapter (2 Corinthians 13:12 to 14 are numbered in another way), or the verse has no links;
- the word is another one: the links count the words of Nestle 1904 and MACULA, the workspace those of the SBLGNT and TAHOT. Words are
  matched in order, Greek by their letters and Hebrew by their Strong's number, and a link stays only when the word has the same number or
  the same letters (εἶπεν is G3004 in one source and G2036 in the other).
"""
import argparse
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import text_links as tl  # noqa: E402

SKIP = {"PHM", "2JN", "3JN"}   # tagged by the publisher's own project, not part of these files
HEAD = ("# Word links of jpnm: machine links, no person has checked them. From https://huggingface.co/datasets/bcv-commons/part-alignments "
        "(j/jpn/jpnm, revision ecf8b10a4893), CC BY 4.0, bcv-commons; source analysis MACULA Greek and Hebrew, Clear Bible, CC BY 4.0; numbers "
        "compared with STEPBible TAGNT and TAHOT, Tyndale House Cambridge, CC BY 4.0. Changes: joined with a second aligner, filtered and "
        "renumbered, see README.md. Written by scripts/jpnm_links.py.\n")


def solid(text):
    """(the text without white space, the place of each of its letters in the text)"""
    at = [i for i, c in enumerate(text) if not c.isspace()]
    return "".join(text[i] for i in at), at


def place(linked, ch, v, texts):
    """(verse on the page, how many letters of it come before the linked text), or None."""
    want = solid(linked)[0]
    if solid(texts.get(v, ""))[0] == want:
        return v, 0
    found = [(n, solid(t)[0].find(want)) for n, t in texts.items() if want and want in solid(t)[0]]
    return found[0] if len(found) == 1 else None


def same_words(src, words, greek):
    """{place of a word in the linked verse: word of the workspace}, in order."""
    if greek:
        a, b = [tl.letters(s[4]) for s in src], [tl.letters(w["t"]) for w in words]
    else:
        a, b = [tl.number(s[5] or "") or -1 - i for i, s in enumerate(src)], [tl.number(w["s"]) for w in words]
    out = {}
    for op, a0, a1, b0, b1 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and a1 - a0 == b1 - b0):
            out.update({x: words[y] for x, y in zip(range(a0, a1), range(b0, b1))})
    return out


ALL = {3605, 3606, 3956, 3650, 537}   # the words for "all": כֹּל, כָּל־ (Aramaic), πᾶς, ὅλος, ἅπας
KANA = re.compile("[ァ-ヺー]")


def neat(text, a, b, taken, word, near):
    """The stretch a to b of the verse without the faults two readers found in 130 drawn links (2026-12-26), or None when it is no link:
    - 全軍 on "army" takes in the 全 of the word "all" beside it (near: the numbers of the words around): the 全 goes. 全焼 is one word.
    - a word cut before its last letter: らく|だ (camel), なけれ|ば, アサ|フ. It grows when no other link holds the letter.
    - διὰ τοῦτο is そのため as a whole: a この or これら elsewhere in the verse is not its τοῦτο."""
    if text[a] == "全" and b - a > 1 and text[a + 1] != "焼" and word not in ALL and near & ALL:
        a += 1
    free = lambda i: i < len(text) and i not in taken
    if free(b) and (text[a:b] == "らく" and text[b] == "だ" or text[a:b].endswith("けれ") and text[b] == "ば"):
        b += 1
    while KANA.match(text[b - 1]) and free(b) and KANA.match(text[b]):
        b += 1
    return None if word == 3778 and 1223 in near and text[a:b] in ("この", "これら") else (a, b)


def convert(folder):
    sys.path.insert(0, str(Path(folder) / "scripts"))
    import repair   # the tagged files' own reader: verse, text, source words, links
    did, rows = Counter(), []
    for u, (book, src) in tl.books().items():
        if u in SKIP:
            continue
        chapters = {}
        for ref, text, words, links in repair.book(u):
            if not links:
                continue
            c, _, v = ref.partition(":")
            if not v.isdigit():   # the title of a Psalm: not shown on the page
                did["title"] += len(links)
                continue
            c = int(c)
            if c not in chapters:
                chapters[c] = tl.chapter("jpnm", book, c)
            _, texts, originals = chapters[c]
            at = place(text, c, int(v), texts)
            if not at:
                did["other text"] += len(links)
                continue
            v, before = at
            shown = solid(texts[v])[1]
            nth = {i: n for n, i in enumerate(solid(text)[1])}
            there = originals.get(v, [])
            mine, got, spans, nums = same_words(words, there, src == "grc"), {}, [], [tl.number(w["s"]) for w in there]
            for l in links:
                w = mine.get(l["src"][0])
                if not w:
                    did["word not found"] += 1
                elif tl.number(w["s"]) != tl.number(l["nums"][0]) and tl.letters(w["t"]) != tl.letters(words[l["src"][0]][4]):
                    did["other number"] += 1
                else:
                    ns = [nth[i] for i in range(l["s"], l["e"]) if i in nth]
                    spans.append((w, shown[before + ns[0]], shown[before + ns[-1]] + 1))
            for w, a, b in spans:
                taken, at = {i for _, x, y in spans if x != a for i in range(x, y)}, next(i for i, x in enumerate(there) if x["n"] == w["n"])
                word = nums[at]
                span = neat(texts[v], a, b, taken, word, set(nums[at - 1:at] if word == 3778 else nums[max(0, at - 3):at + 2]))
                did["kept" if span else "not its word"] += 1
                did["neater"] += bool(span) and span != (a, b)
                if span:
                    got.setdefault(w["n"], []).append(span)
            if got:
                rows.append((book, c, v, tl.pin(texts[v], [w["t"] for w in originals[v]]), got))
        print(u, dict(did), flush=True)
    order = {b: n for n, (b, _) in enumerate(tl.books().values())}
    rows.sort(key=lambda r: (order[r[0]], r[1], r[2]))
    with open(tl.OUT / "jpnm.tsv", "w", encoding="utf-8") as f:
        f.write(HEAD)
        for book, c, v, pin, got in rows:
            f.write(f"{book}.{c}.{v}\t{pin}\t" + " ".join(
                f"{n}:" + ",".join(f"{a}-{b}" for a, b in sorted(sp)) for n, sp in sorted(got.items(), key=lambda x: min(x[1]))) + "\n")
    print("jpnm:", dict(did), "in", len(rows), "verses,", len({r[:2] for r in rows}), "chapters")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="folder", required=True)
    convert(ap.parse_args().folder)
