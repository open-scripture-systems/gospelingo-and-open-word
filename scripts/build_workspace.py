"""Build the shared data layer for the study workspace (frontends/workspace).

One build merges, per chapter:
  SBLGNT text            data/sources/sblgnt/<Book>.txt (CC BY 4.0, Faithlife/SBLGNT)
  STEPBible TAGNT        data/raw/tagnt-*.txt (CC BY 4.0): lemma, Strong's, morphology, gloss
  Kougo-yaku 1954/1955   data/raw/jpn-kougo/jpn-kougo.osis.xml (public domain in Japan), furigana kept
  Berean Standard Bible  BSB.json (public domain), read from the chapter-and-verse project
and, in separate files that the page loads only when the reader switches the flag on:
  the draft Kougo-yaku alignment and Strong's concordance (data/kougo-align), machine made, not reviewed.

Writes, under frontends/workspace/data/:
        manifest.json                sources, licences, the 27 books and their names, counts, verse notes
        t/<text>/<Book>/<n>.json     one chapter of one text (grc, kougo, bsb); a panel loads only what it shows
        lex.json                     every Strong's number: lemma, gloss, counts per book, forms
        morph.json                   every morphology code, parsed
        refs/<Book>.json             where each Strong's number occurs in that book
        align/<Book>/<n>.json        UNVERIFIED alignment links for that chapter
        links/<text>/<Book>/<n>.json UNVERIFIED word links of the other linked texts, same shape (scripts/text_links.py)
        lex.align.json               UNVERIFIED Kougo-yaku renderings per Strong's number
        ws/<shard>.json              Word Study: every occurrence of a word with its BSB and TAGNT rendering
        ws-sa/<shard>.json           the same occurrences in the ULT and UST (CC BY-SA 4.0, kept apart)
        ws-align/<shard>.json        UNVERIFIED: the Kougo-yaku rendering of each occurrence
        lx/<shard>.json              Lexicon: the Abbott-Smith (1922) entry of each word
        who/                         People and places (scripts/workspace_people.py)
        c/<work>/<Book>/<n>.json     Commentary on one chapter (Jamieson-Fausset-Brown 1871, Adam Clarke 1826)
The alignment files carry a review state per link, and the articles and particles the page shows as unlinked.
and     data/kougo-align/review/alignment-review-sample-50.csv   review sheet for a person (--review-sheet)

Verse numbers are each text's own. Where one text has no verse that another has, the page says where the
words are (manifest "notes") instead of shifting anything silently.

Nothing is downloaded. Raw data is looked for in this checkout first, then in the paths named by
OWS_DATA (a data/ folder) and OWS_BSB (BSB.json). The output folder is not committed.
"""
import csv
import difflib
import html
import json
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import kougo_align_prep as prep  # noqa: E402  (reuse the TAGNT reader and the book table)
import text_links  # noqa: E402
import workspace_books  # noqa: E402
import workspace_gram  # noqa: E402
import workspace_quotes  # noqa: E402
import workspace_gospels  # noqa: E402
import workspace_people  # noqa: E402
import workspace_resources as resources  # noqa: E402
from ows.filters import parse_morph  # noqa: E402

OUT = ROOT / "frontends" / "workspace" / "data"
HOME_DATA = Path.home() / "coding" / "open-word-study" / "data"
HOME_BSB = Path.home() / "coding" / "chapter-and-verse" / "sources" / "BSB.json"

# Marks of the SBLGNT apparatus (variation units). They point at an apparatus this build does not carry,
# so they are left out of the words shown. The double brackets around doubtful passages are kept.
SIGLA = dict.fromkeys(map(ord, "⸀⸁⸂⸃⸄⸅"))

# Where a translation numbers verses differently from the Greek, its verses are filed under the Greek number
# and keep their own number as a label. (text id, own ref) -> (Greek ref, label)
KJV_NUMBERS = {"2Co.13.13": ("2Co.13.12", "13:12-13"), "2Co.13.14": ("2Co.13.13", "13:14")}
RENUMBER = {"bsb": KJV_NUMBERS, "web": KJV_NUMBERS, "kjv": KJV_NUMBERS, "bungo": KJV_NUMBERS, "jpnm": KJV_NUMBERS, "urd": dict(KJV_NUMBERS), "cmn": dict(KJV_NUMBERS), "fra": dict(KJV_NUMBERS), "spa": dict(KJV_NUMBERS), "ccb": dict(KJV_NUMBERS), "pdt": dict(KJV_NUMBERS)}  # urd gets its joined verses added: a copy of its own
# Where a text has no verse of its own for a number that other texts have: which verse holds the words.
KJV_POINTERS = {"3Jn.1.15": "1:14", "Rev.12.18": "13:1"}
DOXOLOGY = {"Rom.14.24": "16:25", "Rom.14.25": "16:26", "Rom.14.26": "16:27"}   # the WEB prints it after 14:23
POINTERS = {
    "bsb": dict(KJV_POINTERS, **DOXOLOGY), "kjv": dict(KJV_POINTERS, **DOXOLOGY), "bungo": dict(KJV_POINTERS, **DOXOLOGY),
    "web": dict(KJV_POINTERS, **{"Rom.16.25": "14:24", "Rom.16.26": "14:25", "Rom.16.27": "14:26"}),
    "jpnm": dict(KJV_POINTERS, **{"Rom.16.25": "14:24", "Rom.16.26": "14:25", "Rom.16.27": "14:26"}),  # numbered like the WEB
    "kougo": DOXOLOGY, "grc": DOXOLOGY,
    "urd": dict(KJV_POINTERS, **DOXOLOGY),  # set by check_urdu_numbers() from the file itself
    "cmn": dict(KJV_POINTERS, **DOXOLOGY), "fra": dict(KJV_POINTERS, **DOXOLOGY), "spa": dict(KJV_POINTERS, **DOXOLOGY),
    "ccb": dict(KJV_POINTERS, **DOXOLOGY), "pdt": dict(KJV_POINTERS, **DOXOLOGY),  # joined verses are added from the files, as for urd
}

# The draft alignment as the page shows it. Articles and particles are where a reader is most likely to read too
# much into a link, so they are shown as unlinked instead of guessed at:
#   a link whose Greek side is only the article (G3588) is withheld, and the article is taken out of a link it
#   shares with other words; a link whose Japanese side is only one of the particles below is withheld.
# The list is closed and was picked by hand from every hiragana-only rendering in the draft, so that words such
# as もの, しかし, もし or として are not mistaken for particles.
ARTICLE = "G3588"
PARTICLE_ONLY = set("""
に と から も で や まで へ ので が は を の には にも のに では だけ でも か よりも ほど までも よりは さえ ばかり
をも にまで ばかりか でさえ からには とか ほどに までに までは とは よ とも けれども さえも より への との こそ からは
からこそ でさえも での へと しか のは のも のを すらも ても にこそ だけでも のでも ばかりに ほどにも だけで など からの
のか ながら
""".split())
# Review state of a link: "m" machine draft (the default, not written), "q" in the hand-check queue,
# "ok" / "un" a named person's verdict (ok, unsure). A link a person marked wrong is shown as unlinked ("w").


def read_verdicts(folder):
    """(ref, strongs, japanese, word numbers or "") -> (verdict, 'name date') from every filled review sheet, and from the files
    scripts/import_review_results.py writes. A verdict counts only with a reviewer's name on it, and only from a
    reader of the Greek. When two reviewers differ on a link, the later file read wins; that is not settled here."""
    out, nameless, other = {}, 0, 0
    for path in sorted(folder.glob("*.csv")) if folder and folder.exists() else []:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                verdict = next((v for k, v in row.items() if k and k.startswith("verdict")), "") or ""
                verdict = verdict.strip().lower()
                if verdict not in ("ok", "wrong", "unsure"):
                    continue
                name = (row.get("reviewer_name") or "").strip()
                if not name:
                    nameless += 1
                    continue
                if (row.get("mode") or "greek") != "greek":   # an answer about the English meaning only
                    other += 1
                    continue
                out[(row["ref"], row["strongs"], row["japanese_linked"], (row.get("g") or "").strip())] = (
                    verdict, (name + " " + (row.get("date") or "").strip()).strip())
    if nameless:
        print(f"review sheets: {nameless} verdicts have no reviewer_name and were not counted")
    if other:
        print(f"review sheets: {other} answers on the English meaning only are kept but do not mark a link as checked")
    return out


def shown_links(ref, a, queue, verdicts):
    """The links of one verse as the page shows them, and the Greek words shown as unlinked.

    Returns ([{g, s, sp, ja, st?, by?}], {word number: "a" article | "p" particle | "w" marked wrong}).
    """
    links, un, seen = [], {}, set()
    for l in a["links"]:
        ja = "".join(l["ja"])
        key = (ref, " ".join(l["s"]), " … ".join(l["ja"]))
        # a sheet without word numbers asked about the first link of that name in the verse, so only that one is answered
        verdict, by = verdicts.get(key + (" ".join(str(i) for i in l["g"]),)) or \
            ((None, None) if key in seen else verdicts.get(key + ("",), (None, None)))
        seen.add(key)
        if all(s == ARTICLE for s in l["s"]):
            un.update({i: "a" for i in l["g"]})
            continue
        if ja in PARTICLE_ONLY:
            un.update({i: "p" for i in l["g"]})
            continue
        if verdict == "wrong":
            un.update({i: "w" for i in l["g"]})
            continue
        keep = [(i, s) for i, s in zip(l["g"], l["s"]) if s != ARTICLE]
        un.update({i: "a" for i, s in zip(l["g"], l["s"]) if s == ARTICLE})
        out = {"g": [i for i, _ in keep], "s": [s for _, s in keep], "sp": l["spans"], "ja": l["ja"]}
        if l.get("in"):  # the Japanese stands in a neighbouring verse: say which, mark nothing in this one
            out["in"] = ":".join(l["in"].split(".")[1:])
            out["t"] = "…".join(l["ja"])
            out["sp"] = []
        if verdict:
            out["st"] = "ok" if verdict == "ok" else "un"
            out["by"] = by
        elif (ref, "…".join(l["ja"])) in queue:
            out["st"] = "q"
        links.append(out)
    return links, un


# The texts a panel can show. kind: greek (words with data), ruby (segments with readings), plain (a string).
TEXTS = {
    "grc": {"short": "SBLGNT", "en": "SBLGNT (Greek)", "ja": "SBLGNT（ギリシア語）", "lang": "grc", "kind": "greek", "source": "sblgnt"},
    "kougo": {"short": "口語訳", "en": "Kougo-yaku (1954)", "ja": "口語訳（1954）", "lang": "ja", "kind": "ruby", "source": "kougo"},
    "bungo": {"short": "文語訳", "en": "Bungo-yaku (1917)", "ja": "文語訳（大正改訳 1917）", "lang": "ja", "kind": "ruby", "source": "bungo"},
    "bsb": {"short": "BSB", "en": "BSB (English)", "ja": "BSB（英語）", "lang": "en", "kind": "plain", "source": "bsb"},
    "web": {"short": "WEB", "en": "WEB (English)", "ja": "WEB（英語）", "lang": "en", "kind": "plain", "source": "web"},
    "kjv": {"short": "KJV", "en": "KJV (English)", "ja": "KJV（英語）", "lang": "en", "kind": "plain", "source": "kjv"},
    # A modern Japanese translation its makers placed in the public domain; a 2002 draft of 13 books only
    "denmo": {"short": "電網", "en": "Denmo Bible (2002 draft)", "ja": "電網聖書（2002年草稿）", "lang": "ja", "kind": "plain", "source": "denmo"},
    # フリーダム・バイブル (eBible.org jpnm): public domain, a draft its publisher is still improving. Its word links: scripts/jpnm_links.py.
    "jpnm": {"short": "フリーダム", "en": "Freedom Bible", "ja": "フリーダム・バイブル", "lang": "ja", "kind": "plain", "source": "jpnm",
             "note": {"en": "A public domain translation from eBible.org that is still a draft.",
                      "ja": "eBible.org が公開しているパブリックドメインの翻訳で、まだ草案です。"}},
}
# The Bibles in Chinese, Spanish and French, all from eBible.org, all shown as they are published, each in its own folder (t/<id>).
# The interface opens on its own language's Bible (Kentaro, 2026-12-17: "do not leave zh/fr opening on Japanese"), and on the modern
# one where there are two (Kentaro, 2026-12-10: "there's gotta be a more modern one"): own() in frontends/workspace/app.js. The Chinese, the
# Spanish and the French have word links (scripts/text_links.py). Nobody who reads the language has checked how they are shown here.
TEXTS["ccb"] = {"short": "当代译本", "en": "Open Chinese Contemporary Bible (simplified)", "ja": "当代訳本（中国語、簡体字）", "lang": "zh", "kind": "plain", "source": "cmncbs",
                "note": {"en": "Open Chinese Contemporary Bible (当代译本), copyright © 1979, 2005, 2007, 2011, 2022 by Biblica, Inc. CC BY-SA 4.0. Footnotes and headings are not shown. Many of its words are linked to the Greek and Hebrew.",
                         "ja": "当代訳本（Open Chinese Contemporary Bible）、著作権 © 1979, 2005, 2007, 2011, 2022 Biblica, Inc.。CC BY-SA 4.0。脚注と見出しは表示していません。多くの語にギリシア語・ヘブライ語との対応があります。"}}
TEXTS["cmn"] = {"short": "CUV", "en": "Chinese Union Version (simplified)", "ja": "新標点和合本（簡体字）", "lang": "zh", "kind": "plain", "source": "cmn-cu89s",
                "note": {"en": "新标点和合本, the Chinese Union Version in simplified characters, from eBible.org (public domain). Footnotes and headings are not shown. Many of its words are linked to the Greek and Hebrew.",
                         "ja": "eBible.org の新標点和合本（簡体字、パブリックドメイン）です。脚注と見出しは表示していません。多くの語にギリシア語・ヘブライ語との対応があります。"}}
TEXTS["fra"] = {"short": "LSG", "en": "Louis Segond 1910 (French)", "ja": "ルイ・スゴン訳 1910（フランス語）", "lang": "fr", "kind": "plain", "source": "fraLSG",
                "note": {"en": "The Louis Segond Bible of 1910, from eBible.org (public domain). Footnotes and headings are not shown. Many of its words are linked to the Greek and Hebrew.",
                         "ja": "eBible.org のルイ・スゴン訳 1910 年（パブリックドメイン）です。脚注と見出しは表示していません。多くの語にギリシア語・ヘブライ語との対応があります。"}}
TEXTS["pdt"] = {"short": "PDT", "en": "Palabra de Dios para ti (Spanish)", "ja": "Palabra de Dios para ti（スペイン語）", "lang": "es", "kind": "plain", "source": "spapddpt",
                "note": {"en": "Palabra de Dios para ti, copyright © 2020 Asociacion Biblica Latinoamericana. CC BY 4.0. Footnotes and headings are not shown. Many of its words are linked to the Greek and Hebrew.",
                         "ja": "Palabra de Dios para ti、著作権 © 2020 Asociacion Biblica Latinoamericana。CC BY 4.0。脚注と見出しは表示していません。多くの語にギリシア語・ヘブライ語との対応があります。"}}
TEXTS["spa"] = {"short": "RV1909", "en": "Reina-Valera 1909 (Spanish)", "ja": "レイナ・バレラ訳 1909（スペイン語）", "lang": "es", "kind": "plain", "source": "spaRV1909",
                "note": {"en": "The Reina-Valera Bible of 1909, from eBible.org (public domain). Footnotes and headings are not shown. Many of its words are linked to the Greek and Hebrew.",
                         "ja": "eBible.org のレイナ・バレラ訳 1909 年（パブリックドメイン）です。脚注と見出しは表示していません。多くの語にギリシア語・ヘブライ語との対応があります。"}}
# Those texts' files: text id -> (the start of the name of its John, written without spaces between words)
EBIBLE = {"ccb": ("49-JHN", True), "cmn": ("73-JHN", True), "fra": ("73-JHN", False), "pdt": ("73-JHN", False), "spa": ("73-JHN", False)}
EBIBLE_FOLDER = {tid: TEXTS[tid]["source"] for tid in EBIBLE}
# 口語訳 furigana: the readings are copied unchanged from the volunteer digital file (seven1m/open-bibles jpn-kougo.osis.xml)
# and nobody has checked them against a printed copy yet. Until someone has, the page says so wherever they are shown.
# ONE switch, two values:
#   "label"      the note is shown and furigana stays on by default (today's behaviour plus the note)
#   "label_off"  the note is shown and furigana starts switched off; a reader can turn it on under Display.
#                The workspace has one Furigana switch for every Japanese text, so this also starts 文語訳 without furigana.
# A reader who already chose on or off keeps that choice either way. The Bible text itself is never touched.
KOUGO_RUBY_UNCHECKED = "label_off"
KOUGO_RUBY_NOTE = {
    "en": "The furigana of this text, and the romaji made from it, come from a volunteer digital text. They may differ from the ruby of the Japan Bible Society's printed edition, so they are a reading aid.",
    "ja": "この訳のふりがなと、そこから作るローマ字は、有志が作った電子テキストによるものです。日本聖書協会の印刷版のルビと違うことがあるので、読みの助けとしてお使いください。"}
KOUGO_RUBY_OFF_NOTE = {
    "en": " For that reason furigana starts switched off, for the 文語訳 too, because the two share one switch. You can turn it on under Display.",
    "ja": "そのため、ふりがなは初めは消してあります。スイッチが共通なので、文語訳も同じです。「表示」で付けられます。"}


def kougo_ruby_text(mode=None):
    """The 口語訳 entry of TEXTS with the note about its readings, for KOUGO_RUBY_UNCHECKED or the mode given."""
    mode = KOUGO_RUBY_UNCHECKED if mode is None else mode
    assert mode in ("label", "label_off"), mode
    off = mode == "label_off"
    info = dict(TEXTS["kougo"], note={k: v + (KOUGO_RUBY_OFF_NOTE[k] if off else "") for k, v in KOUGO_RUBY_NOTE.items()})
    info.pop("ruby_default", None)
    if off:
        info["ruby_default"] = False
    return info


TEXTS["kougo"] = kougo_ruby_text()
# The Urdu Bible of Biblica (eBible.org urdoucv), CC BY-SA 4.0: its text stays in its own folder (t/urd/), unchanged, and the
# interface around it stays English or Japanese until a person who reads Urdu has read any Urdu we would add.
TEXTS["urd"] = {"short": "اردو", "en": "Urdu (Biblica Open Urdu Contemporary Version)", "ja": "ウルドゥー語（Biblica Open Urdu Contemporary Version）",
                "lang": "ur", "dir": "rtl", "kind": "plain", "source": "urdoucv",
                "note": {"en": "Biblica® Open Urdu Contemporary Version™, copyright © 1999, 2005, 2022, 2024 by Biblica, Inc. CC BY-SA 4.0. Footnotes and headings are not shown.",
                         "ja": "Biblica® Open Urdu Contemporary Version™、著作権 © 1999, 2005, 2022, 2024 Biblica, Inc.。CC BY-SA 4.0。脚注と見出しは表示していません。"}}
# The eBible USFM book codes of the Freedom Bible (jpnm_usfm.zip), in canon order: OT_BOOKS order, then the 27 NT books
JPNM_OT = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN "
           "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL").split()
JPNM_NT = ("MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV").split()
# 電網聖書's file names (den_olb.zip) and the workspace book codes; the draft has these 13 books and no others
DENMO_BOOKS = {"Mt": "Mat", "Mr": "Mrk", "Lu": "Luk", "Joh": "Jhn", "Ac": "Act", "Heb": "Heb", "Jas": "Jas",
               "1Pe": "1Pe", "2Pe": "2Pe", "1Jo": "1Jn", "2Jo": "2Jn", "3Jo": "3Jn", "Jude": "Jud"}

# Texts that must never enter this build. The check runs over every source row in the manifest.
NOT_FREE = ("NET", "新改訳", "Shinkaiyaku", "Rahlfs", "ESV", "NIV")

SOURCES = [
    {"id": "sblgnt", "name": "SBL Greek New Testament (SBLGNT) v1.2", "used": "Greek text as read, all 27 books",
     "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
     "url": "https://github.com/Faithlife/SBLGNT",
     "credit": "Copyright 2010 by the Society of Biblical Literature and Logos Bible Software",
     "changes": "Split into words; each word matched to its STEPBible TAGNT row. The apparatus marks are not shown."},
    {"id": "tagnt", "name": "STEPBible TAGNT (Translators Amalgamated Greek NT)",
     "used": "Lemma, Strong's number, morphology and gloss for each Greek word; the Greek of verses the SBLGNT leaves out",
     "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
     "url": "https://github.com/STEPBible/STEPBible-Data",
     "credit": "STEP Bible, Tyndale House Cambridge, STEPBible.org",
     "changes": "Rows reduced to the fields shown; words counted per Strong's number."},
    {"id": "kougo", "name": "口語訳聖書 (Kougo-yaku), New Testament 1954, Old Testament 1955", "used": "Japanese text with furigana",
     "license": "Public domain in Japan: the Japan Bible Society states that the protection period of the 1955 edition has ended (US status not checked). Moral rights remain, so the wording is shown unaltered.",
     "license_url": "https://www.bible.or.jp/read/bible_copyright.html",
     "url": "https://github.com/seven1m/open-bibles",
     "credit": "日本聖書協会 1954/1955 text, digitized in seven1m/open-bibles (jpn-kougo.osis.xml)",
     "changes": "None to the wording. Furigana kept as ruby, as the volunteer digital file has it; it may differ from the printed edition, so it is a reading aid. Romaji is made from that furigana by WanaKana."},
    {"id": "bsb", "name": "Berean Standard Bible (BSB)", "used": "English text",
     "license": "Public domain since 2023-04-30", "license_url": "https://berean.bible/terms.htm",
     "url": "https://github.com/scrollmapper/bible_databases",
     "credit": "The Holy Bible, Berean Standard Bible, BSB. Dedicated to the public domain.",
     "changes": "None."},
    {"id": "bungo", "name": "文語訳聖書 (Bungo-yaku): New Testament 大正改訳 1917, Old Testament 明治元訳 1887", "used": "Japanese text with furigana, in the parallel panel and on its own",
     "license": "Public domain (published 1887 and 1917; the term in Japan has run out)", "license_url": "",
     "url": "https://github.com/seven1m/open-bibles",
     "credit": "大正改訳 新約聖書 (1917) and 明治元訳 旧約聖書 (1887), digitized in seven1m/open-bibles (jpn-bungo.osis.xml, listed there as public domain)",
     "changes": "None to the wording. Furigana kept as ruby; old character forms kept."},
    {"id": "web", "name": "World English Bible (WEB)", "used": "English text, in the parallel panel and on its own",
     "license": "Public domain", "license_url": "https://ebible.org/find/details.php?id=engwebp",
     "url": "https://ebible.org/Scriptures/engwebp_vpl.zip",
     "credit": "World English Bible, eBible.org. 'World English Bible' is a trademark of eBible.org; the text here is unchanged.",
     "changes": "None."},
    {"id": "denmo", "name": "電網聖書 (Denmo Bible), draft of 2002-03-03", "used": "Modern Japanese text, 13 books: Matthew to Acts, Hebrews to Jude",
     "license": "Public domain: 「電網聖書はパブリック・ドメインに置かれます。」 (its readme and its page)", "license_url": "https://www.cozoh.org/denmo/",
     "url": "https://www.cozoh.org/denmo/20020303/den_olb.zip",
     "credit": "電網聖書 http://Denmo.org, a new Japanese translation made from the World English Bible (its foreword says other Japanese translations were consulted)",
     "changes": "None to the wording. Read from Shift_JIS; trailing spaces dropped. Romans to Jude's gaps are the draft's own: those books were not translated."},
    {"id": "jpnm", "name": "フリーダム・バイブル (Freedom Bible, eBible.org jpnm), all 66 books", "used": "Modern Japanese text, a draft translation, in the parallel panel and on its own",
     "license": "Public domain: \"この聖書翻訳には著作権が設定されていません。\" and \"Public Domain\" (its copyright page, read 2026-11-25). The publisher calls it a draft and asks for suggestions.",
     "license_url": "https://ebible.org/jpnm/copyright.htm",
     "url": "https://ebible.org/details.php?id=jpnm",
     "credit": "The Holy Bible in the Japanese Language, Freedom Bible translation. Official distribution: eBible.org (jpnm_usfm.zip)",
     "changes": "None to the wording. Footnotes, cross references, section headings, speaker labels and psalm titles are not shown. Its word links have a row of their own."},
    {"id": "urdoucv", "name": "Biblica® آزادانہ اردو ہم عصر ترجمہ / Biblica® Open Urdu Contemporary Version™ (eBible.org urdoucv), all 66 books",
     "used": "Urdu text, in the parallel panel and on its own, right to left. Kept in its own folder (t/urd), apart from every other text",
     "license": "CC BY-SA 4.0: \"This work is made available under the Creative Commons Attribution-ShareAlike 4.0 International License (CC BY-SA).\" (its copyright page, read 2026-12-04). What we publish from it is shared under the same licence.",
     "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
     "url": "https://ebible.org/details.php?id=urdoucv",
     "credit": "Biblica® Open Urdu Contemporary Version™ Copyright © 1999, 2005, 2022, 2024 by Biblica, Inc. “Biblica” is a trademark registered in the United States Patent and Trademark Office by Biblica, Inc. Used with permission. The original Work by its copyright holders is available for free at www.biblica.com and open.bible. Official distribution: eBible.org (urdoucv_usfm.zip)",
     "changes": "None to the wording of the verses. Footnotes, cross references, section headings, psalm titles and acrostic letters are not shown. Verse numbers follow the Greek where the Urdu numbers a verse differently (listed in the build). Not a product of Biblica, which does not necessarily endorse this page."},
    {"id": "cmncbs", "name": "Open Chinese Contemporary Bible (当代译本), simplified script (eBible.org cmncbs), all 66 books",
     "used": "Chinese text, the text the workspace opens on when its interface is in Chinese. Kept in its own folder (t/ccb), apart from every other text",
     "license": "CC BY-SA 4.0 (its copyright page, read 2026-12-10). What we publish from it is shared under the same licence.",
     "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
     "url": "https://ebible.org/details.php?id=cmncbs",
     "credit": "Biblica® Open Chinese Contemporary Bible™ (Simplified Script) Copyright © 1979, 2005, 2007, 2011, 2022 by Biblica, Inc. “Biblica” is a trademark registered in the United States Patent and Trademark Office by Biblica, Inc. Used with permission. The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible. Official distribution: eBible.org (cmncbs_usfm.zip)",
     "changes": "None to the wording of the verses. Footnotes, cross references, section headings, speaker labels and psalm titles are not shown. Its word links are described in the row on word links. Not a product of Biblica, which does not necessarily endorse this page."},
    {"id": "spapddpt", "name": "Palabra de Dios para ti (eBible.org spapddpt), all 66 books",
     "used": "Spanish text, the text the workspace opens on when its interface is in Spanish. In the parallel panel and on its own, in its own folder (t/pdt)",
     "license": "CC BY 4.0 (its copyright page, read 2026-12-10)", "license_url": "https://creativecommons.org/licenses/by/4.0/",
     "url": "https://ebible.org/details.php?id=spapddpt",
     "credit": "The Holy Bible in Spanish, Palabra de Dios para ti translation, copyright © 2020 Asociacion Biblica Latinoamericana. Contributor: Latinamerican Textual Bible Foundation, Inc. Official distribution: eBible.org (spapddpt_usfm.zip)",
     "changes": "None to the wording of the verses. Footnotes, cross references, section headings and psalm titles, the red letters and the italics of added words are not shown. Its word links are described in the row on word links. Its translators do not necessarily endorse this page."},
    {"id": "cmn-cu89s", "name": "新标点和合本 Chinese Union Version, simplified script (eBible.org cmn-cu89s), all 66 books",
     "used": "Chinese text, a second choice beside the Open Chinese Contemporary Bible. In the parallel panel and on its own, in its own folder (t/cmn)",
     "license": "Public domain: \"Public Domain\" (its copyright page, read 2026-12-17).",
     "license_url": "https://ebible.org/cmn-cu89s/copyright.htm",
     "url": "https://ebible.org/details.php?id=cmn-cu89s",
     "credit": "新标点和合本 Chinese Union Version (simplified). Official distribution: eBible.org (cmn-cu89s_usfm.zip)",
     "changes": "None to the wording. Footnotes, cross references, section headings and psalm titles are not shown. Its word links are described in the row on word links."},
    {"id": "spaRV1909", "name": "Reina-Valera 1909 (eBible.org spaRV1909), all 66 books",
     "used": "Spanish text, a second choice beside the Palabra de Dios para ti. In the parallel panel and on its own, in its own folder (t/spa)",
     "license": "Public domain: \"Public Domain\" (its copyright page, read 2026-12-09).",
     "license_url": "https://ebible.org/spaRV1909/copyright.htm",
     "url": "https://ebible.org/details.php?id=spaRV1909",
     "credit": "Santa Biblia, Reina-Valera 1909. Official distribution: eBible.org (spaRV1909_usfm.zip)",
     "changes": "None to the wording. Footnotes, cross references, section headings and psalm titles are not shown. Its word links are the row \"Word links of the Chinese, Spanish, French and Urdu Bibles\"."},
    {"id": "text-links", "name": "Word links of the Chinese, Spanish, French and Urdu Bibles: bcv-commons part-alignments",
     "used": "Off until the reader turns the word links on: the Greek or Hebrew word behind a word of the Chinese, Spanish, French and Urdu Bibles",
     "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
     "url": "https://huggingface.co/datasets/bcv-commons/part-alignments",
     "credit": "bcv-commons (part-alignments, made by anaf); source analysis: MACULA Greek and Hebrew, Clear Bible, CC BY 4.0",
     "changes": "Content words only, the weaker links left out, Chinese shown as whole words, and renumbered to the Greek and Hebrew words shown here. The site's sources page says how they were made and measured."},
    {"id": "jpnm-links", "name": "Word links of the Freedom Bible (Japanese)",
     "used": "Off until the reader turns the word links on: the Greek or Hebrew word behind a word of the Freedom Bible",
     "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
     "url": "https://huggingface.co/datasets/bcv-commons/part-alignments",
     "credit": "bcv-commons (part-alignments, made by anaf); MACULA Hebrew Linguistic Datasets, available at https://github.com/Clear-Bible/macula-hebrew/, and MACULA Greek, https://github.com/Clear-Bible/macula-greek/, Clear Bible, CC BY 4.0; STEPBible TAHOT and TAGNT, Tyndale House Cambridge, www.STEPBible.org, CC BY 4.0",
     "changes": "Joined with a second alignment (eflomal), the weaker links left out, grown to whole Japanese phrases, and renumbered to the Greek and Hebrew words shown here. Mark 1, Philemon, 2 John and 3 John have none."},
    {"id": "fraLSG", "name": "Louis Segond 1910 (eBible.org fraLSG), all 66 books",
     "used": "French text, the text the workspace opens on when its interface is in French. In the parallel panel and on its own, in its own folder (t/fra)",
     "license": "Public domain: \"This Bible is in the Public Domain. It is not copyrighted.\" (its details page, read 2026-12-17).",
     "license_url": "https://ebible.org/fraLSG/copyright.htm",
     "url": "https://ebible.org/details.php?id=fraLSG",
     "credit": "The Holy Bible in French, Louis Segond version of 1910, translation by Louis Segond. Official distribution: eBible.org (fraLSG_usfm.zip)",
     "changes": "None to the wording. Introductions, footnotes, cross references, section headings and psalm titles are not shown. No links from its words to the Greek or Hebrew exist."},
    {"id": "kjv", "name": "King James Version (KJV)", "used": "English text, in the parallel panel and on its own",
     "license": "Public domain (outside the United Kingdom, where Crown letters patent cover printing)", "license_url": "",
     "url": "https://github.com/seven1m/open-bibles",
     "credit": "King James Version, digitized by eBible.org and seven1m/open-bibles (eng-kjv.osis.xml, listed there as public domain)",
     "changes": "None to the wording. Notes and added-word markup are not shown."},
    {"id": "bsb-tables", "name": "Berean translation tables (bsb_tables.xlsx)",
     "used": "The word links of the BSB (each English word opens the Greek or Hebrew word it stands for), and Word Study rings and ledger",
     "license": "Public domain since 2023-04-30", "license_url": "https://berean.bible/terms.htm",
     "url": "https://bereanbible.com/bsb_tables.xlsx",
     "credit": "Berean Bible, dedicated to the public domain. Read through data/ows.sqlite (scripts/fetch_data.sh).",
     "changes": "Reduced to the English words aligned to each Greek and Hebrew word; their places in the verse added; renderings grouped by their main word."},
    {"id": "ult-ust", "name": "unfoldingWord Literal Text and Simplified Text (ULT, UST)",
     "used": "Word Study rings and ledger only. Kept in their own files (data/ws-sa), apart from everything else",
     "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
     "url": "https://git.door43.org/unfoldingWord",
     "credit": "unfoldingWord. Anything derived from the ULT or UST here is shared under CC BY-SA 4.0. Not an unfoldingWord product.",
     "changes": "Reduced to the English words aligned to each Greek word; renderings grouped by their main word."},
    {"id": "kougo-align", "name": "Kougo-yaku to Greek word links and Strong's concordance",
     "used": "Off until the reader turns it on. The Japanese rendering of each Greek word",
     "license": "Made by Open Scripture Systems from STEPBible TAGNT and the 1954 Kougo-yaku; not released under a licence and not for reuse.", "license_url": "",
     "url": "", "credit": "open-word-study draft, built on TAGNT and the 1954 Kougo-yaku",
     "changes": "", "unverified": True},
    {"id": "dockview", "name": "dockview-core 8.9.0", "used": "Tiles, tabs and saved layouts (code, not data)",
     "license": "MIT", "license_url": "https://github.com/dockview/dockview/blob/master/LICENCE.md",
     "url": "https://github.com/mathuo/dockview", "credit": "Copyright (c) 2021 mathuo", "changes": "None."},
]


def find(rel, env, fallback):
    for base in (ROOT / "data", Path(os.environ[env]) if os.environ.get(env) else None, fallback):
        if base and (base / rel).exists():
            return base / rel
    return None


def norm(word):
    """Greek word reduced to bare lower-case letters so editions can be compared."""
    s = unicodedata.normalize("NFD", word)
    s = "".join(c for c in s if unicodedata.category(c).startswith("L") and unicodedata.category(c) != "Lm").lower()
    return s.replace("ς", "σ")


def read_tagnt_full(data):
    """ref -> list of word rows in file order (the alignment's word numbers are positions in this list)."""
    verses = {}
    for name in ("tagnt-mat-jhn.txt", "tagnt-act-rev.txt"):
        for line in (data / "raw" / name).read_text(encoding="utf-8").splitlines():
            cols = line.split("\t")
            m = prep.LINE.match(cols[0]) if cols else None
            if not m or len(cols) < 6:
                continue
            book, ch, vs, num, typ = m.groups()
            ref = f"{book}.{int(ch)}.{int(vs)}"
            word = re.sub(r"\s*\(.*$", "", cols[1]).strip().strip("[]")
            strong, _, morph = cols[3].partition("=")
            lemma, _, lgloss = cols[4].partition("=")
            rows = verses.setdefault(ref, [])
            rows.append({"i": len(rows) + 1, "n": int(num), "w": word, "s": strong.strip(), "m": morph.strip(),
                         "l": lemma.strip(), "lg": lgloss.strip(), "g": cols[2].strip(),
                         "sbl": "SBL" in cols[5].split("+"), "t": typ, "ed": cols[5].strip()})
    return verses


RUBY = re.compile(r'<w\b[^>]*\bgloss="([^"]*)"[^>]*>(.*?)</w>', re.S)


def read_kougo_ruby(data):
    return read_osis(data / "raw" / "jpn-kougo" / "jpn-kougo.osis.xml")


def read_osis(path, ruby=True):
    """(OSIS id -> content, OSIS id -> the id whose verse holds its words).

    ruby=True (Japanese): content is [[text, reading or ""], ...], white space dropped, furigana kept.
    ruby=False (English): content is the verse as one string. Notes and titles are left out either way.
    Same verse walk as kougo_align_prep.read_kougo. A text may print a few verses together (Rom 1:9-10 in
    the 1954 Kougo-yaku); the words are filed under the first number and the second number points at it.
    """
    xml = path.read_text(encoding="utf-8")
    out, merged = {}, {}
    pos = 0
    while True:
        m = prep.VERSE_OPEN.search(xml, pos)
        if not m:
            break
        attrs = dict(prep.ATTR.findall(m.group(1)))
        pos = m.end()
        if "eID" in attrs:
            continue
        if "sID" in attrs:
            vid = attrs.get("osisID") or attrs["sID"]
            end = re.compile(r'<verse\s+eID="' + re.escape(attrs["sID"]) + r'"\s*/>').search(xml, pos)
        else:
            vid = attrs.get("osisID")
            end = re.compile(r"</verse>").search(xml, pos)
        if not vid or not end:
            continue
        body = xml[pos:end.start()]
        pos = end.end()
        body = re.sub(r"<title\b.*?</title>", "", body, flags=re.S)
        body = re.sub(r"<note\b.*?</note>", "", body, flags=re.S)
        ids = vid.split()
        if not ruby:
            text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", body))).strip()
            if text:
                out[ids[0]] = (out[ids[0]] + " " + text) if ids[0] in out else text
            for other in ids[1:]:
                merged[other] = ids[0]
            continue
        segs = []
        at = 0
        for r in RUBY.finditer(body):
            segs.append([body[at:r.start()], ""])
            segs.append([r.group(2), r.group(1)])
            at = r.end()
        segs.append([body[at:], ""])
        clean = []
        for text, reading in segs:
            text = re.sub(r"[ \t\r\n]+", "", re.sub(r"<[^>]+>", "", text))   # the text's own full-width spaces stay
            if text:
                clean.append([text, reading])
        out[ids[0]] = out.get(ids[0], []) + clean
        for other in ids[1:]:
            merged[other] = ids[0]
    return out, merged


def read_vpl(path):
    """eBible 'verse per line' text: 'JOH 3:16 For God so loved ...' -> {(USFM book, ch, verse): text}."""
    out = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^([A-Z0-9]{3}) (\d+):(\d+) ?(.*)$", line)
        if m and m.group(4).strip():
            out[(m.group(1), int(m.group(2)), int(m.group(3)))] = m.group(4).strip()
    return out


def read_denmo(path):
    """電網聖書, one file per book, Shift_JIS, lines 'ch:v text' -> {TAGNT-style ref: verse}. Missing: an empty dict."""
    out = {}
    if not path:
        return out
    for name, code in DENMO_BOOKS.items():
        f = path.parent / name
        for line in f.read_bytes().decode("shift_jis", "replace").splitlines():
            m = re.match(r"^(\d+):(\d+) (.*)$", line.strip())
            if m and m.group(3).strip():
                out[f"{code}.{int(m.group(1))}.{int(m.group(2))}"] = m.group(3).strip()
    return out


# Paragraph lines that are not verse text: titles, headings, speaker labels, psalm titles (as for the Freedom Bible)
USFM_NOT_TEXT = r"\\(id|ide|h|toc\d|mt\d|s\d?|r|ms\d?|mr|sp|d|cl|cp|rem)\b"


def usfm_verses(text, skip=(), cjk=False):
    """{(chapter, verse): text} of one USFM book, for a language that puts spaces between words. Footnotes and cross
    references are cut out without taking the space after them, and a paragraph or poetry break inside a verse becomes one
    space, so no two words run together. Runs of spaces become one. A verse that joins two numbers (\\v 19-20, often with a
    right-to-left mark before the hyphen) is filed under its first number; the second goes in the returned set of joins."""
    out, joins, ch, v = {}, {}, 0, None
    not_text = re.compile(USFM_NOT_TEXT[:-3] + "|" + "|".join(skip) + r")\b" if skip else USFM_NOT_TEXT)
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"\\c (\d+)", line)
        if m:
            ch, v = int(m.group(1)), None
            continue
        if not_text.match(line):
            continue
        parts = re.split(r"\\v (\d+)(?:[\u200e\u200f]?[-\u2010\u2011][\u200e\u200f]?(\d+))?\s?", line)
        for n, piece in enumerate(parts):
            if n % 3 == 1:  # a verse number
                if piece is None:
                    continue
                v = int(piece)
                if parts[n + 1]:
                    joins[(ch, v)] = int(parts[n + 1])
                out[(ch, v)] = ""
                continue
            if n % 3 == 2 or v is None:
                continue
            piece = re.sub(r"\\\+?w ([^|\\]*)\|[^\\]*\\\+?w\*", r"\1", piece)  # a word with its attributes (Strong's number, lemma): the word only
            piece = re.sub(r"\\f .*?\\f\*", "", piece)           # footnote, the space around it kept
            piece = re.sub(r"\\x .*?\\x\*", "", piece)           # cross reference
            piece = re.sub(r"^\\[a-z]+\d*\s?", "", piece)          # a paragraph or poetry marker at the line's start
            piece = re.sub(r"\\\+?[a-z]+\d*\*", "", piece)            # the end of a character style
            piece = re.sub(r"\\\+?[a-z]+\d*\s", "", piece)            # the start of a character style
            out[(ch, v)] += " " + piece
    done = {k: re.sub(r"\s+", " ", t).strip() for k, t in out.items() if t.strip()}
    if cjk:  # no space between two Chinese characters where a paragraph break fell inside a verse (the ideographic space U+3000 is text and stays)
        done = {k: re.sub(r"(?<=[\u3000-\u9fff\uff00-\uffef]) (?=[\u3000-\u9fff\uff00-\uffef])", "", t) for k, t in done.items()}
    return done, joins


def read_ebible_usfm(path, suffix, skip=(), ranges=None, cjk=False):
    """An eBible.org USFM folder, one file per book (NN-BOOK<suffix>.usfm) -> ({NT ref: verse}, {OT OSIS ref: verse}),
    read with usfm_verses(). `ranges` gets {ref: "19-20"} for each joined verse. Missing: two empty dicts."""
    nt, ot = {}, {}
    if not path:
        return nt, ot
    import workspace_books
    nt_codes = list(workspace_books.table()[0])
    files = [f for f in sorted(path.parent.glob("*%s.usfm" % suffix)) if f.name[3:6] in JPNM_OT + JPNM_NT]  # not an introduction
    assert len(files) == 66, len(files)
    for f in files:
        text = f.read_text(encoding="utf-8")
        bid = re.match(r"\\id (\w+)", text).group(1)
        key, out = (OT_ORDER_OSIS[JPNM_OT.index(bid)], ot) if bid in JPNM_OT else (nt_codes[JPNM_NT.index(bid)], nt)
        verses, joins = usfm_verses(text, skip, cjk)
        for (ch, v), words in verses.items():
            out[f"{key}.{ch}.{v}"] = words
        for (ch, v), last in joins.items():
            if ranges is not None:
                ranges[f"{key}.{ch}.{v}"] = f"{v}-{last}"
    return nt, ot


def read_jpnm(path):
    """The Freedom Bible, one USFM file per book -> ({NT ref: verse}, {OT OSIS ref: verse}). Missing: two empty dicts.
    Reads each book with the parser the Freedom Bible Review already uses (scripts/jpnm_review_table.py: footnotes and
    cross references cut out, headings, speaker labels and psalm titles dropped). Verses left empty are dropped."""
    nt, ot = {}, {}
    if not path:
        return nt, ot
    import workspace_books, jpnm_review_table
    nt_codes = list(workspace_books.table()[0])
    files = sorted(path.parent.glob("*jpnm.usfm"))
    assert len(files) == 66, len(files)
    for f in files:
        bid = re.match(r"\\id (\w+)", f.read_text(encoding="utf-8")).group(1)
        key, out = (OT_ORDER_OSIS[JPNM_OT.index(bid)], ot) if bid in JPNM_OT else (nt_codes[JPNM_NT.index(bid)], nt)
        verses, _notes = jpnm_review_table.jpnm(f)
        for (ch, v), words in verses.items():
            if words.strip():
                out[f"{key}.{ch}.{v}"] = words.strip()
    return nt, ot


# the book codes of the eBible VPL files, in canon order
USFM = "MAT MAR LUK JOH ACT ROM 1CO 2CO GAL EPH PHI COL 1TH 2TH 1TI 2TI TIT PHM HEB JAM 1PE 2PE 1JO 2JO 3JO JUD REV".split()


def read_sblgnt(stem):
    path = ROOT / "data" / "sources" / "sblgnt" / f"{stem}.txt"
    verses = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\S.*? (\d+):(\d+)\t(.*)$", line)
        if m:
            verses[(int(m.group(1)), int(m.group(2)))] = m.group(3).translate(SIGLA).strip()
    return verses


def close(a, b):
    """Two spellings of one form (movable nu, an elided final vowel: πᾶσι and πᾶσιν, ἀλλά and ἀλλ'), not two
    forms. Anything further apart is left unmatched, so the page never shows one word's parsing under another."""
    short, long = sorted((a, b), key=len)
    return a == b or (len(short) > 1 and len(long) - len(short) == 1 and long.startswith(short))


def match_sblgnt(tokens, rows, near=()):
    """For each SBLGNT token: (TAGNT row, ref of another verse or None), or None when nothing matches.

    Three passes, each only over what the last left: the rows TAGNT marks as SBL readings, then the other
    rows of the verse (the long ending of Mark carries no SBL mark), then the verses on either side, for the
    few places where the editions divide verses differently (Acts 13:38-39, 19:40-41). `near` is a list of
    (ref, rows). A word of another verse is taken only on an exact match.
    """
    a = [norm(t) for t in tokens]
    hit = [None] * len(tokens)
    used = set()

    def run(cands, ref, loose):
        left = [k for k in range(len(tokens)) if hit[k] is None and a[k]]
        cands = [r for r in cands if (ref, r["i"]) not in used]
        if not left or not cands:
            return
        b = [norm(r["w"]) for r in cands]
        ops = difflib.SequenceMatcher(None, [a[k] for k in left], b, autojunk=False).get_opcodes()
        for tag, i1, i2, j1, j2 in ops:
            if tag == "equal" or (loose and tag == "replace" and i2 - i1 == j2 - j1):
                for k in range(i2 - i1):
                    if tag == "equal" or close(a[left[i1 + k]], b[j1 + k]):
                        hit[left[i1 + k]] = (cands[j1 + k], ref)
                        used.add((ref, cands[j1 + k]["i"]))

    run([r for r in rows if r["sbl"]], None, True)
    run(rows, None, True)
    for ref, other in near:
        run(other, ref, False)
    return hit


def load_alignment(path):
    if not path or not path.exists():
        return {}
    return {json.loads(l)["ref"]: json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l}


def review_sheet(align_dir, tagnt, align, bsb_text):
    """50 links for a person to check: 35 drawn from all links, 15 from the article and particle queue."""
    rng = random.Random(20261117)
    flags = json.loads((align_dir / "flags.json").read_text(encoding="utf-8"))
    queue = {(r, j) for rows in flags.values() if isinstance(rows, list) for r, j in
             (x[:2] for x in rows if isinstance(x, list) and len(x) >= 2)}
    pool, queued = [], []
    for ref in sorted(align):
        for link in align[ref]["links"]:
            item = (ref, link)
            (queued if (ref, "…".join(link["ja"])) in queue else pool).append(item)
    first = rng.sample(pool, min(35, len(pool)))
    second = rng.sample(queued, min(15, len(queued)))
    rest = [x for x in pool if x not in first]
    more = rng.sample(rest, min(50 - len(first) - len(second), len(rest)))   # top up without repeating a link
    pick = [(r, l, "random") for r, l in first] + [(r, l, "queue (article or particle)") for r, l in second] + \
           [(r, l, "random") for r, l in more]
    data_out = ROOT / "data" / "kougo-align" / "review"
    data_out.mkdir(parents=True, exist_ok=True)
    path = data_out / "alignment-review-sample-50.csv"
    if path.exists():  # a person may be part way through it: never write over the sheet
        return f"{path} (kept as it is; delete it to draw a new one)"
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["no", "ref", "sample", "greek_words", "lemma", "strongs", "english_gloss",
                    "japanese_linked", "kougo_verse_with_link_marked", "greek_verse", "bsb_verse",
                    "verdict (ok / wrong / unsure)", "correct_japanese_if_wrong", "reviewer_note",
                    "reviewer_name", "date"])
        for n, (ref, link, kind) in enumerate(pick, 1):
            rows = {r["i"]: r for r in tagnt.get(ref, [])}
            words = [rows[i] for i in link["g"] if i in rows]
            ja = align[link.get("in", ref)]["ja"]   # the spans of a link into a neighbouring verse are in that verse
            marked, at = "", 0
            for a, b in sorted(link["spans"]):
                marked += ja[at:a] + "【" + ja[a:b] + "】"
                at = b
            marked += ja[at:]
            w.writerow([n, ref, kind,
                        " ".join(x["w"] for x in words), " ".join(x["l"] for x in words),
                        " ".join(link["s"]), " / ".join(x["g"] for x in words), " … ".join(link["ja"]),
                        marked, " ".join(r["w"].replace("¶", "") for r in tagnt.get(ref, [])), bsb_text.get(ref, ""),
                        "", "", "", "", ""])
    return path


RING_FREE = ("BSB", "TAGNT")   # public domain and CC BY 4.0
RING_SA = ("ULT", "UST")       # CC BY-SA 4.0: their own files, their own notice
BIG = 400                      # a word with more occurrences than this gets a file to itself


def shard(strong, n):
    return strong if n > BIG else strong[:3]


def read_renderings(db):
    """(book, ch, vs, TAGNT word number) -> {version: (english, sense key, normalized)} from data/ows.sqlite, or {}."""
    if not db.exists():
        return {}
    import sqlite3
    from ows.api import sense_key
    con = sqlite3.connect(str(db))
    out = {}
    for book, ch, vs, wn, version, english, norm in con.execute(
            "SELECT w.book, w.ch, w.vs, w.wn, r.version, r.english, r.norm FROM rendering r JOIN word w ON w.id = r.word_id"):
        out.setdefault((book, ch, vs, wn), {})[version] = (english.strip(), sense_key(norm), norm)
    return out


def ring(values, names):
    """One translation over a word's occurrences: distinct renderings, their sense labels, an index per occurrence.
    names: sense key -> the label to show (ows.api.sense_labels over every translation of the word)."""
    texts, at, x = [], {}, []
    for v in values:
        if v is None:
            x.append(-1)
            continue
        v = (v[0], names[v[1]])
        if v not in at:
            at[v] = len(texts)
            texts.append(v)
        x.append(at[v])
    labels = sorted({k for _, k in texts})
    return {"t": [t for t, _ in texts], "k": [labels.index(k) for _, k in texts], "l": labels, "x": x}


def write_word_study(occ, rend, ja_of, lex):
    """occ: Strong's -> [(book index, ch, verse, word id on the page, form, morph, TAGNT key)] in canon order."""
    from ows.api import sense_labels
    free, sa, drafts = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    by_label = defaultdict(Counter)
    for s, rows in occ.items():
        for row in rows:
            got = rend.get(row[6], {}).get("BSB")
            if got:
                by_label[got[1]][s] += 1
    for s, rows in occ.items():
        name = shard(s, len(rows))
        forms, fat, fx = [], {}, []
        for row in rows:
            f = (row[4], row[5])
            if f not in fat:
                fat[f] = len(forms)
                forms.append(list(f))
            fx.append(fat[f])
        names = sense_labels(got[2] for r in rows for v, got in rend.get(r[6], {}).items() if v in RING_FREE + RING_SA)
        entry = {"o": [[r[0], r[1], r[2], r[3]] for r in rows], "f": forms, "fx": fx,
                 "r": {v: ring([rend.get(r[6], {}).get(v) for r in rows], names) for v in RING_FREE}}
        main = Counter(rend.get(r[6], {}).get("BSB", (None, None))[1] for r in rows)
        main.pop(None, None)
        if main:
            top = main.most_common(1)[0][0]
            entry["same"] = [names[top], [[o, n] for o, n in by_label[top].most_common(12) if o != s and n >= 2][:6]]
        free[name][s] = entry
        sa[name][s] = {v: ring([rend.get(r[6], {}).get(v) for r in rows], names) for v in RING_SA}
        ja = [ja_of.get((r[6][0], r[6][1], r[6][2], r[7])) for r in rows]
        if any(ja):
            texts = sorted({j for j in ja if j and not j.startswith("\0")})
            drafts[name][s] = {"t": texts, "x": [texts.index(j) if j in texts else (-2 if j else -1) for j in ja]}
        lex[s]["w"] = name
    for name, entries in free.items():
        write(OUT / "ws" / f"{name}.json", entries)
    if rend:
        for name, entries in sa.items():
            write(OUT / "ws-sa" / f"{name}.json", {
                "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "credit": "Derived from the unfoldingWord Literal Text and Simplified Text, https://git.door43.org/unfoldingWord. "
                          "Changes: reduced to the English words aligned to each Greek word. Not an unfoldingWord product.",
                "words": entries})
    for name, entries in drafts.items() if ja_of else ():
        write(OUT / "ws-align" / f"{name}.json", {
            "status": "unverified", "note": "Machine draft. -2 marks a word shown as unlinked (article, particle, marked wrong).",
            "words": entries})


def write_macula(lex):
    """Who does what with each verb, from MACULA Greek (CC BY 4.0): for every verb lemma, the words most often its subject
    (frame A0) and its object (A1), counted over the New Testament. Written to data/mac/<bucket>.json, the same buckets
    as Word Study. The semantic domain fields (domain, ln: United Bible Societies, used with permission) are not read.
    Returns the number of verbs written, or 0 when the MACULA file is not here."""
    path = find("raw/macula/macula-greek-SBLGNT.tsv", "OWS_DATA", HOME_DATA)
    if not path:
        return 0
    rows, by_id = [], {}
    with open(path, encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        col = {k: n for n, k in enumerate(head)}
        for line in f:
            r = line.rstrip("\n").split("\t")
            if len(r) < len(head):
                continue
            by_id[r[col["xml:id"]]] = (r[col["lemma"]], r[col["strong"]])
            if r[col["frame"]]:
                rows.append((r[col["lemma"]], r[col["strong"]], r[col["frame"]]))
    keys_by_num = defaultdict(list)
    for k in lex:
        m = re.match(r"G(\d+)", k)
        if m:
            keys_by_num[int(m.group(1))].append(k)
    def key(lemma, num):
        ks = keys_by_num.get(int(num) if num.isdigit() else -1, [])
        same = [k for k in ks if lex[k]["l"] == lemma]
        return (same or ks or [None])[0]
    roles = defaultdict(lambda: {"s": Counter(), "o": Counter(), "n": 0})
    for lemma, num, frame in rows:
        k = key(lemma, num)
        if not k:
            continue
        roles[k]["n"] += 1
        for part in frame.split():
            name, _, ids = part.partition(":")
            slot = "s" if name == "A0" else "o" if name == "A1" else None
            if not slot:
                continue
            for i in ids.split(";"):
                w = by_id.get(i)
                if w:
                    roles[k][slot][key(*w) or w[0]] += 1
    out = defaultdict(dict)
    for k, r in roles.items():
        b = lex[k].get("w") or k[:3]
        out[b][k] = {"n": r["n"], "s": r["s"].most_common(8), "o": r["o"].most_common(8)}
    for b, d in out.items():
        write(OUT / "mac" / f"{b}.json", d)
    return len(roles)


MAC_BOOK = {"MAT": "Mat", "MRK": "Mrk", "LUK": "Luk", "JHN": "Jhn", "ACT": "Act", "ROM": "Rom", "1CO": "1Co", "2CO": "2Co", "GAL": "Gal",
            "EPH": "Eph", "PHP": "Php", "COL": "Col", "1TH": "1Th", "2TH": "2Th", "1TI": "1Ti", "2TI": "2Ti", "TIT": "Tit", "PHM": "Phm",
            "HEB": "Heb", "JAS": "Jas", "1PE": "1Pe", "2PE": "2Pe", "1JN": "1Jn", "2JN": "2Jn", "3JN": "3Jn", "JUD": "Jud", "REV": "Rev"}


WID = {}  # MACULA word id -> (book, chapter, verse, workspace word number), filled by write_macula_roles


def write_macula_roles():
    """Sentence parts for the Greek panel, from MACULA Greek (CC BY 4.0): the head word of each subject (A0), object (A1)
    and indirect object (A2) of a verb, the verbs, and the predicate words, written per chapter to data/role/<book>/<ch>.json
    as {verse: {word number in the workspace: part}}. Words are matched to the workspace's SBLGNT words in order, by their
    letters; a word that does not match is left without a part. Returns (words marked, words not matched)."""
    path = find("raw/macula/macula-greek-SBLGNT.tsv", "OWS_DATA", HOME_DATA)
    if not path:
        return (0, 0)
    import unicodedata
    def plain(t):
        t = unicodedata.normalize("NFD", t)
        return "".join(c for c in t if unicodedata.category(c)[0] == "L").lower().replace("ς", "σ")
    words, part = defaultdict(list), {}
    with open(path, encoding="utf-8") as f:
        head = f.readline().rstrip("\n").split("\t")
        col = {k: n for n, k in enumerate(head)}
        for line in f:
            r = line.rstrip("\n").split("\t")
            if len(r) < len(head):
                continue
            m = re.match(r"(\w+) (\d+):(\d+)!(\d+)", r[col["ref"]])
            if not m or m.group(1) not in MAC_BOOK:
                continue
            wid, role = r[col["xml:id"]], r[col["role"]]
            words[(MAC_BOOK[m.group(1)], int(m.group(2)), int(m.group(3)))].append((wid, plain(r[col["text"]])))
            if r[col["class"]] == "verb" and role in ("v", "vc", ""):
                part.setdefault(wid, "v")
            if role in ("p", "s", "o", "io", "o2"):
                part[wid] = {"o2": "o"}.get(role, role)
            for arg in r[col["frame"]].split():
                name, _, ids = arg.partition(":")
                tag = {"A0": "s", "A1": "o", "A2": "io"}.get(name)
                for i in ids.split(";") if tag else ():
                    part.setdefault(i, tag)
    marked = missed = 0
    out = defaultdict(dict)
    for (book, ch, v), ws in words.items():
        f = OUT / "t" / "grc" / book / f"{ch}.json"
        if not f.exists():
            continue
        if (book, ch) not in out:
            out[(book, ch)] = {"_v": {x["v"]: x["w"] for x in json.loads(f.read_text(encoding="utf-8"))["verses"]}}
        mine = [w for w in out[(book, ch)]["_v"].get(v, []) if w.get("i") and w["i"] < 1000]
        got, j = {}, 0
        for wid, txt in ws:
            k = j
            while k < len(mine) and plain(mine[k]["t"]) != txt and k < j + 3:
                k += 1
            if k < len(mine) and plain(mine[k]["t"]) == txt:
                WID[wid] = (book, ch, v, mine[k]["i"])
                if wid in part:
                    got[str(mine[k]["i"])] = part[wid]
                    marked += 1
                j = k + 1
            elif wid in part:
                missed += 1
        if got:
            out[(book, ch)][str(v)] = got
    for (book, ch), d in out.items():
        d.pop("_v")
        write(OUT / "role" / book / f"{ch}.json", d)
    return (marked, missed)


def write_macula_struct():
    """Clause outline for the Structure panel, from MACULA Greek's syntax trees (lowfat XML, CC BY 4.0). Text order is kept:
    each word carries the depth and kind of the clause it belongs to (a clause with a role, or one inside a phrase such as
    a relative or participle clause, is one deeper), and a new line starts where the clause changes. A conjunction goes
    with the word after it. Written per chapter to data/struct/<book>/<ch>.json as [{v, d, r, w: [[v, i] or text]}].
    Needs write_macula_roles first (its word matching). Returns the number of lines."""
    top = find("raw/macula/lowfat/04-john.xml", "OWS_DATA", HOME_DATA)
    if not top or not WID:
        return 0
    import xml.etree.ElementTree as ET
    XID = "{http://www.w3.org/XML/1998/namespace}id"
    def has_verb(c):
        return c.get("predication") == "elided" or any(w.get("class") == "verb" for w in c.iter("w"))
    def outline(sentence):
        tag = {}
        def bare(e):  # clauses with no role directly under e, or under a group with no class (coordination)
            n = 0
            for c in e:
                if c.tag == "wg" and c.get("class") == "cl" and has_verb(c) and not c.get("role"):
                    n += 1
                elif c.tag == "wg" and not c.get("class"):
                    n += bare(c)
            return n
        def walk(el, cid, depth, role, inphrase, coord):
            for c in el:
                if c.tag == "w":
                    tag[c] = [cid, depth, role, c]
                elif c.tag == "wg" and c.get("class") == "cl" and has_verb(c):
                    r = c.get("role") or ""
                    sub = bool(r or inphrase)
                    # a clause with a job, or inside a phrase (relative, participle): one deeper, its own line.
                    # Two or more clauses side by side: each its own line, same depth. A lone wrapped clause: same line.
                    own = sub or coord
                    walk(c, id(c) if own else cid, depth + (1 if sub else 0), (r or "mod") if sub else role, False, bare(c) > 1)
                elif c.tag == "wg":
                    walk(c, cid, depth, role, inphrase or c.get("class") not in (None, "cl"), coord)
        walk(sentence, 0, 0, "", False, bare(sentence) > 1)
        ws = sorted(tag.values(), key=lambda t: t[3].get(XID))
        for n in range(len(ws) - 2, -1, -1):  # a conjunction (also a postpositive one) or an article goes with the word after it
            if ws[n][3].get("class") in ("conj", "det"):
                ws[n][:3] = ws[n + 1][:3]
        lines = []
        for cid, d, r, w in ws:
            if lines and lines[-1][0] == cid:
                lines[-1][3].append(w)
            else:
                lines.append([cid, d, r, [w]])
        return lines
    out = defaultdict(list)
    count = 0
    for f in sorted(top.parent.glob("*.xml")):
        for sentence in ET.parse(f).getroot().iter("sentence"):
            for _, d, r, ws in outline(sentence):
                first = next((WID[w.get(XID)] for w in ws if w.get(XID) in WID), None)  # the line's place: its first matched word
                if not first:
                    continue
                book, ch, v, _ = first
                items = []
                for w in ws:
                    m = WID.get(w.get(XID))
                    items.append([m[2], m[3]] if m and m[0] == book and m[1] == ch else (w.text or ""))
                out[(book, ch)].append({"v": v, "d": d, "r": r, "w": items})
                count += 1
    for (book, ch), lines in out.items():
        write(OUT / "struct" / book / f"{ch}.json", lines)
    return count


OT_ORDER_OSIS = [b[1] for b in __import__("workspace_books").OT_BOOKS]
OT_USFM = ("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SOL ISA JER LAM EZE DAN "
           "HOS JOE AMO OBA JON MIC NAH HAB ZEP HAG ZEC MAL").split()  # the WEB file's codes, in OT_BOOKS order


def read_tahot(paths):
    """STEPBible TAHOT (CC BY 4.0): (book, ch, v) -> [{t, x, g, s, m}] in the English (KJV) numbering the file gives first
    (a Psalm title is verse 0). The read form is kept: rows marked L (Leningrad) or Q (qere); X and R rows are left out."""
    out = defaultdict(list)
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = line.rstrip("\n").split("\t")
                m = re.match(r"(\w{3})\.(\d+)\.(\d+)(?:\([\d.]+\))?#(\d+)=(\S+)", r[0]) if len(r) > 8 else None
                if not m or m.group(5)[0] not in "LQ":
                    continue
                strong = re.search(r"\{(H\d+[A-Za-z]?)\}", r[4])
                out[(m.group(1), int(m.group(2)), int(m.group(3)))].append(
                    {"t": r[1].replace("/", "").replace("\\", ""), "x": r[2].replace("/", ""), "g": r[3].replace("/", "").strip(),
                     "s": strong.group(1) if strong else r[4].split("/")[-1], "m": r[5]})
    return out


def write_ot(texts, plain_ot, rubied_ot, stats):
    """The Old Testament: every text that has it, and the Hebrew (TAHOT). Verse keys are the KJV numbering all of them
    share. Returns the book table entries {code: meta}, in order."""
    import workspace_books
    _, nt_alias = workspace_books.table()
    ot_books, ot_alias = workspace_books.ot_table(set(nt_alias))
    tahot = read_tahot(sorted(find("raw/tahot/tahot-Gen-Deu.txt", "OWS_DATA", HOME_DATA).parent.glob("tahot-*.txt")))
    for code, b in ot_books.items():
        content = {tid: {} for tid in list(plain_ot) + list(rubied_ot)}
        for tid, verses in list(plain_ot.items()) + list(rubied_ot.items()):
            for vid, text in verses.items():
                if vid.startswith(b["osis"] + "."):
                    m = re.match(r"[^.]+\.(\d+)\.(\d+)", vid)  # a part of a verse (Gen.3.3!b) joins its verse
                    if not m:
                        continue
                    k = (int(m.group(1)), int(m.group(2)))
                    if k in content[tid]:
                        content[tid][k] = content[tid][k] + text if isinstance(text, list) else content[tid][k] + " " + text
                    else:
                        content[tid][k] = text
        heb = {(c, v): ws for (bk, c, v), ws in tahot.items() if bk == code}
        every = [k for verses in content.values() for k in verses] + list(heb)
        chapters = sorted({c for c, _ in every})
        assert chapters == list(range(1, len(chapters) + 1)), code
        b["chapters"], b["verses"] = len(chapters), {}
        for ch in chapters:
            b["verses"][str(ch)] = max(v for c, v in every if c == ch)
            write(OUT / "t" / "hbo" / code / f"{ch}.json",
                  {"text": "hbo", "book": code, "chapter": ch,
                   "verses": [{"v": v, "w": [dict(w, n=n + 1) for n, w in enumerate(heb[(c, v)])]} for c, v in sorted(heb) if c == ch]})
            stats["texts"]["hbo"] = stats["texts"].get("hbo", 0) + sum(1 for c, _ in heb if c == ch)
            for tid, verses in content.items():
                got = {str(v): verses[(c, v)] for c, v in sorted(verses) if c == ch}
                if got:
                    stats["texts"][tid] += len(got)
                    write(OUT / "t" / tid / code / f"{ch}.json", {"text": tid, "book": code, "chapter": ch, "v": got, "lab": {}})
    stats["hebrew_lemmas"] = write_hebrew_study(tahot, ot_books)
    return ot_books, ot_alias


def write_hebrew_study(tahot, ot_books):
    """Hebrew word study data from TAHOT and TBESH (both STEPBible, CC BY 4.0): hx/<H00>.json holds, per extended
    Strong's number, the lemma, transliteration, gloss, the brief lexicon entry (HTML), the count and the count per book;
    hw/<H00>.json holds every place it occurs as [book, chapter, verse, word]. Returns the number of entries."""
    tb_path = find("raw/lexicon/tbesh.txt", "OWS_DATA", HOME_DATA)
    tbesh = {}
    raw = {}
    if tb_path:
        tbesh = resources.read_tbesg(tb_path, "H")
        for line in tb_path.read_text(encoding="utf-8-sig").splitlines():
            cols = line.split("\t")
            if len(cols) >= 8 and re.match(r"^H\d{4}", cols[0]):
                raw[cols[1].split("=")[0].strip()] = (cols[3].strip(), cols[4].strip())
    occ, count, per = defaultdict(list), Counter(), defaultdict(Counter)
    gloss = {}
    for (bk, c, v), ws in tahot.items():
        if bk not in ot_books:
            continue
        for n, w in enumerate(ws, 1):
            s = w["s"]
            if not re.match(r"^H\d{4}", s):
                continue
            occ[s].append([bk, c, v, n])
            count[s] += 1
            per[s][bk] += 1
            gloss.setdefault(s, w["g"])
    hx, hw = defaultdict(dict), defaultdict(dict)
    for s in count:
        lemma, translit = raw.get(s, ("", ""))
        g, html_entry = tbesh.get(s, (gloss.get(s, ""), ""))
        hx[s[:3]][s] = {"l": lemma, "x": translit, "g": g or gloss.get(s, ""), "d": html_entry, "n": count[s],
                        "bk": dict(per[s])}
        hw[s[:3]][s] = occ[s]
    for b, d in hx.items():
        write(OUT / "hx" / f"{b}.json", d)
    # a small index for Hebrew search: [number, lemma, transliteration, gloss, count], most used first
    write(OUT / "hidx.json", sorted(([s, e["l"], e["x"], e["g"], e["n"]] for d in hx.values() for s, e in d.items()), key=lambda r: -r[4]))
    for b, d in hw.items():
        write(OUT / "hw" / f"{b}.json", d)
    return len(count)


def write(path, obj, indent=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":")),
                    encoding="utf-8")


def vkey(ref):
    return tuple(int(x) for x in ref.split(".")[1:])


def main():
    tag_dir = find("raw/tagnt-mat-jhn.txt", "OWS_DATA", HOME_DATA)
    if not tag_dir:
        sys.exit("TAGNT not found. Run scripts/fetch_data.sh or set OWS_DATA to a data/ folder.")
    data = tag_dir.parent.parent
    bsb_path = Path(os.environ.get("OWS_BSB", "")) if os.environ.get("OWS_BSB") else HOME_BSB
    tagnt = read_tagnt_full(data)
    kougo, kougo_merged = read_kougo_ruby(data)
    extra = find("raw/open-bibles/jpn-bungo.osis.xml", "OWS_DATA", HOME_DATA)
    web_path = find("raw/engwebp/vpl/engwebp_vpl.txt", "OWS_DATA", HOME_DATA)
    if not extra or not web_path:
        sys.exit("WEB, KJV or Bungo-yaku not found. Run scripts/fetch_data.sh (it fetches them into data/raw).")
    bungo, bungo_merged = read_osis(extra)
    kjv_osis, kjv_merged = read_osis(extra.parent / "eng-kjv.osis.xml", ruby=False)
    web_vpl = read_vpl(web_path)
    denmo = read_denmo(find("raw/denmo/olb/Joh", "OWS_DATA", HOME_DATA))
    jpnm, jpnm_ot = read_jpnm(find("raw/jpnm/usfm/73-JHNjpnm.usfm", "OWS_DATA", HOME_DATA))
    if not jpnm:  # a build without the file leaves the text out rather than show empty panels
        TEXTS.pop("jpnm")
    # \\qa: the Hebrew letters over the stanzas of Psalm 119, not verse text
    urd_ranges = {}
    urd, urd_ot = read_ebible_usfm(find("raw/urdoucv/usfm/49-JHNurdoucv.usfm", "OWS_DATA", HOME_DATA), "urdoucv", skip=("qa",), ranges=urd_ranges)
    if not urd:
        TEXTS.pop("urd")
    for ref, label in urd_ranges.items():  # a joined verse keeps its own label; the number it joins points to it
        book, ch, _ = ref.split(".")
        first, last = (int(x) for x in label.split("-"))
        RENUMBER["urd"][ref] = (ref, f"{ch}:{label}")
        for v in range(first + 1, last + 1):
            POINTERS["urd"][f"{book}.{ch}.{v}"] = f"{ch}:{label}"
    print("Urdu: %d NT and %d OT verses, %d joined verses" % (len(urd), len(urd_ot), len(urd_ranges)))
    ebible = {}                       # text id -> ({NT ref: verse}, {OT ref: verse}) of the texts read from an eBible.org folder
    for tid, (first, cjk) in EBIBLE.items():
        joins, folder = {}, TEXTS[tid]["source"]
        got, got_ot = read_ebible_usfm(find(f"raw/{folder}/usfm/{first}{folder}.usfm", "OWS_DATA", HOME_DATA), folder, ranges=joins, cjk=cjk)
        if got:
            ebible[tid] = (got, got_ot)
        else:  # a build without the file leaves the text out
            TEXTS.pop(tid)
        for ref, label in joins.items():  # a joined verse keeps its own label; the number it joins points to it
            book, ch, _ = ref.split(".")
            first_v, last = (int(x) for x in label.split("-"))
            RENUMBER[tid][ref] = (ref, f"{ch}:{label}")
            for v in range(first_v + 1, last + 1):
                POINTERS[tid][f"{book}.{ch}.{v}"] = f"{ch}:{label}"
        print(f"{tid}: {len(got)} NT and {len(got_ot)} OT verses, {len(joins)} joined verses")
    # The draft alignment is looked for on its own: it lives only where the alignment lane left it.
    align_path = find("kougo-align/kougo-nt-alignment.jsonl", "OWS_DATA", HOME_DATA)
    align_dir = align_path.parent if align_path else None
    align = load_alignment(align_path)
    # The draft is written into the page's data only when asked for by name, so a plain build can be served
    # anywhere and holds no alignment file at all. scripts/workspace.sh asks for it, for this machine only.
    with_draft = "--draft-alignment" in sys.argv and bool(align)
    queue = set()
    if align_dir and (align_dir / "flags.json").exists():
        flags = json.loads((align_dir / "flags.json").read_text(encoding="utf-8"))
        queue = {(x[0], x[1]) for rows in flags.values() if isinstance(rows, list) for x in rows
                 if isinstance(x, list) and len(x) >= 2}
    verdicts = read_verdicts(ROOT / "data" / "kougo-align" / "review")
    rend = defaultdict(Counter)       # Strong's -> Japanese rendering -> count, over the links shown
    rend_refs = defaultdict(lambda: defaultdict(list))
    held = Counter()                  # Strong's -> words shown as unlinked

    books, alias = workspace_books.table()
    na_count = Counter(r["s"] for rows in tagnt.values() for r in rows if "N" in r["t"] or "n" in r["t"])
    bsb_text = {}
    bsb_books = json.loads(bsb_path.read_text(encoding="utf-8"))["books"]
    for n, code in enumerate(books):  # the 27 NT books follow the 39 OT books, same order
        name = bsb_books[39 + n]["name"]
        want = books[code]["en"].replace("1 ", "I ").replace("2 ", "II ").replace("3 ", "III ")
        assert name == want or (code == "Rev" and name.startswith("Revelation")), f"BSB.json book {39 + n} is {name}, not {want}"
        for ch in bsb_books[39 + n]["chapters"]:
            for v in ch["verses"]:
                if v["text"].strip():
                    bsb_text[f"{code}.{ch['chapter']}.{v['verse']}"] = v["text"].strip()

    lex, lex_align, morph, notes = {}, {}, {}, {}
    occ = defaultdict(list)
    ja_of = {}                        # (book, ch, verse, word number) -> Japanese of the link shown, or "\0" + why unlinked
    stats = {"sblgnt_tokens": 0, "sblgnt_matched": 0, "from_next_verse": 0, "tagnt_only_verses": 0,
             "ja_mismatch": 0, "links": 0, "verses": 0, "books": {},
             "review": {"m": 0, "q": 0, "ok": 0, "un": 0, "a": 0, "p": 0, "w": 0}}

    plain = {"bsb": bsb_text, "web": {}, "kjv": {}, "denmo": denmo}     # text id -> {TAGNT-style ref: verse}
    if jpnm:
        plain["jpnm"] = jpnm
    if urd:
        plain["urd"] = urd
    plain.update({tid: got for tid, (got, _) in ebible.items()})
    for n, code in enumerate(books):
        osis = books[code]["osis"]
        for (b, c, v), text in web_vpl.items():
            if b == USFM[n]:
                plain["web"][f"{code}.{c}.{v}"] = text
        for vid, text in kjv_osis.items():
            if vid.startswith(osis + "."):
                plain["kjv"][code + "." + vid.split(".", 1)[1]] = text
    rubied = {"kougo": (kougo, kougo_merged), "bungo": (bungo, bungo_merged)}
    for tid in TEXTS:
        stats.setdefault("texts", {})[tid] = 0

    if OUT.exists():  # a clean build: no file of an older layout is left behind
        import shutil
        shutil.rmtree(OUT)
    def note(text, ref, where):
        notes.setdefault(ref, {})[text] = where

    def word(tok, r, code, c, v, refs, other=None):
        s = r["s"]
        e = lex.setdefault(s, {"l": r["l"], "g": r["lg"], "na": na_count[s], "n": 0, "bk": {}, "f": set()})
        e["n"] += 1
        e["bk"][code] = e["bk"].get(code, 0) + 1
        e["f"].add(r["m"])
        morph.setdefault(r["m"], {k: x for k, x in parse_morph(r["m"]).items() if k != "code"})
        refs[s].append(f"{c}:{v}")
        w = {"t": tok, "i": r["i"], "s": s, "m": r["m"], "g": r["g"]}
        tc, tv = (int(x) for x in other.split(":")) if other else (c, v)
        if other:  # a word TAGNT numbers in the next or the last verse: no alignment link can point at it
            w["i"] = 1000 + r["i"]
            w["x"] = other
        occ[s].append((books[code]["order"], c, v, w["i"], tok.strip(".,;·:()⟦⟧¶\u2014").strip(), r["m"],
                       (code, tc, tv, r["n"]), None if other else r["i"]))
        return w

    for code, b in books.items():
        osis = b["osis"]
        sbl = read_sblgnt(osis)
        order = sorted((r for r in tagnt if r.startswith(code + ".")), key=vkey)
        at = {r: n for n, r in enumerate(order)}
        refs = defaultdict(list)
        grc, taken = {}, Counter()
        bstat = {"tokens": 0, "matched": 0}
        for (c, v) in sorted(sbl):
            ref = f"{code}.{c}.{v}"
            tokens = sbl[(c, v)].split()
            n = at.get(ref)
            near = [] if n is None else [(order[k], tagnt[order[k]]) for k in (n + 1, n - 1) if 0 <= k < len(order)]
            hit = match_sblgnt(tokens, tagnt.get(ref, []), near)
            words = []
            for tok, h in zip(tokens, hit):
                if not h:
                    words.append({"t": tok})
                    continue
                r, other = h
                if other:
                    taken[other] += 1
                    stats["from_next_verse"] += 1
                words.append(word(tok, r, code, c, v, refs, other and ":".join(other.split(".")[1:])))
            bstat["tokens"] += len(tokens)
            bstat["matched"] += sum(1 for h in hit if h)
            grc[(c, v)] = {"v": v, "w": words}
        # verses the SBLGNT does not print: point at the verse that holds the words, or give TAGNT's Greek
        for ref in order:
            c, v = vkey(ref)
            if (c, v) in grc:
                continue
            rows = tagnt[ref]
            if taken[ref] * 2 >= len(rows):
                holder = next((k for k in (at[ref] - 1, at[ref] + 1) if 0 <= k < len(order)
                               and any(w.get("x") == f"{c}:{v}" for w in grc.get(vkey(order[k]), {"w": []})["w"])), None)
                if holder is not None:
                    note("grc", ref, ":".join(order[holder].split(".")[1:]))
                continue
            eds = Counter(r["ed"] for r in rows).most_common(1)[0][0]
            grc[(c, v)] = {"v": v, "w": [word(r["w"].replace("¶", ""), r, code, c, v, refs) for r in rows],
                           "src": "tagnt", "ed": eds}
            stats["tagnt_only_verses"] += 1

        content, labels = {"grc": grc}, {}             # text id -> {(ch, verse): content}
        for tid, (verses, merged) in rubied.items():
            content[tid], labels[tid] = {}, {}
            for vid, segs in verses.items():
                if not vid.startswith(osis + "."):
                    continue
                ref = code + "." + vid.split(".", 1)[1]
                to, label = RENUMBER.get(tid, {}).get(ref, (ref, None))
                k = vkey(to)
                content[tid][k] = content[tid].get(k, []) + segs
                if label:
                    labels[tid][k] = label
            for vid, first in merged.items():
                if vid.startswith(osis + "."):
                    note(tid, code + "." + vid.split(".", 1)[1], ":".join(first.split(".")[1:]))
        for tid, verses in plain.items():
            content[tid], labels[tid] = {}, {}
            for ref, text in verses.items():
                if not ref.startswith(code + "."):
                    continue
                to, label = RENUMBER.get(tid, {}).get(ref, (ref, None))
                k = vkey(to)
                content[tid][k] = (content[tid][k] + " " + text) if k in content[tid] else text
                if label:
                    labels[tid][k] = label
        for tid, where in POINTERS.items():
            for ref, target in where.items():
                if ref.startswith(code + ".") and vkey(ref) not in content[tid]:
                    note(tid, ref, target)
        ja = content["kougo"]
        every = [k for verses in content.values() for k in verses]

        chapters = sorted({c for c, _ in every})
        meta = {"en": b["en"], "ja": b["ja"], "short": b["short"], "chapters": len(chapters), "verses": {}}
        assert chapters == list(range(1, len(chapters) + 1)), code
        for ch in chapters:
            last = max(v for c, v in every if c == ch)
            meta["verses"][str(ch)] = last
            write(OUT / "t" / "grc" / code / f"{ch}.json",
                  {"text": "grc", "book": code, "chapter": ch, "verses": [grc[k] for k in sorted(grc) if k[0] == ch]})
            for tid in TEXTS:
                if tid == "grc":
                    continue
                verses = {str(v): content[tid][(c, v)] for c, v in sorted(content[tid]) if c == ch}
                stats["texts"][tid] += len(verses)
                write(OUT / "t" / tid / code / f"{ch}.json",
                      {"text": tid, "book": code, "chapter": ch, "v": verses,
                       "lab": {str(v): labels[tid][(c, v)] for c, v in sorted(labels[tid]) if c == ch}})
            links_out, un_out, count = {}, {}, Counter()
            for v in range(1, last + 1) if with_draft else ():
                ref = f"{code}.{ch}.{v}"
                a = align.get(ref)
                if not a:
                    continue
                shown_text = "".join(s[0] for s in ja.get((ch, v), []))
                if a["ja"] != shown_text.replace("\u3000", ""):
                    stats["ja_mismatch"] += 1
                    continue
                shown, un = shown_links(ref, a, queue, verdicts)
                if "\u3000" in shown_text:  # spans were measured without the full-width spaces the page keeps
                    at = [k for k, c in enumerate(shown_text) if c != "\u3000"] + [len(shown_text)]
                    for l in shown:
                        l["sp"] = [[at[a0], at[b0 - 1] + 1] for a0, b0 in l["sp"]]
                by_i = {r["i"]: r["s"] for r in tagnt.get(ref, [])}
                for l in shown:
                    count[l.get("st", "m")] += 1
                    text = "…".join(l.pop("ja"))
                    for i in l["g"]:
                        ja_of[(code, ch, v, i)] = text
                    for strong in l["s"]:
                        rend[strong][text] += 1
                        if len(rend_refs[strong][text]) < 8:
                            rend_refs[strong][text].append(f"{b['en']} {ch}:{v}")
                for i, why in un.items():
                    ja_of[(code, ch, v, i)] = "\0" + why
                    count[why] += 1
                    held[by_i.get(i, "")] += 1
                if shown:
                    links_out[str(v)] = shown
                if un:
                    un_out[str(v)] = {str(i): why for i, why in sorted(un.items())}
                stats["links"] += len(shown)
            for k, n in count.items():
                stats["review"][k] += n
            if with_draft:
                write(OUT / "align" / code / f"{ch}.json",
                      {"status": "unverified", "note": "Machine draft. No person has checked these links unless a link says so.",
                       "verses": links_out, "u": un_out, "count": dict(count)})
            stats["verses"] += last
        write(OUT / "refs" / f"{code}.json", refs)
        books[code] = meta
        stats["books"][code] = bstat
        stats["sblgnt_tokens"] += bstat["tokens"]
        stats["sblgnt_matched"] += bstat["matched"]

    for s, e in lex.items():
        e["f"] = sorted(e["f"])
    for s in set(rend) | set(held):
        if not s:
            continue
        top = rend[s].most_common(25)
        lex_align[s] = {"linked": sum(rend[s].values()), "held": held[s],
                        "r": [{"ja": ja, "n": n, "refs": rend_refs[s][ja]} for ja, n in top]}
    rend = read_renderings(data / "ows.sqlite")
    write_word_study(occ, rend, ja_of, lex)
    mac_n = write_macula(lex)
    role_n = write_macula_roles()
    print('MACULA sentence parts: marked', role_n[0], 'not matched', role_n[1])
    print('MACULA structure lines:', write_macula_struct())
    print('MACULA verbs:', mac_n)
    left_out = {folder for tid, folder in EBIBLE_FOLDER.items() if tid not in ebible}
    sources = [x for x in SOURCES if (with_draft or not x.get("unverified")) and (x["id"] != "jpnm" or "jpnm" in TEXTS) and (x["id"] != "urdoucv" or "urd" in TEXTS) and (x["id"] not in left_out)]
    if mac_n:
        sources.append({"id": "macula", "name": "MACULA Greek Linguistic Datasets (SBLGNT)", "used": "Who does what: sentence parts under the Greek words, the usual subjects and objects of each verb (Word use panel), and the clause outline of the Structure panel",
                        "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/", "url": "https://github.com/Clear-Bible/macula-greek",
                        "credit": "MACULA Greek Linguistic Datasets, available at https://github.com/Clear-Bible/macula-greek/",
                        "changes": "Counted subjects (A0) and objects (A1) per verb lemma; the semantic domain fields (UBS, used with permission) are not used."})
    order = list(books)
    lexicons, commentaries = {}, {}
    as_path = find("raw/lexicon/abbott-smith.tei.xml", "OWS_DATA", HOME_DATA)
    if as_path:
        osis_codes, _ = workspace_books.table()
        abbott = resources.AbbottSmith(as_path, {b["osis"]: code for code, b in osis_codes.items()})
        tb_path = as_path.parent / "tbesg.txt"
        tbesg = resources.read_tbesg(tb_path) if tb_path.exists() else {}
        shards, stats["lexicon"] = resources.lexicon_shards(lex, abbott, tbesg, set(order))
        for name, entries in shards.items():
            write(OUT / "lx" / f"{name}.json", entries)
        lexicons = {k: v for k, v in resources.LEXICONS.items() if stats["lexicon"][k]}
    com_dir = find("raw/commentary", "OWS_DATA", HOME_DATA)
    stats["commentary"] = {}
    for work, info in resources.COMMENTARIES.items():
        if not com_dir or not (com_dir / work).exists():
            continue
        have = 0
        for n, code in enumerate(order):
            for ch in range(1, books[code]["chapters"] + 1):
                got = resources.commentary_chapter(com_dir, work, n, ch) or {"intro": [], "v": []}
                have += bool(got["v"] or got["intro"])
                write(OUT / "c" / work / code / f"{ch}.json", got)
        if have:
            commentaries[work] = info
            stats["commentary"][work] = have
    used = {x["source"] for x in list(lexicons.values()) + list(commentaries.values())}
    sources += [x for x in resources.SOURCES if x["id"] in used]
    write(OUT / "lex.json", lex)
    write(OUT / "morph.json", morph)
    if with_draft:
        write(OUT / "lex.align.json", {"status": "unverified", "note": "Machine draft. No person has checked these renderings.",
                                       "particles": sorted(PARTICLE_ONLY), "strongs": lex_align})
    for src in sources:
        blob = json.dumps(src, ensure_ascii=False)
        assert not any(bad in blob for bad in NOT_FREE), f"not-free text named in sources: {src['id']}"
    # a text that covers only some books says which, so the page can say so instead of showing an empty chapter
    TEXTS["denmo"]["books"] = sorted({r.split(".")[0] for r in denmo}, key=list(books).index)
    nt_order = list(books)
    # The Old Testament (Logos build list item 11): the Hebrew and every text that has it. The Kougo-yaku's Old
    # Testament is written here like the rest; the public site leaves it out until Kentaro says yes (card 29).
    web_ot = {f"{OT_ORDER_OSIS[n]}.{c}.{v}": t for (bk, c, v), t in web_vpl.items() if bk in OT_USFM for n in [OT_USFM.index(bk)]}
    bsb_ot = {}
    for n, bk in enumerate(bsb_books[:39]):
        for chap in bk["chapters"]:
            for v in chap["verses"]:
                if v["text"].strip():
                    bsb_ot[f"{OT_ORDER_OSIS[n]}.{chap['chapter']}.{v['verse']}"] = v["text"].strip()
    ot_books, ot_alias = write_ot(TEXTS, dict({"bsb": bsb_ot, "web": web_ot, "kjv": kjv_osis}, **({"jpnm": jpnm_ot} if jpnm else {}), **({"urd": urd_ot} if urd else {}), **{tid: got for tid, (_, got) in ebible.items()}),
                                  {"kougo": kougo, "bungo": bungo}, stats)
    sources.append({"id": "tahot", "name": "STEPBible TAHOT (Translators Amalgamated Hebrew OT)",
                    "used": "Hebrew text of the Old Testament with transliteration, English glosses, Strong's numbers and morphology (Hebrew panel)",
                    "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
                    "url": "https://github.com/STEPBible/STEPBible-Data",
                    "credit": "STEP Bible, Tyndale House Cambridge, STEPBible.org",
                    "changes": "The read form kept (Leningrad text, qere where marked); verse numbers as the English Bibles number them."})
    sources.append({"id": "tbesh", "name": "STEPBible TBESH (Translators Brief lexicon of Extended Strongs for Hebrew)",
                    "used": "The brief lexicon entry in Hebrew Word Study",
                    "license": "CC BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
                    "url": "https://github.com/STEPBible/STEPBible-Data",
                    "credit": "STEP Bible, Tyndale House Cambridge, STEPBible.org; based on the abridged BDB by Online Bible",
                    "changes": "Entries shown as given; links to verses kept."})
    TEXTS["hbo"] = {"short": "ヘブライ語", "en": "Hebrew (TAHOT)", "ja": "ヘブライ語（TAHOT）", "lang": "hbo", "kind": "hebrew", "source": "tahot",
                    "books": list(ot_books)}
    TEXTS["grc"]["books"] = nt_order
    # Which texts have word links, where their files are, and which original they point at. The page reads only this.
    if with_draft:
        TEXTS["kougo"]["links"] = {"path": "align/", "to": ["grc"]}
    for tid in ["bsb", "jpnm", *text_links.TEXTS]:   # the BSB's come from its publisher (scripts/bsb_links.py), the Freedom Bible's from scripts/jpnm_links.py
        if tid not in TEXTS:
            continue
        n, stale = text_links.write_chapters(tid, OUT, write)
        stats.setdefault("text_links", {})[tid] = n
        print("word links of", tid + ":", n, "links;", stale, "verses changed since the links were made and show none")
        if n:
            TEXTS[tid]["links"] = {"path": f"links/{tid}/", "to": ["grc", "hbo"]}
            if none := text_links.without(tid, OUT):
                TEXTS[tid]["links"]["none"] = none
    books = dict(ot_books, **books)
    alias = dict(ot_alias, **alias)
    manifest = {"order": list(ot_books) + nt_order, "books": books, "texts": TEXTS,
                "rings": {"free": list(RING_FREE), "sa": list(RING_SA) if rend else [], "draft": "口語訳" if ja_of else ""}, "alias": alias, "notes": notes, "sources": sources, "stats": stats,
                "lexicons": lexicons, "commentaries": commentaries,
                "alignment": {"status": "unverified", "present": with_draft, "default": "off"}}
    write(OUT / "manifest.json", manifest, indent=1)
    tipnr = find("raw/tipnr/tipnr.txt", "OWS_DATA", HOME_DATA)
    if tipnr:                         # People and places, and the names of a verse in the Passage guide
        stats["people"] = workspace_people.build(OUT, tipnr, write)
        manifest["who"] = True
        workspace_people.add_sources(manifest)
        write(OUT / "manifest.json", manifest, indent=1)
    macula = find("raw/macula/macula-greek-SBLGNT.tsv", "OWS_DATA", HOME_DATA)
    if macula and WID:                # Find by grammar: after the people, whose other names it takes
        stats["gram"] = workspace_gram.build(OUT, macula, WID, write)
        manifest["gram"] = True
        write(OUT / "manifest.json", manifest, indent=1)
    ubs = find("raw/ubs-parallel/ParallelPassages.xml", "OWS_DATA", HOME_DATA)
    if ubs:                           # the Old Testament in the New
        stats["quotes"] = workspace_quotes.build(OUT, ubs.parent.parent, write)
        workspace_quotes.add_sources(manifest)
        write(OUT / "manifest.json", manifest, indent=1)
        stats["gospels"] = workspace_gospels.build(OUT, ubs.parent.parent, write)   # and the Gospels side by side
        workspace_gospels.add_sources(manifest, stats["gospels"])
        write(OUT / "manifest.json", manifest, indent=1)
    print(json.dumps({k: v for k, v in stats.items() if k != "books"}))
    low = {c: f"{b['matched']}/{b['tokens']}" for c, b in stats["books"].items() if b["matched"] < 0.995 * b["tokens"]}
    print("books under 99.5% matched:", low or "none")
    print("verse notes:", json.dumps(notes, ensure_ascii=False))
    if "--review-sheet" in sys.argv and align:
        print("review sheet:", review_sheet(align_dir, tagnt, align, bsb_text))
    print("draft alignment in this build:", "YES, do not serve this folder anywhere but here" if with_draft else "no")


if __name__ == "__main__":
    main()
