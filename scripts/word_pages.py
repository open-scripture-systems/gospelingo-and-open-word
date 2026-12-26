"""The Open Concordance (words/): one Greek or Hebrew word, every verse it stands in, and its words in each language.

Nothing is linked here. The links are the Study Workspace's own (scripts/text_links.py, scripts/bsb_links.py and the
Kougo-yaku alignment), read chapter by chapter from the built workspace and turned round: from "this verse has these links"
to "this word has these verses". docs/CONCORDANCE.md says what the files hold and how to add a language.

build(site) writes, under site/words/:
    <G26>.html              the address to share, words/G26: names the word for link previews, then opens the page on it
    data/index.json         every word: [number, word, in Latin letters, English gloss, times it stands in the text]
    data/<G002>.json        the words G20 to G29, each with its verses and, per language, its renderings and their places
    data/find-<lang>.json   an ordinary word of that language -> the numbers it renders, with counts
    data/forms-<g|h>.json   an inflected form, without its accents or points -> its numbers
    data/about.json         which Bible stands for each language, and how much of it is linked

    python3 scripts/word_pages.py --table es    print one language as a flat table (verse, number, word, place)
    python3 scripts/word_pages.py --coverage    print the table of docs/CONCORDANCE.md again, after links were added
"""
import html
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from text_links import FR, ES, bare  # noqa: E402  (the lists of small words the links were filtered with)

BUILT = ROOT / "frontends" / "workspace" / "data"
# One Bible stands for a language in each testament: the first of its row that has word links there, unless a later one has MORE times as
# many links in that testament. So Spanish and Chinese keep the Bible they open on (the older one has only 1.1 to 1.3 times as many). A new
# language is a new row here once its links are in the workspace (docs/CONCORDANCE.md).
# These files are offered to other projects. The Kougo-yaku links are not for reuse until a person has read them (SOURCES.md, decided
# 2026-11-17 and 2026-12-09), so they are not in the Japanese row. With that decided, "kougo" after "jpnm" gives Japanese the Kougo-yaku
# in the New Testament (89,106 links to 48,207) and leaves it the Freedom Bible in the Old.
MORE = 1.5
LANGUAGES = [  # code, name in its own language, name in English, texts by preference
    ("en", "English", "English", ["bsb"]),
    ("ja", "日本語", "Japanese", ["jpnm"]),
    ("es", "Español", "Spanish", ["pdt", "spa"]),
    ("zh", "中文", "Chinese", ["ccb", "cmn"]),
    ("fr", "Français", "French", ["fra"]),
    ("ur", "اردو", "Urdu", ["urd"]),
]
BIBLES = {"bsb": "Berean Standard Bible", "jpnm": "フリーダム・バイブル", "kougo": "口語訳", "pdt": "Palabra de Dios para ti",
          "spa": "Reina-Valera 1909", "ccb": "当代译本", "cmn": "新标点和合本", "fra": "Louis Segond 1910", "urd": "Open Urdu Contemporary Version"}
# Taken off the ends of a rendering, so that "of love" and "love" count as one; a rendering of small words only stays whole.
SMALL = {
    "en": set("the a an of in to and for with from by on at as that is are was were be been am i he she it we you they his her its our "
              "your their my me him them us who whom whose which this these those will shall would should may might has have had do does did "
              "but or so then there into upon".split()),
    "es": set(ES["small"]), "fr": set(FR["small"]),
}
UNSPACED = ("ja", "zh")
GREEK = dict(zip("αβγδεζηθικλμνξοπρσςτυφχψω", "a b g d e z ē th i k l m n x o p r s s t y ph ch ps ō".split()))


def number(strong):
    """The plain Strong's number of an extended one: H2617A and H2617B are H2617. None for the grammar codes (H9000 on)."""
    m = re.match(r"([GH])0*(\d+)", strong or "")
    return m.group(1) + m.group(2) if m and int(m.group(2)) < 9000 else None


def fold(word):
    """Small letters without accents, points or marks, as a reader may type them."""
    return "".join(c for c in unicodedata.normalize("NFD", word.lower()) if unicodedata.category(c)[0] in "LN").replace("ς", "σ")


def latin(word):
    """A Greek word in Latin letters: ἀγάπη agapē, ἁμαρτία hamartia, ἄγγελος angelos, πνεῦμα pneuma."""
    out, rough = [], False
    for c in unicodedata.normalize("NFD", word.lower()):
        rough = rough or c == "̔"
        if c == "̈" and out:
            out[-1] = "y" if out[-1] == "u" else out[-1]
        if c in GREEK:
            t = GREEK[c]
            if c == "υ" and out and out[-1] in ("a", "e", "o", "ē"):
                t = "u"
            if c in "γκχξ" and out and out[-1] == "g":
                out[-1] = "n"
            out.append(t)
        elif c in " -":
            out.append(c)
    s = "".join(out)
    if s[:1] == "r":
        return "rh" + s[1:]
    return "h" + s if rough and "̔" in unicodedata.normalize("NFD", word)[:4] else s


def points(word):
    """A Hebrew word without its accents; the vowel points stay."""
    return re.sub("[֑-ֽ֯]", "", word)


def trimmed(lang, text):
    """A rendering without the small words at its ends."""
    if lang in UNSPACED or lang not in SMALL:
        return text
    words = re.sub(r"[’']s\b|[’']$", "", text).split() if lang == "en" else text.split()
    a, b = 0, len(words)
    while a < b and words[a].lower() in SMALL[lang]:
        a += 1
    while b > a and words[b - 1].lower() in SMALL[lang]:
        b -= 1
    return " ".join(words[a:b]) or text


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def plain(verse):
    """A verse as the reader sees it: the Kougo-yaku keeps its furigana beside each run."""
    return verse if isinstance(verse, str) else "".join(run[0] for run in verse)


def testament(manifest, book):
    """The letter of the words of a book: G in the New Testament, H in the Old."""
    return "H" if manifest["books"][book].get("ot") else "G"


def pick(counts):
    """The text of one testament out of [(text id, links)], by preference; None when none has links."""
    best = None
    for tid, n in counts:
        if n and (best is None or n >= best[1] * MORE):
            best = (tid, n)
    return best and best[0]


def chosen(manifest, built):
    """[(code, name, English name, {"G": text id, "H": text id})] for the languages this build has links for."""
    out, texts = [], manifest["texts"]
    for code, own, english, ids in LANGUAGES:
        ids = [t for t in ids if texts.get(t, {}).get("links")]
        n = {t: Counter() for t in ids}
        for t in ids:
            for book in manifest["order"]:
                for file in (built / texts[t]["links"]["path"] / book).glob("*.json"):
                    n[t][testament(manifest, book)] += sum(map(len, load(file)["verses"].values()))
        own_texts = {k: pick([(t, n[t][k]) for t in ids]) for k in "GH"}
        own_texts = {k: t for k, t in own_texts.items() if t}
        if own_texts:
            out.append((code, own, english, own_texts))
    return out


def books_of(manifest, tids):
    """[(book, text id, path of its links)] in Bible order, for the books whose testament has a linked Bible."""
    return [(b, tids[k], manifest["texts"][tids[k]]["links"]["path"]) for b in manifest["order"] for k in [testament(manifest, b)] if k in tids]


def bibles(a):
    """The Bible or Bibles of a language as the guide names them."""
    g, h = a["bible"].get("G"), a["bible"].get("H")
    return g if g == h else ", ".join(f"{b} ({t})" for b, t in ((g, "New Testament"), (h, "Old Testament")) if b)


def originals(built, order):
    """Every word of the Greek and Hebrew texts: {number: its verses in Bible order}, {number: times}, and
    {number: Counter of extended numbers}, {form: {number}}."""
    verses, times, senses, forms = defaultdict(list), Counter(), defaultdict(Counter), {"G": defaultdict(set), "H": defaultdict(set)}
    for book in order:
        for tid in ("hbo", "grc"):
            for path in sorted((built / "t" / tid / book).glob("*.json"), key=lambda p: int(p.stem)):
                for v in load(path)["verses"]:
                    ref = f"{book}.{path.stem}.{v['v']}"
                    for w in v["w"]:
                        n = number(w.get("s"))
                        if not n:
                            continue
                        times[n] += 1
                        senses[n][w["s"]] += 1
                        forms[n[0]][fold(w["t"])].add(n)
                        if not verses[n] or verses[n][-1] != ref:
                            verses[n].append(ref)
    return verses, times, senses, forms


def names(built, senses):
    """{number: (word, in Latin letters, English gloss)}: of the sense used most, with the glosses of up to three senses
    that each make up a tenth of its uses or more."""
    greek = {k: (e["l"], latin(e["l"]), e["g"]) for k, e in load(built / "lex.json").items()}
    hebrew = {s: (points(l), x.replace(".", ""), g) for s, l, x, g, _ in load(built / "hidx.json")}
    out = {}
    for n, count in senses.items():
        rows = [r for r in ((greek if n[0] == "G" else hebrew).get(s) for s, _ in count.most_common()) if r]
        named = [r for r in rows if r[0]]
        if not named:
            continue
        glosses, table = [], greek if n[0] == "G" else hebrew
        for r in [named[0]] + [table[s] for s, c in count.most_common()[1:] if s in table and c * 10 >= sum(count.values())]:
            g = r[2].split(":")[0].strip()
            if g and (not glosses or "(" not in g) and g.lower() not in (x.lower() for x in glosses):
                glosses.append(g)
        out[n] = (named[0][0], named[0][1], ", ".join(glosses[:3]))
    return out


def renderings(built, lang, books):
    """{number: [(verse of the original, verse here or None, shown text, trimmed text, places)]} for one language."""
    out = defaultdict(list)
    for book, tid, path in books:
        for file in sorted((built / path / book).glob("*.json"), key=lambda p: int(p.stem)):
            text = load(built / "t" / tid / book / file.name)["v"]
            for v, links in load(file)["verses"].items():
                verse = plain(text[v])
                for l in links:
                    shown = ("…" if lang in UNSPACED else " … ").join(verse[a:b] for a, b in l["sp"])
                    if not shown.strip("… "):
                        continue
                    ref = f"{book}.{file.stem}.{l.get('ov', v)}"
                    for n in {number(s) for s in l["s"]} - {None}:
                        out[n].append((ref, int(v) if l.get("ov") else None, shown, trimmed(lang, shown), l["sp"]))
    return out


def renumbered(built, books):
    """{chapter: {verse of the original: verse here}} where a Bible counts the verses of a chapter in its own way (Louis Segond
    counts the title of a Psalm). Where all links of a chapter agree on one step, the key "+" holds it for the other verses."""
    out = {}
    for file in sorted(f for book, _, path in books for f in (built / path / book).glob("*.json")):
        seen = {str(l["ov"]): int(v) for v, links in load(file)["verses"].items() for l in links if l.get("ov")}
        if seen:
            steps = {here - int(v) for v, here in seen.items()}
            out[f"{file.parent.name}.{file.stem}"] = {"+": steps.pop()} if len(steps) == 1 else seen
    return out


def collect(built=BUILT):
    """The whole concordance: (languages, {number: entry}, {lang: {ordinary word: Counter}}, forms, coverage)."""
    manifest = load(built / "manifest.json")
    order = manifest["order"]
    langs = chosen(manifest, built)
    verses, times, senses, forms = originals(built, order)
    named = names(built, senses)
    words = {n: {"id": n, "word": w, "latin": x, "gloss": g, "count": times[n],
                 "senses": [s for s, _ in senses[n].most_common()], "verses": verses[n], "in": {}}
             for n, (w, x, g) in named.items()}
    find, about = {}, []
    for code, own, english, tids in langs:
        mine = books_of(manifest, tids)
        rows, back = renderings(built, code, mine), defaultdict(Counter)
        reached, linked = {"G": 0, "H": 0}, 0
        for n, found in rows.items():
            if n not in words:
                continue
            at = {ref: i for i, ref in enumerate(verses[n])}
            found = [r for r in found if r[0] in at]
            if not found:
                continue
            groups, shapes = Counter(), defaultdict(Counter)
            for _, _, _, short, _ in found:
                groups[short.lower()] += 1
                shapes[short.lower()][short] += 1
            ranked = [k for k, _ in sorted(groups.items(), key=lambda kv: (-kv[1], kv[0]))]
            rank = {k: i for i, k in enumerate(ranked)}
            places = sorted([[at[ref], rank[short.lower()], [x for sp in spans for x in sp]] + ([here] if here else [])
                             for ref, here, _, short, spans in found], key=lambda p: (p[0], p[2]))
            words[n]["in"][code] = {"words": [[shapes[k].most_common(1)[0][0], groups[k]] for k in ranked], "places": places}
            linked += len(found)
            reached[n[0]] += 1
            for k, c in groups.items():
                if code in UNSPACED:
                    keys = {fold(k)}
                else:
                    parts = k.split()
                    keys = {bare(p) if code == "ur" else fold(p) for p in parts if len(parts) == 1 or p not in SMALL.get(code, ())}
                for key in keys - {""}:
                    back[key][n] += c
        find[code] = back
        books = sorted({r[0].split(".")[0] for f in rows.values() for r in f}, key=order.index)
        about.append({"code": code, "name": own, "english": english, "text": tids, "bible": {k: BIBLES[t] for k, t in tids.items()}, "links": linked,
                      "greek": reached["G"], "hebrew": reached["H"], "books": len(books),
                      "chapters": len({r[0].rsplit(".", 1)[0] for f in rows.values() for r in f}),
                      "numbers": renumbered(built, mine)})
    return langs, words, find, forms, about


def shard(n):
    """G26 is in G002.json with G20 to G29."""
    return n[0] + "%03d" % (int(n[1:]) // 10)


STUB = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:site_name" content="Open Scripture Systems">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
{image}<meta name="twitter:card" content="summary_large_image">
<script>location.replace("./?w={n}" + location.search.replace(/^[?]/, "&") + location.hash)</script>
</head>
<body><p><a href="./?w={n}">{title}</a></p><p>{desc}</p></body>
</html>
"""


def stub(e, about, url, image):
    """The page behind words/G26. Link previews do not run scripts, so the word and its renderings stand in it."""
    said = [f"{a['english']} {e['in'][a['code']]['words'][0][0]}" for a in about if a["code"] in e["in"]]
    title = f"{e['word']} ({e['latin']}), {e['gloss']}: {e['id']} | Open Concordance"
    desc = f"Every verse with {e['word']}, and its words in other languages: {', '.join(said)}." if said else f"Every verse with {e['word']}."
    x = lambda s: html.escape(s, quote=True)
    return STUB.format(title=x(title), desc=x(desc), url=url + e["id"], n=e["id"], image=image)


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build(site, url="https://open-scripture-systems.github.io/words/", image="", built=BUILT):
    """Write the data and the addresses into site/words/. Returns the number of words."""
    out = Path(site) / "words"
    _, words, find, forms, about = collect(built)
    order = sorted(words, key=lambda n: (n[0], int(n[1:])))
    shards = defaultdict(dict)
    for n in order:
        shards[shard(n)][n] = words[n]
        (out / f"{n}.html").write_text(stub(words[n], about, url, image), encoding="utf-8")
    for name, group in shards.items():
        write(out / "data" / f"{name}.json", group)
    write(out / "data" / "index.json", [[n] + [words[n][k] for k in ("word", "latin", "gloss", "count")] for n in order])
    for code, back in find.items():
        write(out / "data" / f"find-{code}.json", {k: dict(c.most_common()) for k, c in sorted(back.items())})
    for letter, table in forms.items():
        write(out / "data" / f"forms-{letter.lower()}.json", {f: sorted(ns & words.keys()) for f, ns in sorted(table.items()) if f and ns & words.keys()})
    write(out / "data" / "about.json", {"books": [[b, load(built / "manifest.json")["books"][b]["en"]] for b in load(built / "manifest.json")["order"]], "languages": about})
    shutil.copy(ROOT / "data" / "text-links" / "CONCORDANCE-LICENSE.txt", out / "data" / "LICENSE.txt")
    return len(words)


def table(code):
    """One language as rows of verse, number, word as printed, and its place in the verse (characters, from 0)."""
    manifest = load(BUILT / "manifest.json")
    langs = {l[0]: l for l in chosen(manifest, BUILT)}
    if code not in langs:
        sys.exit(f"no links for {code}; there are: {', '.join(langs)}")
    mine = books_of(manifest, langs[code][3])
    print("verse\tstrongs\tword\tplace\toriginal_verse")
    rows = [(ref, here, n, shown, spans) for n, found in renderings(BUILT, code, mine).items() for ref, here, shown, _, spans in found]
    book = {b: i for i, b in enumerate(manifest["order"])}
    rows.sort(key=lambda r: (book[r[0].split(".")[0]], [int(x) for x in r[0].split(".")[1:]], r[4]))
    for ref, here, n, shown, spans in rows:
        own = ref if here is None else ref.rsplit(".", 1)[0] + f".{here}"
        print(own, n, shown, ",".join(f"{a}-{b}" for a, b in spans), ref, sep="\t")


def runs(numbers):
    """[1, 2, 3, 7] as "1 to 3, 7"."""
    out = []
    for n in sorted(numbers):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(str(a) if a == b else f"{a} to {b}" for a, b in out)


def coverage(built=BUILT):
    """The rows of the table in docs/CONCORDANCE.md: what each language has, and its chapters with no links."""
    manifest = load(built / "manifest.json")
    langs, _, _, _, about = collect(built)
    rows = []
    for (_, _, _, tids), a in zip(langs, about):
        empty = defaultdict(list)
        for book, tid, path in books_of(manifest, tids):
            for text in (built / "t" / tid / book).glob("*.json"):
                links = built / path / book / text.name
                if not links.exists() or not any(load(links)["verses"].values()):
                    empty[book].append(int(text.stem))
        n = sum(map(len, empty.values()))
        whole = [t for k, t in (("H", "The whole Old Testament"), ("G", "The whole New Testament")) if k not in tids]
        gone = whole[0] if whole else "None" if not n else \
            f"{n} chapter{'s' if n > 1 else ''} with no links: " + "; ".join(f"{manifest['books'][b]['en']} {runs(c)}" for b, c in empty.items())
        rows.append(f"| {a['english']} | {bibles(a)} | {a['links']:,} | {a['greek']:,} | {a['hebrew']:,} | {gone} |")
    return "\n".join(rows)


if __name__ == "__main__":
    if "--coverage" in sys.argv:
        print(coverage())
    elif "--table" in sys.argv:
        try:
            table(sys.argv[sys.argv.index("--table") + 1])
        except BrokenPipeError:
            os._exit(0)
    else:
        print(build(ROOT / "site"), "words")
