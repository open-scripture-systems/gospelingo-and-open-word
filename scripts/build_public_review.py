"""Build the public, read-only copy of the Freedom Bible review page.

Reads frontends/jpnm-review/index.html and data-mrk.json, keeps only the rows a
native Japanese reader has reviewed (REVIEWED below, with their notes), drops the
decision box and claude.ai features, and writes the page into the public site
checkout at <site>/jpnm-review/.

Usage: python3 -I scripts/build_public_review.py ~/coding/open-word-study-site
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "frontends" / "jpnm-review"

# Rows reviewed so far, with the reviewer's note shown on the card.
REVIEWED = {
    "10f62890024b": "Both readings are grammatical Japanese, and the change is small. Sent to eBible as a question: are word-order differences wanted?",
}

# Rows a native reader reviewed that the translator has since applied: the jpnm files of 2026-11-25 read the better
# reading, so they are no longer open suggestions and data-mrk.json marks them dropped (see
# data/jpnm-review/findings/MRK-01.jsonl and research/freedom-bible-suggestions-mark.md). Kept here as the record.
APPLIED = {
    "308792e276a6": "Mark 1:2, before you (εμπροσθεν σου)",
    "9a04b9f97fde": "Mark 1:11, in whom (εν ω)",
    "f5a2f5cbec48": "Mark 1:23, no ευθυς; their synagogue",
}

DESCRIBE_EN = "Suggested corrections to the Japanese Freedom Bible (jpnm) in Mark 1, checked against the Byzantine Greek, with the Greek word by word."
HEAD = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="description" content="{DESCRIBE_EN}">
"""

LEDE_OLD_START = '  <header class="lede">'
LEDE_OLD_END = "  </header>"
LEDE_NEW = """  <header class="lede">
    <h1>Freedom Bible review: Mark 1</h1>
    <p>Suggested corrections to the Japanese Freedom Bible (<a href="https://ebible.org/jpnm/">jpnm</a>), measured against the Robinson-Pierpont Byzantine Greek that eBible.org names as its master text. These are the Mark 1 rows sent to eBible so far. Each card shows the Japanese, the steps behind the suggestion, and the Greek word by word, so anyone can check it.</p>
    <h2>How the rows were made</h2>
    <ol class="how">
      <li>A script lines up each verse of jpnm with the Robinson-Pierpont Greek, the World English Bible (WEB) and 口語訳 (1955).</li>
      <li>Each verse gets a suggested correction, with a reason that cites Strong's numbers.</li>
      <li>A script checks each claim against STEPBible's tagged Greek (TAGNT): are the cited words in the Byzantine verse, and do the two Greek texts differ there?</li>
      <li>Japanese is my native language, so I go through each row myself and keep, change or drop it. Only rows I've reviewed are shown, with my note at the bottom of each card.</li>
    </ol>
    <p class="warnbox">I reviewed, edited and finalized every row shown here, and I take responsibility for it. They are offered as suggestions for the editor to weigh. Greek data: <a href="https://github.com/STEPBible/STEPBible-Data">STEPBible TAGNT</a> (CC BY 4.0).</p>
  </header>"""

NOTE_CSS = """[hidden]{display:none!important}
.how{margin:0;padding-left:1.4em;display:grid;gap:4px;max-width:65ch}
.lede a{color:var(--accent)}
.a2bar{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:center;justify-content:space-between;max-width:var(--page-max);margin:0 auto 12px;font-size:14px}  /* the shared header width, so the controls sit where they sit on every page */
.a2bar a{color:var(--fg);text-decoration:none;font-weight:700}
.a2bar span{color:var(--muted)}
.a2foot{max-width:860px;margin:32px auto 0;font-size:13px;color:var(--muted)}
.a2foot a{color:var(--accent)}
.rnote{display:grid;gap:6px;border-top:1px solid var(--line);padding-top:14px}
</style>"""

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_site import LANG_EARLY, LANG_JS, TEXT_BUTTON, TEXT_CSS, TEXT_EARLY, TEXT_JS  # noqa: E402  the same Larger text button as every page

NAV = ('<nav class="a2bar" aria-label="Site"><div class="a2links">' + __import__('site_parts').HOME_BTN.format(home='../')
       + '<span class="brandname">Open Bible</span><span>Free Bible study tools from open data</span></div>'
       + TEXT_BUTTON + '</nav>\n')
FOOT = ('<footer><p class="a2foot">This is not an eBible.org page. '
        'Built from open data; see <a href="../sources/">sources and licences</a>.</p></footer>\n')


def swap(s, old, new):
    assert s.count(old) == 1, old[:60]
    return s.replace(old, new)


def main():
    site = pathlib.Path(sys.argv[1]).expanduser()
    out = site / "jpnm-review"
    s = (SRC / "index.html").read_text()

    s = swap(s, '<meta name="claude:viewport-fit-sides" content="cover">\n', "")
    s = HEAD + TEXT_EARLY + s
    i, j = s.index(LEDE_OLD_START), s.index(LEDE_OLD_END) + len(LEDE_OLD_END)
    s = s[:i] + LEDE_NEW + s[j:]
    s = swap(s, "</style>", NOTE_CSS)
    s = s.replace(HEAD, HEAD + __import__('site_parts').TOKENS_STYLE, 1)  # the shared tokens first, so the page's own colors still win
    s = swap(s, '<div class="wrap">\n  <header', TEXT_CSS + LANG_EARLY + "</head>\n<body>\n" + NAV + '<main class="wrap">\n  <header')
    s = swap(s, "</div>\n\n<script>", "</main>\n" + FOOT + "\n<script>")
    s = swap(s, '<div class="bar">', '<div class="bar" hidden>')
    s = swap(s, "c.appendChild(decisionBox(r,c));",
             'if(r.review_note) c.appendChild(el("div",{cls:"rnote"},[el("h3",{text:"My note"}),el("p",{text:r.review_note})]));')
    s = swap(s, '<option value="check-with-a-native-reader">Native reader</option>', '<option value="check-with-a-native-reader">Needs my check</option>')
    s = swap(s, 'return c==="check-with-a-native-reader"?"native reader":c', 'return c==="check-with-a-native-reader"?"needs my check":c')
    s = swap(s, '<p class="empty">Loading the Mark rows…</p>', '<p class="empty">Loading the Mark 1 rows…</p>')
    sp = __import__('site_parts')  # canonical address, both languages, card image, and the Japanese title for ?lang=ja (after LANG_EARLY, which sets owsja)
    title, desc = sp.titles('jpnm-review', 'Freedom Bible Review')[0], DESCRIBE_EN
    s = swap(s, "<title>Freedom Bible Review</title>", f"<title>{title}</title>")
    s = swap(s, "</head>\n<body>", sp.seo('jpnm-review', 'Freedom Bible Review', desc) +
             f'<meta property="og:title" content="{title}">\n<meta property="og:description" content="{desc}">\n<meta property="og:type" content="website">\n'
             f'<meta property="og:url" content="{sp.SITE_URL}jpnm-review/">\n<meta name="twitter:card" content="summary_large_image">\n</head>\n<body>')
    s = s.rstrip() + "\n" + TEXT_JS + LANG_JS.replace('__HOME__', '../') + "</body>\n</html>\n"
    for bad in ("—", "–"):
        assert bad not in s, "dash in page"

    rows = []
    for r in json.loads((SRC / "data-mrk.json").read_text()):
        if r["id"] in REVIEWED:
            r = dict(r, review_note=REVIEWED[r["id"]], reason=r["reason"].replace(" (Kentaro, native reader, 11-11)", ""))
            rows.append(r)
    assert len(rows) == len(REVIEWED), "a reviewed row id is missing"
    for r in rows:
        for v in REVIEWED.values():
            assert "—" not in v and "–" not in v

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(s)
    (out / "data-mrk.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {out}/index.html and data-mrk.json ({len(rows)} rows)")


if __name__ == "__main__":
    main()
