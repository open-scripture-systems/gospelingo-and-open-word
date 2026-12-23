"""Read the Greek words of STEPBible TAGNT (CC BY 4.0, Tyndale House Cambridge, https://github.com/STEPBible/STEPBible-Data) for the checks.

Only what the checks need: no transliteration, and a word that an edition reads differently (TAGNT's variant columns) is not read.
Standard library only.
"""
import re, unicodedata

LINE = re.compile(r'^([1-3]?[A-Za-z]+)\.(\d+)\.(\d+)#\d+=\S+\t')


def read_tagnt(paths, edition='NA28'):
    """{'Jhn.3.16': [word, ...]} from TAGNT's text files, in file order. edition: NA28, NA27, Tyn, SBL, WH, Treg, TR or Byz."""
    verses = {}
    for path in paths:
        with open(path, encoding='utf-8-sig') as f:
            for line in f:
                m = LINE.match(line)
                if not m:
                    continue
                p = unicodedata.normalize('NFC', line.rstrip('\n')).split('\t')
                if edition not in {re.split('[»«]', e.strip())[0] for e in p[5].split('+')}:
                    continue
                strongs, _, morph = p[3].partition('=')
                number = re.match(r'G(\d+)', strongs)
                lemma, _, sense = p[4].partition('=')
                verses.setdefault('%s.%s.%s' % m.groups(), []).append({
                    'strong': 'G%04d' % int(number.group(1)) if number else '', 'greek': re.sub(r'\s*\(.*', '', p[1]).strip(),
                    'morph': re.sub(r'\s*G\d+\w*=', ' ', morph).strip(), 'lemma': lemma.strip(), 'sense': sense.strip(),
                    'gloss_in_context': p[2].strip()})
    return verses
