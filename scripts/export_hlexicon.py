"""Export every Hebrew OT lemma (TAHOT, BSB renderings) for the Hebrew Word Study page, in the same shape as lexicon.json.

After the seven fields the Greek page has, a Hebrew entry carries three more, from the STEPBible brief lexicon TBESH
(CC BY 4.0; only its gloss, word class and word relations are used, never its "Meaning" text, which is from the
Online Bible abridged BDB): the word class code ("H:N-F": Hebrew noun, feminine; "A:V": Aramaic verb), the relation
STEPBible gives it ([kind, entry], for example ["meaning", "H0241G"] or ["aramaic", "H0776H"]; 0 when it has none),
and up to six other entries STEPBible ties to the same word (senses, spellings, the Hebrew or Aramaic twin), each
as [entry, language letter]. The eleventh field is the word's root family from the Open Scriptures Hebrew Bible
lexical index (CC BY 4.0), which files every word under its BDB root: [root letters, [[entry, part of speech], ...]]
with up to eight other words of that root that occur (names last), or 0.
"""
import json, re, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
from ows import api
from ows.hebrew import OT, NAMES, english_order, plain_form, root_families, base
from ows.build import RAW

V = ('BSB', 'TAHOT')
B36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def base36(n):
    s = ''
    while True:
        n, r = divmod(n, 36)
        s = B36[r] + s
        if not n:
            return s

RELATION = {'a Meaning of': 'meaning', 'in Aramaic of': 'aramaic', 'in Hebrew of': 'hebrew', 'a Spelling of': 'spelling',
            'a form of': 'form'}


def tbesh():
    """{entry: (relation text, the entry it points to, word class code, gloss)} from the brief lexicon."""
    out = {}
    path = os.path.join(RAW, 'lexicon', 'tbesh.txt')
    if not os.path.exists(path):
        return out
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            c = line.rstrip('\n').split('\t')
            if len(c) < 7 or not c[0].startswith('H') or not c[0][1:5].isdigit():
                continue
            key, _, how = c[1].partition('=')
            out[key.strip()] = (how.strip(), c[2].strip(), c[5].strip(), c[6].strip())
    return out


TOP = 9
FORMS = 4
TB = tbesh()
ROOTS = root_families(os.path.join(RAW, 'lexicon', 'oshb-lexical-index.xml'))
con = api.connect()
occ = defaultdict(list); forms = defaultdict(Counter); info = {}
for r in con.execute('SELECT id, key, bookno, ch, vs, hebrew, gloss, morph, lemma, lex_gloss FROM hword ORDER BY id'):
    occ[r['key']].append((r['id'], r['bookno'] * 1000000 + r['ch'] * 1000 + r['vs']))
    # one row per written form: cantillation and a closing maqqef do not make a different form, and the gloss reads
    # in English order ("in their ears", not "in ears their")
    forms[r['key']][(english_order(r['gloss'], r['morph']), plain_form(r['hebrew']))] += 1
    info.setdefault(r['key'], Counter())[(r['lemma'], r['lex_gloss'])] += 1
sense = {v: {} for v in V}
said = defaultdict(list)  # word id -> its normalized renderings, for the labels
for r in con.execute('SELECT word_id, version, norm FROM hrendering'):
    sense[r['version']][r['word_id']] = api.sense_key(r['norm'])
    said[r['word_id']].append(r['norm'])
bsb_by_label = defaultdict(Counter)
for k, items in occ.items():
    for wid, _ in items:
        lab = sense['BSB'].get(wid)
        if lab:
            bsb_by_label[lab][k] += 1
out = {'lang': 'he', 'books': OT, 'names': NAMES, 'versions': V, 'ring': ['TAHOT', 'BSB'], 'start': 'H2617A',
       'chips': ['H2617A', 'H0539', 'H7965G', 'H6664', 'H0571', 'H3519', 'H7307G', 'H8085'], 'lemmas': {}}
family = defaultdict(list)  # the entry a word points to (or itself) -> every entry of that word that occurs
def root_of(k):
    """The entry STEPBible ties this one to as the same word (a meaning, a spelling, its Aramaic), or itself."""
    t = TB.get(k)
    return t[1] if t and t[1] and t[0] in RELATION else k


for k in occ:
    family[root_of(k)].append(k)
by_base = defaultdict(list)  # Strong's number -> its entries that occur, most used first
for k in sorted(occ, key=lambda x: -len(occ[x])):
    by_base[base(k)].append(k)


def root_family(k):
    """[root, [[entry, part of speech], ...]]: other words filed under the same BDB root, each by its most used entry."""
    fam = ROOTS.get(base(k))
    if not fam:
        return 0
    words = [[by_base[n][0], pos] for n, pos in fam[1] if n != base(k) and by_base.get(n)]
    words.sort(key=lambda w: (w[1] == 'name', -len(occ[w[0]])))
    return [fam[0], words[:8]] if words else 0


for k, items in occ.items():
    (lem, gloss), _ = info[k].most_common(1)[0]
    how, root, cls, tgloss = TB.get(k, ('', '', '', ''))
    if tgloss and not cls.startswith('N:'):  # "ear: hearing" says which word this is; TAHOT alone says "hearing"
        gloss = tgloss
    kind = RELATION.get(how)
    relation = [kind, root] if kind and root != k and root in occ else 0
    kin = [[x, TB.get(x, ('', '', '', ''))[2][:1]] for x in sorted((x for x in family[root_of(k)] if x != k), key=lambda x: -len(occ[x]))[:6]]
    by = [0] * len(OT)
    for _, ref in items:
        by[ref // 1000000] += 1
    names = api.sense_labels(norm for wid, _ in items for norm in said[wid])
    rings = {}
    for v in V:
        labs = [sense[v].get(wid) for wid, _ in items]
        top = [l for l, _ in Counter(l for l in labs if l).most_common(TOP)]
        idx = {l: i for i, l in enumerate(top)}
        rings[v] = [top, [idx.get(l, len(top)) if l else -1 for l in labs]]
    main = rings['BSB'][0][0] if rings['BSB'][0] else None
    same = [[o, n] for o, n in bsb_by_label[main].most_common(12) if o != k and n >= 2][:6] if main else []
    for v in V:
        rings[v][0] = [names[l] for l in rings[v][0]]  # the page shows these; grouping above is by key
    refs = [ref for _, ref in items]
    enc = [refs[0]] + [b - a for a, b in zip(refs, refs[1:])]
    refs_s = '.'.join(base36(x) for x in enc)
    for v in V:
        rings[v][1] = ''.join('-' if i < 0 else str(i) for i in rings[v][1])
    out["lemmas"][k] = [lem or k, gloss, refs_s, 0,
                        [[g, h, n] for (g, h), n in forms[k].most_common(FORMS)], rings, same,
                        cls, relation, kin, root_family(k)]
# Index 11: the Brown-Driver-Briggs entry (Open Scriptures, CC BY 4.0, scripts/bdb.py) as [safe html, status], when the
# Lexical Index ties this Strong's number to one. Several BDB entries can share a number (חֶסֶד kindness and חֶסֶד shame):
# the one whose definitions share the most words with this entry's gloss comes first, cross-reference stubs last, at most 3.
BDB = os.path.join(RAW, 'lexicon', 'oshb-bdb.xml')
if os.path.exists(BDB):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bdb
    defs = bdb.load(BDB, os.path.join(RAW, 'lexicon', 'oshb-lexical-index.xml'))
    words = lambda t: set(re.findall(r'[a-z]{3,}', (t or '').lower()))
    n = 0
    for k, e in out['lemmas'].items():
        cands = defs.get(k[:5])
        if not cands:
            continue
        g = words(e[1])
        best = sorted(cands, key=lambda c: (c[1] == 'ref', -len(g & words(' '.join(re.findall(r'<b>([^<]*)</b>', c[0]))))))[:3]
        e.append(['<hr>'.join(h for h, _ in best), 'done' if all(st == 'done' for _, st in best) else 'draft'])
        n += 1
    print(n, 'BDB entries')
else:
    print('no', BDB, '(run scripts/fetch_data.sh): the Hebrew Word Study page will have no BDB entries')
out['chips'] = [next((k for k in sorted(out['lemmas']) if k.startswith(c[:5])), None) if c not in out['lemmas'] else c for c in out['chips']]
out['chips'] = [c for c in out['chips'] if c]
json.dump(out, open('frontends/hlexicon.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(out['lemmas']), 'lemmas', os.path.getsize('frontends/hlexicon.json'), 'bytes', 'chips', out['chips'])
