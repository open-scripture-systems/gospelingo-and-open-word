"""Query layer over data/ows.sqlite: lemma lookup, concordance, interlinear verse, translation wheel."""
import os, re, sqlite3
from collections import Counter, OrderedDict

from .build import DB, BOOKS

STOP = set('a an the of to for in on with by from at as into unto upon about this that these those it its '
           'he him his she her they them their we us our you your i me my is are was were be been being '
           'will shall would should may might can could do does did has have had and or but not no who whom '
           'which what whose so then there here also even according'.split())
IRREGULAR = {'dwelt': 'dwell', 'dwelled': 'dwell', 'dwelling': 'dwell', 'dwells': 'dwell', 'lived': 'live',
             'living': 'live', 'lives': 'live', 'righteously': 'righteous', 'justly': 'just'}


# Verb forms the cutting below cannot join: one verb a line, plain form first (scripts/verb_forms.py makes the file)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verb_forms.txt')) as _f:
    VERB_FORMS = {w: line.split()[0] for line in _f for w in line.split()}


# "to found" a city, "the saw" and "a rose" are no past forms of find, see and rise
OWN_WORDS = {('to', 'found'), ('will', 'found'), ('a', 'saw'), ('the', 'saw'), ('a', 'rose')}


def connect(path=DB):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


def normalize_strongs(s):
    m = re.match(r'^\s*([GgHh])0*(\d{1,5})', s or '')
    if not m:
        raise ValueError('expected a Strong\'s number like G4637')
    return '%s%04d' % (m.group(1).upper(), int(m.group(2)))


def cut(w):
    """A word without its "ing" or "ed"."""
    for suf in ('ing', 'ed'):
        if w.endswith(suf) and len(w) > len(suf) + 3:
            return w[:-len(suf)]
    return w


def sense_key(norm):
    """Group key for the wheel: content words, lightly stemmed ("will dwell", "dwelling" -> "dwell"), the forms of one verb
    under its plain form ("received", "receiving" -> "receive"; "took" -> "take").

    A key only groups. The stem is often no English word ("belov"), so show sense_labels(...)[key], not the key."""
    said = norm.split()
    words = [(before, w) for before, w in zip([''] + said, said) if w not in STOP]
    if not words:
        return norm or '(not rendered)'
    out = [w if (before, w) in OWN_WORDS else VERB_FORMS.get(w) or cut(IRREGULAR.get(w, w)) for before, w in words]
    last = out[-1]
    if last.endswith('ies') and len(last) > 5:
        out[-1] = last[:-3] + 'y'
    elif last.endswith('s') and len(last) > 4 and not last.endswith(('ss', 'us', 'is')):
        out[-1] = last[:-1]
    return ' '.join(out)


def sense_labels(norms):
    """{sense key: the words to show for it}, from the normalized renderings of one Greek or Hebrew word.

    The key itself when each of its words is really used in the group ("dwell" for "will dwell" and "dwelling"), else the
    group's commonest rendering without its small words ("beloved" for the key "belov"). Two groups never get the same
    label, because every label has its own group's key."""
    groups = {}
    for norm in norms:
        key = sense_key(norm)
        said = ' '.join(w for w in norm.split() if w not in STOP) or key
        groups.setdefault(key, Counter())[said] += 1
    out = {}
    for key, said in groups.items():
        used = set(w for s in said for w in s.split())
        out[key] = key if used.issuperset(key.split()) else min(said, key=lambda s: (-said[s], s))
    return out


def lemma(con, strongs):
    sk = normalize_strongs(strongs)
    r = con.execute('SELECT lemma, lex_gloss, count(*) n FROM word WHERE skey=? GROUP BY lemma, lex_gloss '
                    'ORDER BY n DESC', (sk,)).fetchall()
    if not r:
        return None
    return {'strongs': sk, 'lemma': r[0]['lemma'], 'gloss': r[0]['lex_gloss'],
            'count': sum(x['n'] for x in r)}


def _scope(book):
    if not book:
        return '', ()
    if book not in BOOKS:
        raise ValueError('unknown book %r, use one of %s' % (book, ', '.join(BOOKS)))
    return ' AND w.book = ?', (book,)


def concordance(con, strongs, book=None, versions=('BSB', 'ULT')):
    sk = normalize_strongs(strongs)
    where, args = _scope(book)
    words = con.execute('SELECT * FROM word w WHERE w.skey=?' + where + ' ORDER BY w.id', (sk,) + args).fetchall()
    out = []
    for w in words:
        rend = {r['version']: r['english'] for r in con.execute(
            'SELECT version, english FROM rendering WHERE word_id=?', (w['id'],))}
        out.append({'ref': '%s %d:%d' % (w['book'], w['ch'], w['vs']), 'book': w['book'], 'ch': w['ch'],
                    'vs': w['vs'], 'wn': w['wn'], 'greek': w['greek'], 'translit': w['translit'],
                    'morph': w['morph'], 'gloss': w['gloss_en'],
                    'renderings': {v: rend.get(v) for v in versions}})
    return out


def wheel(con, strongs, book=None, versions=('BSB', 'ULT', 'UST', 'TAGNT')):
    """Per version, how the occurrences are rendered, grouped by sense_key, largest first."""
    sk = normalize_strongs(strongs)
    where, args = _scope(book)
    total = con.execute('SELECT count(*) FROM word w WHERE w.skey=?' + where, (sk,) + args).fetchone()[0]
    rings = []
    found = {v: con.execute('SELECT w.book, w.ch, w.vs, r.english, r.norm FROM word w JOIN rendering r '
                            'ON r.word_id = w.id AND r.version = ? WHERE w.skey = ?' + where + ' ORDER BY w.id',
                            (v, sk) + args).fetchall() for v in versions}
    names = sense_labels(r['norm'] for rows in found.values() for r in rows)  # one label for a group in every ring
    for v, rows in found.items():
        groups = OrderedDict()
        for r in rows:
            g = groups.setdefault(sense_key(r['norm']), {'refs': [], 'forms': Counter()})
            g['refs'].append('%s %d:%d' % (r['book'], r['ch'], r['vs']))
            g['forms'][r['english']] += 1
        slices = sorted(({'label': names[k], 'count': len(g['refs']), 'refs': g['refs'],
                          'forms': [f for f, _ in g['forms'].most_common()]} for k, g in groups.items()),
                        key=lambda s: (-s['count'], s['label']))
        rings.append({'version': v, 'aligned': len(rows), 'unaligned': total - len(rows), 'slices': slices})
    return {'lemma': lemma(con, sk), 'scope': book or 'NT', 'occurrences': total, 'rings': rings}


def verse(con, book, ch, vs, versions=('BSB', 'ULT')):
    words = con.execute('SELECT * FROM word WHERE book=? AND ch=? AND vs=? ORDER BY wn', (book, ch, vs)).fetchall()
    out = []
    for w in words:
        rend = {r['version']: r['english'] for r in con.execute(
            'SELECT version, english FROM rendering WHERE word_id=?', (w['id'],))}
        out.append({'wn': w['wn'], 'greek': w['greek'], 'translit': w['translit'], 'strongs': w['skey'],
                    'lemma': w['lemma'], 'morph': w['morph'], 'gloss': w['gloss_en'],
                    'renderings': {v: rend.get(v) for v in versions}})
    return {'ref': '%s %d:%d' % (book, ch, vs), 'words': out}


def sources(con):
    return [dict(r) for r in con.execute('SELECT * FROM source')]
