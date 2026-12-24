"""Hebrew Old Testament from STEPBible TAHOT (CC BY 4.0), with BSB renderings aligned word by word.

TAHOT words can hold several morphemes ("in/ beginning"); the main lexeme is the root dStrong in column 9
(for example H2617A, hesed "loyalty"; H2617B is a different word, "shame"). Keys keep STEPBible's letter so
homographs stay apart. A second use of a word in one verse is marked _A, _B; that suffix is dropped.
"""
import glob, os, re, unicodedata
from collections import Counter, OrderedDict

from .build import RAW
from .api import sense_key, sense_labels
from .build import norm_render

REF = re.compile(r'^([1-3]?[A-Z][a-z]+)\.(\d+)\.(\d+)(?:\([^)]*\))?#(\d+)=(\S+)')
LEX = re.compile(r'\{(H\d+[A-Za-z]?)=([^=]+)=([^}]*)\}')
OT = ['Gen', 'Exo', 'Lev', 'Num', 'Deu', 'Jos', 'Jdg', 'Rut', '1Sa', '2Sa', '1Ki', '2Ki', '1Ch', '2Ch', 'Ezr', 'Neh',
      'Est', 'Job', 'Psa', 'Pro', 'Ecc', 'Sng', 'Isa', 'Jer', 'Lam', 'Ezk', 'Dan', 'Hos', 'Jol', 'Amo', 'Oba', 'Jon',
      'Mic', 'Nam', 'Hab', 'Zep', 'Hag', 'Zec', 'Mal']
BSB_OT = ['Genesis', 'Exodus', 'Leviticus', 'Numbers', 'Deuteronomy', 'Joshua', 'Judges', 'Ruth', '1 Samuel', '2 Samuel',
          '1 Kings', '2 Kings', '1 Chronicles', '2 Chronicles', 'Ezra', 'Nehemiah', 'Esther', 'Job', 'Psalm',
          'Proverbs', 'Ecclesiastes', 'Song of Solomon', 'Isaiah', 'Jeremiah', 'Lamentations', 'Ezekiel', 'Daniel',
          'Hosea', 'Joel', 'Amos', 'Obadiah', 'Jonah', 'Micah', 'Nahum', 'Habakkuk', 'Zephaniah', 'Haggai',
          'Zechariah', 'Malachi']
NAMES = dict(zip(OT, BSB_OT))


# Cantillation accents (U+0591 to U+05AF), meteg, paseq, sof pasuq and the grapheme joiner. They mark chanting and
# clause breaks, not a different word, so a list of a word's forms leaves them out. Vowel points and dagesh stay.
ACCENTS = re.compile('[\u0591-\u05af\u05bd\u05c0\u05c3\u034f]')
POSSESSIVE = {'my', 'your', 'his', 'her', 'its', 'our', 'their'}


def plain_form(heb):
    """A Hebrew form without cantillation, and without the maqqef that only ties it to the next word."""
    return ACCENTS.sub('', heb).replace('/', '').replace('\\', '').rstrip('\u05be')


def english_order(gloss, morph=''):
    """A TAHOT gloss in English word order: 'in/ ears/ their' (noun, then its possessive suffix) reads 'in their ears'.

    Only a possessive after a noun or adjective is moved, and only when the morphology code marks it as a suffix;
    'he struck/ him' and 'to/ them' are already in English order. The Aramaic article is a suffix too: 'king/ the'
    reads 'the king'."""
    parts = [x.strip() for x in gloss.replace('\\', '/').split('/')]
    segs = [x for x in re.sub(r'^[HA]', '', morph).replace('\\', '/').split('/')]
    if len(parts) == len(segs):
        for i in range(1, len(parts)):
            suffix = (segs[i][:1] == 'S' and parts[i].lower() in POSSESSIVE) or (segs[i][:1] == 'T' and parts[i] == 'the')
            if suffix and segs[i - 1][:1] in ('N', 'A'):
                parts[i - 1], parts[i] = parts[i], parts[i - 1]
    return re.sub(r'\s+', ' ', ' '.join(x for x in parts if x)).replace('<', '').replace('>', '').strip()


# Part of speech codes of the OSHB lexical index, in the words the page shows.
ROOT_POS = {'V': 'verb', 'N': 'noun', 'A': 'adjective', 'Ag': 'people name', 'Np': 'name', 'D': 'adverb'}


def root_families(path):
    """{'H7965': ('שׁלם', [('H7999', 'verb'), ('H7965', 'noun'), ...])} from the OSHB lexical index (CC BY 4.0).

    The index files each word under the main entry of its BDB root (<etym type="main" root="...">a, b</etym> on the
    main entry, <etym type="sub"> on the others). Every Strong's number in such a family maps to the whole family,
    main entry first, each number once. Words the index lists on their own have no family."""
    import xml.etree.ElementTree as ET
    if not os.path.exists(path):
        return {}
    ns = '{http://openscriptures.github.com/morphhb/namespace}'
    ents = {}
    for e in ET.parse(path).getroot().iter(ns + 'entry'):
        x, w, p, et = e.find(ns + 'xref'), e.find(ns + 'w'), e.find(ns + 'pos'), e.find(ns + 'etym')
        num = x.get('strong') if x is not None else None
        ents[e.get('id')] = ('H%04d' % int(num) if num and num.isdigit() else '', ROOT_POS.get(p.text.strip(), 'word') if p is not None and p.text else 'word',
                             (w.text or '').strip() if w is not None else '', et)
    out = {}
    for eid, (num, pos, word, et) in ents.items():
        if et is None or et.get('type') != 'main':
            continue
        ids = [eid] + [i.strip() for i in (et.text or '').split(',') if i.strip() in ents]
        members, seen = [], set()
        for i in ids:
            n, ps = ents[i][0], ents[i][1]
            if n and n not in seen:
                seen.add(n); members.append((n, ps))
        if len(members) < 2:
            continue
        label = et.get('root') or unicodedata.normalize('NFC', re.sub('[\u0591-\u05c7]', '', word))
        for n, _ in members:
            out.setdefault(n, (label, members))
    return out


def base(k):
    m = re.match(r'H0*(\d+)', k or '')
    return 'H%04d' % int(m.group(1)) if m else ''


def load(con):
    con.executescript('''
    DROP TABLE IF EXISTS hword; DROP TABLE IF EXISTS hrendering;
    CREATE TABLE hword (id INTEGER PRIMARY KEY, book TEXT, bookno INT, ch INT, vs INT, wn INT, kind TEXT, hebrew TEXT,
      translit TEXT, gloss TEXT, key TEXT, base TEXT, morph TEXT, lemma TEXT, lex_gloss TEXT);
    CREATE TABLE hrendering (word_id INT, version TEXT, english TEXT, norm TEXT);''')
    rows = []
    for path in sorted(glob.glob(os.path.join(RAW, 'tahot', 'tahot-*.txt'))):
        with open(path, encoding='utf8') as f:
            for line in f:
                m = REF.match(line)
                if not m:
                    continue
                p = line.rstrip('\n').split('\t')
                p += [''] * (12 - len(p))
                key = p[8].split('_')[0].strip()
                if not key:
                    continue
                lem = next((x for x in LEX.findall(p[11]) if x[0] == key), None)
                book = m.group(1)
                rows.append((book, OT.index(book), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5),
                             unicodedata.normalize('NFC', p[1]), p[2], p[3].strip(), key, base(key), p[5],
                             unicodedata.normalize('NFC', lem[1]) if lem else '', lem[2].split('»')[0].strip(': ') if lem else ''))
    rows.sort(key=lambda r: (r[1], r[2], r[3], r[4]))
    con.executemany('INSERT INTO hword VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)
    con.execute("INSERT INTO hrendering SELECT id, 'TAHOT', gloss, '' FROM hword")
    con.executemany("UPDATE hrendering SET norm = ? WHERE rowid = ?",
                    [(norm_render(re.sub(r'[<>]', '', e).replace('/', ' ')), i) for i, e in con.execute("SELECT rowid, english FROM hrendering")])
    got, miss = _align_bsb(con)
    con.executescript('CREATE INDEX hw_key ON hword(key); CREATE INDEX hw_base ON hword(base); CREATE INDEX hr_w ON hrendering(word_id, version);')
    return len(rows), got, miss


def _align_bsb(con):
    by_name = dict(zip(BSB_OT, OT))
    by_name['Psalms'] = 'Psa'
    idx = {}
    for wid, book, ch, vs, b in con.execute('SELECT id, book, ch, vs, base FROM hword ORDER BY id'):
        idx.setdefault((book, ch, vs, b), []).append(wid)
    seen, out, miss, book, ch, vs = {}, [], 0, None, 0, 0
    with open(os.path.join(RAW, 'bsb.tsv'), encoding='utf8') as f:
        f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            p += [''] * (23 - len(p))
            if p[12]:
                m = re.match(r'(.+) (\d+):(\d+)$', p[12].strip())
                if m:
                    book = by_name.get(m.group(1))
                    ch, vs = int(m.group(2)), int(m.group(3))
            if not book or p[4] != 'Hebrew' or not p[10].strip().isdigit():
                continue
            eng = p[18].strip()
            if eng in ('', '-', 'vvv', '. . .'):
                continue
            k = (book, ch, vs, 'H%04d' % int(p[10]))
            n = seen.get(k, 0)
            seen[k] = n + 1
            ids = idx.get(k)
            if ids and n < len(ids):
                out.append((ids[n], 'BSB', eng, norm_render(eng)))
            else:
                miss += 1
    con.executemany('INSERT INTO hrendering VALUES (?,?,?,?)', out)
    return len(out), miss


def study(con, key, versions=('BSB', 'TAHOT')):
    rows = con.execute('SELECT * FROM hword WHERE key=? ORDER BY id', (key,)).fetchall()
    if not rows:
        return None
    lemma = Counter((r['lemma'], r['lex_gloss']) for r in rows).most_common(1)[0][0]
    by_book = OrderedDict((b, 0) for b in OT)
    for r in rows:
        by_book[r['book']] += 1
    names = sense_labels(x['norm'] for x in con.execute(
        'SELECT r.norm FROM hrendering r JOIN hword w ON w.id = r.word_id WHERE w.key = ? AND r.version IN (%s)'
        % ','.join('?' * len(versions)), (key,) + tuple(versions)))
    rings = []
    for v in versions:
        labs = Counter()
        refs = {}
        forms = {}
        aligned = 0
        for r in rows:
            x = con.execute('SELECT norm, english FROM hrendering WHERE word_id=? AND version=?', (r['id'], v)).fetchone()
            if not x:
                continue
            aligned += 1
            lab = sense_key(x['norm'])
            labs[lab] += 1
            refs.setdefault(lab, []).append('%s %d:%d' % (r['book'], r['ch'], r['vs']))
            forms.setdefault(lab, Counter())[x['english']] += 1
        rings.append({'version': v, 'aligned': aligned, 'unaligned': len(rows) - aligned,
                      'slices': [{'label': names[l], 'count': n, 'refs': refs[l],
                                  'forms': [f for f, _ in forms[l].most_common()]} for l, n in labs.most_common()]})
    return {'key': key, 'lemma': lemma[0], 'gloss': lemma[1], 'count': len(rows),
            'by_book': [{'book': b, 'count': n} for b, n in by_book.items() if n], 'rings': rings}


def _tidy(e):
    if not e:
        return e
    return re.sub(r'\s+', ' ', re.sub(r'[<>]', '', e).replace('/', ' ')).strip()


def concordance(con, key, versions=('BSB', 'TAHOT')):
    out = []
    for r in con.execute('SELECT * FROM hword WHERE key=? ORDER BY id', (key,)):
        rend = {x['version']: x['english'] for x in con.execute(
            'SELECT version, english FROM hrendering WHERE word_id=?', (r['id'],))}
        out.append({'ref': '%s %d:%d' % (r['book'], r['ch'], r['vs']), 'book': r['book'], 'ch': r['ch'], 'vs': r['vs'],
                    'greek': r['hebrew'].replace('/', '').replace('\\', ''), 'translit': r['translit'].replace('/', ''),
                    'morph': r['morph'], 'gloss': r['gloss'], 'renderings': {v: _tidy(rend.get(v)) for v in versions}})
    return out


def wheel(con, key):
    """Same shape as api.wheel, for the static wheel pages."""
    s = study(con, key)
    if not s:
        return None
    return {'lemma': {'strongs': key, 'lemma': s['lemma'], 'gloss': s['gloss'], 'count': s['count']},
            'scope': 'OT', 'occurrences': s['count'], 'rings': s['rings']}
