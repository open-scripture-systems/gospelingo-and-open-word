"""Full word study for one lemma, from open data: where it occurs, its forms, how it is rendered, and other
Greek words that open translations render the same way (a translation-based synonym list)."""
from collections import Counter, OrderedDict

from .api import normalize_strongs, lemma as lemma_info, wheel, sense_key
from .build import BOOKS
from .filters import parse_morph


def study(con, strongs, versions=('BSB', 'ULT', 'UST', 'TAGNT'), same_limit=8):
    sk = normalize_strongs(strongs)
    info = lemma_info(con, sk)
    if not info:
        return None
    rows = con.execute('SELECT book, ch, vs, greek, morph FROM word WHERE skey=? ORDER BY id', (sk,)).fetchall()
    by_book = OrderedDict((b, 0) for b in BOOKS)
    forms = Counter()
    form_text = {}
    for r in rows:
        by_book[r['book']] += 1
        forms[r['morph']] += 1
        g = r['greek'].replace('¶', '').strip(' .,;·')
        form_text.setdefault(r['morph'], Counter())[g.lower()] += 1
    form_list = [{'code': code, 'parse': parse_morph(code), 'count': n,
                  'spelling': form_text[code].most_common(1)[0][0]} for code, n in forms.most_common()]
    w = wheel(con, sk, None, versions)
    bsb = next((r for r in w['rings'] if r['version'] == 'BSB'), None)
    same = []
    if bsb and bsb['slices']:
        shown = bsb['slices'][0]['label']
        top = sense_key(shown)
        cand = Counter()
        said = [r[0] for r in con.execute("SELECT DISTINCT norm FROM rendering WHERE version = 'BSB'") if sense_key(r[0]) == top]
        for r in con.execute("SELECT w.skey FROM rendering r JOIN word w ON w.id = r.word_id WHERE r.version = 'BSB' "
                             "AND w.skey != ? AND r.norm IN (%s)" % ','.join('?' * len(said)), [sk] + said):
            cand[r['skey']] += 1
        for other, n in [(o, c) for o, c in cand.most_common() if c >= 2][:same_limit]:
            li = lemma_info(con, other)
            same.append({'strongs': other, 'lemma': li['lemma'], 'gloss': li['gloss'], 'count': li['count'],
                         'rendered_same': n, 'as': shown})
    return {'lemma': info, 'by_book': [{'book': b, 'count': n} for b, n in by_book.items() if n],
            'forms': form_list, 'wheel': w, 'same_rendering': same,
            'first': ['%s %d:%d' % (r['book'], r['ch'], r['vs']) for r in rows[:1]]}
