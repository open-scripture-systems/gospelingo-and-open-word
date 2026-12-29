"""Word links from a Bible of the Study Workspace to its Greek and Hebrew words, for every text but the Kougo-yaku.

One reader and one file format for every language: a text is one row in TEXTS below, not a copy of this code. Today the
Open Chinese Contemporary Bible (ccb), the Chinese Union Version (cmn), Louis Segond 1910 (fra), the Palabra de Dios para ti
(pdt), the Reina-Valera 1909 (spa) and the Open Urdu Contemporary Version (urd). The links are bcv-commons part-alignments
(https://huggingface.co/datasets/bcv-commons/part-alignments, CC BY 4.0, made by anaf on MACULA), read at a pinned
revision. A program made them and no person has checked them. Only the published data is used: no code of anaf is
copied; the file format and the "stem" fold rule are written from the dataset card.

    python3 scripts/text_links.py --fetch      download the dataset files into data/raw/text-links (gitignored)
    python3 scripts/build_workspace.py         the Bible texts and the Greek and Hebrew words the links point at
    python3 scripts/text_links.py --refresh    write data/text-links/<text>.tsv (Chinese needs `pip install jieba==0.42.1`, MIT)
    python3 scripts/text_links.py              check the files against the built workspace

A build reads only data/text-links/<text>.tsv, so it needs neither the download nor jieba. Each line is

    <verse>[>n] TAB <pin> TAB <word>:<start>-<end>[,<start>-<end>...] ...

<word> is the number the workspace gives the Greek or Hebrew word in that verse, start and end are character offsets in the
verse as the workspace shows it, and <pin> is a hash of that verse and of its Greek or Hebrew words: when either changes, the
verse loses its links instead of showing them on the wrong words. >n stands where the workspace files the Hebrew of a verse under
another number of the same chapter: Louis Segond counts the title of a Psalm as a verse, so its Psa.51.3 is Hebrew verse 1.

What is left out, and why (measured in data/text-links/README.md):
- a chapter whose text is not the one the links were made on (compared by the dataset's chapter fingerprints). The text
  that was linked is read as well, and only the words that differ lose their link (linked_text() and carried() below);
- function words of the Greek and Hebrew (articles, prepositions, particles), and a link that holds only small words of
  the translation;
- links the dataset's own signals call weak: another method than the strong ones, a pair of words linked only once, one
  method alone where the pair is not a usual one for that word;
- a translation word that two original words claim;
- for Chinese, the links are made on single characters: a link grows to the whole word (jieba), so no word is shown cut; a
  phrase that the word list holds as one entry is divided where the links divide it (神 | 爱 | 世人).
"""
import argparse
import hashlib
import json
import logging
import re
import sys
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import workspace_books  # noqa: E402

RAW = ROOT / "data" / "raw" / "text-links"
OUT = ROOT / "data" / "text-links"
LINKED = "https://bible.helloao.org/api"   # Free Use Bible API: the text the dataset was made on, by the same edition ids
BUILT = ROOT / "frontends" / "workspace" / "data"
DATASET, REVISION = "bcv-commons/part-alignments", "ecf8b10a4893c54e3afebb5790c22ca9b8380315"            # 2026-12-21
META, META_REVISION = "bcv-commons/part-alignments-meta", "00276fb86eca427cd2110c4ac052ae8146647a5e"     # 2026-12-15

# text id of the workspace -> the same text in the dataset: its folder, its verse map, and how its words are read
ZH = {"words": "jieba", "strong": "E", "trim": "的了",
            "small": set("的了着是在他我你她它们这那有就也都又和与并把被将从向对为以所不要而其此上下里中来去一个之于着过得地却便乃因必若")}
ES = {"words": "spaces", "strong": "EGx", "trim": "",
            "small": set("el la los las lo un una unos unas de del a á al en con por para y é e ó o u que se su sus mas pues porque como no ni si "
                         "le les me te nos os mi tu él ella ellos ellas ello yo tú vosotros nosotros mí ti sí este esta esto estos estas ese esa "
                         "eso aquel aquella aquellos aquellas es son era fué ha han he había sobre hasta desde entre sin cuando también ya más fue".split())}


def bare(word):
    """A word without vowel marks, in small letters. The dataset writes Urdu without them, and with ئ as ی and a mark."""
    s = unicodedata.normalize("NFD", word.lower()).replace("\u064a", "\u06cc")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def small_words(name):
    """The small words of one language, one a line; the first line names the source and the licence."""
    return {bare(l.strip()) for l in (OUT / name).read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "#"}


# counted: the dataset gives this edition no pair counts, so they are counted here (as for Chinese)
# no: the words that say "not" or "without"; none: the words that say "never, nothing, nobody" only together with a "not"
FR = {"words": "spaces", "strong": "EGx", "trim": "", "counted": True, "small": small_words("small-fra.txt"),
      "no": set("ne n pas point non ni sans jamais".split()), "none": set("jamais rien personne aucun aucune nul nulle".split()),
      "own": tuple("in im ir ill dés mé".split()), "first": {}, "before": {"sans", "non"}, "refuse": {("irrevocable", 8133), ("defendirent", 3853)},
      # the words a hyphen joins to a verb or a noun without making one word of the two (lève-toi, ce jour-là)
      "clitic": {bare(w) for w in "je tu il elle on nous vous ils elles le la les lui leur moi toi soi en y t là ci ce même mêmes à".split()}}
UR = {"words": "spaces", "strong": "EGx", "trim": "", "counted": True, "small": small_words("small-urd.txt") | {"بے"},
      "no": {bare(w) for w in "نہ نہیں مت بے بغیر بلا نا غیر".split()}, "none": {bare("ہرگز")}, "own": ("بے", "نا", "غیر", "لا"), "clitic": set(), "before": set(), "refuse": {(bare("انکار"), 14), (bare("ناراست"), 8505)},
      # first halves written apart from their word: بے (without) before any word, ہم (together) before بستری
      "first": {"بے": None, "ہم": {"بستری"}}}
TEXTS = {
    "ccb": dict(ZH, folder="c/cmn/cmn_cbs", verses="_versification_eng"),
    "cmn": dict(ZH, folder="c/cmn/cmn_cu1", verses="_versification_eng+JHN7-52"),
    "fra": dict(FR, folder="f/fra/fra_lsg", verses="_versification_orgw+ECC-lsg+HOS-eng+2CO13-13+ACT19-40"),
    "pdt": dict(ES, folder="s/spa/spa_pdt", verses="_versification_eng+2CO13-13"),
    "spa": dict(ES, folder="s/spa/spa_r09", verses="_versification_eng+3JN1-14+REV12-17"),
    "urd": dict(UR, folder="u/urd/urd_oucv", verses="_versification_eng+REV12-17"),
}
# The words that say "not" in the originals (Strong's numbers: no, not, no one, nor, never, not yet; Hebrew and Aramaic no, there is no, without)
# and the characters that say it in Chinese. A 不 that stands for one of these words is not part of the word beside it.
NOT = {"grc": {3361, 3364, 3365, 3366, 3367, 3368, 3369, 3371, 3380, 3381, 3383, 3387, 3756, 3760, 3761, 3762, 3763, 3764, 3765, 3766, 3768, 3777, 3780},
       "hbo": {369, 408, 409, 1077, 1097, 1115, 3808, 3809}}
NOT_ZH = "不没未勿无莫"
# The words for "without" (ἄνευ, χωρίς, זולה) are a "not" too where a translation can say them with sans or بغیر: only in the texts with "counted"
WITHOUT = {"grc": {427, 5565}, "hbo": {2108}}
# Words that say "not" themselves, where a translation can say it with a separate "not" (ἀπιστέω: ne crurent point; ἄσβεστος: qui ne
# s'éteint point). Set by reading every pair of word and link that stands beside a "not" in the French and the Urdu text (2026-12-24).
PRIVATIVE = {"grc": {50, 121, 175, 177, 278, 379, 544, 545, 569, 571, 762, 765, 815, 818, 866, 886}, "hbo": {6189, 7908}}
HEBREW = "_versification_eng"   # the verse numbers the workspace files the Hebrew under (TAHOT's English ones)
NT = "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()
OT = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN "
      "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()


def books():
    """{USFM book: (workspace book code, "grc" or "hbo")}, in canon order."""
    nt, alias = workspace_books.table()
    ot, _ = workspace_books.ot_table(set(alias))
    out = {u: (c, "hbo") for u, c in zip(OT, ot)}
    out.update({u: (c, "grc") for u, c in zip(NT, nt)})
    return out


# ---------- the committed file ----------
def pin(text, words):
    """A hash of a verse and of the forms of its Greek or Hebrew words, in order."""
    return hashlib.sha256((text + "\n" + " ".join(words)).encode("utf-8")).hexdigest()[:8]


def read(tid):
    """{verse: (pin, [(word number, [[start, end], ...]), ...])} of one text, or {} when it has no links."""
    path, out = OUT / f"{tid}.tsv", {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        ref, p, links = line.split("\t")
        out[ref.partition(">")[0]] = (p, [(int(i), [[int(x) for x in s.split("-")] for s in spans.split(",")])
                        for i, _, spans in (e.partition(":") for e in links.split())])
    return out


def elsewhere(tid):
    """{verse: number of the verse that holds its original words}, only where the two numbers differ."""
    path = OUT / f"{tid}.tsv"
    refs = [l.split("\t", 1)[0].partition(">") for l in path.read_text(encoding="utf-8").splitlines() if l[0] != "#"] if path.exists() else []
    return {ref: int(n) for ref, _, n in refs if n}


def chapter(tid, book, ch, built=BUILT):
    """(source text id, {verse: text}, {verse: [Greek or Hebrew word, ...]}) of one built chapter; words carry n, s, t."""
    text = json.loads((built / "t" / tid / book / f"{ch}.json").read_text(encoding="utf-8"))["v"]
    grc = built / "t" / "grc" / book / f"{ch}.json"
    src = "grc" if grc.exists() else "hbo"
    rows = json.loads((built / "t" / src / book / f"{ch}.json").read_text(encoding="utf-8"))["verses"]
    return src, {int(v): t for v, t in text.items()}, {
        x["v"]: [{"n": w.get("i") or w.get("n"), "s": w.get("s", ""), "t": w["t"], "x": w.get("x") if src == "grc" else None}
                 for w in x["w"] if w.get("i") or w.get("n")] for x in rows}


NOTE = {"bsb": ("publisher", "The publisher's own translation tables.")}   # the other texts: links made by a program


def write_chapters(tid, built, write):
    """links/<text>/<Book>/<n>.json for every chapter of the text, in the shape of the Kougo-yaku's align/ files. Returns
    (links written, verses whose text or original words changed since the links were made)."""
    data, other, n, stale = read(tid), elsewhere(tid), 0, 0
    status, note = NOTE.get(tid, ("unverified", "Machine links. No person has checked them."))
    for path in sorted((built / "t" / tid).glob("*/*.json")):
        book, ch = path.parent.name, int(path.stem)
        _, text, words = chapter(tid, book, ch, built)
        verses, count = {}, 0
        for v, t in text.items():
            got = data.get(f"{book}.{ch}.{v}")
            if not got:
                continue
            at = other.get(f"{book}.{ch}.{v}")   # the original's own verse number, where it is another one
            ws = words.get(at or v, [])
            if got[0] != pin(t, [w["t"] for w in ws]):
                stale += 1
                continue
            strong = {w["n"]: w["s"] for w in ws}
            verses[str(v)] = [dict({"g": [i], "s": [strong[i]], "sp": sp}, **({"ov": at} if at else {})) for i, sp in got[1]]
            count += len(got[1])
        write(built / "links" / tid / book / f"{ch}.json",
              {"status": status, "note": note, "verses": verses, "count": {"m": count}})
        n += count
    return n, stale



def without(tid, built=BUILT):
    """The built chapters of a text that have no link, as the page names them (Book/n): there it takes another Bible of the language."""
    order = {b: i for i, (b, _) in enumerate(books().values())}
    none = [p for p in (built / "links" / tid).glob("*/*.json") if not json.loads(p.read_text(encoding="utf-8"))["count"]["m"]]
    return [f"{p.parent.name}/{p.stem}" for p in sorted(none, key=lambda p: (order[p.parent.name], int(p.stem)))]


# ---------- making it from the dataset ----------
def fetch():
    from anaf_links import _get
    _get(DATASET, REVISION, "bcv_tokenize.py", str(RAW / "bcv_tokenize.py"))
    for u in OT + NT:
        _get(DATASET, REVISION, f"_index/{u}.json", str(RAW / "_index" / f"{u}.json"))
        if u in NT:
            _get(DATASET, REVISION, f"_index/{u}_units.json", str(RAW / "_index" / f"{u}_units.json"))
    for t in TEXTS.values():
        fp = RAW / t["folder"] / "_fingerprints.txt"
        _get(DATASET, REVISION, f"{t['folder']}/_fingerprints.txt", str(fp))
        for u, row in prints(t).items():
            name = f"{t['folder']}/{u}_{row[0]}"
            _get(DATASET, REVISION, name + ".json", str(RAW / (name + ".json")))
            _get(META, META_REVISION, name + ".meta.json", str(RAW / (name + ".meta.json")))
            lab = f"_index/verses/{t['verses']}/{u}.json"
            _get(DATASET, REVISION, lab, str(RAW / lab))
    print("fetched into", RAW.relative_to(ROOT))


def load(*rel):
    return json.loads(RAW.joinpath(*rel).read_text(encoding="utf-8"))


def prints(t):
    """{USFM book: [the book's fingerprint, date, one fingerprint per chapter ...]}"""
    lines = (RAW / t["folder"] / "_fingerprints.txt").read_text(encoding="utf-8").splitlines()
    return {l.split()[0]: l.split()[1:] for l in lines if l.strip()}


def letters(word):
    s = unicodedata.normalize("NFD", word)
    return "".join(c for c in s if unicodedata.category(c) in ("Lu", "Ll", "Lo")).lower().replace("ς", "σ")


def number(strong):
    m = re.search(r"\d+", strong)
    return int(m.group()) if m else 0


def originals(entry, units, words, greek):
    """{token of the dataset's index: word number of the workspace} for one verse. The dataset counts the words of Nestle
    1904 and of MACULA Hebrew, the workspace those of the SBLGNT and of TAHOT, so no number is carried over: Greek words are
    matched by their letters in order, Hebrew content words by their Strong's number in order. What does not match has no link."""
    toks = entry["tokens"]
    if greek:
        form = defaultdict(str)
        for at, u in enumerate(units):
            form[entry["unit_token"][at]] += u[1]
        mine, a, b = list(range(len(toks))), [letters(form[k]) for k in range(len(toks))], [letters(w["t"]) for w in words]
    else:
        mine = [k for k, t in enumerate(toks) if t[2]]
        a, b = [number(toks[k][1].split("+")[0]) for k in mine], [number(w["s"]) for w in words]
    out = {}
    for op, a0, a1, b0, b1 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or (greek and op == "replace" and a1 - a0 == b1 - b0):
            for x, y in zip(range(a0, a1), range(b0, b1)):
                # another spelling of the same word (movable nu, an elision): only when the Strong's number is the same
                if op == "equal" or number(toks[mine[x]][1]) == number(words[y]["s"]) != 0:
                    out[mine[x]] = words[y]["n"]
    return out


def offsets(text, toks):
    """(start, end) of each token in the verse, read in order. The tokens carry no vowel marks and the Urdu text does: they are
    looked up in the text without its marks, and the marks stay with the letter they stand on (as in anaf_links.py)."""
    keep_, plain, marks = [], [], {c for t in toks for c in t if unicodedata.category(c) == "Mn"}
    for i, c in enumerate(text):
        if unicodedata.category(c) != "Mn" or c in marks:
            keep_.append(i)
            plain.append(c)
    plain, out, at = "".join(plain), [], 0
    for t in toks:
        i = plain.find(t, at)
        assert i >= 0, (t, text)
        end = keep_[i + len(t) - 1] + 1
        while end < len(text) and unicodedata.category(text[end]) == "Mn":
            end += 1
        out.append((keep_[i], end))
        at = i + len(t)
    return out


def positions(span):
    out = []
    for part in span.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def whole_words(text, off, linked, trim, small):
    """A function that grows a link's token positions to the whole Chinese words they
    stand in, without a 的 or 了 at the edge. The word list joins phrases (神爱世人 is one entry, 天地 another): where the
    strong links divide such an entry between them from its first character on, each keeps its own part."""
    import jieba
    jieba.setLogLevel(logging.ERROR)
    at, word_of = 0, {}
    for n, w in enumerate(jieba.cut(text)):
        word_of.update({c: n for c in range(at, at + len(w))})
        at += len(w)
    members = defaultdict(set)
    for k, (start, _) in enumerate(off):
        members[word_of[start]].add(k)
    char = lambda k: text[off[k][0]:off[k][1]]
    piece = {}   # a character of a divided entry -> the characters that go with it
    for ks in members.values():
        parts = [ks & set(p) for p in linked if ks & set(p)]
        owner = {k: n for n, part in enumerate(parts) for k in part}
        if len(parts) < 2 or sum(map(len, parts)) != len(owner) or min(ks) not in owner:
            continue
        for k in sorted(ks):   # a character no link holds goes with the one before it (世 of 神 | 爱 | 世人 takes 人), a small word with none
            if k not in owner and char(k) not in small and k - 1 in owner:
                owner[k] = owner[k - 1]
        piece.update({k: {q for q in owner if owner[q] == owner[k]} for k in owner})
    def grow(pos):
        out = sorted({k for q in pos for k in piece.get(q) or members[word_of[off[q][0]]]})
        while out and char(out[0]) == trim[:1]:
            out = out[1:]
        while len(out) > 1 and char(out[-1]) in trim:
            out = out[:-1]
        return out
    return grow


# Section headings that stood inside a verse of the Union Version when it was linked; the API carries this text without them now. They
# are here only so that the fingerprint can be computed: {chapter: (verse, how many pieces of its text come before, heading)}. Each was
# found by trying: a heading counts when the chapter then has the dataset's fingerprint. It is never shown and holds no link.
HEADINGS = {"cmn_cu1": {
    "1SA.25": (1, 2, "大卫和亚比该"), "2SA.12": (15, 1, "大卫的儿子夭折"), "2CH.24": (14, 1, "耶何耶大的政策被废弃"), "ISA.9": (1, 1, "未来的君王"),
    "ISA.59": (15, 2, "耶和华准备拯救他的子民"), "DAN.11": (2, 1, "南方王和北方王"), "OBA.1": (1, 1, "耶和华要惩罚以东"), "MIC.5": (5, 1, "解救和惩罚"),
    "LUK.9": (43, 1, "耶稣第二次预言他的死"), "JHN.12": (36, 1, "犹太人的不信"), "JHN.16": (4, 1, "圣灵的工作"), "ACT.9": (19, 1, "扫罗在大马士革传道"),
    "ACT.14": (20, 1, "回到叙利亚的安提阿"), "1CO.12": (31, 1, "爱"), "1TI.6": (2, 1, "假道理和真财富")}}


def linked_text(T, t, u, ch, want):
    """{verse: text} of a chapter as the links were made on it, or None. Where the workspace shows another text (a joined word set right,
    a heading that stands inside a verse left out), the one that was linked is read from the Free Use Bible API, which has these editions
    under the dataset's own ids, headings included. The dataset's fingerprint of the chapter says whether it is really that text."""
    path = RAW / "linked" / Path(t["folder"]).name / u / f"{ch}.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(f"{LINKED}/{Path(t['folder']).name}/{u}/{ch}.json") as r:
            path.write_bytes(r.read())
    out, (at, before, heading) = {}, HEADINGS.get(Path(t["folder"]).name, {}).get(f"{u}.{ch}", (0, 0, ""))
    for x in json.loads(path.read_text(encoding="utf-8"))["chapter"]["content"]:
        if x["type"] == "verse":
            pieces = [c if isinstance(c, str) else c.get("text") or c.get("heading") or "" for c in x["content"]]
            pieces = [c for c in pieces if c]
            out[x["number"]] = " ".join(pieces[:before] + [heading] + pieces[before:] if x["number"] == at else pieces)
    _, fp = T.fingerprints({(ch, v): line for v, line in out.items()})
    return out if fp.get(ch, "")[:5] == want else None


def carried(old, new):
    """{word of the linked verse: the same word in the verse on the page}, for the words that stand in both, in order."""
    return {a + k: b + k for a, b, n in SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks() for k in range(n)}


def hebrew_verses(lab, heb, texts):
    """{(chapter, verse) of the text: verse of the Hebrew} from the dataset's two verse tables (made from STEPBible's TVTMS,
    CC BY 4.0), which stand line by line beside each other. A verse is left out when it has no number on one side (a Psalm's
    title), when the two are not in the same chapter, or when it would hold two verses of the Hebrew; and so is every verse
    of a chapter with other numbers whose verses are not exactly those of the table."""
    num = lambda x: tuple(int(n) for n in x.split(":")) if re.fullmatch(r"\d+:\d+", x) else None
    to, named = defaultdict(set), defaultdict(set)
    for a, b in zip(map(num, lab), map(num, heb)):
        if a:
            to[a].add(b)
            named[a[0]].add(a[1])
    moved = {c for (c, v), bs in to.items() if bs != {(c, v)}}
    sure = {c for c in named if c not in moved or named[c] == set(texts.get(c, {}))}
    return {(c, v): next(iter(bs))[1] for (c, v), bs in to.items()
            if c in sure and len(bs) == 1 and None not in bs and next(iter(bs))[0] == c}


def tidy(t, toks, text, off, p, held):
    """The words of one link without a small word at either edge (سے محبت: محبت), but never without a "not" or a "without"
    (sans défaut); and with the other half of a word that a hyphen joins or whose first half is written apart, when no other word of the
    original holds that half (Abed-Nego, Tout-Puissant, بے فائدہ; Jésus-Christ is two words, each with its own)."""
    edge = lambda q: bare(toks[q]) in t["small"] and toks[q].lower() not in t["no"] and bare(toks[q]) not in t["no"]
    own = p = sorted(p)
    if not all(edge(q) for q in p):
        while edge(p[0]):
            p = p[1:]
        while edge(p[-1]):
            p = p[:-1]
    free = lambda q: held[q] == (q in own)   # no other word of the original holds it
    joined = lambda a, b: text[off[a][1]:off[b][0]] == "-" and (
        toks[a][0].isupper() and toks[b][0].isupper() or not {bare(toks[a]), bare(toks[b])} & t["clitic"])
    while p and p[0] and free(p[0] - 1) and (joined(p[0] - 1, p[0]) or half(t, toks, p[0])):
        p = [p[0] - 1] + p
    while p and p[-1] + 1 < len(toks) and joined(p[-1], p[-1] + 1) and free(p[-1] + 1):
        p = p + [p[-1] + 1]
    return p


def half(t, toks, q):
    """Is word q the second half of a word whose first half is written apart (بے فائدہ, in vain; فائدہ alone is "use")?"""
    follows = t["first"].get(bare(toks[q - 1]), set()) if q else set()
    return follows is None or bare(toks[q]) in follows


def misleads(t, r):
    """Would a tap on this link say the opposite of its word, or half of it? The lessons of the Chinese links for a text with spaces.
    - jamais, rien, personne on a word that is no "not" (jamais for "for ever" in "ne ... jamais"); "à jamais" is "for ever".
    - a "without" or "not" stands just before the link and the verse of the original has no such word, so it belongs to this
      one: ἄσπιλος is "sans tache", and "tache" alone would be the opposite.
    - the word says no itself (PRIVATIVE) and the link does not, but a "not" stands beside it in the same clause.
    - the first half of the word stands outside the link, because another word of the original holds it."""
    toks, off, first, last = r["toks"], r["off"], r["p"][0], r["p"][-1]
    say = lambda q: bare(toks[q]) if toks[q].lower() not in t["no"] | t["none"] else toks[q].lower()
    no = lambda q: say(q) in t["no"] | t["none"]
    if r["is_no"]:
        return False
    if half(t, toks, first) or first and bare(toks[first - 1]) == "a" and r["text"][off[first][0] - 1] == "-":   # dire of c'est-à-dire
        return True
    if first and toks[first - 1].lower() in t["before"] and first - 1 not in r["says_no"]:
        return True   # sans cesse, for ever: the "sans" is part of this word, no "not" of the original holds it
    if r["has_no"] and any((bare(toks[q]), number(r["lexeme"])) in t["refuse"] for q in r["p"]):
        return True   # the "not" of the original is inside this word: לֹא אָבָה, not willing, is انکار, refusal
    if number(r["lexeme"]) in PRIVATIVE[r["src"]]:
        clause = lambda a, b: not re.search(r"[,.;:!?،۔؛؟«»“”()]", r["text"][off[a][1]:off[b][0]])
        if all(map(no, r["p"])):
            return True   # the "not" alone (غیر of غیر مسیحی)
        if not any(no(q) or bare(toks[q]).startswith(tuple(map(bare, t["own"]))) for q in r["p"]) and (
                any(no(q) and clause(q, first) for q in range(max(0, first - 3), first))
                or any(no(q) and clause(last, q) for q in range(last + 1, min(len(toks), last + 3)))):
            return True
    if any(say(q) in t["none"] for q in r["p"]) and (r["has_no"] or "jamais" in map(say, r["p"])):
        return not (say(first) == "jamais" and first and toks[first - 1].lower() == "à")
    return bool(first) and say(first - 1) in t["no"] and not r["has_no"]


def candidates(tid):
    """Every link of a content word in the chapters that hold the same text, with the signals the filter reads."""
    t = TEXTS[tid]
    sys.path.insert(0, str(RAW))
    import bcv_tokenize as T
    rows, same, part, chapters, differ = [], 0, 0, 0, []
    for u, (book, src) in books().items():
        row = prints(t)[u]
        name = f"{u}_{row[0]}"
        main, meta = load(t["folder"], name + ".json"), load(t["folder"], name + ".meta.json")
        lab, index = load("_index", "verses", t["verses"], f"{u}.json"), load("_index", f"{u}.json")
        units = load("_index", f"{u}_units.json") if src == "grc" else {}
        got = {int(p.stem): chapter(tid, book, int(p.stem)) for p in (BUILT / "t" / tid / book).glob("*.json")}
        _, fp = T.fingerprints({(c, v): x for c, g in got.items() for v, x in g[1].items()})
        ok = {c for c, f in enumerate(row[2:], 1) if fp.get(c, "")[:5] == f}
        was = {c: linked_text(T, t, u, c, f) for c, f in enumerate(row[2:], 1) if c in got and c not in ok}
        was = {c: x for c, x in was.items() if x}
        texts = {c: g[1] for c, g in got.items()}
        # the Greek is found by its letters under the text's own number, as before
        there = hebrew_verses(lab, load("_index", "verses", HEBREW, f"{u}.json"), texts) if src == "hbo" and t.get("counted") else None
        chapters, same = chapters + len(row[2:]), same + len(ok)
        part += len(was)
        differ += [f"{book}.{c}" for c in range(1, len(row[2:]) + 1) if c not in ok and c not in was]
        for n, (key, entry) in enumerate(index.items()):
            c, _, v = lab[n].partition(":")
            if not main[n] or not (c.isdigit() and v.isdigit()) or not (int(c) in ok or int(c) in was):
                continue
            c, v = int(c), int(v)
            text = got[c][1].get(v)
            if text is None or (there is not None and (c, v) not in there):
                continue
            hv = there[c, v] if there else v
            toks = T.tokenize(text)
            off = offsets(text, toks)
            word = originals(entry, units.get(key), got[c][2].get(hv, []), src == "grc")
            links = [e.split(":", 1) for e in main[n].split()]
            at = {int(a): k for k, (a, _) in enumerate(links)}
            pos = [positions(s) for _, s in links]
            if c in was:   # only the links whose every word stands in both texts, at its place in the verse on the page
                here = carried(T.tokenize(was[c].get(v, "")), toks)
                pos = [[here[q] for q in p] if all(q in here for q in p) else [] for p in pos]
            whole = None
            if t["words"] == "jieba":
                mine = {at[e[3]] for e in entry["tokens"] if e[2] and e[3] in at}
                whole = whole_words(text, off, [pos[j] for j in mine if meta["method"][n][j] in t["strong"]], t["trim"], t["small"])
            held = Counter(p for e in entry["tokens"] if e[3] in at for p in pos[at[e[3]]])
            no = NOT[src] | (WITHOUT[src] if t.get("counted") else set())
            says_no = {p for e in entry["tokens"] if number(e[1]) in no and e[3] in at for p in pos[at[e[3]]]}   # what the verse's own "not" is linked to
            order = {x["n"]: i for i, x in enumerate(got[c][2].get(hv, []))}
            nos = [i for i, x in enumerate(got[c][2].get(hv, [])) if number(x["s"]) in no]
            some = lambda ch: [int(x) for x in meta[ch][n].split()] if meta.get(ch) else None
            pairs, lexn, dom = some("pairs"), some("lexn"), some("dom")
            for k, (_, lexeme, content, carrier) in enumerate(entry["tokens"]):
                if not content or carrier not in at:   # the "stem" fold: a word's links are those of the part that carries its lexeme
                    continue
                j = at[carrier]
                if not pos[j]:
                    continue
                p = whole(pos[j]) if whole else tidy(t, toks, text, off, pos[j], held) if t.get("counted") else sorted(pos[j])
                rows.append({"ref": f"{book}.{c}.{v}", "hv": hv, "src": src, "lexeme": lexeme, "word": word.get(k), "p": p, "off": off, "text": text,
                             "toks": toks, "raw": pos[j], "says_no": says_no, "is_no": number(lexeme) in no, "has_no": bool(nos),
                             "no_before": word.get(k) in order and any(0 < order[word[k]] - i <= 3 for i in nos),
                             "says": ("" if t["words"] == "jieba" else " ").join(toks[q].lower() for q in p), "method": meta["method"][n][j],
                             "agree": int(meta["conf"][n][j]), "shared": any(held[q] > 1 for q in pos[j]),
                             "small": all((bare(toks[q]) if t.get("counted") else toks[q].lower()) in t["small"] for q in p),
                             "pairs": pairs and pairs[j], "of": lexn and lexn[j], "main": bool(dom and dom[j])})
    return rows, same, part, chapters, differ


def keep(tid, rows):
    """The filter, set on half of a drawn sample and measured on the other half (data/text-links/README.md)."""
    t = TEXTS[tid]
    if t["words"] == "jieba" or t.get("counted"):   # the dataset gives these editions no pair counts: counted here
        pair = Counter((r["lexeme"], r["src"], r["says"]) for r in rows)
        of = Counter((r["lexeme"], r["src"]) for r in rows)
        for r in rows:
            r["pairs"], r["of"] = pair[(r["lexeme"], r["src"], r["says"])], of[(r["lexeme"], r["src"])]
            r["main"] = r["pairs"] / r["of"] >= .1
            r["shared"] = r["shared"] and t["words"] != "jieba"   # the Chinese words grew: who claims a word twice is asked below
    good = [r for r in rows if r["p"] and r["method"] in t["strong"] and not r["small"] and not r["shared"]
            and r["pairs"] >= 2 and (r["agree"] >= 2 or r["main"])]
    if t.get("counted"):
        good = [r for r in good if not misleads(t, r)]
    held = Counter((r["ref"], q) for r in good for q in r["p"])
    return [r for r in good if r["word"] and all(held[(r["ref"], q)] == 1 for q in r["p"])]


# What is left when the "not" is taken off must still be a word for the original. It is when the same Bible also uses it on its own for the same
# word; the verbs that nearly always stand with a "not" cannot show that, so their pairs were read one by one: these still say it.
# Not here, so left out: 住地 of 不住地, 尝 of 未尝, 用 of 不用, 穷 of 无穷, 贞 of 不贞.
STILL = {("能", 3201), ("能", 2480), ("肯", 14), ("愿", 14), ("愿", 2309), ("知", 1492), ("知", 1847), ("可", 1832), ("益", 3276), ("益", 5623),
         ("配", 514), ("配", 2425), ("远", 3112), ("许", 1439), ("容", 1439), ("够", 714), ("算", 3049), ("洁", 2889), ("力", 3581),
         ("仅", 3440), ("断", 3973), ("永", 5331), ("懊悔", 3338), ("免受罚", 5352)}
OTHER = {("找", 4672), ("找", 2147), ("追", 5381)}   # to seek is not to find, to chase is not to overtake
READ_WRONG = {("cmn", "Deu.25.7", 14), ("ccb", "Heb.9.17", 2480)}   # the character belongs to another verb of the verse


def positive(tid, kept, rows):
    """Chinese: no link holds the "not" of another word. jieba takes 不能 as one word, so the link of δύναται (is able) held the 不
    of οὐ (not) too, and a tap on 不能 opened "is able" (Jhn 10:35). Only the links with such a character (NOT_ZH) change:
    - It stays where the word itself says no (ἀδικία 不义, Λευίτης 利未人): in the verses with no "not" at all, most links of that word
      hold such a character too.
    - The dataset links the character to the verse's own "not": it leaves the link, which keeps the part that the dataset links
      to this word (能 of 不能, 听 of 必不听), without a 可, 能 or 法 in front that belongs to the "not" (奸淫 of 不可奸淫),
      when that part is still a word for the original (STILL).
    - Everything else is left out: a link that is missing is better than one that says the opposite.
    Returns (links, repaired, left out)."""
    t = TEXTS[tid]
    if t["words"] != "jieba":
        return kept, [], []
    word = lambda r: (r["lexeme"], r["src"])
    # 没 at the end of a word is "to sink" (淹没), not "not"
    signs = lambda r: {q for q in r["p"] if r["text"][r["off"][q][0]] in NOT_ZH and not (r["text"][r["off"][q][0]] == "没" and q == r["p"][-1] != r["p"][0])}
    alone, with_sign = Counter(word(r) for r in kept if not r["has_no"]), Counter(word(r) for r in kept if not r["has_no"] and signs(r))
    usual = Counter(word(r) + (r["says"],) for r in kept)
    out, repaired, dropped = [], [], []
    for r in kept:
        char = lambda q: r["text"][r["off"][q][0]:r["off"][q][1]]
        holds = signs(r)
        no = {q for q in holds if q in r["says_no"]}
        if not holds or r["is_no"] or with_sign[word(r)] > alone[word(r)] / 2:
            out.append(r)
            continue
        raw, runs = set(r["raw"]) - no, []
        for q in (q for q in r["p"] if q not in no):
            if runs and q == runs[-1][-1] + 1:
                runs[-1].append(q)
            else:
                runs.append([q])
        p = [q for run in runs if raw & set(run) for q in run]
        while len(p) > 1 and char(p[0]) in "可能法" and p[0] - 1 in no:
            p = p[1:]
        left, strong = "".join(map(char, p)), number(r["lexeme"])
        sure = usual[(r["lexeme"], r["src"], left)] >= 2 or (left, strong) in STILL
        if holds != no or not sure or (left, strong) in OTHER or (tid, r["ref"], strong) in READ_WRONG or set(p) & holds:
            dropped.append(r)
            continue
        repaired.append(dict(r, p=p, was=r["p"]))
        out.append(repaired[-1])
    return out, repaired, dropped


def refresh(tid):
    rows, same, part, chapters, differ = candidates(tid)
    kept, repaired, dropped = positive(tid, keep(tid, rows), rows)
    by = defaultdict(list)
    for r in kept:
        runs = []
        for q in r["p"]:
            if runs and q == runs[-1][1] + 1:
                runs[-1][1] = q
            else:
                runs.append([q, q])
        by[r["ref"]].append((r["off"][r["p"][0]][0], r["word"], ",".join(f"{r['off'][a][0]}-{r['off'][b][1]}" for a, b in runs)))
    away = {r["ref"]: r["hv"] for r in kept if r["hv"] != int(r["ref"].split(".")[2])}
    order = {b: n for n, (b, _) in enumerate(books().values())}
    key = lambda ref: (order[ref.split(".")[0]], int(ref.split(".")[1]), int(ref.split(".")[2]))
    OUT.mkdir(parents=True, exist_ok=True)
    pins, last = {}, None
    with open(OUT / f"{tid}.tsv", "w", encoding="utf-8") as f:
        f.write(f"# Word links of {tid}: machine links, no person has checked them. From https://huggingface.co/datasets/{DATASET} "
                f"({TEXTS[tid]['folder']}, revision {REVISION[:12]}), CC BY 4.0, bcv-commons; source analysis MACULA Greek and Hebrew, Clear Bible, "
                "CC BY 4.0. Changes: filtered and renumbered, see README.md. Written by scripts/text_links.py --refresh.\n")
        for ref in sorted(by, key=key):
            book, c, v = ref.split(".")
            if last != (book, c):
                pins, last = chapter(tid, book, int(c)), (book, c)
            at = away.get(ref)
            f.write(f"{ref}{f'>{at}' if at else ''}\t{pin(pins[1][int(v)], [w['t'] for w in pins[2][at or int(v)]])}\t" + " ".join(f"{i}:{s}" for _, i, s in sorted(by[ref])) + "\n")
    print(f"{tid}: {same} of {chapters} chapters hold the same text, {part} hold it but for some words; not linked: {' '.join(differ) or 'none'}")
    print(f"{tid}: {len(kept)} links kept of {len(rows)} content words linked, in {len(by)} verses")
    if repaired or dropped:
        print(f"{tid}: \"not\" taken off {len(repaired)} links, {len(dropped)} left out because it was not certain")


def check():
    for tid in ['jpnm', *TEXTS]:
        data = read(tid)
        assert data, tid
        for ref, (_, links) in data.items():
            taken = set()
            for _, spans in links:
                for a, b in spans:
                    assert a < b and not taken & set(range(a, b)), (tid, ref, "two links on one letter")
                    taken |= set(range(a, b))
        print("text links OK:", tid, len(data), "verses,", sum(len(l) for _, l in data.values()), "links")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--refresh", nargs="*", metavar="TEXT")
    a = ap.parse_args()
    if a.fetch:
        fetch()
    elif a.refresh is not None:
        for tid in a.refresh or TEXTS:
            refresh(tid)
    else:
        check()
