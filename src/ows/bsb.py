"""The one text of the Berean Standard Bible on this site: the publisher's plain text file, one verse a line.

data/sources/bsb/edition.json names the edition, with its address, date, licence and checksum. Every page takes the words
of a verse from here. The publisher's translation tables (data/raw/bsb.tsv) say which Greek or Hebrew word an English word
stands for, and nothing else: they print 74600 where the Bible has 74,600, and carry marks of their own.

    PYTHONPATH=src python3 -m ows.bsb    write data/raw/bsb/BSB.json, the shape scripts/build_workspace.py reads (OWS_BSB)
"""
import functools, hashlib, json, os, re

from .build import BOOKS, RAW
from .hebrew import OT

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EDITION = os.path.join(ROOT, 'data', 'sources', 'bsb', 'edition.json')
TEXT = os.path.join(RAW, 'bsb', 'bsb.txt')
JSON = os.path.join(RAW, 'bsb', 'BSB.json')


def edition():
    with open(EDITION, encoding='utf8') as f:
        return json.load(f)


@functools.lru_cache(maxsize=1)
def lines():
    """[(number of the book from 0, chapter, verse, text)], all 31,102 verses; 16 that the BSB leaves out have no text."""
    with open(TEXT, 'rb') as f:
        raw = f.read()
    if hashlib.sha256(raw).hexdigest() != edition()['sha256']:
        raise SystemExit('%s is not the edition of data/sources/bsb/edition.json. A new edition is a decision: change the '
                         'address, date and checksum there, then rebuild every page (README).' % TEXT)
    out, names = [], []
    for line in raw.decode('utf-8-sig').splitlines():
        m = re.match(r'(.+) (\d+):(\d+)\t(.*)$', line)
        if m:
            if m.group(1) not in names:
                names.append(m.group(1))
            out.append((len(names) - 1, int(m.group(2)), int(m.group(3)), m.group(4).strip()))
    assert len(names) == 66 and len(out) == edition()['verses'], (len(names), len(out))
    return out


def verses(codes=None):
    """{(book, chapter, verse): text}, without the verses the BSB leaves out. codes: the 66 names of the books to use."""
    codes = codes or OT + BOOKS
    return {(codes[b], c, v): t for b, c, v, t in lines() if t}


def main():
    books = []
    for b, c, v, t in lines():
        if b == len(books):
            books.append({'name': (OT + BOOKS)[b], 'chapters': []})
        chapters = books[b]['chapters']
        if not chapters or chapters[-1]['chapter'] != c:
            chapters.append({'chapter': c, 'verses': []})
        chapters[-1]['verses'].append({'verse': v, 'text': t})
    from .passage import BSB_NAMES
    for book, name in zip(books, BSB_NAMES):   # the names build_workspace.py checks for: I Samuel, Revelation
        book['name'] = re.sub(r'^([123]) ', lambda m: 'I' * int(m.group(1)) + ' ', name)
    with open(JSON, 'w', encoding='utf8') as f:
        json.dump({'translation': 'BSB: Berean Standard Bible', 'books': books}, f, ensure_ascii=False)
    print('BSB.json: %d verses' % len(lines()))


if __name__ == '__main__':
    main()
