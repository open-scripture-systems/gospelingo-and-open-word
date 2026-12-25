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
      <li>A script lines up each verse of jpnm with the Robinson-Pierpont Greek, the World English Bible (WEB) and the Kougo-yaku (1955).</li>
      <li>Each verse gets a suggested correction, with a reason that cites Strong's numbers.</li>
      <li>A script checks each claim against STEPBible's tagged Greek (TAGNT): are the cited words in the Byzantine verse, and do the two Greek texts differ there?</li>
      <li>Japanese is my native language, so I go through each row myself and keep, change or drop it. Only rows I've reviewed are shown, with my note at the bottom of each card.</li>
    </ol>
    <p class="warnbox">I reviewed, edited and finalized every row shown here, and I take responsibility for it. They are offered as suggestions for the editor to weigh. Greek data: <a href="https://github.com/STEPBible/STEPBible-Data">STEPBible TAGNT</a> (CC BY 4.0).</p>
  </header>"""

NOTE_CSS = """[hidden]{display:none!important}
.how{margin:0;padding-left:1.4em;display:grid;gap:4px;max-width:65ch}
.lede a{color:var(--accent)}
.notebay{font-size:var(--fs-sm);color:var(--muted)}
.rnote{display:grid;gap:6px;border-top:1px solid var(--line);padding-top:14px}
</style>"""

# The public copy takes the site's look (2026-12-15): the page's own palette and fonts become the design tokens (so light
# and dark follow the site), the column sits on the site grid under the shared header, cards are ruled parts like the
# home page's bands, and the title is set large. The private review page (frontends/jpnm-review/index.html) keeps its
# own look and its saved marks; only this copy changes.
PALETTE_START, PALETTE_END = ":root{\n  --bg:", "*{box-sizing:border-box}"
PUBLIC_CSS = """<style>
:root{--bg:var(--paper);--surface:var(--sheet);--sunk:var(--mark-verse);--fg:var(--ink);--muted:var(--ink-2);--line:var(--rule);
  --ok-soft:color-mix(in srgb,var(--ok) 14%,var(--sheet));--warn:var(--added);--warn-soft:var(--draft-bg);--bad:var(--conflict);--bad-soft:var(--mark-diff);
  --byz:var(--ok);--na:var(--conflict);--cite:var(--mark-same);--cite-fg:var(--ink);
  --f-ui:var(--body),var(--ja-sans);--f-jp:var(--ja-serif);--f-gr:var(--greek)}
body{padding:0;font-size:var(--fs-base)}
main.wrap{max-width:var(--grid-max);margin:0 auto;padding-block:var(--sp-7) var(--sp-8);padding-left:var(--gutter);padding-right:var(--gutter-r);gap:var(--sp-6)}
main.wrap>*{max-width:860px;min-width:0}
.lede{gap:var(--sp-4)}
.lede h1{font:650 var(--fs-h1)/var(--lh-display) var(--display);letter-spacing:var(--track-display);max-width:16ch}
.lede>p:first-of-type{font-size:var(--fs-md);color:var(--ink-2)}
.lede h2{font:650 var(--fs-h3)/1.2 var(--display);margin-top:var(--sp-3);padding-top:var(--sp-3);border-top:2px solid var(--ink)}
.warnbox{border-radius:var(--r-md);border-left-color:var(--draft-line)}
nav.tabs{border-bottom:2px solid var(--ink);gap:var(--sp-4)}
nav.tabs button{min-height:var(--ctl);padding:0;display:inline-flex;align-items:center;position:relative;font-weight:600;color:var(--ink-2);border-bottom-width:4px;margin-bottom:-2px;transition:border-color var(--motion-fast) ease,color var(--motion-fast) ease}
nav.tabs button::after{content:"";position:absolute;left:50%;top:50%;width:max(100%,var(--tap));height:max(100%,var(--tap));transform:translate(-50%,-50%)}
nav.tabs button:hover{border-bottom-color:var(--mark-hit)}
nav.tabs button[aria-selected="true"]{color:var(--ink);border-bottom-color:var(--ink)}
.card{background:none;border:0;border-top:2px solid var(--ink);border-radius:0;padding:var(--sp-4) 0 0;gap:var(--sp-5)}
.ref{font:650 var(--fs-lg)/1.2 var(--display)}
.chip{border-radius:var(--r-sm);font-size:var(--fs-sm)}
.steps>li::before{background:var(--ink);color:var(--paper)}
.w{min-height:var(--tap);border-radius:var(--r-ctl);transition:transform var(--motion-fast) ease,background-color var(--motion-fast) ease}
.w:hover{background:var(--accent-soft)}
.w:active{transform:scale(.97)}
.w[aria-pressed="true"]{outline:var(--focus-width) solid var(--ink);background:var(--mark-hit);color:var(--ink)}
.w .t,.w .e,.legend,.pair dt,.chip,.saved,.tbl th{font-size:var(--fs-sm)}
.jp{font-size:var(--fs-md)}textarea.jp{font-size:var(--fs-base)}
.detail{border-radius:var(--r-md);animation:ows-rise var(--motion-slow) ease both}
.alpha div{border-radius:var(--r-md)}
.ows-foot-note{font-size:var(--fs-sm);color:var(--ink-2)}
@media (prefers-reduced-motion:reduce){.detail{animation:none}.w:active{transform:none}}
</style>
"""

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_site import LANG_EARLY, LANG_JS, TEXT_CSS, TEXT_EARLY, TEXT_JS, by_line  # noqa: E402  the same controls as every page
import site_parts as sp  # noqa: E402

NAV = sp.site_bar('../', 'jpnm-review')  # the shared site header, the same as every page
FOOT = ('<p class="notebay">This is not an eBible.org page. Built from open data; see <a href="../sources/">sources and licences</a>.</p>\n'
        '</main>\n' + sp.site_foot('../', by_line('jpnm-review')))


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
    i, j = s.index(PALETTE_START), s.index(PALETTE_END)
    s = s[:i] + s[j:]  # the page's own palette: the tokens take its place (PUBLIC_CSS)
    s = s.replace(HEAD, HEAD + sp.TOKENS_STYLE + sp.CHROME_STYLE, 1)
    s = swap(s, '<div class="wrap">\n  <header', PUBLIC_CSS + sp.MOTION_STYLE + TEXT_CSS + LANG_EARLY + "</head>\n<body>\n" + NAV + '<main class="wrap">\n  <header')
    s = swap(s, "</div>\n\n<script>", FOOT + "\n<script>")
    s = swap(s, '<div class="bar">', '<div class="bar" hidden>')
    s = swap(s, "c.appendChild(decisionBox(r,c));",
             'if(r.review_note) c.appendChild(el("div",{cls:"rnote"},[el("h3",{text:"My note"}),el("p",{lang:"en",text:r.review_note})]));')
    s = swap(s, '<option value="check-with-a-native-reader">Native reader</option>', '<option value="check-with-a-native-reader">Needs my check</option>')
    s = swap(s, 'return c==="check-with-a-native-reader"?"native reader":c', 'return c==="check-with-a-native-reader"?"needs my check":c')
    s = swap(s, '<p class="empty">Loading the Mark rows…</p>', '<p class="empty">Loading the Mark 1 rows…</p>')
    # canonical address, both languages, card image, and the Japanese title for ?lang=ja (after LANG_EARLY, which sets owsja)
    title, desc = sp.titles('jpnm-review', 'Freedom Bible Review')[0], DESCRIBE_EN
    s = swap(s, "<title>Freedom Bible Review</title>", f"<title>{title}</title>")
    s = swap(s, "</head>\n<body>", sp.seo('jpnm-review', 'Freedom Bible Review', desc) +
             f'<meta property="og:title" content="{title}">\n<meta property="og:description" content="{desc}">\n<meta property="og:type" content="website">\n'
             f'<meta property="og:url" content="{sp.SITE_URL}jpnm-review/">\n<meta name="twitter:card" content="summary_large_image">\n</head>\n<body>')
    s = s.rstrip() + "\n" + TEXT_JS + sp.MOTION_JS + LANG_JS.replace('__HOME__', '../') + "</body>\n</html>\n"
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
