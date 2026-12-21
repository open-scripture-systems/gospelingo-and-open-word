"""Build the volunteer review page for the 35 random links of the 50-link sample of the draft Kougo-yaku alignment,
or for one part of the 200-link sample.

    python3 scripts/build_review_page.py              # writes review-page/index.html (not committed)
    python3 scripts/build_review_page.py --part 200a  # writes review-page/200a.html: links 1-50 of the 200 sheet
    python3 scripts/build_review_page.py --all-parts  # the four parts, 200a to 200d
    python3 scripts/build_review_page.py --part d0001 # one batch of doubtful links (scripts/doubt_batches.py)
    python3 scripts/build_review_page.py --batches 60 # the first 60 batches

A part page keeps its answers under its own browser storage key and sends them under its own header id
(OWS-REVIEW|200a|...), so it never mixes with the 35-link page or another part (scripts/review_samples.py).

The page shows one link a screen and asks: right, wrong or not sure. It holds ONLY the links of the sample
sheet (data/kougo-align/review/alignment-review-sample-50.csv), never the whole alignment, and it says at
the top that the links are machine-made and unchecked. Sharing it with a reviewer is the review; it is not a
release of the alignment. The 35 random rows of the sheet are used, in the same order and with the same numbers, so a verdict given in
the page is a verdict on that row (scripts/import_review_results.py turns results back into sheet rows).
"""
import csv
import html
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import build_workspace as bw  # noqa: E402
import review_samples as rs  # noqa: E402
from ows.filters import parse_morph  # noqa: E402

SHEET = ROOT / "data" / "kougo-align" / "review" / "alignment-review-sample-50.csv"
# QUEUE_LEFT_OUT: the sheet is 35 links drawn at random plus 15 drawn from the queue of articles and particle-only
# Japanese. The page asks a person for the 35 random ones only (Kentaro, 2026-11-17: 50 is a lot to ask). They are
# what gives the error rate of the links a reader would see; the queued kind is withheld from readers whatever the
# answer. Each link keeps its sheet number, so answers already given stay where they are and the sheet still takes
# all 50 from anyone who wants to do them there.
TEMPLATE = ROOT / "frontends" / "kougo-volunteer" / "template.html"
OUT = ROOT / "review-page" / "index.html"


def marked_ruby(segs, spans):
    """The verse with furigana kept and the linked run wrapped in <mark>."""
    on = set()
    for a, b in spans:
        on.update(range(a, b))
    out, at = "", 0
    for text, reading in segs:
        hit = any(k in on for k in range(at, at + len(text)))
        if reading:
            piece = f"<ruby>{html.escape(text)}<rt>{html.escape(reading)}</rt></ruby>"
            out += f"<mark>{piece}</mark>" if hit else piece
        else:
            run, was = "", False
            for k, c in enumerate(text):
                now = at + k in on
                if now != was:
                    run += "<mark>" if now else "</mark>"
                    was = now
                run += html.escape(c)
            out += run + ("</mark>" if was else "")
        at += len(text)
    return out.replace("</mark><mark>", "")


def find_all(phrase, text):
    """Start offsets of a phrase in a verse, whole words only, case ignored."""
    if not phrase:
        return []
    return [m.start() for m in re.finditer(r"(?<![A-Za-z])" + re.escape(phrase) + r"(?![A-Za-z])", text, flags=re.I)]


def english_marks(verse, words, renderings):
    """Where the Greek words under review are said in the BSB verse.

    exact   the Berean translation tables give the BSB words for this Greek word, and they stand once in the verse
    approx  the tables' words stand more than once (every place is marked), or the tables have nothing for the
            word and the STEPBible gloss was found once in the verse instead
    none    nothing could be placed; no mark is better than a wrong one
    Returns (HTML of the verse, "exact" | "approx" | "none").
    """
    spans, kinds = [], []
    for r in words:
        berean = renderings.get(r["n"])
        phrase = re.sub(r"[\[\]{}]", "", berean or "").strip(" .,;:!?")
        at = find_all(phrase, verse)
        if len(at) == 1:
            spans.append((at[0], at[0] + len(phrase), "exact"))
            kinds.append("exact")
            continue
        if len(at) > 1:
            spans += [(a, a + len(phrase), "approx") for a in at]
            kinds.append("approx")
            continue
        gloss = re.sub(r"[\[\]<>{}]", "", r["g"]).strip(" .,;:!?")
        at = find_all(gloss, verse) if not berean else []
        if len(at) == 1:
            spans.append((at[0], at[0] + len(gloss), "approx"))
            kinds.append("approx")
        else:
            kinds.append("none")
    out, pos = "", 0
    for a, b, kind in sorted(spans):
        if a < pos:
            continue
        out += html.escape(verse[pos:a]) + ('<mark>' if kind == "exact" else '<mark class="approx">') + html.escape(verse[a:b]) + "</mark>"
        pos = b
    out += html.escape(verse[pos:])
    kind = "none" if not spans else "approx" if any(k == "approx" for _, _, k in spans) else "exact"
    return out, kind


def build(part=None):
    data = bw.find("raw/tagnt-mat-jhn.txt", "OWS_DATA", bw.HOME_DATA).parent.parent
    align_path = bw.find("kougo-align/kougo-nt-alignment.jsonl", "OWS_DATA", bw.HOME_DATA)
    align = bw.load_alignment(align_path)
    tagnt = bw.read_tagnt_full(data)
    kougo, _ = bw.read_kougo_ruby(data)
    osis = dict(bw.prep.BOOKS)
    names = {code: b for code, b in bw.workspace_books.table()[0].items()}
    items, tally = [], Counter()
    db = data / "ows.sqlite"   # the Berean translation tables, through scripts/fetch_data.sh; without it, glosses only
    con = sqlite3.connect(str(db)) if db.exists() else None
    sheet = rs.sheet_of(part) if part else SHEET
    with open(sheet, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if part and row["part"] != part:
                continue
            if not part and row["sample"] != "random":
                continue        # see QUEUE_LEFT_OUT
            ref = row["ref"]
            link = next(l for l in align[ref]["links"]
                        if " ".join(l["s"]) == row["strongs"] and " … ".join(l["ja"]) == row["japanese_linked"]
                        and (not row.get("g") or rs.words(l) == row["g"]))
            where = link.get("in", ref)
            code, ch, vs = where.split(".")
            segs = kougo[f"{osis[code]}.{ch}.{vs}"]
            assert "".join(s[0] for s in segs).replace("　", "") == align[where]["ja"], where
            rows = tagnt[ref]
            words = [r for r in rows if r["i"] in link["g"]]
            b, c, v = ref.split(".")
            renderings = dict(con.execute(
                "SELECT w.wn, r.english FROM rendering r JOIN word w ON w.id = r.word_id "
                "WHERE w.book = ? AND w.ch = ? AND w.vs = ? AND r.version = 'BSB'", (b, int(c), int(v)))) if con else {}
            en_html, en_kind = english_marks(row["bsb_verse"], words, renderings)
            tally[en_kind] += 1
            items.append({
                "no": int(row["no"]), "ref": f"{names[b]['ja']} {c}:{v}", "ref_en": f"{names[b]['en']} {c}:{v}",
                "ja_ref": "" if where == ref else f"{names[code]['ja']} {ch}:{vs}",
                "greek": [[r["w"].replace("¶", ""), r["i"] in link["g"]] for r in rows if "N" in r["t"] or "n" in r["t"] or r["i"] in link["g"]],
                "words": [{"w": r["w"].strip(".,;·"), "lemma": r["l"], "strong": r["s"], "morph": r["m"],
                           "parse": ", ".join(x for k, x in parse_morph(r["m"]).items() if k != "code" and x),
                           "gloss": r["g"], "lex": r["lg"]} for r in words],
                "ja": "…".join(link["ja"]), "ja_html": marked_ruby(segs, link["spans"]), "en_html": en_html, "en_kind": en_kind,
            })
    if part:
        size = rs.PART_SIZE if part in rs.PARTS else len(items)
        assert items and len(items) == size and len({x["no"] for x in items}) == size, part
    else:
        assert len(items) == 35 and len({x["no"] for x in items}) == 35 and max(x["no"] for x in items) == 35
    blob = json.dumps(items, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", blob)
    out = OUT
    if part:
        page = part_page(page, part)
        out = OUT.parent / f"{part}.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print("review page:", out, len(page), "bytes,", len(items), "links; English marks:", dict(tally))


def part_page(page, part):
    """The 35-link page made into one part of the 200, or one batch: its own storage key, header id and heading."""
    if part in rs.PARTS:
        n = rs.PARTS.index(part) + 1
        name, of = f"第{n}部", f"第{n}部 / 全{len(rs.PARTS)}部"
    else:
        name = of = f"第{int(part[1:])}回・約10分"
    swaps = [("var KEY = 'kougo-review-v1';", f"var KEY = 'kougo-review-{part}';"),
             ("'OWS-REVIEW|1|'", f"'OWS-REVIEW|{part}|'"),
             ("{ name: state.name, mode: state.mode, updated:", f"{{ sheet: '{part}', name: state.name, mode: state.mode, updated:"),
             ("<h1>口語訳とギリシア語の対応づけを確認する</h1>",
              f"<h1>口語訳とギリシア語の対応づけを確認する（{of}）</h1>"),
             ("<title>口語訳 対応づけの確認 | みことば工房</title>",
              f"<title>口語訳 対応づけの確認 {name} | みことば工房</title>")]
    for old, new in swaps:
        assert page.count(old) == 1, old
        page = page.replace(old, new)
    return page


def main():
    if "--all-parts" in sys.argv:
        for part in rs.PARTS:
            build(part)
    elif "--batches" in sys.argv:
        for n in range(int(sys.argv[sys.argv.index("--batches") + 1])):
            build(f"d{n + 1:04d}")
    else:
        build(sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else None)


if __name__ == "__main__":
    main()
