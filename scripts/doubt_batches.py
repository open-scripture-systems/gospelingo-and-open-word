"""Sort the links no person has checked by doubt, and cut them into batches of about 10 minutes for the review page.

    python3 scripts/doubt_batches.py                    # reads data/concordance/.work (scripts/concordance_align.py)
    python3 scripts/doubt_batches.py --work DIR --rest 100

Writes, both not committed:
  data/kougo-align/review/alignment-review-doubt.csv   the batches: 8 links each, ids d0001 and on, numbers from 1001.
      First the pilot passages (PILOT, in that order), then --rest batches from the rest of the New Testament.
  data/kougo-align/review/doubt-order.tsv              every unchecked link in the same order, with its reasons.
The review page of a batch: python3 scripts/build_review_page.py --part d0001

Doubt is a sorting aid and nothing else. It never marks a link right or wrong, and no answer is filled in. It adds up:
  other-aligner   0 to 3   the second machine method, eflomal (research/concordance-alignment-method.md), puts these Greek
                           words on other Japanese words: 3 x the share of its links that fall outside this one.
                           Halved for grammar words, where eflomal itself is much less reliable (its section 4).
  no-second       1        eflomal says next to nothing about these words, so nothing backs the link up
  many            1        more than one Greek word, or Japanese in more than one place
  rare-word       1        the Greek word stands 1 or 2 times in the New Testament
  rare-rendering  1        the Greek word is linked 5 times or more, and under 1 in 10 of those share a kanji (in
                           kana, the first two letters) with this one
A link that one of the random sheets already asks about is left out: it is asked there.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_workspace as bw  # noqa: E402
import draw_review_sample as ds  # noqa: E402
import review_samples as rs  # noqa: E402

RUNS = 20
# The passages two people would study first. Nobody has named the pilot's passages yet; these are the site's own short
# New Testament study passages (frontends/guides.json) and the one its demo shows (John 3). Change the list, then run again
# before the first batch is sent to anyone.
PILOT = ["Jhn.3.16-21", "Jhn.1.1-18", "Mat.6.9-13", "Php.2.5-11", "Rom.3.21-26"]
WEIGHT = {"other-aligner": 3.0, "no-second": 1.0, "many": 1.0, "rare-word": 1.0, "rare-rendering": 1.0}
KANJI = re.compile(r"[㐀-鿿]")


def second_opinion(work, text="kougo", runs=RUNS):
    """ref -> {(word number, start, end): share of the runs, both directions, that make the link}."""
    recs = [json.loads(line) for line in open(work / f"{text}.jsonl", encoding="utf-8")]
    counts = [Counter() for _ in recs]
    for k in range(runs):
        for d in ("fwd", "rev"):
            with open(work / f"{text}.{k}.{d}") as f:
                for n, line in enumerate(f):
                    counts[n].update(line.split())
    out = {}
    for rec, c in zip(recs, counts):
        out[rec["ref"]] = here = {}
        for pair, times in c.items():
            g, t = map(int, pair.split("-"))
            here[(g + 1, rec["tokens"][t][1], rec["tokens"][t][2])] = times / (2 * runs)
    return out


def same_rendering(a, b):
    ka, kb = set(KANJI.findall(a)), set(KANJI.findall(b))
    return a == b or bool(ka & kb) or (not ka and not kb and a[:2] == b[:2])


def reasons(link, kind, second, word_count, renderings):
    """{reason: points} for one link. second: the verse's second opinion, or None when eflomal did not read the verse."""
    out = {}
    if not link.get("in"):   # Japanese in a neighbouring verse is outside what eflomal saw
        inside = outside = 0.0
        for (g, a, b), share in (second or {}).items():
            if g in link["g"]:
                if any(a < y and x < b for x, y in link["spans"]):
                    inside += share
                else:
                    outside += share
        total = inside + outside
        if total < 0.25:
            out["no-second"] = WEIGHT["no-second"]
        elif outside:
            points = WEIGHT["other-aligner"] * outside / max(total, 1.0) * (0.5 if kind == "function" else 1.0)
            if points >= 0.1:
                out["other-aligner"] = round(points, 2)
    else:
        out["no-second"] = WEIGHT["no-second"]
    if len(link["g"]) > 1 or len(link["spans"]) > 1:
        out["many"] = WEIGHT["many"]
    if min(word_count[s] for s in link["s"]) <= 2:
        out["rare-word"] = WEIGHT["rare-word"]
    all_ja = renderings[tuple(link["s"])]
    n = sum(all_ja.values())
    ja = "".join(link["ja"])
    if n >= 5 and sum(c for other, c in all_ja.items() if same_rendering(ja, other)) / n < 0.1:
        out["rare-rendering"] = WEIGHT["rare-rendering"]
    return out


def place(ref, books):
    b, c, v = ref.split(".")
    return books[b], int(c), int(v)


def in_passage(ref, spec):
    b, c, vs = spec.split(".")
    first, last = map(int, vs.split("-"))
    rb, rc, rv = ref.split(".")
    return (rb, rc) == (b, c) and first <= int(rv) <= last


def batches(ranked, passages, order, size=rs.BATCH_SIZE):
    """ranked: [(ref, link, points)]. -> [(passage or "", [(ref, link, points)])], the pilot passages first and then
    the rest. In each, the most doubtful links make the first batch; inside a batch the links stand in reading order, so
    a verse is read once."""
    by_doubt = sorted(ranked, key=lambda x: (-sum(x[2].values()), order(x[0]), x[1]["g"]))
    out, taken = [], set()

    def cut(rows, name):
        for i in range(0, len(rows), size):
            out.append((name, sorted(rows[i:i + size], key=lambda x: (order(x[0]), x[1]["g"]))))

    for spec in passages:
        rows = [x for x in by_doubt if in_passage(x[0], spec)]
        taken.update(id(x) for x in rows)
        cut(rows, spec)
    cut([x for x in by_doubt if id(x) not in taken], "")
    return out


def main():
    arg = lambda name, default: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default  # noqa: E731
    work, rest = Path(arg("--work", ROOT / "data" / "concordance" / ".work")), int(arg("--rest", 100))
    if rs.SHEET_DOUBT.exists():
        sys.exit(f"{rs.SHEET_DOUBT} exists (kept as it is, someone may be part way through it; move it away to make a new one)")
    align, queue, tagnt, bsb = ds.sources()
    second = second_opinion(work)
    books = {code: n for n, code in enumerate(bw.workspace_books.table()[0])}
    asked = {(r["ref"], r["strongs"], r["japanese_linked"]) for p in (rs.SHEET50, rs.SHEET200) for r in rs.read(p)}
    pool = rs.population(align, queue, bw.ARTICLE, bw.PARTICLE_ONLY)
    word_count = Counter(r["s"] for rows in tagnt.values() for r in rows if "N" in r["t"] or "n" in r["t"])
    renderings = defaultdict(Counter)
    for _, link in pool:
        renderings[tuple(link["s"])]["".join(link["ja"])] += 1
    ranked, seen = [], set()
    for ref, link in pool:
        k = rs.key(ref, link)
        if k in asked and k not in seen:      # a random sheet asks about the first link of that name in the verse
            seen.add(k)
            continue
        by_no = {r["i"]: r for r in tagnt.get(ref, [])}
        kind = rs.kind([by_no[i] for i in link["g"] if i in by_no])
        ranked.append((ref, link, reasons(link, kind, second.get(ref), word_count, renderings)))
    cut = batches(ranked, PILOT, lambda ref: place(ref, books))
    pilot = sum(1 for name, _ in cut if name)
    no, tally = rs.FIRST_DOUBT, Counter()
    with open(rs.SHEET_DOUBT, "w", encoding="utf-8-sig", newline="") as f, \
            open(rs.REVIEW / "doubt-order.tsv", "w", encoding="utf-8", newline="") as t:
        w = csv.DictWriter(f, ds.COLUMNS + ["g", "passage", "doubt", "reasons"])
        w.writeheader()
        t.write("batch\tno\tref\tg\tstrongs\tjapanese\tdoubt\treasons\n")
        for n, (name, rows) in enumerate(cut):
            part = f"d{n + 1:04d}"
            for ref, link, points in rows:
                score, why = round(sum(points.values()), 2), " ".join(f"{k}:{v:g}" for k, v in points.items())
                tally.update(points)
                t.write(f"{part}\t{no}\t{ref}\t{rs.words(link)}\t{' '.join(link['s'])}\t{' … '.join(link['ja'])}\t{score:g}\t{why}\n")
                if n < pilot + rest:
                    w.writerow(dict(ds.sheet_row(ref, link, no, "doubt", part, tagnt, align, bsb),
                                    g=rs.words(link), passage=name, doubt=score, reasons=why))
                no += 1
    per = Counter(name for name, _ in cut if name)
    print(f"{len(ranked)} unchecked links in {len(cut)} batches; {pilot} batches for the pilot passages {dict(per)};"
          f" the sheet holds the first {min(len(cut), pilot + rest)}; reasons {dict(tally)}")


if __name__ == "__main__":
    main()
