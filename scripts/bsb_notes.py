"""The footnotes and headings of the Berean Standard Bible, from its publisher's tables (public domain, https://berean.bible/).

data/raw/bsb.tsv is the publisher's table bsb_tables.xlsx as text, one row a word. Three of its columns are read here: the heading
(Hdg) with the passages printed under it (Crossref), and the footnotes. Text and references are taken as they are printed.
"""
import csv
import html
import re

NAMES = ("Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth 1_Samuel 2_Samuel 1_Kings 2_Kings 1_Chronicles 2_Chronicles Ezra Nehemiah "
         "Esther Job Psalms Proverbs Ecclesiastes Song_of_Solomon Isaiah Jeremiah Lamentations Ezekiel Daniel Hosea Joel Amos Obadiah Jonah Micah Nahum "
         "Habakkuk Zephaniah Haggai Zechariah Malachi Matthew Mark Luke John Acts Romans 1_Corinthians 2_Corinthians Galatians Ephesians Philippians "
         "Colossians 1_Thessalonians 2_Thessalonians 1_Timothy 2_Timothy Titus Philemon Hebrews James 1_Peter 2_Peter 1_John 2_John 3_John Jude Revelation").replace("_", "~").split()
CODES = ("Gen Exo Lev Num Deu Jos Jdg Rut 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Neh Est Job Psa Pro Ecc Sng Isa Jer Lam Ezk Dan Hos Jol Amo Oba Jon Mic Nam Hab Zep Hag Zec Mal "
         "Mat Mrk Luk Jhn Act Rom 1Co 2Co Gal Eph Php Col 1Th 2Th 1Ti 2Ti Tit Phm Heb Jas 1Pe 2Pe 1Jn 2Jn 3Jn Jud Rev").split()
CODE = {n.replace("~", " "): c for n, c in zip(NAMES, CODES)}
CODE.update({"Psalm": "Psa", "Song of Songs": "Sng"})
assert len(NAMES) == len(CODES) == 66
BOOK = "(" + "|".join(sorted(map(re.escape, CODE), key=len, reverse=True)) + ")"
# "Isaiah 40:1-5", "Matthew 26:69-27:2", "Deuteronomy 31:6, 8", "Leviticus 13": a book, then one or more places in it
PLACE = re.compile(BOOK + r" (\d+(?::\d+)?(?:[\u2013-]\d+(?::\d+)?)?(?:,(?: and)? \d+(?::\d+)?(?:[\u2013-]\d+(?::\d+)?)?)*)(?!\d)")


def places(text, verses):
    """[(book, chapter, verse, last chapter, last verse)] for the references of a text; verses(book, chapter) = its last verse, or 0."""
    out = []
    for m in PLACE.finditer(text):
        book, ch = CODE[m.group(1)], None
        for part in re.split(r",(?: and)? ", m.group(2)):
            a, _, b = part.replace("\u2013", "-").partition("-")
            if ":" in a:
                ch, v = map(int, a.split(":"))
            elif ch is None:                                    # a whole chapter, or chapters 36-37
                c1, c2 = int(a), int(b or a)
                out.append((book, c1, 1, c2, verses(book, c2)))
                continue
            else:
                v = int(a)
            c2, v2 = map(int, b.split(":")) if ":" in b else (ch, int(b or v))
            out.append((book, ch, v, c2, v2))
            ch = c2
    return out


def plain(cell):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def read(path):
    """(notes, headings): notes [((book, ch, v), text, whether the note stands at a closing quotation mark)], headings [((book, ch, v), title, the passages printed under it)]."""
    csv.field_size_limit(10 ** 9)
    notes, heads, here, count = [], [], None, 0
    with open(path, encoding="utf-8") as f:
        for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            r += [""] * (23 - len(r))
            if r[12] and r[12] != "VerseId":
                m = re.fullmatch(BOOK + r" (\d+):(\d+)", r[12])
                assert m, r[12]
                here, count = (CODE[m.group(1)], int(m.group(2)), int(m.group(3))), count + 1
            if not here:
                continue
            if r[13]:
                heads.append((here, plain(r[13]), plain(r[14]).strip("()")))
            if r[21]:
                notes.append((here, plain(r[21]), re.search("[\u2019\u201d]", plain(r[19] + r[20])) is not None))
    assert count > 31000, count                                 # the table names every verse: a shorter file is a broken one
    return notes, heads
