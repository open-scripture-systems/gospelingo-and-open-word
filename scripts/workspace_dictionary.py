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
                     "Articles and single sentences that take a side where churches differ, that hurt a people or that say something wrong are left out."}

# Every article (2,463: those shown and those a first word search had set aside) was read in full on 2026-12-26 by one of three
# readers, who marked 247 passages; each marked passage was judged a second time by another reader, who was not told the first
# verdict. What either of them would not show is out: whole articles here, single sentences in CUT.
# What only leans one way stays. Whoever answers for the teaching decides; an article or a sentence comes back by taking its line out.
LEFT_OUT = {
    # one church's answer to a question on which churches differ
    "Peter the Apostle", "Cephas", "Joses", "Sabbath", "Gehenna", "Hades", "Sheol", "Satan", "Lucifer", "Magog", "En-Eglaim", "Rehoboam", "Bel",
    # words that hurt a people
    "Egypt, Egyptian", "Canaan, Canaanite", "Cush (Place)", "Ham (Person)", "Phoenicia, Phoenicians", "Sychar",
    # the point on the mother or the brother of Jesus is taken out below (POINT_OUT), and without it the article misleads
    "Mary", "James (Person)", "Jude (Person)", "Brothers of Jesus",
    # the rape of Tamar told as a seduction; Vashti as an example of order at home
    "Tamar (Person)", "Shethar",
    # short articles whose main statement is wrong: Ahian and Aniam were of Manasseh, Sodi was not a spy, Shua was the father
    "Ahian", "Aniam", "Sodi", "Onan",
    # the wars of our own time over the land; not a person or place
    "Judea, Judeans", "Gaza", "Christ", "Destiny",
}
# Sentences left out: (article, from, to), whole sentences from the one with the first words to the one with the last.
CUT = [
    ("3288", "The mistake might be", ""), ("3320", "Abram trusted God", ""), ("3459", "When David heard that", "2 Samuel 15:31"), ("3667", "Apollos did not know about", "become followers of Jesus"),
    ("3795", "However, during the Middle Ages", ""), ("4127", "Bera was one of five", ""), ("4769", "David probably compiled Book I", ""), ("4878", "This cruel action suggests", ""),
    ("5025", "The Assyrian king sent", ""), ("5333", "One of the two angels", ""), ("5360", "Hillel's school emphasized", "more important than tradition"), ("5453", "The book of Judges is the first", ""),
    ("5468", "When Absalom rebelled", ""), ("5537", "Before his own death in 323", ""), ("5558", "The apocryphal book Bel", ""), ("5613", "Haman became angry with", ""),
    ("6019", "It is certain that, early", "Mar Thoma"), ("6058", "It was this act of faith", ""), ("6058", "Nahor officially engaged", ""), ("6104", "These discoveries show", "allowing communities to grow"),
    ("6117", "They had the predatory", ""), ("6117", "Both areas were ruled by Philip", ""), ("6153", "Here the canon", ""), ("6315", "His father\u2019s name was Hilkiah", ""),
    ("6321", "In fact, Jericho is one", ""), ("6321", "They usually report seeing", "West Bank city"), ("6333", "Paleolithic and Mesolithic", ""), ("6363", "Jesus was a chief", ""),
    ("6429", "The book is primarily", ""), ("6466", "At first, he reigned with", ""), ("6605", "French archaeologists found", "growing crops"), ("7014", "Revelation predicts", ""),
    ("7086", "Gadite leader registered", ""), ("7215", "Archaeology confirms", ""), ("7335", "Nebuchadnezzar quickly moved", ""), ("7452", "IIt was not because", ""),
    ("7614", "The Jews had closely followed", "submit to the Jewish law"), ("7674", "This predictive prophecy", ""), ("7696", "The importance the Pharisees", "relaxing the divine standards"),
    ("7712", "Jews at that time felt", "But Philip was different"), ("7774", "These accounts take the full", "ultimately responsible"), ("7790", "His name, which means", "20th century BC"),
    ("8025", "He also prophesied", ""), ("8076", "He, as the nearest", ""), ("8224", "He was soon known", ""), ("8266", "However, in like manner", ""), ("8463", "Because Shunem was on", "raised a woman\u2019s son"),
    ("8624", "The same scriptures predicted", ""), ("8624", "Judaism\u2019s exclusive", ""), ("8821", "Two books from the Apocrypha", ""), ("8950", "Ezekiel\u2019s description of Tyre", "fall of both Satan and Tyre"),
]
# People whose own point in an article on several of one name is taken out: they get no article
NO_ARTICLE = {"G2501G", "G2385I", "G2500G", "G4613H", "G2455I", "G3137G"}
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


SENTENCE = re.compile(r'(?<=[.!?])[\u201d\u2019")\]]*\s+(?=[\u201c\u2018"(]?[A-Z0-9])')
SHORT = re.compile(r"\b(?:Mt|St|Dr|cf|vv?|c|chs?|vol|Pss?|Sm|Kgs|Chr|Gn|Ex|Dt|Is|Jer|Ez|Dn|Lk|Jn|Rom|Cor|No)\.$|^\s*\d+\.$")
BLOCK = re.compile(r"(<(?:p|li)>)((?:(?!</?(?:p|li|ul|ol)>).)*)")


def cut(body, first, last):
    """The article without the sentences from the one that holds the words `first` to the one that holds `last` (or that one alone),
    within one paragraph. Raises ValueError when the words are not there: a new edition of the source needs a new look."""
    for m in BLOCK.finditer(body):
        inner, plain, at, i = m.group(2), [], [], 0
        while i < len(inner):                       # the plain text, and where each of its letters stands in the html
            if inner[i] == "<":
                i = inner.index(">", i) + 1
                continue
            e = re.match(r"&[#\w]+;", inner[i:])
            plain.append(html.unescape(e.group(0)) if e else inner[i])
            at.append(i)
            i += len(e.group(0)) if e else 1
        text = "".join(plain)
        a = text.find(first)
        b = text.find(last, a) if last else a
        if a < 0 or b < 0:
            continue
        ends = [0] + [x.end() for x in SENTENCE.finditer(text) if not SHORT.search(text[:x.start()])] + [len(text)]
        start, stop = max(x for x in ends if x <= a), min(x for x in ends if x > b)
        gone = inner[at[start]:at[stop] if stop < len(at) else len(inner)]
        tags = "".join(re.findall(r"</?(?:em|strong|span|button)[^>]*>", gone))
        while True:                                 # tags opened and closed inside the part go with it; a lone one stays
            less = re.sub(r"<(em|strong|span|button)[^>]*></\1>", "", tags)
            if less == tags:
                break
            tags = less
        return body[:m.start(2)] + inner[:at[start]] + tags + inner[at[start] + len(gone):] + body[m.end(2):]
    raise ValueError(f"not in the article: {first} ... {last}")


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
    kept = {i: a for i, a in chosen.items() if arts[a]["title"] not in LEFT_OUT and i not in NO_ARTICLE}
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
        for i, first, last in CUT:
            if i == a:
                body = cut(body, first, last)
        for _ in range(2):
            body = re.sub(r"<(p|li|ul|ol)>\s*</\1>", "", body)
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
