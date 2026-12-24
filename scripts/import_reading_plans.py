"""Year-long Bible reading plans for the workspace's Reading plan panel, from LyteWord's public collection.

Source: https://github.com/lyteword/reading-plans (CC0 1.0; M'Cheyne's plan of 1842 is in the public domain). The readings and
their days are taken as they are, but for FIXES below; the form changes: one line a day, "Gen.1-3 Luk.1:1-38", with the workspace's book codes.
The collection's fourth plan (one-year.md, six days a week) gives ranges across chapters and is not taken.

  git clone https://github.com/lyteword/reading-plans FOLDER
  python3 scripts/import_reading_plans.py FOLDER        writes frontends/workspace/plans.json
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'frontends' / 'workspace' / 'plans.json'
PLANS = ['canonical', 'chronological', 'm-cheyne']
CODES = dict(zip(
    ('Genesis,Exodus,Leviticus,Numbers,Deuteronomy,Joshua,Judges,Ruth,1 Samuel,2 Samuel,1 Kings,2 Kings,1 Chronicles,2 Chronicles,'
     'Ezra,Nehemiah,Esther,Job,Psalms,Proverbs,Ecclesiastes,Song of Solomon,Isaiah,Jeremiah,Lamentations,Ezekiel,Daniel,Hosea,Joel,'
     'Amos,Obadiah,Jonah,Micah,Nahum,Habakkuk,Zephaniah,Haggai,Zechariah,Malachi,Matthew,Mark,Luke,John,Acts,Romans,1 Corinthians,'
     '2 Corinthians,Galatians,Ephesians,Philippians,Colossians,1 Thessalonians,2 Thessalonians,1 Timothy,2 Timothy,Titus,Philemon,'
     'Hebrews,James,1 Peter,2 Peter,1 John,2 John,3 John,Jude,Revelation').split(','),
    ('Gen Exo Lev Num Deu Jos Jdg Rut 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Neh Est Job Psa Pro Ecc Sng Isa Jer Lam Ezk Dan Hos Jol Amo Oba '
     'Jon Mic Nam Hab Zep Hag Zec Mal Mat Mrk Luk Jhn Act Rom 1Co 2Co Gal Eph Php Col 1Th 2Th 1Ti 2Ti Tit Phm Heb Jas 1Pe 2Pe 1Jn '
     '2Jn 3Jn Jud Rev').split()))
CODES.update({'Psalm': 'Psa', 'Song': 'Sng', 'Phillipians': 'Php'})  # the source's short names, and its one misspelling
# The one change to the readings: the plan in the order of events leaves out 2 Kings 25:22-30. It is read on the day that already has the
# chapter before it and Jeremiah 52, which tells of the same time (tests/test_guide_studies.py checks that nothing else is missing).
FIXES = {'chronological': {'Jer.39 2Ki.25:3-21 2Ch.36:17-21 Jer.52': 'Jer.39 2Ki.25:3-30 2Ch.36:17-21 Jer.52'}}
DAY = re.compile(r'^\|\s*\d+\s*\|')
LINK = re.compile(r'\[([^\]]+)\]\(')
REF = re.compile(r'^(.+?) (\d+)(?::(\d+)(?:-(\d+))?)?$')


def day(line):
    """One table row as [(book, chapter, from verse, to verse)]; an entry it cannot read stops the import."""
    out = []
    for text in LINK.findall(line):
        m = REF.match(text)
        if not m or m.group(1) not in CODES:
            raise ValueError('not a reading: %r' % text)
        out.append((CODES[m.group(1)], int(m.group(2)), int(m.group(3) or 0), int(m.group(4) or m.group(3) or 0)))
    return out


def pack(readings):
    """[(Gen,1,0,0),(Gen,2,0,0),(Luk,1,1,38)] as "Gen.1-2 Luk.1:1-38"."""
    out, i = [], 0
    while i < len(readings):
        b, c, v, w = readings[i]
        j = i
        if v:
            out.append('%s.%d:%d-%d' % (b, c, v, w) if w > v else '%s.%d:%d' % (b, c, v))
        else:
            while j + 1 < len(readings) and readings[j + 1] == (b, c + j + 1 - i, 0, 0):
                j += 1
            out.append('%s.%d%s' % (b, c, '-%d' % (c + j - i) if j > i else ''))
        i = j + 1
    return ' '.join(out)


def read(path):
    days = [pack(day(line)) for line in path.read_text(encoding='utf8').splitlines() if DAY.match(line)]
    for old, new in FIXES.get(path.stem, {}).items():
        days[days.index(old)] = new  # stops here when the source has changed: look again
    return days


if __name__ == '__main__':
    src = Path(sys.argv[1])
    rev = subprocess.run(['git', '-C', str(src), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
    data = {'source': 'https://github.com/lyteword/reading-plans', 'revision': rev, 'licence': 'CC0-1.0', 'changes': '2 Kings 25:22-30 added to day 225 of chronological',
            'plans': {name: read(src / (name + '.md')) for name in PLANS}}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=0) + '\n', encoding='utf8')
    print(OUT, {k: len(v) for k, v in data['plans'].items()}, OUT.stat().st_size, 'bytes')
