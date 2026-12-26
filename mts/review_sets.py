"""Review sets: the screen text of the learning app in Japanese, Spanish, Chinese and French, the home-dialect drafts, and
the text of the website in a language that has a strings file.

Both go on the verifier page (/learn/check/?set=ui, ?set=nagoya, ?set=mikawa, ?set=osaka, ?set=mikawaeast, ?set=nagoyamarkbook, ?set=nagoyamarkhome), one line per item, so that a reader can mark
each one Natural, Understandable but stiff or Wrong and write what they would say. Nothing here makes new wording.

  ui       Every two-language string of frontends/learn/index.html, check.html, common.js and play.js (the pairs written as
           name: ['English', 'Japanese']), with the English as the source. A machine wrote all of the Japanese and no person
           has checked it (frontends/learn/KNOWN-GAPS.md). Each string is run through the MTS checks that apply to plain text:
           the register of the reader profile (profiles/ja-seeker.json, です・ます) and the key terms (keyterms/ja.json, the
           "ja" edition). A finding is shown beside the line as a note from the computer, never applied by itself.
  nagoya,  The verses and the questions for people of an MTS run's hand-over (pilot/runs/<run>/HANDOVER.json), read as they
  mikawa,  are. A withheld run is refused, as on the dialect pages (scripts/dialect_pages.py), and sets() leaves it out.
  osaka,
  mikawaeast,
  nagoyamarkbook,
  nagoyamarkhome

  ui-es,   The screen text of the app and of the lesson player in a language whose strings are a file,
  ui-zh,   frontends/learn/ui-<code>.json (LANGS): every pair of the tables by its name with its English, its translation and
  ui-fr    its part of the app, the fixed lines of the pages (data-ui), and the lines of the courses' own data. The page reads
           the file itself when the set is opened (frontends/learn/check.html, setLines), so nothing of it is in the page;
           here the file is checked against the tables (problems) and written again when the English changes (--sync).
  site-es, The text of the website in that language, from the site's own strings file (frontends/i18n/<code>.json, sections
  site-zh, text and blocks). Offered only while that file is in the repo; the page reads it from the built site.
  site-fr

  python3 -I mts/review_sets.py ui        # the strings with a finding, and the counts
  python3 -I mts/review_sets.py nagoya    # the items of one dialect set
  python3 -I mts/review_sets.py ui-es     # the Spanish file against the tables: what is missing, stale or broken
  python3 -I mts/review_sets.py --sync    # write the three files again: the English and the parts from the tables, the translations kept

Standard library only.
"""
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEARN = os.path.join(ROOT, 'frontends', 'learn')
UI_FILES = ('index.html', 'check.html', 'common.js', 'play.js')
PLAYER = os.path.join(ROOT, 'frontends', 'gospel-japanese', 'index.html')  # the lesson player: its pairs are named gj:
I18N = os.path.join(ROOT, 'frontends', 'i18n')
LANGS = ('es', 'zh', 'fr')  # the languages whose screen text is a file, ui-<code>.json
OWN = {'es': 'Español', 'zh': '中文', 'fr': 'Français'}  # each named in itself
DRAFT = {'es': 'Borrador', 'zh': '草稿', 'fr': 'Brouillon'}  # the one status label (design/README.md, principle 2)
# Set names are lower-case letters only: the verifier page reads ?set=([a-z]+). The runs of 2026-12-10 in the register "modern mixed"
# (pilot/runs/*.modern) stand here where their own gate is open; Nagoya and West Mikawa keep the earlier runs while theirs are withheld.
RUNS = {'nagoya': ('Jhn.3.14-21.ja-nagoya.modern', {'en': 'Nagoya dialect', 'ja': '名古屋弁'}),
        'mikawa': ('Jhn.3.14-21.ja-mikawa-west.modern', {'en': 'West Mikawa dialect', 'ja': '西三河弁'}),
        'osaka': ('Jhn.3.14-21.ja-osaka.modern', {'en': 'Osaka dialect', 'ja': '大阪弁'}),
        'mikawaeast': ('Jhn.3.14-21.ja-mikawa-east', {'en': 'East Mikawa dialect', 'ja': '東三河弁'}),
        'nagoyamarkbook': ('Mrk.1.9-15.ja-nagoya-story-book', {'en': 'Nagoya dialect, Mark read as a book', 'ja': '名古屋弁（マルコ、本の語り）'}),
        'nagoyamarkhome': ('Mrk.1.9-15.ja-nagoya-story-home', {'en': 'Nagoya dialect, Mark told at home', 'ja': '名古屋弁（マルコ、家での語り）'})}
BOOKS = {'Jhn': ('John', 'ヨハネ'), 'Mrk': ('Mark', 'マルコ')}
PAGES = ('nagoya', 'mikawa')  # the sets that also have a page under languages/
DASHES = (chr(0x2014), chr(0x2013))
PARTS = {'onboarding': {'en': 'first setup', 'ja': 'はじめの設定'}, 'home': {'en': 'home', 'ja': 'ホーム'},
         'lesson': {'en': 'lessons', 'ja': 'レッスン'}, 'translating': {'en': 'translating', 'ja': '翻訳'},
         'index.html': {'en': 'the app', 'ja': 'アプリ'}, 'check.html': {'en': 'the review page', 'ja': '確認のページ'},
         'common.js': {'en': 'shared buttons', 'ja': '共通のボタン'}, 'play.js': {'en': 'more practice', 'ja': 'ほかの練習'}, 'player': {'en': 'the lesson player', 'ja': 'レッスンプレーヤー'}}

# name: ['English', 'Japanese'] with plain quoted strings; a pair built from variables is not a fixed string and is skipped.
STR = r"'((?:[^'\\]|\\.)*)'"
PAIR = re.compile(r"(\w+):\s*\[\s*" + STR + r"\s*,\s*" + STR + r"\s*\]")
SECTION = re.compile(r"/\*\s*([^*]{2,60}?)\s*\*/")
GROUP = re.compile(r"(\w+):\s*\{")


def unq(s):
    return re.sub(r"\\(.)", r"\1", s)


def _pairs(path, name, prefix, seen):
    """The fixed pairs of one file, in order (see ui_strings)."""
    out = []
    with open(path, encoding='utf8') as f:
        src = f.read()
    marks = sorted([(m.start(), 's', m.group(1).strip()) for m in SECTION.finditer(src)] +
                   [(m.start(), 'p', m) for m in PAIR.finditer(src)] +
                   [(m.start(), 'g', (m.group(1), m.end())) for m in GROUP.finditer(src)], key=lambda t: t[0])
    section, group, depth_at = '', '', -1
    for pos, kind, val in marks:
        if kind == 's':
            section = val if len(val) <= 30 else section  # a short comment names a part of a table; a long one explains code
        elif kind == 'g':
            group, depth_at = val  # the name, and where its { ends
        else:
            key, en, ja = val.group(1), unq(val.group(2)), unq(val.group(3))
            if not en.strip() and not ja.strip():
                continue
            if group and src.count('}', depth_at, pos) > src.count('{', depth_at, pos):  # the group closed before this pair
                group = ''
            base = '%s:%s%s' % (prefix, group + '.' if group else '', key)
            seen[base] = seen.get(base, 0) + 1
            sid = base if seen[base] == 1 else '%s.%d' % (base, seen[base])
            part = PARTS['player'] if prefix == 'gj' else PARTS.get(section if name == 'index.html' else name, PARTS['index.html'])
            out.append({'id': sid, 'file': name, 'section': part, 'key': key, 'en': en, 'ja': ja})
    return out


def ui_strings(folder=LEARN):
    """Every fixed English/Japanese pair, in file order, with the comment above it as its section. An id is the file and the
    key (and the group for a nested table such as v: { natural: [...] }); a key used twice in one file keeps a number."""
    out, seen = [], {}
    for name in UI_FILES:
        out += _pairs(os.path.join(folder, name), name, name.split('.')[0], seen)
    return out


# ---------- the screen text in a language that is a file: frontends/learn/ui-<code>.json ----------
FIXED = re.compile(r'<(\w+)\b[^>]*\bdata-ui="([^"]+)"[^>]*>(.*?)</\1>', re.S)  # a fixed line of a page: its name and its English
MARKS = re.compile(r'\{\w+\}|%s|__[A-Z_]+__|</?\w+[^>]*>')  # what a translation must keep as it is: {N}, %s, __NAME__, a tag
DICT = re.compile(r"""\{\s*'en':\s*('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*,\s*'ja':\s*['"]""")  # {'en': '...', 'ja': '...'} in a script
DATA_SCRIPTS = ('learn_pack.py', 'learn_pairs.py')
TURNED = os.path.join(ROOT, 'lessons', 'gospel-spanish', 'pack.json')
BOOK_NAMES = ('Genesis', 'Psalm', 'Matthew', 'John', 'Romans')  # a reference is shown by the name of its book (common.js, line)


def english(folder=LEARN, player=PLAYER):
    """Every line of screen text a language file must have, in order: [(name, English, part of the app)]. The pairs of the
    app, its verifier page and the shared script (ui_strings), the pairs of the lesson player (gj:), and the fixed lines
    of the three pages (the elements that carry data-ui)."""
    out = [(x['id'], x['en'], x['section']['en']) for x in ui_strings(folder) + _pairs(player, 'index.html', 'gj', {}) if x['en'].strip()]
    for path, part in ((os.path.join(folder, 'index.html'), 'index.html'), (os.path.join(folder, 'check.html'), 'check.html'), (player, 'player')):
        with open(path, encoding='utf8') as f:
            out += [(m.group(2), m.group(3).strip(), PARTS[part]['en']) for m in FIXED.finditer(f.read())]
    assert len({k for k, _, _ in out}) == len(out), 'a name is used twice'
    return out


def data_lines(folder=LEARN):
    """The lines of the courses' own data that a language file translates, English only, in order: every {'en': ..., 'ja': ...}
    written out in scripts/learn_pack.py and scripts/learn_pairs.py (the one line under a lesson, its prayer line, the names
    of the units, of the Bibles and of the scripts), the names of the languages taught and of who hears them (the unit
    files and the lesson pack), the scripts a pair of languages lets the learner choose from, the books of the unit verses, and
    the headings of the review set itself. Lesson content
    (goals and notes of a lesson pack, the notes of a unit file, the meanings) is not screen text and stays as it is."""
    out = []
    for name in DATA_SCRIPTS:
        with open(os.path.join(ROOT, 'scripts', name), encoding='utf8') as f:
            out += [unq(m.group(1)[1:-1]) for m in DICT.finditer(f.read())]
    packs = [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if re.search(r'-unit\d[\w-]*\.json$', n)] + [os.path.join(os.path.dirname(PLAYER), 'lessons.json')]
    for path in packs:
        pack = _load(path)
        lang = pack['language']
        out += [lang['name']['en'], lang['listener']['en']] + ([lang['pronunciation']['en']] if isinstance(lang.get('pronunciation'), dict) else [])
        out += [pack['bible']['changes']['en']] if isinstance((pack.get('bible') or {}).get('changes'), dict) else [pack['changes']['en']] if isinstance(pack.get('changes'), dict) else []  # said beside the Bible's credit
        out += [s[k]['en'] for s in pack.get('scripts', []) if s['id'] != 'roman' for k in ('name', 'note')]  # a pair of languages offers these (learn_pairs.py)
        out += [L['title']['en'] for L in pack.get('lessons', []) if path.endswith('.json') and 'unit' in os.path.basename(path) and L.get('title')]  # the headings of the review list
    with open(os.path.join(folder, 'index.html'), encoding='utf8') as f:  # a unit title the page itself gives a pair of languages
        out += re.findall(r"titles\[\d+\] = \{ en: '([^']+)', ja: '", f.read())
    for x in _load(TURNED)['lessons']:  # the speaking pack that is turned round for Spanish speakers: its title and goal are shown in their language
        out += [x['title']['en'], x['goal']['en']]
    for name in ('gospel-spanish', 'gospel-english-ja'):  # their speaking lessons
        out += [L['title']['en'] for L in _load(os.path.join(ROOT, 'lessons', name, 'pack.json'))['lessons']]
    out += list(BOOK_NAMES) + ['Reading', 'Speaking']  # the headings of the review list: "Spanish, Reading: John 3:16"
    out += ['Screen text, ' + p for p in dict.fromkeys(part for _, _, part in english(folder))]
    return list(dict.fromkeys(x for x in out if x.strip()))


def ui_path(code, folder=LEARN):
    return os.path.join(folder, 'ui-%s.json' % code)


def load_ui(code, folder=LEARN):
    return _load(ui_path(code, folder))


def ui_problems(code, folder=LEARN):
    """What is wrong with a language file, as lines of text; empty when it is whole. Every name of english() and every line
    of data_lines() must be there with a translation; the English kept beside a translation must be the English of the
    tables (a line whose English changed needs its translation read again); what a line holds as it is ({N}, %s, __NAME__, a
    tag) must be in the translation too; no long dash; the state label "Draft" is the one word of DRAFT."""
    d, out = load_ui(code, folder), []
    if d.get('code') != code or d.get('name') != OWN[code]:
        out.append('the file does not say it is %s (%s)' % (code, OWN[code]))
    want, have = english(folder), d.get('ui', {})
    for k, en, part in want:
        if k not in have:
            out.append('%s: missing' % k); continue
        got = have[k]
        if got[0] != en or got[2] != part:
            out.append('%s: the English or the part changed (run mts/review_sets.py --sync, then read the translation again)' % k)
        if not got[1].strip():
            out.append('%s: no translation' % k)
        elif sorted(MARKS.findall(en)) != sorted(MARKS.findall(got[1])):
            out.append('%s: does not keep %s' % (k, ' '.join(sorted(set(MARKS.findall(en)) ^ set(MARKS.findall(got[1]))))))
        if any(x in got[1] for x in DASHES):
            out.append('%s: has a long dash' % k)
    out += ['%s: not a line of the tables any more' % k for k in have if k not in {w[0] for w in want}]
    lines, data = data_lines(folder), d.get('data', {})
    for en in lines:
        if not data.get(en, '').strip():
            out.append('data, no translation: %s' % en)
        elif sorted(MARKS.findall(en)) != sorted(MARKS.findall(data[en])) or any(x in data[en] for x in DASHES):
            out.append('data, a mark is not kept or a long dash: %s' % en)
    out += ['data, not a line of the courses any more: %s' % en for en in data if en not in set(lines)]
    for k in ('common:draft', 'index:draftWord'):
        if k in have and have[k][1].strip().lower() != DRAFT[code].lower():
            out.append('%s: the state label is "%s" in this language' % (k, DRAFT[code]))
    return out


def sync(code, new=None, folder=LEARN):
    """Write a language file again: every line of english() with its English and its part as the tables have them now, and
    every line of data_lines(); the translations are kept (new: {'ui': {name: text}, 'data': {English: text}} to add or
    change). A line with no translation yet is written with an empty one, and ui_problems names it. One line a string, so a
    change shows as one line."""
    path = ui_path(code, folder)
    old = _load(path) if os.path.exists(path) else {'ui': {}, 'data': {}}
    new = new or {}
    ui = {k: (new.get('ui', {}).get(k) or (old['ui'][k][1] if k in old['ui'] else '')) for k, _, _ in english(folder)}
    data = {en: (new.get('data', {}).get(en) or old['data'].get(en, '')) for en in data_lines(folder)}
    js = lambda x: json.dumps(x, ensure_ascii=False)
    rows = ['{', ' "code": %s,' % js(code), ' "name": %s,' % js(OWN[code]), ' "ui": {']
    rows += ',\n'.join('  %s: %s' % (js(k), js([en, ui[k], part])) for k, en, part in english(folder)).split('\n')
    rows += [' },', ' "data": {']
    rows += ',\n'.join('  %s: %s' % (js(en), js(t)) for en, t in data.items()).split('\n')
    rows += [' }', '}']
    with open(path, 'w', encoding='utf8') as f:
        f.write('\n'.join(rows) + '\n')
    return len(ui), len(data)


def short(text):
    """A short name for a line that has none, from its English: the same sum as the page makes (check.html, short)."""
    h = 5381
    for c in text.encode('utf-16-le').decode('utf-16-le'):
        for unit in ([ord(c)] if ord(c) < 0x10000 else [0xD800 + ((ord(c) - 0x10000) >> 10), 0xDC00 + ((ord(c) - 0x10000) & 0x3FF)]):
            h = ((h << 5) + h + unit) & 0xFFFFFFFF
    digits, out = '0123456789abcdefghijklmnopqrstuvwxyz', ''
    while True:
        h, r = divmod(h, 36)
        out = digits[r] + out
        if not h:
            return out


def _line(name, sid, code, where, text, meaning):
    return {'id': '%s:%s' % (name, sid), 'set': name, 'kind': 'ui', 'state': 'draft', 'tl': code, 'where': {'en': where}, 'text': text,
            'reading': '', 'pronunciation': '', 'meaning': meaning}


def lang_items(code, folder=LEARN):
    """The lines of the set ui-<code> as the page makes them from the file (check.html, setLines): every line of screen text
    and of course data that has a translation, the English it came from as its meaning."""
    d, name = load_ui(code, folder), 'ui-' + code
    return ([_line(name, k, code, 'Screen text, ' + u[2], u[1], u[0]) for k, u in d['ui'].items() if u[1]] +
            [_line(name, 'd:' + short(en), code, 'Lesson lines', t, en) for en, t in d['data'].items() if t])


def site_items(code, i18n=I18N):
    """The lines of the set site-<code>, from the site's strings file of that language: its text and its blocks."""
    d, name = _load(os.path.join(i18n, code + '.json')), 'site-' + code
    return ([_line(name, 't:' + short(en), code, 'Website text', t, en) for en, t in (d.get('text') or {}).items() if t] +
            [_line(name, 'b:' + short(en), code, 'Website paragraphs', t, en) for en, t in (d.get('blocks') or {}).items() if t])


def lang_sets(folder=LEARN, i18n=I18N):
    """What the verifier page needs to offer the sets of each language: ui-<code> where its file is here, site-<code> where
    the site has a strings file for it. Only the names: the page reads the lines from the files themselves."""
    about = {}
    for code in LANGS:
        if os.path.exists(ui_path(code, folder)):
            about['ui-' + code] = {'kind': 'ui', 'lang': code, 'own': OWN[code]}
    for code in LANGS:
        if os.path.exists(os.path.join(i18n, code + '.json')):
            about['site-' + code] = {'kind': 'site', 'lang': code, 'own': OWN[code]}
    return about


def _load(path):
    with open(path, encoding='utf8') as f:
        return json.load(f)


def profile_register(pid='ja-seeker'):
    return _load(os.path.join(HERE, 'profiles', pid + '.json'))['register']


POLITE = re.compile(r'(です|ます|ません|ました|でした|ましょう|ください|でしょう|ませんか|ですか|なさい|どうぞ)')
SENTENCE_END = re.compile(r'[。？！?]')


def ui_checks(item, terms=None):
    """The findings of the MTS checks that apply to a line of screen text. Empty when nothing is found."""
    en, ja, found = item['en'], item['ja'], []
    if not ja.strip():
        found.append({'en': 'No Japanese.', 'ja': '日本語がありません。'})
    elif ja.strip() == en.strip() and re.search('[A-Za-z]{3}', en):
        found.append({'en': 'The Japanese is the same as the English.', 'ja': '日本語が英語のままです。'})
    if any(d in ja for d in DASHES):
        found.append({'en': 'Has a long dash.', 'ja': '長いダッシュがあります。'})
    # register (profile ja-seeker: です・ます): every full sentence should end politely; labels and button names are not sentences
    for s in [x for x in re.split(r'(?<=[。？！?])', ja) if SENTENCE_END.search(x)]:
        body = re.sub(r'[」』）)\s。？！?]+$', '', s)
        if len(body) > 6 and not POLITE.search(body[-8:]):
            found.append({'en': 'Ends without です・ます, the form of the reader profile (fine for a short heading; a reader decides): ' + s.strip(),
                          'ja': 'です・ますで終わっていない文です（短い見出しならよいかもしれません）：' + s.strip()})
            break
    for t in terms if terms is not None else key_terms():
        if re.search(r'\b%s\b' % re.escape(t['english']), en) and not re.search(t['match'], ja):
            found.append({'en': 'Key term: "%s" is %s in the key-term list (keyterms/ja.json).' % (t['english'], t['rendering']),
                          'ja': '大事なことば：「%s」は、ことばの一覧では「%s」です。' % (t['english'], t['rendering'])})
    return found


def key_terms():
    """The "ja" renderings of the key-term list, for the English words a screen line could use (God, Son, believe ...)."""
    out = []
    for t in _load(os.path.join(HERE, 'keyterms', 'ja.json'))['terms']:
        ed = (t.get('editions') or {}).get('ja')
        word = re.sub(r'^to ', '', t.get('english', '')).split(',')[0].strip()
        if ed and ed.get('match') and word[:1].isupper() and ' ' not in word:  # names such as God, Son, Spirit; not save or time
            out.append({'english': word, 'rendering': ed['rendering'], 'match': ed['match']})
    return out


def ui_items(folder=LEARN):
    """The verifier page's items of the set "ui"."""
    terms = key_terms()
    items = []
    for s in ui_strings(folder):
        items.append({'id': 'ui:' + s['id'], 'set': 'ui', 'kind': 'ui', 'state': 'draft',
                      'where': {'en': 'Screen text, ' + s['section']['en'], 'ja': '画面のことば：' + s['section']['ja']},
                      'text': s['ja'], 'reading': '', 'pronunciation': '', 'meaning': s['en'], 'check': ui_checks(s, terms)})
    return items


def q_ref(r, en, ja, passage):
    """Where a question points: one or more verses (Mrk.1.10, Mrk.1.12 -> Mark 1:10, 1:12), or the whole passage."""
    parts = [x.strip().split('.', 1)[1].replace('.', ':') for x in r.split(',') if x.strip().count('.') >= 2]
    if not parts:
        return {'en': '%s %s' % (en, passage), 'ja': '%s %s' % (ja, passage)}
    return {'en': en + ' ' + ', '.join(parts), 'ja': ja + ' ' + ', '.join(parts)}


def q_sha(text):
    """The fingerprint of a question's text that its options are written against (QUESTION-OPTIONS.json)."""
    return hashlib.sha1(text.encode('utf8')).hexdigest()[:8]


def question_options(run_dir):
    """The answers a reader can pick for each question of a run (pilot/runs/<run>/QUESTION-OPTIONS.json), by question id.
    Written by a person from what each question itself names; the page adds "not sure" and "something else"."""
    p = os.path.join(run_dir, 'QUESTION-OPTIONS.json')
    return _load(p)['questions'] if os.path.exists(p) else {}


# What a reader needs, the line the dialect pages show (scripts/dialect_pages.py). The run's own label, which says how the
# draft was made, stays in the run's file (Kentaro, 2026-12-10: no made-by-AI or not-checked notes on a page).
DIALECT_LABEL = {'native': '最初の下書きです。聖書本文ではありません。おかしいところを教えてください。',
                 'en': 'A first draft. It is not Scripture. Please tell us what is wrong.'}


def dialect_items(name, runs=os.path.join(HERE, 'pilot', 'runs')):
    """The verifier page's items of one dialect set: each verse of the hand-over beside the Freedom Bible, then its questions."""
    run, lang = RUNS[name]
    d = _load(os.path.join(runs, run, 'HANDOVER.json'))
    assert d['withheld'] is False and not d['withheld_because'], (run, 'is withheld: it must not be shown')
    assert all(v['origin'] == 'model-draft' for v in d['verses']), run
    ref = lambda r: r.split('.', 1)[1].replace('.', ':')
    passage = ref(run.split('.ja-')[0])  # Jhn.3.14-21 -> 3:14-21
    en, ja = BOOKS[run.split('.')[0]]
    items = []
    for v in d['verses']:
        items.append({'id': 'dialect:%s:%s#%s' % (name, v['ref'], v['draft_sha'][:8]), 'set': name, 'kind': 'dialect', 'state': 'draft',
                      'where': {'en': '%s, %s %s' % (lang['en'], en, passage), 'ja': '%s：%s %s' % (lang['ja'], ja, passage)},
                      'ref': {'en': en + ' ' + ref(v['ref']), 'ja': ja + ' ' + ref(v['ref'])},
                      'text': v['text_with_added_words_marked'], 'reading': '', 'pronunciation': '', 'meaning': v['standard_text']})
    extra = os.path.join(runs, run, 'QUESTIONS-EXTRA.json')  # questions a person added for the reviewer after the run
    more = _load(extra)['questions'] if os.path.exists(extra) else []
    opts = question_options(os.path.join(runs, run))
    for q in d.get('questions_for_people', []) + more:
        o = opts.get(q['id'])
        items.append({'id': 'dialect:%s:%s' % (name, q['id']), 'set': name, 'kind': 'question', 'state': 'draft',
                      'where': {'en': '%s, questions' % lang['en'], 'ja': '%s：質問' % lang['ja']},
                      'ref': q_ref(q['ref'], en, ja, passage),
                      'text': q['question'], 'reading': '', 'pronunciation': '', 'meaning': '',
                      # the answers the question names, as a list to pick from on the page; none if the question changed
                      'options': o['options'] if o and o['sha'] == q_sha(q['question']) else []})
    return items, {'run': run, 'name': lang, 'label': DIALECT_LABEL, 'model': d.get('model', ''), 'date': d.get('date', '')}


def withheld(name, runs=os.path.join(HERE, 'pilot', 'runs')):
    """True while the run's own gate holds its hand-over back (run_report.gate): such a set is listed in RUNS but not shown."""
    d = _load(os.path.join(runs, RUNS[name][0], 'HANDOVER.json'))
    return bool(d['withheld'] or d['withheld_because'])


def sets():
    """Everything the verifier page needs for the sets: the items and, per set, what to say above them. A withheld run is left out,
    and comes in by itself once a person has opened its gate."""
    items, about = ui_items(), {'ui': {'name': {'en': 'Japanese screen text', 'ja': '画面の日本語'}}}
    for name in RUNS:
        if withheld(name):
            continue
        its, info = dialect_items(name)
        info['page'] = name in PAGES  # a one-page reading of the draft on the site (scripts/dialect_pages.py)
        items += its
        about[name] = info
    about.update(lang_sets())  # the sets of a language that is a file: named here, their lines read by the page
    return items, about


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'ui'
    if what == '--sync':
        for code in LANGS:
            print(code, '%d lines of screen text, %d lines of course data' % sync(code), '| problems: %d' % len(ui_problems(code)))
    elif what[:3] == 'ui-' and what[3:] in LANGS:
        found = ui_problems(what[3:])
        print('\n'.join(found))
        print('%s: %d lines, %d problems' % (what, len(lang_items(what[3:])), len(found)))
    elif what[:5] == 'site-' and what[5:] in LANGS:
        print('%s: %d lines' % (what, len(site_items(what[5:]))))
    elif what == 'ui':
        its = ui_items()
        flagged = [i for i in its if i['check']]
        for i in flagged:
            print(i['id'], '|', i['text'][:60], '|', ' / '.join(c['en'] for c in i['check'])[:160])
        print('%d strings, %d with a finding (register profile: %s)' % (len(its), len(flagged), profile_register()))
    else:
        its, info = dialect_items(what)
        for i in its:
            print(i['id'], '|', i['text'][:70])
        print(len(its), 'items from', info['run'])
