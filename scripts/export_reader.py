"""Export the Interlinear Reader: one small JSON file per chapter, English first, from the Berean tables (public domain).

Each file: {"p": [parsings], "h": {verse: section heading}, "v": [[verse, [[english, original, transliteration, parse index, key]], order]]}.
key is the Word Study entry for the word, or null when there is none. Words with no English of their own are left out
of the English-order list. order is the verse in the order of the Greek or Hebrew (the tables' own sort columns): a
number is a place in the English-order list, and [original, transliteration, parse index, key] is a word that has no
English of its own.

Hebrew and Aramaic pronunciation letters are made here from the pointed text, in the SBL academic style, with the
open-source hebrew-transliteration library (scripts/translit); the tables' own letters are kept for Greek.
"""
import json, os, re, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from ows import bsb  # noqa: E402
from ows.build import BOOKS, BSB_NAMES, RAW, strong_key  # noqa: E402
from ows.hebrew import BSB_OT, OT  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'translit'))
import translit  # noqa: E402

OUT = os.path.join(ROOT, 'frontends', 'reader', 'data')
NAME_TO_CODE = dict(zip(BSB_OT + BSB_NAMES, OT + BOOKS))
DISPLAY = {'Psalm': 'Psalms', 'Song of Solomon': 'Song of Solomon'}
NO_ENGLISH = ('', '-', '. . .', 'vvv')
REFTEXT = re.compile(r'<span class=\|reftext\|>.*?</span>')
TAG = re.compile(r'<[^>]*>')


def clean(s):
    return re.sub(r'\s+', ' ', TAG.sub('', REFTEXT.sub('', s))).strip()


def english(p):
    """The word as printed, in three parts: opening mark, word, closing marks. The tables' editorial brackets are dropped,
    as in the verse text (src/ows/passage.py). The last column closes a quotation after a comma or a period, and in a few
    rows it carries words of the verse (Exodus 38:28, "of silver"); [\u2019\u2019] there marks a chapter that ends inside a
    speech, where the BSB prints no mark. A row with no English of its own can still carry a mark of the verse."""
    word = '' if clean(p[18]) in NO_ENGLISH else re.sub(r'\bvvv\b\s*', '', clean(p[18]))
    end = re.sub(r'\[\u2019+\]', '', clean(p[22]))
    if re.match(r'\[?\w', end):
        end = ' ' + end
    word = re.sub(r'\. \. \.\s*(?=\w)|(?<=\w)\s*\. \. \.|^\. \. \.\s*(?=\))', '', word)   # the same marker before a number: ". . . 40,500" (Numbers 26:18)
    before = clean(p[17])
    if re.match(r'\(\s*-$', word):                # a bracket on a word without English: "( -" (John 4:8)
        before, word = before + '(', ''
    plain = [re.sub(r'\s+', ' ', re.sub(r'[\[\]{}]', '', x)) for x in (before, word, clean(p[19]) + clean(p[20]) + end)]
    return plain[0], plain[1].strip(), plain[2]


def with_marks(rows):
    """The rows of one verse in English order, each (place, (opening, word, closing), ...) -> the same rows with the English
    as one string. The marks of a row that has no English word go to the word they stand beside: a closing mark to the
    word before it, an opening mark to the word after it (the period after "above" in Genesis 1:7 stands on such a row)."""
    out, opening, last = [], '', None
    for place, (before, word, after), *rest in rows:
        if word:
            out.append([place, opening + before + word + after, *rest])
            opening, last = '', len(out) - 1
            continue
        out.append([place, '', *rest])
        opening += before
        if last is None:
            opening += after
        elif after:
            out[last][1] += after
    if opening and last is not None:
        out[last][1] += opening
    return out


def numbers(rows, text):
    """The rows of one verse with its numbers as the BSB prints them: the tables leave out the comma of 74,600 in 49 verses."""
    printed = {n.replace(',', ''): n for n in re.findall(r'\d{1,3}(?:,\d{3})+', text)}
    return [[place, re.sub(r'(?<![\d,])\d{4,}(?!,?\d)', lambda m: printed.get(m.group(0), m.group(0)), eng), *rest]
            for place, eng, *rest in rows]


def hebrew_keys():
    """Strong's number -> the most used Hebrew Word Study entry for it."""
    with open(os.path.join(ROOT, 'frontends', 'hlexicon.json'), encoding='utf8') as f:
        lem = json.load(f)['lemmas']
    best = {}
    for k, e in lem.items():
        n = len(e[2].split('.')) if isinstance(e[2], str) else len(e[2])
        base = re.match(r'H\d+', k).group(0)
        if n > best.get(base, ('', -1))[1]:
            best[base] = (k, n)
    return {b: v[0] for b, v in best.items()}


def main():
    with open(os.path.join(ROOT, 'frontends', 'lexicon.json'), encoding='utf8') as f:
        greek = set(json.load(f)['lemmas'])
    heb = hebrew_keys()
    hebrew_letters = translit.load(os.path.join(RAW, 'bsb.tsv'))
    chapters = defaultdict(lambda: {'verses': defaultdict(list), 'heads': {}})
    order, langs = [], {}
    book = None
    ch = vs = 0
    with open(os.path.join(RAW, 'bsb.tsv'), encoding='utf8') as f:
        f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            p += [''] * (23 - len(p))
            if p[12]:
                m = re.match(r'(.+) (\d+):(\d+)$', p[12].strip())
                if m:
                    book, ch, vs = m.group(1), int(m.group(2)), int(m.group(3))
                    if book not in order:
                        order.append(book)
                    if p[13] and clean(p[13]):
                        chapters[(book, ch)]['heads'][vs] = clean(p[13])
            if not book or p[4] not in ('Greek', 'Hebrew', 'Aramaic') or not p[2].strip().isdigit():
                continue
            greek_word = p[4] == 'Greek'
            langs[book] = 'el' if greek_word else 'he'
            num = (p[11] if greek_word else p[10]).strip()
            key = None
            if num.isdigit():
                if greek_word:
                    k = strong_key('G' + num)
                    key = k if k in greek else None
                else:
                    key = heb.get('H%04d' % int(num))
            own = (p[1] if greek_word else p[0]).strip()  # the word's place in the Greek or Hebrew text
            eng = english(p)
            orig = p[5].strip()
            tr = p[7].strip() if greek_word else hebrew_letters.get((orig, translit.plain(p[9])), p[7].strip())
            chapters[(book, ch)]['verses'][vs].append((int(p[2]), eng, orig, tr, p[9].strip(), key, int(own) if own.isdigit() else int(p[2])))
    os.makedirs(OUT, exist_ok=True)
    count, total = 0, 0
    index, printed = [], bsb.verses()
    for book in order:
        code, n = NAME_TO_CODE[book], 0
        for (b, c), data in sorted((k, v) for k, v in chapters.items() if k[0] == book):
            parses, seen, verses = [], {}, []
            for v in sorted(data['verses']):
                rows, place = [], []
                for _, eng, orig, tr, parse, key, own in numbers(with_marks(sorted(data['verses'][v])), printed.get((code, c, v), '')):
                    if not orig and not eng:
                        continue
                    if parse not in seen:
                        seen[parse] = len(parses)
                        parses.append(parse)
                    if eng:
                        place.append((own, len(rows)))
                        rows.append([eng, orig, tr, seen[parse], key])
                    else:
                        place.append((own, [orig, tr, seen[parse], key]))
                verses.append([v, rows, [x for _, x in sorted(place, key=lambda t: t[0])]])
            path = os.path.join(OUT, '%s.%d.json' % (code, c))
            with open(path, 'w', encoding='utf8') as f:
                json.dump({'p': parses, 'h': data['heads'], 'v': verses}, f, ensure_ascii=False, separators=(',', ':'))
            count += 1
            total += os.path.getsize(path)
            n = max(n, c)
        index.append({'c': code, 'n': DISPLAY.get(book, book), 'ch': n, 'lang': langs[book]})
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf8') as f:
        json.dump(index, f, ensure_ascii=False, separators=(',', ':'))
    print('reader: %d books, %d chapters, %.1f MB' % (len(index), count, total / 1e6))


if __name__ == '__main__':
    main()
