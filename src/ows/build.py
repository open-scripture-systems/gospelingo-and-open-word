"""Build data/ows.sqlite from open data only.

Sources (all open):
  STEPBible TAGNT (CC BY 4.0, Tyndale House): Greek NT words, lemma, Strong's, morphology, gloss.
  unfoldingWord ULT and UST (CC BY-SA 4.0): English aligned word by word to the Greek.
  Berean Standard Bible tables (public domain): English aligned word by word to the Greek.

Usage: python3 -I -m ows.build  (run from src/, or set PYTHONPATH=src)
"""
import os, re, sqlite3, glob, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, 'data', 'raw')
DB = os.path.join(ROOT, 'data', 'ows.sqlite')

BOOKS = ['Mat', 'Mrk', 'Luk', 'Jhn', 'Act', 'Rom', '1Co', '2Co', 'Gal', 'Eph', 'Php', 'Col', '1Th', '2Th',
         '1Ti', '2Ti', 'Tit', 'Phm', 'Heb', 'Jas', '1Pe', '2Pe', '1Jn', '2Jn', '3Jn', 'Jud', 'Rev']
USFM = ['MAT', 'MRK', 'LUK', 'JHN', 'ACT', 'ROM', '1CO', '2CO', 'GAL', 'EPH', 'PHP', 'COL', '1TH', '2TH',
        '1TI', '2TI', 'TIT', 'PHM', 'HEB', 'JAS', '1PE', '2PE', '1JN', '2JN', '3JN', 'JUD', 'REV']
BSB_NAMES = ['Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1 Corinthians', '2 Corinthians', 'Galatians',
             'Ephesians', 'Philippians', 'Colossians', '1 Thessalonians', '2 Thessalonians', '1 Timothy',
             '2 Timothy', 'Titus', 'Philemon', 'Hebrews', 'James', '1 Peter', '2 Peter', '1 John', '2 John',
             '3 John', 'Jude', 'Revelation']
USFM_TO_BOOK = dict(zip(USFM, BOOKS))
BSB_TO_BOOK = dict(zip(BSB_NAMES, BOOKS))

REF_RE = re.compile(r'^([1-3]?[A-Za-z]+)\.(\d+)\.(\d+)#(\d+)')


def strong_key(s, uw=False):
    """'G0976', 'G2424G' (TAGNT) or 'G46370' (unfoldingWord, uw=True) -> 'G4637' style key."""
    m = re.match(r'([GH])(\d+)', s or '')
    if not m:
        return ''
    digits = m.group(2)
    if uw and len(digits) == 5:
        digits = digits[:-1]  # unfoldingWord adds a trailing digit for sense
    return '%s%04d' % (m.group(1), int(digits))


def norm_render(text):
    t = re.sub(r'\[[^\]]*\]|<[^>]*>', ' ', text.lower())
    t = re.sub(r'[^\w\s\'-]', '', t).strip()
    return re.sub(r'\s+', ' ', t)


def load_tagnt(con):
    rows, others = [], []
    for path in sorted(glob.glob(os.path.join(RAW, 'tagnt-*.txt'))):
        with open(path, encoding='utf8') as f:
            for line in f:
                m = REF_RE.match(line)
                if not m:
                    continue
                p = line.rstrip('\n').split('\t')
                if len(p) < 6:
                    continue
                p += [''] * (8 - len(p))
                book, ch, vs, wn = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
                strongs, _, morph = p[3].partition('=')
                lemma, _, gloss = p[4].partition('=')
                gm = re.match(r'(.*?)\s*\((.*)\)\s*$', p[1])
                greek, translit = (gm.group(1), gm.group(2)) if gm else (p[1], '')
                nfc = lambda x: unicodedata.normalize('NFC', x)
                row = (book, BOOKS.index(book), ch, vs, wn, nfc(greek), translit, p[2].strip(),
                       strong_key(strongs), strongs, morph, nfc(lemma), gloss, p[5], nfc(p[6].strip()), nfc(p[7].strip()))
                (rows if 'NA28' in p[5] else others).append(row)
    rows.sort(key=lambda r: (r[1], r[2], r[3], r[4]))
    others.sort(key=lambda r: (r[1], r[2], r[3], r[4]))
    con.executemany('INSERT INTO word VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)
    con.executemany('INSERT INTO variant_word VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', others)
    return len(rows)


ZALN_S = re.compile(r'\\zaln-s \|([^\\]*?)\\\*')
ATTR = re.compile(r'x-(\w+)="([^"]*)"')
W_RE = re.compile(r'\\w ([^|\\]+)\|')


def parse_usfm_aligned(path):
    """Yield (chapter, verse, strong_key, english) for each aligned Greek word."""
    text = open(path, encoding='utf8').read()
    ch = vs = 0
    stack = []  # open alignments: list of [strong, words]
    # the last alternative is an apostrophe standing between two words (bridegroom + ’ + s), which belongs to both
    tok = re.compile(r'\\c (\d+)|\\v (\d+)|\\zaln-s \|([^\\]*?)\\\*|\\zaln-e\\\*|\\w ([^|\\]+)\||(?<=\\w\*)([\u2019\'])(?=\\w )')
    glue = False
    for m in tok.finditer(text):
        if m.group(1):
            ch, vs = int(m.group(1)), 0
        elif m.group(2):
            vs = int(m.group(2))
        elif m.group(3) is not None:
            attrs = dict(ATTR.findall(m.group(3)))
            stack.append([strong_key(attrs.get('strong', ''), uw=True), [], ch, vs])
        elif m.group(5):
            glue = True
            for a in stack:
                if a[1]:
                    a[1][-1] += m.group(5)
        elif m.group(4):
            for a in stack:
                if glue and a[1] and a[1][-1][-1] in "\u2019'":
                    a[1][-1] += m.group(4).strip()   # God’s, not God s
                else:
                    a[1].append(m.group(4).strip())
            glue = False
        else:
            if stack:
                s, words, c, v = stack.pop()
                if s:
                    yield c, v, s, ' '.join(words)


def attach(con, version, items):
    """items: (book, ch, vs, strong_key, english) in text order. Match to word rows by nth occurrence of
    that Strong's number in the verse."""
    idx = {}
    for wid, book, ch, vs, sk in con.execute('SELECT id, book, ch, vs, skey FROM word ORDER BY id'):
        idx.setdefault((book, ch, vs, sk), []).append(wid)
    seen, out, miss = {}, [], 0
    for book, ch, vs, sk, eng in items:
        k = (book, ch, vs, sk)
        n = seen.get(k, 0)
        seen[k] = n + 1
        ids = idx.get(k)
        if ids and n < len(ids):
            out.append((ids[n], version, eng, norm_render(eng)))
        else:
            miss += 1
    con.executemany('INSERT INTO rendering VALUES (?,?,?,?)', out)
    return len(out), miss


def ult_items(folder):
    for path in sorted(glob.glob(os.path.join(RAW, folder, '*.usfm'))):
        code = os.path.basename(path)[3:6]
        book = USFM_TO_BOOK[code]
        for c, v, s, eng in parse_usfm_aligned(path):
            yield book, c, v, s, eng


def bsb_items():
    path = os.path.join(RAW, 'bsb.tsv')
    if not os.path.exists(path):
        return
    book = None
    ch = vs = 0
    with open(path, encoding='utf8') as f:
        header = f.readline().split('\t')
        for line in f:
            p = line.rstrip('\n').split('\t')
            p += [''] * (23 - len(p))
            if p[12]:
                m = re.match(r'(.+) (\d+):(\d+)$', p[12].strip())
                if m:
                    book = BSB_TO_BOOK.get(m.group(1))
                    ch, vs = int(m.group(2)), int(m.group(3))
            if not book or p[4] != 'Greek' or not p[11]:
                continue
            eng = re.sub(r'\bvvv\b', '', p[18]).strip()  # the table's marker for "no English word here": vvv, or ( vvv
            if eng in ('', '-', '. . .', '('):
                continue
            yield book, ch, vs, strong_key('G' + p[11].strip()), eng


def bsb_verses():
    """Assemble BSB verse text (public domain) from the Berean tables, in BSB word order."""
    path = os.path.join(RAW, 'bsb.tsv')
    if not os.path.exists(path):
        return []
    verses, book, ch, vs = {}, None, 0, 0
    with open(path, encoding='utf8') as f:
        f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            p += [''] * (23 - len(p))
            if p[12]:
                m = re.match(r'(.+) (\d+):(\d+)$', p[12].strip())
                if m:
                    book = BSB_TO_BOOK.get(m.group(1))
                    ch, vs = int(m.group(2)), int(m.group(3))
            if not book or not p[2].strip().isdigit():
                continue
            eng = p[18].strip()
            if eng in ('-', 'vvv', '. . .'):
                eng = ''
            eng = re.sub(r'\bvvv\b', '', eng)  # the table's marker for "no English word here" also sits inside brackets: ( vvv
            # The End text column closes a quotation or sets a dash after the word. The dash is written as a comma here.
            # [\u2019\u2019] there marks a chapter that ends inside a speech (the BSB prints no mark), and [\u201c] in the opening
            # column one that begins inside a speech (the BSB prints the mark, without the brackets: John 15:1).
            end = re.sub(r'<[^>]*>|\[\u2019+\]', '', p[22]).strip().replace('\u2014', ',')
            piece = re.sub(r'[\[\]{}]', '', p[17].strip() + eng + p[19].strip() + p[20].strip() + end).strip()
            if piece:
                verses.setdefault((book, ch, vs), []).append((int(p[2]), piece))
    out = []
    for (b, c, v), parts in verses.items():
        text = ' '.join(x for _, x in sorted(parts))
        text = re.sub(r'<span class=\|reftext\|>.*?</span>|<[^>]*>', '', text)  # the tables carry display markup
        text = re.sub(r'\s+([,.;:!?\u2019\u201d)])', r'\1', text)
        text = re.sub(r'([\u2018\u201c(])\s+', r'\1', text)
        text = re.sub(r'\s*\u2014\s*', ', ', text).rstrip()  # any other dash in the table: a comma, as above
        out.append((b, BOOKS.index(b), c, v, re.sub(r'\s+', ' ', text).strip()))
    return out


SCHEMA = '''
CREATE TABLE word (id INTEGER PRIMARY KEY, book TEXT, bookno INT, ch INT, vs INT, wn INT, greek TEXT,
  translit TEXT, gloss_en TEXT, skey TEXT, strongs TEXT, morph TEXT, lemma TEXT, lex_gloss TEXT,
  editions TEXT, meaning_var TEXT, spelling_var TEXT);
CREATE TABLE variant_word (book TEXT, bookno INT, ch INT, vs INT, wn INT, greek TEXT, translit TEXT, gloss_en TEXT,
  skey TEXT, strongs TEXT, morph TEXT, lemma TEXT, lex_gloss TEXT, editions TEXT, meaning_var TEXT, spelling_var TEXT);
CREATE TABLE rendering (word_id INT, version TEXT, english TEXT, norm TEXT);
CREATE TABLE verse_text (book TEXT, bookno INT, ch INT, vs INT, text TEXT);
CREATE TABLE source (version TEXT PRIMARY KEY, name TEXT, licence TEXT, url TEXT);
'''
SOURCES = [
    ('TAGNT', 'STEPBible Translators Amalgamated Greek NT, word gloss', 'CC BY 4.0, Tyndale House Cambridge',
     'https://github.com/STEPBible/STEPBible-Data'),
    ('BSB', 'Berean Standard Bible', 'Public domain', 'https://berean.bible'),
    ('ULT', 'unfoldingWord Literal Text', 'CC BY-SA 4.0, unfoldingWord', 'https://git.door43.org/unfoldingWord/en_ult'),
    ('UST', 'unfoldingWord Simplified Text', 'CC BY-SA 4.0, unfoldingWord', 'https://git.door43.org/unfoldingWord/en_ust'),
]


def main():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    con.executemany('INSERT INTO source VALUES (?,?,?,?)', SOURCES)
    n = load_tagnt(con)
    print('TAGNT words', n)
    con.execute("INSERT INTO rendering SELECT id, 'TAGNT', gloss_en, '' FROM word")
    con.execute("UPDATE rendering SET norm = lower(english) WHERE version = 'TAGNT'")
    rows = [(r[0], norm_render(r[1])) for r in con.execute("SELECT rowid, english FROM rendering WHERE version='TAGNT'")]
    con.executemany('UPDATE rendering SET norm = ? WHERE rowid = ?', [(b, a) for a, b in rows])
    for ver, items in (('ULT', ult_items('ult')), ('UST', ult_items('ust')), ('BSB', bsb_items())):
        if items is None:
            continue
        got, miss = attach(con, ver, items)
        print(ver, 'aligned', got, 'unmatched', miss)
    vt = bsb_verses()
    con.executemany('INSERT INTO verse_text VALUES (?,?,?,?,?)', vt)
    print('BSB verses', len(vt))
    if os.path.exists(os.path.join(RAW, 'tipnr', 'tipnr.txt')):
        from . import factbook
        print('TIPNR entities', factbook.load(con))
    if glob.glob(os.path.join(RAW, 'tahot', 'tahot-*.txt')):
        from . import hebrew
        print('TAHOT words, BSB aligned, unmatched', hebrew.load(con))
    if os.path.exists(os.path.join(RAW, 'xref', 'cross_references.txt')):
        from . import passage
        print('cross references and translation notes', passage.load(con))
    con.executescript('CREATE INDEX w_skey ON word(skey); CREATE INDEX w_ref ON word(book, ch, vs);'
                      'CREATE INDEX r_word ON rendering(word_id, version);')
    con.commit()
    con.close()


if __name__ == '__main__':
    main()
