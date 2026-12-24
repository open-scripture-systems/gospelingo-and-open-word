"""Grammar highlighting for a passage ("visual filters"): parse Robinson style codes from TAGNT and match rules.

A rule is a dict of field -> allowed values, plus a colour and a name, for example
  {"name": "Commands", "color": "#c27a1f", "where": {"pos": ["verb"], "mood": ["imperative"]}}
Fields: pos, tense, voice, mood, person, case, number, gender, lemma, strongs.
"""
import re

POS = {'N': 'noun', 'V': 'verb', 'A': 'adjective', 'T': 'article', 'CONJ': 'conjunction', 'P': 'pronoun',
       'R': 'pronoun', 'PREP': 'preposition', 'ADV': 'adverb', 'PRT': 'particle', 'D': 'pronoun',
       'I': 'pronoun', 'F': 'pronoun', 'S': 'pronoun', 'X': 'pronoun', 'Q': 'pronoun', 'K': 'pronoun',
       'C': 'pronoun', 'COND': 'conjunction', 'INJ': 'interjection'}
TENSE = {'P': 'present', 'I': 'imperfect', 'F': 'future', 'A': 'aorist', 'R': 'perfect', 'L': 'pluperfect'}
VOICE = {'A': 'active', 'M': 'middle', 'P': 'passive', 'E': 'middle or passive', 'D': 'middle deponent',
         'O': 'passive deponent', 'N': 'middle or passive deponent', 'Q': 'impersonal active', 'X': 'no voice'}
MOOD = {'I': 'indicative', 'S': 'subjunctive', 'O': 'optative', 'M': 'imperative', 'N': 'infinitive', 'P': 'participle'}
CASE = {'N': 'nominative', 'G': 'genitive', 'D': 'dative', 'A': 'accusative', 'V': 'vocative'}
NUMBER = {'S': 'singular', 'P': 'plural'}
GENDER = {'M': 'masculine', 'F': 'feminine', 'N': 'neuter'}
PERSON = {'1': 'first', '2': 'second', '3': 'third'}

VERB = re.compile(r'^V-2?([PIFARL])([AMPEDONQX])([ISOMNP])(?:-(?:([123])([SP])|([NGDAV])([SP])([MFN])))?')
NOMINAL = re.compile(r'-(?:[123])?([NGDAV])([SP])([MFN])?')


def parse_morph(code):
    code = (code or '').split(' + ')[0].strip()
    head = code.split('-')[0]
    out = {'pos': POS.get(head, head.lower() or 'unknown'), 'code': code}
    m = VERB.match(code)
    if m:
        t, v, mo, pe, nu, ca, nu2, ge = m.groups()
        out.update(tense=TENSE[t], voice=VOICE[v], mood=MOOD[mo])
        if pe:
            out.update(person=PERSON[pe], number=NUMBER[nu])
        if ca:
            out.update(case=CASE[ca], number=NUMBER[nu2], gender=GENDER[ge])
        return out
    m = NOMINAL.search(code)
    if m and head != 'V':
        out['case'] = CASE[m.group(1)]
        out['number'] = NUMBER[m.group(2)]
        if m.group(3):
            out['gender'] = GENDER[m.group(3)]
    return out


def matches(word, where):
    """word: dict with parsed morph fields plus lemma and strongs."""
    for field, allowed in where.items():
        if isinstance(allowed, str):
            allowed = [allowed]
        if word.get(field) not in allowed:
            return False
    return True


def parse_range(spec):
    """'Mat.5.1-7.29', 'Mat.5', 'Mat.5-7.10' or 'Jhn.1.1-18' -> (book, (ch, vs), (ch, vs))."""
    m = re.match(r'^([1-3]?[A-Za-z]{2,3})\.(\d+)(?:\.(\d+))?(?:-(\d+)(?:\.(\d+))?)?$', spec.strip())
    if not m:
        raise ValueError('expected a range like Mat.5.1-7.29, Mat.5 or Jhn.1.1-18')
    book, c1, v1, x, y = m.groups()
    c1 = int(c1)
    if v1 is None:
        start, end = (c1, 1), (int(x) if x else c1, int(y) if y else 999)
    else:
        start = (c1, int(v1))
        if x is None:
            end = start
        elif y is None:
            end = (c1, int(x))
        else:
            end = (int(x), int(y))
    if end < start:
        raise ValueError('the range %s ends before it starts' % spec.strip())
    return book, start, end


def passage(con, spec, rules=(), versions=('BSB',)):
    from .build import BOOKS
    book, (c1, v1), (c2, v2) = parse_range(spec)
    if book not in BOOKS:
        raise ValueError('unknown book %r' % book)
    rows = con.execute('SELECT * FROM word WHERE book=? AND (ch*1000+vs) BETWEEN ? AND ? ORDER BY ch, vs, wn',
                       (book, c1 * 1000 + v1, c2 * 1000 + v2)).fetchall()
    verses, counts = [], {r['name']: 0 for r in rules}
    for w in rows:
        ref = '%s %d:%d' % (w['book'], w['ch'], w['vs'])
        if not verses or verses[-1]['ref'] != ref:
            verses.append({'ref': ref, 'words': []})
        p = parse_morph(w['morph'])
        p.update(lemma=w['lemma'], strongs=w['skey'])
        hits = [r['name'] for r in rules if matches(p, r['where'])]
        for h in hits:
            counts[h] += 1
        rend = {r['version']: r['english'] for r in con.execute(
            'SELECT version, english FROM rendering WHERE word_id=?', (w['id'],))}
        verses[-1]['words'].append({'greek': w['greek'], 'translit': w['translit'], 'gloss': w['gloss_en'],
                                    'morph': p, 'hits': hits, 'renderings': {v: rend.get(v) for v in versions}})
    return {'range': spec, 'verses': verses, 'counts': counts, 'words': len(rows)}
