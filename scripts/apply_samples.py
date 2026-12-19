"""The sample tasks of the volunteer application page (frontends/home/join-apply.html, part 6), read from real data.

    python3 scripts/apply_samples.py [workspace data folder]     write frontends/apply-samples.json
    python3 scripts/apply_samples.py --check [folder]            exit 1 when the committed file differs from the data

Nothing in the file is typed by hand: every word comes from the Study Workspace's built data (frontends/workspace/data,
made by scripts/build_workspace.py and not in git, so the small file this writes is committed).

  - Five word links for the Japanese reviewer: rows of the draft alignment the Workspace serves (align/<book>/<chapter>.json,
    Kougo-yaku 1954 to the Greek), each named below by its verse and the number of its Greek word. The Japanese word is
    the span of the Kougo-yaku verse the row points at; the Greek word, its gloss and its Strong's number are the
    SBLGNT and STEPBible TAGNT row of that number (both CC BY 4.0). No furigana is taken: the Japan Bible Society asked
    that readings shown with this text match its printed ruby (scripts/learn_pack.py, SHOW_KOUGO).
  - One verse for the Greek reviewer: the Freedom Bible (eBible.org jpnm, public domain, a draft translation) beside
    the SBLGNT.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'frontends', 'workspace', 'data')
OUT = os.path.join(ROOT, 'frontends', 'apply-samples.json')
# (book, chapter, verse, number of the Greek word in the verse): which rows of the draft are shown. Short, well known verses.
LINKS = (('Jhn', 1, 1, 2), ('Jhn', 1, 1, 5), ('Jhn', 1, 1, 10), ('Jhn', 3, 16, 13), ('Jhn', 3, 16, 3))
VERSE = ('Jhn', 3, 16)
BOOK_EN = {'Jhn': 'John'}
EDGE = re.compile(r'^[\s.,;·]+|[\s.,;·]+$')  # the punctuation a Greek word carries in the running text


def load(data, *parts):
    with open(os.path.join(data, *parts), encoding='utf8') as f:
        return json.load(f)


def kougo(data, book, chapter, verse):
    """The Kougo-yaku verse as plain text: its segments joined, readings left out."""
    return ''.join(seg[0] for seg in load(data, 't', 'kougo', book, '%d.json' % chapter)['v'][str(verse)])


def greek(data, book, chapter, verse):
    return next(v['w'] for v in load(data, 't', 'grc', book, '%d.json' % chapter)['verses'] if v['v'] == verse)


def build(data=DATA):
    manifest = load(data, 'manifest.json')
    licence = {s['id']: s['license'] for s in manifest['sources']}
    links = []
    for book, chapter, verse, g in LINKS:
        rows = load(data, 'align', book, '%d.json' % chapter)['verses'][str(verse)]
        row = next(r for r in rows if r['g'] == [g])  # one Greek word to one Japanese span
        (a, b), = row['sp']
        text = kougo(data, book, chapter, verse)
        word = next(w for w in greek(data, book, chapter, verse) if w['i'] == g)
        assert word['s'] == row['s'][0], (book, chapter, verse, g)
        links.append({'ref': '%s %d:%d' % (BOOK_EN[book], chapter, verse), 'book': book, 'chapter': chapter, 'verse': verse,
                      'before': text[:a], 'ja': text[a:b], 'after': text[b:],
                      'g': g, 'greek': EDGE.sub('', word['t']), 'gloss': EDGE.sub('', word['g']), 'strong': word['s']})
    book, chapter, verse = VERSE
    return {
        '_readme': 'Made by scripts/apply_samples.py from the Study Workspace data; do not edit by hand. links: five rows of '
                   'the draft Kougo-yaku to Greek alignment (the Japanese word is between "before" and "after" in its verse). '
                   'verse: one verse of the Freedom Bible beside the SBLGNT. tests/test_join_apply.py checks this file against '
                   'the data when the data is built.',
        'sources': {'kougo': licence['kougo'], 'jpnm': licence['jpnm'], 'sblgnt': licence['sblgnt'], 'tagnt': licence['tagnt']},
        'links': links,
        'verse': {'ref': '%s %d:%d' % (BOOK_EN[book], chapter, verse), 'book': book, 'chapter': chapter, 'verse': verse,
                  'ja': load(data, 't', 'jpnm', book, '%d.json' % chapter)['v'][str(verse)],
                  'greek': ' '.join(w['t'] for w in greek(data, book, chapter, verse))},
    }


def main():
    args = [a for a in sys.argv[1:] if a != '--check']
    made = build(args[0] if args else DATA)
    if '--check' in sys.argv:
        with open(OUT, encoding='utf8') as f:
            same = json.load(f) == made
        print('frontends/apply-samples.json %s the data' % ('matches' if same else 'DIFFERS from'))
        sys.exit(0 if same else 1)
    with open(OUT, 'w', encoding='utf8') as f:
        json.dump(made, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('wrote', os.path.relpath(OUT, ROOT))


if __name__ == '__main__':
    main()
