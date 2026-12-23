"""Tools for the site's strings files, frontends/i18n/<code>.json (design/README.md, "Languages").

    python3 scripts/i18n_tool.py template [ja]      the sections meta, format and ui in English, ready to translate
                                                    (with ja: the Japanese of the same, as an example)
    python3 scripts/i18n_tool.py check FILE...      what the tests ask of a strings file, for one file, before it goes in
    python3 scripts/i18n_tool.py extra              English text of the built pages (site/) that carry English and Japanese
                                                    in the page itself (.ows-en blocks) and so has no key in ja.json
    python3 scripts/i18n_tool.py links              add the /<code>/ twin of every permanent /ja/ path to links.json, for
                                                    each language whose strings file is in frontends/i18n/
    python3 scripts/i18n_tool.py placeholder CODE   a stand-in strings file on standard output, every value marked with the
                                                    code, to try the build before the real file exists; never commit one

A language is: one entry in site_parts.ALL_LANGS, and its strings file. The build takes the file when it is there.
"""
import html.parser, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_parts

ROOT = site_parts.ROOT
SITE = os.path.join(ROOT, 'site')
# Sections every strings file has (those of ja.json), and what each is: a table of English to translation whose keys
# must all be there, or settings read as they are.
TABLES = ('text', 'blocks', 'books', 'bookAbbr', 'grammar', 'grammarMenu', 'pageNote')
NEW = ('meta', 'format', 'ui')  # the sections a language added after Japanese carries too (ja.json has format and ui)
DASH = re.compile('[\u2014\u2013]')
# Design principle 2 in every language of the site: a page never says how a text was made (tests/test_no_ai_labels.py)
FORBIDDEN = {
    'ja': re.compile(r'コンピュータが(?:作|書)|コンピュータで作|機械(?:の|による)?下書き|機械が書|機械翻訳|未検証|まだ(?:誰も|だれも|人が)?確(?:認|かめ)'),
    'es': re.compile(r'traducci[oó]n autom[aá]tica|traducid[oa]s? autom[aá]ticamente|autom[aá]tic[oa]s?\b|\bm[aá]quina\b|(?<![A-Za-z])IA(?![A-Za-z])|inteligencia artificial'
                     r'|generad[oa]s? por (?:computadora|ordenador)|hech[oa]s? por (?:una )?(?:computadora|ordenador)|sin verificar|no verificad[oa]s?|sin comprobar|no comprobad[oa]s?'
                     r'|(?:no|sin) (?:ha sido |han sido |est[aá] |est[aá]n )?revisad[oa]s? por (?:una )?(?:persona|humano)', re.I),
    'fr': re.compile(r'traduction automatique|traduit(?:e|s|es)? automatiquement|\bautomatiques?\b|\bmachine\b|(?<![A-Za-z])IA(?![A-Za-z])|intelligence artificielle'
                     r'|g[ée]n[ée]r[ée]e?s? par (?:un )?ordinateur|fait(?:e|s|es)? par (?:un )?ordinateur|non v[ée]rifi[ée]e?s?|pas (?:encore )?(?:[ée]t[ée] )?v[ée]rifi[ée]e?s?', re.I),
    'zh': re.compile(r'机器翻译|機器翻譯|机翻|机器(?:生成|草稿|制作|撰写)|人工智能|人工智慧|(?<![A-Za-z])AI(?![A-Za-z])|电脑(?:生成|制作|撰写)|计算机(?:生成|制作|撰写)|自动翻译|自动生成'
                     r'|未经?验证|未经?核实|未经?核对|未经?检查|尚未(?:验证|核实|核对|检查)|还没有(?:人)?(?:验证|核实|核对|检查)', re.I),
}


def template(code='en'):
    """The sections meta, format and ui for `code`: English is the source a translator works from."""
    import build_site, build_public_review
    if not site_parts.WS_DESCRIBE:
        site_parts.variant(True, 'kougo')  # what the workspace holds in a full build
    describe = dict(build_site.DESCRIBE, workspace=site_parts.WS_DESCRIBE, **{'jpnm-review': build_public_review.DESCRIBE_EN})
    folders = sorted(describe)
    if code == 'en':
        names = dict({f: en for f, en, _ in site_parts.TOOLS}, **site_parts.NAME_EN)
        return {'meta': {'site': 'Open Scripture Systems', 'open': 'Open in English', 'noData': site_parts.NO_DATA,
                         'names': {f: names[f] for f in folders if f in names},
                         'titles': {f: site_parts.TITLE[f][0].replace(site_parts.learn_pack.NAME, '{gospelingo}') for f in folders if f in site_parts.TITLE},
                         'descriptions': {f: describe[f].replace(site_parts.learn_pack.NAME, '{gospelingo}') for f in folders},
                         'ogAlt': {p: html_unescape(a['en']) for p, a in site_parts.OG_ALT.items()}},
                'format': dict(site_parts.FORMAT_EN),
                'ui': {'language': 'Language', 'feedback': dict(site_parts.FEEDBACK_EN), 'updates': dict(site_parts.UPDATES_EN), 'draft': dict(site_parts.DRAFT_EN)}}
    s = site_parts.strings(code)
    out = {'meta': {'site': site_parts.site_name(code), 'open': site_parts.page_meta(code).get('open') or ('日本語で開く' if code == 'ja' else ''), 'noData': site_parts.no_data(code),
                    'names': {f: site_parts.name_in(code, f, '') for f in folders if site_parts.name_in(code, f, '')},
                    'titles': {f: site_parts.title_in(code, f, f) for f in folders},
                    'descriptions': {f: site_parts.describe_in(code, f, describe[f]) for f in folders},
                    'ogAlt': {p: html_unescape(site_parts.og_alt(p, code)) for p in site_parts.OG_ALT}},
           'format': s.get('format', {}), 'ui': s.get('ui', {})}
    return out


def html_unescape(s):
    import html
    return html.unescape(s)


def marks(s):
    return set(re.findall(r'<(\d+)>', s))


def check(path, ja=None):
    """Problems of one strings file, as a list of lines; empty when it can go in."""
    ja = ja or site_parts.strings('ja')
    code = os.path.basename(path).split('.')[0]
    try:
        with open(path, encoding='utf8') as f:
            raw = f.read()
        d = json.loads(raw)
        own = dict(d.get('format') or {})  # as written: the pages read English punctuation where a file has none
        d = site_parts.tidy_strings(d)
        if not own:
            del d['format']
    except (OSError, ValueError) as e:
        return ['%s: cannot be read as JSON: %s' % (path, e)]
    bad = []
    if DASH.search(raw):
        bad.append('an em dash or en dash (%d): use commas, colons or brackets' % len(DASH.findall(raw)))
    for sec in list(ja) + [n for n in NEW if n not in ja]:
        if sec not in d and not (code == 'ja' and sec == 'meta'):  # Japanese names and titles are written in site_parts.py
            bad.append('section missing: ' + sec)
    for sec in TABLES:
        miss = [k for k in ja.get(sec, {}) if k not in d.get(sec, {})]
        if miss:
            bad.append('%s: %d of %d keys of ja.json missing, first: %s' % (sec, len(miss), len(ja[sec]), json.dumps(miss[:3], ensure_ascii=False)[:200]))
        empty = [k for k, v in d.get(sec, {}).items() if not isinstance(v, str) or (not v.strip() and sec != 'pageNote' and ja.get(sec, {}).get(k, 'x'))]  # empty where Japanese is empty too: a word the language leaves out
        if empty:
            bad.append('%s: %d empty values, first: %s' % (sec, len(empty), json.dumps(empty[:3], ensure_ascii=False)[:200]))
    for n in ('books', 'bookAbbr'):
        if len(d.get(n, {})) != 66:
            bad.append('%s has %d entries, not 66' % (n, len(d.get(n, {}))))
    left = [p[0] for p in d.get('patterns', [])]
    miss = [p[0] for p in ja['patterns'] if p[0] not in left]
    if miss:
        bad.append('patterns: %d left-hand sides of ja.json missing or changed, first: %s' % (len(miss), miss[0][:80]))
    for p in d.get('patterns', []) + d.get('grammarPhrases', []) + d.get('grammarTidy', []):
        try:
            n = re.compile(p[0]).groups
        except re.error as e:
            bad.append('not a regular expression: %s (%s)' % (p[0][:60], e))
            continue
        used = [int(x) for x in re.findall(r'\$(\d)', p[1])]
        if used and max(used) > n:
            bad.append('pattern uses $%d but captures %d parts: %s' % (max(used), n, p[0][:60]))
    for k, v in d.get('blocks', {}).items():
        want = marks(ja['blocks'][k]) if k in ja['blocks'] else None
        if want is not None and not marks(v) <= want:
            bad.append('blocks: marks %s are not in the paragraph (it has %s): %s' % (sorted(marks(v) - want), sorted(want) or 'none', k[:60]))
        for n in marks(v):
            if v.count('<%s>' % n) != v.count('</%s>' % n):
                bad.append('blocks: mark <%s> is not closed: %s' % (n, k[:60]))
    for sec in ('grammarIn', 'abbrIn', 'oneWordIn'):
        if d.get(sec) != ja.get(sec):
            bad.append(sec + ' must be copied unchanged from ja.json (CSS selectors)')
    for k in site_parts.FORMAT_EN:
        if 'format' in d and not isinstance(own.get(k), str):
            bad.append('format.%s missing' % k)
    ui = d.get('ui', {})
    for k in site_parts.FEEDBACK_EN:
        if not ui.get('feedback', {}).get(k):
            bad.append('ui.feedback.%s missing' % k)
    for k in site_parts.UPDATES_EN:
        if not ui.get('updates', {}).get(k):
            bad.append('ui.updates.%s missing' % k)
    if not ui.get('language'):
        bad.append('ui.language missing')
    if code in site_parts.DRAFT_LANGS:
        for k in site_parts.DRAFT_EN:
            if not ui.get('draft', {}).get(k):
                bad.append('ui.draft.%s missing' % k)
    if code != 'ja':
        m = d.get('meta', {})
        for k in ('site', 'open', 'noData'):
            if not m.get(k):
                bad.append('meta.%s missing' % k)
        en = template('en')['meta']
        for k in ('names', 'titles', 'descriptions', 'ogAlt'):
            miss = [f for f in en[k] if not m.get(k, {}).get(f)]
            if miss:
                bad.append('meta.%s: %d of %d missing (they will show in English): %s' % (k, len(miss), len(en[k]), miss[:6]))
    word = FORBIDDEN.get(code)
    if word:
        hits = []
        for sec in ('text', 'blocks', 'pageNote'):
            hits += [(k[:50], v[:70]) for k, v in d.get(sec, {}).items() if isinstance(v, str) and word.search(v) and 'Open Scriptures' not in k
                     and not re.search(r'\bAI\b|machine|automatic|computer', k, re.I)]  # a page that itself speaks of these (a proposal's method) may
        hits += [(k, v[:70]) for k, v in flat(dict(meta=d.get('meta', {}), ui=d.get('ui', {}), note=d.get('note', ''))) if word.search(v)]
        if hits:
            bad.append('%d values say how a text was made (design principle 2), first: %s' % (len(hits), json.dumps(hits[:3], ensure_ascii=False)))
    return bad


def flat(d, at=''):
    """Every string of a nested dict as (path, string)."""
    if isinstance(d, str):
        return [(at, d)]
    out = []
    for k, v in (d.items() if isinstance(d, dict) else enumerate(d) if isinstance(d, list) else ()):
        out += flat(v, at + '.' + str(k) if at else str(k))
    return out


# ---------- English text that only the pages hold (.ows-en blocks) ----------
INLINE = {'a', 'b', 'strong', 'em', 'i', 'span', 'code', 'cite', 'abbr', 'q', 'small', 'sup', 'sub', 'time', 'br', 'bdi', 'kbd', 'mark', 'u', 'wbr'}
VOID = {'br', 'img', 'input', 'meta', 'link', 'hr', 'source', 'wbr', 'col', 'track', 'area', 'base', 'embed'}
ATTRS = ('placeholder', 'aria-label', 'title', 'alt')


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs), parent, []

    def text(self):
        return ''.join(k if isinstance(k, str) else k.text() for k in self.kids)

    def elements(self):
        return [k for k in self.kids if not isinstance(k, str)]

    def has(self, cls):
        return cls in (self.attrs.get('class') or '').split()

    def up(self, test):
        n = self
        while n is not None and not test(n):
            n = n.parent
        return n


class Tree(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.at = Node('#root', {}, None)

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.at)
        self.at.kids.append(n)
        if tag not in VOID:
            self.at = n

    def handle_endtag(self, tag):
        n = self.at
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.at = n.parent

    def handle_data(self, data):
        self.at.kids.append(data)


def inside_en(node):
    return node.up(lambda n: n.has('ows-en')) is not None


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


# Paragraphs of pages without .ows-en blocks that ja.json does not hold either (found 2026-12-14 by reading each page
# in a browser with a marked strings file): listed with the rest so a new language can carry them. folder -> how each starts.
ALSO = {'sources': ('The learning app can teach any of its languages to a speaker of any other.', 'Made from the Bibles above: Palabra de Dios para ti')}


def extra(folders=None):
    """What a reader in a language without its own block on these pages is shown in English: each entry says the section
    of the strings file it goes in (blocks or text), the key, and for a block the English with its marks."""
    ja = site_parts.strings('ja')
    out, seen = [], set()
    if folders is None:
        folders = []
        for r, _, fs in os.walk(SITE):
            rel = os.path.relpath(r, SITE).replace(os.sep, '/')
            rel = '' if rel == '.' else rel
            if 'index.html' in fs and rel.split('/')[0] not in [c for c, _, _ in site_parts.ALL_LANGS] + ['workspace', 'learn', 'gospel-japanese', 'design']:
                with open(os.path.join(r, 'index.html'), encoding='utf8') as f:
                    if 'class="ows-en' in f.read() or rel in ALSO:
                        folders.append(rel)
    for folder in sorted(folders):
        with open(os.path.join(SITE, folder, 'index.html'), encoding='utf8') as f:
            page = f.read()
        t = Tree()
        t.feed(re.sub(r'<(script|style|noscript)\b.*?</\1>', '', page, flags=re.S))

        def add(section, key, node, **more):
            if not key or not re.search('[A-Za-z]', key) or key in ja['text'] or key in ja['blocks'] or (section, key) in seen:
                return
            seen.add((section, key))
            verse = node.up(lambda n: n.tag == 'blockquote' or n.has('ows-verse')) is not None
            e = dict(section=section, key=key, page=folder or '(home)', **more)
            if not inside_en(node):
                e['note'] = 'not in ja.json either: the Japanese page shows this paragraph in English today'
            if verse:
                e['note'] = 'Bible verse or its reference: keep verse text as RULES.md says (no licensed text)'
            out.append(e)

        def walk(n, inside):
            inside = inside or n.has('ows-en') or (n.tag == 'p' and norm(n.text()).startswith(ALSO.get(folder, ('\0',))))
            if n.has('ows-ja') or n.attrs.get('translate') == 'no':
                return
            if inside:
                for a in ATTRS:
                    if n.attrs.get(a):
                        add('text', norm(n.attrs[a]), n, attribute=a)
                kids = n.elements()
                if n.tag in ('p', 'li', 'figcaption') and kids and all(k.tag in INLINE and not k.elements() for k in kids) and len(n.text()) <= 1600:
                    i, marked = 0, ''
                    for k in n.kids:
                        if isinstance(k, str):
                            marked += k
                        elif k.tag in ('br', 'wbr'):
                            i += 1
                        else:
                            i += 1
                            marked += '<%d>%s</%d>' % (i, k.text(), i)
                    add('blocks', norm(n.text()), n, en=norm(marked))
                    return
            for k in n.kids:
                if isinstance(k, str):
                    if inside:
                        add('text', norm(k), n)
                else:
                    walk(k, inside)

        walk(t.root, False)
    return out


def placeholder(code):
    """A stand-in for a strings file that does not exist yet: the shape of ja.json, every value the English marked with
    the code, so a build and a browser can show that each string comes from the file. Not a translation."""
    ja = site_parts.strings('ja')
    tag = '[%s] ' % code
    d = {'_readme': 'PLACEHOLDER, not a translation: made by scripts/i18n_tool.py placeholder to try the build. Never commit.'}
    for k, v in ja.items():
        if k == '_readme':
            continue
        if k in ('text', 'pageNote', 'grammarMenu', 'grammarGreek'):
            d[k] = {e: tag + e for e in v}
        elif k == 'blocks':  # the marks of the Japanese value, around nothing, then the English: the links stay in the paragraph
            d[k] = {e: tag + e + ''.join(' <%s>%s</%s>' % (n, n, n) for n in sorted(marks(j))) for e, j in v.items()}
        elif k in ('books', 'bookAbbr', 'grammar'):
            d[k] = {e: e + '.' + code for e in v}
        elif k == 'patterns':
            d[k] = [[p, tag + ' '.join(sorted(set(re.findall(r'\{?(?:[gl]:)?\$\d\}?', j))))] for p, j in v]
        elif k == 'note':
            d[k] = tag + 'The translations compared, glosses and notes are in English.'
        elif k in ('grammarTidy', 'listTerms'):
            d[k] = []
        elif k in ('format', 'ui', 'meta'):
            continue
        else:
            d[k] = v
    if os.path.exists(os.path.join(SITE, 'index.html')):  # and the English only the pages hold (extra), when the site is built
        for e in extra():
            d[e['section']].setdefault(e['key'], tag + e.get('en', e['key']))
    en = template('en')
    mark = lambda x: {k: mark(v) for k, v in x.items()} if isinstance(x, dict) else tag + x
    d['meta'] = mark(en['meta'])
    d['meta']['site'] = 'Open Scripture Systems'
    d['format'] = en['format']
    d['ui'] = mark(en['ui'])
    return d


def add_links():
    """links.json: every permanent /ja/ path and ?lang=ja gets its twin for each language whose strings file is here.
    New paths are also listed under not_live_yet until the release that carries them is live."""
    path = os.path.join(ROOT, 'links.json')
    with open(path, encoding='utf8') as f:
        raw = f.read()
    L = json.loads(raw)
    added = []
    for code, _, _ in site_parts.LANGS:
        if code in ('en', 'ja'):
            continue
        for p in list(L['permanent']):
            twin = code + p[2:] if p.startswith('ja/') else '?lang=' + code if p == '?lang=ja' else None
            if twin and twin not in L['permanent']:
                L['permanent'].append(twin)
                added.append(twin)
                if twin not in L['not_live_yet']:
                    L['not_live_yet'].append(twin)
    if added:
        with open(path, 'w', encoding='utf8') as f:
            json.dump(L, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return added


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'template':
        print(json.dumps(template(sys.argv[2] if len(sys.argv) > 2 else 'en'), ensure_ascii=False, indent=1))
    elif cmd == 'check' and len(sys.argv) > 2:
        bad = 0
        for p in sys.argv[2:]:
            problems = check(p)
            bad += bool(problems)
            print('%s: %s' % (p, 'ok' if not problems else '%d problem(s)' % len(problems)))
            for line in problems:
                print('  - ' + line)
            code = os.path.basename(p).split('.')[0]
            if code != 'ja' and os.path.exists(os.path.join(SITE, 'index.html')) and os.path.exists(p):
                with open(p, encoding='utf8') as f:
                    try:
                        d = json.load(f)
                    except ValueError:
                        continue
                miss = [e for e in extra() if e['key'] not in d.get(e['section'], {})]
                if miss:  # not a fault of the file: those lines show in English until they are added
                    print('  note: %d of the strings that only the pages hold (i18n_tool.py extra) have no entry yet and will show in English, first: %s'
                          % (len(miss), miss[0]['key'][:70]))
        return 1 if bad else 0
    elif cmd == 'extra':
        print(json.dumps(extra(), ensure_ascii=False, indent=1))
    elif cmd == 'placeholder' and len(sys.argv) > 2:
        print(json.dumps(placeholder(sys.argv[2]), ensure_ascii=False, indent=1))
    elif cmd == 'links':
        added = add_links()
        print('links.json: %d paths added %s' % (len(added), added[:4] + ['...'] if len(added) > 4 else added))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
