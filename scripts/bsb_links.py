"""Word links of the Berean Standard Bible: which English words stand for which Greek or Hebrew word.

Unlike the links of the other texts (scripts/text_links.py) these are not made by a program. They are the publisher's
own translation tables (bsb_tables.xlsx, public domain since 2023-04-30), where every row is one Greek or Hebrew word
with the English that renders it. This script only finds the place of that English in the verse, and the same Greek or
Hebrew word in the texts this site shows (SBLGNT and TAHOT; the tables follow Nestle and the Leningrad text).

    python3 scripts/bsb_links.py --refresh    write data/text-links/bsb.tsv from data/raw/bsb.tsv and the built workspace

Left out: a word with no English of its own in the tables, "the" (every article would be underlined), a word whose
letters or Strong's number the site's own text does not have there, and English that is not in the verse as printed.
"""
import re
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import text_links as tl  # noqa: E402
from ows.build import BOOKS, BSB_NAMES  # noqa: E402
from ows.hebrew import BSB_OT, OT  # noqa: E402

TABLE = ROOT / "data" / "raw" / "bsb.tsv"
NAMES = dict(zip(BSB_OT + BSB_NAMES, OT + BOOKS))
NO_ENGLISH = ("", "-", ". . .", "vvv")
WORD = re.compile(r"[^\W_]+(?:[’'][^\W_]+)*")
MARKUP = re.compile(r"<span class=\|reftext\|>.*?</span>|<[^>]*>")


def table(path=TABLE):
    """{(book, chapter, verse): [(place in the English, place in the original, word, Strong's number, English), ...]}"""
    out, at = defaultdict(list), None
    with open(path, encoding="utf-8") as f:
        f.readline()
        for line in f:
            p = line.rstrip("\n").split("\t")
            p += [""] * (23 - len(p))
            m = re.match(r"(.+) (\d+):(\d+)$", p[12].strip())
            if m:
                at = (NAMES[m.group(1)], int(m.group(2)), int(m.group(3)))
            if not at or p[4] not in ("Greek", "Hebrew", "Aramaic") or not p[2].strip().isdigit() or not p[5].strip():
                continue
            greek = p[4] == "Greek"
            own = p[1 if greek else 0].strip()
            english = re.sub(r"\s+", " ", MARKUP.sub("", p[18])).strip()
            out[at].append((int(p[2]), int(own) if own.isdigit() else int(p[2]), p[5].strip(), tl.number(p[11 if greek else 10]),
                            "" if english in NO_ENGLISH else english))
    return out


def same(rows, words):
    """{index of a row: word number of the site's text}: the two texts read in order, matched by their letters; another
    spelling at the same place counts when the Strong's number is the same."""
    a, b, out = [tl.letters(r[2]) for r in rows], [tl.letters(w["t"]) for w in words], {}
    for op, a0, a1, b0, b1 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out.update({x: words[b0 + x - a0]["n"] for x in range(a0, a1)})
        elif op == "replace":
            x0, y0 = a0, b0
            for x in range(x0, a1):
                for y in range(y0, b1):
                    if rows[x][3] and rows[x][3] == tl.number(words[y]["s"]):
                        out[x], y0 = words[y]["n"], y + 1
                        break
    return out


def spans(text, rows):
    """{index of a row: [[start, end], ...]}: where the English of each row stands in the verse. A phrase is one span
    unless other words stand inside it."""
    printed = [(m.group().lower(), m.start(), m.end()) for m in WORD.finditer(text)]
    said = [(w.lower(), k) for k in sorted(range(len(rows)), key=lambda k: rows[k][0]) for w in WORD.findall(rows[k][4])]
    hit = defaultdict(list)
    for x, y, n in SequenceMatcher(None, [w for w, _ in said], [w for w, _, _ in printed], autojunk=False).get_matching_blocks():
        for i in range(n):
            hit[said[x + i][1]].append(y + i)
    out = {}
    for k, places in hit.items():
        if len(places) != len(WORD.findall(rows[k][4])):
            continue                                  # not all of it is in the verse as printed
        out[k] = got = []
        for p in places:
            if got and p == last + 1:
                got[-1][1] = printed[p][2]
            else:
                got.append([printed[p][1], printed[p][2]])
            last = p
    return out


def verse_links(text, rows, words):
    rows = sorted(rows, key=lambda r: r[1])           # the order of the Greek or Hebrew
    number, place = same(rows, words), spans(text, rows)
    links = [(number[k], place[k]) for k in place if k in number and rows[k][4].lower().strip("[]{} ") != "the"]
    return sorted(links, key=lambda x: (x[1], x[0]))


def refresh():
    rows, lines, total, english, empty = table(), [], 0, 0, 0
    for book, _ in tl.books().values():
        folder = tl.BUILT / "t" / "bsb" / book
        for ch in sorted(int(p.stem) for p in folder.glob("*.json")):
            _, text, words = tl.chapter("bsb", book, ch)
            for v, t in sorted(text.items()):
                got, ws = rows.get((book, ch, v), []), words.get(v, [])
                links = verse_links(t, got, ws)
                english += sum(1 for r in got if r[4] and r[4].lower().strip("[]{} ") != "the")
                total += len(links)
                empty += not links
                if links:
                    lines.append("%s.%d.%d\t%s\t%s\n" % (book, ch, v, tl.pin(t, [w["t"] for w in ws]), " ".join(
                        "%d:%s" % (n, ",".join("%d-%d" % tuple(s) for s in sp)) for n, sp in links)))
    (tl.OUT / "bsb.tsv").write_text(
        "# Word links of bsb: the publisher's own translation tables, https://bereanbible.com/bsb_tables.xlsx, public domain since "
        "2023-04-30. Changes: the place of each English word in the verse and the word number of SBLGNT or TAHOT were added, see "
        "README.md. Written by scripts/bsb_links.py --refresh.\n" + "".join(lines), encoding="utf-8")
    print("bsb: %d links of %d words with English in the tables; %d verses with none" % (total, english, empty))


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        refresh()
    else:
        sys.exit(__doc__)
