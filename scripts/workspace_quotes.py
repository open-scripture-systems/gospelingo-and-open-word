"""The Old Testament in the New: frontends/workspace/data/quotes/. Two sources say which verses belong together, both made by people:

  UBS Parallel Passages Database, (c) 2023 United Bible Societies, CC BY-SA 4.0, https://github.com/ubsicap/ubs-open-license
      (data/raw/ubs-parallel/ParallelPassages.xml, revision cead258; python3 scripts/workspace_quotes.py --fetch). Its groups with
      Hebrew and Greek verses are "OT quotes in the NT". Its marks for the words that agree are left out: they count the words of another
      edition, and on the text of this page some of them would stand on the wrong word.
  The footnotes of the Berean Standard Bible (public domain; scripts/bsb_notes.py): "Isaiah 40:3" under words it takes as quoted,
      "See Psalm 69:21" where it only points to a place.

What a pair of verses is called follows from what they say, by one rule, and the page shows who says it:
  q  quotation        the BSB's note names the place, and UBS lists the pair or the note stands where the BSB closes a quotation mark
  w  shared wording   only one of the two names it, and the words are not marked as a quotation
  c  compare          the BSB's note says "See": it can be an allusion, an event, or a word that is explained there
Nothing is added by this script and no pair is guessed.

Writes quotes/quotes.json, with its licence beside it (CC BY-SA 4.0, as the UBS data): { rows: [[book, chapter, verse, last verse, book, chapter, verse, last chapter, last verse, kind, UBS 0 or 1, note or -1], ...],
  notes: [text of a BSB footnote] }: the New Testament place, then the Old Testament place, in English verse numbers.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import bsb_notes

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontends" / "workspace" / "data"
REVISION = "cead258c2b143966d9890bbe8e38d375b5fff6a7"
URL = f"https://raw.githubusercontent.com/ubsicap/ubs-open-license/{REVISION}/parallel%20passages/ParallelPassages.xml"
UBS = {"id": "ubs-parallel", "name": "UBS Parallel Passages Database", "used": "Old Testament in the New: which verses belong together; the Gospels side by side: which verses say the same",
       "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/", "url": "https://github.com/ubsicap/ubs-open-license",
       "credit": "UBS Parallel Passage Database, © 2023 United Bible Societies.",
       "changes": "Hebrew verse numbers turned into the English ones (by STEPBible TAHOT); the marks on single words left out. The file made from it (data/quotes/) is under the same licence."}
BSB = {"id": "bsb-notes", "name": "Berean Standard Bible, footnotes and headings", "used": "Old Testament in the New: the places its footnotes name; the Gospels side by side: its headings and the passages printed under them",
       "license": "Public domain", "license_url": "https://berean.bible/licensing.htm", "url": "https://bereanbible.com/", "credit": "Berean Standard Bible",
       "changes": "Only the footnotes that name a place in the Old Testament, and the headings of the four Gospels."}
NT = bsb_notes.CODES[39:]
UPPER = {c.upper(): c for c in bsb_notes.CODES}


def groups(path):
    """The groups of the UBS file: [[("H" or "G", "GEN 1:27"), ...], ...]."""
    return [[("H" if "HEB" in v.attrib else "G", v.text.strip()) for v in p] for p in ET.parse(path).getroot()]


def ubs_verses(ref):
    """'JHN 6:49-50' -> [('Jhn', 6, 49), ('Jhn', 6, 50)]"""
    book, place = ref.split(" ")
    ch, vs = place.split(":")
    return [(UPPER[book], int(ch), n) for part in vs.split(",") for a, _, b in [part.partition("-")] for n in range(int(a), int(b or a) + 1)]


def english_numbers(tahot):
    """(book, Hebrew chapter, Hebrew verse) -> the English one, where they differ: STEPBible TAHOT writes both, 'Psa.3.1(3.2)'.
    A psalm's title, which TAHOT calls verse 0, goes with the first verse."""
    out = {}
    for f in sorted(tahot.glob("tahot-*.txt")):
        for m in re.finditer(r"^(\w+)\.(\d+)\.(\d+)\((\d+)\.(\d+)\)#", f.read_text(encoding="utf-8"), re.M):
            if int(m[3]):
                out.setdefault((m[1], int(m[4]), int(m[5])), (m[1], int(m[2]), int(m[3])))
    return out


def note_places(text, verses):
    """The Old Testament places of one footnote: [(place, "names" or "see")]. A 'see' holds to the end of its part of the note (; or closing bracket)."""
    out, see = [], False
    for part in re.split(r"(\b[Ss]ee(?: also)?\b|;|\)|\. (?=[A-Z“]))", text):
        if re.fullmatch(r"[Ss]ee(?: also)?", part):
            see = True
        elif part in (";", ")") or part == ". ":
            see = False
        else:
            out += [(p, "see" if see else "names") for p in bsb_notes.places(part, verses) if p[0] not in NT]
    return out


def build(out, raw, write):
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    books = m["books"]
    last = lambda b, c: int(books[b]["verses"].get(str(c), 0))  # noqa: E731
    bsb = {}
    for b in NT:
        for c in range(1, books[b]["chapters"] + 1):
            for v, t in json.loads((out / "t" / "bsb" / b / f"{c}.json").read_text(encoding="utf-8"))["v"].items():
                bsb[(b, c, int(v))] = t
    english = english_numbers(raw / "tahot")
    notes, _ = bsb_notes.read(raw / "bsb.tsv")
    texts, named = [], []                                 # named: (NT verse, OT place, "names" or "see", number of the note, at a closing quotation mark)
    for at, text, closes in notes:
        got = note_places(text, last) if at[0] in NT else []
        if got:
            texts.append(text)
            named += [(at, p, kind, len(texts) - 1, closes) for p, kind in got]

    def covers(p, v):
        return p[0] == v[0] and (p[1], p[2]) <= v[1:] <= (p[3], p[4])

    rows, used = [], set()
    for g in groups(raw / "ubs-parallel" / "ParallelPassages.xml"):
        old = [r for r in g if r[0] == "H"]
        for _, ref in [r for r in g if r[0] == "G"] if old else []:
            nt = ubs_verses(ref)
            if not all(bsb.get(v) for v in nt):           # Mark 15:28: not in the text of this Bible
                continue
            for _, oref in old:
                ot = [english.get(v, v) for v in ubs_verses(oref)]
                assert all(v[2] <= last(v[0], v[1]) for v in ot), (ref, oref)
                kind, note = "w", -1
                # a footnote stands at the end of the quotation it is on, which may be some verses further
                near = [(n, x) for n, x in enumerate(named) if x[0][:2] == nt[0][:2] and (nt[0][2] - 1 <= x[0][2] <= nt[-1][2] + 9 or re.search(rf"also in verse {nt[0][2]}\b", texts[x[3]])) and any(covers(x[1], v) for v in ot)]
                near.sort(key=lambda x: (x[1][2] != "names", abs(x[1][0][2] - nt[-1][2])))
                for n, x in near[:1]:
                    span = x[1][4] - x[1][2] if x[1][1] == x[1][3] else 99
                    if x[0][2] - nt[-1][2] > span + 2:
                        break
                    kind, note = ("q" if x[2] == "names" else "w"), x[3]
                    used |= {k for k, y in near if y[3] == x[3]}
                rows.append([*nt[0], nt[-1][2], *ot[0], ot[-1][1], ot[-1][2], kind, 1, note])
    for n, (at, p, how, note, closes) in enumerate(named):
        if n in used or (how == "see" and any(r[:3] == list(at) and r[4:9] == list(p) for r in rows)):
            continue
        rows.append([*at, at[2], *p, "c" if how == "see" else "q" if closes else "w", 0, note])
    order = {b: i for i, b in enumerate(bsb_notes.CODES)}
    rank = {"q": 0, "w": 1, "c": 2}
    seen, final = set(), []
    for r in sorted(rows, key=lambda r: (order[r[0]], r[1], r[2], rank[r[9]], order[r[4]], r[5], r[6])):
        k = tuple(r[:9])
        if k not in seen:
            seen.add(k)
            final.append(r)
    folder = out / "quotes"                               # a folder of its own: the UBS data is share-alike
    write(folder / "quotes.json", {"rows": final, "notes": texts})
    (folder / "LICENCE.txt").write_text(f"{UBS['name']}\n{UBS['credit']} {UBS['license']}, {UBS['license_url']}\nSource: {UBS['url']}, revision {REVISION}\n"
                                        f"Changes: {UBS['changes']}\nquotes.json: the Old Testament in the New. gospels.json: verses of the Gospels with similar wording.\nThe footnotes in quotes.json are from the Berean Standard Bible (public domain).\n", encoding="utf-8")
    return {k: sum(r[9] == k for r in final) for k in "qwc"}


def fetch():
    to = ROOT / "data" / "raw" / "ubs-parallel" / "ParallelPassages.xml"
    to.parent.mkdir(parents=True, exist_ok=True)
    if not to.exists():
        with urllib.request.urlopen(URL) as r:
            to.write_bytes(r.read())
    print("UBS parallel passages:", to.stat().st_size, "bytes")


def add_sources(manifest):
    manifest["quotes"] = True
    manifest["sources"] = [s for s in manifest["sources"] if s["id"] not in (UBS["id"], BSB["id"])] + [UBS, BSB]


def main():
    if "--fetch" in sys.argv:
        return fetch()
    raw = ROOT / "data" / "raw"
    if not (raw / "ubs-parallel" / "ParallelPassages.xml").exists() or not (OUT / "manifest.json").exists():
        sys.exit("needs data/raw/ubs-parallel (--fetch) and workspace data (scripts/build_workspace.py)")
    from workspace_people import write
    print(json.dumps(build(OUT, raw, write)))
    m = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    add_sources(m)
    (OUT / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
