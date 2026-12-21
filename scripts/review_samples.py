"""The review sheets of the draft 口語訳 to Greek alignment, and how a link number maps to a link.

Three sheets, one numbering (a number is the same link in every sheet, page, result text and settle file):
  alignment-review-sample-50.csv    numbers 1-50: 1-35 drawn at random from all links, 36-50 from the queue of
                                    articles and particle-only Japanese (scripts/build_workspace.py --review-sheet)
  alignment-review-sample-200.csv   200 links drawn at random from the links a reader is shown, for the published
                                    error rate (scripts/draw_review_sample.py). The random rows of the first sheet
                                    that a reader is shown keep their numbers; the new rows are numbered from 51.
  alignment-review-doubt.csv        numbers from 1001: the other links, most doubtful first, in batches of 8 (d0001,
                                    d0002, ...) that take about 10 minutes (scripts/doubt_batches.py). They are chosen
                                    for being doubtful, so they never count in the error rate.

Why a superset and not a fresh draw: the 35 were a uniform random draw from the same links, so the ones a reader is
shown are a uniform random draw from what a reader is shown. Drawing the rest at random from what is left keeps the
whole 200 a simple random sample, and the answers already given still count. The sample is not stratified: each
row carries its kind (name, verb, content word, function word, phrase), and a rate per kind is a rough breakdown
only, never a published number.

The 200 are asked in four parts of 50 (Kentaro, 2026-11-17: 50 is a lot to ask). Each part is its own page with its
own browser storage and its own id in the result header (OWS-REVIEW|200a|name|mode|date), so a reviewer who sends
two parts keeps both.
"""
import csv
import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / "data" / "kougo-align" / "review"
SHEET50 = REVIEW / "alignment-review-sample-50.csv"
SHEET200 = REVIEW / "alignment-review-sample-200.csv"
SHEET_DOUBT = REVIEW / "alignment-review-doubt.csv"
SIZE = 200
SEED = 20261120
FIRST_NEW = 51
PART_SIZE = 50
PARTS = ["200a", "200b", "200c", "200d"]
FIRST_DOUBT = 1001
BATCH_SIZE = 8            # about 70 seconds a link, measured on the first 35 links, so 8 are about 10 minutes
FIRST_SHEET = "1"         # the result header id of the 35-link page, which predates parts


def key(ref, link):
    """A link as the sheets write it: (ref, Strong's numbers, Japanese)."""
    return ref, " ".join(link["s"]), " … ".join(link["ja"])


def words(link):
    """The Greek words of a link by number, as the g column writes them. ref, Strong's and Japanese alone can name two
    links of one verse (言 stands three times for λόγος in John 1:1), so the batches carry this too."""
    return " ".join(str(i) for i in link["g"])


def population(align, queue, article, particle_only):
    """[(ref, link)] of every link a reader is shown, in a fixed order: not in the article and particle queue,
    not an article alone, not particle-only Japanese (the rules of build_workspace.shown_links)."""
    out = []
    for ref in sorted(align):
        for link in align[ref]["links"]:
            if (ref, "…".join(link["ja"])) in queue:
                continue
            if all(s == article for s in link["s"]) or "".join(link["ja"]) in particle_only:
                continue
            out.append((ref, link))
    return out


def kind(words):
    """The kind of a link from its TAGNT rows: phrase (more than one Greek word), name, verb, content, function."""
    if len(words) != 1:
        return "phrase"
    m = words[0]["m"]
    head = m.split("-")[0]
    if head in ("N", "A", "ADV") and (m.endswith(("-P", "-L", "-T")) or "-PRI" in m):
        return "name"
    if head == "V":
        return "verb"
    if head in ("N", "A", "ADV"):
        return "content"
    return "function"


def draw(pool, kept, size=SIZE, seed=SEED):
    """kept: {link key: number} of earlier random rows. -> [(ref, link, number)] in sheet order: the kept rows that
    are in the pool first (by number), then new rows numbered from FIRST_NEW, drawn without repeating a link."""
    at = {key(r, l): (r, l) for r, l in pool}
    first = sorted(((n, at[k]) for k, n in kept.items() if k in at), key=lambda x: x[0])
    taken = {key(r, l) for _, (r, l) in first}
    rest = [x for x in pool if key(*x) not in taken]
    more = random.Random(seed).sample(rest, size - len(first))
    return [(r, l, n) for n, (r, l) in first] + [(r, l, FIRST_NEW + i) for i, (r, l) in enumerate(more)]


def part_of(position):
    """The part id of the row at this 0-based position of the 200 sheet."""
    return PARTS[position // PART_SIZE]


def is_part(sheet_id):
    """True for the id of a page that answers only its own links: a part of the 200 or a batch of doubtful links."""
    return sheet_id in PARTS or bool(re.fullmatch(r"d\d{4,}", sheet_id or ""))


def sheet_of(part):
    return SHEET200 if part in PARTS else SHEET_DOUBT


def read(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def all_rows():
    """Every sheet row by number, all sheets merged. A number in two sheets must be the same link."""
    out = {}
    for path in (SHEET50, SHEET200, SHEET_DOUBT):
        for row in read(path):
            no = int(row["no"])
            if no in out:
                a, b = out[no], row
                assert (a["ref"], a["strongs"], a["japanese_linked"]) == (b["ref"], b["strongs"], b["japanese_linked"]), \
                    f"link {no} differs between the review sheets"
                out[no] = dict(a, **{k: v for k, v in b.items() if k in ("part", "kind")}, in200="1")
            else:
                out[no] = dict(row, in200="1" if path == SHEET200 else "")
    return [out[n] for n in sorted(out)]


def numbers_of(sheet_id):
    """The link numbers a result header id may answer: '1' the 35 random rows of the first sheet, '200a'.. a part."""
    if sheet_id == FIRST_SHEET:
        return {int(r["no"]) for r in read(SHEET50) if r["sample"] == "random"}
    return {int(r["no"]) for r in read(sheet_of(sheet_id)) if r.get("part") == sheet_id}


def wilson(k, n, z=1.96):
    """95% Wilson interval of k wrong out of n, as (low, high), or None when n is 0."""
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)
