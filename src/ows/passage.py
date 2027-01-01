"""Passage Guide from open material only.

Sources: OpenBible.info cross references (CC BY 4.0, votes from readers), unfoldingWord Translation Notes
(CC BY-SA 4.0), BSB text for all 66 books (public domain), plus the NT people and places (TIPNR) and the key
words (TAGNT) already in the database. It does not include commentary, which open data cannot replace.
"""
import os, re

from .build import RAW, BOOKS
from .filters import parse_range

OSIS = ['Gen', 'Exod', 'Lev', 'Num', 'Deut', 'Josh', 'Judg', 'Ruth', '1Sam', '2Sam', '1Kgs', '2Kgs', '1Chr', '2Chr',
        'Ezra', 'Neh', 'Esth', 'Job', 'Ps', 'Prov', 'Eccl', 'Song', 'Isa', 'Jer', 'Lam', 'Ezek', 'Dan', 'Hos', 'Joel',
        'Amos', 'Obad', 'Jonah', 'Mic', 'Nah', 'Hab', 'Zeph', 'Hag', 'Zech', 'Mal', 'Matt', 'Mark', 'Luke', 'John',
        'Acts', 'Rom', '1Cor', '2Cor', 'Gal', 'Eph', 'Phil', 'Col', '1Thess', '2Thess', '1Tim', '2Tim', 'Titus',
        'Phlm', 'Heb', 'Jas', '1Pet', '2Pet', '1John', '2John', '3John', 'Jude', 'Rev']
BSB_NAMES = ['Genesis', 'Exodus', 'Leviticus', 'Numbers', 'Deuteronomy', 'Joshua', 'Judges', 'Ruth', '1 Samuel',
             '2 Samuel', '1 Kings', '2 Kings', '1 Chronicles', '2 Chronicles', 'Ezra', 'Nehemiah', 'Esther', 'Job',
             'Psalm', 'Proverbs', 'Ecclesiastes', 'Song of Solomon', 'Isaiah', 'Jeremiah', 'Lamentations', 'Ezekiel',
             'Daniel', 'Hosea', 'Joel', 'Amos', 'Obadiah', 'Jonah', 'Micah', 'Nahum', 'Habakkuk', 'Zephaniah',
             'Haggai', 'Zechariah', 'Malachi', 'Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1 Corinthians',
             '2 Corinthians', 'Galatians', 'Ephesians', 'Philippians', 'Colossians', '1 Thessalonians',
             '2 Thessalonians', '1 Timothy', '2 Timothy', 'Titus', 'Philemon', 'Hebrews', 'James', '1 Peter',
             '2 Peter', '1 John', '2 John', '3 John', 'Jude', 'Revelation']
NICE = dict(zip(OSIS, BSB_NAMES))
NT_TO_OSIS = dict(zip(BOOKS, OSIS[39:]))
USFM_NT = ['MAT', 'MRK', 'LUK', 'JHN', 'ACT', 'ROM', '1CO', '2CO', 'GAL', 'EPH', 'PHP', 'COL', '1TH', '2TH', '1TI',
           '2TI', 'TIT', 'PHM', 'HEB', 'JAS', '1PE', '2PE', '1JN', '2JN', '3JN', 'JUD', 'REV']
REF = re.compile(r'^(\w+)\.(\d+)\.(\d+)$')


def _bsb_all():
    by_name = dict(zip(BSB_NAMES, OSIS))
    by_name['Psalms'] = 'Ps'
    path = os.path.join(RAW, 'bsb.tsv')
    verses, book, ch, vs = {}, None, 0, 0
    with open(path, encoding='utf8') as f:
        f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            p += [''] * (23 - len(p))
            if p[12]:
                m = re.match(r'(.+) (\d+):(\d+)$', p[12].strip())
                if m:
                    book = by_name.get(m.group(1))
                    ch, vs = int(m.group(2)), int(m.group(3))
            if not book or not p[2].strip().isdigit():
                continue
            eng = p[18].strip()
            if eng in ('-', 'vvv', '. . .'):
                eng = ''
            eng = re.sub(r'\bvvv\b\s*', '', eng)  # the same marker inside a bracket: ( vvv meaning (Acts 4:36)
            # The End text column (22) closes a quotation whenever the mark follows a comma, period or question mark
            # (Matthew 9:9, "Follow Me,"). Leaving it out lost about 1,950 closing marks (2026-12-14). [’’] there
            # marks a chapter that ends inside a speech, where the BSB prints no mark. [“] in the opening column marks a
            # chapter that begins inside one: there the BSB prints the mark, without the brackets (John 15:1).
            end = re.sub(r'<[^>]*>|\[\u2019+\]', '', p[22]).strip()
            if re.match(r'\[?\w', end):
                end = ' ' + end  # a few rows carry words of the verse here (Exodus 38:28, "of silver")
            piece = re.sub(r'[\[\]{}]', '', p[17].strip() + eng + p[19].strip() + p[20].strip() + end).strip()
            if piece:
                verses.setdefault((book, ch, vs), []).append((int(p[2]), piece))
    for (b, c, v), parts in verses.items():
        t = ' '.join(x for _, x in sorted(parts))
        t = re.sub(r'<span class=\|reftext\|>.*?</span>|<[^>]*>', '', t)  # the tables carry display markup
        t = re.sub(r'\s+([,.;:!?’”)])', r'\1', t)
        t = re.sub(r'([‘“(])\s+', r'\1', t)
        t = re.sub(r'\s*\u2014\s*', '\u2014', t)  # the BSB prints a dash without spaces (Genesis 1:5)
        yield b, c, v, re.sub(r'\s+', ' ', t).strip()


def _clean_note(s):
    s = s.replace('\\n', ' ')
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = s.replace('**', '')
    s = re.sub(r'#+\s*', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def _support_label(rc):
    m = re.search(r'/(?:figs|grammar|translate|writing|guidelines)-([\w-]+)$', rc or '')
    return m.group(1).replace('-', ' ') if m else ''


def load(con):
    con.executescript('''
    DROP TABLE IF EXISTS bsb; DROP TABLE IF EXISTS xref; DROP TABLE IF EXISTS tnote;
    CREATE TABLE bsb (book TEXT, ch INT, vs INT, text TEXT, PRIMARY KEY (book, ch, vs));
    CREATE TABLE xref (book TEXT, ch INT, vs INT, target TEXT, votes INT);
    CREATE TABLE tnote (book TEXT, ch INT, vs INT, quote TEXT, topic TEXT, note TEXT);''')
    con.executemany('INSERT OR IGNORE INTO bsb VALUES (?,?,?,?)', _bsb_all())
    rows = []
    with open(os.path.join(RAW, 'xref', 'cross_references.txt'), encoding='utf8') as f:
        f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            m = REF.match(p[0]) if len(p) >= 3 else None
            if m:
                rows.append((m.group(1), int(m.group(2)), int(m.group(3)), p[1], int(p[2] or 0)))
    con.executemany('INSERT INTO xref VALUES (?,?,?,?,?)', rows)
    notes = []
    for code, nt in zip(USFM_NT, BOOKS):
        path = os.path.join(RAW, 'tn', 'tn_%s.tsv' % code)
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf8') as f:
            f.readline()
            for line in f:
                p = line.rstrip('\n').split('\t')
                if len(p) < 7:
                    continue
                m = re.match(r'^(\d+):(\d+)', p[0])
                if not m:
                    continue
                notes.append((NT_TO_OSIS[nt], int(m.group(1)), int(m.group(2)), p[4], _support_label(p[3]), _clean_note(p[6])))
    con.executemany('INSERT INTO tnote VALUES (?,?,?,?,?,?)', notes)
    con.executescript('CREATE INDEX xr ON xref(book, ch, vs); CREATE INDEX tn_i ON tnote(book, ch, vs);')
    return len(rows), len(notes)


def nice_ref(target):
    a = target.split('-')
    m = REF.match(a[0])
    if not m:
        return target
    s = '%s %s:%s' % (NICE.get(m.group(1), m.group(1)), m.group(2), m.group(3))
    if len(a) > 1:
        e = REF.match(a[1])
        if e:
            s += '-%s' % e.group(3) if e.group(1) == m.group(1) and e.group(2) == m.group(2) else ' to %s:%s' % (e.group(2), e.group(3))
    return s


def _xrefs(con, ob, ch, vs, limit):
    out = []
    for x in con.execute('SELECT target, votes FROM xref WHERE book=? AND ch=? AND vs=? AND votes > 0 '
                         'ORDER BY votes DESC LIMIT ?', (ob, ch, vs, limit)).fetchall():
        m = REF.match(x['target'].split('-')[0])
        t = con.execute('SELECT text FROM bsb WHERE book=? AND ch=? AND vs=?',
                        (m.group(1), int(m.group(2)), int(m.group(3)))).fetchone() if m else None
        out.append({'ref': nice_ref(x['target']), 'osis': x['target'], 'votes': x['votes'],
                    'testament': 'OT' if m and OSIS.index(m.group(1)) < 39 else 'NT', 'text': t[0] if t else ''})
    return out


def ot_chapter(con, osis_book, ch, xref_limit=5):
    """An Old Testament chapter: BSB text and cross references only (the notes and name tags are New Testament)."""
    rows = con.execute('SELECT vs, text FROM bsb WHERE book=? AND ch=? ORDER BY vs', (osis_book, ch)).fetchall()
    verses = [{'ref': '%s %d:%d' % (NICE[osis_book], ch, r['vs']), 'text': r['text'],
               'xrefs': _xrefs(con, osis_book, ch, r['vs'], xref_limit), 'notes': [], 'named': []} for r in rows]
    return {'ot': True, 'title': '%s %d' % (NICE[osis_book], ch), 'verses': verses}


def guide(con, spec, xref_limit=12):
    book, (c1, v1), (c2, v2) = parse_range(spec)
    if book not in BOOKS:
        raise ValueError('unknown NT book %r' % book)
    ob = NT_TO_OSIS[book]
    lo, hi = c1 * 1000 + v1, c2 * 1000 + v2
    rows = con.execute('SELECT ch, vs, text FROM bsb WHERE book=? AND (ch*1000+vs) BETWEEN ? AND ? ORDER BY ch, vs',
                       (ob, lo, hi)).fetchall()
    out = []
    for r in rows:
        xs = con.execute('SELECT target, votes FROM xref WHERE book=? AND ch=? AND vs=? AND votes > 0 '
                         'ORDER BY votes DESC LIMIT ?', (ob, r['ch'], r['vs'], xref_limit)).fetchall()
        xrefs = []
        for x in xs:
            m = REF.match(x['target'].split('-')[0])
            t = con.execute('SELECT text FROM bsb WHERE book=? AND ch=? AND vs=?',
                            (m.group(1), int(m.group(2)), int(m.group(3)))).fetchone() if m else None
            xrefs.append({'ref': nice_ref(x['target']), 'osis': x['target'], 'votes': x['votes'],
                          'testament': 'OT' if m and OSIS.index(m.group(1)) < 39 else 'NT', 'text': t[0] if t else ''})
        notes = [dict(n) for n in con.execute('SELECT quote, topic, note FROM tnote WHERE book=? AND ch=? AND vs=?',
                                              (ob, r['ch'], r['vs']))]
        ents = [dict(e) for e in con.execute(
            'SELECT DISTINCT e.id, e.name, e.kind, e.brief FROM word w JOIN entity_name n ON n.strongs = w.strongs '
            'JOIN entity e ON e.id = n.entity_id WHERE w.book=? AND w.ch=? AND w.vs=?', (book, r['ch'], r['vs']))]
        out.append({'ref': '%s %d:%d' % (NICE[ob], r['ch'], r['vs']), 'text': r['text'], 'xrefs': xrefs,
                    'notes': notes, 'named': ents})
    return {'range': spec, 'title': '%s %s' % (NICE[ob], spec.split('.', 1)[1].replace('.', ':')), 'verses': out}
