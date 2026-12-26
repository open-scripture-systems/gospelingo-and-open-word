"""People and places for the study workspace, whole Bible: frontends/workspace/data/who/.

Who and where, with every verse and the family links, comes from STEPBible TIPNR (CC BY 4.0, Tyndale House Cambridge). Its
prose fields (@Briefest, @Brief, @Short, @Article) are left out: TIPNR says of them "Adapted from the output by Claude 3
Opus AI". What the page says about a person is therefore only a role, a time and a tribe from closed lists, which the page
holds in each of its languages.

A name is shown as the reader's own Bible prints it: English from the BSB's word links, Spanish, French and Chinese from the
links of those Bibles, each by the most common wording over the verses of that name; Japanese from the Freedom Bible, by the
katakana word that stands in the same verses. A name that gets no clear wording stays in English.

Writes
  who/b/<Book>.json     { e: [[id, kind, verses, role, time, tribe, [form, ...], [lat, lon] or 0], ...], v: { chapter: { verse: [[entity, form], ...] } } }
                        a form is [Strong's number, { en, es, fr, zh, ja }]
  who/e/<first 3 letters of the id>.json   { id: entity with family, coordinates, forms and every verse }
  who/index.json        [[id, kind, verses, role, time, first verse, { en: [names], es: [...] ... }], ...] for the search box
  who/map.json          land, lakes and rivers for the map (scripts/build_factbook_map.py)
  who/hcommon.json      the most used Hebrew words, left out of "words to look at"
  who/numbers.json      { text: ["Psa/3", ...] }: chapters a text numbers another way than the English Bibles

  python3 scripts/workspace_people.py     adds these files to workspace data that is already built (about 20 seconds)
"""
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontends" / "workspace" / "data"
SOURCE = {"id": "tipnr", "name": "STEPBible TIPNR (Translators Individualised Proper Names with all References)",
          "used": "People and places: who is named in a verse, every verse of a name, family links, coordinates of places",
          "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
          "url": "https://github.com/STEPBible/STEPBible-Data", "credit": "STEP Bible, Tyndale House Cambridge, STEPBible.org",
          "changes": "Names, verses, family links and coordinates only; its descriptions are not used. Links marked uncertain are left out. "
                     "Names in each language are taken from the Bibles of this page."}
MAP_SOURCE = {"id": "naturalearth", "name": "Natural Earth 1:10m", "used": "The map in People and places: land, lakes and rivers",
              "license": "Public domain", "license_url": "https://www.naturalearthdata.com/about/terms-of-use/",
              "url": "https://www.naturalearthdata.com/", "credit": "Made with Natural Earth", "changes": "Cut to the region and simplified."}

FIRST = re.compile(r"^([^@\t]+)@([^=\t]*)=([GH]\d{4}[A-Za-z]?)\t")
COORD = re.compile(r"@(-?\d+\.\d+),(-?\d+\.\d+)")
REF = re.compile(r"^([1-3]?[A-Za-z]{2,3})\.(\d+)\.(\d+)")
# The lines that say where the name itself stands. Not "Group" (Levites under Levi), nor a line about another meaning of the word.
NAME_ROWS = ("Named", "Greek", "Aramaic", "Spelled", "Name combined", "Spelled combined", "Aramaic combined")
NT = set("Mat Mrk Luk Jhn Act Rom 1Co 2Co Gal Eph Php Col 1Th 2Th 1Ti 2Ti Tit Phm Heb Jas 1Pe 2Pe 1Jn 2Jn 3Jn Jud Rev".split())
ROLES = ["High Priest", "King", "Queen", "Prophetess", "Prophet", "Priest", "Levite", "Judge", "Apostle", "Pharaoh", "Emperor", "Tetrarch",
         "Governor", "Singer", "Warrior", "Prince"]
TIMES = [("before the Flood", "flood"), ("the Patriarchs", "patriarchs"), ("Egypt and Wilderness", "exodus"), ("before Israel's Monarchy", "judges"),
         ("Conquest", "judges"), ("United Monarchy", "united"), ("Divided Monarchy", "divided"), ("Exile and Return", "exile"), ("New Testament", "nt")]
TRIBES = {"Judah", "Levi", "Benjamin", "Asher", "Simeon", "Manasseh", "Gad", "Reuben", "Ephraim", "Issachar", "Naphtali", "Zebulun", "Dan"}
OTHER = {"Time": "time", "Musical": "music", "Star": "star", "Group": "group", "Language": "language"}
# Not shown: God is not one entry among others, and these say what a word means where readers of the Bible differ.
LEFT_OUT = {"LORD", "Lucifer", "Azazel", "Nehushtan", "Gentile", "Rabbi", "Raca", "Messiah"}
# Families the churches read in different ways (whose sons the "brothers" of Jesus were, who Mary's parents were, whether Clopas is
# Alphaeus): only the links the Gospels state in so many words are kept (Mat 1:16).
HELD = {"G2424G", "G3137G", "G2501G", "G2385I", "G2500G", "G4613H", "G2455I", "G4539", "G3137K", "G0256", "G2385H", "G2500H"}
STATED = {("G2424G", "parents", "G3137G"), ("G3137G", "children", "G2424G"), ("G3137G", "partners", "G2501G"), ("G2501G", "partners", "G3137G")}
# Men whose name is also the name of the people after them: the page says that the verses count both.
PEOPLES = {"H3478", "H3063G", "H1144G", "H0669G", "H4519G", "H3878", "H7205", "H8095G", "H1410G", "H0836G", "H3485G", "H5321", "H2074", "H1835G", "H3130G"}
# A reading of one hard verse (2 Samuel 17:25), not a statement of it: that David's mother was called Nahash
# , and that Barnabas and the mother of Mark were brother and sister: Colossians 4:10 calls Mark his cousin
NOT_STATED = {("H1732", "Nahash"), ("G0921G", "Mary")}
# Names whose TIPNR role or tribe is an inference: only when they lived is said
PLAIN = {"G2424G", "G3137G"}
# Entries that join names or verses the Bible does not join in so many words: Clopas, Cleopas and Alphaeus, James the younger and
# James son of Alphaeus, the wife of Clopas and the other Mary, Samuel's Ramah and Mizpah, the Zechariah of Matthew 23:35 and the one
# of 2 Chronicles 24. Each gets a page of its own, which says only where the name stands.
# id -> [(id of the new page, the Strong's numbers or the verses that go to it)]
SPLIT = {
    "G0256": [("G2810", {"G2810"}), ("G2832", {"G2832"}), ("G0256Z", {("Mrk", 2, 14)})],
    "G2385H": [("G2385Z", {("Mat", 27, 56), ("Mrk", 15, 40), ("Mrk", 16, 1), ("Luk", 24, 10)})],
    "G3137K": [("G3137Z", {("Jhn", 19, 25)})],
    "H2148w": [("G2197Z", {("Mat", 23, 35), ("Luk", 11, 51)})],
    "H3077H": [("G0914", {"G0914"})],   # Berechiah, the father of that Zechariah in Matthew
    "H4709G": [("H7414J", {"H7414J", "H7436"}), ("G0707", {"G0707"})],
}
# A role or a tribe is shown only when one of the verses of that name has the word itself (Berean Standard Bible)
SAID = {"High Priest": "priest", "Emperor": "emperor|caesar", "Judge": "judge[ds]?|judging", "Singer": "sing\\w*|sang|song|music\\w*",
        "Warrior": "mighty|warriors?|valiant|valor|fighting", "Prince": "princes?|leaders?|chiefs?", "Levite": "levites?|levi", "Prophet": "prophets?|prophes\\w+",
        "Prophetess": "prophetess"}

LEAD = {
    "en": "of the and to in from O for by with at on that as against into upon over a an you is was who through toward near before but then when if so all his her their my your this these those not or nor no yes now while even one two both only what where there here after until our its let how friday",
    "es": "de del la el los las a al en y e o por con para que hijo hija contra hasta sobre desde entre ante lo su tu oh como un una unos unas pero todo todos toda todas si no cuando otro otra",
    "fr": "d l de du des la le les a à au aux en et ou par avec pour que contre sur dans vers chez entre ô o devant jusqu qu c est un une ce mais tout tous toute toutes si quand son sa ses",
}
LEAD = {k: set(v.split()) for k, v in LEAD.items()}
TEXT_OF = {"en": "bsb", "es": "pdt", "fr": "fra", "zh": "ccb"}
KANA = re.compile(r"[ァ-ヴー]{2,}(?:[・＝][ァ-ヴー]+)*")


def clean(lang, s):
    """The name inside a linked wording: "of Bethlehem," is Bethlehem; '' when no name is left."""
    if lang == "zh":
        s = re.sub(r"[^㐀-鿿]", "", s)
        s = re.sub(r"^(在|从|到|和|与|是|向|对|给|往|去|离开|来到|用)(?=..)", "", s)
        s = re.sub(r"(?<=..)(的|人|说|在|是|和|就)$", "", s)
        return s if 2 <= len(s) <= 7 else ""
    s = re.sub(r"[’']s\b|[’'](?=\W|$)", "", s) if lang == "en" else s
    words = re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", s.replace("’", "'"))
    while words and words[0].lower() in LEAD[lang]:
        words.pop(0)
    while words and (words[-1].lower() in LEAD[lang] or not words[-1][0].isupper()):
        words.pop()
    return " ".join(words) if words and words[0][0].isupper() and len(words) <= 4 else ""


def parse(path):
    ents, cur, kind = [], None, ""
    for line in open(path, encoding="utf8"):
        if line.startswith("$=========="):
            kind, cur = line.strip("$= \t\n"), None
            continue
        m = FIRST.match(line)
        if m and kind:
            p = [x.strip() for x in line.rstrip("\n").split("\t")] + [""] * 9
            cur = {"id": m.group(3), "key": m.group(1) + "@" + m.group(2), "name": spaced(m.group(1)), "type": kind, "p": p, "forms": {}, "word": {}, "at": defaultdict(set)}
            ents.append(cur)
            continue
        if cur is None or not line.startswith("\u2013 "):
            continue
        p = line.rstrip("\n").split("\t")
        if p[0][2:].strip() not in NAME_ROWS or len(p) < 5:
            continue
        for num in re.findall(r"(?:^|\+)([GH]\d{4}[A-Za-z]?)", re.sub(r"«[^+]*", "", p[2]))[:1]:
            name = spaced(p[1].split("@")[0].split("|")[0])
            word = re.search(r"«[GH]\d+\w?=([^+]+)", p[2])
            if word and "combined" not in p[0]:
                cur["word"].setdefault(num, word.group(1).strip())
            for r in p[4].split(";"):
                got = REF.match(r.strip())
                if got:
                    cur["at"][(got.group(1), int(got.group(2)), int(got.group(3)))].add(num)
                    cur["forms"].setdefault(num, name)
    return ents


def spaced(s):
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s.replace("_", " ")).strip()


def facts(e):
    """(kind, role, time, tribe) from closed lists; '' where TIPNR says nothing that fits them."""
    p, t = e["p"], e["type"]
    what = p[8].strip()
    if t.startswith("PLACE"):
        tribe = re.fullmatch(r"Tribe of (\w+)", p[6])
        return "place", "", "", tribe.group(1) if tribe and tribe.group(1) in TRIBES else ""
    if not t.startswith("PERSON"):
        kind = OTHER.get(what, "god" if "deity in" in p[1] else "other")
        return kind, "", "", ""
    if what == "Group" or p[1].startswith("People"):
        return "group", "", "", ""
    role = next((r for r in ROLES if re.match(r"(an? )?" + r + r"\b", p[1])), "")
    time = next((k for words, k in TIMES if words in p[1]), "")
    tribe = re.fullmatch(r"Tribe of (\w+)", p[6])
    kind = "woman" if what == "Female" else "man"
    if e["id"] in PLAIN or e["id"] in HELD or "nt" in e:
        return kind, "Apostle" if e["id"] == "G2385H" else "", "nt" if e.get("nt", True) else "", ""   # James son of Alphaeus: Mat 10:2-3
    return kind, role, time, tribe.group(1) if tribe and tribe.group(1) in TRIBES else ""


def split(ents):
    """The entries of SPLIT, each as separate ones; the new ones carry no role, tribe, family or coordinates."""
    out = []
    for e in ents:
        out.append(e)
        for new, take in SPLIT.get(e["id"], []):
            at = defaultdict(set)
            for ref in list(e["at"]):
                go = set(e["at"][ref]) if ref in take else e["at"][ref] & {x for x in take if isinstance(x, str)}
                if go:
                    at[ref] = go
                    e["at"][ref] -= go
                    if not e["at"][ref]:
                        del e["at"][ref]
            nums = {n for x in at.values() for n in x}
            if not nums:
                sys.exit(f"SPLIT: nothing of {e['id']} goes to {new}")
            forms = {n: e["forms"][n] for n in e["forms"] if n in nums}
            first = min(nums, key=lambda n: list(forms).index(n))
            out.append({"id": new, "key": new + "@", "name": forms[first], "type": e["type"], "p": [""] * 8 + [e["p"][8]] + [""] * 8, "forms": forms,
                        "word": {n: w for n, w in e["word"].items() if n in nums}, "at": at, "nt": all(ref[0] in NT for ref in at)})
        left = {n for x in e["at"].values() for n in x}
        e["forms"] = {n: f for n, f in e["forms"].items() if n in left}
    return out


def backed(e, words):
    """Only what the verses of the name say: words is the text of all of them."""
    twelve = e["role"] == "Apostle" and {("Mat", 10, 2), ("Mat", 10, 3), ("Mat", 10, 4)} & set(e["at"])   # "the names of the twelve apostles"
    if e["role"] and not twelve and not re.search(r"\b(" + SAID.get(e["role"], e["role"] + "s?") + r")\b", words, re.I):
        names = "|".join(re.escape(f) for f in set(e["forms"].values()))
        king = e["role"] in ("Emperor", "Tetrarch") and re.search(rf"\bKing ({names})\b|\b({names}),? (the )?king\b", words)
        e["role"] = "King" if king else ""
    if e["tribe"] and e["kind"] != "place" and not re.search(r"\b" + e["tribe"] + r"\b", words):
        e["tribe"] = ""
    if e["time"] != "nt" and all(r[0] in NT for r in e["at"]):   # a name of the genealogies: no verse says when he lived
        e["time"] = ""


def family(ents):
    by_key = {e["key"]: e for e in ents}
    by_name = defaultdict(list)
    for e in ents:
        by_name[e["key"].split("@")[0] + "@" + e["key"].split("@")[1].split("-")[0]].append(e)

    def find(ref):
        ref = ref.strip()
        if "(" in ref or "@" not in ref:   # (?) uncertain, (d) a people descended from, (a) an ancestor, (f) a founder
            return None
        ref = ref.split("=")[0]
        got = by_key.get(ref) or next(iter(by_name.get(ref.split("@")[0] + "@" + ref.split("@")[1].split("-")[0], [])), None)
        return got if got and not re.match(r"[a-z]", got["name"]) else None

    for e in ents:
        e["fam"] = {}
        if e["kind"] not in ("man", "woman"):
            continue
        for rel, col in (("parents", 2), ("siblings", 3), ("partners", 4), ("children", 5)):
            seen = []
            for ref in re.split(r",| \+ |\+ ", e["p"][col]):
                o = find(ref)
                if not o or o["id"] == e["id"] or o["id"] in seen:
                    continue
                if (e["id"] in HELD or o["id"] in HELD) and (e["id"], rel, o["id"]) not in STATED:
                    continue
                if (e["id"], o["name"]) in NOT_STATED or (o["id"], e["name"]) in NOT_STATED:
                    continue
                seen.append(o["id"])
            if seen:
                e["fam"][rel] = seen


def base(s):
    return s[:5]


def linked_names(out, lang, wanted):
    """Strong's base -> the wordings of that name in one linked Bible: (book, ch, v, number) -> wording."""
    text, got = TEXT_OF[lang], {}
    folder = out / "links" / text
    for path in sorted(folder.glob("*/*.json")):
        book, ch = path.parent.name, int(path.stem)
        links = json.loads(path.read_text(encoding="utf8"))["verses"]
        verses = None
        for v, ls in links.items():
            for l in ls:
                hit = [s for s in l["s"] if base(s) in wanted]
                if len(l["s"]) != 1 or not hit:
                    continue
                verses = verses or json.loads((out / "t" / text / book / path.name).read_text(encoding="utf8"))["v"]
                name = clean(lang, " ".join(verses[v][a:b] for a, b in l["sp"]))
                if name:
                    got[(book, ch, l.get("ov") or int(v), base(hit[0]))] = name
    return got


ROMAN = dict(zip("アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポヴ",
                 "a i u e o ka ki ku ke ko sa si su se so ta ti tu te to na ni nu ne no ha hi hu he ho ma mi mu me mo ya yu yo ra ri ru re ro wa o n ga gi gu ge go za zi zu ze zo da di du de do ba bi bu be bo pa pi pu pe po vu".split()))


def bones(s, drop="aeiouwyh"):
    """A name as its consonants, one letter a class, so that ベツレヘム and Bethlehem can be compared; drop="h" keeps the vowels."""
    if KANA.match(s):
        for x, y in (("ファ", "パ"), ("フィ", "ピ"), ("フェ", "ペ"), ("フォ", "ポ"), ("ツィ", "シ"), ("ディ", "ヂ"), ("ティ", "チ"), ("ドゥ", "ヅ"), ("トゥ", "ツ")):
            s = s.replace(x, y)
        s = "".join(ROMAN.get(c, "") for c in s)
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if "a" <= c <= "z")
    for a, b in (("ph", "p"), ("th", "t"), ("ch", "k"), ("sh", "s"), ("ck", "k"), ("x", "ks"), ("c", "k"), ("q", "k"), ("j", "y")):
        s = s.replace(a, b)
    s = s.translate(str.maketrans("lvfzdgb", "rppstkp"))
    return re.sub(r"(.)\1+", r"\1", re.sub(f"[{drop}]", "", s))


def alike(a, b, drop="aeiouwyh"):
    a, b = bones(a, drop), bones(b, drop)
    if not a or not b:
        return 0.5 if a == b else 0
    row = list(range(len(b) + 1))
    for i, x in enumerate(a):
        new = [i + 1]
        for j, y in enumerate(b):
            new.append(min(new[-1] + 1, row[j + 1] + 1, row[j] + (x != y)))
        row = new
    return 1 - row[-1] / max(len(a), len(b))


def kana_names(out, groups):
    """(Strong's base) -> katakana in the Freedom Bible: the word that stands in the verses of the name and hardly anywhere
    else, and sounds like it. Both must hold; a name without such a word gets none. Names that stand together in the same few
    verses (Agur and Ucal, Abagtha and Bigtha) can be equal in both: then the vowels decide, never the order of a set."""
    where, words_at = defaultdict(set), {}
    for path in (out / "t" / "jpnm").glob("*/*.json"):
        book, ch = path.parent.name, int(path.stem)
        for v, x in json.loads(path.read_text(encoding="utf8"))["v"].items():
            t = x if isinstance(x, str) else "".join(s[0] for s in x)
            ws = set(KANA.findall(t))
            words_at[(book, ch, int(v))] = ws
            for w in ws:
                where[w].add((book, ch, int(v)))
    names = {}
    for num, (name, refs) in groups.items():
        c = Counter(w for r in refs for w in words_at.get(r, ()))
        best = max(((2 * n / (len(refs) + len(where[w])), alike(name, w), w) for w, n in c.items()), key=lambda x: (round(x[0] + x[1], 9), alike(name, x[2], "h"), x[2]), default=None)
        if best and best[0] >= 0.4 and best[1] >= 0.6:
            names[num] = best[2]
    # one word for two names of one verse (アルモダド for Almodad and for his neighbor Hazarmaveth): it is the closer one's,
    # unless both are spellings of one number (Joash and Jehoash, ヨアシュ)
    number = {(num[:5], name) for num, (name, _) in groups.items() if re.match(r"[GH]\d{4}", num)}
    one = {(a, b) for n, a in number for m, b in number if n == m}
    near, same = lambda num: alike(groups[num][0], names[num], "h"), defaultdict(list)  # noqa: E731
    for num, w in names.items():
        same[w].append(num)
    for num in [n for nums in same.values() for n in nums if near(n) < 0.7 and any(
            (groups[o][0], groups[n][0]) not in one and near(o) > near(n) and groups[o][1] & groups[n][1] for o in nums)]:
        del names[num]
    return names


def build(out, tipnr, write):
    ents, seen = [], set()
    for e in split(parse(tipnr)):
        if e["id"] in seen or e["name"] in LEFT_OUT or not e["at"] or re.match(r"[a-z]", e["name"]) or e["id"][1:] == "0000":
            continue
        seen.add(e["id"])
        e["kind"], e["role"], e["time"], e["tribe"] = facts(e)
        ents.append(e)
    family(ents)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf8"))
    order = manifest["order"]
    for e in ents:                                    # only verses this page has
        e["at"] = {r: s for r, s in e["at"].items() if r[0] in order and r[2] <= int(manifest["books"][r[0]]["verses"].get(str(r[1]), 0))}
    ents = [e for e in ents if e["at"]]
    bsb = {}

    def verse(r):
        if r[:2] not in bsb:
            path = out / "t" / "bsb" / r[0] / f"{r[1]}.json"
            bsb[r[:2]] = json.loads(path.read_text(encoding="utf8"))["v"] if path.exists() else {}
        x = bsb[r[:2]].get(str(r[2]), "")
        return x if isinstance(x, str) else "".join(w if isinstance(w, str) else w[0] for w in x)
    for e in ents:
        backed(e, " ".join(verse(r) for r in e["at"]))
    # a family link is kept when some chapter names both: the others are put together from books that do not say it
    chapters = {e["id"]: {r[:2] for r in e["at"]} for e in ents}
    for e in ents:
        e["fam"] = {rel: [i for i in ids if chapters.get(i, set()) & chapters[e["id"]]] for rel, ids in e["fam"].items()}

    groups = {}
    for e in ents:
        for r, nums in e["at"].items():
            for s in nums:
                for g in (base(s) + e["forms"][s], e["forms"][s]):   # this number's verses, and those of the same name in both Testaments
                    groups.setdefault(g, (e["forms"][s], set()))[1].add(r)
    kana = kana_names(out, groups) if "jpnm" in manifest["texts"] else {}
    wanted = {base(s) for e in ents for s in e["forms"]}
    said = {lang: linked_names(out, lang, wanted) for lang, t in TEXT_OF.items() if (out / "links" / t).exists()}

    alike_named = {lang: defaultdict(Counter) for lang in said}   # the same name in other places: Saul of Acts 13:21 is spelled like King Saul
    for lang, got in said.items():
        for e in ents:
            if e["kind"] in ("man", "woman", "place"):
                for r, nums in e["at"].items():
                    for s in nums:
                        if (*r, base(s)) in got:
                            alike_named[lang][e["forms"][s]][got[(*r, base(s))]] += 1

    def form(e, num):
        names = {}
        for lang, got in said.items():
            c = Counter(got[k] for r, nums in e["at"].items() if num in nums for k in [(*r, base(num))] if k in got)
            if c:
                name, n = c.most_common(1)[0]
                strange = lang in ("es", "fr") and e["kind"] not in ("man", "woman", "place") and alike(name, e["forms"][num]) < 0.4
                if n * 2 >= sum(c.values()) and not strange:
                    names[lang] = name
            if lang not in names and lang != "en" and e["kind"] in ("man", "woman", "place"):
                c = alike_named[lang][e["forms"][num]]
                if c and c.most_common(1)[0][1] * 2 > sum(c.values()):
                    names[lang] = c.most_common(1)[0][0]
        names.setdefault("en", e["forms"][num])
        if e["type"].startswith("PERSON") and alike(names["en"], e["forms"][num]) < 0.4:
            names["en"] = e["forms"][num]            # the BSB has another word there ("the king"): the name itself
        if " " in e["forms"][num] and set(names["en"].lower().split()) < set(e["forms"][num].lower().split()):
            names["en"] = e["forms"][num]            # one word of a name of two ("New" of the New Gate)
        k = kana.get(e["forms"][num]) or kana.get(base(num) + e["forms"][num])
        if k:
            names["ja"] = k
        return [num, names]

    for e in ents:
        uses = Counter(s for nums in e["at"].values() for s in nums)
        e["n"], e["f"], known = len(e["at"]), [], {}
        for s, _ in sorted(uses.items(), key=lambda x: (e["forms"][x[0]] != e["name"], -x[1], x[0])):
            e["f"].append(form(e, s))
            known[s] = len(e["f"]) - 1
        e["fi"] = known
        c = e["kind"] == "place" and COORD.search("\t".join(e["p"]))
        e["ll"] = [round(float(c.group(1)), 3), round(float(c.group(2)), 3)] if c else 0
    place = {code: n for n, code in enumerate(order)}
    key = lambda r: (place[r[0]], r[1], r[2])  # noqa: E731
    by_id = {e["id"]: e for e in ents}

    books = {c: {"e": [], "v": defaultdict(lambda: defaultdict(list)), "at": {}} for c in order}
    for e in ents:
        for r in sorted(e["at"], key=key):
            b = books[r[0]]
            if e["id"] not in b["at"]:
                b["at"][e["id"]] = len(b["e"])
                b["e"].append([e["id"], e["kind"], e["n"], e["role"], e["time"], e["tribe"], e["f"], e["ll"]])
            b["v"][r[1]][r[2]] += [[b["at"][e["id"]], e["fi"][s]] for s in sorted(e["at"][r], key=lambda s: e["fi"][s])]
    for code, b in books.items():
        write(out / "who" / "b" / f"{code}.json", {"e": b["e"], "v": b["v"]})

    shards = defaultdict(dict)
    for e in ents:
        d = {"k": e["kind"], "n": e["n"], "f": e["f"], "o": [e["word"].get(f[0], "") for f in e["f"]], "refs": defaultdict(lambda: defaultdict(list))}
        for r in sorted(e["at"], key=key):
            d["refs"][r[0]][r[1]].append(r[2])
        for short, long in (("role", "role"), ("time", "time"), ("tribe", "tribe")):
            if e[long]:
                d[short] = e[long]
        fam = {rel: [[i, by_id[i]["f"][0][1]] for i in ids if i in by_id] for rel, ids in e["fam"].items()}
        if any(fam.values()):
            d["fam"] = {k: v for k, v in fam.items() if v}
        if e["id"] in PEOPLES:
            d["people"] = 1
        if e["ll"]:
            d["at"] = e["ll"]
            if re.search(r"\bnear\b", e["p"][1], re.I):
                d["near"] = 1
        shards[e["id"][:3]][e["id"]] = d
    for s, d in shards.items():
        write(out / "who" / "e" / f"{s}.json", d)

    index = []
    for e in sorted(ents, key=lambda e: -e["n"]):
        names = defaultdict(list)
        for _, f in e["f"]:
            for lang, n in f.items():
                if n not in names[lang]:
                    names[lang].append(n)
        for n in [e["name"], *e["forms"].values()]:
            if n not in names["en"]:
                names["en"].append(n)
        index.append([e["id"], e["kind"], e["n"], e["role"], e["time"], ".".join(map(str, min(e["at"], key=key))), names])
    write(out / "who" / "index.json", index)

    numbers = {}
    for t in [t for t in ("fra", "pdt", "spa", "ccb", "cmn", "urd") if (out / "links" / t).exists()]:
        odd = []
        for path in sorted((out / "links" / t).glob("*/*.json")):
            if '"ov"' in path.read_text(encoding="utf8"):
                odd.append(f"{path.parent.name}/{path.stem}")
        numbers[t] = odd
    write(out / "who" / "numbers.json", numbers)

    # the most used Hebrew words: too common to be worth a reader's look (hidx.json is sorted by use)
    hidx = out / "hidx.json"
    if hidx.exists():
        write(out / "who" / "hcommon.json", [r[0] for r in json.loads(hidx.read_text(encoding="utf8"))[:140]])

    land = ROOT / "frontends" / "factbook-map.json"
    if land.exists():
        write(out / "who" / "map.json", json.loads(land.read_text(encoding="utf8")))
    have = Counter(lang for e in ents for lang in e["f"][0][1])
    return {"entries": len(ents), "names": dict(have), "kinds": dict(Counter(e["kind"] for e in ents))}


def add_sources(manifest):
    ids = {s["id"] for s in manifest["sources"]}
    manifest["sources"] += [s for s in (SOURCE, MAP_SOURCE) if s["id"] not in ids]


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


def main():
    tipnr = next((p for p in (ROOT / "data" / "raw" / "tipnr" / "tipnr.txt", Path.home() / "coding" / "open-word-study" / "data" / "raw" / "tipnr" / "tipnr.txt") if p.exists()), None)
    if not tipnr or not (OUT / "manifest.json").exists():
        sys.exit("needs data/raw/tipnr/tipnr.txt and workspace data (scripts/build_workspace.py)")
    print(json.dumps(build(OUT, tipnr, write)))
    m = json.loads((OUT / "manifest.json").read_text(encoding="utf8"))
    m["who"] = True
    add_sources(m)
    (OUT / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
