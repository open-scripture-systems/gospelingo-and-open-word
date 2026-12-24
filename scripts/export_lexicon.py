"""Export every NT lemma for the static Word Study page in one pass (no per-lemma queries).

Per lemma: Greek, gloss, Strong's, occurrences (as compact ints book*1e6+ch*1e3+vs), counts by book, top forms,
and per translation the sense label of each occurrence (index into a short label list, -1 if not aligned),
plus other lemmas the BSB renders with the same main word, and (index 11, after the four Hebrew-only fields 7 to 10, left null here) the Abbott-Smith entry from STEPBible TBESG
as [safe html, source] when data/raw/tbesg/tbesg.txt is there (scripts/fetch_data.sh, scripts/tbesg.py).
"""
import json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
from ows import api
from ows.build import BOOKS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tbesg

V = ('BSB', 'ULT', 'UST', 'TAGNT')
TOP = 9
con = api.connect()
occ = defaultdict(list); forms = defaultdict(Counter); spell = {}; info = {}
for r in con.execute('SELECT id, skey, bookno, ch, vs, greek, morph, lemma, lex_gloss FROM word ORDER BY id'):
    occ[r['skey']].append((r['id'], r['bookno'] * 1000000 + r['ch'] * 1000 + r['vs']))
    forms[r['skey']][r['morph']] += 1
    spell.setdefault((r['skey'], r['morph']), Counter())[r['greek'].replace('¶', '').strip(' .,;·').lower()] += 1
    info.setdefault(r['skey'], Counter())[(r['lemma'], r['lex_gloss'])] += 1
sense = {v: {} for v in V}
said = defaultdict(list)  # word id -> its normalized renderings, for the labels
for r in con.execute('SELECT word_id, version, norm FROM rendering'):
    if r['version'] in sense:
        sense[r['version']][r['word_id']] = api.sense_key(r['norm'])
        said[r['word_id']].append(r['norm'])
bsb_by_label = defaultdict(Counter)
for sk, items in occ.items():
    for wid, _ in items:
        lab = sense['BSB'].get(wid)
        if lab:
            bsb_by_label[lab][sk] += 1
out = {'books': BOOKS, 'versions': V, 'lemmas': {}}
for sk, items in occ.items():
    (lem, gloss), _ = info[sk].most_common(1)[0]
    by = [0] * len(BOOKS)
    for _, ref in items:
        by[ref // 1000000] += 1
    names = api.sense_labels(norm for wid, _ in items for norm in said[wid])
    rings = {}
    for v in V:
        labs = [sense[v].get(wid) for wid, _ in items]
        top = [l for l, _ in Counter(l for l in labs if l).most_common(TOP)]
        idx = {l: i for i, l in enumerate(top)}
        rings[v] = [top, [idx.get(l, len(top)) if l else -1 for l in labs]]  # len(top) means "other"
    main = rings['BSB'][0][0] if rings['BSB'][0] else None
    same = [[o, n] for o, n in bsb_by_label[main].most_common(12) if o != sk and n >= 2][:6] if main else []
    for v in V:
        rings[v][0] = [names[l] for l in rings[v][0]]  # the page shows these; grouping above is by key
    out['lemmas'][sk] = [lem, gloss, [ref for _, ref in items], by,
                         [[c, spell[(sk, c)].most_common(1)[0][0], n] for c, n in forms[sk].most_common(10)],
                         rings, same]
TBESG = 'data/raw/tbesg/tbesg.txt'
if os.path.exists(TBESG):
    defs = tbesg.load(TBESG, set(out['lemmas']))
    for sk, e in out['lemmas'].items():
        if sk in defs:
            e.extend([None] * (11 - len(e)))
            e.append(list(defs[sk]))
    print(len(defs), 'Abbott-Smith entries')
else:
    print('no', TBESG, '(run scripts/fetch_data.sh): the Word Study page will have no lexicon entries')
dst = 'frontends/lexicon.json'
json.dump(out, open(dst, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(out['lemmas']), 'lemmas', os.path.getsize(dst), 'bytes')
