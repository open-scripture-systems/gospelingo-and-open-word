"""Put a lesson pack into the lesson player (frontends/gospel-japanese/index.html). The format is in lessons/README.md.

The player is the same for every language. The pack holds everything that belongs to one language: its name, code, writing
direction, pronunciation line, device voice, fonts, page texts, Bible version with its licence, review status and lessons.
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAPANESE = os.path.join(ROOT, 'frontends', 'gospel-japanese', 'lessons.json')


def load(path):
    with open(path, encoding='utf8') as f:
        return json.load(f)


def with_cards(pack):
    """Verses that are only named in the pack take their text from a file of checked verse cards (verse_cards), so no Bible
    text is typed twice. The cards use the Study Workspace's field names (ja, yomi, en). They have no pronunciation line: the
    pack gives one for each piece, in order (pronunciations)."""
    if not pack.get('verse_cards'):
        return pack
    cards = {c['ref']: c for c in load(os.path.join(ROOT, pack['verse_cards']))['cards']}
    part = lambda p: {'text': p['ja'], 'reading': p['yomi'], 'meaning': p['en']}
    verses = []
    for v in pack['verses']:
        c = cards[v['ref']]
        sounds = v['pronunciations']
        assert len(sounds) == len(c['pieces']), '%s: one pronunciation for each piece of the card' % v['ref']
        v = dict({k: v[k] for k in v if k != 'pronunciations'}, text=''.join(p['ja'] for p in c['pieces']), pieces=[dict(part(p), pronunciation=r) for p, r in zip(c['pieces'], sounds)], words=[part(w) for w in c['words']])
        if c.get('hear'):
            v['hear'] = c['hear']
        verses.append(v)
    return dict(pack, verses=verses)


SCREENS = ('es', 'zh', 'fr')  # the languages whose screen text is a file: frontends/learn/ui-<code>.json (mts/review_sets.py checks them)


def screens(lang, bible):
    """The player's screen text in the languages of SCREENS, for the page: {code: {ui: {name: text}, N: the name of the
    language taught, listener: who hears it}}. The lines are the ones of the strings file whose names start with gj:. A
    line that names the language taught (__NAME__), its pronunciation line (__PRON__) or its Bible (__CREDIT__) gets them
    here, the first two in the language of the screens where the file's "data" has them. A missing file gives nothing,
    and the page then shows English."""
    out = {}
    for code in SCREENS:
        path = os.path.join(ROOT, 'frontends', 'learn', 'ui-%s.json' % code)
        if not os.path.exists(path):
            continue
        d = load(path)
        said = lambda t: html.escape(d['data'].get(t['en']) or t['en'], quote=False) if t else ''
        put = lambda x: x.replace('__NAME__', said(lang['name'])).replace('__PRON__', said(lang['pronunciation'])).replace('__CREDIT__', html.escape(bible['credit']['en'], quote=False) if bible else '')
        out[code] = {'ui': {k: put(v[1]) for k, v in d['ui'].items() if k.startswith('gj:') and v[1]},
                     'N': d['data'].get(lang['name']['en']) or lang['name']['en'], 'listener': d['data'].get(lang['listener']['en']) or lang['listener']['en']}
    return out


def fill(s, path, verses=True):
    """The player page s with the pack at path in it. verses=False leaves the Bible verses out and keeps the phrases."""
    pack = with_cards(load(path))
    lang, bible = pack['language'], pack.get('bible')
    shown = [dict({'words': []}, **{k: v[k] for k in ('ref', 'reference', 'text', 'pieces', 'words', 'hear') if k in v}) for v in pack.get('verses', [])] if verses else []
    lessons = [dict(L, verses=L['verses'] if verses else [],
                    phrases=[{k: p[k] for k in p if k != 'checked_by'} for p in L['phrases']]) for L in pack['lessons']]
    # <!--if x--> ... <!--end-->: a part of the page that only some packs have
    have = {'unchecked': pack['review']['status'] != 'checked', 'pronunciation': lang['pronunciation'], 'speech': lang['speech'], 'bible': bible}
    s = re.sub(r'<!--if (\w+)-->(.*?)<!--end-->', lambda m: m.group(2) if have[m.group(1)] else '', s, flags=re.S)
    s = s.replace('__UI__', json.dumps(screens(lang, bible), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
    words = {'TITLE': pack['title'], 'LEDE': pack['description'], 'REVIEW': pack['review'].get('note'), 'NAME': lang['name'],
             'PRON': lang['pronunciation'], 'CREDIT': bible and bible['credit']}
    for key, text in words.items():
        if text:
            s = s.replace('__%s_JA__' % key, html.escape(text['ja'], quote=False)).replace('__%s__' % key, html.escape(text['en'], quote=False))
    fonts = lang.get('fonts', {})
    s = s.replace('__FONT_TEXT__', fonts.get('text', '--body')).replace('__FONT_VERSE__', fonts.get('verse', '--body'))
    helper = ''
    if pack.get('pronounce'):  # a script beside the pack that makes the pronunciation of verse words from their reading
        with open(os.path.join(os.path.dirname(path), pack['pronounce']), encoding='utf8') as f:
            helper = f.read()
    data = {'id': pack['id'], 'language': {k: lang[k] for k in ('code', 'name', 'listener', 'direction', 'speech')},
            'bible': {'version': bible['version']} if bible else None, 'verses': shown, 'lessons': lessons}
    assert s.count('__LESSONS__') == 1 and s.count('__PRONOUNCE__') == 1
    s = s.replace('__PRONOUNCE__', helper).replace('__LESSONS__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
    left = re.findall(r'__[A-Z_]+__', s)
    assert not left, left
    return s
