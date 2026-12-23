"""Word links for the Gospelingo verse units, read from bcv-commons part-alignments (made by anaf), for every Bible of the app.

Every Bible of the app is linked word by word to the same Greek and Hebrew words by anaf (https://github.com/bcv-commons/anaf),
and bcv-commons publishes those links as a dataset (https://huggingface.co/datasets/bcv-commons/part-alignments, CC BY 4.0,
source analysis from MACULA Greek and Hebrew, Clear Bible, CC BY 4.0). Two Bibles linked to the same original word are linked to
each other through it, so any pair of the app's languages gets a word-for-word breakdown: for each piece of a verse in the
language being learned, the words of the learner's own Bible that stand for the same Greek or Hebrew words. This is how the
New Testament and the Old Testament verses of every pair get word links without an aligner of our own.

Only the data is used. No code of anaf is copied here (anaf's own code is MIT since 2026-12-16, commit 3add1f1a): the file format and the
"stem" fold rule (a word's target words are its carrying part's links) are written from the dataset card. The tokenizer every
position refers to, bcv_tokenize.py, is CC0 1.0 (bcv-commons/bibles) and is read from the downloaded dataset at the pinned
revision, never vendored.

    python3 scripts/anaf_links.py --fetch      download the files of the five books into data/raw/anaf (gitignored)
    python3 scripts/anaf_links.py --refresh    write data/concordance/anaf-links.json from them and the app's verses
    python3 scripts/anaf_links.py              check data/concordance/anaf-links.json against the app's verses (make check)

Before positions are used, each verse is checked to be the same text anaf aligned: the chapter text fingerprint (anaf's own
fingerprint v1, through the CC0 tokenizer) of every chapter the units use was compared on 2026-12-15 (see
data/concordance/README.md), and the tokens of each verse are pinned here by a hash, so a later change of a verse's text is
caught instead of shifting every link.
"""
import hashlib, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'anaf')
OUT = os.path.join(ROOT, 'data', 'concordance', 'anaf-links.json')
LEARN = os.path.join(ROOT, 'frontends', 'learn')
DATASET = 'bcv-commons/part-alignments'
META_DATASET = 'bcv-commons/part-alignments-meta'
REVISION = 'd3c3b168e0e9e3050c19fe8aa276da3ffe3bbde4'  # part-alignments, 2026-12-15T05:20:58Z
META_REVISION = 'main'
# The app's language -> the anaf edition of the same Bible, its folder and its verse map (from the language's _editions.json).
EDITIONS = {
    'en': ('eng_BSB', 'e/eng/eng_BSB', '_versification_eng+3JN1-14+REV12-17esv'),
    'ja': ('jpnm', 'j/jpn/jpnm', '_versification_eng+3JN1-14+REV12-17'),
    'es': ('spa_pdt', 's/spa/spa_pdt', '_versification_eng+2CO13-13'),
    'zh': ('cmn_cbs', 'c/cmn/cmn_cbs', '_versification_eng'),
    'ur': ('urd_oucv', 'u/urd/urd_oucv', '_versification_eng+REV12-17'),
}
BOOKS = {'Gen': 'GEN', 'Psa': 'PSA', 'Mat': 'MAT', 'Jhn': 'JHN', 'Rom': 'ROM'}
UNJOINED = ('ja', 'zh')  # written with no space between words
# Verses where the app's text has words anaf's copy does not: (language, verse) -> the app's tokens anaf's copy lacks at the start.
# The Berean Standard Bible of the app keeps Psalm 23's heading in verse 1; anaf's copy (bible.helloao.org, its "descriptive"
# text left out) does not: with the heading taken off, the chapter's fingerprint is anaf's (87a71, checked 2026-12-15).
LEAD = {('en', 'Psa.23.1'): ['A', 'Psalm', 'of', 'David']}


def _url(dataset, rev, path):
    return 'https://huggingface.co/datasets/%s/resolve/%s/%s' % (dataset, rev, path)


def _get(dataset, rev, path, dest):
    if os.path.exists(dest):
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(_url(dataset, rev, path)) as r:
        data = r.read()
    with open(dest, 'wb') as f:
        f.write(data)


def fetch():
    _get(DATASET, REVISION, 'bcv_tokenize.py', os.path.join(RAW, 'bcv_tokenize.py'))
    for book in BOOKS.values():
        _get(DATASET, REVISION, '_index/%s.json' % book, os.path.join(RAW, '_index', book + '.json'))
    for lang, (ed, folder, vmap) in EDITIONS.items():
        fp = os.path.join(RAW, folder, '_fingerprints.txt')
        _get(DATASET, REVISION, folder + '/_fingerprints.txt', fp)
        names = {l.split()[0]: l.split()[1] for l in open(fp, encoding='utf8') if l.strip()}
        for book in BOOKS.values():
            name = '%s_%s' % (book, names[book])
            _get(DATASET, REVISION, '%s/%s.json' % (folder, name), os.path.join(RAW, folder, name + '.json'))
            _get(META_DATASET, META_REVISION, '%s/%s.meta.json' % (folder, name), os.path.join(RAW, folder, name + '.meta.json'))
            _get(DATASET, REVISION, '_index/verses/%s/%s.json' % (vmap, book), os.path.join(RAW, '_index', 'verses', vmap, book + '.json'))
    print('fetched into', os.path.relpath(RAW, ROOT))


def tokenizer():
    sys.path.insert(0, RAW)
    import bcv_tokenize
    return bcv_tokenize


def strong(lexeme, testament):
    """anaf's lexeme (a Strong's number: "2316", Hebrew "0430" or "1254a") as the app writes it: G2316, H430, H1254."""
    digits = ''.join(c for c in lexeme.split('+')[0] if c.isdigit())
    return ('H' if testament == 'OT' else 'G') + str(int(digits)) if digits else ''


def spans(text, toks):
    """Where each token stands in the verse: (start, end) character offsets, read in order. The tokenizer drops combining
    marks (Urdu harakat), so tokens are found in the text with those marks left out and mapped back, marks included."""
    import unicodedata
    kept = [i for i, c in enumerate(text) if not unicodedata.combining(c)]
    bare = ''.join(text[i] for i in kept)
    out, at = [], 0
    for t in toks:
        i = bare.find(t, at)
        assert i >= 0, (t, text)
        s, e = kept[i], kept[i + len(t) - 1] + 1
        while e < len(text) and unicodedata.combining(text[e]):
            e += 1
        out.append((s, e))
        at = i + len(t)
    return out


def app_verses():
    """{lang: {ref: (text, [piece texts])}} for the unit verses, as the app shows them."""
    pv = json.load(open(os.path.join(LEARN, 'pair-verses.json'), encoding='utf8'))['texts']
    out = {}
    eng = json.load(open(os.path.join(LEARN, 'text-eng.json'), encoding='utf8'))['verses']
    out['en'] = {r: (t, None) for r, t in eng.items()}
    for lang in ('ja', 'es', 'zh', 'ur'):
        if lang in pv:
            out[lang] = {r: (t, None) for r, t in pv[lang]['verses'].items()}
    return out


def refresh():
    T = tokenizer()
    verses = app_verses()
    refs = list(verses['en'])
    index, labels = {}, {}
    for book in BOOKS.values():
        index[book] = json.load(open(os.path.join(RAW, '_index', book + '.json'), encoding='utf8'))
    result = {}
    for lang, (ed, folder, vmap) in EDITIONS.items():
        names = {l.split()[0]: l.split()[1] for l in open(os.path.join(RAW, folder, '_fingerprints.txt'), encoding='utf8') if l.strip()}
        for ob, book in BOOKS.items():
            name = '%s_%s' % (book, names[book])
            main = json.load(open(os.path.join(RAW, folder, name + '.json'), encoding='utf8'))
            meta = json.load(open(os.path.join(RAW, folder, name + '.meta.json'), encoding='utf8'))
            lab = json.load(open(os.path.join(RAW, '_index', 'verses', vmap, book + '.json'), encoding='utf8'))
            keys = list(index[book])
            assert len(main) == len(keys) == len(lab), (lang, book)
            for n, key in enumerate(keys):
                ref = '%s.%s' % (ob, lab[n].replace(':', '.'))
                if ref not in refs or ref not in verses.get(lang, {}):
                    continue
                text = verses[lang][ref][0]
                toks = T.tokenize(text)
                lead = LEAD.get((lang, ref), [])
                assert toks[:len(lead)] == lead, (lang, ref)
                entries = [e.split(':', 1) for e in main[n].split()]
                method, conf = meta['method'][n], meta['conf'][n]
                by_unit = {}
                for i, (u, span) in enumerate(entries):
                    pos = []
                    for part in span.split(','):
                        a, _, b = part.partition('-')
                        pos += [x + len(lead) for x in range(int(a), int(b or a) + 1)]
                    by_unit[int(u)] = (pos, method[i] if i < len(method) else '', conf[i] if i < len(conf) else '')
                testament = 'OT' if ob in ('Gen', 'Psa') else 'NT'
                rec = result.setdefault(ref, {}).setdefault(lang, {'tokens_sha': hashlib.sha256(' '.join(toks).encode('utf8')).hexdigest()[:12],
                                                                    'n': len(toks), 'links': []})
                for t, (tkey, lexeme, content, carrier) in enumerate(index[book][key]['tokens']):
                    if carrier not in by_unit:  # the "stem" fold: a source word's target words are its carrying part's links
                        continue
                    pos, m, c = by_unit[carrier]
                    assert all(p < len(toks) for p in pos), (lang, ref, pos, len(toks))
                    sp = spans(text, toks)
                    rec['links'].append([tkey, strong(lexeme, testament), content, pos, [list(sp[p]) for p in pos], m, int(c or 0)])
    for ref in result:
        for lang, rec in result[ref].items():
            rec['links'].sort(key=lambda x: x[0])
    doc = {'about': 'Word links of the Gospelingo unit verses in every Bible of the app, read from bcv-commons part-alignments (made by anaf). '
                    'For each verse and language: tokens_sha and n pin the verse\'s tokens (bcv_tokenize v3); links are [source word key '
                    '(MACULA, BBCCCVVVWWW), Strong\'s number, content word 1 or 0, target token positions, the same as [start, end] character offsets in the verse, anaf method (E/e eflomal strong/weak, '
                    'G/g gloss, f gapfill), conf (number of methods agreeing)]. Written by scripts/anaf_links.py --refresh.',
           'source': {'dataset': 'https://huggingface.co/datasets/' + DATASET, 'revision': REVISION,
                      'licence': 'CC BY 4.0', 'credit': 'Word links: bcv-commons part-alignments (anaf), CC BY 4.0; source analysis: MACULA Greek and Hebrew, Clear Bible, CC BY 4.0',
                      'editions': {k: v[0] for k, v in EDITIONS.items()}},
           'verses': result}
    with open(OUT, 'w', encoding='utf8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    print('wrote', os.path.relpath(OUT, ROOT), len(result), 'verses')


def pieces_of(text, pieces, toks, joiner):
    """For each piece of a verse, the token positions it holds (a token belongs to the piece its first letter is in)."""
    sp = spans(text, toks)
    bounds, at = [], 0
    for p in pieces:
        i = text.find(p, at)
        assert i >= 0, (p, text)
        bounds.append((i, i + len(p)))
        at = i + len(p)
    return [[k for k, (a, _) in enumerate(sp) if s <= a < e] for (s, e) in bounds]


def form(text, toks, pos):
    """The words at some token positions as they stand in the verse: one run is cut from the text, runs apart joined by …"""
    if not pos:
        return ''
    sp = spans(text, toks)
    pos = sorted(set(pos))
    runs, cur = [], [pos[0]]
    for p in pos[1:]:
        if p == cur[-1] + 1:
            cur.append(p)
        else:
            runs.append(cur); cur = [p]
    runs.append(cur)
    return ' … '.join(text[sp[r[0]][0]:sp[r[-1]][1]] for r in runs)


def check():
    """The committed links still fit the app's verses: same tokens, every position inside the verse."""
    T = tokenizer() if os.path.exists(os.path.join(RAW, 'bcv_tokenize.py')) else None
    doc = json.load(open(OUT, encoding='utf8'))
    verses = app_verses()
    n = 0
    for ref, langs in doc['verses'].items():
        for lang, rec in langs.items():
            text = verses[lang][ref][0]
            if T:
                toks = T.tokenize(text)
                assert hashlib.sha256(' '.join(toks).encode('utf8')).hexdigest()[:12] == rec['tokens_sha'], (lang, ref, 'the verse text changed: run --refresh')
            for l in rec['links']:
                assert all(0 <= p < rec['n'] for p in l[3]), (lang, ref, l)
            n += len(rec['links'])
    print('anaf links OK:', len(doc['verses']), 'verses,', n, 'links')


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
    elif '--refresh' in sys.argv:
        refresh()
    else:
        check()
