"""Check lesson packs (lessons/README.md) and say in plain words what to fix. Run by make check.

    python3 scripts/check_lessons.py                         every pack in the repository
    python3 scripts/check_lessons.py lessons/xyz/pack.json   one pack

"Fix" lines must be put right before the pack can be used. "Later" lines can wait, but not past the day it goes on the site.
"""
import difflib, glob, json, os, re, sys, unicodedata

import lesson_pack
import workspace_books

ROOT = lesson_pack.ROOT
TEMPLATE = os.path.join(ROOT, 'lessons', 'template', 'pack.json')
STATUS = ('draft', 'in review', 'checked')
# ISO 639-1. A language with a two-letter code uses it; every other language has a three-letter code.
TWO = set('''aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en
eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj
kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc
oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to
tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu'''.split())
CODE = re.compile(r'^[a-z]{2,3}(-[A-Z][a-z]{3})?(-([A-Z]{2}|[0-9]{3}))?(-([a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*(-x(-[a-z0-9]{1,8})+)?$')
SPEECH = re.compile(r'^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$')
SLUG = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
REF = re.compile(r'^[1-3]?[A-Za-z]{2,3}\.[0-9]+\.[0-9]+(-[0-9]+)?$')
BOOKS = [row[0] for row in workspace_books.OT_BOOKS + workspace_books.BOOKS]  # Gen to Rev, the codes of a "ref"
NT_NAMES = workspace_books.table()[1]
BOOK_NAMES = dict(workspace_books.ot_table(NT_NAMES)[1], **NT_NAMES)  # what else people write for a book: joh, matt, ps
WHO = re.compile(r'^(speaker|reviewer|reader|leader) [0-9]+$')
NOT_OPEN = re.compile(r'all rights reserved|fair use|unknown|not sure|no idea|to be asked|pending|^\?+$', re.I)
EMAIL = re.compile(r'[^\s@]+@[^\s@]+\.[^\s@]+')
FIELDS = {
    'the pack': 'about id title description language meaning_language licence review bible verses lessons',
    'language': 'code name listener direction pronunciation speech fonts',
    'review': 'status note',
    'bible': 'version licence source credit',
    'verse': 'ref reference text pieces words hear checked_by',
    'lesson': 'id title goal note phrases verses',
    'phrase': 'id text reading pronunciation meaning parts checked_by',
    'piece': 'text reading pronunciation meaning',
}
PROGRAMMER = ('pronounce', 'verse_cards')  # only the Japanese pack has these (lessons/README.md, For programmers)


class Broken(Exception):
    pass


def read(path):
    """The pack in the file, or Broken with a message a person can act on."""
    try:
        with open(path, encoding='utf-8-sig') as f:
            raw = f.read()
    except OSError:
        raise Broken('The file %s cannot be opened. Is the name right?' % path)
    except UnicodeDecodeError:
        raise Broken('The file is not saved as UTF-8 text. Save it again and choose UTF-8, so that every script is kept.')

    def pairs(items):
        seen = {}
        for k, v in items:
            if k in seen:
                raise Broken('"%s" is written twice in the same place%s. Keep one of them.'
                             % (k, ' (near "%s")' % seen['id'] if isinstance(seen.get('id'), str) else ''))
            seen[k] = v
        return seen
    try:
        pack = json.loads(raw, object_pairs_hook=pairs)
    except json.JSONDecodeError as e:
        line = raw.split('\n')[e.lineno - 1].strip()
        hint = ('This line has curly quotation marks (“ ”). Change the ones around names and texts to straight ones (").'
                if re.search('[“”]', line) else
                'Most often a comma is missing at the end of the line before, there is one comma too many before a closing } or ], '
                'or a " is missing.')
        raise Broken('The file cannot be read from line %d on: %s\n       %s' % (e.lineno, line[:90] or '(end of the file)', hint))
    if not isinstance(pack, dict):
        raise Broken('The file must start with { and end with }, like the template.')
    return pack


def check(pack, template=False, ours=False):
    """(fixes, laters): what must be put right, and what can wait. template: placeholders are allowed. ours: the Japanese
    pack, which may use the two fields for programmers."""
    fix, later, no_ja = [], [], []

    def text(v):
        return isinstance(v, str) and bool(v.strip())

    def obj(v, kind, where):
        """True if v is a { } with only known fields."""
        if not isinstance(v, dict):
            fix.append('%s: there must be a { } block here, like in the template.' % where)
            return False
        known = FIELDS[kind].split() + (list(PROGRAMMER) if kind == 'the pack' else [])
        for k in v:
            if k not in known:
                near = difflib.get_close_matches(k, known, 1)
                fix.append('%s: "%s" is not a field we know.%s' % (where, k, ' Did you mean "%s"?' % near[0] if near else ' Take it out, or look at the list in lessons/README.md.'))
        return True

    def rows(v, where, what):
        if v is None:
            return []
        if not isinstance(v, list):
            fix.append('%s: %s must be a list between [ and ].' % (where, what))
            return []
        return v

    def both(v, where, what):
        """A page text: English now, Japanese before it goes on the site."""
        if not isinstance(v, dict) or not text(v.get('en')):
            fix.append('%s: %s is missing. Write it in English, after "en".' % (where, what))
            return
        for k in v:
            if k not in ('en', 'ja'):
                fix.append('%s: %s has "%s". Page texts are in English ("en") and Japanese ("ja") only.' % (where, what, k))
        if not text(v.get('ja')):
            no_ja.append('%s, %s' % (where, what))

    def who(v, where):
        c = v.get('checked_by')
        if c is None:
            fix.append('%s: "checked_by" is missing. Write "" if nobody has checked it yet.' % where)
        elif c != '' and not (isinstance(c, str) and WHO.match(c)):  # the value is not repeated here: it may be a name
            fix.append('%s: "checked_by" must be "" or a role with a number, such as "speaker 1", "reader 1" or "leader 1". '
                       'Never write a person\'s name or place.' % where)
        return text(c)

    def same(parts, whole):
        return re.sub(r'\s+', '', ''.join(parts)) == re.sub(r'\s+', '', whole)

    if not obj(pack, 'the pack', 'The pack'):
        return fix, later
    for k in PROGRAMMER:
        if k in pack and not ours:
            fix.append('The pack: "%s" is only for programmers (lessons/README.md). Take it out.' % k)
    if not text(pack.get('id')) or not SLUG.match(pack['id']):
        fix.append('The pack: "id" must be a short name in small English letters with hyphens, such as "gospel-mylanguage".')
    both(pack.get('title'), 'The pack', 'the title')
    both(pack.get('description'), 'The pack', 'the description')
    if not text(pack.get('licence')):
        fix.append('The pack: "licence" is missing. It says how others may use the lessons you wrote. Ours are "MIT" (free for everyone).')

    # ---- the language
    lang, pron, rtl = pack.get('language'), None, False
    if lang is None:
        fix.append('The pack: the "language" block is missing. Copy it from the template.')
    elif obj(lang, 'language', 'Language'):
        code = lang.get('code')
        if not text(code) or not CODE.match(code) or (len(code.split('-')[0]) == 2 and code.split('-')[0] not in TWO):
            fix.append('Language: "code" must be the international code of the language, two or three small letters%s. It is not the code of '
                       'a country. Look it up at https://iso639-3.sil.org/ (a two-letter code goes first if there is one).'
                       % (' ("%s" is not one)' % code if text(code) else ''))
        elif re.match(r'q[a-t][a-z](-|$)', code) and not template:
            fix.append('Language: "code" is still "%s" from the template. Look up the code of your language at https://iso639-3.sil.org/ .' % code)
        both(lang.get('name'), 'Language', 'the name of the language')
        both(lang.get('listener'), 'Language', '"listener" (such as "a Japanese listener")')
        if lang.get('direction') not in ('ltr', 'rtl'):
            fix.append('Language: "direction" must be "ltr" (written from left to right, like English) or "rtl" (from right to left, like Hebrew).')
        rtl = lang.get('direction') == 'rtl'
        pron = lang.get('pronunciation')
        if pron is None:
            fix.append('Language: "pronunciation" is missing. Write the name of the line that shows the sound in English letters, or "" if there is none.')
        elif pron != '':
            both(pron, 'Language', 'the name of the pronunciation line')
        if not isinstance(lang.get('speech'), str) or (lang['speech'] and not SPEECH.match(lang['speech'])):
            fix.append('Language: "speech" must be the code of the voice a phone or computer reads with, such as "ja-JP", or "" if there is no such voice.')
        fonts = lang.get('fonts', {})
        with open(os.path.join(ROOT, 'design', 'tokens.css'), encoding='utf8') as f:
            tokens = set(re.findall(r'(--[\w-]+)\s*:', f.read()))
        if not isinstance(fonts, dict) or any(k not in ('text', 'verse') or str(v) not in tokens for k, v in fonts.items()):
            fix.append('Language: "fonts" is not needed. Take it out, and the group chooses the font with you.')

    # ---- who has checked it
    review = pack.get('review')
    status = review.get('status') if isinstance(review, dict) else None
    if review is None:
        fix.append('The pack: the "review" block is missing. It says whether people have checked the lessons.')
    elif obj(review, 'review', 'Review'):
        if status not in STATUS:
            fix.append('Review: "status" must be "draft", "in review" or "checked".')
        if status != 'checked':
            both(review.get('note'), 'Review', 'the note that tells a visitor what has not been checked yet')

    # ---- Scripture
    unchecked, verses, refs = [], rows(pack.get('verses'), 'The pack', '"verses"'), []
    bible = pack.get('bible')
    if bible is not None and obj(bible, 'bible', 'Bible'):
        for k, what in (('version', 'the name of the Bible version, as it is written in its own language'),
                        ('licence', 'the licence that lets everyone use this version, such as "public domain" or "CC BY-SA 4.0"'),
                        ('source', 'the web address where the text and its licence can be read')):
            if not text(bible.get(k)):
                fix.append('Bible: "%s" is missing. Write %s.' % (k, what))
        if text(bible.get('licence')) and NOT_OPEN.search(bible['licence']):
            fix.append('Bible: the licence says "%s". We can only use a version whose owner has already made it free to copy. Choose another version, or ask us.' % bible['licence'])
        both(bible.get('credit'), 'Bible', 'the credit line shown on the page')
    elif verses and bible is None:
        fix.append('The pack: there are Bible verses, but the "bible" block with the version and its licence is missing.')
    whole = lesson_pack.with_cards(pack)['verses'] if ours else verses
    for i, v in enumerate(whole):
        where = 'Verse %d' % (i + 1)
        if not obj(v, 'verse', where):
            continue
        ref = v.get('ref')
        if not text(ref) or not REF.match(ref):
            fix.append('%s: "ref" must be book, chapter and verse with dots, such as "Jhn.3.16".' % where)
        else:
            where += ' (%s)' % ref
            book, chapter, verse = ref.split('.')
            numbers = [int(n) for n in verse.split('-')]
            if book not in BOOKS:
                known = BOOK_NAMES.get(workspace_books.key(book))
                near = [known] if known else difflib.get_close_matches(book.title(), BOOKS, 1, 0.6)
                fix.append('%s: "%s" is not a book code we use.%s' % (where, book, ' Did you mean "%s"?' % near[0] if near else
                                                                     ' Use the three-letter code, such as "Jhn" for John or "1Co" for 1 Corinthians.'))
            elif not int(chapter) or not numbers[0]:
                fix.append('%s: there is no chapter 0 and no verse 0. Look the reference up in your Bible.' % where)
            elif numbers[-1] < numbers[0]:
                fix.append('%s: the last verse comes before the first. Write the smaller number first, such as "Jhn.3.16-18".' % where)
            if ref in refs:
                fix.append('%s: this verse is in the list twice. Keep one.' % where)
            refs.append(ref)
        both(v.get('reference'), where, 'the reference as people read it, such as "John 3:16"')
        if ours:  # checked by tests/test_cards.py
            continue
        if not text(v.get('text')):
            fix.append('%s: the Bible text is missing. Copy it from the version, letter for letter.' % where)
        pieces = rows(v.get('pieces'), where, '"pieces"')
        if not pieces:
            fix.append('%s: "pieces" is empty. Cut the verse into short pieces and give each its meaning.' % where)
        for name, items in (('piece', pieces), ('word', rows(v.get('words'), where, '"words"'))):
            for n, p in enumerate(items):
                w = '%s, %s %d' % (where, name, n + 1)
                if obj(p, 'piece', w):
                    for k, what in (('text', 'the text'), ('meaning', 'the meaning in English')) + ((('pronunciation', 'the pronunciation'),) if pron else ()):
                        if not text(p.get(k)):
                            fix.append('%s: %s is missing.' % (w, what))
        if text(v.get('text')) and pieces and all(isinstance(p, dict) and text(p.get('text')) for p in pieces) and not same([p['text'] for p in pieces], v['text']):
            fix.append('%s: the pieces put together are not the same as the verse. Compare them letter by letter.' % where)
        if v.get('hear') is not None:
            both(v['hear'], where, 'the note on what a listener hears')
        if not who(v, where):
            unchecked.append(where)

    # ---- the lessons
    lessons, ids, lesson_ids, used = rows(pack.get('lessons'), 'The pack', '"lessons"'), {}, [], set()
    if not lessons:
        fix.append('The pack: there are no lessons yet. Write at least one.')
    strong = {'L': 0, 'R': 0}
    for i, L in enumerate(lessons):
        where = 'Lesson %d' % (i + 1)
        if not obj(L, 'lesson', where):
            continue
        if not text(L.get('id')) or not SLUG.match(L['id']):
            fix.append('%s: "id" must be a short name in small English letters with hyphens, such as "good-news".' % where)
        elif L['id'] in lesson_ids:
            fix.append('%s: another lesson already has the id "%s". Give this one a different id.' % (where, L['id']))
        else:
            lesson_ids.append(L['id'])
        for k in ('title', 'goal', 'note'):
            both(L.get(k), where, 'the ' + k)
        phrases = rows(L.get('phrases'), where, '"phrases"')
        if not phrases:
            fix.append('%s: there are no phrases. A lesson needs at least one.' % where)
        for n, p in enumerate(phrases):
            w = '%s, phrase %d' % (where, n + 1)
            if not obj(p, 'phrase', w):
                continue
            pid = p.get('id')
            if not text(pid) or not SLUG.match(pid):
                fix.append('%s: "id" must be a short name in small English letters with hyphens, such as "good-morning".' % w)
            else:
                w += ' ("%s")' % pid
                if pid in ids:
                    fix.append('%s: %s already has this id. Give this one a different id.' % (w, ids[pid]))
                else:
                    ids[pid] = w
            for k, what in (('text', 'the phrase in your language is missing.'), ('meaning', 'the meaning is missing. Write in English what the phrase means.')):
                if not text(p.get(k)):
                    fix.append('%s: %s' % (w, what))
            if pron and not text(p.get('pronunciation')):
                fix.append('%s: the pronunciation is missing. Write how it sounds in English letters.' % w)
            for c in p['text'] if text(p.get('text')) else '':  # which way do the letters run?
                way = {'L': 'L', 'R': 'R', 'AL': 'R'}.get(unicodedata.bidirectional(c))
                if way:
                    strong[way] += 1
            if 'parts' in p:
                parts = rows(p['parts'], w, '"parts"')
                if not parts or not all(isinstance(x, list) and len(x) == 2 and text(x[0]) and isinstance(x[1], str) for x in parts):
                    fix.append('%s: each part must be ["the text", "its pronunciation"]. Without a pronunciation line the second one is "".' % w)
                else:
                    if text(p.get('text')) and not same([x[0] for x in parts], p['text']):
                        fix.append('%s: the parts put together are not the same as the phrase. Compare them letter by letter.' % w)
                    if pron and text(p.get('pronunciation')) and not same([x[1] for x in parts], p['pronunciation']):
                        fix.append('%s: the pronunciations of the parts put together are not the same as the pronunciation of the phrase.' % w)
            if not who(p, w):
                unchecked.append(w)
        for ref in rows(L.get('verses', []), where, '"verses"'):
            if ref not in refs:
                fix.append('%s: it uses the verse "%s", which is not in the "verses" list of the pack.' % (where, ref))
            elif isinstance(ref, str):
                used.add(ref)

    if strong['R'] + strong['L'] and not template and isinstance(lang, dict) and lang.get('direction') in ('ltr', 'rtl') and (strong['R'] > strong['L']) != rtl:
        fix.append('Language: "direction" is "%s", but the phrases are mostly written in a script that goes the other way. Change it to "%s".'
                   % (lang['direction'], 'ltr' if rtl else 'rtl'))
    if status == 'checked' and unchecked:
        fix.append('Review: the status is "checked", but %d phrase(s) or verse(s) have nobody in "checked_by", first: %s. Use "in review" until every one is checked.' % (len(unchecked), unchecked[0]))
    for ref in refs:
        if ref not in used:
            later.append('The verse %s is in the list, but no lesson uses it.' % ref)
    if no_ja:
        later.append('%d page text(s) have no Japanese yet, first: %s. You do not have to write it; the group adds it before the page goes on the site.' % (len(no_ja), no_ja[0]))

    # ---- the whole file
    def walk(v, where):
        if isinstance(v, dict):
            for k in v:
                walk(v[k], '%s, %s' % (where, k) if where else k)
        elif isinstance(v, list):
            for n, x in enumerate(v):
                walk(x, '%s %d' % (where, n + 1))
        elif isinstance(v, str):
            if '[[' in v and not template:
                fix.append('%s: this is still the text of the template: %s' % (where, v[:70]))
            if EMAIL.search(v):
                fix.append('%s: there is an email address. Take it out; lessons never name or locate a person.' % where)
    walk(pack, '')
    return fix, later


def check_file(path):
    real = os.path.realpath(path)
    try:
        return check(read(path), template=real == os.path.realpath(TEMPLATE), ours=real == os.path.realpath(lesson_pack.JAPANESE))
    except Broken as e:
        return [str(e)], []


def main(args):
    paths = args or [lesson_pack.JAPANESE] + sorted(glob.glob(os.path.join(ROOT, 'lessons', '*', 'pack.json')))
    bad = 0
    for path in paths:
        fix, later = check_file(path)
        bad += bool(fix)
        print('check_lessons: %s: %s' % (os.path.relpath(path, ROOT) if not args else path, '%d thing(s) to fix' % len(fix) if fix else 'ok'))
        for m in fix:
            print('  Fix: ' + m)
        for m in later:
            print('  Later: ' + m)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
