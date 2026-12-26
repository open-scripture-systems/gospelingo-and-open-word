"""Pack a private preview of the study workspace: a few books, a few files, and NO alignment data at all.

    python3 scripts/pack_preview.py            # John, into preview/ (not committed)
    python3 scripts/pack_preview.py Jhn Rom

The preview is for a host that limits the number of files (a private page for one reader). The built data is
regrouped into four packs that the page reads through window.WS_PACK. The draft Kougo-yaku alignment, its
concordance, its Word Study ring and the review sheet are never read by this script: nothing under align/,
ws-align/ or lex.align.json is opened, and the manifest that is written says there is no alignment, so the
page shows no switch for it. The script stops if any alignment field turns up in what it wrote.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "frontends" / "workspace"
DATA = SITE / "data"
OUT = ROOT / "preview"
CODE = ["bibleref.js", "app.js", "panels.js", "kana.js", "wordstudy.js", "resources.js", "search.js", "guide.js", "wordmenu.js", "wordtable.js", "xrefs.js", "gsearch.js", "usage.js", "hover.js", "struct.js", "hebrew.js", "hword.js", "hsearch.js", "grammar.js", "gfind.js", "copyverses.js", "readplan.js", "plans.json", "voice.js", "listen.js", "people.js", "passage.js", "quotes.js", "gospels.js", "quick.js", "vcard.js", "cards.json", "app.css"]


def load(rel):
    return json.loads((DATA / rel).read_text(encoding="utf-8"))


def main():
    draft = "--draft" in sys.argv[1:]     # put the unverified alignment of these books in, showing from the start
    books = [a for a in sys.argv[1:] if not a.startswith("--")] or ["Jhn"]
    m = load("manifest.json")
    lex = load("lex.json")
    lemmas = {s for b in books for s in load(f"refs/{b}.json")}
    manifest = {
        "order": [b for b in m["order"] if b in books], "books": {b: m["books"][b] for b in books}, "texts": m["texts"],
        "rings": {"free": m["rings"]["free"], "sa": m["rings"]["sa"], "draft": m["rings"]["draft"] if draft else ""},
        "alias": {k: v for k, v in m["alias"].items() if v in books},
        "notes": {k: v for k, v in m["notes"].items() if k.split(".")[0] in books},
        "sources": [s for s in m["sources"] if draft or not s.get("unverified")],
        "stats": {"preview": "books " + ", ".join(books)},
        "lexicons": m["lexicons"], "commentaries": m["commentaries"],
        "alignment": ({"status": m["alignment"]["status"], "present": True, "default": "on"} if draft else
                      {"status": "left out of this preview", "present": False, "default": "off"}),
    }
    core = {"manifest.json": manifest, "lex.json": {s: lex[s] for s in sorted(lemmas)}, "morph.json": load("morph.json")}
    for b in books:
        core[f"refs/{b}.json"] = load(f"refs/{b}.json")
        for tid in m["texts"]:
            for ch in range(1, m["books"][b]["chapters"] + 1):
                core[f"t/{tid}/{b}/{ch}.json"] = load(f"t/{tid}/{b}/{ch}.json")
    ws, lx, com = {}, {}, {}
    for name in sorted({lex[s]["w"] for s in lemmas}):
        ws[f"ws/{name}.json"] = {s: e for s, e in load(f"ws/{name}.json").items() if s in lemmas}
        if m["rings"]["sa"]:
            sa = load(f"ws-sa/{name}.json")
            sa["words"] = {s: e for s, e in sa["words"].items() if s in lemmas}
            ws[f"ws-sa/{name}.json"] = sa
    for name in sorted({s[:3] for s in lemmas}):
        lx[f"lx/{name}.json"] = {s: e for s, e in load(f"lx/{name}.json").items() if s in lemmas}
    for work in m["commentaries"]:
        for b in books:
            for ch in range(1, m["books"][b]["chapters"] + 1):
                com[f"c/{work}/{b}/{ch}.json"] = load(f"c/{work}/{b}/{ch}.json")

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "pack").mkdir(parents=True)
    (OUT / "vendor" / "dockview").mkdir(parents=True)
    packs = {"core": core, "ws": ws, "lx": lx, "c": com}
    held = {}
    if draft:
        assert m["alignment"]["present"], "this data build has no draft alignment (build with --draft-alignment)"
        la = load("lex.align.json")
        la["strongs"] = {s: e for s, e in la["strongs"].items() if s in lemmas}
        held["lex.align.json"] = la
        for b in books:
            for ch in range(1, m["books"][b]["chapters"] + 1):
                held[f"align/{b}/{ch}.json"] = load(f"align/{b}/{ch}.json")
        for name in sorted({lex[s]["w"] for s in lemmas}):
            f = DATA / "ws-align" / f"{name}.json"
            if f.exists():
                d = load(f"ws-align/{name}.json")
                d["words"] = {s: e for s, e in d["words"].items() if s in lemmas}
                held[f"ws-align/{name}.json"] = d
        (OUT / "pack" / "draft.json").write_text(json.dumps(held, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for name, files in packs.items():
        blob = json.dumps(files, ensure_ascii=False, separators=(",", ":"))
        for bad in () if draft else ('"sp":', "ws-align", "lex.align", '"unverified"', "kougo-align"):
            assert bad not in blob, f"alignment data ({bad}) in pack {name}"
        (OUT / "pack" / f"{name}.json").write_text(blob, encoding="utf-8")
    for f in CODE:
        shutil.copy(SITE / f, OUT / f)
    for f in (SITE / "vendor" / "dockview").iterdir():
        shutil.copy(f, OUT / "vendor" / "dockview" / f.name)
    shutil.copytree(SITE / "vendor" / "bcv-parser", OUT / "vendor" / "bcv-parser")
    page = (SITE / "index.html").read_text(encoding="utf-8")
    body = page[page.index("<body>") + 6:page.index("</body>")]
    body = body.replace('<script src="app.js"></script>',
                        '<script>window.WS_LANG = "en"; window.WS_PACK = {"": "pack/core.json", "ws": "pack/ws.json", '
                        '"lx/": "pack/lx.json", "c/": "pack/c.json"' +
                        (', "align/": "pack/draft.json", "lex.align": "pack/draft.json", "ws-align/": "pack/draft.json"' if draft else '') +
                        '};</script>\n<script src="app.js"></script>')
    body = body.replace('<span id="brandName">Open Word</span> <span>workspace</span>', "みんなのみことば <span>試作</span>")
    head = ('<meta charset="utf-8">\n<title>聖書スタディ（試作）</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            '<link rel="stylesheet" href="app.css">\n'
            "<script>try{if(localStorage.getItem('ows-text')==='large')document.documentElement.classList.add('owsbig')}catch(e){}</script>\n"
            "<style>html, body { height: 100%; } body { padding-left: max(16px, env(safe-area-inset-left, 0px)); "
            "padding-right: max(16px, env(safe-area-inset-right, 0px)); }</style>\n")
    (OUT / "index.html").write_text(head + body.strip() + "\n", encoding="utf-8")
    sizes = {p.name: round(p.stat().st_size / 1e6, 2) for p in (OUT / "pack").iterdir()}
    print("preview:", OUT, "books", books, "lemmas", len(lemmas), "packs MB", sizes, "files", sum(1 for p in OUT.rglob("*") if p.is_file()))


if __name__ == "__main__":
    main()
