"""Bible dictionary articles on the people and places of the study workspace: frontends/workspace/data/who/d/<article>.json.

Source: Aquifer Open Bible Dictionary, English (2026), Mission Mutual, adapted from the Tyndale Open Bible Dictionary (2023),
CC BY-SA 4.0, https://github.com/BibleAquifer/AquiferOpenBibleDictionary, revision d9768f2. Read from
data/raw/bible-dictionary/*.content.json (not committed):  python3 scripts/workspace_dictionary.py --fetch   (21 MB)

An article belongs to a person or place when it has that name and names verses in which that person or place stands; of
several, the one with the most such verses. Its page then carries the article's number ("a" in who/e/). The articles are
share-alike, so they have a folder of their own with the licence beside them.

  python3 scripts/workspace_dictionary.py     adds the articles to workspace data that has people and places already
"""
import html
import json
import re
import shutil
import sys
import urllib.request
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontends" / "workspace" / "data"
RAW = ROOT / "data" / "raw" / "bible-dictionary"
REVISION = "d9768f2e942796c9083c80a764b0140536c8dafc"
URL = f"https://raw.githubusercontent.com/BibleAquifer/AquiferOpenBibleDictionary/{REVISION}/eng/json/"
SOURCE = {"id": "aquifer-dictionary", "name": "Aquifer Open Bible Dictionary, English (2026), adapted from the Tyndale Open Bible Dictionary (2023)",
          "used": "People and places: the Bible dictionary article on a name", "license": "CC BY-SA 4.0",
          "license_url": "https://creativecommons.org/licenses/by-sa/4.0/", "url": "https://github.com/BibleAquifer/AquiferOpenBibleDictionary",
          "credit": "Aquifer Open Bible Dictionary, © 2026 Mission Mutual, an adaptation of the Tyndale Open Bible Dictionary, © 2023 Tyndale House Publishers. Both CC BY-SA 4.0.",
          "changes": "Only articles on people and places. Verse references and names with a page here are links; pointers to other articles are taken out. "
                     "Articles, and single points of an article, that take a side where churches differ are left out."}

# Articles left out, by title: what they say answers a question churches answer differently as if one answer were the only one,
# or describes peoples in words of another time. A first choice from reading the articles where such words stand; whoever answers
# for the teaching decides. An article comes back by taking its name out.
LEFT_OUT = {
    # Mary and the brothers of Jesus
    "Mary", "James (Person)", "Joses", "Jude (Person)", "Brothers of Jesus", "Clopas", "Cleopas", "Alphaeus", "Salome",
    # women in church offices
    "Eve", "Phoebe", "Tryphosa", "Tryphena", "Junia", "Julia", "Andronicus", "Priscilla and Aquila", "Prisca, Priscilla", "Aquila",
    # Peter and the church of Rome
    "Peter the Apostle", "Cephas", "Linus", "Clement",
    # Christ, the fall, the powers, the dead
    "Christ", "Adam (Person)", "Melchizedek", "Satan", "Lucifer", "Sheol", "Hades", "Gehenna", "Abaddon",
    # election and the end times
    "Destiny", "Gog", "Magog", "En-Eglaim", "Antichrist",
    # baptism and the gifts of the Spirit
    "Cornelius", "Hymenaeus", "Maranatha",
    # peoples described by race, or the curse of Ham
    "Ham (Person)", "Canaan, Canaanite", "Cush (Place)", "Cush (Person)", "Egypt, Egyptian", "Phoenicia, Phoenicians", "Sychar", "Ethiopia",
    # the Sabbath and Sunday; whom Revelation 17 means; the wars of our own time over the land
    "Sabbath", "Rome (City)", "Judea, Judeans", "Gaza",
    # other questions of teaching, or of the reliability of a book
    "Shishak", "Rehoboam", "THEUDAS", "Quirinius",
}
NOT_A_NAME = re.compile(r", (Book|Books|Letter|Letters|First Letter|Second Letter|Tribe|Gospel)\b|, .* [Oo]f$|\((Month|Animal|Noun|Book|Astronomy)\)")
POINT_OUT = re.compile(r"[Bb]rothers? of (Jesus|the Lord)|Jesus[’'](s)? (half-)?brother|Lord[’']s brother")


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    for n in range(1, 27):
        name = f"{n:03d}.content.json"
        if not (RAW / name).exists():
            with urllib.request.urlopen(URL + name) as r:
                (RAW / name).write_bytes(r.read())
    print("bible dictionary:", sum(p.stat().st_size for p in RAW.glob("*.json")), "bytes in", RAW)


class Article(HTMLParser):
    """An article as simple, safe HTML: headings, paragraphs, lists and emphasis; a verse reference as a button the page can follow; a
    pointer to an article on a name with a page here as a button too; the words of every other tag."""
    KEEP = {"p", "ul", "ol", "li", "em", "strong", "blockquote"}
    HEAD = {"h2": "h5", "h3": "h6"}

    def __init__(self, order, page_of):
        super().__init__(convert_charrefs=True)
        self.order, self.page_of, self.out, self.open, self.skip = order, page_of, [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("h1", "table"):
            self.skip += 1
        elif self.skip:
            return
        elif tag in self.KEEP:
            self.out.append(f"<{tag}>")
        elif tag in self.HEAD:
            self.out.append(f"<{self.HEAD[tag]}>")
        elif tag == "br":
            self.out.append(" ")
        elif tag == "data":
            at = dict(attrs)
            to, end = at.get("data-start-ref") or "", ""
            if at.get("class") == "bible-ref" and re.fullmatch(r"\d{8}", to) and 1 <= int(to[:2]) <= 66:
                self.out.append(f'<button class="lx-ref" data-ref="{self.order[int(to[:2]) - 1]}.{int(to[2:5])}.{max(1, int(to[5:]))}">')
                end = "</button>"
            elif at.get("class") == "resource-ref":
                page = self.page_of.get(at.get("data-content-id"))
                self.out.append(f'<button class="pp-in" data-who="{page}">' if page else "\x01")
                end = "</button>" if page else "\x02"
            self.open.append(end)

    def handle_endtag(self, tag):
        if tag in ("h1", "table"):
            self.skip -= 1
        elif self.skip:
            return
        elif tag in self.KEEP:
            self.out.append(f"</{tag}>")
        elif tag in self.HEAD:
            self.out.append(f"</{self.HEAD[tag]}>")
        elif tag == "data" and self.open:
            self.out.append(self.open.pop())

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data))


GONE = "\x01[^\x01\x02]*\x02"                      # a pointer to an article that is not here
SEE = re.compile(r"\s*\(?(?:<em>)?\s*\b[Ss]ee(?: also)?\b\s*(?:</em>)?\s*(?:<em>\s*also\s*</em>)?\s*(?:" + GONE + r"|[;,.\s#\d]|and\b)+\)?")


def clean(content, order, page_of):
    p = Article(order, page_of)
    p.feed(content)
    p.close()
    s = re.sub(r"\s+", " ", "".join(p.out).replace("\xa0", " "))
    s = re.sub(r'<button class="lx-ref"[^>]*>\u2013</button>', "\u2013", s)                              # "17:7", "\u2013", "8": one reference in three pieces
    for _ in range(3):
        s = re.sub(r'(<button class="lx-ref" data-ref="([^"]*)">[^<]*)</button>(\u2013?)<button class="lx-ref" data-ref="\2">([^<]*)</button>', r"\1\3\4</button>", s)
    whole = s
    s = re.sub(r"<li>(?:(?!</?li>).)*?</li>", lambda m: "" if POINT_OUT.search(re.sub("<[^>]+>", "", m.group(0))) else m.group(0), s)
    if s != whole:                                      # one man fewer in the list: "Nine men had this name" would be wrong now
        s = re.sub(r"\b(?:Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve) (men|people|persons)\b", r"Several \1", s, count=1)
    s = re.sub(r"<p>\s*(?:<strong>)?Preview(?:</strong>)?\s*</p>\s*<ul>.*?</ul>", "", s)      # a table of contents
    s = re.sub(r"(;|,)\s*(?:" + GONE + r")(?=\s*(?:[;,.)]|</p>))", "", s)                      # one of several pointers
    s = re.sub(r"(?:" + GONE + r")\s*[;,]\s*(?=<button)", "", s)
    s = SEE.sub(lambda m: "" if "\x01" in m.group(0) else m.group(0), s)
    s = s.replace("\x01", "").replace("\x02", "")
    for _ in range(3):
        s = re.sub(r"<(p|li|em|strong|ul|ol|h5|h6)>[\s.;,*]*</\1>", "", s)
    s = re.sub(r"(<(?:p|li)>)[\s*]+", r"\1", s)
    s = re.sub(r'\((<button class="lx-ref"[^>]*>[^<]{1,24}</button>)', r'<span class="nb">(\1</span>', s)   # the bracket stays with its verse
    return re.sub(r"\s+(</(?:p|li)>)", r"\1", s).strip()


def verses(content, order):
    got = set()
    for a, b in re.findall(r'data-start-ref="(\d{8})" data-end-ref="(\d{8})"', content):
        if not 1 <= int(a[:2]) <= 66:
            continue
        book, ch, v = order[int(a[:2]) - 1], int(a[2:5]), int(a[5:])
        last = int(b[5:]) if a[:5] == b[:5] else v
        got |= {(book, ch, x) for x in range(v, min(last, v + 80) + 1)}
    return got


def title_names(t):
    """The names a title stands for: "Achan, Achar", "Canaan, Canaanite", "Paul the Apostle"."""
    t = re.sub(r"\s*\(.*?\)", "", t)
    t = re.sub(r",? the (Apostle|Baptist)$", "", t, flags=re.I)
    return [x.strip().lower() for x in t.split(",") if x.strip()] + (["pilate"] if t == "Pontius Pilate" else [])


POINTER = re.compile(r'[Ss]ee(?:</em>)?\s*(?:<em>)?\s*<data class="resource-ref" data-content-id="(\d+)"')


def follow(i, arts, names):
    """The article a mere pointer sends the reader to, when it is on the same person or place: "Israel (Person) ... See Jacob"."""
    words = re.sub("<[^>]+>", "", arts[i]["content"])
    to = POINTER.search(arts[i]["content"]) if len(words) < 420 else None
    return to.group(1) if to and to.group(1) in arts and names & set(title_names(arts[to.group(1)]["title"])) else i


def build(out, raw, write):
    who = out / "who"
    order = json.loads((out / "manifest.json").read_text(encoding="utf8"))["order"]
    arts = {}
    for f in sorted(raw.glob("*.content.json")):
        for a in json.loads(f.read_text(encoding="utf8")):
            if a["language"] == "eng" and not NOT_A_NAME.search(a["title"]):
                arts[a["content_id"]] = a
    by_name, at = defaultdict(list), {}
    for i, a in arts.items():
        for name in title_names(a["title"]):
            by_name[name].append(i)
        at[i] = verses(a["content"], order)
    shards = {p: json.loads(p.read_text(encoding="utf8")) for p in sorted((who / "e").glob("*.json"))}
    chosen = {}
    for shard in shards.values():
        for i, e in shard.items():
            e.pop("a", None)
            here = {(b, int(c), v) for b, cs in e["refs"].items() for c, vs in cs.items() for v in vs}
            best = (0, 0, 0, None)
            for n, f in enumerate(e["f"]):
                for a in by_name.get(f[1]["en"].lower(), []):
                    t = arts[a]["title"]
                    if (e["k"] == "place" and "(Person" in t) or (e["k"] in ("man", "woman") and re.search(r"\((Place|Tribe|City|Monster|Idol)", t)):
                        continue
                    hits = len(at[a] & here)
                    if n and (hits < 2 or hits * 3 < e["n"]):   # by another name of the person: only when most of the verses agree
                        continue
                    best = max(best, (min(hits, 3), -n, hits, a), key=lambda x: x[:3])   # the main name first, once three verses agree
            if best[0]:
                chosen[i] = follow(best[3], arts, {f[1]["en"].lower() for f in e["f"]})
    kept = {i: a for i, a in chosen.items() if arts[a]["title"] not in LEFT_OUT}
    page_of, most = {}, {}
    for shard in shards.values():                       # an article on several people of one name leads to the one named most often
        for i, e in shard.items():
            a = kept.get(i)
            if a and e["n"] > most.get(a, 0):
                most[a], page_of[a] = e["n"], i
    shutil.rmtree(who / "d", ignore_errors=True)
    done = {}
    for a in sorted(set(kept.values())):
        body = clean(arts[a]["content"], order, page_of)
        if len(re.sub("<[^>]+>", "", body)) >= 60:      # what is left of a mere pointer is no article
            done[a] = 1
            write(who / "d" / f"{a}.json", {"t": arts[a]["title"].replace("THEUDAS", "Theudas"), "h": body})
    n = 0
    for p, shard in shards.items():
        for i, e in shard.items():
            if kept.get(i) in done:
                e["a"] = kept[i]
                n += 1
        write(p, shard)
    (who / "d" / "LICENCE.txt").write_text("%s\n%s\nThe files in this folder are shared under the same licence, %s\nSource: %s\nChanges: %s\n" % (
        SOURCE["name"], SOURCE["credit"], SOURCE["license_url"], SOURCE["url"], SOURCE["changes"]), encoding="utf8")
    return {"articles": len(done), "entries with one": n, "left out": sorted({arts[a]["title"] for a in chosen.values()} & LEFT_OUT)}


def main():
    if "--fetch" in sys.argv:
        fetch()
    if not list(RAW.glob("*.content.json")) or not (OUT / "who" / "e").exists():
        print("bible dictionary: no source files or no people data here; nothing written")
        return
    sys.path.insert(0, str(ROOT / "scripts"))
    from workspace_people import write
    print(json.dumps(build(OUT, RAW, write), ensure_ascii=False))
    m = json.loads((OUT / "manifest.json").read_text(encoding="utf8"))
    m["sources"] = [s for s in m["sources"] if s["id"] != SOURCE["id"]] + [SOURCE]
    (OUT / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
