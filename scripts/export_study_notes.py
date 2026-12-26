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
    'changes': 'Each note stands under the chapter it starts in. Verse references are links. Pointers to theme notes, profiles and book introductions, which are not here, '
               'are taken out. One note the source has not reviewed is left out, and so are the notes that take one side where churches teach differently (LEFT_OUT).'}
# Notes left out because they give one tradition's answer to a question on which churches differ, as if it were the only one: the
# source's id and the passage. The rest of a chapter keeps its notes. A first choice, made on 2026-12-25 from two readings of the
# notes at 82 such places; whoever answers for the teaching decides. A note comes back by taking its line out.
LEFT_OUT = {
    # baptism and the Lord's Supper
    '19121': 'John 3:5', '13764': '1 Corinthians 12:13', '20817': 'Luke 22:19-20',
    # can salvation be lost
    '18958': 'John 15:6', '13290': 'Hebrews 6:6', '14778': '2 Peter 1:10', '15325': '1 John 2:19', '15363': '1 John 5:16',
    # what fire tests on the last day
    '13891': '1 Corinthians 3:12-15',
    # the gifts of the Spirit, healing
    '13761': '1 Corinthians 12:10', '13782': '1 Corinthians 13:12', '17453': 'James 5:15',
    # women in church offices
    '25654': 'Romans 16:7', '17315': '1 Timothy 2:12', '25945': 'Titus 1:5-9',
    # the end times
    '25501': 'Revelation 7:4-8', '25384': 'Revelation 20:3',
    # Peter
    '21805': 'Matthew 16:18', '21806': 'Matthew 16:19'}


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


# Pointers to articles that are not here (theme notes, profiles, book introductions), in the cleaned text: "(see “Blessing” Theme Note)",
# "See the “Lot” Profile.", "; see Mark Book Introduction, “Setting”". What only points there goes; the rest of the note stays as it is.
NAMED = r'(?:&quot;|[“"])[^“”"<>]{2,60}?(?:&quot;|[”"]),?(?:&quot;|[”"])?'
AWAY = (r'(?:(?:the )?' + NAMED + r' *(?:Theme Note|Profile)|the Theme Note titled ' + NAMED + r'|Theme Note for ' + NAMED + r'|the profile on ' + NAMED +
        r'|' + NAMED + r' in the Book Introduction|(?:[1-3] )?(?:Song of Songs|[A-Z][a-z]+) Book Introduction(?:, (?:' + NAMED + r'|[A-Z][^.;()<>]{3,60}))?)')
AWAY += r'(?:(?:; | and |, )' + AWAY + ')*'
GONE = [(re.compile(x), y) for x, y in (
    (r'\s*\((?:for [^.;()<>]{3,60}, )?(?:[Ss]ee )?(?:also )?' + AWAY + r'\.?\)', ''),                                      # the whole bracket
    (r'\((?:see )?(?:also )?' + AWAY + r'; (?:(?:see also|also see|see) )?(compare )?', lambda m: '(' + (m.group(1) or 'see ')),  # first in a bracket
    (r'[;,] (?:(?:see also|also see|see) )?(?:the )?' + AWAY + r'\.?(?=[;,).<])', ''),              # after something else
    (r'\b[Ss]ee (?:also )?' + AWAY + r'[;,] (?:also )?see ', 'See '),
    (r' ?(?:(?:For more|To learn more)[^.<>]{0,90}[,.] )?\b[Ss]ee (?:also )?' + AWAY + r'\.?(?=[\s<]|$)', ''))]       # a sentence of its own
BARE = re.compile(r'<(p|li)>(?:[^<>]|</?(?:em|strong)>){0,140}:\s*(?:</(?:em|strong)>)?\s*</\1>')  # only the words of the verse are left


# a verse button with the bracket before it and the mark after it: one piece, so that a line does not end in a lone "("
LINKS = re.compile(r'\(?(?:<button class="lx-ref"[^>]*>[^<]*</button>)+[),.;:]*')


def clean(content, books):
    p = Note(books)
    p.feed(content)
    p.close()
    s = re.sub(r'\s+', ' ', ''.join(p.out))
    if re.search('Theme Note|Profile|profile on|Book Introduction', s):
        for find, put in GONE:
            s = find.sub(put, s)
        s = BARE.sub('', s)
    for _ in range(3):  # a list can be empty once its only point is
        s = re.sub(r'<(p|li|em|strong|ul|ol)>\s*</\1>', '', s)
    s = LINKS.sub(lambda m: '<span class="nb">%s</span>' % m.group(0), s)
    return re.sub(r'\s+(</(?:p|li)>)', r'\1', s).strip()


def notes(raw, books):
    """{(book, chapter): [[first verse, html, '3:14-15', last verse in this chapter], ...]}; books: {'43': 'Jhn', ...}, the source's numbers."""
    out = {}
    for path in sorted(raw.glob('*.content.json')):
        for n in json.loads(path.read_text(encoding='utf8')):
            if n['review_level'] != 'Professional' or n['language'] != 'eng' or n.get('content_id') in LEFT_OUT:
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
