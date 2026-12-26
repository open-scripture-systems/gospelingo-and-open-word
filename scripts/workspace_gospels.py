"""The Gospels side by side: which passages of Matthew, Mark, Luke and John the page sets beside each other, and which verses in them say the same.

  data/gospels/gospels.json   the headings of the Berean Standard Bible in the four Gospels, with the passages its publisher prints under each heading
                              (public domain; scripts/bsb_notes.py): { sections: [[book, chapter, verse, last chapter, last verse, heading,
                              [Gospel passages], [passages of other books]], ...] }. A section ends where the next heading starts.
                              The page gives them as the publisher does and does not say that two passages tell one event: some only share a theme.
  data/gospels/heads.<text>.json   the headings of other Bibles, for the title in the reader's own language: { book: [[chapter, verse, heading], ...] }.
                              Each stays under the licence of its Bible.
  data/quotes/gospels.json    verses with similar wording: the groups of the UBS Parallel Passages Database with verses of two or more places in the Gospels
                              (CC BY-SA 4.0, in the share-alike folder, scripts/workspace_quotes.py): [[[book, chapter, verse, last verse], ...], ...]

    python3 scripts/workspace_gospels.py      (after scripts/workspace_quotes.py; needs data/raw/bsb.tsv and data/raw/ubs-parallel)
"""
import json
import re
import sys

import bsb_notes
import workspace_quotes
from workspace_quotes import OUT, ROOT

GOSPELS = ("Mat", "Mrk", "Luk", "Jhn")
FILES = {"MAT": "Mat", "MRK": "Mrk", "LUK": "Luk", "JHN": "Jhn"}
HEADS = {"pdt": "spapddpt", "ccb": "cmncbs", "fra": "fraLSG"}   # the Bibles here that print headings, and their folder in data/raw


def sections(notes_file, books):
    last = lambda b, c: int(books[b]["verses"].get(str(c), 0))  # noqa: E731
    heads = [h for h in bsb_notes.read(notes_file)[1] if h[0][0] in GOSPELS]
    out = []
    for i, ((b, c, v), title, under) in enumerate(heads):
        if i + 1 < len(heads) and heads[i + 1][0][0] == b:
            c2, v2 = heads[i + 1][0][1:]
            c2, v2 = (c2, v2 - 1) if v2 > 1 else (c2 - 1, last(b, c2 - 1))
        else:
            c2, v2 = books[b]["chapters"], last(b, books[b]["chapters"])
        places = [list(p) for p in bsb_notes.places(under, last)]
        assert not bsb_notes.PLACE.sub("", under).replace(";", "").strip(), under        # nothing under a heading is left unread
        out.append([b, c, v, c2, v2, title, [p for p in places if p[0] in GOSPELS], [p for p in places if p[0] not in GOSPELS]])
    return out


def headings(folder):
    """{book: [[chapter, verse, heading], ...]} of one eBible USFM folder: a heading stands before the verse it is over."""
    out = {}
    for name, code in FILES.items():
        f = next(iter(sorted(folder.rglob(f"*-{name}*.usfm"))))
        ch, wait = 0, None
        for line in f.read_text(encoding="utf-8").splitlines():
            if m := re.match(r"\\c (\d+)", line):
                ch = int(m[1])
            elif m := re.match(r"\\s\d? (.+)", line):
                wait = re.sub(r"\\(?:f .*?\\f|x .*?\\x)\*", "", m[1])
                wait = re.sub(r"\\\+?w ([^|\\]*)\|[^\\]*\\\+?w\*", r"\1", wait)
                wait = re.sub(r"\s+", " ", re.sub(r"\\\+?[a-z]+\d*\*?\s?", "", wait)).strip()
            elif wait and (m := re.search(r"\\v (\d+)", line)):
                out.setdefault(code, []).append([ch, int(m[1]), wait])
                wait = None
    return out


def build(out, raw, write):
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    rows = sections(raw / "bsb.tsv", m["books"])
    write(out / "gospels" / "gospels.json", {"sections": rows})
    heads = {}
    for tid, folder in HEADS.items():
        if tid in m["texts"] and (raw / folder).exists():
            heads[tid] = headings(raw / folder)
            write(out / "gospels" / f"heads.{tid}.json", heads[tid])
    texts = {}

    def printed(v):                                             # Mark 7:16 and others are not in the text of the Bibles here
        if v[:2] not in texts:
            texts[v[:2]] = json.loads((out / "t" / "bsb" / v[0] / f"{v[1]}.json").read_text(encoding="utf-8"))["v"]
        return bool(texts[v[:2]].get(str(v[2])))

    same = []
    for g in workspace_quotes.groups(raw / "ubs-parallel" / "ParallelPassages.xml"):
        places = [[vs[0][0], vs[0][1], vs[0][2], vs[-1][2]] for kind, ref in g if kind == "G" for vs in [workspace_quotes.ubs_verses(ref)] if vs[0][0] in GOSPELS and all(printed(v) for v in vs)]
        if len(places) > 1:
            same.append(places)
    write(out / "quotes" / "gospels.json", same)
    return {"sections": len(rows), "with other Gospels": sum(any(p[0] != r[0] for p in r[6]) for r in rows), "same wording": len(same), "heads": {k: sum(map(len, v.values())) for k, v in heads.items()}}


def add_sources(manifest, stats):
    manifest["gospels"] = {"heads": list(stats["heads"])}
    for x in manifest["sources"]:                               # the rows of these Bibles say that headings are not shown
        if x["id"] in {HEADS[t] for t in stats["heads"]} and "side by side" not in x.get("changes", ""):
            x["changes"] = x.get("changes", "") + " Its headings in the four Gospels are shown in Gospels side by side."


def main():
    raw = ROOT / "data" / "raw"
    if not (raw / "ubs-parallel" / "ParallelPassages.xml").exists() or not (OUT / "quotes" / "quotes.json").exists():
        sys.exit("needs data/raw/ubs-parallel and data/quotes (scripts/workspace_quotes.py)")
    from workspace_people import write
    stats = build(OUT, raw, write)
    print(json.dumps(stats))
    m = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    add_sources(m, stats)
    (OUT / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
