"""The pinyin of the Chinese unit verses for the Mandarin course of /learn/ (frontends/learn/pinyin-ccb.json).

From the source the course already uses for its hand-cut unit (frontends/learn/chinese-unit1.json, "Pinyin"): pypinyin 0.55.0
(MIT), one syllable for each character, with the course's own convention for the two characters whose tone changes in a
sentence: yi and bu are written as they are said (before a fourth tone yi2 and bu2, before any other tone yi4). The readings
where pypinyin has the wrong one for the sentence are in HAND, each with its reason. John 3:16 and 3:17 are not written here:
the course has them in its unit file. Machine work; no Chinese reader has checked it.

    python3 scripts/learn_pinyin.py       write the file (needs pypinyin==0.55.0; the build and the tests read the file only)
"""
import json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEARN = os.path.join(ROOT, 'frontends', 'learn')
OUT = os.path.join(LEARN, 'pinyin-ccb.json')
HAN = re.compile('[㐀-鿿]')
FOURTH = '̀'  # the grave accent: the fourth tone
# (verse, the words around it, the character in them counted from 0) -> its reading in the sentence
HAND = {('Mat.6.12', '饶恕了得罪', 2): ('le', 'the particle after a done action, not liǎo'),
        ('Mat.6.12', '饶恕了得罪', 3): ('dé', '得罪, to offend, not the particle de'),
        ('Mat.28.19', '父、子、圣灵', 2): ('zǐ', 'the Son, a word of its own, not the light ending zi')}


def tone_changes(han, syl):
    """yi and bu as they are said before the next syllable of the same phrase."""
    out = list(syl)
    for i, c in enumerate(han[:-1]):
        if c not in '一不' or syl[i + 1] is None:
            continue
        nxt = unicodedata.normalize('NFD', syl[i + 1])
        toned = any(m in nxt for m in '̀́̄̌')
        if FOURTH in nxt:
            out[i] = {'一': 'yí', '不': 'bú'}[c]
        elif toned:
            out[i] = {'一': 'yì', '不': 'bù'}[c]
    return out


def syllables(ref, text, read):
    """One syllable for each Chinese character of the verse."""
    han = HAN.findall(text)
    syl = read(text)
    assert len(syl) == len(han), (ref, len(syl), len(han))
    where = [i for i, c in enumerate(text) if HAN.match(c)]
    for (r, words, k), (s, _why) in HAND.items():
        if r == ref:
            at = text.index(words) + k
            syl[where.index(at)] = s
    return tone_changes(han, syl)


def main():
    import pypinyin
    assert pypinyin.__version__ == '0.55.0', pypinyin.__version__
    read = lambda t: pypinyin.lazy_pinyin(t, style=pypinyin.Style.TONE, errors='ignore')
    verses = json.load(open(os.path.join(LEARN, 'pair-verses.json'), encoding='utf8'))['texts']['zh']['verses']
    unit = {v['ref'] for v in json.load(open(os.path.join(LEARN, 'chinese-unit1.json'), encoding='utf8'))['verses']}
    doc = {'about': 'Pinyin of the Chinese unit verses, one syllable for each character, made with pypinyin 0.55.0 (MIT) and the readings set by hand in '
                    'scripts/learn_pinyin.py. A machine draft: no Chinese reader has checked it.',
           'verses': {r: ' '.join(syllables(r, t, read)) for r, t in verses.items() if r not in unit}}
    with open(OUT, 'w', encoding='utf8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('wrote', os.path.relpath(OUT, ROOT), len(doc['verses']), 'verses')


if __name__ == '__main__':
    main()
