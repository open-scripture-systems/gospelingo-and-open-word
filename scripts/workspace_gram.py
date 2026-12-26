"""Find by grammar, New Testament: frontends/workspace/data/gram/.

Who does what: for every verb its subject, object and the one it is done to or for, from MACULA Greek (CC BY 4.0, Clear Bible),
as the workspace's own Greek words. A pronoun, or a subject the Greek does not write out, is followed to the person it means
where MACULA says who that is.
The words a reader may type: each word of the reader's own Bible with the Greek words it stands for, counted from the word links
of that Bible (scripts/bsb_links.py, text_links.py; Japanese from the Kougo-yaku links when the build has them).

Writes
  gram/<Book>.json    { s: [Strong's numbers], m: [morphology codes], v: { chapter: { verse: [[word, s, m, subject, object, to], ...] } } }
                      subject, object, to: [[s, word number when it stands in the verse, else 0], ...]
  gram/words.<language>.json   { word: [[Strong's number, times], ...] }
  gram/names.json     { Strong's number of a person: [the numbers of the other names of that person] }   Peter: Simon and Cephas

  python3 scripts/workspace_gram.py     adds these files to workspace data that is already built
"""
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import workspace_people as people  # noqa: E402

TEXT_OF = {"en": "bsb", "es": "pdt", "fr": "fra", "zh": "ccb"}
# "Jesus answered", "the disciples feared": passive in form, and the subject acts. MACULA gives such a subject the place of the one it is
# done to (A1), so where TAGNT calls the form a deponent and nobody else acts, the subject is put with those who act. Not these three,
# whose subject does have it done to it: to be counted, to be promised, to be seen.
DEPONENT = re.compile(r"^V-2?[A-Z]([ODN])")
DONE_TO = {"G3049", "G1861", "G3700"}


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    return unicodedata.normalize("NFC", "".join(c for c in s if not "̀" <= c <= "ͯ"))


def verbs(path, wid, greek):
    """{book: {chapter: {verse: [[word, Strong's, code, subject, object, to]]}}} with [Strong's, word or 0] for each part."""
    rows, by_id = [], {}
    with open(path, encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        col = {k: n for n, k in enumerate(head)}
        for line in f:
            r = line.rstrip("\n").split("\t")
            if len(r) < len(head):
                continue
            by_id[r[0]] = r
            if r[col["class"]] == "verb":
                rows.append(r)

    def means(i):
        """The word a pronoun stands for, followed to its end; the word itself when nothing is said."""
        seen = set()
        while i in by_id and i not in seen:
            seen.add(i)
            r = by_id[i]
            to = [x for x in r[col["referent"]].split() + r[col["subjref"]].split() if x in by_id]
            if r[col["class"]] != "pron" or len(to) != 1:
                return i
            i = to[0]
        return i

    def part(ids, here):
        got = []
        for i in ids:
            if i not in by_id:
                continue
            said, meant = wid.get(i), wid.get(means(i))
            if not meant:
                continue
            x = [greek[meant]["s"], said[3] if said and said[:3] == here else 0]
            if x not in got:
                got.append(x)
        return got

    out, n = defaultdict(lambda: defaultdict(lambda: defaultdict(list))), 0
    for r in rows:
        me = wid.get(r[0])
        if not me:
            continue
        frame = {}
        for arg in r[col["frame"]].split():
            name, _, ids = arg.partition(":")
            frame.setdefault(name, []).extend(ids.split(";"))
        w = greek[me]
        if not frame.get("A0") and DEPONENT.match(w["m"]) and w["s"][:5] not in DONE_TO:
            acts = [i for i in frame.get("A1", []) if i in r[col["subjref"]].split() or by_id.get(i, r)[col["case"]] == "nominative"]
            frame["A0"], frame["A1"] = acts, [i for i in frame.get("A1", []) if i not in acts]
        out[me[0]][me[1]][me[2]].append([me[3], w["s"], w["m"], part(frame.get("A0", []), me[:3]), part(frame.get("A1", []), me[:3]), part(frame.get("A2", []) + frame.get("AA2", []), me[:3])])
        n += 1
    return out, n


def words(out, lang):
    """The words of one Bible, New Testament, with the Greek words behind them."""
    if lang == "ja":
        path = out / "lex.align.json"
        if not path.exists():
            return {}
        got = defaultdict(Counter)
        for s, e in json.loads(path.read_text(encoding="utf8"))["strongs"].items():
            for r in e["r"]:
                got[r["ja"]][s] += r["n"]
        return got
    text, got = TEXT_OF[lang], defaultdict(Counter)
    lead = people.LEAD.get(lang, set())
    for path in sorted((out / "links" / text).glob("*/*.json")):
        t = out / "t" / text / path.parent.name / path.name
        verses = None
        for v, ls in json.loads(path.read_text(encoding="utf8"))["verses"].items():
            for l in ls:
                if len(l["s"]) != 1 or l["s"][0][0] != "G":
                    continue
                verses = verses or json.loads(t.read_text(encoding="utf8"))["v"]
                said = " ".join(verses[v][a:b] for a, b in l["sp"])
                if lang == "zh":
                    got[re.sub(r"[^㐀-鿿]", "", said)][l["s"][0]] += 1
                    continue
                ws = [w for w in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)*", said.replace("’", "'")) if w.lower() not in lead and len(w) > 1]
                if len(ws) == 1:                      # "of the world" is one word with what goes before it; "has eternal" is not
                    got[fold(ws[0])][l["s"][0]] += 1
    got.pop("", None)
    return got


def build(out, macula, wid, write):
    order = [c for c, b in json.loads((out / "manifest.json").read_text(encoding="utf8"))["books"].items() if not b.get("ot")]
    greek = {}
    for book in order:
        for path in (out / "t" / "grc" / book).glob("*.json"):
            for v in json.loads(path.read_text(encoding="utf8"))["verses"]:
                for w in v["w"]:
                    if w.get("i"):
                        greek[(book, int(path.stem), v["v"], w["i"])] = w
    got, n = verbs(macula, {k: v for k, v in wid.items() if v in greek}, greek)
    for book in order:
        s, m = {}, {}
        no = lambda d, k: d.setdefault(k, len(d))  # noqa: E731
        v = {c: {vs: [[r[0], no(s, r[1]), no(m, r[2])] + [[[no(s, a), b] for a, b in p] for p in r[3:]] for r in rows] for vs, rows in x.items()} for c, x in sorted(got.get(book, {}).items())}
        write(out / "gram" / f"{book}.json", {"s": list(s), "m": list(m), "v": v})
    names = {}
    for path in sorted((out / "who" / "e").glob("G*.json")):
        for s, e in json.loads(path.read_text(encoding="utf8")).items():
            other = [n for n, _ in e["f"] if n != s and n[0] == "G"]
            if e["k"] in ("man", "woman") and other:
                names[s] = other
    write(out / "gram" / "names.json", names)
    known = {}
    for lang in ("en", "es", "fr", "zh", "ja"):
        if lang != "ja" and not (out / "links" / TEXT_OF[lang]).exists():
            continue
        w = {k: sorted(c.items(), key=lambda x: -x[1])[:8] for k, c in words(out, lang).items()}
        if w:
            known[lang] = len(w)
            write(out / "gram" / f"words.{lang}.json", w)
    return {"verbs": n, "words": known}


def main():
    import build_workspace as bw
    path = bw.find("raw/macula/macula-greek-SBLGNT.tsv", "OWS_DATA", bw.HOME_DATA)
    if not path or not (bw.OUT / "manifest.json").exists():
        sys.exit("needs data/raw/macula/macula-greek-SBLGNT.tsv and workspace data (scripts/build_workspace.py)")
    bw.write_macula_roles()
    print(json.dumps(build(bw.OUT, path, bw.WID, people.write)))
    m = json.loads((bw.OUT / "manifest.json").read_text(encoding="utf8"))
    m["gram"] = True
    (bw.OUT / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
