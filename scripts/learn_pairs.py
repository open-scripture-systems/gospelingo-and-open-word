"""Mix and match in the learning app (/learn/): "I speak X, I want to learn Y" for any two languages that have a Bible in
the app (Kentaro, 2026-12-10: "make the origin language and the target language mix and match").

The fixed courses stay as they are: Japanese for English speakers, English for Japanese speakers, and Spanish, Mandarin
Chinese and Urdu for English speakers each keep their own units, phrases and conversations. Every other pair gets the verse
units: the verses of the five units of the English course (learn_pack.EN_UNITS), read in the language being learned with the
learner's own Bible beside each verse as the help text, built back from its pieces, and kept on the review ladder as a whole
verse. The Bibles are verse-parallel, so this works for any pair. Where both languages of a pair have words in the partial
Strong's concordance (data/concordance/, see its README), the words of a verse are taught too, each meaning taken from the
learner's own Bible by its Strong's number; no meaning is made up.

Two files are written by this script from the downloaded Bibles in data/raw (gitignored; scripts/fetch_data.sh), and are kept
in git so a build needs nothing else:

    frontends/learn/pair-verses.json     the unit verses in the Spanish, Chinese, Japanese and Urdu Bibles of the app
    data/concordance/strongs.tsv          the partial concordance: one row for each Strong's number in each unit verse; its
                                          Japanese, Chinese and Urdu cells come from data/concordance/aligned.tsv
                                          (scripts/concordance_align.py), folded in here

    python3 scripts/learn_pairs.py --refresh     write both files again (needs data/raw and frontends/workspace/data)
    python3 scripts/learn_pairs.py               print what the two files hold

The English verses are in frontends/learn/text-eng.json already. No word of any verse is typed here.
"""
import csv, io, json, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEARN = os.path.join(ROOT, 'frontends', 'learn')
VERSES_FILE = os.path.join(LEARN, 'pair-verses.json')
PINYIN_FILE = os.path.join(LEARN, 'pinyin-ccb.json')  # scripts/learn_pinyin.py
# Courses of their own for English speakers that go on with the verse units after their hand-cut lessons (John 3:16-17).
EXTEND = ('es', 'zh')
CONC_DIR = os.path.join(ROOT, 'data', 'concordance')
CONC_FILE = os.path.join(CONC_DIR, 'strongs.tsv')
RAW = os.path.join(ROOT, 'data', 'raw')
WS_T = os.path.join(ROOT, 'frontends', 'workspace', 'data', 't')
LANGS = ('en', 'ja', 'es', 'zh', 'ur')
OWN = {'en': 'English', 'ja': '日本語', 'es': 'Español', 'zh': '中文', 'ur': 'اردو'}  # each language's name in itself, where its course has none  # every language with a Bible in the app, in the order the picker lists them
CONC_LANGS = LANGS
# The eBible.org USFM files of the two Bibles whose verses are kept beside the app (as text-spa-pdt.json and
# text-cmn-ccb.json keep John 3:16-17): the book's file in each zip.
USFM = {'spapddpt': ('spapddpt-usfm/spapddpt_usfm.zip', {'Gen': '02-GEN', 'Psa': '20-PSA', 'Mat': '70-MAT', 'Jhn': '73-JHN', 'Rom': '75-ROM'}),
        'cmncbs': ('cmncbs-usfm/cmncbs_usfm.zip', {'Gen': '02-GEN', 'Psa': '20-PSA', 'Mat': '46-MAT', 'Jhn': '49-JHN', 'Rom': '51-ROM'}),
        'cmncbt': ('cmncbt-usfm/cmncbt_usfm.zip', {'Gen': '02-GEN', 'Psa': '20-PSA', 'Mat': '46-MAT', 'Jhn': '49-JHN', 'Rom': '51-ROM'})}
BOOK_EN = {'Gen': 'Genesis', 'Psa': 'Psalm', 'Mat': 'Matthew', 'Jhn': 'John', 'Rom': 'Romans'}
# Strong's numbers of words that carry grammar more than meaning (articles, conjunctions, prepositions, pronouns, particles):
# not taught as words, though their rows stay in the concordance.
STOP = set(('G3588 G2532 G1161 G1063 G3754 G846 G1722 G1519 G2443 G3361 G3756 G1537 G1223 G4314 G575 G1909 G3778 G1473 G4771 '
            'G5620 G235 G3779 G3739 G1438 G5613 G2531 G3767 G1487 G302 G5100 G3326 G5228 G1565 G4862 G2193 G3844 G1699 G4675 G3450 '
            'G4571 G3165 G2248 G2254 G2257 G5209 G5213 G5216 G3427 G1700 G4671 G4675 G2249 G5210 G846 G3739 '
            'H853 H3588 H834 H3808 H5921 H413 H4480 H5973 H1571 H389 H3605 H3651 H2088 H1931 H589 H859 H3027 H6440 H8033 H854 H996').split())


def strip_usfm(s):
    """A verse of a USFM file as it reads: notes and cross references out, the attributes of a word (\\w word|strong="G1"\\w*)
    off, every other marker taken off with its text kept, spaces joined. No word is changed."""
    s = re.sub(r'\\f\s.*?\\f\*', '', s, flags=re.S)
    s = re.sub(r'\\x\s.*?\\x\*', '', s, flags=re.S)
    s = re.sub(r'\\\+?w\s+([^|\\]*?)(\|[^\\]*)?\\\+?w\*', r'\1', s)
    s = re.sub(r'^\\(s\d?|ms\d?|mr|r|d|sp|cl)\b.*$', '', s, flags=re.M)  # headings and other lines that are not verse text
    s = re.sub(r'\\\+?[a-z]+\d?\*?', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r' ([,.;:!?»”’)，。；：！？、])', r'\1', s)
    return s


def usfm_words(s):
    """The tagged words of a verse in order: (word, Strong's number) with the number written G1 or H1."""
    s = re.sub(r'\\f\s.*?\\f\*', '', s, flags=re.S)
    out, end = [], None
    for m in re.finditer(r'\\\+?w\s+([^|\\]*?)\|[^\\]*?strong="([GH]\d+)[a-z]?"[^\\]*?\\\+?w\*', s):
        next_to = end is not None and not s[end:m.start()].strip()  # nothing but space since the word before
        out.append((m.group(1).strip(), m.group(2), next_to))
        end = m.end()
    return out


def usfm_verse(book_text, ch, v):
    """The raw USFM of one verse: from its \\v marker to the next verse or chapter."""
    cm = re.search(r'\\c %s\b(.*?)(?=\\c \d|\Z)' % ch, book_text, flags=re.S)
    assert cm, (ch, v)
    vm = re.search(r'\\v %s\s(.*?)(?=\\v \d|\Z)' % v, cm.group(1), flags=re.S)
    assert vm, (ch, v)
    return vm.group(1)


def read_zip(bible, book):
    path, files = USFM[bible]
    with zipfile.ZipFile(os.path.join(RAW, path)) as z:
        name = next(n for n in z.namelist() if os.path.basename(n).startswith(files[book]))
        return z.read(name).decode('utf8'), os.path.basename(name)


def built_verse(text, ref):
    book, ch, n = ref.split('.')
    with open(os.path.join(WS_T, text, book, ch + '.json'), encoding='utf8') as f:
        v = json.load(f)['v'][n]
    return v if isinstance(v, str) else ''.join(seg[0] for seg in v)


def unit_refs():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import learn_pack
    return [r for _, _, rs in learn_pack.EN_UNITS for r in rs]


def refresh():
    """Write pair-verses.json and strongs.tsv from data/raw and the built workspace texts."""
    refs = unit_refs()
    with open(os.path.join(LEARN, 'text-spa-pdt.json'), encoding='utf8') as f:
        pdt = json.load(f)
    with open(os.path.join(LEARN, 'text-cmn-ccb.json'), encoding='utf8') as f:
        ccb = json.load(f)
    out = {'about': 'The verses of the five Reading units of /learn/ in the Bibles of the app other than the Berean Standard Bible '
                    '(frontends/learn/text-eng.json has those), for the verse units of any pair of languages (scripts/learn_pairs.py). '
                    'Spanish and Chinese are read from the eBible.org USFM files with the markup taken off (notes, Strong\'s numbers, '
                    'red letters and italics are not shown); Japanese and Urdu are read from the built Study Workspace texts. No word '
                    'is changed. The credit, licence and changes of each Bible are in its own record: text-spa-pdt.json, '
                    'text-cmn-ccb.json, the Urdu course and the Freedom Bible course (scripts/learn_pack.py), and on the sources page.',
           'texts': {}}
    es, es_words, files = {}, {}, {}
    zs, zt = {}, {}
    for ref in refs:
        book, ch, n = ref.split('.')
        t, fn = read_zip('spapddpt', book)
        raw = usfm_verse(t, ch, n)
        es[ref], es_words[ref] = strip_usfm(raw), usfm_words(raw)
        files.setdefault('es', set()).add(fn)
        t, fn = read_zip('cmncbs', book)
        zs[ref] = strip_usfm(usfm_verse(t, ch, n)).replace(' ', '')  # Chinese has no spaces: a line break of the poetry is not a character
        files.setdefault('zhs', set()).add(fn)
        t, fn = read_zip('cmncbt', book)
        zt[ref] = strip_usfm(usfm_verse(t, ch, n)).replace(' ', '')
        files.setdefault('zht', set()).add(fn)
    for ref in ('Jhn.3.16', 'Jhn.3.17'):  # the same reading as the verses the courses already show (#85)
        assert es[ref] == pdt['verses'][ref], (ref, es[ref])
        assert zs[ref] == ccb['verses'][ref], (ref, zs[ref])
        assert zt[ref] == ccb['traditional']['verses'][ref], (ref, zt[ref])
    out['texts']['es'] = {'id': 'spa-pdt', 'record': 'text-spa-pdt.json', 'source_url': pdt['source_url'], 'source_files': sorted(files['es']),
                          'source_date': pdt['source_date'], 'verses': es}
    out['texts']['zh'] = {'id': 'cmn-ccb', 'record': 'text-cmn-ccb.json', 'source_url': ccb['source_url'], 'source_files': sorted(files['zhs']),
                          'source_date': ccb['source_date'], 'verses': zs,
                          'traditional': {'source_url': ccb['traditional']['source_url'], 'source_files': sorted(files['zht']), 'verses': zt}}
    out['texts']['ja'] = {'id': 'jpnm', 'record': 'the Freedom Bible course (scripts/learn_pack.py, jpnm_course)', 'source': 'frontends/workspace/data/t/jpnm',
                          'verses': {r: built_verse('jpnm', r) for r in refs}}
    out['texts']['ur'] = {'id': 'urdoucv', 'record': 'the Urdu course (scripts/learn_pack.py, urdu_course)', 'source': 'frontends/workspace/data/t/urd',
                          'verses': {r: built_verse('urd', r) for r in refs}}
    with open(VERSES_FILE, 'w', encoding='utf8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    write_concordance(refs, es_words)


def bsb_rows(refs):
    """The Berean interlinear table (data/raw/bsb.tsv, public domain): for each unit verse, every original-language word with
    its Strong's number and the BSB English words for it, in the order of the table."""
    want = {'%s %s:%s' % (BOOK_EN[r.split('.')[0]] + ('s' if r.startswith('Psa') else ''), r.split('.')[1], r.split('.')[2]): r for r in refs}
    want.update({'%s %s:%s' % (BOOK_EN[r.split('.')[0]], r.split('.')[1], r.split('.')[2]): r for r in refs})
    out, cur = {}, None
    with open(os.path.join(RAW, 'bsb.tsv'), encoding='utf8', errors='replace') as f:
        rd = csv.reader(f, delimiter='\t')
        next(rd)
        for row in rd:
            if len(row) < 19:
                continue
            if row[12].strip():
                cur = want.get(row[12].strip())
            if not cur:
                continue
            num = ('H' + row[10].strip()) if row[10].strip() else ('G' + row[11].strip()) if row[11].strip() else ''
            eng = re.sub(r'[\[\]]', '', row[18]).strip()
            if num and eng not in ('', '-', 'vvv', '. . .'):
                out.setdefault(cur, []).append((num, row[5].strip(), eng))
    return out


def write_concordance(refs, es_words):
    bsb = bsb_rows(refs)
    rows = []
    for ref in refs:
        order, by = [], {}
        for num, orig, eng in bsb.get(ref, []):
            if num not in by:
                order.append(num)
                by[num] = {'orig': orig, 'en': [], 'es': []}
            if eng not in by[num]['en']:
                by[num]['en'].append(eng)
        prev = None
        for word, num, next_to in es_words.get(ref, []):
            word = word.strip('.,;:¡!¿?«»“”"\'()')
            if not word:
                continue
            if num not in by:
                order.append(num)
                by[num] = {'orig': '', 'en': [], 'es': []}
            if prev == num and next_to and by[num]['es']:  # words next to each other with one number are one rendering ("por medio de")
                by[num]['es'][-1] += ' ' + word
            elif word not in by[num]['es']:
                by[num]['es'].append(word)
            prev = num
        for num in order:
            rows.append([ref, num, by[num]['orig'], ' | '.join(by[num]['en']), ' | '.join(by[num]['es'])])
    al, kg = aligned()
    out = []
    for r in rows:
        k = (r[0], r[1])
        a = {lang: al.get(k + (lang,)) for lang in ('ja', 'zh', 'ur')}
        out.append(r + [a[x]['form'] if a[x] else '' for x in ('ja', 'zh', 'ur')]
                   + ['berean-tables' if r[3] else '', 'pdt-tags' if r[4] else '']
                   + [v for x in ('ja', 'zh', 'ur') for v in ((a[x]['source'], a[x]['confidence']) if a[x] else ('', ''))]
                   + [kg.get(k, '')])
    os.makedirs(CONC_DIR, exist_ok=True)
    with open(CONC_FILE, 'w', encoding='utf8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(CONC_COLUMNS)
        w.writerows(out)


CONC_COLUMNS = ['ref', 'strong', 'original', 'en', 'es', 'ja', 'zh', 'ur', 'en_source', 'es_source', 'ja_source', 'ja_confidence',
                'zh_source', 'zh_confidence', 'ur_source', 'ur_confidence', 'ja_kougo']
ALIGNED_FILE = os.path.join(CONC_DIR, 'aligned.tsv')   # ja, zh, ur by word alignment (scripts/concordance_align.py)
KOUGO_FILE = os.path.join(CONC_DIR, 'kougo.tsv')       # the Kougo-yaku words of the unit verses, from data/kougo-align


def aligned():
    """({(ref, strong, lang): row of aligned.tsv}, {(ref, strong): Kougo-yaku words}); empty where a file is missing."""
    al, kg = {}, {}
    if os.path.exists(ALIGNED_FILE):
        with open(ALIGNED_FILE, encoding='utf8') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                al[(r['ref'], r['strong'], r['lang'])] = r
    if os.path.exists(KOUGO_FILE):
        with open(KOUGO_FILE, encoding='utf8') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                kg[(r['ref'], r['strong'])] = r['kougo']
    return al, kg


def load_concordance(langs=None):
    """{ref: [[strong, {lang: [forms]}], ...]} from strongs.tsv, in verse order, the grammar words left out. langs: the
    languages of this build (a build without Urdu carries no Urdu word)."""
    out = {}
    if not os.path.exists(CONC_FILE):
        return out
    with open(CONC_FILE, encoding='utf8') as f:
        rd = csv.DictReader(f, delimiter='\t')
        for row in rd:
            if row['strong'] in STOP:
                continue
            forms = {k: [x.strip() for x in row[k].split('|') if x.strip()] for k in CONC_LANGS}
            forms = {k: v for k, v in forms.items() if v and (langs is None or k in langs)}
            if len(forms) >= 2:
                out.setdefault(row['ref'], []).append([row['strong'], forms])
    return out


ANAF_FILE = os.path.join(CONC_DIR, 'anaf-links.json')
# Which word stands when both the repo's own concordance (strongs.tsv: tagged English and Spanish, the eflomal Japanese, Chinese
# and Urdu) and the bcv-commons links (anaf-links.json) have one for a Strong's number in a verse: 'own' = strongs.tsv first,
# anaf fills only what it leaves empty (the measured choice: on the New Testament Japanese verses OSS was better 14 times and
# anaf 2, research note of 2026-12-15); 'anaf' = anaf first.
PREFER = 'own'


def _anaf_ok(link):
    """An anaf link kept for a word: a content word linked by a strong method (capital letter) or by two methods or more."""
    return link[2] == 1 and (link[5][:1].isupper() or link[6] >= 2)


# A form that says "not" holds two words, the word and its negation (恐れない for "I will fear", "shall not perish" for 灭亡): the
# negation is a Greek or Hebrew word of its own, and beside a Bible that keeps the two apart the meaning is turned round.
NEGATION = {'en': r'\b(not|no)\b', 'es': r'\b(no|ni)\b', 'ja': r'ない|なかった|ません|ず$', 'zh': r'[不没无]', 'ur': r'(^|\s)(نہیں|نہ)($|\s)'}
# A piece of a verse that says "not" shows no words of the learner's Bible unless they say it too: "No temeré algún mal" beside
# "I will fear evil" would turn the verse round. The page reads these (mixCourse in frontends/learn/index.html).
PIECE_NEGATION = {'en': r'\b(not|cannot|no|nothing|never)\b', 'es': r'\b(no|ni|nada|nunca)\b', 'ja': r'ない|なかった|なく|ません|ず(?=[、。]|$)', 'zh': r'[不没无]',
                  'ur': r'(^|\s)(نہیں|نہ)($|\s)'}
# Words that only carry grammar: a content word linked to one of these alone is a wrong or cut link ("Give" to "de").
GRAMMAR_FORMS = {'en': {'a', 'an', 'the', 'of', 'to', 'that', 'in', 'for', 'and'}, 'es': {'a', 'de', 'en', 'por', 'para', 'que', 'y', 'el', 'la', 'los', 'las'},
                 'ur': {'کو', 'کا', 'کی', 'کے', 'سے', 'میں', 'پر', 'نے', 'پاس'}}
LEFT_OUT_FILE = os.path.join(CONC_DIR, 'left-out.tsv')  # links read in the verses and left out, each with its reason


def left_out():
    """{(ref, strong, lang, form)}: the links of left-out.tsv, found wrong or cut short when the verses were read."""
    if not os.path.exists(LEFT_OUT_FILE):
        return set()
    with open(LEFT_OUT_FILE, encoding='utf8') as f:
        return {(r['ref'], r['strong'], r['lang'], r['form']) for r in csv.DictReader(f, delimiter='\t')}


def form_ok(lang, form):
    """False for a form that holds a negation, or is a grammar word alone."""
    return not re.search(NEGATION[lang], form, flags=re.I) and form.lower() not in GRAMMAR_FORMS.get(lang, ())


# What a word card says where the other Bible's word beside it would teach something wrong: a verb form for a
# noun (شاگرد, 弟子 = "discipulen"), an ending or a pronoun that is not in the word (走 = "ande", 怕 = "I will fear"), or a
# looser word than the one on the card (temptation = "prueba"). Each row of data/meanings/meanings.tsv names
# its source (Wiktionary, the word links, or the words of the other Bible): nothing about what a verse means. Not yet read by a native speaker.
MEANINGS_FILE = os.path.join(ROOT, 'data', 'meanings', 'meanings.tsv')


def sourced_meanings():
    """{language: {word: {language of the meaning: meaning}}} from data/meanings/meanings.tsv, where each row names its source."""
    out = {}
    with open(MEANINGS_FILE, encoding='utf8') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            out.setdefault(r['lang'], {}).setdefault(r['word'], {})[r['to']] = r['meaning']
    return out


HAND_MEANINGS = sourced_meanings()
# What each piece of a verse says, as a whole phrase in its own order. The word links alone gave "will earth" for 愿你的旨意在地上成就,
# "life is eternal" for "es vida eterna", or nothing. data/meanings/README.md says where the words of these phrases come from.
PIECES_FILE = os.path.join(ROOT, 'data', 'meanings', 'pieces.tsv')
CHOICES_FILE = os.path.join(ROOT, 'data', 'meanings', 'choices.tsv')
FITS_FILE = os.path.join(ROOT, 'data', 'meanings', 'also-fits.tsv')
ORDER_FILE = os.path.join(ROOT, 'data', 'meanings', 'also-order.tsv')
SOUNDS_FILE = os.path.join(ROOT, 'data', 'meanings', 'ja-words.tsv')


def piece_meanings():
    """{language learned: {ref: {language of the meaning: [one phrase a piece]}}} from data/meanings/pieces.tsv."""
    out = {}
    with open(PIECES_FILE, encoding='utf8') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            out.setdefault(r['lang'], {}).setdefault(r['ref'], {})[r['to']] = [x.strip() for x in r['pieces'].split(' / ')]
    return out


def word_sounds():
    """{language: {word as it stands in the verse: how it is said}} from data/meanings/ja-words.tsv: the romaji of a Japanese word card.
    The pieces have their romaji on the cards of the course; a word alone had none, so 創造された stood there with nothing to read."""
    out = {}
    with open(SOUNDS_FILE, encoding='utf8') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            out.setdefault('ja', {})[r['word']] = r['romaji']
    return out


def choice_words():
    """{language: {word in small letters: [kind of word, sense or '']}} from data/meanings/choices.tsv. The wrong choices of a question are
    words of the same kind where there are enough, and never a word of the same sense ("救" beside "拯救", both to save)."""
    out = {}
    with open(CHOICES_FILE, encoding='utf8') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            out.setdefault(r['lang'], {})[r['word'].lower()] = [r['kind'], r['sense']]
    return out


def also_fits():
    """{language: {ref: [word in small letters]}} from data/meanings/also-fits.tsv: words that are never a wrong choice in a gap of this verse,
    because the line would be true too ("The LORD is my light") or would say something false about God ("He created His one and only Son")."""
    out = {}
    with open(FITS_FILE, encoding='utf8') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            out.setdefault(r['lang'], {})[r['ref']] = [w.lower() for w in r['words'].split(' / ')]
    return out


def also_order():
    """{language: {phrase: [[part]]}} from data/meanings/also-order.tsv: other orders of a phrase that are good language and say the same. A verse of
    the Bible is never here: there the order asked for is the one its Bible has, and the learner can look at it."""
    out = {}
    with open(ORDER_FILE, encoding='utf8') as f:
        for r in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
            out.setdefault(r['lang'], {}).setdefault(r['phrase'], []).append(r['order'].split(' / '))
    return out


# One Chinese word for two Greek words: 永生 is "eternal life". A pair with Chinese gets one card for both, or it would have none.
JOINED = {'G166+G2222': {'en': 'eternal life', 'es': 'vida eterna', 'ja': '永遠の命', 'zh': '永生', 'ur': 'اَبدی زندگی'}}
# A lesson has six word cards at most. When a verse has more, these come first: the words the Gospel is told with.
KEY_WORDS = ['G166+G2222', 'G4100', 'G622', 'G166', 'G2222', 'G25', 'G5207', 'G266', 'G2288', 'G5486', 'G2316', 'G3800', 'G5547', 'G2424', 'G2889', 'G1325']


# Word links the concordance does not have, or has cut short, added by hand: the word of this Bible that stands for the Greek or Hebrew
# word. perezca is the word for G622 (apollymi) in John 3:16; the words a verse is about had no card (Perdónanos in "forgive us our
# debts", apagó in "the darkness has not overcome it"); 正路 and 幽谷 were cut to one letter. What the card says is in meanings.tsv.
EXTRA_LINKS = {('Jhn.3.16', 'es', 'G622'): 'perezca', ('Rom.6.23', 'es', 'G3800'): 'consecuencia', ('Mat.6.9', 'es', 'G4336'): 'hablen con Dios',
               ('Mat.6.11', 'es', 'G1325'): 'dánoslo', ('Mat.6.11', 'es', 'G1967'): 'de cada día', ('Mat.6.12', 'es', 'G863'): 'Perdónanos',
               ('Jhn.1.2', 'es', 'G1510'): 'estaba', ('Jhn.1.5', 'es', 'G2638'): 'apagó', ('Psa.23.3', 'es', 'H7725'): 'Restaura',
               ('Rom.6.23', 'zh', 'G5486'): '礼物', ('Mat.6.11', 'zh', 'G740'): '饮食', ('Mat.6.9', 'zh', 'G37'): '尊崇', ('Mat.6.12', 'zh', 'G3783'): '罪',
               ('Mat.6.12', 'zh', 'G3781'): '得罪我们的人', ('Rom.6.23', 'zh', 'G2962'): '主', ('Jhn.1.3', 'zh', 'G1096'): '造', ('Psa.23.2', 'zh', 'H7257'): '让我躺卧',
               ('Psa.23.2', 'zh', 'H4999'): '草地', ('Psa.23.2', 'es', 'H7257'): 'me hace descansar', ('Psa.23.3', 'zh', 'H7725'): '苏醒',
               ('Psa.23.4', 'zh', 'H7626'): '杖', ('Psa.23.4', 'zh', 'H4938'): '竿', ('Mat.28.18', 'zh', 'G2980'): '说',
               ('Jhn.1.5', 'zh', 'G4653'): '黑暗', ('Jhn.1.5', 'zh', 'G5316'): '照',
               ('Psa.23.3', 'zh', 'H4570'): '正路', ('Psa.23.4', 'zh', 'H1516'): '幽谷',
               ('Jhn.3.16', 'ja', 'G5207'): 'ひとり子', ('Mat.6.12', 'ja', 'G3783'): '負い目', ('Jhn.1.2', 'ja', 'G1510'): 'おられた', ('Jhn.1.5', 'ja', 'G2638'): '打ち勝たなかった',
               ('Psa.23.1', 'ja', 'H2637'): '欠ける', ('Psa.23.2', 'ja', 'H4999'): '牧場', ('Psa.23.4', 'ja', 'H7626'): 'むち', ('Psa.23.4', 'ja', 'H4938'): '杖'}

# An Urdu verb is often a noun and a verb together: خلق کیا (made creation) is "created", and خلق alone is "creation". The whole verb stands here.
EXTRA_LINKS.update({('Gen.1.1', 'ur', 'H1254'): 'خلق کیا', ('Jhn.3.16', 'ur', 'G25'): 'مَحَبّت کی', ('Jhn.3.16', 'ur', 'G4100'): 'ایمان لایٔے',
                    ('Jhn.3.16', 'ur', 'G1325'): 'بخش دیا', ('Jhn.3.17', 'ur', 'G2919'): 'سزا کا حُکم سُنائے', ('Jhn.3.17', 'ur', 'G4982'): 'نَجات بخشے',
                    ('Mat.6.9', 'ur', 'G4336'): 'دعا کیا کرو', ('Mat.6.9', 'ur', 'G37'): 'پاک مانا جائے', ('Mat.6.11', 'ur', 'G1967'): 'روز کی',
                    ('Mat.6.11', 'ur', 'G1325'): 'دیجئے', ('Mat.6.12', 'ur', 'G863'): 'مُعاف کیجئے', ('Mat.6.12', 'ur', 'G3783'): 'قُصُوروں',
                    ('Mat.6.12', 'ur', 'G3781'): 'قُصُورواروں', ('Jhn.1.3', 'ur', 'G3956'): 'سَب چیزیں', ('Jhn.1.3', 'ur', 'G1096'): 'پیدا کی گئیں',
                    ('Jhn.1.5', 'ur', 'G5316'): 'چمکتا ہے', ('Psa.23.2', 'ur', 'H1877'): 'سبز', ('Psa.23.2', 'ur', 'H4496'): 'سکون بخش',
                    ('Psa.23.2', 'ur', 'H7257'): 'بِٹھاتے ہیں', ('Psa.23.2', 'ur', 'H5095'): 'لے جاتے ہیں', ('Psa.23.3', 'ur', 'H5315'): 'میری جان',
                    ('Psa.23.3', 'ur', 'H7725'): 'بحال کرتے ہیں', ('Psa.23.3', 'ur', 'H5148'): 'رہنمائی کرتے ہیں', ('Psa.23.4', 'ur', 'H3372'): 'خوف کھاؤں گا',
                    ('Psa.23.4', 'ur', 'H5162'): 'تسلّی بخشتے ہیں', ('Mat.28.18', 'ur', 'G1325'): 'دیا گیا ہے', ('Mat.28.19', 'ur', 'G3100'): 'شاگرد بناؤ',
                    ('Mat.28.19', 'ur', 'G907'): 'پاک غُسل دو', ('Mat.28.20', 'ur', 'G5083'): 'عَمل کرنے', ('Mat.28.20', 'ur', 'G1321'): 'تعلیم دو',
                    ('Mat.28.20', 'ur', 'G1781'): 'حُکم دیا ہے'})


def word_for_word(verses, langs, out_list=None):
    """{ref: {lang: [[strong, form, piece, source], ...]}}: the content words of each unit verse in each Bible, in the order
    they stand, each with the piece of the verse it is in. source 't' = strongs.tsv, 'a' = bcv-commons (anaf). A word is
    found in the verse before it is kept, so no word is made up; grammar words (STOP) are left out, and so are
    the links form_ok refuses and those of left-out.tsv (out_list replaces that list, for its test)."""
    skip = left_out() if out_list is None else out_list
    if not os.path.exists(ANAF_FILE):
        return {}
    links = json.load(open(ANAF_FILE, encoding='utf8'))['verses']
    own = {}
    if os.path.exists(CONC_FILE):
        with open(CONC_FILE, encoding='utf8') as f:
            for row in csv.DictReader(f, delimiter='\t'):
                for k in CONC_LANGS:
                    forms = [x.strip() for x in row[k].split('|') if x.strip()]
                    if forms:
                        own.setdefault((row['ref'], k), {}).setdefault(row['strong'], forms)
    for (ref, lang, sn), form in EXTRA_LINKS.items():
        own.setdefault((ref, lang), {}).setdefault(sn, []).append(form)  # after the word the concordance has, which stands unless it is left out
    out = {}
    for lang in langs:
        for ref, v in verses.get(lang, {}).items():
            text, at, bounds = v['text'], 0, []
            for p in v['pieces']:
                i = text.find(p['text'], at)
                assert i >= 0, (lang, ref, p['text'])
                bounds.append((i, i + len(p['text'])))
                at = i + len(p['text'])
            def piece(c, form):  # the piece that holds most of the word's letters ("of His name" is in "His name.", not in "for the sake of")
                end = c + len(form.split(' … ')[0])
                return max(range(len(bounds)), key=lambda n: (min(end, bounds[n][1]) - max(c, bounds[n][0]), -n))
            spaced = lang not in ('ja', 'zh')
            def find(form):
                if not spaced:
                    i = text.find(form)
                    return i if i >= 0 else None
                m = re.search(r'(^|[^\w])' + re.escape(form) + r'($|[^\w])', text)
                return m.start() + len(m.group(1)) if m else None
            anaf = {}
            for l in (links.get(ref, {}).get(lang) or {}).get('links', []):
                nt = l[1].startswith('G')
                if nt and (lang in ('ja', 'zh') or not (l[5][:1].isupper() and l[6] >= 2)):
                    continue  # New Testament: the eflomal concordance covers it; anaf adds only its surest links, and none in Japanese and Chinese, where its fill-ins were mostly wrong or cut (2026-12-15)
                if _anaf_ok(l) and l[1] and l[1] not in STOP and l[1] not in anaf:
                    runs = _runs(l[4])
                    if lang == 'ja':
                        runs = [_okurigana(text, r) for r in runs]
                        if not any(re.search(r'[\u3400-\u9fff\u30a0-\u30ff]', text[a:b]) for a, b in runs):
                            continue  # a Japanese link of kana alone is mostly a grammar ending or a wrong word (2026-12-15 comparison)
                    if lang == 'zh':
                        runs = [[a + 1, b] if b - a > 1 and text[a] == '的' else [a, b] for a, b in runs]  # 的名: the possessive mark is not part of the word
                    anaf[l[1]] = (' … '.join(text[a:b] for a, b in runs), runs[0][0])
            mine = own.get((ref, lang), {})
            words = []
            for sn in list(dict.fromkeys(list(mine) + list(anaf))):
                if sn in STOP:
                    continue
                got = None
                for src in (('t', 'a') if PREFER == 'own' else ('a', 't')):
                    if src == 't' and sn in mine:
                        for form in mine[sn]:
                            if lang == 'en':  # "go and", "and said": the tables put the linking word in the cell; it is a word of its own
                                form = re.sub(r'^and | and$', '', form)
                            i = find(form)
                            if i is not None and form_ok(lang, form) and (ref, sn, lang, form) not in skip:
                                got = (form, i, 't'); break
                    elif src == 'a' and sn in anaf and form_ok(lang, anaf[sn][0]) and (ref, sn, lang, anaf[sn][0]) not in skip:
                        got = (anaf[sn][0], anaf[sn][1], 'a')
                    if got:
                        break
                if got:
                    words.append([sn, got[0], piece(got[1], got[0]), got[2], got[1]])
            if not spaced:  # a word found inside a longer linked word (子 in 弟子) is looked for again after it
                for w in words:
                    for o in sorted(words, key=lambda o: o[4]):
                        if len(o[1]) > len(w[1]) and w[1] in o[1] and o[4] <= w[4] < o[4] + len(o[1]):
                            i = text.find(w[1], o[4] + len(o[1]))
                            if i >= 0:
                                w[4], w[2] = i, piece(i, w[1])
            words.sort(key=lambda w: w[4])
            out.setdefault(ref, {})[lang] = [w[:4] for w in words]
    return out


JA_PARTICLES = set('はがをにのでともへやか')


def _okurigana(text, run):
    """anaf cuts Japanese where the script changes, so a word can lose its kana ending (羊飼 for 羊飼い). A run that ends in a
    kanji takes the one or two kana after it when they end there and are not a particle; a longer kana run is left alone."""
    a, b = run
    if b > a and re.match(r'[\u3400-\u9fff]', text[b - 1]):
        m = re.match(r'[\u3041-\u309f]{1,3}', text[b:])
        if m and len(m.group(0)) <= 2 and m.group(0)[0] not in JA_PARTICLES:
            b += len(m.group(0))
    while a > 0 and re.match(r'[\u3041-\u309f]', text[a]) and re.match(r'[\u3400-\u9fff]', text[a - 1]):  # き返らせ: the kanji before it (生)
        a -= 1
    if b - a > 2 and text[b - 1] in 'をに' and re.match(r'[\u3041-\u309f\u3400-\u9fff]', text[b - 2]):  # 災いを: the particle after the word
        b -= 1
    return [a, b]


def _runs(spans):
    """Character spans of single words, joined where only space or nothing stands between them."""
    out = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] <= 1:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


def coverage():
    """Rows of the concordance with a word in each language, and the number of rows."""
    n, have = 0, {k: 0 for k in CONC_LANGS}
    with open(CONC_FILE, encoding='utf8') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            n += 1
            for k in CONC_LANGS:
                have[k] += bool(row[k].strip())
    return n, have


# ---------- the pieces of a verse where no card cuts it: after each mark that ends a phrase, five words at most ----------
ENDS = ',.;:!?»”’)' + '\u060c\u06d4\u061b\u061f'
ZH_ENDS = '，。；：！？、”’」'
# Verses cut by hand, where the rule parts what is one phrase in the source. Matthew 28:19: one "name" (τὸ ὄνομα) holds the Father, the Son and
# the Holy Spirit; the rule stopped at the mark 、 and put the Father in one piece and the Son and the Spirit in another.
HAND_CUTS = {('zh', 'Mat.28.19'): ['所以，', '你们要去使万民做我的门徒，', '奉父、子、圣灵的名', '给他们施洗，']}
# A cut every five words broke phrases ("para que todo el que / cree en Él", "Jesús" away from "Cristo", a quotation mark alone):
# these verses are cut where a phrase ends (2026-12-24). Only the places are ours; the words are the edition's, tested to the letter.
for _r, _t in {
    'Gen.1.1': '太初，/上帝/创造了天地。', 'Rom.6.23': '因为罪的代价/就是死亡，/而上帝/借着我们的主基督耶稣/赐下的礼物/则是永生。',
    'Mat.6.11': '求你/今天赐给我们/日用的饮食。',
    'Mat.6.13': '不要让我们陷入诱惑，/救我们脱离那恶者。/因为国度、权柄、荣耀/都是你的，/直到永远。/阿们！’', 'Psa.23.3': '祂使我的心灵苏醒，/为了自己的名/引导我走正路。', 'Mat.6.12': '饶恕我们的罪，/就像我们饶恕了/得罪我们的人。', 'Jhn.1.2': '祂太初/就与上帝同在。',
    'Mat.28.18': '耶稣上前/对门徒说：/“天上地下/所有的权柄/都交给我了。', 'Mat.28.20': '教导他们/遵守我吩咐你们的一切。/记住，/我必常与你们同在，/一直到世界的末了。”',
}.items():
    HAND_CUTS['zh', _r] = _t.split('/')
for _r, _t in {
    'Gen.1.1': 'En un principio/ʼElohim creó/los cielos/y la tierra.',
    'Rom.6.23': 'Porque la consecuencia del pecado/es muerte,/pero el regalo de Dios/es vida eterna/en Cristo Jesús nuestro Señor.',
    'Jhn.3.16': 'Dios amó tanto al mundo/que dio/a su Hijo Unigénito,/para que todo el que cree en Él/no perezca,/sino tenga vida eterna.',
    'Jhn.3.17': 'Porque Dios no envió/a su Hijo al mundo/para juzgar al mundo,/sino para que el mundo/sea salvo/por medio de Él.',
    'Mat.6.9': 'Por tanto/hablen con Dios así:/Padre nuestro celestial,/santificado sea/tu Nombre.',
    'Mat.6.11': 'El pan nuestro/de cada día,/dánoslo hoy.', 'Mat.6.12': 'Perdónanos/nuestras deudas,/como también nosotros/ya perdonamos/a nuestros deudores.',
    'Mat.6.13': 'No nos metas/en prueba,/pero líbranos/del malo.', 'Psa.23.1': 'Yavé/es mi Pastor./Nada me faltará.',
    'Jhn.1.1': 'En un principio/era el Verbo,/y el Verbo/estaba ante Dios,/y el Verbo/era Dios.', 'Jhn.1.2': 'Él estaba/en el principio/con Dios.',
    'Jhn.1.3': 'Todas las cosas/fueron hechas/por el Verbo,/y sin Él/nada de lo hecho/fue hecho.', 'Jhn.1.4': 'En Él había Vida,/y la Vida/era la Luz/de los hombres.',
    'Jhn.1.5': 'La Luz/resplandece/en la oscuridad,/y la oscuridad/no la apagó.',
    'Psa.23.3': 'Restaura mi alma./Me guía/por sendas de justicia/por amor a su Nombre.',
    'Mat.28.18': 'Entonces Jesús les habló:/Toda potestad/me fue dada/en el cielo/y sobre la tierra.',
    'Mat.28.19': 'Vayan, pues,/discipulen/a todas las gentes/y bautícenlas/en el Nombre del Padre,/del Hijo/y del Espíritu Santo.',
    'Mat.28.20': 'Enséñenles/a guardar todas las cosas/que les he mandado./Y ciertamente/Yo estoy con ustedes/todos los días/hasta el fin de la era.',
}.items():
    HAND_CUTS['es', _r] = _t.split('/')
# The English pieces come from the cards of the English course for Japanese speakers (cards-eng-*.json). In a pair the learner has a phrase
# of the own language under each piece, so these four verses are cut where that phrase ends ("our daily" had nothing to stand on).
for _r, _t in {
    'Mat.6.11': 'Give us/this day/our daily bread.', 'Mat.6.13': 'And lead us not/into temptation,/but deliver us/from the evil one.’',
    'Jhn.1.2': 'He was/with God/in the beginning.',
    'Psa.23.3': 'He restores/my soul;/He guides me/in the paths of righteousness/for the sake of His name.',
}.items():
    HAND_CUTS['en', _r] = _t.split('/')
WORD_CUTS = {'ur': {  # how many words each piece holds: the Urdu itself is not typed a second time here
    'Gen.1.1': '2 2 4 2', 'Rom.6.23': '4 2 4 5 3', 'Jhn.3.16': '5 4 6 7 3 4', 'Jhn.3.17': '5 6 7 3 7 2', 'Mat.6.9': '1 4 3 4 5 3 3',
    'Mat.6.10': '4 4 5 6', 'Mat.6.11': '4 4', 'Mat.6.12': '5 3 3 4 3 2', 'Mat.6.13': '4 3 5 2 3 5 1', 'Jhn.1.1': '4 6 5', 'Jhn.1.2': '4 4',
    'Jhn.1.3': '2 5 3 6 4 4', 'Jhn.1.4': '4 3 5', 'Jhn.1.5': '5 3 5', 'Psa.23.2': '2 5 2 2 5 3', 'Psa.23.3': '4 3 5 4 4',
    'Psa.23.4': '2 6 2 6 4 5 7 4', 'Mat.28.18': '3 4 3 4 2 4', 'Mat.28.19': '4 4 2 2 8 3', 'Mat.28.20': '2 4 5 5 3 2 3 4 4'}}


def cut(text, lang, ref=''):
    sep = '' if lang == 'zh' else ' '
    if (lang, ref) in HAND_CUTS:
        return HAND_CUTS[lang, ref], sep
    if ref in WORD_CUTS.get(lang, {}):
        w, sizes, out = text.split(' '), [int(n) for n in WORD_CUTS[lang][ref].split()], []
        assert sum(sizes) == len(w), (lang, ref, len(w))
        for n in sizes:
            out.append(' '.join(w[:n])); w = w[n:]
        return out, sep
    if lang == 'zh':
        out, cur = [], ''
        for c in text:
            cur += c
            if c in ZH_ENDS and len(cur.strip(ZH_ENDS + '“‘「 ')) >= 2:
                out.append(cur); cur = ''
        if cur:
            if out and len(cur) < 3:
                out[-1] += cur
            else:
                out.append(cur)
        fine = []
        for p in out:  # a long phrase in halves
            fine += [p[:len(p) // 2], p[len(p) // 2:]] if len(p) > 14 else [p]
        assert ''.join(fine) == text
        return fine, ''
    words, out, cur = text.split(' '), [], []
    for w in words:
        cur.append(w)
        if w[-1:] in ENDS or len(cur) >= 5:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    if len(out) > 1 and len(out[-1]) == 1:
        last = out.pop()
        out[-1] = out[-1] + last
    pieces = [' '.join(p) for p in out]
    assert ' '.join(pieces) == text
    return pieces, ' '


def pairs(cs, jp, base_language):
    """What the page needs to make the verse units of any pair, or None when a part is missing.

    cs: learn_pack.courses() (the fixed courses, by target language), jp: learn_pack.jpnm_course() (the Japanese Bible of
    the app), base_language: the Japanese course's language. A language is offered only where its course and its verses are
    in this build, so a build without Urdu has no Urdu here either."""
    if not os.path.exists(VERSES_FILE) or 'en' not in cs:
        return None
    with open(VERSES_FILE, encoding='utf8') as f:
        PV = json.load(f)['texts']
    en = cs['en']
    refs = [v['ref'] for v in en['verses']]
    reference = {v['ref']: v['reference'] for v in en['verses']}
    langs, verses = {}, {}

    def entry(lang, bible, scripts, join, roman=None):
        lang = dict(lang, name=dict(lang['name'], own=lang['name'].get('own') or OWN[lang['code']]))  # the picker names each language in itself
        return {'language': {k: lang[k] for k in ('code', 'name', 'listener', 'direction', 'speech')}, 'bible': bible, 'scripts': scripts,
                'join': join, 'roman': roman}

    eb = dict(en['bible'], changes={'en': 'Shown here cut into pieces.', 'ja': 'ここでは区切りに分けています。'})
    langs['en'] = entry(en['language'], eb, en['scripts'], ' ')
    verses['en'] = {v['ref']: {'text': v['text'], 'pieces': [{'text': p} for p in HAND_CUTS.get(('en', v['ref'])) or [p['text'] for p in v['pieces']]]} for v in en['verses']}
    if jp:
        lang = dict(base_language, direction='ltr')
        jb = {'version': jp['bible']['version'], 'credit': {'en': 'Freedom Bible (フリーダム・バイブル), eBible.org', 'ja': 'フリーダム・バイブル（eBible.org）'},  # the licence is the link beside it
              'licence': 'Public domain', 'licence_url': '../sources/',
              'full': {'en': 'The Holy Bible in the Japanese Language, Freedom Bible translation (フリーダム・バイブル), from eBible.org (jpnm), public domain',
                       'ja': '日本語の聖書、フリーダム・バイブル（eBible.org、jpnm）、パブリックドメイン'},
              'changes': {'en': 'Shown here cut into pieces, with a line in romaji.', 'ja': 'ここでは区切りに分け、ローマ字の行を添えています。'}}
        langs['ja'] = entry(lang, jb, [{'id': 'kanji', 'name': {'en': 'Kanji and kana', 'ja': '漢字とかな'}, 'note': {'en': 'As Japanese Bibles are printed, with romaji under it.', 'ja': '日本語の聖書の印刷と同じ形で、下にローマ字を表示します。'}},
                                      {'id': 'roman', 'name': {'en': 'Romaji first', 'ja': 'まずローマ字'}, 'note': {'en': 'Letters you know, with the Japanese under them.', 'ja': '知っている文字で読みます。下に日本語を表示します。'}}],
                            '', {'name': {'en': 'romaji', 'ja': 'ローマ字'}, 'note': {'en': 'The romaji is the Hepburn spelling of the cards.', 'ja': 'ローマ字はカードのヘボン式つづりです。'}})
        jv = {v['ref']: v for v in jp['verses']}
        verses['ja'] = {}
        for r in refs:
            if r in jv:
                assert jv[r]['text'] == PV['ja']['verses'][r], r
                verses['ja'][r] = {'text': jv[r]['text'], 'pieces': [{'text': p['text'], 'pronunciation': p['pronunciation']} for p in jv[r]['pieces']]}
    with open(PINYIN_FILE, encoding='utf8') as f:
        pinyin = json.load(f)['verses']
    pinyin.update({v['ref']: ' '.join(p['pronunciation'] for p in v['pieces']) for v in cs.get('zh', {}).get('verses', [])})  # John 3:16-17: the hand-cut unit has its own
    for code in ('es', 'zh', 'ur'):
        if code not in cs or code not in PV:
            continue
        c = cs[code]
        if code == 'ur':
            assert all(v['text'] == PV['ur']['verses'][v['ref']] for v in c['verses'])  # the course and these verses are one text
        b = dict(c['bible'], changes={'en': 'Shown here cut into pieces.', 'ja': 'ここでは区切りに分けています。'})
        if 'Biblica, Inc.' in json.dumps(c['bible']['full'], ensure_ascii=False):  # Biblica's terms: the changes listed, and that Biblica does not necessarily endorse them
            b['changes'] = {'en': 'Changes made here, which are ours and not Biblica\'s: the verse is cut into pieces. The wording itself is not changed. Not a product of Biblica, which does not necessarily endorse this page.',
                            'ja': 'ここで加えた変更（Biblica ではなく私たちによるもの）：節を区切りに分けています。本文のことば自体は変えていません。Biblica の製品ではなく、Biblica がこのページを承認しているとは限りません。'}
            orig = 'The original work by Biblica, Inc. is available for free at www.biblica.com and open.bible.'
            full = b['full'] if isinstance(b['full'], str) else b['full']['en']
            if 'open.bible' not in full:
                b['changes'] = {k: v + (' ' + orig if k == 'en' else ' 原著作物は www.biblica.com と open.bible で無料で公開されています。') for k, v in b['changes'].items()}
        scripts = [s for s in c['scripts'] if s['id'] != 'roman']
        if code == 'zh':  # every pair shows the pinyin line, so the changes name it too
            b['changes'] = {'en': b['changes']['en'].replace('the verse is cut into pieces.', 'the verse is cut into pieces, and a line of pinyin is shown beside the text.'),
                            'ja': b['changes']['ja'].replace('節を区切りに分けています。', '節を区切りに分け、ピンインの行を本文のそばに表示しています。')}
            assert 'pinyin' in b['changes']['en'] and 'ピンイン' in b['changes']['ja']
        langs[code] = entry(c['language'], b, scripts, '' if code == 'zh' else ' ', c['roman'] if code == 'zh' else None)
        verses[code] = {}
        T = PV[code]
        for r in refs:
            text = T['verses'].get(r)
            if not text:
                continue
            ps, join = cut(text, code, r)
            assert join.join(ps) == text, (code, r)  # a cut never changes the verse
            v = {'text': text, 'pieces': [{'text': p} for p in ps]}
            alt = (T.get('traditional') or {}).get('verses', {}).get(r)
            if alt and len(alt) == len(text):  # the traditional edition, character for character, cut at the same places
                at = 0
                for p in v['pieces']:
                    p['alt'] = alt[at:at + len(p['text'])]
                    at += len(p['text'])
                v['alt'] = alt
            if code == 'zh' and r in pinyin:  # one syllable for each character, in the places of the characters
                syl = iter(pinyin[r].split(' '))
                v['say'] = [next(syl) if '\u3400' <= c <= '\u9fff' else '' for c in text]
                assert next(syl, None) is None, r
            verses[code][r] = v
    import learn_pack
    why = {r: w for r, w, _ in learn_pack.READING + learn_pack.READING2 + learn_pack.READING3 + learn_pack.READING4 + learn_pack.READING5}
    why['Jhn.3.17'] = learn_pack.EN_JHN317[0]  # the one line under each lesson name: about the verse, in no one language
    assert not any('Japan' in w['en'] or '日本' in w['ja'] for w in why.values())
    fixed = {'en>ja': 'ja'}
    for code, c in cs.items():
        fixed[c['for']['code'] + '>' + code] = code
    return {
        'langs': [langs[k] for k in LANGS if k in langs], 'verses': verses, 'refs': refs, 'reference': reference,
        'units': [[u, t, rs] for u, t, rs in learn_pack.EN_UNITS], 'fixed': fixed, 'why': why,
        'extend': [k for k in EXTEND if k in cs and k in langs and fixed.get('en>' + k) == k],
        'strongs': load_concordance(set(langs)),
        'wfw': word_for_word(verses, set(langs)),
        'hand': {k: {w: {c: x for c, x in by.items() if c in langs} for w, by in v.items()} for k, v in HAND_MEANINGS.items() if k in langs},
        'phrases': {k: {r: {c: x for c, x in by.items() if c in langs} for r, by in v.items()} for k, v in piece_meanings().items() if k in langs},  # no Urdu in a build without it
        'choice': {k: v for k, v in choice_words().items() if k in langs},
        'fits': {k: v for k, v in also_fits().items() if k in langs},
        'orders': {k: v for k, v in also_order().items() if k in langs},
        'sound': {k: v for k, v in word_sounds().items() if k in langs},
        'joined': {k: {c: x for c, x in v.items() if c in langs} for k, v in JOINED.items()}, 'key': KEY_WORDS,
        'negation': {k: v for k, v in PIECE_NEGATION.items() if k in langs},
        'wfw_credit': {'en': 'Word links: bcv-commons part-alignments, made by anaf (CC BY 4.0), on MACULA Greek and Hebrew (Clear Bible, CC BY 4.0), with the Strong\'s concordance of this site. Word meanings: Wiktionary, CC-CEDICT and JMdict (EDRDG), all CC BY-SA 4.0.',
                       'ja': '単語の対応：bcv-commons の part-alignments（anaf 作成、CC BY 4.0）、MACULA ギリシャ語・ヘブライ語（Clear Bible、CC BY 4.0）と、このサイトのストロング番号対照表による。ことばの意味：Wiktionary、CC-CEDICT、JMdict（EDRDG）、いずれも CC BY-SA 4.0。'},
    }


if __name__ == '__main__':
    if '--refresh' in sys.argv:
        refresh()
    with open(VERSES_FILE, encoding='utf8') as f:
        PV = json.load(f)['texts']
    print('pair-verses.json: ' + ', '.join('%s %d verses' % (k, len(v['verses'])) for k, v in PV.items()))
    n, have = coverage()
    print('strongs.tsv: %d rows; ' % n + ', '.join('%s %d' % (k, have[k]) for k in CONC_LANGS))
