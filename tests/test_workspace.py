"""Study workspace: the shared data layer and the page itself.

Needs the built data (python3 scripts/build_workspace.py). The browser test needs Python Playwright with
Chromium; it is skipped when either is missing. Set WORKSPACE_SHOT to a path to save a screenshot.
"""
import functools
import http.server
import json
import os
import threading
import unicodedata
import unittest
from pathlib import Path

# No sound from automated runs (Kentaro, 2026-12-07). --mute-audio does not silence speechSynthesis on macOS (the text goes to the
# system speech service), so speak() and media play() are replaced before any page script runs; calls are kept in window.__silenced.
SILENT = '(() => { try { const log = window.__silenced = []; if (window.speechSynthesis) { const s = window.speechSynthesis; s.speak = function (u) { log.push(["speak", u && u.text]); setTimeout(() => { try { u.dispatchEvent(new Event("end")); } catch (e) {} }, 0); }; } if (window.HTMLMediaElement) HTMLMediaElement.prototype.play = function () { log.push(["play", this.currentSrc || this.src]); return Promise.resolve(); }; } catch (e) {} })();'

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "frontends" / "workspace"
DATA = SITE / "data"

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


def nfc(s):
    return unicodedata.normalize("NFC", s)


def rail_open(page, panel):
    """Open a panel from the rail: its menu first if that menu is closed (the rail groups the panels in four menus)."""
    page.evaluate("id => { const d = document.querySelector('#rail [data-open=\"' + id + '\"]').closest('details'); if (d) d.open = true; }", panel)
    page.click('#rail [data-open="%s"]' % panel)


def pick_lang(page, code):
    """Choose an interface language. The switch was three buttons in a row (#langSeg); with Spanish, Chinese and French
    added, six no longer fit at 320px, so it is the site's globe menu now: open it, then press the language."""
    page.click('#langBtn')
    page.click('#langSeg [data-lang="%s"]' % code)


# The tests below were written on the "Japanese and English" layout (two Japanese texts, the Greek, the BSB, Word Study).
# A new reader now starts on the simpler "Start here" layout, so the tests name the layout they are about.
CLASSIC = "try { if (!localStorage.getItem('ws.layoutName')) localStorage.setItem('ws.layoutName', '\"nichiei\"'); } catch (e) {}"

# a reader whose own place is John 1:1, where most walks here start; without one the page opens at John 3:16
AT_JOHN_1 = "try { if (!localStorage.getItem('ws.at')) localStorage.setItem('ws.at', '[\"Jhn\",1,1]'); } catch (e) {}"


def load(rel):
    return json.loads((DATA / rel).read_text(encoding="utf-8"))


def draft_built():
    """True when the data was built with --draft-alignment (scripts/workspace.sh does that)."""
    return (DATA / "manifest.json").exists() and load("manifest.json")["alignment"]["present"]


needs_draft = unittest.skipUnless(draft_built(), "built without --draft-alignment: no draft to test")


@unittest.skipUnless((DATA / "manifest.json").exists(), "run scripts/build_workspace.py first")

class DataLayer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = load("manifest.json")
        cls.lex = load("lex.json")

    def greek(self, book, ch, v):
        return [x for x in load(f"t/grc/{book}/{ch}.json")["verses"] if x["v"] == v][0]

    def test_john_1_has_every_text(self):
        v1 = self.greek("Jhn", 1, 1)
        self.assertEqual(len(load("t/grc/Jhn/1.json")["verses"]), 51)
        self.assertEqual(" ".join(w["t"] for w in v1["w"]),
                         "Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν, καὶ θεὸς ἦν ὁ λόγος.")
        ja = load("t/kougo/Jhn/1.json")["v"]["1"]
        self.assertEqual("".join(s[0] for s in ja), "初めに言があった。言は神と共にあった。言は神であった。")
        self.assertIn(["言", "ことば"], ja)  # furigana kept
        self.assertTrue(load("t/bsb/Jhn/1.json")["v"]["1"].startswith("In the beginning was the Word"))
        self.assertEqual((v1["w"][4]["s"], v1["w"][4]["m"]), ("G3056", "N-NSM"))

    def test_all_27_books_are_built(self):
        m = self.manifest
        nt = [c for c in m["order"] if not m["books"][c].get("ot")]
        self.assertEqual(len(nt), 27)
        self.assertEqual(len(m["order"]), 66)  # the 39 Old Testament books come first (Logos build list item 11)
        self.assertEqual((nt[0], nt[-1], m["order"][0]), ("Mat", "Rev", "Gen"))
        self.assertEqual(sum(m["books"][c]["chapters"] for c in nt), 260)
        self.assertEqual(m["texts"]["grc"]["books"], nt)
        self.assertEqual(m["books"]["Rev"]["chapters"], 22)
        for code, b in m["books"].items():
            for text, info in m["texts"].items():
                if info.get("books") and code not in info["books"]:
                    continue  # a text that lists its books has only those (Greek: NT, Hebrew: OT, Denmo: 13)
                for ch in (1, b["chapters"]):
                    self.assertTrue((DATA / "t" / text / code / f"{ch}.json").exists(), f"{text} {code} {ch}")
            if not b.get("ot"):
                self.assertTrue((DATA / "refs" / f"{code}.json").exists())
        rom = self.greek("Rom", 8, 28)
        self.assertIn("G0025", [w.get("s") for w in rom["w"]])  # ἀγαπάω
        self.assertIn("万事を益", "".join(s[0] for s in load("t/kougo/Rom/8.json")["v"]["28"]))
        self.assertTrue(load("t/bsb/Rev/22.json")["v"]["21"].startswith("The grace of the Lord Jesus"))

    def test_sblgnt_words_carry_tagnt_data(self):
        s = self.manifest["stats"]
        self.assertGreater(s["sblgnt_matched"] / s["sblgnt_tokens"], 0.998)
        self.assertEqual(s["ja_mismatch"], 0)
        for code, b in s["books"].items():
            self.assertGreater(b["matched"] / b["tokens"], 0.99, code)
        # the long ending of Mark carries no SBL mark in TAGNT and is still matched
        self.assertTrue(all("s" in w for w in self.greek("Mrk", 16, 17)["w"]))
        # no apparatus mark is left in a word
        for code in ("Mat", "Rom"):
            blob = (DATA / "t" / "grc" / code / "1.json").read_text(encoding="utf-8")
            self.assertFalse(any(c in blob for c in "⸀⸁⸂⸃⸄⸅"))

    def test_verse_numbers_that_differ_are_said_not_hidden(self):
        notes = self.manifest["notes"]
        # Acts 19:41 of the translations is inside 19:40 in the SBLGNT; its words come from TAGNT's next verse
        self.assertEqual(notes["Act.19.41"], {"grc": "19:40"})
        tail = self.greek("Act", 19, 40)["w"][-6:]
        self.assertTrue(all(w.get("x") == "19:41" and w["i"] > 1000 for w in tail))
        # Romans 16:25-27 and Matthew 17:21 are not printed by the SBLGNT: the Greek is TAGNT's, and marked
        dox = self.greek("Rom", 16, 25)
        self.assertEqual(dox["src"], "tagnt")
        self.assertIn("NA28", dox["ed"])
        self.assertEqual(self.greek("Mat", 17, 21)["src"], "tagnt")
        self.assertNotIn("NA28", self.greek("Mat", 17, 21)["ed"])
        self.assertNotIn("21", load("t/bsb/Mat/17.json")["v"])   # the BSB leaves it out too
        self.assertIn("21", load("t/kougo/Mat/17.json")["v"])
        # the Kougo-yaku and the Contemporary Bible print Romans 1:9-10 together
        self.assertEqual(notes["Rom.1.10"], {"kougo": "1:9", "ccb": "1:9-10"})
        # 2 Corinthians 13: the English 13:14 is the Greek 13:13 and keeps its own number as a label
        co = load("t/bsb/2Co/13.json")
        self.assertEqual(co["lab"], {"12": "13:12-13", "13": "13:14"})
        self.assertTrue(co["v"]["13"].startswith("The grace of the Lord Jesus Christ"))
        self.assertEqual(self.manifest["books"]["2Co"]["verses"]["13"], 13)
        self.assertEqual(notes["3Jn.1.15"], {"bsb": "1:14", "kjv": "1:14", "web": "1:14", "jpnm": "1:14", "spa": "1:14"})
        # the WEB prints the doxology of Romans after 14:23; every text points at where the other has it
        self.assertEqual(notes["Rom.16.25"], {"web": "14:24", "jpnm": "14:24"})  # the Freedom Bible is numbered like the WEB
        self.assertEqual(notes["Rom.14.24"]["kjv"], "16:25")
        self.assertTrue(load("t/web/Rom/14.json")["v"]["24"].startswith("Now to him who is able"))
        self.assertEqual(self.manifest["books"]["Rom"]["verses"]["14"], 26)

    def test_five_versions_for_the_parallel_panel(self):
        self.assertEqual(list(self.manifest["texts"]), ["grc", "kougo", "bungo", "bsb", "web", "kjv", "denmo", "jpnm", "ccb", "cmn", "fra", "pdt", "spa", "urd", "hbo"])
        # the Urdu Bible (CC BY-SA 4.0): its own folder, right to left, its notice in the sources, joined verses labelled
        urd = self.manifest["texts"]["urd"]
        self.assertEqual((urd["lang"], urd.get("dir")), ("ur", "rtl"))
        self.assertIn("CC BY-SA 4.0", urd["note"]["en"])
        self.assertNotIn("has checked", urd["note"]["en"])
        src = [s for s in self.manifest["sources"] if s["id"] == "urdoucv"][0]
        self.assertIn("Copyright © 1999, 2005, 2022, 2024 by Biblica, Inc.", src["credit"])
        self.assertIn("same licence", src["license"])
        self.assertTrue(load("t/urd/Jhn/3.json")["v"]["16"].startswith("کیونکہ خُدا نے دُنیا"))
        self.assertEqual(load("t/urd/Gal/2.json")["lab"], {"19": "2:19-20"})
        self.assertEqual(load("t/web/Gal/2.json")["lab"], {})  # the joined verses of the Urdu are its own
        self.assertTrue(load("t/urd/Gen/1.json")["v"]["1"])

    def test_urdu_verses_are_the_usfm_word_for_word(self):
        """Every Urdu verse equals the eBible USFM with notes and markers taken out and spaces collapsed, never deleted.
        Built here a second way, over the whole book at once, so a fault in the reader shows as a difference."""
        import glob, re, sys
        files = sorted(glob.glob(os.path.join(ROOT, "data", "raw", "urdoucv", "usfm", "*urdoucv.usfm")))
        if len(files) != 66 or "urd" not in self.manifest["texts"]:
            self.skipTest("no Urdu USFM here (scripts/fetch_data.sh) or no Urdu in this build")
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import workspace_books, build_workspace as bw
        nt_codes = list(workspace_books.table()[0])
        ot_codes = {b[1]: b[0] for b in workspace_books.OT_BOOKS}
        compared = differ = 0
        examples = []
        for f in files:
            text = open(f, encoding="utf-8").read()
            bid = re.match(r"\\id (\w+)", text).group(1)
            code = nt_codes[bw.JPNM_NT.index(bid)] if bid in bw.JPNM_NT else ot_codes[bw.OT_ORDER_OSIS[bw.JPNM_OT.index(bid)]]
            text = re.sub(r"\\[fx] \+.*?\\[fx]\*", "", text)
            text = "\n".join(l for l in text.splitlines() if not re.match(r"\s*\\(id|ide|h|toc\d|mt\d|s\d?|r|ms\d?|mr|sp|d|cl|cp|rem|qa)\b", l))
            for chapter in re.split(r"\\c ", text)[1:]:
                ch = int(chapter.split()[0])
                body = re.sub(r"(^|\n)\s*\\(?!v\b)[a-z]+\d*(?=\s|$)", " ", chapter[len(str(ch)):])   # paragraph and poetry markers
                body = re.sub(r"\\[a-z]+\d*\*", "", body)
                body = re.sub(r"\\(?!v )[a-z]+\d*\s", "", body)
                got = {}
                for m in re.finditer(r"\\v (\d+)\S*\s(.*?)(?=\\v \d|$)", body, re.S):
                    v, words = int(m.group(1)), re.sub(r"\s+", " ", m.group(2)).strip()
                    to = bw.KJV_NUMBERS.get("%s.%d.%d" % (code, ch, v), ("%s.%d.%d" % (code, ch, v),))[0]  # the Greek numbering, as for every text
                    k = int(to.split(".")[2])
                    got[k] = (got[k] + " " + words) if k in got else words
                path = os.path.join(DATA, "t", "urd", code, "%d.json" % ch)
                built = json.load(open(path, encoding="utf-8"))["v"] if os.path.exists(path) else {}
                for v, want in got.items():
                    if not want:
                        continue
                    compared += 1
                    have = built.get(str(v))
                    if have != want:
                        differ += 1
                        if len(examples) < 3:
                            examples.append((code, ch, v, want[:60], (have or "")[:60]))
        print("Urdu verses compared with the USFM: %d, different: %d" % (compared, differ))
        self.assertGreater(compared, 31000)
        self.assertEqual(differ, 0, examples)
        # フリーダム・バイブル: all 66 books (no book list), labelled a draft with no word alignment; notes and headings cut out
        jpnm = self.manifest["texts"]["jpnm"]
        self.assertNotIn("books", jpnm)
        self.assertIn("no links to the Greek or Hebrew", jpnm["note"]["en"])
        self.assertTrue(load("t/jpnm/Jhn/1.json")["v"]["1"].startswith("初めに言葉があった。"))
        self.assertNotIn("κατέλαβεν", load("t/jpnm/Jhn/1.json")["v"]["5"])   # its footnote is not shown
        self.assertNotIn("25", load("t/jpnm/Rom/16.json")["v"])               # a verse holding only a footnote is dropped
        self.assertTrue(load("t/jpnm/Gen/1.json")["v"]["1"])
        self.assertEqual(load("t/jpnm/2Co/13.json")["lab"], {"12": "13:12-13", "13": "13:14"})
        # 電網聖書 is a 13-book draft: the manifest says which books, and John 3:16 reads as the draft does
        self.assertEqual(len(self.manifest["texts"]["denmo"]["books"]), 13)
        self.assertNotIn("Rom", self.manifest["texts"]["denmo"]["books"])
        self.assertTrue(load("t/denmo/Jhn/3.json")["v"]["16"].startswith("神はご自分のひとり子を与えるほどに世を愛された"))
        bungo = load("t/bungo/Jhn/3.json")["v"]["16"]
        self.assertTrue("".join(s[0] for s in bungo).startswith("それ神はその獨子を賜ふほどに世を愛し給へり"))  # old forms kept
        self.assertIn(["獨子", "ひとりご"], bungo)
        self.assertEqual(load("t/kjv/Jhn/3.json")["v"]["16"],
                         "For God so loved the world, that he gave his only begotten Son, that whosoever believeth in him "
                         "should not perish, but have everlasting life.")
        self.assertIn("only born Son", load("t/web/Jhn/3.json")["v"]["16"])
        self.assertIn("prayer and fasting", load("t/kjv/Mat/17.json")["v"]["21"])
        for tid, n in self.manifest["stats"]["texts"].items():
            if tid != "grc":
                self.assertGreater(n, 5500 if tid == 'denmo' else 7900, tid)  # a whole New Testament each (the OT adds more); 電網聖書 is 13 books
        for tid in ("bungo", "web", "kjv"):                      # 2 Corinthians 13 lines up with the Greek numbers
            self.assertEqual(load(f"t/{tid}/2Co/13.json")["lab"], {"12": "13:12-13", "13": "13:14"}, tid)

    def test_book_names_a_reader_types(self):
        alias = self.manifest["alias"]
        for name, code in (("john", "Jhn"), ("ヨハネ", "Jhn"), ("1cor", "1Co"), ("icorinthians", "1Co"), ("第一コリント", "1Co"),
                           ("コリント人へ第一手紙", "1Co"), ("1ヨハネ", "1Jn"), ("ヨハネ手紙一", "1Jn"), ("ヨハネ第一", "1Jn"),
                           ("使徒", "Act"), ("使徒行伝", "Act"), ("黙示録", "Rev"), ("ローマ", "Rom"), ("phlm", "Phm"), ("mt", "Mat")):
            self.assertEqual(alias.get(name), code, name)

    @needs_draft
    def test_alignment_stays_in_its_own_files(self):
        for path in (DATA / "t").rglob("*.json"):
            self.assertNotIn('"sp"', path.read_text(encoding="utf-8"), path)
        self.assertEqual(load("align/Jhn/1.json")["status"], "unverified")
        self.assertEqual(load("lex.align.json")["status"], "unverified")
        e = self.lex["G3056"]
        self.assertEqual(nfc(e["l"]), nfc("λόγος"))
        self.assertEqual((e["n"], e["na"]), (329, 329))  # words shown here; NA words in TAGNT (330 with Byz-only words)
        self.assertEqual(sum(e["bk"].values()), e["n"])
        self.assertEqual(e["bk"]["Jhn"], 40)
        self.assertEqual(len(load("refs/Jhn.json")["G3056"]), 40)
        self.assertNotIn("r", e)
        self.assertEqual(self.manifest["alignment"], {"status": "unverified", "present": True, "default": "off"})
        # a link whose Japanese is in the next verse carries its text and marks nothing in this verse
        far = [l for l in load("align/Jhn/5.json")["verses"]["28"] if l.get("in")]
        self.assertEqual((far[0]["in"], far[0]["t"], far[0]["sp"]), ("5:29", "来るであろう", []))

    @needs_draft
    def test_articles_and_particles_are_shown_unlinked(self):
        a = load("align/Jhn/1.json")
        # John 1:1: ἐν (word 1) was drafted as に, a particle alone; ὁ (word 4) has no link. Neither is shown.
        self.assertEqual(a["u"]["1"]["1"], "p")
        linked = {i for l in a["verses"]["1"] for i in l["g"]}
        self.assertNotIn(1, linked)
        strongs = {s for ch in (DATA / "align").rglob("*.json") for ls in json.loads(ch.read_text(encoding="utf-8"))["verses"].values()
                   for l in ls for s in l["s"]}
        self.assertNotIn("G3588", strongs)                       # no article is linked anywhere
        la = load("lex.align.json")
        self.assertEqual(la["strongs"]["G3588"]["r"], [])
        self.assertGreater(la["strongs"]["G3588"]["held"], 2000)
        kai = [r["ja"] for r in la["strongs"]["G2532"]["r"]]     # καί: また, そして stay; と alone does not
        self.assertIn("また", kai)
        self.assertNotIn("と", kai)
        for word in ("もの", "しかし", "もし", "として", "により"):  # words, not particles
            self.assertNotIn(word, la["particles"])
        review = self.manifest["stats"]["review"]
        self.assertEqual(sum(a["count"].values()), sum(len(v) for v in a["verses"].values()) + sum(len(v) for v in a["u"].values()))
        self.assertGreater(review["m"], 80000)
        self.assertEqual(review["ok"], 0)                        # no person has signed anything off yet

    def test_a_named_verdict_changes_a_links_state(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_workspace as bw
        import tempfile
        a = {"ja": "初めに言があった。", "links": [
            {"g": [2], "s": ["G0746"], "ja": ["初め"], "spans": [[0, 2]]},
            {"g": [4, 5], "s": ["G3588", "G3056"], "ja": ["言"], "spans": [[3, 4]]},
            {"g": [3], "s": ["G1510"], "ja": ["あった"], "spans": [[5, 8]]},
            {"g": [1], "s": ["G1722"], "ja": ["に"], "spans": [[2, 3]]}]}
        with tempfile.TemporaryDirectory() as d:
            sheet = Path(d) / "sheet.csv"
            sheet.write_text("ref,strongs,japanese_linked,verdict (ok / wrong / unsure),reviewer_name,date\n"
                             "Jhn.1.1,G0746,初め,ok,Test Reader,2026-11-20\n"
                             "Jhn.1.1,G1510,あった,wrong,Test Reader,2026-11-20\n"
                             "Jhn.1.1,G3588 G3056,言,ok,,\n", encoding="utf-8")
            verdicts = bw.read_verdicts(Path(d))
        links, un = bw.shown_links("Jhn.1.1", a, set(), verdicts)
        self.assertEqual(un, {4: "a", 3: "w", 1: "p"})           # the article leaves its shared link; wrong is unlinked
        by_word = {l["g"][0]: l for l in links}
        self.assertEqual((by_word[2]["st"], by_word[2]["by"]), ("ok", "Test Reader 2026-11-20"))
        self.assertEqual(by_word[5]["g"], [5])
        self.assertNotIn("st", by_word[5])                       # a verdict with no name on it does not count

    def test_word_study_rings_data(self):
        e = self.lex["G4637"]                                    # σκηνόω, the README's demo word
        w = load(f"ws/{e['w']}.json")["G4637"]
        self.assertEqual(len(w["o"]), 5)
        self.assertEqual(w["o"][0], [3, 1, 14, 7])               # John 1:14, word 7
        bsb = w["r"]["BSB"]
        labels = [bsb["l"][bsb["k"][x]] for x in bsb["x"]]
        self.assertEqual(labels.count("dwell"), 3)               # "dwell" is how the BSB mostly says it
        self.assertEqual(bsb["t"][bsb["x"][0]], "made His dwelling")
        self.assertEqual(w["same"][0], "dwell")
        self.assertNotIn("ULT", w["r"])                          # share-alike renderings stay in their own file
        sa = load(f"ws-sa/{e['w']}.json")
        self.assertEqual(sa["license"], "CC BY-SA 4.0")
        self.assertEqual(sorted(sa["words"]["G4637"]), ["ULT", "UST"])
        if not self.manifest["alignment"]["present"]:
            self.assertFalse((DATA / "ws-align").exists())
            return
        draft = load(f"ws-align/{e['w']}.json")
        self.assertEqual(draft["status"], "unverified")
        self.assertEqual(draft["words"]["G4637"]["t"][draft["words"]["G4637"]["x"][0]], "宿った")
        big = self.lex["G3588"]                                  # the article: a file of its own, every word unlinked
        self.assertEqual(big["w"], "G3588")
        art = load("ws-align/G3588.json")["words"]["G3588"]
        self.assertEqual(art["t"], [])
        self.assertTrue(set(art["x"]) <= {-1, -2})
        for path in (DATA / "ws").glob("*.json"):
            self.assertNotIn("宿った", path.read_text(encoding="utf-8"))

    def test_lexicon_and_commentary_data(self):
        m = self.manifest
        self.assertEqual(list(m["lexicons"]), ["as", "tb"])
        self.assertEqual(m["stats"]["lexicon"]["none"], 0)       # every word of the New Testament has an entry
        self.assertGreater(m["stats"]["lexicon"]["as"], 5000)
        entry = load("lx/G30.json")["G3056"]["as"]               # λόγος in Abbott-Smith
        self.assertIn('<b lang="grc">λόγος</b>', entry)
        self.assertIn("<b>a word</b>", entry)
        self.assertIn('<button class="lx-ref" data-ref="Jhn.1.1">', entry)
        self.assertNotIn("occurrencesNT", entry)
        self.assertNotIn("<script", entry)
        self.assertNotIn('data-ref="Gen.', json.dumps(load("lx/G00.json")))   # only books that are built are linked
        self.assertIn("as", load("lx/G24.json")["G2424G"])       # an extended number finds its base entry
        self.assertEqual(sorted(m["commentaries"]), ["adam-clarke", "jamieson-fausset-brown"])
        jfb = load("c/jamieson-fausset-brown/Jhn/3.json")
        verses = dict((n, " ".join(p)) for n, p in jfb["v"])
        self.assertIn("God so loved", verses[16])
        clarke = load("c/adam-clarke/Rom/8.json")
        self.assertIn(28, [n for n, _ in clarke["v"]])
        self.assertEqual(m["stats"]["commentary"], {"jamieson-fausset-brown": 259, "adam-clarke": 260})
        self.assertEqual(load("c/jamieson-fausset-brown/Mrk/15.json"), {"intro": [], "v": []})   # the one chapter the source lacks
        ids = [x["id"] for x in m["sources"]]
        for needed in ("abbott-smith", "tbesg", "jfb", "clarke"):
            self.assertIn(needed, ids)
        for x in m["sources"]:
            if x["id"] in ("abbott-smith", "jfb", "clarke"):
                self.assertIn("Public domain", x["license"])
                self.assertTrue(x["url"].startswith("https://"))

    def test_a_plain_build_holds_no_alignment(self):
        """Without --draft-alignment nothing of the draft is written, so the folder can be served anywhere."""
        if self.manifest["alignment"]["present"]:
            self.skipTest("this build was made with --draft-alignment")
        for name in ("align", "ws-align", "lex.align.json"):
            self.assertFalse((DATA / name).exists(), name)
        self.assertEqual(self.manifest["rings"]["draft"], "")
        self.assertNotIn("kougo-align", [x["id"] for x in self.manifest["sources"]])

    def test_only_spellings_of_one_form_are_paired(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_workspace as bw
        self.assertTrue(bw.close(bw.norm("πᾶσι"), bw.norm("πᾶσιν")))      # movable nu
        self.assertTrue(bw.close(bw.norm("ἀλλʼ"), bw.norm("ἀλλά")))       # elision
        self.assertFalse(bw.close(bw.norm("εἶπον"), bw.norm("εἶπε")))     # another form: left unmatched
        self.assertFalse(bw.close(bw.norm("ἑαυτῶν"), bw.norm("αὐτῶν")))

    def test_review_page_results_come_back_as_sheet_rows(self):
        import subprocess
        import sys
        import tempfile
        sheet = ROOT / "data" / "kougo-align" / "review" / "alignment-review-sample-50.csv"
        if not sheet.exists():
            self.skipTest("no review sheet on this checkout")
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_workspace as bw
        import import_review_results as imp
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.txt").write_text("hello\nOWS-REVIEW|1|Test Reader|greek|2026-11-20\n1|ok||\n2|wrong|兄弟|a note\n", encoding="utf-8")
            (Path(d) / "b.txt").write_text("OWS-REVIEW|1|Lay Reader|gloss|2026-11-21\n1|wrong||\n", encoding="utf-8")
            old = imp.REVIEW
            imp.REVIEW = Path(d)
            try:
                sys.argv = ["x", str(Path(d) / "a.txt"), str(Path(d) / "b.txt")]
                imp.main()
            finally:
                imp.REVIEW = old
            verdicts = bw.read_verdicts(Path(d))
        self.assertEqual(sorted(v for v, _ in verdicts.values()), ["ok", "wrong"])   # the gloss-mode answer does not count
        self.assertTrue(all(by == "Test Reader 2026-11-20" for _, by in verdicts.values()))
        template = (ROOT / "frontends" / "kougo-volunteer" / "template.html").read_text(encoding="utf-8")
        self.assertIn("機械（AI）が作った下書き", template)
        self.assertIn("/*DATA*/null", template)                 # the sample is not in the committed file

    def test_no_restricted_text_is_listed(self):
        blob = json.dumps(self.manifest["sources"], ensure_ascii=False)
        for bad in ("NET", "新改訳", "Rahlfs", "ESV"):
            self.assertNotIn(bad, blob)
        for src in self.manifest["sources"]:
            self.assertTrue(src["license"], src["id"])
        for text in self.manifest["texts"].values():
            self.assertIn(text["source"], [s["id"] for s in self.manifest["sources"]])


@unittest.skipUnless(sync_playwright and (DATA / "manifest.json").exists(), "needs Playwright and built data")
class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass

        class Server(http.server.ThreadingHTTPServer):
            # The default listen backlog is 5; a Japanese search fetches about 30 data files at once, and on a busy
            # machine the extra connections were reset (ERR_CONNECTION_RESET), failing the test, not the page.
            request_queue_size = 128

        handler = functools.partial(Quiet, directory=str(SITE))
        cls.httpd = Server(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}/index.html"
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch(args=["--mute-audio"])
        except Exception:  # no Chromium for this Playwright version: use any cached headless shell
            cache = Path.home() / "Library" / "Caches" / "ms-playwright"
            shells = sorted(cache.glob("chromium_headless_shell-*/*/chrome-headless-shell"))
            if not shells:
                cls.pw.stop()
                cls.httpd.shutdown()
                raise unittest.SkipTest("no Chromium found; run: playwright install chromium")
            cls.browser = cls.pw.chromium.launch(executable_path=str(shells[-1]), args=["--mute-audio"])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.httpd.shutdown()

    def open(self, width=1440, wait=".il .iw", layout="nichiei", lang="ja", at=AT_JOHN_1, **ctx):
        """lang: the language an earlier visit chose (most tests here are about the Japanese page); None is a first visit. at: the script that sets the reader's own place; None is a first visit."""
        ctx.setdefault("reduced_motion", "reduce")  # measure sizes at rest: a tile that rises in (design/motion.css) is mid-move for 150 ms
        page = self.browser.new_page(viewport={"width": width, "height": 900 if width > 900 else 740}, **ctx)
        page.add_init_script(SILENT)  # no sound from tests: see SILENT
        if lang:
            page.add_init_script("try { if (localStorage.getItem('ows-lang') === null) localStorage.setItem('ows-lang', '%s'); } catch (e) {}" % lang)
        if layout == "nichiei":
            page.add_init_script(CLASSIC)
        if at:
            page.add_init_script(at)
        self.errors = []
        self.requests = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        page.on("request", lambda r: self.requests.append(r.url))
        page.goto(self.url)
        page.wait_for_selector(wait, state="attached")
        return page

    @needs_draft
    def test_the_japanese_and_english_layout_brings_the_japanese_links_on_an_english_page(self):
        """A reader who picks "Japanese and English" gets the Japanese under the Greek and its ring with no special address; the
        other layouts keep the English links."""
        under = "() => [...document.querySelectorAll('.iw .j[lang]')].map(n => n.lang)"
        for width in (1440, 375):
            page = self.open(width, wait='.vs[data-text="bsb"]', layout=None, lang="en")
            page.goto(self.url + "?lang=en&ref=Jhn.3.16")
            page.wait_for_function("window.WS && WS.state.align === 'bsb'")
            page.select_option("#layoutPick", "nichiei")
            page.wait_for_function("WS.state.align === true && WS.LT() === 'kougo'")
            page.evaluate("() => { WS.dock.getPanel('greek').api.setActive(); }")
            page.wait_for_function("(%s)().includes('ja')" % under)
            self.assertNotIn("en", page.evaluate(under))
            page.evaluate("() => { WS.command('G26'); WS.dock.getPanel('word').api.setActive(); }")
            page.wait_for_selector('svg.rings[data-ring="ja"] path.slice', state="attached")
            self.assertIn("\u611b", page.text_content(".ws .rend"))
            self.assertNotIn("links=1", page.evaluate("WS.verseUrl(16)"))    # the layout's own doing does not go into a copied address
            page.reload()                                                     # a returning reader starts in the layout they left
            page.wait_for_function("window.WS && WS.state.align === true && WS.LT() === 'kougo'")
            page.select_option("#layoutPick", "start")
            page.wait_for_function("WS.state.align === 'bsb' && WS.LT() === 'bsb'")
            page.evaluate("WS.setAlign(false)")                              # links the reader switched off stay off
            page.select_option("#layoutPick", "nichiei")
            page.wait_for_timeout(300)
            self.assertFalse(page.evaluate("WS.state.align"))
            page.evaluate("() => { WS.command('G26'); WS.dock.getPanel('word').api.setActive(); }")
            page.wait_for_selector('.ringcol.off[data-ring="ja"] [data-flag-on]', state="attached")   # and the ring's own place offers them
            page.evaluate("WS.setAlign(true)")
            page.wait_for_selector('svg.rings[data-ring="ja"] path.slice', state="attached")
            self.assertEqual(self.errors, [], width)
            page.close()

    @needs_draft
    def test_the_japanese_and_english_layout_in_the_old_testament_and_in_another_language(self):
        page = self.open(1440, wait='.vs[data-text="bsb"]', layout=None, lang="en")
        page.goto(self.url + "?lang=en&ref=Gen.1.1")
        page.wait_for_function("window.WS && WS.state.align === 'bsb'")
        page.select_option("#layoutPick", "nichiei")
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate("WS.LT()"), "bsb")                    # no Japanese links there: the English ones stay
        page.evaluate("WS.go('Jhn', 3, 16)")
        page.wait_for_function("WS.LT() === 'kougo'")
        pick_lang(page, "es")
        page.wait_for_function("WS.state.lang === 'es'")
        self.assertFalse(page.evaluate("WS.state.align"))                    # a Spanish page starts with its links off, as before
        self.assertEqual(self.errors, [])
        page.close()

    @needs_draft
    def test_the_kougo_draft_address_still_brings_the_japanese(self):
        page = self.open(1440, wait='.vs[data-text="bsb"]', layout=None, lang="en")
        page.goto("about:blank")
        page.goto(self.url + "?lang=en&ref=Jhn.3.16&links=1&word=G2316#kougo-draft")
        page.wait_for_function("window.WS && WS.LT() === 'kougo'")
        page.wait_for_selector('svg.rings[data-ring="ja"] path.slice', state="attached")
        self.assertEqual(self.errors, [])
        page.close()

    def lemma(self, page, want):
        """Wait for Word Study to show this lemma (its data loads on demand)."""
        page.wait_for_function("w => { const h = document.querySelector('.ws h2'); return h && h.textContent.normalize('NFC') === w; }",
                               arg=nfc(want))

    def test_phone_width_is_tabs_in_one_tile(self):
        """Under 768px every panel is a tab of one tile (2026-12-16); from 768 to 900px the texts and the study tile stack."""
        page = self.open(800, wait=".vs")
        self.assertEqual(page.evaluate("document.querySelectorAll('.dv-groupview').length"), 2)
        page.close()
        for width in (320, 414):
            page = self.open(width, wait=".vs")
            box = page.evaluate("""() => ({
                wide: document.documentElement.scrollWidth, dock: document.getElementById('dock').getBoundingClientRect().width,
                rail: document.getElementById('rail').hidden, top: document.querySelector('.top').getBoundingClientRect().height,
                cmd: document.getElementById('cmdBox').getBoundingClientRect().width,
                tiles: [...document.querySelectorAll('.dv-groupview')].map(g => Math.round(g.getBoundingClientRect().width))})""")
            self.assertEqual(box["wide"], width)        # no sideways scroll
            self.assertEqual(box["dock"], width)        # the workspace has the whole width
            self.assertTrue(box["rail"])                # the rail is a closed drawer
            self.assertLess(box["top"], 160)
            self.assertGreater(box["cmd"], 140)          # the box shares the second row with the chapter arrows since 2026-11-29
            self.assertEqual(box["tiles"], [width])
            page.click("#railToggle")
            rail_open(page, "greek")     # opens the panel and closes the drawer
            page.wait_for_selector(".il .iw")
            self.assertTrue(page.evaluate("document.getElementById('rail').hidden"))
            self.assertEqual(self.errors, [])
            page.close()

    def test_opens_with_a_word_chosen_and_a_phone_word_card_is_a_sheet(self):
        """The workspace opens at John 3:16 on a first visit, with a word already chosen (God), so Word Study, behind the Passage guide, is never an empty tile. On a
        phone a tapped Greek word keeps the text in front and its card is a sheet across the bottom; the card's
        Word Study button brings that tab forward."""
        page = self.open(1440, wait=".vs", layout=None, at=None)
        page.wait_for_function("WS.state.strong === 'G2316'")
        self.assertTrue(page.evaluate("WS.dock.getPanel('pguide').api.isVisible"))
        page.evaluate("WS.dock.getPanel('word').api.setActive()")
        page.wait_for_function("/θεός/.test((document.querySelector('.ws') || {}).textContent || '')")
        self.assertEqual(page.locator(".ws [data-open-alt=greek]").count(), 0)
        self.assertEqual(self.errors, [])
        page.close()
        page = self.open(375, wait=".vs", layout=None, at=None)
        page.wait_for_function("WS.state.strong === 'G2316'")
        self.assertEqual(page.evaluate("document.querySelectorAll('.dv-groupview').length"), 1)
        self.assertFalse(page.is_visible(".il .iw"))          # the Japanese text is in front, the Greek is a tab behind it
        page.click('.dv-tab[data-tab-panel-id="greek"]')
        page.wait_for_selector(".il .iw", state="visible")
        page.locator(".il .iw[data-s]").nth(9).click()
        page.wait_for_selector(".wmenu.wm-sheet")
        box = page.evaluate("(r => [r.left, r.right, Math.round(r.bottom), r.height])(document.querySelector('.wmenu').getBoundingClientRect())")
        self.assertEqual(box[:3], [0, 375, page.viewport_size["height"]])
        self.assertLessEqual(box[3], page.viewport_size["height"] / 2)
        self.assertTrue(page.is_visible(".il .iw"))           # the text stays in front
        page.click(".wmenu [data-m=study]")
        page.wait_for_selector(".ws", state="visible")
        self.assertEqual(self.errors, [])
        page.close()

    @needs_draft
    def test_two_people_go_from_a_japanese_word_to_the_greek_and_back(self):
        """The path of two people reading one passage, from a first visit, in Japanese and English, at desktop, tablet and
        phone width: open the passage, switch the word links on (in English they are on), tap a word of the Bible in that
        language, see its Greek word, come back."""
        for width in (1440, 820, 390):
            for code in ("ja", "en"):
                with self.subTest(width=width, lang=code):
                    page = self.open(width, wait=".vs", layout=None)
                    if code != "ja":
                        pick_lang(page, code)
                    page.fill("#cmdBox", "ヨハネ 3:16" if code == "ja" else "John 3:16")
                    page.press("#cmdBox", "Enter")
                    page.wait_for_function("document.querySelector('#chLabel').textContent.includes('3:16')")
                    if code == "ja":
                        if page.is_hidden("#alignFlag"):
                            page.click("#railToggle")
                        page.check("#alignFlag")
                    else:
                        self.assertTrue(page.is_checked("#alignFlag"))
                    # the text that has links comes to the front, and where the menu lies over the text it gives way to it
                    tid, says = ("kougo", "愛して下さった") if code == "ja" else ("bsb", "loved")
                    word = '[data-text="%s"][data-verse="16"] .jl[data-s="G0025"] >> nth=0' % tid
                    page.wait_for_selector(word, state="visible")
                    self.assertEqual(page.is_visible("#rail"), width == 1440)
                    page.locator(word).scroll_into_view_if_needed()
                    top = page.evaluate("s => document.querySelector(s).closest('.pane').scrollTop", word.split(" >>")[0])
                    page.click(word)
                    greek = nfc("ἠγάπησεν")
                    if width == 390:
                        page.wait_for_selector(".wmenu.wm-sheet")
                        self.assertIn(greek, nfc(page.inner_text(".wmenu")))
                        self.assertIn(says, page.inner_text(".wmenu"))
                        self.assertTrue(page.is_visible(word))                 # the Japanese stays in view above the sheet
                        page.click(".wmenu [data-m=x]")                        # back: the same place in the text
                        self.assertEqual(page.locator(".wmenu").count(), 0)
                        self.assertEqual(page.evaluate("s => document.querySelector(s).closest('.pane').scrollTop", word.split(" >>")[0]), top)
                        page.click(word)
                        page.click(".wmenu [data-m=study]")                    # further in, and back by the tab
                        self.lemma(page, "ἀγαπάω")
                        page.click('.dv-tab[data-tab-panel-id="%s"]' % tid)
                        page.wait_for_selector(word, state="visible")
                    elif width == 820:
                        self.lemma(page, "ἀγαπάω")                             # Word Study is under the text and shows the word
                        self.assertTrue(page.is_visible(word))
                        self.assertEqual(page.evaluate("s => document.querySelector(s).closest('.pane').scrollTop", word.split(" >>")[0]), top)
                    else:
                        page.wait_for_selector('.iw.hit[data-g="16:3"]', state="visible")
                        self.assertIn(greek, nfc(page.inner_text('.iw.hit[data-g="16:3"]')))
                        # a Japanese word opens no card, the Greek and Word Study are beside it already; every other language's does
                        if code == "ja":
                            self.assertEqual(page.locator(".wmenu").count(), 0)
                        else:
                            page.wait_for_selector(".wmenu")
                        self.lemma(page, "ἀγαπάω")
                        page.click('.iw[data-g="16:7"]')                       # and back from the Greek: κόσμον marks 世
                        page.wait_for_selector('[data-text="%s"][data-verse="16"] .jl.hit[data-s="G2889"]' % tid)
                    self.assertEqual(self.errors, [])
                    page.close()

    @needs_draft
    def test_picking_a_word_near_the_edge_does_not_move_the_text(self):
        """A verse cut by the bottom of its tile stays where it is when one of its words is picked. The mark of the English
        word arrives a moment later and used to pull the verse to the middle (Philippians 2:5, seen on staging)."""
        page = self.open(1440, wait=".vs", layout=None)
        page.evaluate("WS.go('Php', 2, 5)")
        page.check("#alignFlag")
        word = '.t-ja[data-verse="5"] .jl[data-s="G5547"]'
        page.wait_for_selector(word, state="visible")
        page.wait_for_timeout(500)
        # put the last line of the verse just under the edge of the tile, the picked word still in view
        at = """s => { const w = document.querySelector(s), p = w.closest('.pane'), v = w.closest('[data-verse]');
                       p.scrollTop += v.getBoundingClientRect().bottom - p.getBoundingClientRect().bottom - 12; return p.scrollTop; }"""
        page.evaluate("s => { document.querySelector(s).closest('.pane').style.maxHeight = '300px'; }", word)
        top = page.evaluate(at, word)
        page.click(word)
        page.wait_for_selector(word + ".hit")
        page.evaluate("WS.emit('en')")                             # the test build has no Word Study data to send it
        self.assertEqual(page.evaluate("s => document.querySelector(s).closest('.pane').scrollTop", word), top)
        self.assertEqual(self.errors, [])
        page.close()

    @needs_draft
    def test_a_link_with_several_greek_words_opens_on_the_one_that_carries_the_meaning(self):
        """滅びないで is μὴ ἀπόληται in John 3:16: it opens on ἀπόλλυμι, not on μή, and the card names both words."""
        page = self.open(390, wait=".vs", layout=None)
        page.evaluate("WS.go('Jhn', 3, 16)")
        page.click("#railToggle")
        page.check("#alignFlag")
        page.click('.t-ja[data-verse="16"] .jl[data-g="16:21 16:22"] >> nth=0')
        page.wait_for_selector(".wmenu.wm-sheet")
        self.assertEqual(page.evaluate("WS.state.strong"), "G0622")
        self.assertIn(nfc("μὴ ἀπόληται"), nfc(page.inner_text(".wmenu .wm-h")))
        self.assertEqual(self.errors, [])
        page.close()

    @needs_draft
    def test_the_links_switch_moves_nothing_where_there_are_no_links(self):
        """The links are New Testament only: in the Old Testament the switch leaves the reader's text in front."""
        page = self.open(1440, wait=".vs", layout=None)
        page.evaluate("WS.go('Psa', 23, 1)")
        page.wait_for_function("document.querySelector('#chLabel').textContent.includes('23')")
        before = page.eval_on_selector_all(".dv-tab", "ns => ns.map(n => n.dataset.tabPanelId)")
        page.check("#alignFlag")
        self.assertEqual(page.eval_on_selector_all(".dv-tab", "ns => ns.map(n => n.dataset.tabPanelId)"), before)
        self.assertEqual(self.errors, [])
        page.close()

    def test_larger_text_grows_the_reading_text_and_is_remembered(self):
        """The same switch as the other pages (class owsbig, key ows-text): text in the panes grows by a quarter,
        nothing scrolls sideways at desktop or phone width, and the choice is there after a reload."""
        for width in (1440, 375):
            page = self.open(width, wait=".vs")
            line = ("() => { const w = document.createTreeWalker(document.querySelector('.pane .vs'), NodeFilter.SHOW_TEXT); let n;"
                    " while ((n = w.nextNode())) if (n.textContent.trim().length > 3) break;"
                    " const r = document.createRange(); r.setStart(n, 0); r.setEnd(n, 1); return r.getBoundingClientRect().height; }")
            before = page.evaluate(line)
            self.assertEqual(page.get_attribute("#bigText", "aria-pressed"), "false")
            if width < 900:
                self.assertTrue(page.is_visible("#bigText"))
            page.click("#bigText")
            self.assertEqual(page.get_attribute("#bigText", "aria-pressed"), "true")
            after = page.evaluate(line)
            self.assertAlmostEqual(after / before, 1.25, delta=0.08)
            self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            self.assertEqual(page.evaluate("localStorage.getItem('ows-text')"), "large")
            page.reload()
            page.wait_for_selector(".vs")
            self.assertEqual(page.get_attribute("#bigText", "aria-pressed"), "true")
            self.assertAlmostEqual(page.evaluate(line) / before, 1.25, delta=0.08)
            page.click("#bigText")
            self.assertEqual(page.evaluate("localStorage.getItem('ows-text')"), "normal")
            self.assertAlmostEqual(page.evaluate(line), before, delta=0.5)
            self.assertEqual(self.errors, [])
            page.close()

    def test_freedom_bible_opens_first(self):
        """A first visit opens the Freedom Bible as the Japanese text, with the Kougo-yaku one tab behind it
        (Kentaro, 2026-11-25); a layout already saved in the browser is kept."""
        page = self.open()
        page.wait_for_selector('.dv-tab[data-tab-panel-id="jpnm"]')
        self.assertEqual(page.locator('.dv-tab[data-tab-panel-id="kougo"]').count(), 1)
        active = """id => document.querySelector('.dv-tab[data-tab-panel-id="' + id + '"]').classList.contains('dv-active-tab')"""
        self.assertTrue(page.evaluate(active, "jpnm"))
        self.assertFalse(page.evaluate(active, "kougo"))
        page.click('.dv-tab[data-tab-panel-id="kougo"]')
        page.wait_for_timeout(1000)  # the layout is saved a moment after a change
        page.reload()
        page.wait_for_selector(".il .iw", state="attached")
        self.assertTrue(page.evaluate(active, "kougo"))
        page.close()

    def kougo_front(self, page):
        page.click('.dv-tab[data-tab-panel-id="kougo"]')

    def test_a_first_visit_is_in_english(self):
        """English unless the address or an earlier choice says otherwise, also in a browser set to Japanese (Kentaro,
        2026-12-25), and with no Japanese on the page: the English Bible beside the Greek, not a Japanese and English pair."""
        for width in (1440, 375):
            page = self.open(width, wait=".vs", layout=None, lang=None, locale="ja-JP")
            self.assertEqual(page.evaluate("document.documentElement.lang"), "en")
            self.assertEqual(page.eval_on_selector_all(".dv-tab", "ns => ns.map(n => n.dataset.tabPanelId)")[0], "bsb")
            kana = page.evaluate("""() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), out = [];
                while (w.nextNode()) { const e = w.currentNode.parentElement;
                  if (/[\\u3040-\\u30ff\\u4e00-\\u9fff]/.test(w.currentNode.data) && e.checkVisibility() && !e.closest('option, #langMenu')) out.push(w.currentNode.data); }
                return out; }""")
            self.assertEqual(kana, [])
            self.assertEqual(self.errors, [])
            page.close()

    def test_an_address_opens_the_card_of_one_word(self):
        """links=1 shows the word links and word= opens the card of that word in the verse, in every language with links,
        on a phone as on a desktop. A word the verse does not have opens Word Study instead."""
        seen = {"en": "world", "fr": "monde", "es": "mundo", "zh": "\u4e16\u4eba"}
        for width in (1280, 375):
            for lang, word in seen.items():
                with self.subTest(width=width, lang=lang):
                    page = self.open(width, wait=".vs", layout=None, lang=None)
                    page.goto(self.url + "?lang=%s&ref=Jhn.3.16&links=1&word=G2889" % lang)
                    page.wait_for_selector(".wmenu")
                    self.assertIn(nfc("\u03ba\u03cc\u03c3\u03bc\u03bf\u03bd"), nfc(page.inner_text(".wmenu")))
                    self.assertIn(word, page.inner_text(".wmenu"))
                    self.assertTrue(page.is_visible(".jl.hit"))
                    self.assertEqual(self.errors, [])
                    page.close()
        page = self.open(1280, wait=".vs", layout=None, lang=None)
        page.goto(self.url + "?lang=en&ref=Gen.1.1&links=1&word=H430")
        page.wait_for_selector(".wmenu")
        self.assertIn("God", page.inner_text(".wmenu"))
        page.goto(self.url + "?lang=en&ref=Jhn.3.16&links=1&word=G26")      # the noun is not in John 3:16
        self.lemma(page, "\u1f00\u03b3\u03ac\u03c0\u03b7")
        self.assertEqual(page.locator(".wmenu").count(), 0)
        page.goto(self.url + "?lang=fr&ref=Jhn.3.16")                       # without links=1 nothing is switched on in French
        page.wait_for_selector(".vs")
        self.assertEqual(page.locator(".jl").count(), 0)

    def test_the_japanese_page(self):
        """The page in Japanese: labels, book names, grammar terms. Short book names as Japanese Bibles print
        them reach the right place, furigana can be turned off, and a Japanese word (or its reading) searches the text."""
        page = self.open()
        self.kougo_front(page)
        self.assertEqual(page.evaluate("document.documentElement.lang"), "ja")
        self.assertEqual(page.get_attribute('#langSeg [data-lang="ja"]', "aria-pressed"), "true")
        self.assertEqual(page.inner_text("#chLabel"), "ヨハネによる福音書 1:1")
        self.assertEqual(page.get_attribute("#cmdBox", "aria-label"), "聖書箇所へ移動、ストロング番号、または語を検索")
        for typed, want in (("ロマ8章28節", ["Rom", 8, 28]), ("Ⅰコリ 13:4", ["1Co", 13, 4]), ("マタ5:3", ["Mat", 5, 3]),
                            ("コリント後書 5:17", ["2Co", 5, 17]), ("ヨハ 3:16", ["Jhn", 3, 16])):
            page.fill("#cmdBox", typed)
            page.press("#cmdBox", "Enter")
            page.wait_for_function("w => { const s = WS.state; return s.book === w[0] && s.ch === w[1] && s.v === w[2]; }", arg=want)
        page.wait_for_selector('.t-ja[data-verse="16"] rt', state="attached")  # the readings are in the page, hidden at first
        # grammar terms in Japanese
        page.click('.iw[data-g="3:16"]')
        page.wait_for_function("WS.state.word === '3:16' || /3:16/.test(WS.state.word || '')")
        page.wait_for_function("/動詞|名詞|接続詞|副詞|冠詞|代名詞|前置詞|小辞|形容詞/.test((document.querySelector('.ws') || {}).innerText || '')")
        self.assertRegex(page.inner_text(".ws"), "動詞|名詞|接続詞|副詞|冠詞|代名詞|前置詞|小辞|形容詞")
        # furigana starts off (2026-12-07: the 口語訳 readings are not yet checked against the printed edition), then on and off
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.t-ja rt')).display"), "none")
        self.assertEqual(page.get_attribute("#rail [data-ruby]", "aria-pressed"), "false")
        page.click("#rail [data-ruby]")
        self.assertTrue(page.evaluate("getComputedStyle(document.querySelector('.t-ja rt')).display !== 'none'"))
        self.assertEqual(page.get_attribute("#rail [data-ruby]", "aria-pressed"), "true")
        page.click("#rail [data-ruby]")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.t-ja rt')).display"), "none")
        # a Japanese word is looked for in the 口語訳 of the book in view, as written or as read
        page.fill("#cmdBox", "栄光")
        page.press("#cmdBox", "Enter")
        page.wait_for_selector(".srch .sres mark")
        refs = page.locator(".srch .sres .ref").all_inner_texts()
        self.assertIn("ヨハネ 1:14", refs)
        written = len(refs)
        page.fill(".srch input", "えいこう")
        page.press(".srch input", "Enter")
        page.wait_for_function("n => document.querySelectorAll('.srch .sres').length >= n && !document.querySelector('.srch .count').textContent.includes('検索中')", arg=written)
        self.assertIn("ヨハネ 1:14", page.locator(".srch .sres .ref").all_inner_texts())
        self.assertEqual(page.locator(".srch .sres mark").first.inner_text(), "栄光")   # found by its reading, marked in the text
        page.fill(".srch input", "めぐみとまこと")                                       # the 口語訳 writes this one in kana
        page.press(".srch input", "Enter")
        page.wait_for_selector('.srch .sres mark:text-is("めぐみとまこと")')
        page.fill(".srch input", "えいこう")
        page.press(".srch input", "Enter")
        page.select_option('.srch select[data-k="scope"]', "nt")
        page.wait_for_function("document.querySelectorAll('.srch .sres').length > 50 && !document.querySelector('.srch .count').textContent.includes('検索中')")
        page.click('.srch .sres >> nth=0')
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_reference_library_comes_with_the_first_reference(self):
        """bible-passage-reference-parser is fetched when a reference is typed, not with the page, and only the languages it
        needs. A range opens at its first verse; a chapter that is not there is said."""
        page = self.open()
        got = "() => performance.getEntriesByType('resource').map(e => e.name).filter(n => n.includes('bcv-parser')).map(n => n.split('bcv-parser/')[1])"
        self.assertEqual(page.evaluate(got), [])
        page.fill("#cmdBox", "John 3:16-18")
        page.press("#cmdBox", "Enter")
        page.wait_for_function("WS.state.book === 'Jhn' && WS.state.ch === 3 && WS.state.v === 16")
        self.assertEqual(sorted(page.evaluate(got)), ["bcv_parser.js", "lang/en.js"])
        page.fill("#cmdBox", "John 99")
        page.press("#cmdBox", "Enter")
        page.wait_for_function("document.querySelector('#status').textContent.includes('John 99')")
        self.assertEqual(page.evaluate("[WS.state.book, WS.state.ch]"), ["Jhn", 3])

    def test_a_new_reader_starts_with_three_tiles(self):
        """Start here: one Japanese text, the Greek, and the study tile: Passage guide in front, Word Study behind it. The older layouts are one choice away and are kept."""
        page = self.open(layout=None)
        ja = page.evaluate("WS.manifest.texts.jpnm ? 'jpnm' : WS.ja()")
        self.assertEqual(page.input_value("#layoutPick"), "start")
        self.assertEqual(page.eval_on_selector_all(".dv-tab", "ns => ns.map(n => n.dataset.tabPanelId)"), [ja, "greek", "pguide", "word"])
        self.assertEqual(page.evaluate("WS.dock.groups.length"), 3)
        self.assertEqual(page.eval_on_selector_all("#layoutPick option", "ns => ns.map(n => n.value)"), ["start", "nichiei", "passage", "word", "guided"])
        # 7 controls in view (it was 9): the language switch is now one globe button, not three buttons in a row, and
        # its six choices (Japanese, English, both, Spanish, Chinese, French) stay in a closed menu until it is pressed
        self.assertEqual(page.locator(".top button:visible, .top select:visible, .top input:visible").count(), 7)
        self.assertEqual(page.locator("#langMenu button").count(), 6)
        self.assertFalse(page.is_visible("#langMenu"))
        self.assertEqual(page.locator(".tab .tabset:visible").count(), 0)   # no link set letter until a tile leaves set A
        page.select_option("#layoutPick", "nichiei")                       # the layout a returning reader may have
        page.wait_for_selector('.dv-tab[data-tab-panel-id="bsb"]')
        page.reload()
        page.wait_for_selector('.dv-tab[data-tab-panel-id="bsb"]')
        self.assertEqual(page.input_value("#layoutPick"), "nichiei")
        page.evaluate("localStorage.setItem('ws.layoutName', '\"gone\"')")  # a layout name this build does not know
        page.reload()
        page.wait_for_selector(".il .iw")
        self.assertEqual(page.input_value("#layoutPick"), "start")
        self.assertEqual(self.errors, [])
        page.close()
        page = self.open(375, wait=".vs", layout=None)                     # phone: the same three, in two tiles
        self.assertEqual(sorted(page.eval_on_selector_all(".dv-tab", "ns => ns.map(n => n.dataset.tabPanelId)")), sorted([ja, "greek", "pguide", "word"]))
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 375)
        self.assertLess(page.evaluate("document.querySelector('.top').getBoundingClientRect().height"), 160)
        self.assertEqual(self.errors, [])

    def test_the_browsers_back_button_returns_to_the_passage(self):
        """Each chapter opened is one step of the browser's own history: Back (or a swipe on a phone) returns to it."""
        page = self.open(layout=None)
        at = "([b, c, v]) => { const s = WS.state; return s.book === b && s.ch === c && s.v === v; }"
        page.evaluate("WS.go('Jhn', 3, 1)")
        page.evaluate("WS.selectVerse(16)")                                     # a verse picked is no step of its own, but it is remembered
        page.evaluate("WS.go('Rom', 5, 8)")
        page.click("#nextCh")
        page.wait_for_function(at, arg=["Rom", 6, 1])
        page.go_back()
        page.wait_for_function(at, arg=["Rom", 5, 8])
        page.go_back()
        page.wait_for_function(at, arg=["Jhn", 3, 16])
        page.wait_for_selector('.vs.cur[data-verse="16"]')
        self.assertIn("ヨハネ", page.title())                                      # the browser's list of pages names the passage
        page.go_forward()
        page.wait_for_function(at, arg=["Rom", 5, 8])
        page.go_back()
        page.wait_for_function(at, arg=["Jhn", 3, 16])
        page.evaluate("WS.go('Mrk', 1, 1)")                                     # a new passage after going back starts a new way on
        page.go_back()
        page.wait_for_function(at, arg=["Jhn", 3, 16])
        self.assertEqual(self.errors, [])

    def test_back_from_a_linked_passage_and_the_way_out(self):
        page = self.open(layout=None)
        first = page.evaluate("history.length")
        page.goto(self.url + "?ref=Jhn.3.16&lang=en")
        page.wait_for_selector('.vs.cur[data-verse="16"]')
        self.assertEqual(page.evaluate("history.length"), first + 1)            # opening the page adds no step of its own
        page.evaluate("WS.go('Rom', 8, 28)")
        self.assertNotIn("ref=", page.url)
        page.go_back()
        page.wait_for_function("WS.state.book === 'Jhn' && WS.state.ch === 3 && WS.state.v === 16")
        self.assertIn("ref=Jhn.3.16", page.url)
        page.go_back()                                                          # one more leaves the page, as everywhere on the web
        page.wait_for_function("!location.search")
        self.assertEqual(self.errors, [])

    def test_version_picker_swaps_the_text_of_a_tile(self):
        """One picker a text tile, grouped by language, instead of one tab a translation."""
        page = self.open(wait=".vs", layout=None)
        first = page.input_value(".pane [data-version]")
        self.assertEqual(page.eval_on_selector_all(".pane [data-version] optgroup", "ns => ns.map(n => n.label)")[:2], ["日本語", "英語"])
        self.assertEqual(page.get_attribute(".pane [data-version]", "aria-label"), "聖書の訳")
        self.assertGreaterEqual(page.evaluate("document.querySelector('.pane [data-version]').getBoundingClientRect().height"), 44)
        page.select_option(".pane [data-version]", "bsb")
        page.wait_for_selector('.vs[data-text="bsb"]')
        self.assertEqual(page.locator('.dv-tab[data-tab-panel-id="%s"]' % first).count(), 0)   # the tile's text changed; no tab was added
        self.assertEqual(page.locator(".dv-tab").count(), 4)
        self.assertEqual(page.eval_on_selector_all(".dv-tab", "ns => ns[0].dataset.tabPanelId"), "bsb")
        self.assertEqual(page.input_value(".pane [data-version]"), "bsb")
        self.assertTrue(page.evaluate("document.activeElement.matches('[data-version]')"))     # the keyboard stays on the picker
        rail_open(page, "kjv")                                             # a second text, from the rail
        page.wait_for_selector('.vs[data-text="kjv"]')
        mine = '.pane:has(.vs[data-text="kjv"]) [data-version]'
        page.select_option(mine, "bsb")                                    # already open: brought to the front, picker goes back
        self.assertIn("BSB", page.inner_text("#status"))
        self.assertEqual(page.locator(".dv-tab").count(), 5)
        self.assertTrue(page.is_visible('.vs[data-text="bsb"]'))
        page.click('.dv-tab[data-tab-panel-id="kjv"]')
        self.assertEqual(page.input_value(mine), "kjv")
        self.assertEqual(self.errors, [])

    def test_copy_verses_with_the_reference(self):
        """A run of verses, exactly as the text has them, with the reference, the Bible's name and the credit its licence asks for."""
        page = self.open(layout=None)
        page.evaluate("WS.go('Jhn', 3, 16)")
        rail_open(page, "copyverses")
        page.wait_for_selector("#cvOut")
        self.assertEqual((page.input_value("#cvFrom"), page.input_value("#cvTo")), ("16", "16"))   # the verse in view
        page.select_option("#cvText", "kougo")
        page.wait_for_function("document.querySelector('#cvOut').value.includes('口語訳')")
        out = page.input_value("#cvOut")
        verse = "".join(base for base, _ in load("t/kougo/Jhn/3.json")["v"]["16"])
        lines = out.split("\n")                                                                  # the order the Reader's copy has
        self.assertEqual(lines[:2], ["ヨハネによる福音書 3:16、口語訳（1954）", "16 " + verse])      # no furigana, no other change
        self.assertTrue(lines[2].endswith("?ref=Jhn.3.16&lang=ja"), lines[2])
        page.select_option("#cvText", "bsb")
        page.select_option("#cvTo", "18")
        page.uncheck("#cvNums")
        page.wait_for_function("document.querySelector('#cvOut').value.includes('3:16-18')")
        bsb = load("t/bsb/Jhn/3.json")["v"]
        self.assertEqual(page.input_value("#cvOut").split("\n")[1], " ".join(bsb[str(v)].strip() for v in (16, 17, 18)))
        page.select_option("#cvText", "ccb")                                                      # CC BY-SA: credit and licence go with it
        page.wait_for_function("document.querySelector('#cvOut').value.includes('Biblica')")
        self.assertIn("creativecommons.org/licenses/by-sa/4.0", page.input_value("#cvOut"))
        page.evaluate("Object.defineProperty(navigator, 'clipboard', { value: { writeText: t => { window.__copied = t; return Promise.resolve(); } } })")
        page.focus("#cvGo")
        page.keyboard.press("Enter")
        page.wait_for_function("document.querySelector('#cvSay').textContent !== ''")
        self.assertEqual(page.evaluate("window.__copied"), page.input_value("#cvOut"))
        page.evaluate("WS.selectVerse(20)")                                                       # a verse picked in a text becomes the range
        page.wait_for_function("document.querySelector('#cvFrom').value === '20' && document.querySelector('#cvTo').value === '20'")
        self.assertEqual(self.errors, [])

    def test_copy_verses_says_what_a_text_joins_or_lacks(self):
        page = self.open(layout=None)
        page.evaluate("WS.go('2Co', 1, 13)")
        rail_open(page, "copyverses")
        page.wait_for_selector("#cvText")
        page.select_option("#cvText", "ccb")                                                      # this text joins verses 13 and 14
        page.wait_for_function("document.querySelector('#cvOut').value.includes('1:13-14')")
        page.evaluate("WS.go('Gen', 1, 1)")
        page.select_option("#cvText", "grc")                                                      # the Greek New Testament has no Genesis
        page.wait_for_function("!document.querySelector('#cvOut')")
        self.assertEqual(self.errors, [])

    def test_rail_has_four_menus_and_a_chapter_picker(self):
        page = self.open()
        self.assertEqual(page.eval_on_selector_all("#rail details[data-menu]", "ns => ns.map(n => n.dataset.menu + ':' + n.open)"),
                         ["study:true", "texts:false", "original:false", "more:false"])
        shown = page.eval_on_selector_all("#rail [data-open]", "ns => ns.filter(n => n.checkVisibility()).map(n => n.dataset.open)")
        self.assertEqual(shown, ["pguide", "people", "word", "lexicon", "xrefs", "parallel", "search", "notes", "readplan", "copyverses", "guide", "vcard"])
        every = page.eval_on_selector_all("#rail [data-open]", "ns => ns.map(n => n.dataset.open)")
        for panel in ("kougo", "bsb", "sblgnt", "greek", "hebrew", "grammar", "readplan", "sources", "commentary", "gsearch", "struct"):
            self.assertIn(panel, every)                                    # nothing a reader could open is gone
        self.assertEqual(len(every), len(set(every)))
        page.focus('#rail details[data-menu="more"] > summary')            # a menu opens from the keyboard and stays open
        page.keyboard.press("Enter")
        self.assertTrue(page.is_visible('#rail [data-open="grammar"]'))
        self.assertGreaterEqual(page.evaluate("document.querySelector('#rail details[data-menu=\"more\"] > summary').getBoundingClientRect().height"), 44)
        page.focus("#chPick")
        page.select_option("#chPick", "3")
        page.wait_for_function("document.querySelector('#chLabel').textContent.includes('3:1')")
        self.assertEqual(page.evaluate("document.activeElement.id"), "chPick")   # the rail is drawn again; focus is put back
        self.assertTrue(page.evaluate("document.querySelector('#rail details[data-menu=\"more\"]').open"))
        page.reload()
        page.wait_for_selector(".il .iw")
        self.assertTrue(page.evaluate("document.querySelector('#rail details[data-menu=\"more\"]').open"))
        self.assertEqual(page.locator(".top #alignFlag").count(), 0)        # the draft switch moved out of the top bar
        if draft_built():
            self.assertIn("語の対応", page.inner_text("#rail .flag"))   # a plain name, no not-checked label (Kentaro, 2026-12-10)
            self.assertNotIn("未検証", page.inner_text("#rail .flag"))
        self.assertEqual(self.errors, [])

    def test_tile_options_hold_the_link_set_and_the_greek_switches(self):
        page = self.open()
        bsb = '.pane:has(.vs[data-text="bsb"])'
        self.assertFalse(page.is_visible(bsb + " [data-setpick]"))          # behind the tile's own small menu
        page.click(bsb + " .popt > summary")
        page.select_option(bsb + " [data-setpick]", "B")
        page.wait_for_function("WS.setOf('bsb') === 'B'")
        self.assertTrue(page.is_visible('.tab[data-panel="bsb"] .tabset'))
        self.assertFalse(page.is_visible('.tab[data-panel="greek"] .tabset'))
        self.assertTrue(page.evaluate("document.querySelector('.pane:has(.vs[data-text=\"bsb\"]) .popt').open"))
        greek = ".pane:has(.il)"
        page.click(greek + " .popt > summary")
        page.click(greek + " [data-parts]")
        page.wait_for_selector(greek + ' [data-parts][aria-pressed="true"]')
        self.assertTrue(page.is_visible(greek + " [data-kana]"))
        self.assertEqual(self.errors, [])

    def test_dark_mode_and_keyboard(self):
        page = self.open(color_scheme="dark")
        dark = page.evaluate("getComputedStyle(document.querySelector('.pane')).backgroundColor")
        self.assertEqual(dark, "rgb(36, 31, 29)")                 # --sheet in the dark theme (design/tokens.css)
        # a tab holds no nested control; Delete closes it; the rail brings it back
        self.assertEqual(page.locator(".dv-tab [role=button], .dv-tab button").count(), 0)
        page.focus('.dv-tab[data-tab-panel-id="bsb"]')
        page.keyboard.press("Delete")
        self.assertEqual(page.locator('.dv-tab[data-tab-panel-id="bsb"]').count(), 0)
        rail_open(page, "bsb")
        page.wait_for_selector('.dv-tab[data-tab-panel-id="bsb"]')
        self.assertEqual(page.locator("h1").count(), 1)
        self.assertEqual(self.errors, [])

    @needs_draft
    def test_axe_finds_nothing(self):
        """WCAG A and AA plus best practice, light and dark, flag on. Needs axe-core (AXE_JS or the layout-check skill)."""
        axe = Path(os.environ.get("AXE_JS") or Path.home() / ".claude/skills/layout-check/node_modules/axe-core/axe.min.js")
        if not axe.exists():
            self.skipTest("axe-core not found; set AXE_JS to axe.min.js")
        for scheme, width in (("light", 1440), ("dark", 1440), ("light", 375)):
            page = self.open(width, wait=".vs", color_scheme=scheme)
            page.evaluate("document.getElementById('alignFlag').click()")   # the switch is in the rail, a closed drawer on a phone; it brings the linked text to the front
            page.wait_for_selector(".vs .jl")
            if width > 900:
                page.click(".iw[data-i]")
                page.wait_for_selector(".ws .rend, .ws .draft")
                rail_open(page, "parallel")
                page.wait_for_selector(".par mark.df")
                rail_open(page, "lexicon")
                page.wait_for_selector(".lexi .lx")
                rail_open(page, "commentary")
                page.wait_for_selector(".comm .cm")
            page.add_script_tag(path=str(axe))
            found = page.evaluate("axe.run(document, {runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa', 'best-practice']})")
            self.assertEqual([(v["id"], len(v["nodes"])) for v in found["violations"]], [], f"{scheme} {width}")
            page.close()

    def test_parallel_marks_differences(self):
        page = self.open()
        pick_lang(page, "both")               # Japanese alone compares the Japanese versions and the Greek
        page.evaluate("WS.go('Jhn', 3, 16)")
        rail_open(page, "parallel")
        page.wait_for_selector('.par .t-en[data-verse="16"] mark.df')
        heads = page.eval_on_selector_all(".par .hd", "ns => ns.map(n => n.textContent)")
        self.assertEqual(len(heads), 5)                          # 口語訳, 文語訳, BSB, WEB, KJV
        cell = lambda n: page.locator('.par [data-verse="16"]').nth(n)
        self.assertEqual(cell(0).locator("mark.df").count(), 0)  # the base of each language is left clean
        self.assertEqual(cell(2).locator("mark.df").count(), 0)
        kjv = cell(4).locator("mark.df").all_inner_texts()
        self.assertIn("begotten", kjv)
        self.assertIn("whosoever believeth", kjv)
        self.assertNotIn("For", " ".join(kjv).split())           # words the BSB also has are not marked
        self.assertIn("獨子", "".join(cell(1).locator("mark.df").all_inner_texts()).replace("ひとりご", ""))
        # switch the marks off, then drop a version and add the Greek
        page.uncheck('input[name="pardiff"]')
        page.wait_for_function("document.querySelectorAll('.par mark.df').length === 0")
        page.click('.parbar summary')                            # the versions are in one menu, grouped by language
        page.click('.parbar [data-col="web"]')
        page.click('.parbar [data-col="grc"]')
        page.wait_for_selector('.par .gw[data-s="G0025"]')       # ἠγάπησεν
        self.assertEqual(page.locator(".par .hd").count(), 5)
        self.assertEqual(self.errors, [])
        page.close()
        # a narrow tile stacks the versions under each verse
        page = self.open(420, wait=".vs")
        page.click("#railToggle")
        rail_open(page, "parallel")
        page.wait_for_selector('.par [data-verse="1"] .tl')
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.par')).display"), "block")
        self.assertTrue(page.is_visible('.par [data-verse="1"] .tl'))
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 420)
        self.assertEqual(self.errors, [])

    def test_lexicon_and_commentary_follow_the_study(self):
        page = self.open()
        pick_lang(page, "both")
        page.select_option("#layoutPick", "word")                # Word study: Bible, Word Study, lexicon
        page.wait_for_selector(".lexi")
        page.click('.iw[data-g="1:5"]')
        page.wait_for_selector(".lexi .lx .lx-sense")
        self.assertEqual(nfc(page.inner_text(".lexi .lemma")), nfc("λόγος"))
        self.assertIn("Abbott-Smith", page.inner_text(".lexi .srcline"))
        self.assertIn("Public domain", page.inner_text(".lexi .srcline"))
        page.click('.lexi .lx-ref[data-ref="Rev.19.13"]')        # a reference in the entry is followed
        page.wait_for_function("document.querySelector('#chLabel').textContent.includes('19:13')")
        self.assertEqual(page.evaluate("WS.state.book"), "Rev")
        page.select_option("#layoutPick", "passage")             # Passage study: Bible, commentary, details
        page.wait_for_selector(".comm .cm")
        page.fill("#cmdBox", "John 3:16")
        page.press("#cmdBox", "Enter")
        page.wait_for_selector('.comm .cm.cur[data-verse="16"]')
        self.assertIn("God so loved", page.inner_text(".comm .cm.cur"))
        self.assertIn("1871", page.inner_text(".comm .small"))
        page.click('.comm [data-work="adam-clarke"]')
        page.wait_for_selector('.comm .cm.cur:has-text("Such a love")')
        page.click('.comm .cm[data-verse="14"]')                 # a note selects its verse everywhere
        page.wait_for_selector('.t-en.cur[data-verse="14"]')
        page.click('.comm [data-work="jamieson-fausset-brown"]')
        page.fill("#cmdBox", "Mark 15:1")                       # the one chapter this source lacks: it says so
        page.press("#cmdBox", "Enter")
        page.wait_for_selector('.comm:has-text("has nothing on this chapter")')
        self.assertEqual(self.errors, [])

    def test_the_bsb_words_of_the_greek_word_are_marked(self):
        page = self.open()
        page.evaluate("WS.go('Jhn', 1, 14)")
        page.wait_for_selector('.iw[data-g="14:7"]')
        page.click('.iw[data-g="14:7"]')                         # ἐσκήνωσεν: the Berean tables say "made His dwelling"
        page.wait_for_selector('.t-en[data-verse="14"] mark.enhit')
        self.assertEqual(page.inner_text('.t-en[data-verse="14"] mark.enhit'), "made His dwelling")
        page.click('.iw[data-g="14:3"]')                         # λόγος: "Word" is there once
        page.wait_for_function("/^(the )?Word$/i.test((document.querySelector('.t-en mark.enhit') || {}).textContent || '')")
        page.evaluate("WS.go('Jhn', 1, 1)")
        page.wait_for_selector('.iw[data-g="1:5"]')
        page.click('.iw[data-g="1:5"]')                          # in 1:1 "the Word" stands three times: no mark at all
        page.wait_for_selector(".ws svg.rings path")
        page.wait_for_timeout(300)
        self.assertEqual(page.locator("mark.enhit").count(), 0)
        self.assertEqual(self.errors, [])

    def test_notes_export(self):
        page = self.open()
        page.evaluate("window.workspace.go('Jhn', 2, 1)")
        rail_open(page, "notes")
        page.wait_for_selector(".notes textarea")
        page.fill(".notes textarea", "カナの婚礼 note")   # a note on John 2:1, the verse in view
        page.click('.notes button[data-c="y"]')
        self.assertEqual(page.locator('p.vs.hl-y[data-verse="1"]').count() > 0, True)   # the verse is highlighted
        with page.expect_download() as got:
            page.click("[data-md]")
        text = Path(got.value.path()).read_text(encoding="utf-8")
        self.assertEqual(got.value.suggested_filename, "study-notes.md")
        self.assertIn("2:1", text)
        self.assertIn("カナの婚礼 note", text)
        with page.expect_download() as got:
            page.click("[data-backup]")
        data = json.loads(Path(got.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(data["notes"]["Jhn.2.1"]["text"], "カナの婚礼 note")

    @needs_draft
    def test_slice_end_to_end(self):
        page = self.open()
        self.kougo_front(page)
        # three texts side by side, alignment off and not even fetched
        self.assertIn("初", page.inner_text('.t-ja[data-verse="1"]'))
        self.assertIn("In the beginning was the Word", page.inner_text('.t-en[data-verse="1"]'))
        self.assertEqual(page.locator(".jl").count(), 0)
        self.assertFalse(page.is_checked("#alignFlag"))
        self.assertFalse(any("align" in u for u in self.requests))
        # click λόγος in John 1:1: the word study tile fills, same lemma is marked
        page.click('.iw[data-g="1:5"]')
        page.wait_for_selector(".ws h2")
        self.assertEqual(nfc(page.inner_text(".ws h2")), nfc("λόγος"))
        self.assertIn("G3056", page.inner_text(".ws .meta"))
        self.assertIn("329", page.inner_text(".ws .meta"))
        self.assertEqual(page.locator(".ws .rend").count(), 0)  # renderings hidden while the flag is off
        page.wait_for_selector("svg.rings path.slice")
        self.assertNotIn("口語訳", page.text_content("svg.rings"))  # and no Kougo-yaku ring or column
        self.assertNotIn("口語訳", page.inner_text("table.occ thead"))
        self.assertFalse(any("ws-align" in u for u in self.requests))
        # two diagrams: English drawn, Japanese says it is hidden and offers the switch
        self.assertEqual(page.eval_on_selector_all(".ringpair svg.rings", "ns => ns.map(n => n.dataset.ring)"), ["en"])
        self.assertEqual(page.locator('.ringcol.off[data-ring="ja"] [data-flag-on]').count(), 1)
        self.assertGreaterEqual(page.locator('.iw.same[data-s="G3056"]').count(), 4)
        # flag on: Japanese links and concordance renderings, with no made-by-AI or not-checked banner (Kentaro, 2026-12-10)
        page.check("#alignFlag")
        page.wait_for_selector(".ws .rend")
        self.assertFalse(page.is_visible("#draftBanner"))
        self.assertIn("言", page.inner_text(".ws .rend"))
        self.assertEqual(page.inner_text('.jl.hit'), "言")
        # review state: the article and a lone particle show as unlinked
        self.assertIn("st-m", page.get_attribute(".jl.hit", "class"))
        self.assertNotIn("未確認", page.get_attribute(".jl.hit", "title"))
        self.assertEqual(page.inner_text('.iw[data-g="1:4"] .j'), "未リンク")       # ὁ
        self.assertIn("冠詞", page.get_attribute('.iw[data-g="1:4"] .j', "title"))
        self.assertIn("助詞", page.get_attribute('.iw[data-g="1:1"] .j', "title"))  # ἐν, drafted as に
        self.assertEqual(page.locator('.t-ja .jl[data-s="G3588"]').count(), 0)
        self.assertTrue(page.is_visible("#alignLegend"))
        self.assertRegex(page.inner_text("#alignLegend"), r"対応あり.*576")       # plain counts, no made-by-AI label
        self.assertNotIn("未確認", page.inner_text(".ws .here"))
        if os.environ.get("WORKSPACE_SHOT"):
            page.screenshot(path=os.environ["WORKSPACE_SHOT"])
        # the rings: four translations, and the Kougo-yaku ring only while the flag is on
        page.wait_for_selector("svg.rings path.slice")
        self.assertEqual(page.eval_on_selector_all("svg.rings .ringname", "ns => ns.map(n => n.textContent)"),
                         ["TAGNT", "UST", "ULT", "BSB", "口語訳"])
        # the English diagram and the Japanese diagram, each with its legend; the Japanese one in the draft box
        self.assertEqual(page.eval_on_selector_all(".ringpair svg.rings", "ns => ns.map(n => n.dataset.ring)"), ["en", "ja"])
        self.assertEqual(page.eval_on_selector_all(".ringpair .ringcol", "ns => ns.map(n => n.querySelectorAll('.wlg').length)"), [1, 1])
        self.assertIn("口語訳", page.inner_text('.ringcol.draft[data-ring="ja"] .tag'))
        self.assertEqual(page.eval_on_selector_all('svg.rings[data-ring="ja"] .ringname', "ns => ns.map(n => n.textContent)"), ["口語訳"])
        self.assertIn("329", page.text_content("svg.rings .center-n"))
        page.click('.wlg button[data-label="message"]')         # pick a rendering: the ledger narrows to it
        page.wait_for_selector("svg.rings.dim")
        self.assertIn("message", page.inner_text("table.occ tbody tr >> nth=0"))
        page.click('.ws [data-scope="Jhn"]')                     # the Word Wheel's scope: one book
        self.assertIn("40", page.text_content("svg.rings .center-n"))
        page.click("[data-clear]")
        self.assertEqual(page.locator("table.occ tbody tr").count(), 40)
        self.assertIn("言", page.inner_text("table.occ tbody tr >> nth=0"))   # the Kougo-yaku column
        page.click('.ws [data-scope="Rev"]')
        page.click("table.occ tbody tr >> nth=0 >> .reflink")    # jump to the occurrence, in another book
        page.wait_for_function("document.querySelector('#chLabel').textContent.includes('1:2')")
        self.assertEqual(page.evaluate("WS.state.book"), "Rev")
        page.wait_for_selector('.iw.hit[data-s="G3056"]')
        page.fill("#cmdBox", "John 1:14")
        page.press("#cmdBox", "Enter")
        page.wait_for_selector('.t-ja[data-verse="14"] .jl[data-s="G4637"]')
        # a Japanese word selects its Greek word
        page.click('.t-ja[data-verse="14"] .jl[data-s="G4637"]')
        self.lemma(page, "σκηνόω")
        # command box: Japanese reference, then a Strong's number
        page.fill("#cmdBox", "ヨハネ 3:16")
        page.press("#cmdBox", "Enter")
        page.wait_for_function("document.querySelector('#chLabel').textContent.includes('3:16')")
        page.wait_for_selector('.t-ja[data-verse="16"]:has-text("ひとり")')
        page.fill("#cmdBox", "G26")
        page.press("#cmdBox", "Enter")
        self.lemma(page, "ἀγάπη")
        # another book: by its Japanese name, by an English abbreviation, and across a book boundary
        page.fill("#cmdBox", "第一コリント 13:4")
        page.press("#cmdBox", "Enter")
        page.wait_for_selector('.t-ja[data-verse="4"]:has-text("寛容")')
        self.assertIn("Love is patient", page.inner_text('.t-en[data-verse="4"]'))
        self.assertIn("13:4", page.inner_text("#chLabel"))
        page.fill("#cmdBox", "Rev 22:21")
        page.press("#cmdBox", "Enter")
        page.wait_for_selector('.il[data-verse="21"] .iw[data-s="G5485"]')   # χάρις
        page.click("#nextCh")                                               # the last chapter: nothing after it
        self.assertIn("22", page.inner_text("#chLabel"))
        page.fill("#cmdBox", "Jude 5")                                      # a one chapter book: 5 is the verse
        page.press("#cmdBox", "Enter")
        page.wait_for_function("document.querySelector('#chLabel').textContent.includes('1:5')")
        page.click("#prevCh")
        page.wait_for_selector('.t-en[data-verse="1"]:has-text("The elder")')  # 3 John
        page.select_option("#bookPick", "Rom")
        page.wait_for_selector('.t-en[data-verse="1"]:has-text("Paul, a servant")')
        page.fill("#cmdBox", "Nahum 1:1")                                    # the Old Testament is built now
        page.press("#cmdBox", "Enter")
        page.wait_for_function("/Nahum|ナホム/.test(document.querySelector('#chLabel').textContent)")
        page.wait_for_selector('.t-en[data-verse="1"]:has-text("Nineveh")')
        page.select_option("#bookPick", "Rom")
        page.wait_for_selector('.t-en[data-verse="1"]:has-text("Paul, a servant")')
        # layouts and language
        page.select_option("#layoutPick", "word")
        page.wait_for_selector(".lexi")
        pick_lang(page, "en")
        self.assertIn("Word Study", page.inner_text("#rail"))
        # reload: the links asked for are off again, only the English Bible's own show on an English page; layout and place are remembered
        page.reload()
        page.wait_for_selector(".il .iw")
        self.assertIn("Romans 1", page.inner_text("#chLabel"))
        self.assertEqual(page.evaluate("WS.state.align"), "bsb")
        self.assertEqual(page.locator(".t-ja .jl").count(), 0)
        self.assertEqual(page.input_value("#layoutPick"), "word")
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
