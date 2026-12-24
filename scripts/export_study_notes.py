"""Verse notes for the workspace's Commentary panel, whole Bible: the English Aquifer Open Study Notes (CC BY-SA 4.0).

Source: https://github.com/BibleAquifer/AquiferOpenStudyNotes, made by Mission Mutual from the Tyndale Open Study Notes. English only:
the source marks its English notes as professionally reviewed and its other languages as not reviewed (read 2026-12-24).
Fetched by  python3 scripts/fetch_commentary.py study-notes  into data/raw/commentary/study-notes/ (not committed).

Writes frontends/workspace/data/c/study-notes/<Book>/<chapter>.json, a folder of its own because the notes are share-alike, with their
notice beside them, and names them in the workspace's manifest. Run by `make pages`, after scripts/build_workspace.py; with no source
files here it does nothing. The public site leaves the notes out unless a build names them:  --with study-notes  (site_parts.py).
"""
import html
import json
import os
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = Path(os.environ.get('OWS_DATA') or ROOT / 'data') / 'raw' / 'commentary' / 'study-notes'
DATA = ROOT / 'frontends' / 'workspace' / 'data'
ID = 'study-notes'
INFO = {'short': 'Study notes', 'en': 'Aquifer Open Study Notes (English)', 'ja': 'Aquifer Open Study Notes（注釈、英語）', 'source': ID}
SOURCE = {
    'id': ID, 'name': 'Aquifer Open Study Notes, English (2026), adapted from the Tyndale Open Study Notes (2023)',
    'used': 'Commentary panel, whole Bible',
    'license': 'CC BY-SA 4.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
    'url': 'https://github.com/BibleAquifer/AquiferOpenStudyNotes',
    'credit': 'Aquifer Open Study Notes, © 2026 Mission Mutual, an adaptation of Tyndale Open Study Notes, © 2023 Tyndale House Publishers. Both CC BY-SA 4.0.',
    'changes': 'Each note stands under the chapter it starts in. Verse references are links. Pointers to theme notes and profiles, which are not here, '
               'are taken out. One note the source has not reviewed is left out.'}


class Note(HTMLParser):
    """One note as safe, simple HTML: paragraphs, lists, italics and bold as they are, a verse reference as a button the page can follow;
    every other tag is dropped and its words are kept."""
    KEEP = {'p', 'ul', 'ol', 'li', 'em', 'strong'}

    def __init__(self, books):
        super().__init__(convert_charrefs=True)
        self.books, self.out, self.open = books, [], []

    def handle_starttag(self, tag, attrs):
        if tag in self.KEEP:
            self.out.append('<%s>' % tag)
        elif tag == 'br':
            self.out.append(' ')
        elif tag == 'data':
            at = dict(attrs)
            to = at.get('data-start-ref') or ''
            code = self.books.get(to[:2]) if at.get('class') == 'bible-ref' and re.fullmatch(r'\d{8}', to) else None
            self.open.append(bool(code))
            if code:
                self.out.append('<button class="lx-ref" data-ref="%s.%d.%d">' % (code, int(to[2:5]), int(to[5:])))

    def handle_endtag(self, tag):
        if tag in self.KEEP:
            self.out.append('</%s>' % tag)
        elif tag == 'data' and self.open.pop():
            self.out.append('</button>')

    def handle_data(self, data):
        self.out.append(html.escape(data))


# "(see “Blessing” Theme Note)": a pointer to an article that is not here
GONE = re.compile(r'\s*\(see (?:the )?“<data class="resource-ref"[^>]*data-resource-code="AquiferOpenStudyNotes(?:Themes|Profiles)"[^>]*>[^<]*</data>”'
                  r' (?:Theme Note|Profile)\)')


# a verse button with the bracket before it and the mark after it: one piece, so that a line does not end in a lone "("
LINKS = re.compile(r'\(?(?:<button class="lx-ref"[^>]*>[^<]*</button>)+[),.;:]*')


def clean(content, books):
    p = Note(books)
    p.feed(GONE.sub('', content))
    p.close()
    s = re.sub(r'\s+', ' ', ''.join(p.out))
    s = re.sub(r'<(p|li|em|strong)>\s*</\1>', '', s)
    s = LINKS.sub(lambda m: '<span class="nb">%s</span>' % m.group(0), s)
    return re.sub(r'\s+(</(?:p|li)>)', r'\1', s).strip()


def notes(raw, books):
    """{(book, chapter): [[first verse, html, '3:14-15', last verse in this chapter], ...]}; books: {'43': 'Jhn', ...}, the source's numbers."""
    out = {}
    for path in sorted(raw.glob('*.content.json')):
        for n in json.loads(path.read_text(encoding='utf8')):
            if n['review_level'] != 'Professional' or n['language'] != 'eng':
                continue
            a, _, b = n['index_reference'].partition('-')
            b = b or a
            ch, v, ch2, v2 = int(a[2:5]), int(a[5:]), int(b[2:5]), int(b[5:])
            label = '%d:%d' % (ch, v) + ('-%d:%d' % (ch2, v2) if ch2 != ch else '-%d' % v2 if v2 != v else '')
            body = clean(n['content'], books)
            if body:
                out.setdefault((books[a[:2]], ch), []).append([v, body, label, v2 if ch2 == ch else 999])
    for got in out.values():
        got.sort(key=lambda x: (x[0], -x[3]))  # the note on a whole passage stands before the notes on its verses
    return out


def main():
    man = DATA / 'manifest.json'
    if not man.exists() or not list(RAW.glob('*.content.json')):
        print('study notes: no source files or no workspace data here; nothing written')
        return
    m = json.loads(man.read_text(encoding='utf8'))
    books = {'%02d' % (i + 1): b for i, b in enumerate(m['order'])}
    assert len(books) == 66 and books['40'] == 'Mat', 'the source numbers the 66 books in order, Matthew is 40'
    got = notes(RAW, books)
    out = DATA / 'c' / ID
    shutil.rmtree(out, ignore_errors=True)
    for b in m['order']:
        (out / b).mkdir(parents=True)
        for ch in range(1, m['books'][b]['chapters'] + 1):
            (out / b / ('%d.json' % ch)).write_text(json.dumps({'intro': [], 'v': [], 'notes': got.get((b, ch), [])}, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    (out / 'LICENCE.txt').write_text('%s\n%s\nThe files in this folder are shared under the same licence, %s\nSource: %s\nChanges: %s\n' % (
        SOURCE['name'], SOURCE['credit'], SOURCE['license_url'], SOURCE['url'], SOURCE['changes']), encoding='utf8')
    m['commentaries'] = {ID: INFO, **{k: v for k, v in m['commentaries'].items() if k != ID}}
    m['sources'] = [s for s in m['sources'] if s['id'] != ID] + [SOURCE]
    man.write_text(json.dumps(m, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    print('study notes: %d notes on %d chapters' % (sum(map(len, got.values())), len(got)))


if __name__ == '__main__':
    main()
