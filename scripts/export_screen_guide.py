"""The Screen Guide (screen-guide/): scene-by-scene data for screen adaptations of the Bible.

Two steps:

  python3 scripts/export_screen_guide.py --sync <hub>/docs/research/oss-bb [<texts dir>]
      Copies the scene files from the private hub (written by the BB-Screen sessions) into bench/screen/data/,
      one file per work and season, with Jesus's words set in BSB and Freedom Bible text (needs data/bench-texts/
      bsb.jsonl and jpnm.jsonl, from bench/text/engine/importers.py). Run it again after the hub data changes.

  python3 scripts/export_screen_guide.py <out dir>
      Writes what the page fetches: index.json (works, seasons, episodes, counts, credits) and one file per work
      and season with only the fields the page shows. build_site.py calls build() for site/screen-guide/data/.

Scene descriptions are OSS's own words. Nothing here is a transcript; Jesus's lines are Gospel references or a short
summary of a line the show added, credited to the review that reports it. A change made to a scene here, in
bench/screen/data/, has to be made in the hub copy too, or the next --sync puts the old words back.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'bench', 'screen', 'data')
LABELS = ('scripture', 'transposed', 'historical', 'plausible', 'invented', 'conflicts')
# hub file -> repo file (work id, season)
HUB_FILES = [('chosen/scenes.json', 'the-chosen-s1.json')] + \
    [('chosen/scenes-s%d.json' % n, 'the-chosen-s%d.json' % n) for n in range(2, 7)] + \
    [('testament/scenes.json', 'testament-s1.json')]
# How many seasons each work is planned to have (the sentences about each work are in the page, frontends/home/screen-guide.html)
WORKS = {'the-chosen': {'planned_seasons': 6}, 'testament': {'planned_seasons': 1}}


TEXTS = os.path.join(ROOT, 'data', 'bench-texts')  # jpnm.jsonl (bench/text/engine/importers.py); the BSB is read from its tables, see bsb_verses
MAX_VERSES = 3  # a longer passage shows its first verses and "..."


JPNM_USFM = os.path.join(ROOT, 'data', 'raw', 'jpnm', 'usfm')  # the Freedom Bible (public domain), from eBible
BSB_TABLES = os.path.join(ROOT, 'data', 'raw', 'bsb.tsv')  # the Berean interlinear tables (public domain), one row a word


def bsb_verses(path=BSB_TABLES):
    """{ref: text} of the Berean Standard Bible from its interlinear tables, with every mark of the text. A row gives
    the opening mark, the English, its punctuation, the closing mark, a footnote, and the end text; the end text holds
    the closing quotation mark whenever it follows a comma or a period (Matthew 9:9, "Follow Me,"). The database table
    bsb (src/ows/passage.py) leaves the end text out, so sayings taken from it lost about two thousand closing marks:
    that is why the sayings are read from the tables here (2026-12-14)."""
    sys.path.insert(0, ROOT)
    sys.path.insert(0, os.path.join(ROOT, 'src'))
    from bench.text.engine import refs
    from ows.passage import BSB_NAMES  # the book names the tables use, in Bible order
    code = dict(zip(BSB_NAMES, refs.BOOKS))
    code['Psalms'] = 'Psa'
    verses, ref = {}, None
    with open(path, encoding='utf8') as f:
        f.readline()
        for line in f:
            p = line.rstrip('\n').split('\t')
            p += [''] * (23 - len(p))
            if p[12].strip():
                m = re.match(r'(.+) (\d+):(\d+)$', p[12].strip())
                b = code.get(m.group(1)) if m else None
                ref = refs.fmt(b, int(m.group(2)), int(m.group(3))) if b else None
            if not ref or not p[2].strip().isdigit():
                continue
            eng = p[18].strip()
            if eng in ('-', 'vvv', '. . .'):
                eng = ''
            # [\u2019\u2019] in the end text marks a chapter that ends inside a speech: the BSB prints no mark there
            end = re.sub(r'\[\u2019+\]', '', p[22])
            piece = (p[17].strip() + eng + p[19].strip() + p[20].strip() + end.strip()).strip()
            if piece:
                verses.setdefault(ref, []).append((int(p[2]), piece))
    out = {}
    for ref, parts in verses.items():
        t = ' '.join(x for _, x in sorted(parts))
        t = re.sub(r'<span class=\|reftext\|>.*?</span>|<[^>]*>', '', t)  # the tables carry display markup
        t = re.sub(r'[\[\]{}]', '', t)  # brackets mark words the translation supplies; the words stay
        t = re.sub(r'\s+([,.;:!?\u2019\u201d)])', r'\1', t)
        t = re.sub(r'([\u2018\u201c(])\s+', r'\1', t)
        out[ref] = re.sub(r'\s+', ' ', t).strip()
    return out


def no_dash(text):
    """Punctuation only: this site uses no long dash, so a dash in the text becomes a comma (the words are unchanged)."""
    return re.sub(r'\s*\u2014\s*', ', ', text).strip()


def verse_texts(texts, only=None):
    """{'bsb': {ref: text}, 'jpnm': {ref: text}}: the Berean Standard Bible from its tables (bsb_verses) and the Freedom
    Bible from the benchmark's JSONL copy (bench/text/engine/importers.py). Both are public domain."""
    out = {'bsb': {r: no_dash(t) for r, t in bsb_verses().items()}}
    if only == 'bsb':
        return out
    if os.path.isdir(JPNM_USFM):
        # Read from the source files themselves: the JSONL copy of 2026-11-25 came from an older edition (8,326 verses
        # differ), so Mark 2:22 showed "the wine" for "the new wine"; Kentaro chose today's main text (2026-12-14)
        sys.path.insert(0, ROOT)
        from bench.text.engine import importers
        rows = [dict(r, text=re.sub(r'\s+', '', r['text'])) for r in importers.usfm_folder(JPNM_USFM, '*.usfm')]
    else:
        with open(os.path.join(texts, 'jpnm.jsonl'), encoding='utf8') as f:
            rows = list(map(json.loads, f))
    out['jpnm'] = {r['ref']: no_dash(r['text']) for r in rows}
    return out


def passage(ref, verses):
    """The text of a reference such as Jhn.14.16 or Jhn.14.16-17 (Mrk.11.27-12.12 across chapters), or None."""
    m = re.match(r'^(\w+)\.(\d+)\.(\d+)(?:-(?:(\d+)\.)?(\d+))?$', ref or '')
    if not m:
        return None
    b, c1, v1 = m.group(1), int(m.group(2)), int(m.group(3))
    c2, v2 = (int(m.group(4) or c1), int(m.group(5))) if m.group(5) else (c1, v1)
    refs, c, v = [], c1, v1
    while (c, v) <= (c2, v2) and len(refs) <= MAX_VERSES:
        r = '%s.%d.%d' % (b, c, v)
        if r in verses:
            refs.append(r); v += 1
        elif c < c2:
            c, v = c + 1, 1
        else:
            break
    if not refs:
        return None
    text = ' '.join(verses[r] for r in refs[:MAX_VERSES])
    return text + (' ...' if len(refs) > MAX_VERSES or (c, v) < (c2, v2) else '')


def set_sayings(raw, V):
    """Set every saying with a Gospel reference to the BSB and Freedom Bible text of that reference; returns how many changed."""
    n = 0
    for e in raw.get('episodes', []) + [{'scenes': raw.get('unplaced_scenes') or []}]:
        for sc in e['scenes']:
            for j in sc.get('jesus_words') or []:
                if not j.get('ref'):
                    continue
                en, ja = passage(j['ref'], V['bsb']), passage(j['ref'], V['jpnm'])
                if not en or not ja:
                    raise SystemExit('no BSB or jpnm text for %s in %s' % (j['ref'], sc['id']))
                n += (j.get('saying'), j.get('saying_ja')) != (en, ja)
                j['saying'], j['saying_ja'], j['text'] = en, ja, 'bsb/jpnm'
    return n


def resay(texts=TEXTS):
    """Refresh the sayings in bench/screen/data/ from the texts, leaving every other field as it is (no hub copy)."""
    V = verse_texts(texts)
    for _, name in HUB_FILES:
        path = os.path.join(DATA, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf8') as f:
            raw = json.load(f)
        n = set_sayings(raw, V)
        with open(path, 'w', encoding='utf8') as f:
            f.write(json.dumps(raw, ensure_ascii=False, indent=1) + '\n')
        print(name, n, 'sayings changed')


def sync(hub, texts=TEXTS):
    """Copy the hub files, leaving out the hub's own working notes (which machine built it, its private file paths).

    Jesus's words with a Gospel reference are given in public domain text, so no copyrighted translation is copied:
    the Berean Standard Bible in English and the Freedom Bible (jpnm) in Japanese, looked up by reference. A line the
    show added (no reference) keeps the short summary the data gives, credited to the review that reports it."""
    os.makedirs(DATA, exist_ok=True)
    V = verse_texts(texts)
    for src, dst in HUB_FILES:
        with open(os.path.join(hub, src), encoding='utf8') as f:
            raw = json.load(f)
        raw.pop('built_by', None)
        raw.pop('status', None)
        # The hub's notes say no episode was watched for any of this data (scenes come from reviews and summaries).
        # The page says so for every season; a later file that was checked on screen sets this to true in the hub.
        raw.setdefault('watched_by_project', False)
        raw['work'].pop('study', None)
        set_sayings(raw, V)
        text = json.dumps(raw, ensure_ascii=False, indent=1).replace(' on K5 M1 Air', '').replace(' on K5', '')
        # Angel's episode pages carry a long id in the address; the series page lists the same episodes and synopses
        text = re.sub(r'https://www\.angel\.com/watch/testament-series/episode/[0-9a-f-]+/[^"]*', 'https://www.angel.com/watch/testament-series', text)
        with open(os.path.join(DATA, dst), 'w', encoding='utf8') as f:
            f.write(text + '\n')
        print('copied', src, '->', os.path.relpath(os.path.join(DATA, dst), ROOT))


def load():
    """[(work id, season, raw file dict)] for every file in bench/screen/data/."""
    out = []
    for _, name in HUB_FILES:
        if not os.path.exists(os.path.join(DATA, name)):  # a season not copied yet is left out, not a failed build
            print('screen guide: no', name, '(left out)')
            continue
        with open(os.path.join(DATA, name), encoding='utf8') as f:
            raw = json.load(f)
        work, season = name[:-5].rsplit('-s', 1)
        out.append((work, int(season), raw))
    return out


I18N = os.path.join(ROOT, 'bench', 'screen', 'i18n')  # {code}.json: "<work>-s<season>/<scene id>" -> {description, note}
I18N_CODES = ('es', 'zh', 'fr')  # Japanese is in the hub data itself (description_ja, note_ja)


def scene_translations():
    """{key: {field_code: text}} from bench/screen/i18n/: kept apart from the hub copy, so a --sync does not drop them."""
    out = {}
    for code in I18N_CODES:
        path = os.path.join(I18N, code + '.json')
        if os.path.exists(path):
            with open(path, encoding='utf8') as f:
                for key, item in json.load(f).items():
                    for k, v in item.items():
                        if v:
                            out.setdefault(key, {})['%s_%s' % (k, code)] = v
    return out


def slim_scene(s, extra=None):
    keep = {k: s[k] for k in ('id', 'order', 'label', 'description', 'description_ja', 'note', 'note_ja', 'confidence',
                              'closeness', 'transposition', 'timestamp') if s.get(k) not in (None, '', [])}
    for k, v in (extra or {}).items():
        if k.rsplit('_', 1)[0] in keep:  # a translation of a field the scene shows
            keep[k] = v
    if s.get('title'):
        keep['title'] = s['title']
    if s.get('refs'):
        keep['refs'] = s['refs']
    if s.get('arranged'):
        keep['arranged'] = True
    if s.get('needs_viewer_check'):
        keep['check'] = True
    cb = s.get('confirmed_by')
    if cb and not s.get('needs_viewer_check'):
        keep['confirmed'] = {'source': cb.get('source', ''), 'url': cb.get('url', '')}
    c = s.get('chronology')
    if c and c.get('harmony_section') is not None:
        keep['chrono'] = {k: c[k] for k in ('harmony_section', 'out_of_order', 'flashback') if c.get(k) not in (None, False)}
    jw = [{k: j[k] for k in ('saying', 'saying_ja', 'ref', 'kind', 'text') if j.get(k)} for j in s.get('jesus_words') or []]
    if jw:
        keep['jesus'] = jw
    keep['sources'] = [{'url': x['url'], 'note': x.get('note') or x['url']} for x in s.get('sources') or [] if x.get('url')]
    return keep


def known(s):
    """A scene with a label the page does not know yet is left out (and named), not a failed build."""
    if s.get('label') in LABELS:
        return True
    print('screen guide: scene', s.get('id'), 'has an unknown label', s.get('label'), '(left out)')
    return False


def counts(scenes):
    c = {}
    for s in scenes:
        c[s['label']] = c.get(s['label'], 0) + 1
    return c


def mark_order(episodes):
    """Set chronology.out_of_order across a season in viewing order, as the hub's tally.py (mark_order) does, so a stale
    value in a data file never reaches the page. The scenes kept in harmony order are the longest non-decreasing run of
    harmony sections; every other dated scene (flashbacks aside) is out of order."""
    dated = []
    for e in sorted(episodes, key=lambda e: e['episode']):
        for s in sorted(e['scenes'], key=lambda s: s.get('order') or 0):
            c = s.get('chronology')
            if c and c.get('harmony_section') is not None:
                c['out_of_order'] = False
                if not c.get('flashback'):
                    dated.append(c)
    n = len(dated)
    best, prev = [1] * n, [-1] * n
    for i in range(n):
        for j in range(i):
            if dated[j]['harmony_section'] <= dated[i]['harmony_section'] and best[j] + 1 > best[i]:
                best[i], prev[i] = best[j] + 1, j
    keep, i = set(), (max(range(n), key=lambda k: best[k]) if n else -1)
    while i != -1:
        keep.add(i)
        i = prev[i]
    for k, c in enumerate(dated):
        c['out_of_order'] = k not in keep


def credits(raw):
    """The sources a work's data actually used (entries that say they were not read or not used are left out)."""
    out = []
    h = raw.get('harmony')
    if h and h.get('url'):
        out.append({'what': h['title'], 'url': h['url']})
    for p in raw.get('prior_work') or []:
        used = (p.get('used_for') or '').lower()
        if used.startswith('not read') or any(x in used for x in ('not used', 'not cited', 'none were')):
            continue
        out.append({'what': p['what'], 'url': p['url']})
    return out


def build(out):
    os.makedirs(out, exist_ok=True)
    works, tr = {}, scene_translations()
    for work, season, raw in load():
        tk = '%s-s%d/' % (work, season)
        w = works.setdefault(work, dict(id=work, title=raw['work']['title'], makers=raw['work'].get('makers', ''),
                                        seasons=[], credits=[], **WORKS[work]))
        for c in credits(raw):
            if c['url'] not in {x['url'] for x in w['credits']}:
                w['credits'].append(c)
        mark_order(raw['episodes'])
        eps = []
        for e in raw['episodes']:
            eps.append({'season': season, 'episode': e['episode'], 'title': e['title'], 'title_ja': e.get('title_ja', ''),
                        'year': (e.get('release_date') or '')[:4], 'scenes': [slim_scene(s, tr.get(tk + s['id'])) for s in e['scenes'] if known(s)]})
        if raw.get('unplaced_scenes'):  # scenes true of the whole season: shown as "the whole season"
            eps.append({'season': season, 'episode': 0, 'title': 'The whole season', 'title_ja': 'シーズン全体',
                        'scenes': [slim_scene(s, tr.get(tk + s['id'])) for s in raw['unplaced_scenes'] if known(s)]})
        all_scenes = [s for e in eps for s in e['scenes']]
        note = (raw.get('season_notes') or {}).get(str(season))
        fname = '%s-s%d.json' % (work, season)
        body = {'work': work, 'season': season, 'episodes': eps}
        if note:
            body['season_note'] = {k: note.get(k, '') for k in ('follows_en', 'adds_en', 'follows_ja', 'adds_ja')}
        with open(os.path.join(out, fname), 'w', encoding='utf8') as f:
            json.dump(body, f, ensure_ascii=False, separators=(',', ':'))
        w['seasons'].append({'season': season, 'file': fname, 'scenes': len(all_scenes), 'to_check': sum(1 for s in all_scenes if s.get('check')),
                             'confirmed': sum(1 for s in all_scenes if s.get('confirmed')), 'counts': counts(all_scenes),
                             'episodes': [{'episode': e['episode'], 'title': e['title'], 'title_ja': e['title_ja'], 'scenes': len(e['scenes'])} for e in eps]})
    index = {'labels': list(LABELS), 'works': list(works.values())}
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf8') as f:
        json.dump(index, f, ensure_ascii=False, separators=(',', ':'))
    text = ''.join(open(os.path.join(out, n), encoding='utf8').read() for n in os.listdir(out))
    assert '\u2014' not in text, 'em dash in the Screen Guide data'
    return index


if __name__ == '__main__':
    if sys.argv[1:2] == ['--sync']:
        sync(sys.argv[2], *sys.argv[3:4])
    elif sys.argv[1:2] == ['--resay']:
        resay(*sys.argv[2:3])
    else:  # with no folder (make pages runs every export script so): build into a temporary folder, to check the data
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            idx = build(sys.argv[1] if sys.argv[1:] else tmp)
        for w in idx['works']:
            print(w['id'], [(s['season'], s['scenes']) for s in w['seasons']])
